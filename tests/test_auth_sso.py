"""Testes automáticos de aceitação para UC-07.S1 (Autenticação Institucional Federada)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.domain.security import decode_jwt_token
from app.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Cria um cliente HTTP de teste com base de dados SQLite isolada por execução."""
    db_file = tmp_path / "test_auth_sso.db"
    monkeypatch.setenv("UNIBIKE_DB_PATH", str(db_file))
    with TestClient(app) as test_client:
        yield test_client


def test_ct_07_1_autenticacao_sso_valida(client: TestClient) -> None:
    """CT-07.1: Utilizador demo e administrador autenticam com email/password e recebem JWT."""
    login_res = client.post(
        "/api/auth/sso/login",
        json={
            "email": "colaborador@velotech.pt",
            "password": "demo123",
            "provider": "google_workspace",
        },
    )
    assert login_res.status_code == 200
    body = login_res.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "user"
    token = body["access_token"]
    assert len(token.split(".")) == 3

    claims = decode_jwt_token(token)
    assert claims["email"] == "colaborador@velotech.pt"
    assert claims["org_id"] == "ORG-VELOTECH"
    assert claims["role"] == "user"

    me_res = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert me_res.status_code == 200
    profile = me_res.json()
    assert profile["email"] == "colaborador@velotech.pt"
    assert profile["organizacao_nome"] == "VeloTech Solutions"
    assert profile["estado"] == "Ativo"
    assert profile["role"] == "user"

    # Conta Admin para Portal B2B / Dashboard ESG
    admin_res = client.post(
        "/api/auth/sso/login",
        json={
            "email": "admin@velotech.pt",
            "password": "admin123",
            "provider": "google_workspace",
        },
    )
    assert admin_res.status_code == 200
    assert admin_res.json()["user"]["role"] == "admin"

    # Password errada deve falhar
    wrong_res = client.post(
        "/api/auth/sso/login",
        json={
            "email": "admin@velotech.pt",
            "password": "errada",
            "provider": "google_workspace",
        },
    )
    assert wrong_res.status_code == 401


def test_ct_07_2_rejeicao_perfil_suspenso(client: TestClient) -> None:
    """CT-07.2: Utilizador com conta institucional suspensa é recusado sem emissão de sessão."""
    res = client.post(
        "/api/auth/sso/login",
        json={"email": "suspenso@velotech.pt", "provider": "entra_id"},
    )
    assert res.status_code == 403
    data = res.json()
    assert "access_token" not in data
    assert "inativa/suspensa" in data["detail"].lower()


def test_ct_07_2_rejeicao_organizacao_inativa_ou_dominio_nao_autorizado(
    client: TestClient,
) -> None:
    """CT-07.2: Organização sem contrato ativo ou domínio comercial é recusada (BR-02)."""
    res_inativa = client.post(
        "/api/auth/sso/login",
        json={"email": "colab@expirada.pt", "provider": "google_workspace"},
    )
    assert res_inativa.status_code == 403
    assert "access_token" not in res_inativa.json()
    assert "inativa/suspensa" in res_inativa.json()["detail"].lower()

    res_externo = client.post(
        "/api/auth/sso/login",
        json={"email": "utilizador@gmail.com", "provider": "google_workspace"},
    )
    assert res_externo.status_code == 403
    assert "access_token" not in res_externo.json()
    assert "não autorizado" in res_externo.json()["detail"].lower()


def test_ct_07_1_protecao_rotas_e_seletores_ui(client: TestClient) -> None:
    """Verifica rejeição de token inválido em /api/auth/me e presença do botão SSO na UI."""
    assert client.get("/api/auth/me").status_code == 401
    assert (
        client.get(
            "/api/auth/me", headers={"Authorization": "Bearer token.invalido.aqui"}
        ).status_code
        == 401
    )

    ui = client.get("/")
    assert ui.status_code == 200
    assert 'data-testid="sso-login-btn"' in ui.text
    assert 'data-testid="sso-password-input"' in ui.text
    assert 'data-testid="admin-gate"' in ui.text
    assert "Entrar com Conta Institucional" in ui.text
