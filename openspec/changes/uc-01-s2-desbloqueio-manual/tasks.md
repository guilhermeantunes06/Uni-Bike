## 1. Persistência, Domínio e API (`UC-01.S2`)

- [ ] 1.1 Adicionar coluna `codigo_manual` à tabela `ebikes` em `app/infrastructure/database.py` (com migração idempotente e seed `MAN-001`..`MAN-004`) e verificar via `reset_and_seed_db`.
- [ ] 1.2 Estender `RideService.unlock_by_qr` (e helper `normalize_manual_code`) em `app/domain/services.py` e `UnlockRideRequest` em `app/api/routes.py` (`POST /api/viagens/unlock`) para suportar `codigo_manual` opcional em alternativa a `qr_code`; verificar com `mypy app` e `ruff check app tests`.

## 2. Interface Web (`app/static/index.html`)

- [ ] 2.1 Adicionar no ecrã `#screen-qr` o fluxo «Inserir código manualmente» (`[data-testid="toggle-manual-code-btn"]`, `[data-testid="manual-code-input"]`, `[data-testid="unlock-manual-btn"]`) que invoca `POST /api/viagens/unlock` com `codigo_manual` e transita para viagem ativa; verificar via Playwright E2E `CT-01.2`.

## 3. Verificação e Testes (`CT-01.2`)

- [ ] 3.1 Adicionar teste unitário em `tests/test_unit_domain.py` para `RideService.normalize_manual_code` e verificar com `pytest tests/test_unit_domain.py`.
- [ ] 3.2 Adicionar teste Playwright API (`request`) com `CT-01.2` no título em `tests/test_playwright_api.py` (desbloqueio válido com `MAN-001` e `man-001`, e rejeição de código manual inexistente `404`), preservando `CT-01.1`; verificar com `pytest -k "ct_01"`.
- [ ] 3.3 Adicionar teste Playwright E2E (`page`) com `CT-01.2` no título em `tests/test_playwright_e2e.py` (clicar em «Inserir código manualmente», preencher `MAN-001`, desbloquear e validar ecrã de viagem ativa com `BIKE-001`); verificar com `pytest -k "ct_01"`.
- [ ] 3.4 Executar toda a pipeline (`compileall`, `ruff check`, `mypy`, `openspec validate --all --strict`, `pytest -v`) e confirmar 0 erros.
