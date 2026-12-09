## Why

Implementa o slice **`UC-01.S3`** (Épico 2 — `SCRUM-73`) da SRS atualizada (`docs/srs/E4b-SRS.md`), garantindo tratamento explícito das exceções de desbloqueio (bateria `<= 20%` `BR-05 [CR-01]`, manutenção/avaria ou e-bike reservada por outro utilizador) com recusa segura do cadeado e **sugestão automática da e-bike funcional mais próxima** (`CT-01.3`).

## What Changes

- **Seleção da e-bike funcional mais próxima (`app/domain/services.py`):** Adiciona `RideService.find_nearest_functional_ebike()` (ordenando por distância geodésica Haversine a partir da e-bike recusada e maior bateria) e anexa `sugestao_ebike` à exceção `RideError` nos casos de bateria `<= 20%`, estado indisponível/manutenção ou reservada por terceiros.
- **Resposta estruturada na API (`app/api/routes.py`):** Em `POST /api/viagens/unlock`, devolve HTTP `400` mantendo `detail` compatível e incluindo o objeto `sugestao_ebike` (`ebike_id`, `qr_code`, `codigo_manual`, `bateria_pct`, `doca_id`, `doca_nome`, `distancia_m`) conforme `docs/api/openapi.yaml`.
- **Cartão de sugestão na UI (`app/static/index.html`):** Exibe `[data-testid="unlock-suggestion-box"]` no ecrã `#screen-qr` com botão `[data-testid="use-suggested-bike-btn"]` para pré-preencher o QR Code da alternativa funcional mais próxima.
- **Pirâmide de testes (`CT-01.3`):** Testes unitários, Playwright API (`request`) e Playwright E2E (`page`), preservando `CT-01.1` e `CT-01.2`.

## Capabilities

### New Capabilities
<!-- Nenhuma nova capability: UC-01.S3 estende desbloqueio-ebike. -->

### Modified Capabilities
- `desbloqueio-ebike`: Estende `UC-01.S1` com tratamento de exceções no desbloqueio e sugestão da e-bike funcional mais próxima (`CT-01.3`), preservando integralmente `CT-01.1` e `CT-01.2`.

## Impact

- **Specs:** `openspec/specs/desbloqueio-ebike/spec.md` (`## MODIFIED Requirements`).
- **Código (`E5 2.3`):** `app/domain/services.py`, `app/api/routes.py`, `app/static/index.html`.
- **Testes:** `tests/test_unit_domain.py`, `tests/test_playwright_api.py`, `tests/test_playwright_e2e.py`.
- **Arquitetura:** Compatível com `ADR-001`, `ADR-002` e `docs/api/openapi.yaml` (`0.2.0`).
