## Context

Veja-se `proposal.md` para a ligação a `UC-01.S2` (`SCRUM-72`). O endpoint `POST /api/viagens/unlock` em `docs/api/openapi.yaml` (`0.2.0`) já prevê o campo opcional `codigo_manual` em alternativa a `qr_code`.

## Goals / Non-Goals

**Goals:**
- Permitir desbloqueio por `codigo_manual` (case-insensitive, normalizado via `RideService.normalize_manual_code`) sem quebrar compatibilidade com `qr_code`.
- Adicionar coluna `codigo_manual` à tabela `ebikes` de forma idempotente (suportando BD nova ou existente via `ALTER TABLE` seguro em `init_db`).
- Disponibilizar fallback visual limpo em `#screen-qr` com seletores `data-testid` estáveis (`ADR-002`).

**Non-Goals:**
- Não implementa a sugestão da e-bike funcional mais próxima em caso de bateria `< 20%` ou indisponibilidade (`UC-01.S3`, `CT-01.3`), tratada em change própria.

## Decisions

### Módulos e Endpoints Afetados (E5 2.3)
- **Infraestrutura (`app/infrastructure/database.py`):** Adicionar `codigo_manual TEXT UNIQUE` à tabela `ebikes` e atribuir `MAN-001`, `MAN-002`, `MAN-003`, `MAN-004` às 4 bicicletas iniciais.
- **Lógica de Domínio (`app/domain/services.py`):** Em `RideService`:
  - Adicionar `normalize_manual_code(code: str) -> str` (remove espaços e converte para maiúsculas).
  - Atualizar `unlock_by_qr(utilizador_id, qr_code=None, codigo_manual=None)` para resolver a e-bike por `qr_code` ou `UPPER(codigo_manual)` e devolver `metodo_desbloqueio` (`"qr_code"` ou `"codigo_manual"`).
- **API REST (`app/api/routes.py`):** Atualizar `UnlockRideRequest` para aceitar `qr_code: str | None = None` e `codigo_manual: str | None = None` no endpoint `POST /api/viagens/unlock`.
- **UI Web (`app/static/index.html`):** Adicionar em `#screen-qr`: botão `[data-testid="toggle-manual-code-btn"]`, formulário/secção `[data-testid="manual-code-section"]` com `[data-testid="manual-code-input"]` e `[data-testid="unlock-manual-btn"]`.

### ADR Aplicáveis
- **`ADR-001`:** FastAPI + SQLite + HTML/CSS/JS sem dependências novas.
- **`ADR-002`:** Pirâmide de testes (unitário + Playwright API + Playwright E2E) com ID `CT-01.2`.

## Risks / Trade-offs

- **Bases SQLite pré-existentes sem a coluna `codigo_manual`:** → *Mitigação:* Verificar colunas via `PRAGMA table_info(ebikes)` em `init_db` e adicionar a coluna + backfill se estiver em falta.
