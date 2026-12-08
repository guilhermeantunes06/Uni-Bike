## Why

Implementa o slice **`UC-04.S2`** (Épico 2 — `SCRUM-76`) da SRS atualizada (`docs/srs/E4b-SRS.md`), garantindo que tentativas de encerramento fora do raio de geofencing de uma doca oficial (`> 15m`, `BR-04`) são recusadas em modo normal e, caso o utilizador confirme o encerramento forçado / abandono fora de zona, aplicam penalização de `10,00 €`, sinalizam infração e geram alerta de recolha urgente na consola da frota (`CT-04.2`).

## What Changes

- **Encerramento forçado fora de doca (`app/domain/services.py` e `app/api/routes.py`):** Estende `POST /api/viagens/{id}/lock` com o campo contratual `forcar_fora_doca: bool = False` (conforme `docs/api/openapi.yaml`). Quando fora de geofence (`> 15m`):
  - `forcar_fora_doca = False`: continua a recusar (`400`) exigindo doca oficial (`BR-04`).
  - `forcar_fora_doca = True`: conclui a viagem como `ConcluidaForaDoca`, aplica `penalizacao_eur = 10.00`, coloca a e-bike em `Recolha Urgente` (com `doca_id = NULL` e coordenadas GPS reais) e cria alerta `ABANDONO_FORA_DOCA` (`PRIORITARIA`) em `alertas_manutencao`.
- **Confirmação de penalização na UI (`app/static/index.html`):** Quando o encerramento falha por estar fora de geofence, exibe painel/botão de confirmação explícita `[data-testid="force-lock-penalty-btn"]` avisando da taxa de `10,00 €`, e apresenta o aviso de penalização `[data-testid="summary-penalty-warning"]` no resumo de viagem.
- **Pirâmide de testes (`CT-04.2`):** Testes unitários, Playwright API (`request`) e Playwright E2E (`page`), preservando `CT-04.1` e `CT-04.3`.

## Capabilities

### New Capabilities
<!-- Nenhuma nova capability: UC-04.S2 estende encerramento-viagem. -->

### Modified Capabilities
- `encerramento-viagem`: Estende `UC-04.S1` com deteção e penalização de abandono fora de doca oficial (`CT-04.2`), preservando integralmente `CT-04.1` e `CT-04.3`.

## Impact

- **Specs:** `openspec/specs/encerramento-viagem/spec.md` (`## MODIFIED Requirements`).
- **Código (`E5 2.3`):** `app/domain/services.py` (`RideService.lock_and_end_ride`), `app/api/routes.py` (`LockRideRequest`), `app/static/index.html`.
- **Testes:** `tests/test_unit_domain.py`, `tests/test_playwright_api.py`, `tests/test_playwright_e2e.py`.
- **Arquitetura:** Compatível com `ADR-001`, `ADR-002` e `docs/api/openapi.yaml` (`0.2.0`).
