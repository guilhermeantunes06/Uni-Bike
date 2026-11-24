# Tasks: UC-04.S1 Encerramento de Viagem e Bloqueio em Doca Oficial

## 1. Backend, Geofencing e Lógica de Domínio

- [x] 1.1 Implementar cálculo de distância Haversine e validação de *geofence* de docas oficiais (`BR-04`) em `app/domain/services.py`
- [x] 1.2 Implementar encerramento transacional de viagem com cálculo de duração, km e $CO_2$ evitado (`BR-03`) e atualização incremental de `metricas_esg`
- [x] 1.3 Implementar `GET /api/viagens/ativa` e `POST /api/viagens/{id}/lock` em `app/api/routes.py` alinhados com `docs/api/openapi.yaml`

## 2. Adaptador IoT

- [x] 2.1 Estender `IoTLockSimulator` em `app/infrastructure/simulators.py` com `send_lock_command` (`RNF-06`)

## 3. UI Web e Testes de Aceitação

- [x] 3.1 Adicionar fluxo de encerramento no cais e ecrã de resumo ("Viagem Concluída com Sucesso!") em `app/static/index.html` com seletores `data-testid` (`RT-01`)
- [x] 3.2 Implementar teste automático `test_ct_04_1_encerrar_viagem_em_doca_oficial` para o cenário CT-04.1 (bloqueio, libertação da bicicleta e resumo de tempo/km/CO2)
- [x] 3.3 Implementar teste automático `test_ct_04_1_rejeita_fora_de_geofence_ou_viagem_inexistente` validando `BR-04`
