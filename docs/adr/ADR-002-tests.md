# ADR-002: Estratégia de Teste e Proteção de Regressões (CI)

**Data:** 2026-12-02  
**Estado:** Aceite

## Contexto
Na Iteração 5 (2.º incremento e CR-01), o sistema Uni-Bike exige uma camada de verificação automática que cubra tanto as regras de negócio de backend como os fluxos de utilizador na interface web, impedindo regressões no ramo principal (`main`).

## Decisão
Adotar uma estratégia de verificação em **dois níveis utilizando Playwright (Python)**:
1. **Testes de API (`request` fixture):** Para validar regras de negócio (`BR-01` a `BR-07`), códigos de estado HTTP e valores de fronteira (bateria `<20%`, sessão `>90 min`, geofencing) de forma rápida e determinística.
2. **Testes End-to-End (E2E via Browser):** Para validar os fluxos principais de cada *slice* na interface web (`app/static/index.html`) através de seletores estáveis (`data-testid`).

**Convenções e Pipeline:**
- O título de cada teste começa obrigatoriamente pelo ID da SRS (ex.: `test_ct_01_1_...` ou `CT-01.1`) para permitir filtragem direta.
- Antes de cada teste, o estado da base de dados SQLite é reposto via `POST /api/test/reset`.
- Todos os testes dos dois incrementos correm automaticamente no **GitHub Actions** (`.github/workflows/playwright.yml`) em cada Pull Request, juntamente com `openspec validate --strict`.

## Alternativas Consideradas
- **Manter apenas testes `pytest` via `TestClient` sem browser:** Descartado porque não valida a renderização real, interações JavaScript nem a conformidade com o requisito transversal de E2E em Playwright.
- **Suite Playwright separada em TypeScript:** Descartada para manter coerência com o `ADR-001` (ecossistema Python único no projeto).

## Consequências
- **Positivas:** Proteção automática contra regressões antes de qualquer *merge* no `main`; rastreabilidade direta `CT-nn.k -> Scenario -> Teste Playwright -> CI`.
- **Negativas:** Ligeiro aumento no tempo de execução do pipeline CI devido à instalação/arranque do browser headless (mitigado pelo uso de cache e servidor FastAPI local via `webServer`).