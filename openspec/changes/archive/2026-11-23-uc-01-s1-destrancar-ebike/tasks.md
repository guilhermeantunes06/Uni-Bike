# Tasks: UC-01.S1 Destrancar e Iniciar Viagem via QR Code

## 1. Backend e Lógica de Domínio

- [x] 1.1 Implementar `RideService` em `app/domain/services.py` com validações atómicas de horário (`BR-01`), utilizador ativo (`BR-02`), bateria $> 20\%$ e estado `Disponivel` (`BR-05`), e ausência de viagem ativa (`BR-06`)
- [x] 1.2 Implementar endpoints `GET /api/docas` e `POST /api/viagens/unlock` em `app/api/routes.py` alinhados com `docs/api/openapi.yaml` e protegidos por Bearer JWT

## 2. Adaptador Ciber-Físico (IoT) e Persistência

- [x] 2.1 Estender `IoTLockSimulator` em `app/infrastructure/simulators.py` para suportar comando de abertura com verificação de sucesso/falha (`RNF-01`)
- [x] 2.2 Garantir persistência transacional da transição de `ebikes` para `Em Viagem` e inserção em `viagens` (`EmCurso`) em SQLite (`app/infrastructure/database.py`)

## 3. UI Web e Testes de Aceitação

- [x] 3.1 Adicionar secção de docas, leitura de QR Code e ecrã de "Viagem Ativa" com contador de tempo e `data-testid` em `app/static/index.html` (`RT-01`)
- [x] 3.2 Implementar teste automático `test_ct_01_1_desbloqueio_qr_code_sucesso` para o cenário CT-01.1 (abertura do cadeado, transição para `Em Viagem`, início da viagem e ecrã ativo)
- [x] 3.3 Implementar testes automáticos de regras de negócio do slice (`test_ct_01_1_rejeita_bateria_baixa_e_viagem_concorrente` e `test_ct_01_1_rollback_em_falha_iot_e_ui_seletores` cobrindo `BR-01`, `BR-05`, `BR-06` e `RNF-01`)
