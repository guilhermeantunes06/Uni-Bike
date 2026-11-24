# Design: UC-04.S1 Encerramento de Viagem e Bloqueio em Doca Oficial

## Context
A devolução e imobilização em docas formais é a regra nuclear do modelo de operação partilhada da Uni-Bike (`BR-04`), evitando o abandono desordenado de veículos e consolidando de imediato os indicadores ambientais da viagem (`BR-03`) em menos de 3 segundos (`RNF-01`).

## Architecture & Affected Modules (E5 2.3 / 3.2)
- **ADR aplicável:** `ADR-001` (Python 3.14, FastAPI, SQLite, HTML/CSS/JS testável com Playwright, executor `pytest`).
- **Módulos afetados:**
  - `app/static/index.html`: Ecrã de "Viagem em curso" (`04_ViagemAtiva`) com botão **"Finalizar e Trancar no Cais"** e ecrã de "Viagem Concluída com Sucesso!" (`05_ResumoESG`) com duração, distância e $CO_2$ poupado (`data-testid`).
  - `app/api/routes.py`: Endpoints `GET /api/viagens/ativa` e `POST /api/viagens/{id}/lock` (definidos em `docs/api/openapi.yaml`, protegidos por Bearer JWT).
  - `app/domain/services.py`: Validação espacial de *geofence* (fórmula de Haversine), cálculo de distância/$CO_2$ (`BR-03`) e fecho atómico em `RideService`.
  - `app/infrastructure/database.py` & `app/infrastructure/simulators.py`: Atualização transacional (`viagens`, `ebikes`, `metricas_esg`) e `IoTLockSimulator.send_lock_command`.

## Goals / Non-Goals

**Goals:**
- Confirmação de bloqueio físico via adaptador `IoTLockSimulator`.
- Algoritmo de validação de geofence circular com fórmula de Haversine usando o raio configurado por doca (`raio_geofence_m = 15.0`).
- Cálculo atómico de duração, distância percorrida (km) e emissões de $CO_2$ poupadas ($\text{km} \times 0,14\text{ kg/km}$, `BR-03`), atualizando `metricas_esg`.
- Reatribuição da e-bike para `Disponivel` na doca de destino (`doca_destino_id`).

**Non-Goals:**
- Deteção e aplicação de penalizações por abandono fora de doca (reservado para o slice `UC-04.S2`).
- Contingência por Bluetooth em caso de falha de rede móvel (reservado para exceção E2).

## Decisions

- **Decisão 1:** A validação espacial da doca baseia-se na fórmula de Haversine entre as coordenadas reportadas e a `doca_destino_id` selecionada (margem de 15 m definida em `docas.raio_geofence_m`). Se estiver fora do raio, devolve `400 Bad Request` (`BR-04`).
- **Decisão 2:** Se origem e destino coincidirem ou estiverem muito próximos no mesmo cais, calcular a distância real Haversine entre docas (com distância mínima simulada se o utilizador pedalou em circuito, ou distância fornecida/calculada entre `doca_origem` e `doca_destino`).
- **Decisão 3:** Atualização atómica em transação única SQLite: `viagens` → `Concluida`, `ebikes` → `Disponivel` na doca destino, e incremento atómico de `metricas_esg`.

## Risks / Trade-offs

- **Risco:** Desvios momentâneos de sinal GPS junto a edifícios.
  - **Mitigação:** Raio de tolerância (`raio_geofence_m`) calibrado em 15 metros por doca.
