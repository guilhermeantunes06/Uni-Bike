## Context

Veja-se `proposal.md` (secção Why) e `docs/cr/CR-01.md` para a motivação e decisão aprovada do `CR-01`. Atualmente, `TelemetryService.ingest_telemetry` em `app/domain/services.py` dispara alertas `BATERIA_CRITICA` apenas quando `bateria_pct < 15`, enquanto `RideService` não valida o limite de duração contínua de `90 minutos` (`BR-07`).

## Goals / Non-Goals

**Goals:**
- Unificar o limiar de alerta crítico de bateria com o limiar vermelho e de impedimento de aluguer (`< 20%`, `BR-05 [CR-01]`) através de constante de domínio explícita (`TelemetryService.CRITICAL_BATTERY_THRESHOLD_PCT = 20`).
- Aplicar a regra `BR-07 [CR-01]` (`RideService.MAX_CONTINUOUS_RIDE_MINUTES = 90`) na consulta de viagem ativa (`GET /api/viagens/ativa`) e no encerramento (`POST /api/viagens/{id}/lock`), gerando aviso ao utilizador e alerta operacional `LIMITE_SESSAO_EXCEDIDO` sem duplicação para a mesma e-bike/sessão.
- Garantir verificabilidade determinística em CI/Playwright (`ADR-002`) sem introduzir novos endpoints fora de `docs/api/openapi.yaml`.

**Non-Goals:**
- Não implementa abandono fora de doca oficial (`UC-04.S2`, `CT-04.2`), tratado em change própria.
- Não altera a stack tecnológica (`ADR-001`) nem requer um novo ADR.

## Decisions

### Módulos e Endpoints Afetados (E5 2.3)
- **Lógica de Domínio (`app/domain/services.py`):**
  - `TelemetryService.CRITICAL_BATTERY_THRESHOLD_PCT = 20`: usado em `ingest_telemetry()` para disparar alerta `BATERIA_CRITICA` sempre que `bateria_pct < 20` (com mensagem atualizada `< 20% (BR-05, CR-01)`).
  - `RideService.MAX_CONTINUOUS_RIDE_MINUTES = 90` e método auxiliar `evaluate_session_duration(duracao_seg)`: devolve `duracao_min`, `limite_sessao_min`, `limite_sessao_excedido` (`duracao_seg > 90 * 60`) e `aviso_limite_sessao`.
  - Em `get_active_ride()` e `lock_and_end_ride()`: calcula a duração real a partir de `inicio_ts` (com suporte opcional a `duracao_simulada_min` fora de produção para testes determinísticos `RT-01` e demonstração) e persiste um alerta `LIMITE_SESSAO_EXCEDIDO` em `alertas_manutencao` se ainda não existir alerta ativo para a e-bike.
- **API REST (`app/api/routes.py`):**
  - `POST /api/telemetria`: mantém o contrato existente, refletindo `alerta_bateria_critica = true` para `< 20%`.
  - `GET /api/telemetria/live`: devolve automaticamente os alertas `BATERIA_CRITICA` (`< 20%`) e `LIMITE_SESSAO_EXCEDIDO` (`> 90 min`).
  - `GET /api/viagens/ativa` e `POST /api/viagens/{id}/lock`: mantêm os endpoints contratuais, enriquecendo a resposta com `duracao_min`, `limite_sessao_min`, `limite_sessao_excedido` e `aviso_limite_sessao`, e aceitando `duracao_simulada_min` opcional em ambiente de teste/demo (`UNIBIKE_ENV != "production"`).
- **UI Web (`app/static/index.html`):**
  - Ecrã de viagem ativa apresenta o limite `90 min (BR-07)` e um aviso visível `[data-testid="session-limit-warning"]` (e botão de simulação de teste/demo `[data-testid="simulate-overtime-btn"]` para demonstração ao vivo de `CT-04.3`), além de refletir o aviso no resumo de encerramento `[data-testid="summary-session-warning"]`.
- **Infraestrutura (`app/infrastructure/database.py`):** sem alteração de esquema de tabelas (a tabela `alertas_manutencao` já suporta tipos arbitrários de alerta).

### ADR Aplicáveis
- **`ADR-001`:** Mantém arquitetura modular FastAPI + SQLite + HTML/CSS/JS sem novas dependências.
- **`ADR-002`:** Todos os cenários (`CT-06.1 [CR-01]`, `CT-04.3 [CR-01]`) cobertos na pirâmide de testes (unitário + Playwright API `request` + Playwright E2E `page`) com reset determinístico via `POST /api/test/reset`.

### Alternativa Considerada para Simulação de Tempo (`CT-04.3`)
- *Alternativa:* Criar um endpoint separado `/api/test/backdate-ride`.
- *Decisão:* Rejeitada para respeitar estritamente `docs/api/openapi.yaml` (não criar endpoints fora do contrato). Optou-se por aceitar `duracao_simulada_min` opcional nos endpoints de viagem apenas quando `UNIBIKE_ENV != "production"`, mantendo compatibilidade retroativa total.

## Risks / Trade-offs

- **Regressão de testes do 1.º Incremento (`CT-06.1`):** Testes anteriores assumiam que `18%` não gerava alerta (`< 15%`). → *Mitigação:* Atualizar explicitamente os testes `CT-06.1` na mesma change conforme a SRS atualizada (`BR-05 [CR-01]`), validando fronteira `19%` (alerta) vs `20%` (sem alerta).
- **Duplicação de alertas `LIMITE_SESSAO_EXCEDIDO` em polling de `GET /api/viagens/ativa`:** Múltiplas consultas poderiam criar alertas repetidos. → *Mitigação:* Verificar existência de alerta `LIMITE_SESSAO_EXCEDIDO` não resolvido para a mesma e-bike antes de inserir.
