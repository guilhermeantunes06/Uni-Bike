# Design: UC-07.S1 Autenticação Institucional Federada

## Context
O sistema opera em regime B2B, onde cada cliente institucional (Universidade ou Empresa) possui o seu próprio fornecedor de identidade (IdP). A solução não armazena palavras-passe de utilizadores finais, delegando a autenticação federada e emitindo tokens de sessão para acesso seguro à API (`RNF-06`).

## Architecture & Affected Modules (E5 2.3 / 3.2)
- **ADR aplicável:** `ADR-001` (Python 3.14, FastAPI, SQLite, HTML/CSS/JS testável com Playwright, executor `pytest`).
- **Módulos afetados:**
  - `app/static/index.html`: Secção de login institucional ("Entrar com Conta Institucional") com seletores `data-testid` estáveis (`sso-email-input`, `sso-login-btn`, `auth-status`, `auth-error`).
  - `app/api/routes.py`: Endpoints `POST /api/auth/sso/login` e `GET /api/auth/me` (definidos em `docs/api/openapi.yaml`).
  - `app/domain/services.py`: `AuthService` para validar elegibilidade contratual e estado de conta (`BR-02`), e gestão de tokens JWT.
  - `app/infrastructure/database.py` & `app/infrastructure/simulators.py`: Persistência SQLite (`organizacoes`, `utilizadores`) e adaptador `SSOSimulator`.

## Goals / Non-Goals

**Goals:**
- Integração via adaptador `SSOSimulator` (simulando Google Workspace / Microsoft Entra ID no 1.º incremento).
- Validação automática da elegibilidade do utilizador através do domínio de email, estado do contrato da `OrganizacaoCliente` e estado ativo do `UtilizadorFinal` (`BR-02`).
- Emissão e verificação de tokens JWT assinados com expiração configurada para comunicação segura com as APIs (`RNF-06`).

**Non-Goals:**
- Criação e gestão de palavras-passe locais para utilizadores finais.
- Ligação em tempo real a servidores externos OAuth2/SAML nesta fase (substituível no adaptador `SSOSimulator` sem alterar o domínio).

## Decisions

- **Decisão 1:** Tokens JWT (HMAC-SHA256 / `HS256` assinado no backend sem dependências externas pesadas) para controlo de sessão *stateless* na API REST (`POST /api/auth/sso/login` e proteção de `GET /api/auth/me`).
- **Decisão 2:** Mapeamento dinâmico entre o domínio de email (ex.: `ua.pt`) e a tabela `organizacoes` na base de dados SQLite para validação de `contrato_ativo = 1` e verificação de `utilizadores.ativo = 1` (`BR-02`).

## Risks / Trade-offs

- **Risco:** Indisponibilidade ou falha de validação do IdP institucional.
  - **Mitigação:** Encapsulamento em `SSOSimulator` com resposta de erro explícita (`403 Forbidden`) quando a organização está inativa, o domínio não é reconhecido ou o utilizador está suspenso.
