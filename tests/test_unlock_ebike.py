"""Testes automáticos de aceitação para UC-01.S1 (Destrancar e Iniciar Viagem via QR Code)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.domain.services import RideError, RideService
from app.infrastructure.database import get_connection
from app.infrastructure.simulators import IoTLockSimulator
from app.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Cria um cliente HTTP de teste com base de dados SQLite isolada e horário válido."""
    db_file = tmp_path / "test_unlock.db"
    monkeypatch.setenv("UNIBIKE_DB_PATH", str(db_file))
    monkeypatch.setenv("UNIBIKE_CURRENT_HOUR", "10")
    with TestClient(app) as test_client:
        yield test_client


def _login_active_user(client: TestClient, email: str = "colaborador@velotech.pt") -> dict[str, str]:
    res = client.post(
        "/api/auth/sso/login",
        json={"email": email, "provider": "google_workspace"},
    )
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_ct_01_1_desbloqueio_qr_code_sucesso(client: TestClient) -> None:
    """CT-01.1: Leitura de QR Code válida abre cadeado (< 3s) e inicia viagem."""
    headers = _login_active_user(client)

    res = client.post(
        "/api/viagens/unlock",
        json={"qr_code": "QR-BIKE-001"},
        headers=headers,
    )
    assert res.status_code == 201
    data = res.json()
    assert data["cadeado_aberto"] is True
    assert data["elapsed_ms"] < 3000  # RNF-01 (< 3s)
    assert data["ebike_estado"] == "Em Viagem"
    assert data["viagem"]["ebike_id"] == "BIKE-001"
    assert data["viagem"]["doca_origem_id"] == "DOCA-01"
    assert data["viagem"]["estado"] == "EmCurso"

    bikes = client.get("/api/ebikes").json()
    bike = next(b for b in bikes if b["id"] == "BIKE-001")
    assert bike["estado"] == "Em Viagem"
    assert bike["doca_id"] is None


def test_ct_01_1_rejeita_bateria_baixa_e_viagem_concorrente(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Valida regras BR-05 (bateria <= 20%), BR-06 (sessão única) e BR-01 (horário)."""
    headers = _login_active_user(client)

    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO ebikes (id, qr_code, estado, bateria_pct, latitude, longitude, doca_id)
            VALUES ('BIKE-LOW', 'QR-BIKE-LOW', 'Disponivel', 12, 40.6303, -8.6575, 'DOCA-01')
            """
        )
        conn.execute(
            """
            INSERT INTO ebikes (id, qr_code, estado, bateria_pct, latitude, longitude, doca_id)
            VALUES ('BIKE-T2', 'QR-BIKE-T2', 'Disponivel', 90, 40.6332, -8.6594, 'DOCA-02')
            """
        )
        conn.commit()
    finally:
        conn.close()

    # BR-05: Bateria <= 20% deve ser recusada
    low_res = client.post(
        "/api/viagens/unlock",
        json={"qr_code": "QR-BIKE-LOW"},
        headers=headers,
    )
    assert low_res.status_code == 400
    assert "bateria insuficiente" in low_res.json()["detail"].lower()

    # Inicia viagem válida na BIKE-001
    ok_res = client.post(
        "/api/viagens/unlock",
        json={"qr_code": "QR-BIKE-001"},
        headers=headers,
    )
    assert ok_res.status_code == 201

    # BR-06: Impede segunda viagem em simultâneo pelo mesmo utilizador
    concurrent_res = client.post(
        "/api/viagens/unlock",
        json={"qr_code": "QR-BIKE-T2"},
        headers=headers,
    )
    assert concurrent_res.status_code == 400
    assert "viagem ativa" in concurrent_res.json()["detail"].lower()

    # BR-01: Fora do horário operacional (02:00) deve ser recusado
    monkeypatch.setenv("UNIBIKE_CURRENT_HOUR", "2")
    other_headers = _login_active_user(client, email="outro@velotech.pt")
    closed_res = client.post(
        "/api/viagens/unlock",
        json={"qr_code": "QR-BIKE-T2"},
        headers=other_headers,
    )
    assert closed_res.status_code == 400
    assert "06:00" in closed_res.json()["detail"]


def test_ct_01_1_rollback_em_falha_iot_e_ui_seletores(client: TestClient) -> None:
    """Verifica reversão atómica se o módulo IoT falhar, docas e seletores Playwright na UI."""
    conn = get_connection()
    try:
        failing_iot = IoTLockSimulator(fail_ebike_ids={"BIKE-001"})
        service = RideService(conn, iot_simulator=failing_iot)
        with pytest.raises(RideError) as exc_info:
            service.unlock_by_qr("USR-001", "QR-BIKE-001")
        assert exc_info.value.status_code == 503

        row = conn.execute("SELECT estado, doca_id FROM ebikes WHERE id = 'BIKE-001'").fetchone()
        assert row["estado"] == "Disponivel"
        assert row["doca_id"] == "DOCA-01"
    finally:
        conn.close()

    docas = client.get("/api/docas").json()
    assert len(docas) >= 2
    assert docas[0]["id"] == "DOCA-01"
    assert docas[0]["ebikes_disponiveis"] >= 1

    ui = client.get("/")
    assert ui.status_code == 200
    assert 'data-testid="qr-code-input"' in ui.text
    assert 'data-testid="unlock-btn"' in ui.text
    assert 'data-testid="active-ride-panel"' in ui.text
    assert 'data-testid="ride-timer"' in ui.text
