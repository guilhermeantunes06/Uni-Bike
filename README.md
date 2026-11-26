# Uni-Bike - Plataforma de Mobilidade Corporativa (e-Bikes)

Projeto desenvolvido no âmbito da unidade curricular de **Análise de Sistemas** (2026/2027).

## 👥 Equipa de Desenvolvimento
* **Guilherme Antunes** — 125039 (Scrum Master)
* **César Carvalho** — 126418 (Product Owner)
* **Leonardo Silva** — 124823 (Colaborator)

## 📌 Resumo do Projeto
O **Uni-Bike** é uma plataforma B2B de gestão de frotas partilhadas de bicicletas elétricas conectadas por IoT, desenhada para parques empresariais e polos industriais, promovendo a mobilidade suave, a otimização de frotas e a medição de métricas de sustentabilidade (ESG).

## 🛠️ Stack Tecnológica e Execução (1.º Incremento — `ADR-001`)
* **Backend & API REST:** Python 3.14, FastAPI, Pydantic
* **Base de Dados:** SQLite (`unibike.db` gerada automaticamente no arranque)
* **Frontend:** HTML5 / CSS3 / JavaScript responsivo alinhado com os mockups em `assets/E3-Prototipo/MockUps_App/` (seletores `data-testid` para Playwright)
* **Testes Automáticos:** `pytest` + `TestClient` (FastAPI)

### Como executar localmente
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload
```
Aceder a `http://127.0.0.1:8000` (aplicação web) ou `http://127.0.0.1:8000/docs` (Swagger/OpenAPI).

### Como correr os testes automáticos
```bash
.venv/bin/pytest -v
```

## 🤖 Ferramentas de IA & OpenSpec (Iteração 4)
* **Agente:** Antigravity (Google DeepMind)
* **Modelo:** Gemini
* **Versão do OpenSpec CLI:** `1.13.0`
* Todas as 5 *changes* do Épico 1 foram especificadas, implementadas, validadas e arquivadas em `openspec/specs/` (`openspec validate --all --strict`).

## 🔗 Ligações Úteis
* **Jira (Scrum Board):** [Jira](https://uni-bike.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=none&atlOrigin=eyJpIjoiZmRmMDEzMzQ2MzAyNDAwNzliYjJlMmRmZDdjNWI0NzUiLCJwIjoiaiJ9)
* **Arquitetura e Desenho (E5):** [docs/design/E5-Desenho.md](docs/design/E5-Desenho.md) | [docs/adr/ADR-001-stack.md](docs/adr/ADR-001-stack.md) | [docs/api/openapi.yaml](docs/api/openapi.yaml)
* **Documentação:** Pasta [assets](assets)

## 📝 Notas da Entrega — Iteração 4 (pós-revisão Lab 11)
* **Consolidação do `E5-Desenho.pdf`:** Após o *feedback* da revisão no Lab 11, os diagramas da Vista Lógica (`2.3`) e de Sequência (`2.4`) foram atualizados com os sistemas externos dependentes e com os blocos alternativos `alt` de falha IoT (*rollback*) e violação de regras de negócio.
* **Histórico Git e Processo OpenSpec:** Optámos por preservar o histórico de *commits* já existente em `main` para não reescrever histórico (*force-push*) nem quebrar a rastreabilidade dos *hashes* já referenciados no Jira (`SCRUM-81` a `SCRUM-85`). A partir da **Iteração 5**, passaremos a adotar estritamente o fluxo recomendado de um *branch* dedicado por *slice* com execução sequencial das etapas `/opsx:explore` → `/opsx:update` → `/opsx:apply` → *merge* para `main` → `/opsx:archive`.
