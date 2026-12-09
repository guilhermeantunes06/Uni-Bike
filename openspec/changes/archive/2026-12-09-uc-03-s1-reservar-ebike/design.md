## Context

Veja-se `proposal.md` para o enquadramento de `UC-03.S1` (`SCRUM-75`). Os endpoints `POST /api/reservas`, `GET /api/reservas/ativa` e `DELETE /api/reservas/{id}` já se encontram contratualizados em `docs/api/openapi.yaml` (`0.2.0`).

## Goals / Non-Goals

**Goals:**
- Garantir duração exata de `15 minutos` (`ReservationService.RESERVATION_DURATION_MINUTES = 15`) com cálculo determinístico da expiração.
- Expirar automaticamente reservas vencidas sempre que se consultam docas, reservas ativas ou se inicia uma reserva/desbloqueio, revertendo a e-bike para `Disponivel`.
- Suportar simulação determinística de expiração em ambiente de teste/demo (`simular_expiracao=true` fora de produção) sem endpoints extra fora do contrato (`RT-01`).

**Non-Goals:**
- Não inclui renovação/extensão de reserva nem cobrança pela reserva.

## Decisions

### Módulos e Endpoints Afetados (E5 2.3)
- **Infraestrutura (`app/infrastructure/database.py`):** Tabela `reservas (id, utilizador_id, ebike_id, estado, criada_em, expira_em)` com FKs para `utilizadores` e `ebikes`; limpar `reservas` em `reset_and_seed_db`.
- **Lógica de Domínio (`app/domain/services.py`):**
  - `ReservationError(DomainError)` e `ReservationService`:
    - `RESERVATION_DURATION_MINUTES = 15`
    - `expire_overdue_reservations(reference_time)`
    - `create_reservation(utilizador_id, ebike_id)`
    - `get_active_reservation(utilizador_id, simular_expiracao=False)`
    - `cancel_reservation(utilizador_id, reserva_id)`
  - `RideService.unlock_by_qr`: expira reservas vencidas antes de validar disponibilidade; se a e-bike estiver `Reservada` pelo próprio `utilizador_id`, permite o desbloqueio e marca a reserva como `Consumida`; caso contrário recusa (`400`).
- **API REST (`app/api/routes.py`):** `POST /api/reservas` (`201`), `GET /api/reservas/ativa` (`200`/`404`) e `DELETE /api/reservas/{id}` (`200`).
- **UI Web (`app/static/index.html`):**
  - Botão `[data-testid="reserve-bike-btn-<BIKE-ID>"]` no detalhe de cada doca.
  - Painel `[data-testid="active-reservation-card"]` com temporizador `[data-testid="reservation-timer"]`, botão cancelar `[data-testid="cancel-reservation-btn"]` e botão de teste/demo `[data-testid="simulate-expire-reservation-btn"]`.
  - Banner `[data-testid="reservation-expired-notice"]` quando a reserva expira.

### ADR Aplicáveis
- **`ADR-001`:** FastAPI + SQLite + HTML/CSS/JS.
- **`ADR-002`:** Pirâmide de testes (unitário + Playwright API + Playwright E2E) com `CT-03.1` e `CT-03.2`.

## Risks / Trade-offs

- **Consistência entre reserva e desbloqueio simultâneo:** → *Mitigação:* Transação SQLite `BEGIN IMMEDIATE` em `create_reservation` e `unlock_by_qr` com verificação `WHERE id = ? AND estado = 'Disponivel'`.
