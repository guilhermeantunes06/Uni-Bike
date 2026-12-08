# encerramento-viagem Specification

## Purpose
Gerir o processo de devolução e trancamento físico das bicicletas elétricas em docas oficiais autorizadas, consolidando as métricas de tempo, distância e descarbonização.

## Requirements

### Requirement: UC-04.S1 Devolução em Doca Oficial e Bloqueio Físico
O sistema Uni-Bike SHALL validar o trancamento no geofencing de uma doca oficial (BR-04), monitorizar o limite de 90 min (BR-07, CR-01), encerrar em < 3s (RNF-01) calculando distância e $CO_2$, e em abandono fora de doca recusar conclusão normal ou aplicar penalização de 10,00 EUR com alerta de recolha urgente (UC-04.S2).

#### Scenario: CT-04.1 Encerramento bem-sucedido de viagem em doca oficial
- **WHEN** o utilizador com viagem ativa imobiliza a e-bike numa vaga livre de uma doca oficial e fecha manualmente o fecho inteligente
- **THEN** o módulo IoT envia o sinal de bloqueio via canal cifrado (RNF-06), o sistema confirma a presença na doca oficial (BR-04), encerra a viagem, repõe o estado da e-bike como «Disponível» e exibe na app o resumo com duração, distância e $CO_2$ poupado

#### Scenario: CT-04.2 Deteção e penalização por abandono fora de doca oficial
- **WHEN** o utilizador tenta encerrar a viagem fora do raio de geofencing (> 15m) de qualquer doca oficial e confirma o encerramento forçado fora de zona
- **THEN** o sistema recusa inicialmente a conclusão normal notificando a obrigatoriedade de doca oficial (BR-04) e, mediante confirmação forçada, aplica taxa de penalização de 10,00 EUR, coloca a e-bike em «Recolha Urgente» e gera um alerta operacional de abandono fora de zona

#### Scenario: CT-04.3 Excesso do limite máximo de sessão contínua (90 minutos)
- **WHEN** o utilizador possui uma viagem ativa cuja duração acumulada excede 90 minutos (ex.: 95 minutos) e consulta a viagem ativa ou encerra a sessão
- **THEN** o sistema sinaliza a violação do limite máximo de sessão contínua (BR-07, CR-01), apresenta um aviso explícito ao utilizador na interface e regista um alerta operacional de excesso de duração na consola da frota
