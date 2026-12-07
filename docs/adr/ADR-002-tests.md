# ADR-002: Estratégia de Teste e Proteção de Regressões (CI)

**Data:** 2026-12-02  
**Estado:** Aceite

## Contexto
Na Iteração 5 (2.º incremento e CR-01), o sistema Uni-Bike exige uma camada de verificação automática que cubra tanto as regras de negócio de backend como os fluxos de utilizador na interface web, impedindo regressões no ramo principal (`main`).

## Decisão
Adotar uma estratégia de verificação em **três níveis** (Pirâmide de Testes), com **Playwright (Python)** para testes de serviço/API e E2E de interface:
1. **Testes Unitários (`tests/test_unit_domain.py`):** Validação isolada e rápida de funções críticas de domínio em `app/domain/` (fórmula geodésica `haversine_meters`, emissão/validação de JWT HS256, cálculo de $CO_2$ e categorização de bateria) sem dependência de servidor HTTP.
2. **Testes de Serviço / API (`tests/test_playwright_api.py`, fixture `request` do Playwright):** Validação de regras de negócio (`BR-01` a `BR-07`), códigos de estado HTTP e valores de fronteira (bateria `<20%`, sessão `>90 min`, geofencing `15m`) sobre a API REST real.
3. **Testes End-to-End de UI (`tests/test_playwright_e2e.py`, fixture `page` do Playwright):** Validação dos fluxos principais de cada *slice* na interface web (`app/static/index.html`) em Chromium headless através de seletores estáveis (`data-testid`).

**Convenções e Pipeline (CI antes de merge):**
- O título de cada teste começa obrigatoriamente pelo ID da SRS (ex.: `test_ct_01_1_...` ou `CT-01.1`) para permitir filtragem direta (`pytest -k "CT_01"`).
- Antes de cada teste de API/UI, o estado da base de dados SQLite é reposto via `POST /api/test/reset`.
- Em cada Pull Request para `main`, o **GitHub Actions** (`.github/workflows/playwright.yml`) executa obrigatoriamente: **compilação** (`python -m compileall`), **lint** (`ruff check`), **análise estática** (`mypy`), **validação OpenSpec** (`openspec validate --all --strict`) e **todos os testes** (unitários, serviço/API e Playwright E2E).

## Alternativas Consideradas
- **Manter apenas testes `pytest` via `TestClient` sem browser:** Descartado porque não valida a renderização real, interações JavaScript nem a conformidade com o requisito transversal de E2E em Playwright.
- **Suite Playwright separada em TypeScript:** Descartada para manter coerência com o `ADR-001` (ecossistema Python único no projeto).

## Consequências
- **Positivas:** Proteção automática contra regressões antes de qualquer *merge* no `main`; rastreabilidade direta `CT-nn.k -> Scenario -> Teste Playwright -> CI`.
- **Negativas:** Ligeiro aumento no tempo de execução do pipeline CI devido à instalação/arranque do browser headless (mitigado pelo uso de cache e servidor FastAPI local via `webServer`).