"""Camada de interface de serviços (endpoints API REST)."""

import os
import sqlite3

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.domain.services import (
    AuthError,
    AuthService,
    DomainError,
    ESGService,
    ReservationService,
    RideService,
    SystemHealthService,
    TelemetryService,
)
from app.infrastructure.database import get_db, reset_and_seed_db

router = APIRouter(prefix="/api")


class SSOLoginRequest(BaseModel):
    """Pedido de autenticação institucional via SSO (UC-07.S1)."""

    email: str
    password: str | None = None
    provider: str = "google_workspace"


class UnlockRideRequest(BaseModel):
    """Pedido de desbloqueio de e-bike por código QR ou código manual (UC-01.S1 / UC-01.S2)."""

    qr_code: str | None = None
    codigo_manual: str | None = None


class LockRideRequest(BaseModel):
    """Pedido de encerramento de viagem e bloqueio em doca oficial (UC-04.S1 / UC-04.S2 / CR-01)."""

    doca_destino_id: str
    latitude: float
    longitude: float
    duracao_simulada_min: int | None = None
    forcar_fora_doca: bool = False


class TelemetryIngestRequest(BaseModel):
    """Pacote de telemetria emitido pelo módulo IoT da e-bike (UC-06.S1)."""

    ebike_id: str
    bateria_pct: int
    latitude: float
    longitude: float
    timestamp: str | None = None


class CreateReservationRequest(BaseModel):
    """Pedido de reserva antecipada de e-bike por 15 minutos (UC-03.S1)."""

    ebike_id: str


def get_current_user(
    authorization: str | None = Header(default=None),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    """Dependência de autenticação Bearer JWT para rotas protegidas."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Token Bearer em falta.")

    token = authorization.split(" ", 1)[1].strip()
    try:
        return AuthService(conn).get_authenticated_user(token)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/health", tags=["system"])
def health_check(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, object]:
    """Endpoint de saúde que atravessa API -> Domínio -> Persistência SQLite."""
    return SystemHealthService(conn).get_system_status()


@router.post("/auth/sso/login", tags=["auth"])
def sso_login(
    payload: SSOLoginRequest, conn: sqlite3.Connection = Depends(get_db)
) -> dict[str, object]:
    """Valida a identidade institucional SSO e emite um token JWT de sessão (UC-07.S1)."""
    try:
        return AuthService(conn).login_with_sso(
            payload.email, payload.provider, password=payload.password
        )
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/auth/me", tags=["auth"])
def get_me(current_user: dict[str, object] = Depends(get_current_user)) -> dict[str, object]:
    """Devolve o perfil e estado do utilizador autenticado (UC-07.S1)."""
    return current_user


@router.get("/docas", tags=["docas"])
def list_docas(
    q: str | None = None, conn: sqlite3.Connection = Depends(get_db)
) -> list[dict[str, object]]:
    """Lista todas as docas oficiais com disponibilidade e pesquisa opcional (UC-02.S1)."""
    return RideService(conn).list_docas(query=q)


@router.post("/reservas", status_code=status.HTTP_201_CREATED, tags=["reservas"])
def create_reservation(
    payload: CreateReservationRequest,
    current_user: dict[str, object] = Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    """Cria uma reserva antecipada de e-bike por 15 minutos (UC-03.S1)."""
    try:
        return ReservationService(conn).create_reservation(
            str(current_user["id"]), payload.ebike_id
        )
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/reservas/ativa", tags=["reservas"])
def get_active_reservation(
    simular_expiracao: bool = False,
    current_user: dict[str, object] = Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    """Obtém a reserva ativa ou processa a sua expiração automática após 15 min (UC-03.S1)."""
    try:
        return ReservationService(conn).get_active_reservation(
            str(current_user["id"]), simular_expiracao=simular_expiracao
        )
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.delete("/reservas/{id}", tags=["reservas"])
def cancel_reservation(
    id: str,
    current_user: dict[str, object] = Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    """Cancela uma reserva ativa antes do prazo e repõe a e-bike em Disponível (UC-03.S1)."""
    try:
        return ReservationService(conn).cancel_reservation(str(current_user["id"]), id)
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/ebikes", tags=["ebikes"])
def list_bikes(conn: sqlite3.Connection = Depends(get_db)) -> list[dict[str, object]]:
    """Lista todas as e-bikes registadas na frota."""
    return SystemHealthService(conn).list_bikes()


@router.post(
    "/viagens/unlock",
    status_code=status.HTTP_201_CREATED,
    tags=["viagens"],
    response_model=None,
)
def unlock_ride(
    payload: UnlockRideRequest,
    current_user: dict[str, object] = Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, object] | JSONResponse:
    """Destranca uma e-bike por QR/código manual e sugere alternativa em exceções (UC-01.S1/S2/S3)."""
    try:
        return RideService(conn).unlock_by_qr(
            str(current_user["id"]),
            qr_code=payload.qr_code,
            codigo_manual=payload.codigo_manual,
        )
    except DomainError as exc:
        if exc.extra is not None:
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.message, **exc.extra},
            )
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/viagens/ativa", tags=["viagens"])
def get_active_ride(
    duracao_simulada_min: int | None = None,
    current_user: dict[str, object] = Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    """Obtém os dados em tempo real da viagem em curso e valida limite de 90 min (BR-07, CR-01)."""
    try:
        return RideService(conn).get_active_ride(
            str(current_user["id"]), duracao_simulada_min=duracao_simulada_min
        )
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/viagens/{id}/lock", tags=["viagens"])
def lock_ride(
    id: str,
    payload: LockRideRequest,
    current_user: dict[str, object] = Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    """Valida geofence da doca oficial, limite de 90 min (CR-01), bloqueia tranca e encerra a viagem."""
    try:
        return RideService(conn).lock_and_end_ride(
            str(current_user["id"]),
            id,
            payload.doca_destino_id,
            payload.latitude,
            payload.longitude,
            duracao_simulada_min=payload.duracao_simulada_min,
            forcar_fora_doca=payload.forcar_fora_doca,
        )
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/telemetria", tags=["telemetria"])
def ingest_telemetry(
    payload: TelemetryIngestRequest, conn: sqlite3.Connection = Depends(get_db)
) -> dict[str, object]:
    """Recebe pacotes de telemetria IoT e gera alertas de bateria < 20% (UC-06.S1, CR-01)."""
    try:
        return TelemetryService(conn).ingest_telemetry(
            payload.ebike_id,
            payload.bateria_pct,
            payload.latitude,
            payload.longitude,
            payload.timestamp,
        )
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/telemetria/live", tags=["telemetria"])
def get_live_telemetry(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, object]:
    """Fornece posição, carga por cores e alertas da frota em tempo real (UC-06.S1)."""
    return TelemetryService(conn).get_live_telemetry()


@router.get("/esg/dashboard", tags=["esg"])
def get_esg_dashboard(
    organizacao_id: str,
    data_inicio: str | None = None,
    data_fim: str | None = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    """Consulta indicadores ESG consolidados e anónimos da organização (UC-08.S1)."""
    try:
        return ESGService(conn).get_dashboard(organizacao_id, data_inicio, data_fim)
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/esg/export", tags=["esg"])
def export_esg_report(
    organizacao_id: str,
    formato: str = "pdf",
    data_inicio: str | None = None,
    data_fim: str | None = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> Response:
    """Gera e transfere relatório executivo ESG em PDF ou CSV em < 5s (UC-08.S1)."""
    try:
        content, media_type, filename = ESGService(conn).export_report(
            organizacao_id, formato, data_inicio, data_fim
        )
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/test/reset", tags=["test-utils"])
def reset_test_database(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, str]:
    """Repõe a base de dados SQLite para o estado inicial antes dos testes Playwright (RT-01)."""
    if os.environ.get("UNIBIKE_ENV") == "production":
        raise HTTPException(status_code=403, detail="Indisponível em produção.")
    reset_and_seed_db(conn)
    return {"status": "reset"}
