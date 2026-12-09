## Context

Veja-se `proposal.md` para a rastreabilidade a `UC-01.S3` (`SCRUM-73`). O contrato `POST /api/viagens/unlock` em `docs/api/openapi.yaml` (`0.2.0`) já prevê devolução de sugestão da e-bike funcional mais próxima em respostas HTTP `400` por bateria `<= 20%` ou indisponibilidade.

## Goals / Non-Goals

**Goals:**
- Calcular deterministicamente a e-bike funcional (`estado == 'Disponivel'`, `bateria_pct > 20`, `doca_id IS NOT NULL`) mais próxima por distância Haversine (`find_nearest_functional_ebike`), desempatando por maior bateria.
- Manter 100% compatibilidade com clientes/testes que leem `detail` em respostas `400`, enriquecendo o corpo JSON com o campo opcional `sugestao_ebike`.
- Exibir na UI (`#screen-qr`) a sugestão com seleção em 1 clique (`[data-testid="unlock-suggestion-box"]`, `[data-testid="use-suggested-bike-btn"]`).

**Non-Goals:**
- Não realiza reserva automática da e-bike sugerida (o utilizador confirma o desbloqueio ou reserva manualmente).

## Decisions

### Módulos e Endpoints Afetados (E5 2.3)
- **Lógica de Domínio (`app/domain/services.py`):**
  - Estender `DomainError` com atributo opcional `extra: dict[str, object] | None = None`.
  - Implementar `RideService.select_nearest_candidate(candidates, ref_lat, ref_lon)` (função pura unitariamente testável) e `RideService.find_nearest_functional_ebike(exclude_ebike_id, ref_lat, ref_lon)`.
  - Em `RideService.unlock_by_qr`: quando recusa por `bateria_pct <= 20`, `estado != 'Disponivel'` ou reserva de outro utilizador, inclui `extra={"sugestao_ebike": suggestion}` e menciona a bicicleta sugerida no `detail`.
- **API REST (`app/api/routes.py`):** No handler de `POST /api/viagens/unlock`, quando `exc.extra` existe, devolver `JSONResponse(status_code=exc.status_code, content={"detail": exc.message, **exc.extra})`.
- **UI Web (`app/static/index.html`):** Renderizar `[data-testid="unlock-suggestion-box"]` em `#screen-qr` com botão `[data-testid="use-suggested-bike-btn"]` que preenche `#qr-code-input` com o QR Code sugerido.

### ADR Aplicáveis
- **`ADR-001`:** FastAPI + SQLite + HTML/CSS/JS.
- **`ADR-002`:** Pirâmide de testes (unitário + Playwright API + Playwright E2E) com `CT-01.3`.

## Risks / Trade-offs

- **Todas as e-bikes da rede indisponíveis:** Se não houver alternativa funcional, `sugestao_ebike` é `None` e a resposta `400` continua clara sem erro `500`.
