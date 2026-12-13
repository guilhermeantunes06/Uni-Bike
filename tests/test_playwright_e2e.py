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
    expect(page.get_by_test_id("auth-status")).to_contain_text("Utilizador Demo")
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


def test_ct_04_3_playwright_e2e_limite_sessao_90_min_e_alerta_frota(
    page: Page, api_request: APIRequestContext, reset_live_db: str
) -> None:
    """CT-04.3 [CR-01] (E2E UI): Sessão > 90 min exibe aviso ao utilizador e regista alerta na consola."""
    page.goto(reset_live_db)
    page.get_by_test_id("sso-email-input").fill("colaborador@velotech.pt")
    page.get_by_test_id("sso-password-input").fill("demo123")
    page.get_by_test_id("sso-login-btn").click()

    page.get_by_test_id("open-qr-btn").click()
    page.get_by_test_id("qr-code-input").fill("QR-BIKE-001")
    page.get_by_test_id("unlock-btn").click()
    expect(page.get_by_test_id("active-ride-panel")).to_be_visible()

    # Simular sessão contínua > 90 min (95 min)
    page.get_by_test_id("simulate-overtime-btn").click()
    expect(page.get_by_test_id("session-limit-warning")).to_be_visible()
    expect(page.get_by_test_id("session-limit-warning")).to_contain_text("90 min")

    # Encerrar viagem e confirmar aviso no resumo
    page.get_by_test_id("lock-btn").click()
    expect(page.get_by_test_id("ride-summary-panel")).to_be_visible()
    expect(page.get_by_test_id("summary-session-warning")).to_be_visible()
    expect(page.get_by_test_id("summary-session-warning")).to_contain_text("BR-07")

    # Confirmar alerta operacional na consola de telemetria
    live = api_request.get("/api/telemetria/live")
    assert live.status == 200
    assert any(
        a["ebike_id"] == "BIKE-001" and a["tipo"] == "LIMITE_SESSAO_EXCEDIDO"
        for a in live.json()["alertas"]
    )


def test_ct_06_1_playwright_e2e_consola_telemetria_frota_b2b(
    page: Page, api_request: APIRequestContext, reset_live_db: str
) -> None:
    """CT-06.1 [CR-01] (E2E UI): Portal B2B Admin exibe frota e alerta crítico para bateria < 20% (18%)."""
    # Ingerir bateria crítica de 18% (< 20%, CR-01) via API
    tel_resp = api_request.post(
        "/api/telemetria",
        data={"ebike_id": "BIKE-002", "bateria_pct": 18, "latitude": 40.6310, "longitude": -8.6580},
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
    expect(page.get_by_test_id("bike-row-BIKE-002")).to_contain_text("18%")
    expect(page.get_by_test_id("bike-row-BIKE-002")).to_contain_text("vermelho")
    expect(page.get_by_test_id("telemetry-alerts")).to_contain_text("Bateria crítica")
    expect(page.get_by_test_id("telemetry-alerts")).to_contain_text("18% < 20%")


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


def test_ct_02_1_ct_02_2_playwright_e2e_mapa_gps_desativado_e_pesquisa(
    page: Page, reset_live_db: str
) -> None:
    """CT-02.1 & CT-02.2 (E2E UI): Mapa com vagas livres, aviso GPS desativado e pesquisa manual por doca."""
    page.goto(reset_live_db)
    page.get_by_test_id("sso-email-input").fill("colaborador@velotech.pt")
    page.get_by_test_id("sso-password-input").fill("demo123")
    page.get_by_test_id("sso-login-btn").click()
    expect(page.get_by_test_id("home-map")).to_be_visible()

    # CT-02.1: Ambas as docas visíveis com contagem de disponíveis e vagas livres
    expect(page.get_by_test_id("mobile-doca-card-DOCA-01")).to_contain_text("2 disponíveis")
    expect(page.get_by_test_id("mobile-doca-card-DOCA-01")).to_contain_text("vagas livres")
    expect(page.get_by_test_id("mobile-doca-card-DOCA-02")).to_be_visible()

    # CT-02.2: Simular GPS desativado -> aviso visível -> pesquisar manualmente "Cais Sul"
    page.get_by_test_id("toggle-gps-btn").click()
    expect(page.get_by_test_id("gps-disabled-notice")).to_be_visible()
    expect(page.get_by_test_id("gps-disabled-notice")).to_contain_text("GPS desativado")

    page.get_by_test_id("dock-search-input").fill("Cais Sul")
    page.get_by_test_id("dock-search-btn").click()
    expect(page.get_by_test_id("mobile-doca-card-DOCA-02")).to_be_visible()
    expect(page.get_by_test_id("mobile-doca-card-DOCA-01")).to_have_count(0)

    # Abrir detalhe da doca filtrada
    page.get_by_test_id("mobile-doca-card-DOCA-02").click()
    expect(page.get_by_test_id("dock-detail-panel")).to_be_visible()
    expect(page.get_by_test_id("dock-detail-panel")).to_contain_text("Cais Sul")
    expect(page.get_by_test_id("dock-bike-BIKE-003")).to_be_visible()


def test_ct_01_2_playwright_e2e_desbloqueio_codigo_manual(
    page: Page, reset_live_db: str
) -> None:
    """CT-01.2 (E2E UI): Fallback manual de código alfanumérico (MAN-001) inicia viagem ativa."""
    page.goto(reset_live_db)
    page.get_by_test_id("sso-email-input").fill("colaborador@velotech.pt")
    page.get_by_test_id("sso-password-input").fill("demo123")
    page.get_by_test_id("sso-login-btn").click()

    page.get_by_test_id("open-qr-btn").click()
    page.get_by_test_id("toggle-manual-code-btn").click()
    expect(page.get_by_test_id("manual-code-section")).to_be_visible()

    page.get_by_test_id("manual-code-input").fill("MAN-001")
    page.get_by_test_id("unlock-manual-btn").click()

    expect(page.get_by_test_id("active-ride-panel")).to_be_visible()
    expect(page.get_by_test_id("active-ride-bike")).to_have_text("BIKE-001")


def test_ct_04_2_playwright_e2e_abandono_fora_doca_penalizacao(
    page: Page, api_request: APIRequestContext, reset_live_db: str
) -> None:
    """CT-04.2 (E2E UI): Recusa fora do cais exibe opção de penalização 10 EUR e regista recolha urgente."""
    page.goto(reset_live_db)
    page.get_by_test_id("sso-email-input").fill("colaborador@velotech.pt")
    page.get_by_test_id("sso-password-input").fill("demo123")
    page.get_by_test_id("sso-login-btn").click()

    page.get_by_test_id("open-qr-btn").click()
    page.get_by_test_id("qr-code-input").fill("QR-BIKE-001")
    page.get_by_test_id("unlock-btn").click()
    expect(page.get_by_test_id("active-ride-panel")).to_be_visible()

    # Selecionar opção "Fora do Cais" e tentar encerramento normal
    page.get_by_test_id("lock-dock-select").select_option("DOCA-02|40.6400|-8.6700")
    page.get_by_test_id("lock-btn").click()
    expect(page.get_by_test_id("lock-error")).to_be_visible()
    expect(page.get_by_test_id("force-lock-box")).to_be_visible()

    # Confirmar encerramento forçado com penalização de 10,00 EUR
    page.get_by_test_id("force-lock-penalty-btn").click()
    expect(page.get_by_test_id("ride-summary-panel")).to_be_visible()
    expect(page.get_by_test_id("summary-penalty-warning")).to_be_visible()
    expect(page.get_by_test_id("summary-penalty-warning")).to_contain_text("10.00")

    live = api_request.get("/api/telemetria/live")
    assert any(
        a["ebike_id"] == "BIKE-001" and a["tipo"] == "ABANDONO_FORA_DOCA"
        for a in live.json()["alertas"]
    )


def test_ct_03_1_ct_03_2_playwright_e2e_reservar_ebike_e_expiracao(
    page: Page, reset_live_db: str
) -> None:
    """CT-03.1 & CT-03.2 (E2E UI): Reservar e-bike por 15 min, temporizador ativo e notificação de expiração."""
    page.goto(reset_live_db)
    page.get_by_test_id("sso-email-input").fill("colaborador@velotech.pt")
    page.get_by_test_id("sso-password-input").fill("demo123")
    page.get_by_test_id("sso-login-btn").click()

    # Abrir detalhe de Cais Norte e reservar BIKE-001
    page.get_by_test_id("mobile-doca-card-DOCA-01").click()
    expect(page.get_by_test_id("dock-detail-panel")).to_be_visible()
    page.get_by_test_id("reserve-bike-btn-BIKE-001").click()

    # CT-03.1: Cartão de reserva ativa com temporizador de 15 minutos
    expect(page.get_by_test_id("active-reservation-card")).to_be_visible()
    expect(page.get_by_test_id("reservation-bike-id")).to_have_text("BIKE-001")
    timer_text = page.get_by_test_id("reservation-timer").inner_text()
    assert timer_text.startswith("15:") or timer_text.startswith("14:")
    expect(page.get_by_test_id("mobile-doca-card-DOCA-01")).to_contain_text("1 disponíveis")

    # CT-03.2: Expiração automática após 15 minutos devolve e-bike a Disponivel e notifica utilizador
    page.get_by_test_id("simulate-expire-reservation-btn").click()
    expect(page.get_by_test_id("reservation-expired-notice")).to_be_visible()
    expect(page.get_by_test_id("reservation-expired-notice")).to_contain_text("expirada")
    expect(page.get_by_test_id("mobile-doca-card-DOCA-01")).to_contain_text("2 disponíveis")


def test_ct_01_3_playwright_e2e_bateria_critica_sugestao_alternativa(
    page: Page, api_request: APIRequestContext, reset_live_db: str
) -> None:
    """CT-01.3 (E2E UI): Desbloqueio de e-bike com 12% bateria exibe aviso e sugere e-bike funcional mais próxima."""
    tel = api_request.post(
        "/api/telemetria",
        data={"ebike_id": "BIKE-001", "bateria_pct": 12, "latitude": 40.6303, "longitude": -8.6575},
    )
    assert tel.status == 200

    page.goto(reset_live_db)
    page.get_by_test_id("sso-email-input").fill("colaborador@velotech.pt")
    page.get_by_test_id("sso-password-input").fill("demo123")
    page.get_by_test_id("sso-login-btn").click()

    page.get_by_test_id("open-qr-btn").click()
    page.get_by_test_id("qr-code-input").fill("QR-BIKE-001")
    page.get_by_test_id("unlock-btn").click()

    # Recusa visível + caixa de sugestão com BIKE-002
    expect(page.get_by_test_id("unlock-error")).to_be_visible()
    expect(page.get_by_test_id("unlock-suggestion-box")).to_be_visible()
    expect(page.get_by_test_id("unlock-suggestion-box")).to_contain_text("BIKE-002")

    # Adotar sugestão em 1 clique e iniciar viagem com BIKE-002
    page.get_by_test_id("use-suggested-bike-btn").click()
    page.get_by_test_id("unlock-btn").click()
    expect(page.get_by_test_id("active-ride-panel")).to_be_visible()
    expect(page.get_by_test_id("active-ride-bike")).to_have_text("BIKE-002")
