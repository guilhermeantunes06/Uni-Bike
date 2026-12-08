## 1. Domínio e API REST (`UC-04.S2`)

- [x] 1.1 Adicionar `OUT_OF_DOCK_PENALTY_EUR = 10.0` e lógica de encerramento forçado fora de doca (`forcar_fora_doca=True`) em `RideService.lock_and_end_ride` (`app/domain/services.py`), colocando a e-bike em `Recolha Urgente` e gerando alerta `ABANDONO_FORA_DOCA`; verificar com teste unitário.
- [x] 1.2 Adicionar `forcar_fora_doca: bool = False` a `LockRideRequest` em `app/api/routes.py` (`POST /api/viagens/{id}/lock`) e verificar `ruff check app tests` e `mypy app`.

## 2. Interface Web (`app/static/index.html`)

- [x] 2.1 Exibir confirmação de encerramento forçado fora de doca (`[data-testid="force-lock-box"]`, `[data-testid="force-lock-penalty-btn"]`) após recusa `BR-04` e apresentar aviso de penalização `[data-testid="summary-penalty-warning"]` no resumo de viagem; verificar via Playwright E2E `CT-04.2`.

## 3. Verificação e Testes (`CT-04.2`)

- [x] 3.1 Adicionar teste unitário em `tests/test_unit_domain.py` para `RideService.compute_out_of_dock_penalty` e verificar com `pytest tests/test_unit_domain.py`.
- [x] 3.2 Adicionar teste Playwright API (`request`) com `CT-04.2` no título em `tests/test_playwright_api.py` (recusa `400` normal fora de geofence + encerramento forçado `forcar_fora_doca=True` com `penalizacao_eur == 10.0`, `ebike_estado == "Recolha Urgente"` e alerta `ABANDONO_FORA_DOCA` em `/api/telemetria/live`), preservando `CT-04.1` e `CT-04.3`.
- [x] 3.3 Adicionar teste Playwright E2E (`page`) com `CT-04.2` no título em `tests/test_playwright_e2e.py` (selecionar opção "Fora do Cais", ver erro `BR-04`, clicar em `[data-testid="force-lock-penalty-btn"]` e validar `[data-testid="summary-penalty-warning"]` e alerta na API).
- [x] 3.4 Executar toda a pipeline (`compileall`, `ruff check`, `mypy`, `openspec validate --all --strict`, `pytest -v`) e confirmar 0 erros.
