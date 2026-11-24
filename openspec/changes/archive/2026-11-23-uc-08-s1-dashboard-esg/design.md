# Design: UC-08.S1 Consulta de Dashboard ESG e Relatórios

## Context
As métricas de sustentabilidade alimentam relatórios corporativos oficiais de sustentabilidade (ESG, Âmbito 3). A compilação e exportação em PDF/CSV tem de decorrer em menos de 5 segundos (`RNF-04`) com total anonimização dos utilizadores (`BR-03`).

## Architecture & Affected Modules (E5 2.3 / 3.2)
- **ADR aplicável:** `ADR-001` (Python 3.14, FastAPI, SQLite, HTML/CSS/JS testável com Playwright, executor `pytest`).
- **Módulos afetados:**
  - `app/static/index.html`: Vista "Portal B2B / Dashboard ESG" inspirada no mockup `06_Dashboard ESG.png` (barra lateral escura, cartões de KPIs, filtros temporais, botões `Exportar PDF` e `Exportar CSV` com `data-testid` e mensagem de estado vazio).
  - `app/api/routes.py`: Endpoints `GET /api/esg/dashboard` e `GET /api/esg/export` (definidos em `docs/api/openapi.yaml`).
  - `app/domain/services.py`: `ESGService` para agregação anónima por organização/intervalo de datas e geração de ficheiros PDF/CSV.
  - `app/infrastructure/database.py`: Leitura das tabelas SQLite `metricas_esg`, `viagens` e `organizacoes`.

## Goals / Non-Goals

**Goals:**
- Agregação atómica de viagens concluídas por organização (`OrganizacaoCliente`).
- Cálculo auditável de emissões evitadas: $CO_2\text{ (kg)} = \text{distância (km)} \times 0,14$ (`BR-03`).
- Exportação rápida ($< 5\text{s}$, `RNF-04`) de relatório executivo em `PDF` (`%PDF-1.4`) e `CSV`.
- Tratamento explícito de períodos sem viagens (`CT-08.2`): valores a zero e sugestão de alargamento do intervalo.
- Anonimização total (nenhum identificador pessoal ou trajeto individual exposto no dashboard ou exportação).

**Non-Goals:**
- Gestão de créditos de carbono ou *rankings* individuais de colaboradores.

## Decisions

- **Decisão 1:** Consulta imediata à tabela `metricas_esg` para visão global e agregação indexada em `viagens` quando são aplicados filtros temporais (`data_inicio`, `data_fim`).
- **Decisão 2:** Gerador leve de documento PDF (`%PDF-1.4`) e CSV em Python puro no `ESGService`, garantindo tempo de resposta na ordem dos milissegundos ($< 5\text{s}$).

## Risks / Trade-offs

- **Risco:** Desfasamento entre totais globais e viagens recentes.
  - **Mitigação:** A tabela `metricas_esg` é atualizada na mesma transação atómica de fecho de viagem (`UC-04.S1`).
