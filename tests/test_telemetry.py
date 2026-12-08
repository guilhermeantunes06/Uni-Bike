"""Testes automáticos de aceitação para UC-06.S1 (Telemetria e Baterias da Frota)."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.infrastructure.database import get_connection
from app.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Cria um cliente HTTP de teste com base de dados SQLite isolada por execução."""
    db_file = tmp_path / "test_telemetry.db"
    monkeypatch.setenv("UNIBIKE_DB_PATH", str(db_file))
    with TestClient(app) as test_client:
        yield test_client


def test_ct_06_1_atualizacao_telemetria_em_tempo_real(client: TestClient) -> None:
    """CT-06.1: Ingestão atualiza GPS/bateria, classifica cores (BR-05) e intervalo <= 30s."""
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO ebikes (id, qr_code, estado, bateria_pct, latitude, longitude, doca_id)
            VALUES ('BIKE-002', 'QR-BIKE-002', 'Disponivel', 40, 40.6310, -8.6580, 'DOCA-01')
            """
        )
        conn.execute(
            """
            INSERT OR REPLACE INTO ebikes (id, qr_code, estado, bateria_pct, latitude, longitude, doca_id)
            VALUES ('BIKE-003', 'QR-BIKE-003', 'Disponivel', 18, 40.6320, -8.6590, 'DOCA-02')
            """
        )
        conn.commit()
    finally:
        conn.close()

    # Pacote Verde (>50%), Fronteira Amarelo (20% -> sem alerta), Vermelho (18% < 20% -> gera alerta BR-05 CR-01)
    r1 = client.post(
        "/api/telemetria",
        json={"ebike_id": "BIKE-001", "bateria_pct": 82, "latitude": 40.6305, "longitude": -8.6576},
    )
    assert r1.status_code == 200
    assert r1.json()["cor_bateria"] == "verde"
    assert r1.json()["alerta_bateria_critica"] is False

    r2 = client.post(
        "/api/telemetria",
        json={"ebike_id": "BIKE-002", "bateria_pct": 20, "latitude": 40.6315, "longitude": -8.6582},
    )
    assert r2.status_code == 200
    assert r2.json()["cor_bateria"] == "amarelo"
    assert r2.json()["alerta_bateria_critica"] is False

    r3 = client.post(
        "/api/telemetria",
        json={"ebike_id": "BIKE-003", "bateria_pct": 18, "latitude": 40.6325, "longitude": -8.6591},
    )
    assert r3.status_code == 200
    assert r3.json()["cor_bateria"] == "vermelho"
    assert r3.json()["alerta_bateria_critica"] is True

    live = client.get("/api/telemetria/live")
    assert live.status_code == 200
    payload = live.json()
    assert payload["refresh_interval_s"] <= 30  # RNF-02
    by_id = {b["id"]: b for b in payload["ebikes"]}
    assert by_id["BIKE-001"]["cor_bateria"] == "verde"
    assert by_id["BIKE-002"]["cor_bateria"] == "amarelo"
    assert by_id["BIKE-003"]["cor_bateria"] == "vermelho"
    assert any(
        a["ebike_id"] == "BIKE-003"
        and a["tipo"] == "BATERIA_CRITICA"
        and "< 20%" in a["mensagem"]
        for a in payload["alertas"]
    )


def test_ct_06_3_detecao_ebike_sem_sinal_apos_2h(client: TestClient) -> None:
    """CT-06.3: e-Bike sem telemetria há >2h transita para 'Sem Sinal / Offline' e gera alerta."""
    old_ts = (datetime.now(UTC) - timedelta(hours=2, minutes=15)).isoformat()
    ingest = client.post(
        "/api/telemetria",
        json={
            "ebike_id": "BIKE-001",
            "bateria_pct": 70,
            "latitude": 40.6303,
            "longitude": -8.6575,
            "timestamp": old_ts,
        },
    )
    assert ingest.status_code == 200

    live = client.get("/api/telemetria/live")
    assert live.status_code == 200
    payload = live.json()
    bike = next(b for b in payload["ebikes"] if b["id"] == "BIKE-001")
    assert bike["estado"] == "Sem Sinal / Offline"
    assert any(
        a["ebike_id"] == "BIKE-001"
        and a["tipo"] == "SEM_SINAL"
        and a["severidade"] == "PRIORITARIA"
        for a in payload["alertas"]
    )

    ui = client.get("/")
    assert 'data-testid="telemetry-panel"' in ui.text
    assert 'data-testid="telemetry-alerts"' in ui.text
