## Context

Veja-se `proposal.md` para o âmbito de `UC-04.S2` (`SCRUM-76`). O endpoint `POST /api/viagens/{id}/lock` em `docs/api/openapi.yaml` já prevê o campo booleano opcional `forcar_fora_doca`.

## Goals / Non-Goals

**Goals:**
- Manter integralmente a recusa (`400`) em modo normal (`forcar_fora_doca = False`) quando a e-bike está fora do geofence (`> 15m`, `BR-04`).
- Quando `forcar_fora_doca = True` fora de geofence: encerrar a viagem com `estado = 'ConcluidaForaDoca'`, devolver `penalizacao_eur = 10.0`, `abandono_fora_doca = True` e `aviso_penalizacao`, atualizar a e-bike para `estado = 'Recolha Urgente'` (`doca_id = NULL`, coordenadas GPS reais) e inserir alerta `ABANDONO_FORA_DOCA` (`PRIORITARIA`) em `alertas_manutencao`.
- Expor confirmação explícita de penalização na UI (`app/static/index.html`) com seletores `data-testid` estáveis (`ADR-002`).

**Non-Goals:**
- Não integra gateway de pagamentos real (a taxa `10,00 €` é registada e comunicada na resposta/UI como penalização operacional).

## Decisions

### Módulos e Endpoints Afetados (E5 2.3)
- **Lógica de Domínio (`app/domain/services.py`):** Em `RideService`:
  - Constante `OUT_OF_DOCK_PENALTY_EUR = 10.0` e helper `compute_out_of_dock_penalty(distance_m, radius_m, force)`.
  - Atualizar `lock_and_end_ride(..., forcar_fora_doca: bool = False)` para tratar o encerramento forçado fora de doca e gerar o alerta `ABANDONO_FORA_DOCA`.
- **API REST (`app/api/routes.py`):** Adicionar `forcar_fora_doca: bool = False` a `LockRideRequest` (`POST /api/viagens/{id}/lock`).
- **UI Web (`app/static/index.html`):** Quando `POST /api/viagens/{id}/lock` retorna erro de geofence (`BR-04`), apresentar `[data-testid="force-lock-box"]` com botão `[data-testid="force-lock-penalty-btn"]` ("Encerrar fora de doca com penalização 10,00 €") e mostrar `[data-testid="summary-penalty-warning"]` no ecrã de resumo.
- **Infraestrutura (`app/infrastructure/database.py`):** Sem alteração de esquema (a coluna `doca_destino_id` já permite `NULL` e `alertas_manutencao` aceita `ABANDONO_FORA_DOCA`).

### ADR Aplicáveis
- **`ADR-001`:** FastAPI + SQLite + HTML/CSS/JS.
- **`ADR-002`:** Pirâmide de testes (unitário + Playwright API + Playwright E2E) com ID `CT-04.2`.

## Risks / Trade-offs

- **Consistência das métricas ESG em abandono fora de doca:** A distância percorrida entre `origin_dock` e as coordenadas reais de abandono é calculada por Haversine mantendo `BR-03`, enquanto `doca_destino_id` fica `NULL` para não poluir a contagem de docas.
