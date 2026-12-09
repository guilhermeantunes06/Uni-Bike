"""Nível 1 (Pirâmide de Testes): Testes unitários isolados da lógica de domínio."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.domain.security import create_jwt_token, decode_jwt_token
from app.domain.services import (
    CO2_KG_PER_KM,
    ReservationService,
    RideService,
    TelemetryService,
    haversine_meters,
)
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
    """Unitário BR-05 [CR-01]: cores de bateria e limiar crítico atualizado para <20%."""
    assert TelemetryService.CRITICAL_BATTERY_THRESHOLD_PCT == 20
    assert TelemetryService.classify_battery_color(51) == "verde"
    assert TelemetryService.classify_battery_color(50) == "amarelo"
    assert TelemetryService.classify_battery_color(20) == "amarelo"
    assert TelemetryService.classify_battery_color(19) == "vermelho"


def test_unit_br_07_cr_01_session_duration_boundaries() -> None:
    """Unitário BR-07 [CR-01]: limite contínuo de 90 minutos (fronteira 90 min vs 91/95 min)."""
    assert RideService.MAX_CONTINUOUS_RIDE_MINUTES == 90

    at_limit = RideService.evaluate_session_duration(90 * 60)
    assert at_limit["duracao_min"] == 90
    assert at_limit["limite_sessao_min"] == 90
    assert at_limit["limite_sessao_excedido"] is False
    assert at_limit["aviso_limite_sessao"] is None

    over_limit = RideService.evaluate_session_duration(95 * 60)
    assert over_limit["duracao_min"] == 95
    assert over_limit["limite_sessao_excedido"] is True
    assert isinstance(over_limit["aviso_limite_sessao"], str)
    assert "90 min" in over_limit["aviso_limite_sessao"]
    assert "BR-07" in over_limit["aviso_limite_sessao"]


def test_unit_uc_02_s1_dock_free_slots_calculation() -> None:
    """Unitário UC-02.S1: cálculo de vagas livres numa doca nunca fica negativo."""
    assert RideService.compute_free_slots(10, 2) == 8
    assert RideService.compute_free_slots(10, 10) == 0
    assert RideService.compute_free_slots(10, 12) == 0


def test_unit_uc_01_s2_manual_code_normalization() -> None:
    """Unitário UC-01.S2: normalização case-insensitive de código manual alfanumérico."""
    assert RideService.normalize_manual_code("  man-001 ") == "MAN-001"
    assert RideService.normalize_manual_code("MAN-002") == "MAN-002"


def test_unit_uc_04_s2_out_of_dock_penalty() -> None:
    """Unitário UC-04.S2: penalização de 10,00 EUR apenas em encerramento forçado fora de geofence."""
    assert RideService.compute_out_of_dock_penalty(10.0, 15.0, force=False) == 0.0
    assert RideService.compute_out_of_dock_penalty(10.0, 15.0, force=True) == 0.0
    assert RideService.compute_out_of_dock_penalty(80.0, 15.0, force=False) == 0.0
    assert RideService.compute_out_of_dock_penalty(80.0, 15.0, force=True) == 10.0


def test_unit_uc_03_s1_reservation_duration_and_expiry() -> None:
    """Unitário UC-03.S1: prazo exato de 15 minutos e deteção de expiração de reserva."""
    assert ReservationService.RESERVATION_DURATION_MINUTES == 15
    now = datetime.now(UTC)
    assert ReservationService.is_expired((now + timedelta(minutes=5)).isoformat(), now) is False
    assert ReservationService.is_expired((now - timedelta(seconds=1)).isoformat(), now) is True


def test_unit_uc_01_s3_select_nearest_functional_ebike() -> None:
    """Unitário UC-01.S3: seleciona a e-bike funcional mais próxima com desempate por maior bateria."""
    candidates: list[dict[str, object]] = [
        {"ebike_id": "BIKE-FAR", "bateria_pct": 95, "latitude": 40.6332, "longitude": -8.6594},
        {"ebike_id": "BIKE-NEAR-LOW", "bateria_pct": 60, "latitude": 40.6303, "longitude": -8.6575},
        {"ebike_id": "BIKE-NEAR-HIGH", "bateria_pct": 92, "latitude": 40.6303, "longitude": -8.6575},
    ]
    best = RideService.select_nearest_candidate(candidates, 40.6303, -8.6575)
    assert best is not None
    assert best["ebike_id"] == "BIKE-NEAR-HIGH"
    assert best["distancia_m"] == 0.0
    assert RideService.select_nearest_candidate([], 40.6303, -8.6575) is None
