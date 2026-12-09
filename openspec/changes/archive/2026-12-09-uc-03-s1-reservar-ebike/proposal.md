## Why

Implementa o slice **`UC-03.S1`** (Épico 2 — `SCRUM-75`) da SRS atualizada (`docs/srs/E4b-SRS.md`), permitindo que um utilizador autenticado reserve antecipadamente uma e-bike disponível (`>20%` bateria) durante exatamente `15 minutos` (`CT-03.1`), com cancelamento manual, bloqueio a terceiros e expiração automática que devolve o veículo ao estado `Disponível` (`CT-03.2`).

## What Changes

- **Persistência de reservas (`app/infrastructure/database.py`):** Cria a tabela `reservas` (`id`, `utilizador_id`, `ebike_id`, `estado`, `criada_em`, `expira_em`) e integra limpeza em `reset_and_seed_db`.
- **Serviço de reservas (`app/domain/services.py`):** Implementa `ReservationService` (`RESERVATION_DURATION_MINUTES = 15`) com criação atómica de reserva (`BR-02`, `BR-05`, `BR-06`), consulta com expiração automática (`CT-03.2`), cancelamento antecipado (`A1`) e integração com `RideService.unlock_by_qr` (permite ao titular desbloquear a e-bike reservada e bloqueia terceiros).
- **API REST (`app/api/routes.py`):** Implementa os 3 endpoints contratuais de `docs/api/openapi.yaml`: `POST /api/reservas`, `GET /api/reservas/ativa` e `DELETE /api/reservas/{id}`.
- **UI Web (`app/static/index.html`):** Adiciona botão «Reservar (15 min)» no detalhe de cada doca, cartão de reserva ativa com temporizador decrescente (`[data-testid="active-reservation-card"]`), botão de cancelamento e notificação de expiração (`[data-testid="reservation-expired-notice"]`).
- **Pirâmide de testes (`CT-03.1`, `CT-03.2`):** Testes unitários, Playwright API (`request`) e Playwright E2E (`page`).

## Capabilities

### New Capabilities
- `reserva-ebike`: Reserva antecipada de e-bike por 15 minutos (`CT-03.1`), bloqueio a terceiros, cancelamento manual e expiração automática (`CT-03.2`).

### Modified Capabilities
<!-- Nenhuma capability existente é alterada ao nível de contrato spec neste slice. -->

## Impact

- **Specs:** Nova capability `openspec/specs/reserva-ebike/spec.md` (`ADDED`).
- **Código (`E5 2.3`):** `app/infrastructure/database.py`, `app/domain/services.py`, `app/api/routes.py`, `app/static/index.html`.
- **Testes:** `tests/test_unit_domain.py`, `tests/test_playwright_api.py`, `tests/test_playwright_e2e.py`.
- **Arquitetura:** Compatível com `ADR-001`, `ADR-002` e `docs/api/openapi.yaml` (`0.2.0`).
