## Why

Implementa o slice **`UC-01.S2`** (Épico 2 — `SCRUM-72`) da SRS atualizada (`docs/srs/E4b-SRS.md`), permitindo que um utilizador autenticado desbloqueie uma e-bike através da inserção manual do código alfanumérico gravado no quadro (ex.: `MAN-001`) quando a câmara não consegue ler o QR Code (`CT-01.2`).

## What Changes

- **Persistência de códigos manuais (`app/infrastructure/database.py`):** Adiciona coluna `codigo_manual` à tabela `ebikes` (com migração segura para bases existentes) e popula `MAN-001`..`MAN-004` nos dados iniciais.
- **Desbloqueio por código manual (`app/domain/services.py` e `app/api/routes.py`):** Estende `POST /api/viagens/unlock` (conforme `docs/api/openapi.yaml`) para aceitar `qr_code` ou `codigo_manual` (case-insensitive), aplicando integralmente `BR-01`, `BR-02`, `BR-05`, `BR-06` e `RNF-01`.
- **Fallback manual na UI (`app/static/index.html`):** Adiciona no ecrã de leitura QR o botão «Inserir código manualmente» (`[data-testid="toggle-manual-code-btn"]`) e campo `[data-testid="manual-code-input"]` + `[data-testid="unlock-manual-btn"]`.
- **Pirâmide de testes (`CT-01.2`):** Testes unitários, Playwright API (`request`) e Playwright E2E (`page`), preservando todos os cenários `CT-01.1`.

## Capabilities

### New Capabilities
<!-- Nenhuma nova capability: UC-01.S2 estende desbloqueio-ebike. -->

### Modified Capabilities
- `desbloqueio-ebike`: Estende `UC-01.S1` com desbloqueio alternativo por código manual alfanumérico (`CT-01.2`), preservando integralmente `CT-01.1`.

## Impact

- **Specs:** `openspec/specs/desbloqueio-ebike/spec.md` (`## MODIFIED Requirements`).
- **Código (`E5 2.3`):** `app/infrastructure/database.py`, `app/domain/services.py`, `app/api/routes.py`, `app/static/index.html`.
- **Testes:** `tests/test_unit_domain.py`, `tests/test_playwright_api.py`, `tests/test_playwright_e2e.py`.
- **Arquitetura:** Compatível com `ADR-001`, `ADR-002` e `docs/api/openapi.yaml` (`0.2.0`).
