## 1. Persistência, Domínio e API (`UC-03.S1`)

- [x] 1.1 Criar tabela `reservas` em `app/infrastructure/database.py` e limpeza em `reset_and_seed_db`; verificar via `init_db` e `reset_and_seed_db`.
- [x] 1.2 Implementar `ReservationService` (`RESERVATION_DURATION_MINUTES = 15`, criar, consultar com expiração automática e cancelar) em `app/domain/services.py` e integrar verificação de titularidade de reserva em `RideService.unlock_by_qr`; verificar com teste unitário.
- [x] 1.3 Expor `POST /api/reservas`, `GET /api/reservas/ativa` e `DELETE /api/reservas/{id}` em `app/api/routes.py` conforme `docs/api/openapi.yaml` e verificar `ruff check app tests` e `mypy app`.

## 2. Interface Web (`app/static/index.html`)

- [x] 2.1 Adicionar botão «Reservar (15 min)» no detalhe da doca (`[data-testid="reserve-bike-btn-<ID>"]`), cartão de reserva ativa (`[data-testid="active-reservation-card"]`, `[data-testid="reservation-timer"]`, `[data-testid="cancel-reservation-btn"]`, `[data-testid="simulate-expire-reservation-btn"]`) e aviso de expiração (`[data-testid="reservation-expired-notice"]`); verificar via Playwright E2E.

## 3. Verificação e Testes (`CT-03.1`, `CT-03.2`)

- [x] 3.1 Adicionar teste unitário em `tests/test_unit_domain.py` validando a duração exata de `15 minutos` (`RESERVATION_DURATION_MINUTES == 15`) e deteção de expiração de reserva (`UC-03.S1`).
- [x] 3.2 Adicionar testes Playwright API (`request`) com `CT-03.1` e `CT-03.2` no título em `tests/test_playwright_api.py` (criar reserva 15 min, bloqueio a outro utilizador, cancelamento e expiração automática revertendo e-bike para `Disponivel`).
- [x] 3.3 Adicionar teste Playwright E2E (`page`) com `CT-03.1` e `CT-03.2` no título em `tests/test_playwright_e2e.py` (abrir doca, clicar em «Reservar (15 min)», validar temporizador de 15 min, simular expiração e validar notificação e retorno a `Disponivel`).
- [x] 3.4 Executar toda a pipeline (`compileall`, `ruff check`, `mypy`, `openspec validate --all --strict`, `pytest -v`) e confirmar 0 erros antes da aprovação final e do arquivo.
