"""Nível 1 (Pirâmide de Testes): Testes unitários isolados da lógica de domínio."""

from __future__ import annotations

import pytest

from app.domain.security import create_jwt_token, decode_jwt_token
from app.domain.services import CO2_KG_PER_KM, TelemetryService, haversine_meters
from app.infrastructure.simulators import IoTLockSimulator, SSOSimulator


def test_unit_br_04_haversine_geofence_boundaries() -> None:
    """Unitário BR-04: distância geodésica exata dentro (<=15m) e fora (>15m) da doca."""
    doca_lat, doca_lon = 40.6303, -8.6575
    assert haversine_meters(doca_lat, doca_lon, doca_lat, doca_lon) == pytest.approx(0.0, abs=1e-6)

    # ~11m a norte (dentro do geofence de 15m)
    inside = haversine_meters(doca_lat, doca_lon, doca_lat + 0.0001, doca_lon)
    assert inside <= 15.0

    # ~111m a norte (fora do geofence de 15m)
    outside = haversine_meters(doca_lat, doca_lon, doca_lat + 0.001, doca_lon)
    assert outside > 15.0


def test_unit_rnf_06_jwt_token_lifecycle_and_tamper() -> None:
    """Unitário RNF-06: emissão, descodificação e rejeição de JWT adulterado ou expirado."""
    token = create_jwt_token({"sub": "USR-001", "role": "user"}, expires_in_seconds=60)
    payload = decode_jwt_token(token)
    assert payload["sub"] == "USR-001"
    assert payload["role"] == "user"

    # Assinatura adulterada deve ser rejeitada
    tampered = token[:-4] + ("AAAA" if token[-4:] != "AAAA" else "BBBB")
    with pytest.raises(ValueError):
        decode_jwt_token(tampered)

    # Token expirado deve ser rejeitado
    expired = create_jwt_token({"sub": "USR-001"}, expires_in_seconds=-5)
    with pytest.raises(ValueError):
        decode_jwt_token(expired)


def test_unit_br_03_co2_emission_factor() -> None:
    """Unitário BR-03: fator de emissões evitadas de 0,14 kg CO2/km."""
    assert CO2_KG_PER_KM == pytest.approx(0.14)
    assert round(5.0 * CO2_KG_PER_KM, 2) == 0.70


def test_unit_iot_and_sso_simulators() -> None:
    """Unitário Adaptadores: simuladores determinísticos IoT e SSO."""
    iot = IoTLockSimulator(fail_ebike_ids={"BIKE-FAIL"})
    assert iot.send_unlock_command("BIKE-001") is True
    assert iot.send_lock_command("BIKE-001") is True
    assert iot.send_unlock_command("BIKE-FAIL") is False
    assert iot.send_lock_command("BIKE-FAIL") is False

    sso = SSOSimulator()
    identity = sso.authenticate_federated("colaborador@velotech.pt", "google_workspace")
    assert identity["domain"] == "velotech.pt"
    assert identity["provider"] == "google_workspace"

    with pytest.raises(ValueError):
        sso.authenticate_federated("invalido", "google_workspace")
    with pytest.raises(ValueError):
        sso.authenticate_federated("colaborador@velotech.pt", "unknown_idp")


def test_unit_br_05_telemetry_battery_colors() -> None:
    """Unitário BR-05: categorização de cores de bateria (verde >50, amarelo 20-50, vermelho <20)."""
    assert TelemetryService.classify_battery_color(51) == "verde"
    assert TelemetryService.classify_battery_color(50) == "amarelo"
    assert TelemetryService.classify_battery_color(20) == "amarelo"
    assert TelemetryService.classify_battery_color(19) == "vermelho"
