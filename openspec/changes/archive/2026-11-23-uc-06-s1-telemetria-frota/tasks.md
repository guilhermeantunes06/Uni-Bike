# Tasks: UC-06.S1 Monitorização de Telemetria e Baterias da Frota

## 1. Persistência e Lógica de Domínio

- [x] 1.1 Adicionar tabelas `telemetria_logs` e `alertas_manutencao` no esquema SQLite (`app/infrastructure/database.py`)
- [x] 1.2 Implementar `TelemetryService.ingest_telemetry` com registo de posição/bateria e alerta de carga crítica `< 15%` (`BR-05`) em `app/domain/services.py`
- [x] 1.3 Implementar rotina de deteção de *heartbeat* (`check_heartbeats`) para marcar e-bikes sem sinal há mais de 2 horas como `Sem Sinal / Offline` e gerar alerta prioritário

## 2. Interface de Serviços (API REST)

- [x] 2.1 Implementar endpoints `POST /api/telemetria` e `GET /api/telemetria/live` em `app/api/routes.py` alinhados com `docs/api/openapi.yaml` (`RNF-02`)

## 3. Consola Web e Testes de Aceitação

- [x] 3.1 Integrar painel de Telemetria da Frota em `app/static/index.html` com atualização periódica $\le 30\text{s}$, cores por nível de carga (`BR-05`) e alertas técnicos (`RT-01`)
- [x] 3.2 Implementar teste automático `test_ct_06_1_atualizacao_telemetria_em_tempo_real` para o cenário CT-06.1 (cores Verde/Amarelo/Vermelho, intervalo $\le 30\text{s}$, alerta $< 15\%$)
- [x] 3.3 Implementar teste automático `test_ct_06_3_detecao_ebike_sem_sinal_apos_2h` para o cenário CT-06.3 (transição para `Sem Sinal / Offline` e alerta após 2h)
