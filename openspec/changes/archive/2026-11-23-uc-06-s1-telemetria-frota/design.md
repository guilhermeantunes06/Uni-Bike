# Design: UC-06.S1 Monitorização de Telemetria e Baterias da Frota

## Context
A gestão de frotas de micromobilidade elétrica exige monitorização contínua para detetar baterias críticas (`< 15%` / `< 20%`, `BR-05`) e veículos sem conectividade (`> 2h` offline), com atualização na consola em intervalos $\le 30\text{s}$ (`RNF-02`).

## Architecture & Affected Modules (E5 2.3 / 3.2)
- **ADR aplicável:** `ADR-001` (Python 3.14, FastAPI, SQLite, HTML/CSS/JS testável com Playwright, executor `pytest`).
- **Módulos afetados:**
  - `app/static/index.html`: Vista de Frota & Telemetria no Portal B2B com atualização automática ($\le 30\text{s}$), marcadores/badges por cor (`Verde >50%`, `Amarelo 20-50%`, `Vermelho <20%`) e painel de alertas técnicos (`data-testid`).
  - `app/api/routes.py`: Endpoints `POST /api/telemetria`, `GET /api/telemetria/live` e `GET /api/ebikes` (definidos em `docs/api/openapi.yaml`).
  - `app/domain/services.py`: `TelemetryService` para ingestão, classificação de bateria (`BR-05`) e rotina de *watchdog/heartbeat* (`> 2h` → `Sem Sinal / Offline`).
  - `app/infrastructure/database.py`: Tabelas SQLite `ebikes`, `telemetria_logs` e `alertas_manutencao`.

## Goals / Non-Goals

**Goals:**
- Ingestão de pacotes de telemetria (`ebike_id`, GPS, `bateria_pct`) persistidos em `telemetria_logs`.
- Consulta consolidada da frota em `GET /api/telemetria/live` com categorização visual de carga (`BR-05`) e intervalo de atualização $\le 30\text{s}$ (`RNF-02`).
- Deteção automática de falha de comunicação (*heartbeat* $> 2\text{h}$) alterando o estado para `Sem Sinal / Offline` e criando alerta prioritário.

**Non-Goals:**
- Bloqueio remoto do motor elétrico (reservado para `UC-06.S2`).
- Ordens presenciais de manutenção mecânica (`UC-05`).

## Decisions

- **Decisão 1:** Ingestão via endpoint REST (`POST /api/telemetria`) como adaptador de telemetria no 1.º incremento, substituível por consumidor MQTT TLS 1.3 sem alterar `TelemetryService`.
- **Decisão 2:** Verificação determinística de *heartbeat* (`check_heartbeats`) invocada na consulta `GET /api/telemetria/live` (comparando `ultimo_heartbeat` com o instante atual e limiar de 7200s), evitando *threads* de fundo instáveis em testes.

## Risks / Trade-offs

- **Risco:** Atrasos na deteção caso nenhum operador consulte a consola.
  - **Mitigação:** A rotina é idempotente e pode ser também invocada por um *worker* periódico em produção.
