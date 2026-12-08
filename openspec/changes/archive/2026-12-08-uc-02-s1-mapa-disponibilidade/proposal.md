## Why

Implementa o slice **`UC-02.S1`** (Épico 2 — `SCRUM-74`) da SRS atualizada (`docs/srs/E4b-SRS.md`), permitindo aos utilizadores autenticados consultar em tempo real a disponibilidade de e-bikes (`>20%` bateria) e vagas livres por doca no mapa, bem como pesquisar manualmente docas por nome/localização quando o GPS está desativado (`RNF-03`).

## What Changes

- **Consulta enriquecida de docas e pesquisa manual (`GET /api/docas?q=...`):** Acrescenta filtragem case-insensitive pelo parâmetro `q` (nome ou ID da doca), cálculo de `vagas_livres` (`capacidade - total_estacionadas`) e lista detalhada de `ebikes` presentes na doca.
- **Mapa, aviso de GPS desativado e pesquisa manual na UI (`app/static/index.html`):** Adiciona campo de pesquisa manual de docas (`[data-testid="dock-search-input"]`), aviso não bloqueante quando o GPS está desativado (`[data-testid="gps-disabled-notice"]`), apresentação de `ebikes_disponiveis` e `vagas_livres` nos cartões/marcadores de doca e painel de detalhe das e-bikes da doca selecionada.
- **Pirâmide de testes (`CT-02.1`, `CT-02.2`):** Testes unitários, Playwright API (`request`) e Playwright E2E (`page`) com os IDs `CT-02.1` e `CT-02.2`.

## Capabilities

### New Capabilities
- `mapa-docas`: Consulta de mapa e disponibilidade de docas (`UC-02.S1`), contagem de e-bikes elegíveis (`>20%`) e vagas livres (`CT-02.1`), aviso de GPS desativado e pesquisa manual por nome (`CT-02.2`).

### Modified Capabilities
<!-- Nenhuma capability existente é alterada por este slice. -->

## Impact

- **Specs:** Nova capability `openspec/specs/mapa-docas/spec.md` (`ADDED`).
- **Código (`E5 2.3`):** `app/domain/services.py` (`RideService.list_docas`), `app/api/routes.py` (`GET /api/docas`), `app/static/index.html` (pesquisa manual, aviso GPS e detalhe de doca).
- **Testes:** `tests/test_unit_domain.py`, `tests/test_playwright_api.py`, `tests/test_playwright_e2e.py`.
- **Arquitetura:** Compatível com `ADR-001`, `ADR-002` e contrato `docs/api/openapi.yaml` (`0.2.0`).
