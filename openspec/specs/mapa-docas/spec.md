# mapa-docas Specification

## Purpose
Permitir aos utilizadores autenticados consultar em tempo real no mapa as docas oficiais com disponibilidade de e-bikes e vagas livres, incluindo pesquisa manual quando o GPS está desativado.

## Requirements

### Requirement: UC-02.S1 Consulta de Mapa, Disponibilidade e Pesquisa Manual de Docas
O sistema Uni-Bike SHALL apresentar no mapa as docas oficiais com a contagem atualizada de e-bikes disponíveis (>20% bateria) e vagas livres, permitir consultar as e-bikes de cada doca e oferecer pesquisa manual por nome com aviso não bloqueante caso o GPS esteja desativado (RNF-03).

#### Scenario: CT-02.1 Consulta de docas e disponibilidade no mapa com GPS ativo
- **WHEN** o utilizador autenticado acede ao separador Mapa com localização ativa
- **THEN** o mapa apresenta as docas oficiais com contagem atualizada de e-bikes disponíveis (>20% bateria) e vagas livres, permitindo inspecionar as e-bikes da doca

#### Scenario: CT-02.2 Pesquisa manual de docas com GPS desativado
- **WHEN** o utilizador tem os serviços de localização (GPS) desativados e pesquisa manualmente por nome da doca (ex.: «Cais Sul»)
- **THEN** a app apresenta um aviso a sugerir ativação do GPS sem bloquear a navegação e filtra as docas correspondentes mostrando a respetiva disponibilidade
