"""Nível 2 (Pirâmide de Testes): Testes de Serviço/API com Playwright request fixture (1.º Incremento)."""

from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta

from playwright.sync_api import APIRequestContext


def _login_headers(api_request: APIRequestContext, email: str = "colaborador@velotech.pt", password: str = "demo123") -> dict[str, str]:
    resp = api_request.post(
        "/api/auth/sso/login",
        data={"email": email, "password": password, "provider": "google_workspace"},
    )
    assert resp.status == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_ct_07_1_playwright_api_sso_login_valido(api_request: APIRequestContext) -> None:
    """CT-07.1 (API Playwright): Login SSO válido emite JWT e autentica /api/auth/me."""
    resp = api_request.post(
        "/api/auth/sso/login",
        data={"email": "colaborador@velotech.pt", "password": "demo123", "provider": "google_workspace"},
    )
    assert resp.status == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["estado"] == "Ativo"
    assert body["user"]["organizacao_id"] == "ORG-VELOTECH"

    me = api_request.get("/api/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status == 200
    assert me.json()["email"] == "colaborador@velotech.pt"


def test_ct_07_2_playwright_api_sso_rejeicao_suspenso_e_dominio(api_request: APIRequestContext) -> None:
    """CT-07.2 (API Playwright): Perfil suspenso e domínio não autorizado são rejeitados com 403."""
    suspended = api_request.post(
        "/api/auth/sso/login",
        data={"email": "suspenso@velotech.pt", "password": "demo123", "provider": "google_workspace"},
    )
    assert suspended.status == 403
    assert "suspens" in suspended.json()["detail"].lower()

    unauthorized = api_request.post(
        "/api/auth/sso/login",
        data={"email": "externo@gmail.com", "password": "demo123", "provider": "google_workspace"},
    )
    assert unauthorized.status == 403


def test_ct_01_1_playwright_api_desbloqueio_qr_e_fronteiras(api_request: APIRequestContext) -> None:
    """CT-01.1 (API Playwright): Desbloqueio QR <3s (RNF-01), rejeição viagem concorrente (BR-06) e bateria <=20% (BR-05)."""
    headers = _login_headers(api_request)

    # Colocar BIKE-004 em bateria crítica (20%) via telemetria para testar fronteira BR-05 (>20%)
    low_tel = api_request.post(
        "/api/telemetria",
        data={"ebike_id": "BIKE-004", "bateria_pct": 20, "latitude": 40.6332, "longitude": -8.6594},
    )
    assert low_tel.status == 200
    rejected_battery = api_request.post(
        "/api/viagens/unlock", headers=headers, data={"qr_code": "QR-BIKE-004"}
    )
    assert rejected_battery.status == 400
    assert "20%" in rejected_battery.json()["detail"]

    # Desbloqueio bem-sucedido de BIKE-001 (85% > 20%) em < 3s
    t0 = time.perf_counter()
    unlock = api_request.post("/api/viagens/unlock", headers=headers, data={"qr_code": "QR-BIKE-001"})
    elapsed = time.perf_counter() - t0
    assert unlock.status == 201
    assert elapsed < 3.0
    data = unlock.json()
    assert data["cadeado_aberto"] is True
    assert data["ebike_estado"] == "Em Viagem"
    assert data["viagem"]["estado"] == "EmCurso"

    # Rejeição de viagem concorrente (BR-06)
    concurrent = api_request.post("/api/viagens/unlock", headers=headers, data={"qr_code": "QR-BIKE-002"})
    assert concurrent.status == 400
    assert "viagem ativa" in concurrent.json()["detail"].lower()


def test_ct_04_1_playwright_api_encerrar_viagem_doca_e_geofence(api_request: APIRequestContext) -> None:
    """CT-04.1 (API Playwright): Rejeição fora de geofence (BR-04) e encerramento em doca oficial com CO2 (BR-03)."""
    headers = _login_headers(api_request)
    unlock = api_request.post("/api/viagens/unlock", headers=headers, data={"qr_code": "QR-BIKE-001"})
    assert unlock.status == 201
    ride_id = unlock.json()["viagem"]["id"]

    # Fora do geofence (>15m de DOCA-02)
    outside = api_request.post(
        f"/api/viagens/{ride_id}/lock",
        headers=headers,
        data={"doca_destino_id": "DOCA-02", "latitude": 40.6400, "longitude": -8.6700},
    )
    assert outside.status == 400
    assert "doca" in outside.json()["detail"].lower()

    # Dentro do geofence de DOCA-02 (40.6332, -8.6594)
    inside = api_request.post(
        f"/api/viagens/{ride_id}/lock",
        headers=headers,
        data={"doca_destino_id": "DOCA-02", "latitude": 40.6332, "longitude": -8.6594},
    )
    assert inside.status == 200
    summary = inside.json()
    assert summary["viagem"]["estado"] == "Concluida"
    assert summary["ebike_estado"] == "Disponivel"
    assert summary["distancia_km"] > 0
    assert summary["co2_poupado_kg"] == round(summary["distancia_km"] * 0.14, 2)


def test_ct_04_3_playwright_api_limite_sessao_90_min(api_request: APIRequestContext) -> None:
    """CT-04.3 [CR-01] (API Playwright): Limite contínuo de 90 min (BR-07) gera aviso e alerta operacional."""
    headers = _login_headers(api_request)
    unlock = api_request.post("/api/viagens/unlock", headers=headers, data={"qr_code": "QR-BIKE-001"})
    assert unlock.status == 201
    ride_id = unlock.json()["viagem"]["id"]

    # Fronteira exatamente nos 90 min -> ainda dentro do limite (BR-07)
    ok_90 = api_request.get("/api/viagens/ativa?duracao_simulada_min=90", headers=headers)
    assert ok_90.status == 200
    assert ok_90.json()["limite_sessao_min"] == 90
    assert ok_90.json()["limite_sessao_excedido"] is False
    assert ok_90.json()["aviso_limite_sessao"] is None

    # Excesso > 90 min (95 min) -> aviso ao utilizador + alerta operacional na frota
    over_95 = api_request.get("/api/viagens/ativa?duracao_simulada_min=95", headers=headers)
    assert over_95.status == 200
    assert over_95.json()["duracao_min"] == 95
    assert over_95.json()["limite_sessao_excedido"] is True
    assert "90 min" in over_95.json()["aviso_limite_sessao"]

    # Encerramento com 95 min mantém o aviso sem duplicar o alerta operacional
    lock_resp = api_request.post(
        f"/api/viagens/{ride_id}/lock",
        headers=headers,
        data={
            "doca_destino_id": "DOCA-02",
            "latitude": 40.6332,
            "longitude": -8.6594,
            "duracao_simulada_min": 95,
        },
    )
    assert lock_resp.status == 200
    summary = lock_resp.json()
    assert summary["limite_sessao_excedido"] is True
    assert summary["duracao_min"] == 95
    assert "90 min" in summary["aviso_limite_sessao"]

    live = api_request.get("/api/telemetria/live")
    assert live.status == 200
    overtime_alerts = [
        a
        for a in live.json()["alertas"]
        if a["ebike_id"] == "BIKE-001" and a["tipo"] == "LIMITE_SESSAO_EXCEDIDO"
    ]
    assert len(overtime_alerts) == 1


def test_ct_06_1_playwright_api_telemetria_tempo_real_cores(api_request: APIRequestContext) -> None:
    """CT-06.1 [CR-01] (API Playwright): Telemetria categoriza cores e dispara alerta crítico para < 20%."""
    # Fronteira 20% -> amarelo, sem alerta crítico
    boundary_ok = api_request.post(
        "/api/telemetria",
        data={"ebike_id": "BIKE-004", "bateria_pct": 20, "latitude": 40.6332, "longitude": -8.6594},
    )
    assert boundary_ok.status == 200
    assert boundary_ok.json()["cor_bateria"] == "amarelo"
    assert boundary_ok.json()["alerta_bateria_critica"] is False

    # 18% (< 20%, CR-01) -> vermelho e dispara alerta automático de recolha
    ingest = api_request.post(
        "/api/telemetria",
        data={"ebike_id": "BIKE-002", "bateria_pct": 18, "latitude": 40.6310, "longitude": -8.6580},
    )
    assert ingest.status == 200
    assert ingest.json()["cor_bateria"] == "vermelho"
    assert ingest.json()["alerta_bateria_critica"] is True

    live = api_request.get("/api/telemetria/live")
    assert live.status == 200
    payload = live.json()
    assert payload["refresh_interval_s"] <= 30
    bikes = {b["id"]: b for b in payload["ebikes"]}
    assert bikes["BIKE-001"]["cor_bateria"] == "verde"
    assert bikes["BIKE-004"]["cor_bateria"] == "amarelo"
    assert bikes["BIKE-002"]["cor_bateria"] == "vermelho"
    assert any(
        a["ebike_id"] == "BIKE-002" and a["tipo"] == "BATERIA_CRITICA" and "< 20%" in a["mensagem"]
        for a in payload["alertas"]
    )


def test_ct_06_3_playwright_api_ebike_offline_apos_2h(api_request: APIRequestContext) -> None:
    """CT-06.3 (API Playwright): e-Bike sem telemetria há >2h transita para 'Sem Sinal / Offline'."""
    old_ts = (datetime.now(UTC) - timedelta(hours=2, minutes=15)).isoformat()
    ingest = api_request.post(
        "/api/telemetria",
        data={
            "ebike_id": "BIKE-003",
            "bateria_pct": 65,
            "latitude": 40.6332,
            "longitude": -8.6594,
            "timestamp": old_ts,
        },
    )
    assert ingest.status == 200

    live = api_request.get("/api/telemetria/live")
    assert live.status == 200
    bikes = {b["id"]: b for b in live.json()["ebikes"]}
    assert bikes["BIKE-003"]["estado"] == "Sem Sinal / Offline"
    assert any(
        a["ebike_id"] == "BIKE-003" and a["tipo"] == "SEM_SINAL"
        for a in live.json()["alertas"]
    )


def test_ct_08_1_playwright_api_esg_dashboard_e_export_pdf_csv(api_request: APIRequestContext) -> None:
    """CT-08.1 (API Playwright): Exportação PDF e CSV em <5s (RNF-04) estritamente anónima (RGPD)."""
    headers = _login_headers(api_request)
    unlock = api_request.post("/api/viagens/unlock", headers=headers, data={"qr_code": "QR-BIKE-001"})
    ride_id = unlock.json()["viagem"]["id"]
    api_request.post(
        f"/api/viagens/{ride_id}/lock",
        headers=headers,
        data={"doca_destino_id": "DOCA-02", "latitude": 40.6332, "longitude": -8.6594},
    )

    dash = api_request.get("/api/esg/dashboard?organizacao_id=ORG-VELOTECH")
    assert dash.status == 200
    assert dash.json()["total_viagens"] == 1
    assert dash.json()["total_co2_poupado_kg"] > 0

    t0 = time.perf_counter()
    pdf_resp = api_request.get("/api/esg/export?organizacao_id=ORG-VELOTECH&formato=pdf")
    elapsed = time.perf_counter() - t0
    assert pdf_resp.status == 200
    assert elapsed < 5.0
    pdf_bytes = pdf_resp.body()
    assert pdf_bytes.startswith(b"%PDF-1.4")
    assert b"colaborador@velotech.pt" not in pdf_bytes

    csv_resp = api_request.get("/api/esg/export?organizacao_id=ORG-VELOTECH&formato=csv")
    assert csv_resp.status == 200
    assert "ORG-VELOTECH" in csv_resp.text()
    assert "colaborador@velotech.pt" not in csv_resp.text()


def test_ct_08_2_playwright_api_esg_intervalo_sem_viagens(api_request: APIRequestContext) -> None:
    """CT-08.2 (API Playwright): Intervalo de datas sem viagens devolve zeros e mensagem de sugestão."""
    resp = api_request.get(
        "/api/esg/dashboard?organizacao_id=ORG-VELOTECH&data_inicio=2030-01-01&data_fim=2030-01-31"
    )
    assert resp.status == 200
    body = resp.json()
    assert body["total_viagens"] == 0
    assert body["total_km"] == 0.0
    assert body["total_co2_poupado_kg"] == 0.0
    assert body["mensagem_sugestao"] is not None


def test_ct_02_1_ct_02_2_playwright_api_mapa_docas_e_pesquisa_manual(
    api_request: APIRequestContext,
) -> None:
    """CT-02.1 & CT-02.2 (API Playwright): Listagem de docas com vagas livres/e-bikes e pesquisa manual q."""
    # CT-02.1: Listagem completa de docas com disponibilidade (>20%) e vagas livres
    all_resp = api_request.get("/api/docas")
    assert all_resp.status == 200
    docas = all_resp.json()
    assert len(docas) >= 2
    by_id = {d["id"]: d for d in docas}
    assert by_id["DOCA-01"]["ebikes_disponiveis"] == 2
    assert by_id["DOCA-01"]["vagas_livres"] == by_id["DOCA-01"]["capacidade"] - 2
    assert len(by_id["DOCA-01"]["ebikes"]) == 2

    # CT-02.2: Pesquisa manual por nome ("Cais Sul") e termo sem correspondência
    filtered = api_request.get("/api/docas?q=Cais%20Sul")
    assert filtered.status == 200
    f_docas = filtered.json()
    assert len(f_docas) == 1
    assert f_docas[0]["id"] == "DOCA-02"
    assert f_docas[0]["nome"] == "Cais Sul"
    assert f_docas[0]["ebikes_disponiveis"] == 2

    empty = api_request.get("/api/docas?q=DocaInexistente")
    assert empty.status == 200
    assert empty.json() == []


def test_ct_01_2_playwright_api_desbloqueio_codigo_manual(api_request: APIRequestContext) -> None:
    """CT-01.2 (API Playwright): Desbloqueio alternativo via código manual (case-insensitive) e rejeição 404."""
    headers = _login_headers(api_request)

    # Código manual inexistente -> 404
    not_found = api_request.post(
        "/api/viagens/unlock", headers=headers, data={"codigo_manual": "MAN-999"}
    )
    assert not_found.status == 404

    # Código manual válido em minúsculas ("man-001") -> 201 e abertura em <3s
    ok = api_request.post(
        "/api/viagens/unlock", headers=headers, data={"codigo_manual": " man-001 "}
    )
    assert ok.status == 201
    body = ok.json()
    assert body["cadeado_aberto"] is True
    assert body["metodo_desbloqueio"] == "codigo_manual"
    assert body["ebike_estado"] == "Em Viagem"
    assert body["elapsed_ms"] < 3000
    assert body["viagem"]["ebike_id"] == "BIKE-001"


def test_ct_04_2_playwright_api_abandono_fora_doca_penalizacao(
    api_request: APIRequestContext,
) -> None:
    """CT-04.2 (API Playwright): Recusa normal fora de geofence e encerramento forçado com penalização 10 EUR."""
    headers = _login_headers(api_request)
    unlock = api_request.post("/api/viagens/unlock", headers=headers, data={"qr_code": "QR-BIKE-001"})
    assert unlock.status == 201
    ride_id = unlock.json()["viagem"]["id"]

    # 1. Tentativa normal fora de doca -> 400 (BR-04)
    normal = api_request.post(
        f"/api/viagens/{ride_id}/lock",
        headers=headers,
        data={"doca_destino_id": "DOCA-02", "latitude": 40.6400, "longitude": -8.6700},
    )
    assert normal.status == 400
    assert "geofence" in normal.json()["detail"].lower()

    # 2. Encerramento forçado fora de doca -> penalização 10 EUR + Recolha Urgente + alerta ABANDONO_FORA_DOCA
    forced = api_request.post(
        f"/api/viagens/{ride_id}/lock",
        headers=headers,
        data={
            "doca_destino_id": "DOCA-02",
            "latitude": 40.6400,
            "longitude": -8.6700,
            "forcar_fora_doca": True,
        },
    )
    assert forced.status == 200
    summary = forced.json()
    assert summary["abandono_fora_doca"] is True
    assert summary["penalizacao_eur"] == 10.0
    assert summary["ebike_estado"] == "Recolha Urgente"
    assert summary["viagem"]["estado"] == "ConcluidaForaDoca"
    assert summary["viagem"]["doca_destino_id"] is None

    live = api_request.get("/api/telemetria/live")
    assert live.status == 200
    assert any(
        a["ebike_id"] == "BIKE-001" and a["tipo"] == "ABANDONO_FORA_DOCA"
        for a in live.json()["alertas"]
    )


def test_ct_03_1_ct_03_2_playwright_api_reserva_15_min_e_expiracao(
    api_request: APIRequestContext,
) -> None:
    """CT-03.1 & CT-03.2 (API Playwright): Reserva de 15 min, bloqueio a terceiros, cancelamento e expiração."""
    headers_user = _login_headers(api_request, "colaborador@velotech.pt", "demo123")
    headers_other = _login_headers(api_request, "admin@velotech.pt", "admin123")

    # CT-03.1: Criar reserva de 15 minutos sobre BIKE-001
    created = api_request.post(
        "/api/reservas", headers=headers_user, data={"ebike_id": "BIKE-001"}
    )
    assert created.status == 201
    res_body = created.json()
    assert res_body["estado"] == "Ativa"
    assert res_body["ebike_estado"] == "Reservada"
    assert res_body["duracao_min"] == 15

    # Bloqueio a outro utilizador enquanto a reserva está ativa
    blocked_res = api_request.post(
        "/api/reservas", headers=headers_other, data={"ebike_id": "BIKE-001"}
    )
    assert blocked_res.status == 400
    blocked_unlock = api_request.post(
        "/api/viagens/unlock", headers=headers_other, data={"qr_code": "QR-BIKE-001"}
    )
    assert blocked_unlock.status == 400

    # Cancelamento manual (A1) devolve e-bike a Disponivel
    cancelled = api_request.delete(f"/api/reservas/{res_body['id']}", headers=headers_user)
    assert cancelled.status == 200
    assert cancelled.json()["estado"] == "Cancelada"
    assert cancelled.json()["ebike_estado"] == "Disponivel"

    # CT-03.2: Nova reserva + expiração automática após 15 min reverte e-bike para Disponivel
    created2 = api_request.post(
        "/api/reservas", headers=headers_user, data={"ebike_id": "BIKE-001"}
    )
    assert created2.status == 201
    expired = api_request.get("/api/reservas/ativa?simular_expiracao=true", headers=headers_user)
    assert expired.status == 200
    assert expired.json()["estado"] == "Expirada"
    assert expired.json()["ebike_estado"] == "Disponivel"
    assert "15 minutos" in expired.json()["mensagem"]


def test_ct_01_3_playwright_api_excecoes_desbloqueio_e_sugestao(
    api_request: APIRequestContext,
) -> None:
    """CT-01.3 (API Playwright): Bateria 12% (<20%) e reserva de terceiros recusam e sugerem e-bike mais próxima."""
    headers_user = _login_headers(api_request, "colaborador@velotech.pt", "demo123")
    headers_other = _login_headers(api_request, "admin@velotech.pt", "admin123")

    # 1. Colocar BIKE-001 com bateria 12% (<20%, BR-05)
    tel = api_request.post(
        "/api/telemetria",
        data={"ebike_id": "BIKE-001", "bateria_pct": 12, "latitude": 40.6303, "longitude": -8.6575},
    )
    assert tel.status == 200

    low_bat = api_request.post(
        "/api/viagens/unlock", headers=headers_user, data={"qr_code": "QR-BIKE-001"}
    )
    assert low_bat.status == 400
    body = low_bat.json()
    assert "bateria" in body["detail"].lower()
    assert body["sugestao_ebike"] is not None
    assert body["sugestao_ebike"]["ebike_id"] == "BIKE-002"
    assert body["sugestao_ebike"]["qr_code"] == "QR-BIKE-002"

    # 2. BIKE-002 reservada por outro utilizador -> sugere BIKE-003 (próxima funcional com maior bateria)
    res_other = api_request.post(
        "/api/reservas", headers=headers_other, data={"ebike_id": "BIKE-002"}
    )
    assert res_other.status == 201
    reserved_err = api_request.post(
        "/api/viagens/unlock", headers=headers_user, data={"qr_code": "QR-BIKE-002"}
    )
    assert reserved_err.status == 400
    body2 = reserved_err.json()
    assert "reservada" in body2["detail"].lower()
    assert body2["sugestao_ebike"] is not None
    assert body2["sugestao_ebike"]["ebike_id"] == "BIKE-003"
