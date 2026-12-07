"""Nível 3 (Pirâmide de Testes): Testes End-to-End de UI em browser Chromium via Playwright (1.º Incremento)."""

from __future__ import annotations

from playwright.sync_api import APIRequestContext, Page, expect


def test_ct_07_1_ct_07_2_playwright_e2e_login_sso_e_rejeicao(page: Page, reset_live_db: str) -> None:
    """CT-07.1 & CT-07.2 (E2E UI): Rejeição de conta suspensa e autenticação SSO válida no ecrã mobile."""
    page.goto(reset_live_db)
    expect(page.get_by_test_id("app-title")).to_be_visible()

    # CT-07.2: Conta suspensa exibe erro visível na UI
    page.get_by_test_id("sso-email-input").fill("suspenso@velotech.pt")
    page.get_by_test_id("sso-password-input").fill("demo123")
    page.get_by_test_id("sso-login-btn").click()
    expect(page.get_by_test_id("auth-error")).to_be_visible()
    expect(page.get_by_test_id("auth-error")).to_contain_text("suspens", ignore_case=True)

    # CT-07.1: Conta institucional válida entra no ecrã principal do viajante
    page.get_by_test_id("sso-email-input").fill("colaborador@velotech.pt")
    page.get_by_test_id("sso-password-input").fill("demo123")
    page.get_by_test_id("sso-login-btn").click()
    expect(page.get_by_test_id("auth-status")).to_contain_text("César Carvalho")
    expect(page.get_by_test_id("home-map")).to_be_visible()


def test_ct_01_1_ct_04_1_playwright_e2e_fluxo_completo_viagem_mobile(
    page: Page, reset_live_db: str
) -> None:
    """CT-01.1 & CT-04.1 (E2E UI): Login -> Desbloqueio QR -> Viagem Ativa -> Encerrar em Doca -> Resumo ESG."""
    page.goto(reset_live_db)

    # Autenticar colaborador
    page.get_by_test_id("sso-email-input").fill("colaborador@velotech.pt")
    page.get_by_test_id("sso-password-input").fill("demo123")
    page.get_by_test_id("sso-login-btn").click()
    expect(page.get_by_test_id("open-qr-btn")).to_be_visible()

    # CT-01.1: Abrir leitor QR e desbloquear QR-BIKE-001
    page.get_by_test_id("open-qr-btn").click()
    page.get_by_test_id("qr-code-input").fill("QR-BIKE-001")
    page.get_by_test_id("unlock-btn").click()

    expect(page.get_by_test_id("active-ride-panel")).to_be_visible()
    expect(page.get_by_test_id("active-ride-bike")).to_have_text("BIKE-001")
    expect(page.get_by_test_id("ride-timer")).to_be_visible()

    # CT-04.1: Encerrar viagem em doca oficial (Cais Sul - DOCA-02)
    page.get_by_test_id("lock-btn").click()
    expect(page.get_by_test_id("ride-summary-panel")).to_be_visible()
    expect(page.get_by_test_id("summary-co2")).to_contain_text("CO₂")
    expect(page.get_by_test_id("summary-distance")).to_contain_text("km")


def test_ct_06_1_playwright_e2e_consola_telemetria_frota_b2b(
    page: Page, api_request: APIRequestContext, reset_live_db: str
) -> None:
    """CT-06.1 (E2E UI): Portal B2B Admin apresenta frota com cores de bateria e alertas críticos."""
    # Ingerir bateria crítica via API para aparecer alerta na consola
    tel_resp = api_request.post(
        "/api/telemetria",
        data={"ebike_id": "BIKE-002", "bateria_pct": 12, "latitude": 40.6310, "longitude": -8.6580},
    )
    assert tel_resp.status == 200

    page.goto(reset_live_db)
    page.get_by_test_id("mode-b2b-btn").click()
    expect(page.get_by_test_id("admin-gate")).to_be_visible()

    page.get_by_test_id("admin-email-input").fill("admin@velotech.pt")
    page.get_by_test_id("admin-password-input").fill("admin123")
    page.get_by_test_id("admin-login-btn").click()
    expect(page.get_by_test_id("b2b-shell")).to_be_visible()

    # Mudar para aba Frota & Telemetria
    page.get_by_test_id("tab-fleet-btn").click()
    expect(page.get_by_test_id("telemetry-panel")).to_be_visible()
    expect(page.get_by_test_id("bike-row-BIKE-002")).to_contain_text("12%")
    expect(page.get_by_test_id("bike-row-BIKE-002")).to_contain_text("vermelho")
    expect(page.get_by_test_id("telemetry-alerts")).to_contain_text("Bateria crítica")
    expect(page.get_by_test_id("telemetry-alerts")).to_contain_text("12%")


def test_ct_08_1_ct_08_2_playwright_e2e_dashboard_esg_e_filtro_vazio(
    page: Page, reset_live_db: str
) -> None:
    """CT-08.1 & CT-08.2 (E2E UI): Dashboard ESG exibe KPIs, botões de exportação e mensagem para período vazio."""
    page.goto(reset_live_db)
    page.get_by_test_id("mode-b2b-btn").click()
    page.get_by_test_id("admin-email-input").fill("admin@velotech.pt")
    page.get_by_test_id("admin-password-input").fill("admin123")
    page.get_by_test_id("admin-login-btn").click()
    expect(page.get_by_test_id("esg-panel")).to_be_visible()

    # Botões de exportação PDF e CSV disponíveis (CT-08.1)
    expect(page.get_by_test_id("export-pdf-btn")).to_be_visible()
    expect(page.get_by_test_id("export-csv-btn")).to_be_visible()

    # CT-08.2: Filtro de datas sem viagens apresenta zeros e mensagem de sugestão
    page.get_by_test_id("esg-start-date").fill("2030-01-01")
    page.get_by_test_id("esg-end-date").fill("2030-01-31")
    page.get_by_test_id("esg-filter-btn").click()

    expect(page.get_by_test_id("esg-rides-total")).to_have_text("0")
    expect(page.get_by_test_id("esg-empty-msg")).to_be_visible()
    expect(page.get_by_test_id("esg-empty-msg")).to_contain_text("alargar")
