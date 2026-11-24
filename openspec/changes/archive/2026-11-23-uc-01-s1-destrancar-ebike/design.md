# Design: UC-01.S1 Destrancar e Iniciar Viagem via QR Code

## Context
O processo de desbloqueio liga a interface web e a API REST ao módulo físico da bicicleta (tranca IoT). O utilizador autenticado precisa de uma resposta rápida ($\le 3\text{s}$, `RNF-01`) junto à doca, garantindo validação atómica de todas as regras de negócio antes de abrir a tranca.

## Architecture & Affected Modules (E5 2.3 / 3.2)
- **ADR aplicável:** `ADR-001` (Python 3.14, FastAPI, SQLite, HTML/CSS/JS testável com Playwright, executor `pytest`).
- **Módulos afetados:**
  - `app/static/index.html`: Secção de consulta de docas, leitura/introdução de QR Code e painel de "Viagem Ativa" com contador de tempo e seletores `data-testid` (`qr-code-input`, `unlock-btn`, `active-ride-panel`, `ride-timer`, `unlock-error`).
  - `app/api/routes.py`: Endpoints `GET /api/docas` e `POST /api/viagens/unlock` (definidos em `docs/api/openapi.yaml`, protegidos por Bearer JWT).
  - `app/domain/services.py`: `RideService` para validação atómica das regras `BR-01`, `BR-02`, `BR-05`, `BR-06` e criação da viagem.
  - `app/infrastructure/database.py` & `app/infrastructure/simulators.py`: Persistência SQLite (`docas`, `ebikes`, `viagens`) e adaptador `IoTLockSimulator`.

## Goals / Non-Goals

**Goals:**
- Submissão do identificador `qr_code` da e-bike a partir do cliente web autenticado.
- Verificação atómica de regras de negócio: horário operacional `06:00–00:00` (`BR-01`), utilizador ativo (`BR-02`), bateria $> 20\%$ e estado `Disponivel` (`BR-05`), e ausência de outra viagem em curso (`BR-06`).
- Disparo de comando de desbloqueio ao módulo IoT através do adaptador `IoTLockSimulator` (`RNF-01`).

**Non-Goals:**
- Inserção de código manual alfanumérico de contingência (reservado para o slice `UC-01.S2`).
- Gestão de reservas antecipadas (reservado para `UC-03`).

## Decisions

- **Decisão 1:** A comunicação com a tranca física fica isolada atrás do adaptador `IoTLockSimulator.send_unlock_command(ebike_id)`, simulando o canal MQTT/TLS no 1.º incremento sem acoplar o domínio ao hardware.
- **Decisão 2:** Transação atómica em SQLite (`BEGIN IMMEDIATE` / rollback automático em erro) para impedir condições de corrida quando dois utilizadores tentam destrancar a mesma e-bike em simultâneo; se o simulador IoT recusar/falhar, a e-bike permanece `Disponivel`.

## Risks / Trade-offs

- **Risco:** Falha de resposta do módulo IoT após validar elegibilidade na BD.
  - **Mitigação:** Executar a transição definitiva para `Em Viagem` e criação do registo em `viagens` apenas após confirmação do `IoTLockSimulator`, revertendo caso contrário.
