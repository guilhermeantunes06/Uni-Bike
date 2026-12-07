## Why

Implementa o pedido de alteração aprovado **`CR-01`** registado em `docs/cr/CR-01.md` e refletido na SRS atualizada (`docs/srs/E4b-SRS.md`: `UC-06`, `UC-04`, `BR-05 [CR-01]`, `BR-07 [CR-01]`, `CT-06.1 [CR-01]` e `CT-04.3 [CR-01]`).

## What Changes

- **Limiar de bateria crítica (`BR-05 [CR-01]` em `UC-06.S1`):** O disparo automático de alerta de recolha/recarga na ingestão de telemetria (`POST /api/telemetria`) e consola operacional (`GET /api/telemetria/live`) sobe de `< 15%` para **`< 20%`**, alinhando-se com o limiar visual vermelho (`< 20%`) e o impedimento de aluguer (`<= 20%`).
- **Limite máximo de sessão contínua (`BR-07 [CR-01]` em `UC-04.S1`):** A duração máxima permitida por viagem contínua passa de `120 minutos` para **`90 minutos`**. Viagens em curso ou encerradas com duração acumulada `> 90 minutos` passam a sinalizar `limite_sessao_excedido = true`, apresentar aviso explícito na interface do utilizador e registar um alerta operacional (`LIMITE_SESSAO_EXCEDIDO`) na consola da frota.
- **Testes de regressão e novos testes Playwright:** Atualização de `CT-06.1` (fronteira `19%` vs `20%`) e adição de testes unitários, Playwright API (`request`) e Playwright E2E (`page`) para `CT-04.3` (fronteira `90 min` vs `95 min`).

## Capabilities

### New Capabilities
<!-- Nenhuma nova capability: CR-01 modifica duas capabilities existentes do 1.º incremento. -->

### Modified Capabilities
- `telemetria-frota`: Atualiza `UC-06.S1` (`CT-06.1 [CR-01]`) para gerar alerta automático de recolha/bateria crítica quando `bateria_pct < 20%` (mantendo integralmente `CT-06.3`).
- `encerramento-viagem`: Atualiza `UC-04.S1` para aplicar o limite máximo de sessão contínua de `90 minutos` (`BR-07 [CR-01]`) com o novo cenário `CT-04.3 [CR-01]` (mantendo integralmente `CT-04.1`).

## Impact

- **Specs:** `openspec/specs/telemetria-frota/spec.md` e `openspec/specs/encerramento-viagem/spec.md` (via deltas `## MODIFIED Requirements`).
- **Código (`E5 2.3`):** `app/domain/services.py` (`TelemetryService`, `RideService`), `app/api/routes.py` (`GET /api/viagens/ativa`, `POST /api/viagens/{id}/lock`, `POST /api/telemetria`), `app/static/index.html` (aviso visual de limite de 90 min e alertas operacionais).
- **Testes:** `tests/test_telemetry.py`, `tests/test_unit_domain.py`, `tests/test_playwright_api.py`, `tests/test_playwright_e2e.py`.
- **Arquitetura:** Compatível com `ADR-001` e `ADR-002`; sem novo ADR necessário.
