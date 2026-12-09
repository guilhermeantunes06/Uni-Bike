## 1. Domínio e API REST (`UC-01.S3`)

- [x] 1.1 Estender `DomainError` com `extra` opcional e implementar `RideService.select_nearest_candidate` + `RideService.find_nearest_functional_ebike` em `app/domain/services.py`, anexando `sugestao_ebike` nas recusas de desbloqueio (bateria `<= 20%`, manutenção/indisponível ou reservada por outro); verificar com teste unitário.
- [x] 1.2 Atualizar `POST /api/viagens/unlock` em `app/api/routes.py` para devolver `JSONResponse` com `detail` e `sugestao_ebike` quando presente; verificar `ruff check app tests` e `mypy app`.

## 2. Interface Web (`app/static/index.html`)

- [x] 2.1 Adicionar no ecrã `#screen-qr` o cartão de sugestão `[data-testid="unlock-suggestion-box"]` e o botão `[data-testid="use-suggested-bike-btn"]` para adotar a e-bike funcional mais próxima; verificar via Playwright E2E `CT-01.3`.

## 3. Verificação e Testes (`CT-01.3`)

- [x] 3.1 Adicionar teste unitário em `tests/test_unit_domain.py` para `RideService.select_nearest_candidate` (distância mais próxima e desempate por maior bateria).
- [x] 3.2 Adicionar teste Playwright API (`request`) com `CT-01.3` no título em `tests/test_playwright_api.py` (e-bike com bateria `12%` e e-bike reservada por outro devolvem `400` + `sugestao_ebike` funcional mais próxima, mantendo cadeado trancado), preservando `CT-01.1` e `CT-01.2`.
- [x] 3.3 Adicionar teste Playwright E2E (`page`) com `CT-01.3` no título em `tests/test_playwright_e2e.py` (bateria `12%` na `BIKE-001` -> erro visível + `[data-testid="unlock-suggestion-box"]` sugere `BIKE-002` -> clicar em `[data-testid="use-suggested-bike-btn"]` -> desbloquear `BIKE-002` com sucesso).
- [x] 3.4 Executar toda a pipeline (`compileall`, `ruff check`, `mypy`, `openspec validate --all --strict`, `pytest -v`) e confirmar 0 erros.
