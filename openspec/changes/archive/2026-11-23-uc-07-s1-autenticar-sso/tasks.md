# Tasks: UC-07.S1 Autenticação Institucional Federada

## 1. Modelação e Base de Dados

- [x] 1.1 Garantir tabelas `organizacoes` e `utilizadores` no esquema SQLite com estado de contrato e estado de perfil (`ativo`), incluindo dados seed determinísticos (`app/infrastructure/database.py`)
- [x] 1.2 Implementar `AuthService` com verificação de domínio institucional, contrato ativo da organização e perfil não suspenso (`BR-02`) em `app/domain/services.py`

## 2. Backend e Simulador SSO

- [x] 2.1 Estender `SSOSimulator` (`app/infrastructure/simulators.py`) e utilitário de emissão/validação de token JWT assinado (`RNF-06`)
- [x] 2.2 Implementar endpoints `POST /api/auth/sso/login` e `GET /api/auth/me` com validação de Bearer token em `app/api/routes.py` (conforme `docs/api/openapi.yaml`)

## 3. Frontend e Testes de Aceitação

- [x] 3.1 Integrar secção de login institucional ("Entrar com Conta Institucional") em `app/static/index.html` com seletores `data-testid` para Playwright (`RT-01`)
- [x] 3.2 Implementar teste automático `test_ct_07_1_autenticacao_sso_valida` para o cenário CT-07.1 (sucesso de login, token JWT e acesso a `/api/auth/me`)
- [x] 3.3 Implementar teste automático `test_ct_07_2_rejeicao_perfil_suspenso_ou_dominio_inativo` para o cenário CT-07.2 (rejeição 403 e mensagem de conta inativa/suspensa)
