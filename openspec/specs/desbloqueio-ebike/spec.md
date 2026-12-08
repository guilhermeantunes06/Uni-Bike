# desbloqueio-ebike Specification

## Purpose
Gerir a validação e o comando ciber-físico de desbloqueio de bicicletas elétricas através de leitura de QR Code, assegurando restrições de elegibilidade e bateria.

## Requirements

### Requirement: UC-01.S1 Desbloqueio e Início de Viagem via QR Code
O sistema Uni-Bike SHALL permitir que um utilizador autenticado e elegível (BR-02) destranque uma e-bike disponível com bateria > 20% (BR-05) via QR Code ou código alfanumérico manual (UC-01.S2), abrindo o cadeado IoT em < 3s (RNF-01), transitando para «Em Viagem» e impedindo viagens simultâneas (BR-06).

#### Scenario: CT-01.1 Desbloqueio bem-sucedido via QR Code
- **WHEN** um utilizador autenticado com perfil ativo e sem viagens em curso lê o código QR de uma e-bike funcional ancorada numa doca com bateria > 20%
- **THEN** o fecho inteligente abre em menos de 3 segundos (RNF-01), o estado da e-bike transita para «Em Viagem», a viagem é iniciada e a app exibe o ecrã de viagem ativa

#### Scenario: CT-01.2 Desbloqueio alternativo via código manual alfanumérico
- **WHEN** o utilizador com câmara inoperacional seleciona «Inserir código manualmente» e submete o código alfanumérico válido de uma e-bike disponível (ex.: MAN-001)
- **THEN** o sistema valida o código manual e as regras de negócio (BR-01, BR-02, BR-05, BR-06), abre o cadeado em < 3s (RNF-01), altera o estado para «Em Viagem» e transita para o ecrã de viagem ativa
