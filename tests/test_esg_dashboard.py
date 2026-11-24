"""Testes automáticos de aceitação para UC-08.S1 (Dashboard ESG e Exportação)."""

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Cria um cliente HTTP de teste com base de dados SQLite isolada e horário válido."""
    db_file = tmp_path / "test_esg.db"
    monkeypatch.setenv("UNIBIKE_DB_PATH", str(db_file))
    monkeypatch.setenv("UNIBIKE_CURRENT_HOUR", "10")
    with TestClient(app) as test_client:
        yield test_client


def _complete_sample_ride(client: TestClient) -> dict[str, object]:
    login_res = client.post(
        "/api/auth/sso/login",
        json={"email": "colaborador@velotech.pt", "provider": "google_workspace"},
    )
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}
    unlock_res = client.post(
        "/api/viagens/unlock",
        json={"qr_code": "QR-BIKE-001"},
        headers=headers,
    )
    viagem_id = unlock_res.json()["viagem"]["id"]
    lock_res = client.post(
        f"/api/viagens/{viagem_id}/lock",
        json={"doca_destino_id": "DOCA-02", "latitude": 40.6332, "longitude": -8.6594},
        headers=headers,
    )
    assert lock_res.status_code == 200
    return lock_res.json()


def test_ct_08_1_exportar_relatorio_pdf_esg_em_menos_de_5s(client: TestClient) -> None:
    """CT-08.1: Dashboard ESG e exportação PDF/CSV em < 5s com dados agregados anónimos."""
    ride = _complete_sample_ride(client)

    dash_res = client.get("/api/esg/dashboard", params={"organizacao_id": "ORG-VELOTECH"})
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["total_viagens"] == 1
    assert dash["total_km"] == ride["distancia_km"]
    assert dash["total_co2_poupado_kg"] == ride["co2_poupado_kg"]
    assert dash["mensagem_sugestao"] is None
    assert "colaborador@velotech.pt" not in dash_res.text

    start = time.perf_counter()
    pdf_res = client.get(
        "/api/esg/export",
        params={"organizacao_id": "ORG-VELOTECH", "formato": "pdf"},
    )
    elapsed = time.perf_counter() - start

    assert pdf_res.status_code == 200
    assert elapsed < 5.0  # RNF-04
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-1.4")
    assert b"VeloTech Solutions" in pdf_res.content
    assert b"colaborador@velotech.pt" not in pdf_res.content

    csv_res = client.get(
        "/api/esg/export",
        params={"organizacao_id": "ORG-VELOTECH", "formato": "csv"},
    )
    assert csv_res.status_code == 200
    assert "total_co2_poupado_kg" in csv_res.text


def test_ct_08_2_intervalo_sem_viagens_devolve_zeros(client: TestClient) -> None:
    """CT-08.2: Filtro de datas sem viagens apresenta zeros e sugere alargar período."""
    _complete_sample_ride(client)

    empty_res = client.get(
        "/api/esg/dashboard",
        params={
            "organizacao_id": "ORG-VELOTECH",
            "data_inicio": "2020-01-01",
            "data_fim": "2020-12-31",
        },
    )
    assert empty_res.status_code == 200
    data = empty_res.json()
    assert data["total_viagens"] == 0
    assert data["total_km"] == 0.0
    assert data["total_co2_poupado_kg"] == 0.0
    assert "alargar" in data["mensagem_sugestao"].lower()

    ui = client.get("/")
    assert 'data-testid="esg-panel"' in ui.text
    assert 'data-testid="export-pdf-btn"' in ui.text
    assert 'data-testid="esg-empty-msg"' in ui.text
