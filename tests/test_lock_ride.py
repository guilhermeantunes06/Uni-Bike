"""Testes automáticos de aceitação para UC-04.S1 (Encerramento de Viagem em Doca Oficial)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Cria um cliente HTTP de teste com base de dados SQLite isolada e horário válido."""
    db_file = tmp_path / "test_lock.db"
    monkeypatch.setenv("UNIBIKE_DB_PATH", str(db_file))
    monkeypatch.setenv("UNIBIKE_CURRENT_HOUR", "10")
    with TestClient(app) as test_client:
        yield test_client


def _login_and_unlock(client: TestClient) -> tuple[dict[str, str], str]:
    login_res = client.post(
        "/api/auth/sso/login",
        json={"email": "colaborador@velotech.pt", "provider": "google_workspace"},
    )
    assert login_res.status_code == 200
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    unlock_res = client.post(
        "/api/viagens/unlock",
        json={"qr_code": "QR-BIKE-001"},
        headers=headers,
    )
    assert unlock_res.status_code == 201
    return headers, unlock_res.json()["viagem"]["id"]


def test_ct_04_1_encerrar_viagem_em_doca_oficial(client: TestClient) -> None:
    """CT-04.1: Trancamento em doca oficial encerra viagem, liberta e-bike e calcula CO2."""
    headers, viagem_id = _login_and_unlock(client)

    active_res = client.get("/api/viagens/ativa", headers=headers)
    assert active_res.status_code == 200
    assert active_res.json()["id"] == viagem_id

    # Coordenadas exatas da DOCA-02 (Cais Sul)
    lock_res = client.post(
        f"/api/viagens/{viagem_id}/lock",
        json={"doca_destino_id": "DOCA-02", "latitude": 40.6332, "longitude": -8.6594},
        headers=headers,
    )
    assert lock_res.status_code == 200
    data = lock_res.json()
    assert data["cadeado_fechado"] is True
    assert data["elapsed_ms"] < 3000  # RNF-01 (< 3s)
    assert data["ebike_estado"] == "Disponivel"
    assert data["distancia_km"] > 0
    assert data["co2_poupado_kg"] == round(data["distancia_km"] * 0.14, 2)
    assert data["viagem"]["estado"] == "Concluida"
    assert data["viagem"]["doca_destino_id"] == "DOCA-02"

    # Utilizador deixa de ter viagem ativa
    assert client.get("/api/viagens/ativa", headers=headers).status_code == 404

    # e-Bike volta a Disponivel na DOCA-02
    bikes = client.get("/api/ebikes").json()
    bike = next(b for b in bikes if b["id"] == "BIKE-001")
    assert bike["estado"] == "Disponivel"
    assert bike["doca_id"] == "DOCA-02"


def test_ct_04_1_rejeita_fora_de_geofence_ou_viagem_inexistente(
    client: TestClient,
) -> None:
    """BR-04: Impede encerramento fora do raio de geofence da doca (15m) e viagem inválida."""
    headers, viagem_id = _login_and_unlock(client)

    # Coordenadas a > 500 metros da DOCA-02
    far_res = client.post(
        f"/api/viagens/{viagem_id}/lock",
        json={"doca_destino_id": "DOCA-02", "latitude": 40.6400, "longitude": -8.6700},
        headers=headers,
    )
    assert far_res.status_code == 400
    assert "geofence" in far_res.json()["detail"].lower()

    # Viagem continua EmCurso
    assert client.get("/api/viagens/ativa", headers=headers).status_code == 200

    # Viagem inexistente devolve 404
    missing_res = client.post(
        "/api/viagens/VG-NAOEXISTE/lock",
        json={"doca_destino_id": "DOCA-02", "latitude": 40.6332, "longitude": -8.6594},
        headers=headers,
    )
    assert missing_res.status_code == 404

    ui = client.get("/")
    assert 'data-testid="lock-btn"' in ui.text
    assert 'data-testid="ride-summary-panel"' in ui.text
