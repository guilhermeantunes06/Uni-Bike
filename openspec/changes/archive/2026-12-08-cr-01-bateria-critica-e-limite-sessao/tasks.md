## 1. Domínio e API REST (`CR-01`: `BR-05` e `BR-07`)

- [x] 1.1 Atualizar `TelemetryService.ingest_telemetry` em `app/domain/services.py` para usar `CRITICAL_BATTERY_THRESHOLD_PCT = 20` (`BR-05 [CR-01]`), disparando alerta `BATERIA_CRITICA` para `bateria_pct < 20`, e verificar que `pytest -k "ct_06_1"` valida a fronteira `19%` vs `20%`.
- [x] 1.2 Implementar validação de limite máximo de sessão contínua (`MAX_CONTINUOUS_RIDE_MINUTES = 90`, `BR-07 [CR-01]`) em `RideService.get_active_ride` e `RideService.lock_and_end_ride` (`app/domain/services.py`), devolvendo `duracao_min`, `limite_sessao_min`, `limite_sessao_excedido` e `aviso_limite_sessao` e registando alerta operacional `LIMITE_SESSAO_EXCEDIDO` sem duplicação; verificar com testes unitários e API `CT-04.3`.
- [x] 1.3 Atualizar `app/api/routes.py` (`GET /api/viagens/ativa`, `POST /api/viagens/{id}/lock`, `POST /api/telemetria`) para propagar os campos `CR-01` e aceitar `duracao_simulada_min` opcional fora de produção (`RT-01`), verificando `mypy app` e `ruff check app tests`.

## 2. Interface Web (`app/static/index.html`)

- [x] 2.1 Expor no ecrã de viagem ativa e no resumo de encerramento o indicador do limite máximo de `90 min (BR-07)`, o banner de aviso `[data-testid="session-limit-warning"]` / `[data-testid="summary-session-warning"]` e o controlo de simulação de sessão prolongada `[data-testid="simulate-overtime-btn"]`, verificando via Playwright E2E `CT-04.3`.

## 3. Verificação e Testes (Pirâmide Unitário + Playwright API + E2E)

- [x] 3.1 Atualizar os testes unitários (`tests/test_unit_domain.py`) para validar `BR-05 [CR-01]` (`< 20%`) e `BR-07 [CR-01]` (`90 min` dentro do limite vs `91/95 min` excedido) e confirmar execução verde com `pytest tests/test_unit_domain.py`.
- [x] 3.2 Atualizar os testes `CT-06.1` (`tests/test_telemetry.py`, `tests/test_playwright_api.py`, `tests/test_playwright_e2e.py`) para verificar que `18%` / `19%` gera alerta crítico (`< 20%`) e `20%` não gera alerta, preservando `CT-06.3`, confirmando execução verde com `pytest -k "ct_06"`.
- [x] 3.3 Adicionar testes Playwright API (`request`) e Playwright E2E (`page`) com o ID `CT-04.3` no título em `tests/test_playwright_api.py` e `tests/test_playwright_e2e.py` (preservando `CT-04.1`) validando o aviso de limite de `90 min` e o alerta operacional `LIMITE_SESSAO_EXCEDIDO` em `/api/telemetria/live`, confirmando execução verde com `pytest -k "ct_04"`.
- [x] 3.4 Executar toda a pipeline de qualidade (`compileall`, `ruff check`, `mypy`, `openspec validate --all --strict`, `pytest -v`) e confirmar 0 erros antes do Pull Request e do arquivo.
