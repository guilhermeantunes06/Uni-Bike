# telemetria-frota Specification

## Purpose
Garantir a recolha contínua de telemetria operacional das bicicletas elétricas e a sua visualização em tempo real na consola web para suporte técnico e gestão proativa de baterias.

## Requirements

### Requirement: UC-06.S1 Monitorização de Telemetria e Baterias da Frota
O sistema Uni-Bike SHALL recolher telemetria GPS e bateria das e-bikes a cada <= 30s (RNF-02), apresentar na consola operacional os marcadores categorizados por carga, gerar alerta automático de recolha para bateria < 20% (BR-05, CR-01) e assinalar como «Sem Sinal / Offline» veículos sem comunicação há > 2 horas.

#### Scenario: CT-06.1 Atualização de telemetria em tempo real na consola
- **WHEN** o operador operacional acede ao painel de telemetria em tempo real na consola web e uma e-bike reporta telemetria com carga inferior a 20% (ex.: 18%)
- **THEN** a consola apresenta a posição de todas as e-bikes ativas atualizada a cada 30 segundos (RNF-02), destaca os níveis de carga por cores (Verde >50%, Amarelo 20-50%, Vermelho <20%) e gera automaticamente um alerta de bateria crítica/recolha para carga < 20% (BR-05, CR-01)

#### Scenario: CT-06.3 Deteção de e-bike offline ou sem sinal
- **WHEN** uma e-bike permanece sem emitir qualquer pacote de telemetria GPS/MQTT há mais de 2 horas
- **THEN** o sistema altera o estado do veículo para «Sem Sinal / Offline» e gera um alerta técnico prioritário no painel operacional (BR-05, RNF-02)
