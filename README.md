# Uni-Bike - Plataforma de Mobilidade Corporativa (e-Bikes)

Projeto desenvolvido no âmbito da unidade curricular de **Análise de Sistemas** (2026/2027).

## 👥 Equipa de Desenvolvimento
* **Guilherme Antunes** — 125039 (Scrum Master)
* **César Carvalho** — 126418 (Product Owner)
* **Leonardo Silva** — 124823 (Colaborator)

## 📌 Resumo do Projeto
O **Uni-Bike** é uma plataforma B2B de gestão de frotas partilhadas de bicicletas elétricas conectadas por IoT, desenhada para parques empresariais e polos industriais, promovendo a mobilidade suave, a otimização de frotas e a medição de métricas de sustentabilidade (ESG).

## 🛠️ Stack Tecnológica e Execução (`v0.2` — `ADR-001` & `ADR-002`)
* **Backend & API REST:** Python 3.12+ (FastAPI, Pydantic)
* **Base de Dados:** SQLite (`unibike.db` local / `/tmp/unibike.db` na Vercel)
* **Frontend:** HTML5 / CSS3 / JavaScript responsivo com Leaflet/OpenStreetMap e leitura de QR (câmara web ou código manual), alinhado com os mockups em `assets/E3-Prototipo/MockUps_App/`
* **Publicação Web (Demo):** [https://uni-bike.vercel.app](https://uni-bike.vercel.app)
* **Testes & Verificação (CI):** `pytest` + `Playwright` (52 testes: unitários, API e E2E em Chromium), `Ruff`, `Mypy`, `openspec validate --all --strict` e auditorias Lighthouse em `docs/qa/`

### Como executar localmente
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install chromium
.venv/bin/uvicorn app.main:app --reload
```
Aceder a `http://127.0.0.1:8000` (aplicação web) ou `http://127.0.0.1:8000/docs` (Swagger/OpenAPI).

### Como correr os testes e verificações locais
```bash
.venv/bin/python -m compileall -q app tests
.venv/bin/ruff check app tests
.venv/bin/mypy app
openspec validate --all --strict
UNIBIKE_ENV=test UNIBIKE_CURRENT_HOUR=14 .venv/bin/pytest -v
```

## 🤖 Ferramentas de IA & OpenSpec (Iterações 4 e 5)
* **Agente:** Antigravity (Google DeepMind) · **Modelo:** Gemini · **OpenSpec CLI:** `1.13.0`
* Todos os **10 slices** (Épico 1 + Épico 2) e o pedido de alteração **`CR-01`** foram especificados, implementados em *feature branches* dedicadas, validados em CI (GitHub Actions), revistos por *Pull Request* e arquivados em `openspec/specs/` (`7/7 capabilities` válidas em `--strict`).

## 🔗 Ligações Úteis
* **Aplicação Online (Demo):** [https://uni-bike.vercel.app](https://uni-bike.vercel.app)
* **Jira (Scrum Board):** [Jira](https://uni-bike.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=none&atlOrigin=eyJpIjoiZmRmMDEzMzQ2MzAyNDAwNzliYjJlMmRmZDdjNWI0NzUiLCJwIjoiaiJ9)
* **SRS Atualizada (E4b v2.1):** [docs/srs/E4b-SRS.md](docs/srs/E4b-SRS.md) · **Pedido de Alteração:** [docs/cr/CR-01.md](docs/cr/CR-01.md)
* **Arquitetura e Desenho (E5 v1.1):** [docs/design/E5-Desenho.md](docs/design/E5-Desenho.md) | [docs/adr/ADR-001-stack.md](docs/adr/ADR-001-stack.md) | [docs/adr/ADR-002-tests.md](docs/adr/ADR-002-tests.md) | [docs/api/openapi.yaml](docs/api/openapi.yaml)
* **QA / Lighthouse (`v0.2`):** [docs/qa/](docs/qa/) · **Relatórios PDF:** [assets/](assets/)

## 📝 Notas das Entregas (Iterações 4 e 5)
* **Iteração 4 (`v0.1`):** 5 slices do Épico 1 entregues e arquivados; `E5-Desenho.pdf` consolidado após revisão do Lab 11.
* **Iteração 5 (`v0.2`):** Proteção da branch `main` ativa (PR + aprovação + pipeline CI obrigatória), implementação e arquivo do `CR-01` (`SCRUM-86`) e dos 5 slices do Épico 2 (`SCRUM-72` a `SCRUM-76`) em *branches* próprias com PRs revistos entre os 3 membros, pirâmide completa de 52 testes (unitários + Playwright API + E2E), auditoria Lighthouse em `docs/qa/` e Relatório de Verificação (`E6`).
