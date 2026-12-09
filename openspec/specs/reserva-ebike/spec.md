# reserva-ebike Specification

## Purpose
Permitir a reserva antecipada de e-bikes disponíveis durante 15 minutos, garantindo exclusividade ao titular, cancelamento manual e expiração automática que liberta o veículo para a frota.

## Requirements

### Requirement: UC-03.S1 Reserva Antecipada de e-Bike por 15 Minutos
O sistema Uni-Bike SHALL permitir a um utilizador elegível (BR-02) sem viagem ou reserva ativa (BR-06) reservar uma e-bike disponível com bateria > 20% (BR-05) durante exatamente 15 minutos, bloqueando-a a terceiros, permitindo cancelamento manual e expirando automaticamente ao fim do prazo devolvendo-a a «Disponível».

#### Scenario: CT-03.1 Reserva bem-sucedida de e-bike por 15 minutos
- **WHEN** o utilizador autenticado seleciona uma e-bike disponível (>20% bateria) numa doca e clica em «Reservar (15 min)»
- **THEN** o sistema regista a reserva válida por 15 minutos, altera o estado da e-bike para «Reservada», inicia o temporizador decrescente na app e impede que outros utilizadores reservem ou destranquem essa e-bike

#### Scenario: CT-03.2 Expiração automática da reserva após 15 minutos
- **WHEN** decorrem 15 minutos sobre uma reserva ativa sem que o utilizador tenha desbloqueado a e-bike
- **THEN** o sistema expira automaticamente a reserva, reverte o estado da e-bike para «Disponível» e notifica o utilizador na interface da expiração da reserva
