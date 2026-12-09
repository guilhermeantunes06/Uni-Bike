# desbloqueio-ebike Specification

## Purpose
Gerir a validação e o comando ciber-físico de desbloqueio de bicicletas elétricas através de leitura de QR Code, assegurando restrições de elegibilidade e bateria.

## Requirements

### Requirement: UC-01.S1 Desbloqueio e Início de Viagem via QR Code
O sistema Uni-Bike SHALL permitir destrancar uma e-bike disponível (>20% bateria, BR-05) via QR ou código manual (UC-01.S2) em < 3s (RNF-01) impedindo viagens simultâneas (BR-06), e em caso de bateria <= 20%, avaria ou reserva de terceiros recusar o desbloqueio sugerindo a e-bike funcional mais próxima (UC-01.S3).

#### Scenario: CT-01.1 Desbloqueio bem-sucedido via QR Code
- **WHEN** um utilizador autenticado com perfil ativo e sem viagens em curso lê o código QR de uma e-bike funcional ancorada numa doca com bateria > 20%
- **THEN** o fecho inteligente abre em menos de 3 segundos (RNF-01), o estado da e-bike transita para «Em Viagem», a viagem é iniciada e a app exibe o ecrã de viagem ativa

#### Scenario: CT-01.2 Desbloqueio alternativo via código manual alfanumérico
- **WHEN** o utilizador com câmara inoperacional seleciona «Inserir código manualmente» e submete o código alfanumérico válido de uma e-bike disponível (ex.: MAN-001)
- **THEN** o sistema valida o código manual e as regras de negócio (BR-01, BR-02, BR-05, BR-06), abre o cadeado em < 3s (RNF-01), altera o estado para «Em Viagem» e transita para o ecrã de viagem ativa

#### Scenario: CT-01.3 Recusa por bateria crítica ou indisponibilidade com sugestão de alternativa
- **WHEN** o utilizador tenta desbloquear uma e-bike com bateria de 12% (< 20%, BR-05) ou indisponível/reservada por outro utilizador
- **THEN** o sistema recusa o pedido mantendo o cadeado trancado, apresenta aviso claro do motivo e sugere automaticamente a e-bike funcional mais próxima disponível na rede
