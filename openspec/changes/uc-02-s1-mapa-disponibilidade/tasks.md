## 1. Domínio e API REST (`UC-02.S1`)

- [ ] 1.1 Atualizar `RideService.list_docas(query: str | None = None)` em `app/domain/services.py` para suportar filtro textual `q`, calcular `vagas_livres` e incluir a lista de `ebikes` estacionadas por doca; verificar com teste unitário.
- [ ] 1.2 Atualizar `GET /api/docas` em `app/api/routes.py` para aceitar `q: str | None = None` conforme `docs/api/openapi.yaml` e verificar `ruff check app tests` e `mypy app`.

## 2. Interface Web (`app/static/index.html`)

- [ ] 2.1 Adicionar no ecrã `#screen-home` a barra de pesquisa manual (`[data-testid="dock-search-input"]`, `[data-testid="dock-search-btn"]`), o aviso não bloqueante de GPS desativado (`[data-testid="gps-disabled-notice"]` + `[data-testid="toggle-gps-btn"]`), os contadores de disponíveis e vagas livres em `[data-testid="mobile-doca-card-<ID>"]` e o detalhe da doca selecionada (`[data-testid="dock-detail-panel"]`); verificar via Playwright E2E.

## 3. Verificação e Testes (`CT-02.1`, `CT-02.2`)

- [ ] 3.1 Adicionar teste unitário em `tests/test_unit_domain.py` para o cálculo de disponibilidade e vagas livres de docas (`UC-02.S1`) e verificar com `pytest tests/test_unit_domain.py`.
- [ ] 3.2 Adicionar testes Playwright API (`request`) com `CT-02.1` e `CT-02.2` no título em `tests/test_playwright_api.py` (listagem com `ebikes_disponiveis`, `vagas_livres`, `ebikes`, e filtro `GET /api/docas?q=Cais Sul` e termo inexistente); verificar com `pytest -k "ct_02"`.
- [ ] 3.3 Adicionar teste Playwright E2E (`page`) com `CT-02.1` e `CT-02.2` no título em `tests/test_playwright_e2e.py` (mapa com docas/vagas livres, simular GPS desativado -> aviso visível -> pesquisar «Cais Sul» -> apenas Cais Sul listado e detalhe visível); verificar com `pytest -k "ct_02"`.
- [ ] 3.4 Executar toda a pipeline de qualidade (`compileall`, `ruff check`, `mypy`, `openspec validate --all --strict`, `pytest -v`) e confirmar 0 erros antes do Pull Request e do arquivo.
