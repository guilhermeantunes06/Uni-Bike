# E4b: SRS – Requisitos do Sistema Uni-Bike (v2.1 — Iteração 5)

| Campo | Informação |
| :--- | :--- |
| **Projeto:** | Uni-Bike |
| **Grupo:** | César Carvalho [126418], Guilherme Antunes [125039], Leonardo Silva [124823] |
| **Versão / Data:** | E4b-SRS v2.1 · 2026/12/06 (Atualizada para 2.º Épico e `CR-01`) |
| **Referência PDF:** | `assets/E4b-SRS/E4b-SRS.pdf` |
| **Alterações:** | `docs/cr/CR-01.md` (Aprovado em 2026-12-02) |

---

## 3.3 Roadmap Indicativo para o Desenvolvimento

| Épico | Casos de Utilização | Slices | Estado |
| :--- | :--- | :--- | :--- |
| **EP-01: Incremento Nuclear & Operação Básica** | `UC-01`, `UC-04`, `UC-06`, `UC-07`, `UC-08` | `UC-01.S1`, `UC-04.S1`, `UC-06.S1`, `UC-07.S1`, `UC-08.S1` | Concluído (`v0.1`) |
| **CR-01: Alteração à Baseline v0.1** | `UC-01`, `UC-04`, `UC-06` | `CR-01` (`BR-05` <20%, `BR-07` 90 min) | Aprovado (Iteração 5) |
| **EP-02: Mobilidade Avançada & Tolerância a Falhas** | `UC-01`, `UC-02`, `UC-03`, `UC-04` | `UC-01.S2`, `UC-01.S3`, `UC-02.S1`, `UC-03.S1`, `UC-04.S2` | Em curso (Iteração 5) |
| **EP-03: Gestão Operacional & Resposta a Incidentes** | `UC-05`, `UC-06` | `UC-05.S1`, `UC-06.S2` | Backlog |
| **EP-04: Administração Institucional B2B** | `UC-09`, `UC-10` | `UC-09.S1`, `UC-10.S1` | Backlog |

---

## 3.4 Especificação das Interações (Versões Completas — EP-01, CR-01 e EP-02)

### 3.4.1 `UC-01` — Destrancar e Iniciar Viagem via QR Code / Código Manual `[Atualizado: CR-01]`
* **Ator primário:** Utilizador Final (colaborador/estudante da organização cliente)
* **Atores de suporte:** Sistema IoT (Tranca Inteligente), SSO Institucional
* **Pré-condições:** Utilizador autenticado com perfil `Ativo` (`BR-02`), dentro do horário operacional (`06:00 - 00:00`, `BR-01`), sem viagem em curso (`BR-06`); e-bike no estado `Disponível` (ou `Reservada` pelo próprio utilizador) e com bateria `> 20%` (`BR-05 [CR-01]`).
* **Pós-condições:** Tranca física aberta (`≤ 3s`, `RNF-01`), e-bike no estado `Em Viagem`, sessão de viagem registada com duração máxima permitida de `90 min` (`BR-07 [CR-01]`).
* **Fluxo básico (`UC-01.S1`):**
  1. Utilizador abre a app e acede à leitura de QR Code.
  2. Lê o código QR da e-bike (ex.: `QR-BIKE-001`).
  3. Sistema valida elegibilidade (`BR-02`), horário (`BR-01`), sessão única (`BR-06`), disponibilidade e bateria `> 20%` (`BR-05`).
  4. Sistema envia comando remoto de abertura ao módulo IoT e recebe confirmação em `< 3s` (`RNF-01`).
  5. Estado da e-bike passa para `Em Viagem`, inicia-se a viagem e a app apresenta o ecrã de viagem ativa.
* **Fluxos alternativos:**
  * **A1 [Digitação Manual de Código — `UC-01.S2`]:** No passo 2, se a câmara não conseguir ler o QR Code, o utilizador escolhe "Inserir código manualmente", introduz o código alfanumérico da bicicleta (ex.: `MAN-001`) e o fluxo retoma no passo 3.
  * **A2 [Reserva Prévia — `UC-03.S1`]:** No passo 3, se a e-bike estiver no estado `Reservada` pelo próprio utilizador autenticado e dentro dos 15 minutos da reserva, o sistema consome a reserva e prossegue para o passo 4.
* **Fluxos de exceção (`UC-01.S3`):**
  * **E1 [Bicicleta Indisponível, Bateria Crítica (<20%) ou Reservada por Outrem]:** No passo 3, se a bicicleta estiver em manutenção, reservada por outro utilizador ou com bateria `< 20%` (`BR-05 [CR-01]`), o sistema recusa o desbloqueio, exibe aviso claro e **sugere a e-bike funcional mais próxima** disponível na doca/rede. O cadeado permanece trancado.
  * **E2 [Utilizador Bloqueado ou com Viagem Ativa]:** No passo 3, se o utilizador estiver suspenso (`BR-02`) ou tiver viagem ativa (`BR-06`), o sistema recusa o desbloqueio e apresenta a notificação de erro correspondente.
  * **E3 [Falha de Comunicação IoT]:** No passo 4, se o módulo IoT falhar/exceder timeout, o sistema faz *rollback* transacional mantendo a e-bike em `Disponível` e notifica o utilizador.
* **Slices:** `UC-01.S1` (EP-01), `UC-01.S2` (EP-02), `UC-01.S3` (EP-02).

### 3.4.2 `UC-02` — Consultar Mapa e Disponibilidade de e-Bikes (Versão completa — EP-02)
* **Ator primário:** Utilizador Final
* **Atores de suporte:** Serviço de Mapas (Leaflet / OpenStreetMap) e GPS do dispositivo
* **Pré-condições:** Utilizador autenticado na aplicação web (`UC-07.S1`).
* **Pós-condições:** O utilizador visualiza as docas oficiais com o número atualizado de e-bikes disponíveis (`>20%` de bateria) e vagas livres.
* **Fluxo básico (`UC-02.S1`):**
  1. O utilizador acede ao separador principal "Mapa" na app e concede acesso à localização GPS.
  2. O sistema solicita a lista de docas e disponibilidade (`GET /api/docas`) e centra o mapa na posição atual.
  3. O mapa apresenta marcadores (*pins*) por doca com contagem de e-bikes disponíveis (`>20%` bateria) e vagas livres.
  4. O utilizador seleciona uma doca para ver a lista detalhada das e-bikes disponíveis e respetiva bateria.
* **Fluxos alternativos e de exceção:**
  * **A1 [Pesquisa Manual de Docas]:** O utilizador introduz um termo de pesquisa (nome ou localização da doca, ex.: `Cais Sul`) no campo de pesquisa e o sistema filtra as docas correspondentes (`GET /api/docas?q=...`).
  * **E1 [Sem acesso a serviços de localização / GPS desativado]:** No passo 1, se o dispositivo não disponibilizar GPS ou o utilizador negar permissão, a app apresenta um aviso solicitando a ativação do GPS e destaca o campo de pesquisa manual por nome/endereço de doca sem bloquear a navegação.
* **RNF relacionados:** `RNF-03` (Usabilidade).
* **Slices:** `UC-02.S1` (EP-02).

### 3.4.3 `UC-03` — Reservar e-Bike Antecipadamente (Versão completa — EP-02)
* **Ator primário:** Utilizador Final
* **Atores de suporte:** Nenhum externo
* **Pré-condições:** Utilizador autenticado com perfil `Ativo` (`BR-02`), sem viagem ativa (`BR-06`) e sem outra reserva ativa; e-bike no estado `Disponível` e bateria `> 20%` (`BR-05`).
* **Pós-condições:** A e-bike transita para o estado `Reservada` durante exatamente `15 minutos`, ficando bloqueada para outros utilizadores até ser desbloqueada pelo titular ou até expirar/ser cancelada.
* **Fluxo básico (`UC-03.S1`):**
  1. No detalhe de uma doca (`UC-02`), o utilizador seleciona uma e-bike no estado `Disponível` e clica em "Reservar (15 min)".
  2. O sistema valida a elegibilidade do utilizador (`BR-02`), ausência de viagem/reserva concorrente e disponibilidade da e-bike.
  3. O sistema regista a reserva com expiração a `now + 15 minutos`, altera o estado da e-bike para `Reservada` e inicia o temporizador decrescente na app.
  4. Outros utilizadores que tentem reservar ou destrancar essa e-bike são impedidos enquanto a reserva estiver ativa.
* **Fluxos alternativos e de exceção:**
  * **A1 [Cancelar reserva antes do prazo]:** O utilizador clica em "Cancelar Reserva" antes de expirarem os 15 minutos; a reserva é marcada como `Cancelada` e a e-bike reverte imediatamente para `Disponível`.
  * **E1 [Expiração automática após 15 minutos]:** Se o temporizador atingir `00:00` sem que o utilizador tenha desbloqueado a e-bike, o sistema expira automaticamente a reserva, reverte o estado da e-bike para `Disponível` e apresenta notificação de cancelamento por expiração.
* **Business Rules:** `BR-02`, `BR-05`, `BR-06`.
* **Slices:** `UC-03.S1` (EP-02).

### 3.4.4 `UC-04` — Encerrar Viagem e Bloquear Cadeado `[Atualizado: CR-01]`
* **Ator primário:** Utilizador Final
* **Atores de suporte:** Sistema IoT (Tranca), Serviço de Geofencing
* **Pré-condições:** Utilizador possui uma viagem ativa (`EmCurso`).
* **Pós-condições:** Cadeado fechado, viagem concluída com distância, duração e $CO_2$ evitado (`BR-03`); em estacionamento oficial a e-bike volta a `Disponível`; em abandono fora de doca é registada penalização e alerta operacional; se a duração exceder `90 minutos` (`BR-07 [CR-01]`), é emitido aviso/alerta de excesso de tempo de sessão.
* **Fluxo básico (`UC-04.S1`):**
  1. Utilizador estaciona numa doca oficial e tranca o cadeado.
  2. Sistema valida a presença dentro do raio de geofencing (`≤ 15m`, `BR-04`), confirma o fecho IoT (`≤ 3s`, `RNF-01`), verifica o tempo de sessão (`≤ 90 min`, `BR-07 [CR-01]`), calcula distância e $CO_2$ poupado (`0.14 kg/km`, `BR-03`) e repõe a e-bike em `Disponível`.
  3. A app apresenta o resumo da viagem.
* **Fluxos alternativos:**
  * **A1 [Estacionamento fora de doca com aviso e penalização — `UC-04.S2`]:** No passo 2, se as coordenadas GPS estiverem fora do raio de geofencing de todas as docas oficiais (`BR-04`), o sistema recusa a conclusão normal, notifica a obrigatoriedade de devolução em doca oficial e, caso o utilizador confirme o encerramento forçado / abandono fora de zona, aplica taxa de penalização (ex.: `10,00 €`), conclui a sessão com sinalização de infração e gera um alerta de recolha operacional (`Recolha Urgente`).
  * **A2 [Sessão contínua superior a 90 minutos — `CR-01` (`BR-07`)]:** Durante a viagem ou no encerramento, se a duração acumulada ultrapassar `90 minutos`, o sistema regista a violação da `BR-07 [CR-01]`, exibe aviso de limite de sessão excedido ao utilizador e gera alerta operacional na consola da frota.
* **Business Rules:** `BR-01`, `BR-03`, `BR-04`, `BR-07 [CR-01]`.
* **Slices:** `UC-04.S1` (EP-01), `UC-04.S2` (EP-02), `CR-01`.

### 3.4.5 `UC-06` — Monitorizar Telemetria e Baterias da Frota `[Atualizado: CR-01]`
* **Ator primário:** Equipa Operacional / Gestor
* **Fluxo básico (`UC-06.S1`):** Recolha de pacotes IoT (`≤ 30s`, `RNF-02`), categorização visual por carga (`Verde >50%`, `Amarelo 20-50%`, `Vermelho <20%`), geração automática de alerta de recolha urgente quando **`bateria < 20%`** (`BR-05 [CR-01]`, atualizado de `<15%` para `<20%`) e marcação como `Sem Sinal / Offline` após `>2 horas` sem telemetria (`CT-06.3`).
* **Business Rules:** `BR-04`, `BR-05 [CR-01]`.

### 3.4.6 `UC-07` — Autenticar com Credenciais Corporativas / SSO (`UC-07.S1`)
* Autenticação federada via IdP institucional (`Google Workspace` / `Entra ID`), validação de domínio/contrato ativo e perfil `Ativo` (`BR-02`), emissão de JWT (`RNF-06`).

### 3.4.7 `UC-08` — Consultar Dashboard ESG e Impacto Ambiental (`UC-08.S1`)
* Consulta de métricas agregadas e anónimas (RGPD, `BR-03`), sugestão em intervalos vazios (`CT-08.2`) e exportação PDF/CSV em `< 5s` (`RNF-04`).

---

## 3.5 Slices dos Casos de Utilização (EP-01, CR-01 e EP-02)

| Slice | UC | Fluxos Cobertos | Valor Entregue | Épico | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `UC-07.S1` | `UC-07` | FB + E1, E2, E3 | Autenticação federada institucional SSO + JWT | EP-01 | Done (`v0.1`) |
| `UC-01.S1` | `UC-01` | FB + E3 | Desbloqueio e início de viagem via QR Code | EP-01 | Done (`v0.1`) |
| `UC-04.S1` | `UC-04` | FB | Encerramento de viagem em doca oficial com geofence | EP-01 | Done (`v0.1`) |
| `UC-06.S1` | `UC-06` | FB + E1 | Telemetria em tempo real, cores de bateria e alerta offline | EP-01 | Done (`v0.1`) |
| `UC-08.S1` | `UC-08` | FB + A1 | Dashboard ESG anónimo e exportação PDF/CSV | EP-01 | Done (`v0.1`) |
| `CR-01` | `UC-06`, `UC-04` | Alteração `BR-05` + Nova `BR-07` | Alerta crítico de bateria sobe para `<20%` e sessão máxima limitada a `90 min` | CR-01 | Done (`v0.2`) |
| `UC-02.S1` | `UC-02` | FB + A1, E1 | Consulta de mapa/docas e pesquisa manual sem GPS | EP-02 | Done (`v0.2`) |
| `UC-03.S1` | `UC-03` | FB + A1, E1 | Reserva antecipada de e-bike por 15 min com expiração automática | EP-02 | Done (`v0.2`) |
| `UC-01.S2` | `UC-01` | FB + A1 | Desbloqueio com inserção manual de código alfanumérico | EP-02 | Done (`v0.2`) |
| `UC-01.S3` | `UC-01` | FB + E1, E2 | Tratamento de exceções no desbloqueio com sugestão da e-bike funcional mais próxima | EP-02 | Done (`v0.2`) |
| `UC-04.S2` | `UC-04` | FB + A1 | Deteção e penalização por abandono fora de doca oficial | EP-02 | Done (`v0.2`) |

---

## 3.6 Casos de Teste (Critérios de Aceitação — EP-01, CR-01 e EP-02)

| ID | Slice | DADO (Contexto) | QUANDO (Ação) | ENTÃO (Resultado Observável) | BR / RNF / CR |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `CT-07.1` | `UC-07.S1` | Utilizador com conta institucional válida (`colaborador@velotech.pt`) | Introduz credenciais SSO válidas e submete | Sistema autentica via SSO, valida vínculo ativo (`BR-02`), emite JWT e dá acesso imediato | `BR-02`, `RNF-06` |
| `CT-07.2` | `UC-07.S1` | Utilizador com perfil suspenso ou domínio sem contrato ativo | Tenta autenticar via SSO | Acesso recusado (`403`) com mensagem de conta inativa/suspensa | `BR-02` |
| `CT-01.1` | `UC-01.S1` | Utilizador ativo sem viagem; e-bike disponível com bateria `> 20%` | Lê QR Code (`QR-BIKE-001`) | Cadeado abre em `< 3s`, estado passa a `Em Viagem` e app mostra ecrã de viagem ativa | `BR-01`, `BR-02`, `BR-05`, `BR-06`, `RNF-01` |
| `CT-01.2` | `UC-01.S2` | Câmara inoperacional; e-bike disponível na doca com código manual (`MAN-001`) | Seleciona "Inserir código manualmente" e submete `MAN-001` | Sistema valida o código manual, destranca o cadeado e transita para viagem ativa | `BR-01`, `BR-02` |
| `CT-01.3` | `UC-01.S3` | E-bike na doca com bateria de `12%` (`< 20%`) ou indisponível | Tenta desbloquear via QR Code | Pedido recusado (`400`), app mostra aviso de bateria insuficiente e **sugere a e-bike funcional mais próxima**; cadeado permanece trancado | `BR-05 [CR-01]` |
| `CT-02.1` | `UC-02.S1` | Utilizador autenticado com GPS ativo | Acede ao separador "Mapa" | Mapa carrega docas com contagem de e-bikes disponíveis (`>20%` bateria) e vagas livres atualizados | `RNF-03` |
| `CT-02.2` | `UC-02.S1` | Utilizador com serviços de localização (GPS) desativados | Abre mapa e pesquisa manualmente por nome da doca (ex.: `Cais Sul`) | App apresenta aviso para ativar GPS e filtra docas por nome/endereço permitindo ver disponibilidade | `RNF-03` |
| `CT-03.1` | `UC-03.S1` | Utilizador consulta doca com e-bike `Disponível` (`BIKE-001`) | Seleciona e-bike e clica em "Reservar (15 min)" | E-bike passa a `Reservada`, inicia contagem decrescente de 15 min e fica bloqueada a outros utilizadores | `BR-02`, `BR-05` |
| `CT-03.2` | `UC-03.S1` | Utilizador com reserva ativa efetuada há 15 minutos sem desbloquear | O temporizador atinge `00:00` (expiração) | Reserva expira automaticamente, e-bike reverte para `Disponível` e utilizador é notificado da expiração | `BR-02` |
| `CT-04.1` | `UC-04.S1` | Utilizador com viagem ativa imobilizado em doca oficial (`≤ 15m`) | Encaixa e-bike e clica em "Terminar Viagem" | Viagem passa a `Concluida`, e-bike reverte para `Disponível` e app mostra resumo (duração, km, $CO_2$) | `BR-03`, `BR-04`, `RNF-01`, `RNF-06` |
| `CT-04.2` | `UC-04.S2` | Utilizador tenta encerrar viagem fora do raio de geofencing de qualquer doca (`> 15m`) | Clica em "Terminar viagem" fora da doca (e opta por encerrar com penalização ou recebe recusa normal) | Sistema recusa conclusão normal, notifica obrigatoriedade de doca oficial e aplica aviso/taxa de penalização (`10,00 €`) + alerta de recolha por abandono fora de zona | `BR-04` |
| `CT-04.3` | `CR-01` (`UC-04`) | Utilizador possui viagem ativa com duração acumulada `> 90 minutos` (ex.: `95 min`) | Consulta viagem ativa ou encerra a sessão após ultrapassar 90 minutos | Sistema sinaliza violação do limite máximo de sessão contínua (`90 min`), exibe aviso ao utilizador e regista alerta operacional de excesso de duração | `BR-07 [CR-01]` |
| `CT-06.1` | `UC-06.S1` / `CR-01` | Operador na consola de telemetria; e-bike reporta bateria de `18%` (`< 20%`) | Acede ao painel de telemetria / ingere pacote IoT (`18%`) | Consola atualiza posição e cores (`Verde >50%`, `Amarelo 20-50%`, `Vermelho <20%`) em `≤ 30s` e **gera alerta automático de bateria crítica/recolha para `< 20%`** | `BR-05 [CR-01]`, `RNF-02` |
| `CT-06.3` | `UC-06.S1` | E-bike sem emitir telemetria há `> 2 horas` | Executa rotina de verificação de conectividade (`GET /api/telemetria/live`) | Estado transita para `Sem Sinal / Offline` e gera alerta técnico prioritário | `BR-05`, `RNF-02` |
| `CT-08.1` | `UC-08.S1` | Gestor B2B autenticado no Dashboard ESG com histórico de viagens | Filtra período anual e clica em "Exportar Relatório PDF" | Gera e transfere PDF/CSV em `< 5s` com dados estritamente agregados e anónimos | `BR-03`, `RNF-04` |
| `CT-08.2` | `UC-08.S1` | Gestor B2B filtra intervalo sem qualquer viagem registada | Aplica filtro de datas vazio | Painel apresenta indicadores a zero e exibe sugestão para alargar o intervalo de datas | `BR-03` |

---

## 3.7 Matriz de Rastreabilidade (SRS → OpenSpec → Jira)

| UC | Slice / CR | Casos de Teste | BR / RNF | Change OpenSpec | Jira |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `UC-07` | `UC-07.S1` | `CT-07.1`, `CT-07.2` | `BR-02`, `RNF-06` | `uc-07-s1-autenticar-sso` (Arquivada) | `SCRUM-81` |
| `UC-01` | `UC-01.S1` | `CT-01.1` | `BR-01`, `BR-02`, `BR-05`, `BR-06`, `RNF-01` | `uc-01-s1-destrancar-ebike` (Arquivada) | `SCRUM-82` |
| `UC-04` | `UC-04.S1` | `CT-04.1` | `BR-03`, `BR-04`, `RNF-01`, `RNF-06` | `uc-04-s1-encerrar-viagem` (Arquivada) | `SCRUM-83` |
| `UC-06` | `UC-06.S1` | `CT-06.1`, `CT-06.3` | `BR-05`, `RNF-02` | `uc-06-s1-telemetria-frota` (Arquivada) | `SCRUM-84` |
| `UC-08` | `UC-08.S1` | `CT-08.1`, `CT-08.2` | `BR-03`, `RNF-04` | `uc-08-s1-dashboard-esg` (Arquivada) | `SCRUM-85` |
| `UC-06`, `UC-04` | **`CR-01`** | `CT-06.1 [CR-01]`, `CT-04.3 [CR-01]` | `BR-05 [CR-01]`, `BR-07 [CR-01]` | `cr-01-bateria-critica-e-limite-sessao` (`MODIFIED`, Arquivada) | `SCRUM-86` |
| `UC-02` | `UC-02.S1` | `CT-02.1`, `CT-02.2` | `RNF-03` | `uc-02-s1-mapa-disponibilidade` (`ADDED`, Arquivada) | `SCRUM-74` |
| `UC-03` | `UC-03.S1` | `CT-03.1`, `CT-03.2` | `BR-02`, `BR-05` | `uc-03-s1-reservar-ebike` (`ADDED`, Arquivada) | `SCRUM-75` |
| `UC-01` | `UC-01.S2` | `CT-01.2` | `BR-01`, `BR-02` | `uc-01-s2-desbloqueio-manual` (`MODIFIED`, Arquivada) | `SCRUM-72` |
| `UC-01` | `UC-01.S3` | `CT-01.3` | `BR-05 [CR-01]`, `BR-02`, `BR-06` | `uc-01-s3-excecoes-desbloqueio` (`MODIFIED`, Arquivada) | `SCRUM-73` |
| `UC-04` | `UC-04.S2` | `CT-04.2` | `BR-04` | `uc-04-s2-abandono-fora-doca` (`MODIFIED`, Arquivada) | `SCRUM-76` |

---

## 4.1 Regras de Negócio (Business Rules)

| ID | Descrição | UC Relacionados | Referência |
| :--- | :--- | :--- | :--- |
| `BR-01` | Horário de funcionamento da rede: `06:00` às `00:00`. | `UC-01`, `UC-04` | Baseline `v0.1` |
| `BR-02` | Elegibilidade de acesso: apenas utilizadores com conta institucional `Ativa` e organização com contrato ativo podem reservar ou iniciar viagem. | `UC-01`, `UC-03`, `UC-07` | Baseline `v0.1` |
| `BR-03` | Emissões evitadas ($CO_2$): calculadas à taxa de `0,14 kg CO2 / km` percorrido, apresentadas de forma estritamente agregada e anónima (RGPD). | `UC-04`, `UC-08` | Baseline `v0.1` |
| `BR-04` | Devolução em docas oficiais: conclusão normal da viagem apenas dentro do raio de geofencing (`≤ 15m`) de uma doca oficial; abandono fora de doca implica aviso e penalização (`10,00 €`). | `UC-04` | Baseline `v0.1` / EP-02 |
| `BR-05` | **Nível Mínimo e Alertas de Bateria `[Alterado: CR-01]`:** Desbloqueio condicionado a carga `> 20%`; **sinalização automática para recolha/recarregamento quando a carga é `< 20%`** (anteriormente `< 15%`). | `UC-01`, `UC-03`, `UC-06` | `docs/cr/CR-01.md` |
| `BR-06` | Limite de sessão única por utilizador: apenas uma viagem ativa (e uma reserva ativa) em simultâneo por utilizador. | `UC-01`, `UC-03` | Baseline `v0.1` |
| `BR-07` | **Limite de Sessão Contínua `[Novo: CR-01]`:** A duração máxima permitida por viagem contínua é de **`90 minutos`** (anteriormente 120 minutos). Viagens que excedam 90 minutos geram aviso ao utilizador e alerta operacional. | `UC-01`, `UC-04`, `UC-06` | `docs/cr/CR-01.md` |

---

## 4.2 Requisitos Não Funcionais (RNF) e Transversais

* `RNF-01`: Desbloqueio e confirmação de fecho em `≤ 3s` (95% das tentativas).
* `RNF-02`: Atualização de telemetria GPS/bateria em intervalos `≤ 30s`.
* `RNF-03`: Usabilidade (`Task Completion Rate > 90%`).
* `RNF-04`: Compilação e exportação de relatório ESG em PDF/CSV em `< 5s`.
* `RNF-05`: Disponibilidade de `99,5%` no horário operacional (`06:00 - 00:00`).
* `RNF-06`: Canais cifrados (`HTTPS/TLS 1.3`, `MQTT+TLS`) e sessões JWT sem passwords locais reais.
* `RT-01`: Testabilidade automatizada com Playwright (`data-testid` estáveis e `POST /api/test/reset`).
