## Context

Veja-se `proposal.md` para a motivação e ligação ao slice `UC-02.S1` (`SCRUM-74`). O endpoint `GET /api/docas` já existe e está contratualizado em `docs/api/openapi.yaml` com o parâmetro opcional `q`, mas ainda não filtra por texto nem devolve `vagas_livres` e a lista de `ebikes` por doca.

## Goals / Non-Goals

**Goals:**
- Suportar filtragem textual `GET /api/docas?q=<termo>` (case-insensitive sobre `nome` e `id`).
- Devolver `ebikes_disponiveis` (`estado == 'Disponivel' AND bateria_pct > 20`), `vagas_livres` (`max(0, capacidade - total_estacionadas)`) e `ebikes` (lista de e-bikes estacionadas na doca).
- Expor na UI mobile (`#screen-home`) pesquisa manual, controlo/deteção de estado GPS com aviso não bloqueante e detalhe de doca com seletores `data-testid` estáveis (`ADR-002`).

**Non-Goals:**
- Não implementa a ação de reserva de 15 minutos (`UC-03.S1`), tratada em change própria.

## Decisions

### Módulos e Endpoints Afetados (E5 2.3)
- **Lógica de Domínio (`app/domain/services.py`):** Atualizar `RideService.list_docas(query: str | None = None)` para aplicar filtro `WHERE LOWER(d.nome) LIKE ? OR LOWER(d.id) LIKE ?`, calcular `vagas_livres` e anexar a lista `ebikes` de cada doca.
- **API REST (`app/api/routes.py`):** Atualizar `GET /api/docas` para aceitar o query parameter opcional `q: str | None = None` conforme `docs/api/openapi.yaml`.
- **UI Web (`app/static/index.html`):** Adicionar em `#screen-home`:
  - Barra de pesquisa manual (`[data-testid="dock-search-input"]`, `[data-testid="dock-search-btn"]`).
  - Estado/aviso de GPS desativado (`[data-testid="gps-disabled-notice"]`) acionável automaticamente em falha de `navigator.geolocation` ou via botão de simulação `[data-testid="toggle-gps-btn"]` para testes determinísticos (`RT-01`).
  - Cartões de doca (`[data-testid="mobile-doca-card-<DOCA-ID>"]`) com contagem de e-bikes disponíveis e vagas livres, e detalhe de doca (`[data-testid="dock-detail-panel"]`) ao selecionar uma doca.

### ADR Aplicáveis
- **`ADR-001`:** FastAPI + SQLite + HTML/CSS/JS + Leaflet sem novas dependências.
- **`ADR-002`:** Verificação em pirâmide (unitário + Playwright API `request` + Playwright E2E `page`) para `CT-02.1` e `CT-02.2`.

## Risks / Trade-offs

- **Geolocation em ambiente headless (CI):** Em Chromium headless sem permissão concedida, `navigator.geolocation` pode falhar ou demorar. → *Mitigação:* Fornecer estado determinístico com controlo explícito de GPS na UI (`toggle-gps-btn`) e fallback automático não bloqueante para pesquisa manual.
