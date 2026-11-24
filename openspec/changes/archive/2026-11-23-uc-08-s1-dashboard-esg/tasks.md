# Tasks: UC-08.S1 Consulta de Dashboard ESG e Relatórios

## 1. Modelação Analítica e Backend

- [x] 1.1 Garantir tabela `metricas_esg` e consultas agregadas anónimas por organização e intervalo temporal (`BR-03`) em `app/domain/services.py` (`ESGService`)
- [x] 1.2 Implementar endpoints `GET /api/esg/dashboard` e `GET /api/esg/export` em `app/api/routes.py` alinhados com `docs/api/openapi.yaml`

## 2. Motor de Exportação

- [x] 2.1 Desenvolver serviço de geração rápida ($< 5\text{s}$, `RNF-04`) de relatório executivo PDF e exportação CSV em `app/domain/services.py`

## 3. Consola Web e Testes de Aceitação

- [x] 3.1 Construir vista de Dashboard ESG no Portal B2B em `app/static/index.html` (alinhada com o mockup `06_Dashboard ESG.png` e seletores `data-testid`)
- [x] 3.2 Implementar teste automático `test_ct_08_1_exportar_relatorio_pdf_esg_em_menos_de_5s` para o cenário CT-08.1 (PDF/CSV < 5s, dados agregados e anónimos)
- [x] 3.3 Implementar teste automático `test_ct_08_2_intervalo_sem_viagens_devolve_zeros` para o cenário CT-08.2 (zeros e sugestão de alargar período)
