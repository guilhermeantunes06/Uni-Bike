"""Camada de lógica de domínio do Uni-Bike."""

import math
import os
import sqlite3
import time
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.domain.security import create_jwt_token, decode_jwt_token
from app.infrastructure.simulators import IoTLockSimulator, SSOSimulator

CO2_KG_PER_KM = 0.14


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calcula a distância geodésica em metros entre duas coordenadas GPS."""
    radius_m = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * radius_m * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class DomainError(Exception):
    """Exceção base para violações de regras de negócio no domínio."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        extra: dict[str, object] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.extra = extra


class AuthError(DomainError):
    """Erro de autenticação ou elegibilidade institucional (BR-02)."""


class RideError(DomainError):
    """Erro de validação de desbloqueio ou operação de viagem (BR-01, BR-05, BR-06)."""


class TelemetryError(DomainError):
    """Erro de ingestão ou validação de telemetria IoT."""


class ESGError(DomainError):
    """Erro de consulta ou exportação de métricas ESG."""


class ReservationError(DomainError):
    """Erro de criação, consulta ou cancelamento de reserva (UC-03.S1)."""


class SystemHealthService:
    """Serviço de verificação operacional e acesso inicial à frota."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def get_system_status(self) -> dict[str, object]:
        """Verifica conectividade à base de dados e contabiliza e-bikes registadas."""
        row = self.conn.execute("SELECT COUNT(*) AS total FROM ebikes").fetchone()
        total_bikes = int(row["total"]) if row else 0
        return {"status": "ok", "database": "connected", "total_bikes": total_bikes}

    def list_bikes(self) -> list[dict[str, object]]:
        """Devolve a lista de e-bikes persistidas na base de dados."""
        rows = self.conn.execute(
            "SELECT id, qr_code, codigo_manual, estado, bateria_pct, doca_id FROM ebikes ORDER BY id"
        ).fetchall()
        return [dict(row) for row in rows]


class AuthService:
    """Serviço de autenticação federada institucional e emissão de JWT (UC-07.S1)."""

    def __init__(
        self, conn: sqlite3.Connection, sso_simulator: SSOSimulator | None = None
    ) -> None:
        self.conn = conn
        self.sso_simulator = sso_simulator or SSOSimulator()

    def login_with_sso(
        self,
        email: str,
        provider: str = "google_workspace",
        password: str | None = None,
    ) -> dict[str, object]:
        """Autentica o utilizador via IdP institucional e valida contrato/perfil ativo (BR-02)."""
        try:
            identity = self.sso_simulator.authenticate_federated(
                email, provider, password=password
            )
        except ValueError as exc:
            raise AuthError(str(exc), status_code=400) from exc

        org = self.conn.execute(
            """
            SELECT id, nome, dominio_email, contrato_ativo
            FROM organizacoes
            WHERE LOWER(dominio_email) = ?
            """,
            (identity["domain"],),
        ).fetchone()

        if org is None or int(org["contrato_ativo"]) != 1:
            raise AuthError(
                "Conta inativa/suspensa: organização sem contrato ativo ou domínio não autorizado.",
                status_code=403,
            )

        user = self.conn.execute(
            """
            SELECT id, email, nome, organizacao_id, ativo, password, role
            FROM utilizadores
            WHERE LOWER(email) = ?
            """,
            (identity["email"],),
        ).fetchone()

        if user is None:
            user_id = f"USR-{uuid4().hex[:8].upper()}"
            user_pass = password if password is not None else "demo123"
            self.conn.execute(
                """
                INSERT INTO utilizadores (id, email, nome, organizacao_id, ativo, password, role)
                VALUES (?, ?, ?, ?, 1, ?, 'user')
                """,
                (user_id, identity["email"], identity["name"], org["id"], user_pass),
            )
            self.conn.commit()
            user_data = {
                "id": user_id,
                "email": identity["email"],
                "nome": identity["name"],
                "organizacao_id": org["id"],
                "organizacao_nome": org["nome"],
                "estado": "Ativo",
                "role": "user",
            }
        else:
            if int(user["ativo"]) != 1:
                raise AuthError(
                    "Conta inativa/suspensa: o utilizador encontra-se suspenso.",
                    status_code=403,
                )
            if password is not None and password != user["password"]:
                raise AuthError(
                    "Credenciais inválidas: palavra-passe incorreta.",
                    status_code=401,
                )
            user_data = {
                "id": user["id"],
                "email": user["email"],
                "nome": user["nome"],
                "organizacao_id": user["organizacao_id"],
                "organizacao_nome": org["nome"],
                "estado": "Ativo",
                "role": user["role"],
            }

        token = create_jwt_token(
            {
                "sub": user_data["id"],
                "email": user_data["email"],
                "org_id": user_data["organizacao_id"],
                "role": user_data["role"],
                "provider": identity["provider"],
            }
        )
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": user_data,
        }

    def get_authenticated_user(self, token: str) -> dict[str, object]:
        """Valida o token JWT e devolve o perfil atual se continuar elegível (BR-02)."""
        try:
            claims = decode_jwt_token(token)
        except ValueError as exc:
            raise AuthError(str(exc), status_code=401) from exc

        row = self.conn.execute(
            """
            SELECT u.id, u.email, u.nome, u.organizacao_id, u.ativo, u.role,
                   o.nome AS organizacao_nome, o.contrato_ativo
            FROM utilizadores u
            JOIN organizacoes o ON o.id = u.organizacao_id
            WHERE u.id = ?
            """,
            (claims.get("sub"),),
        ).fetchone()

        if row is None or int(row["ativo"]) != 1 or int(row["contrato_ativo"]) != 1:
            raise AuthError(
                "Conta inativa/suspensa: acesso revogado pela organização.",
                status_code=403,
            )

        return {
            "id": row["id"],
            "email": row["email"],
            "nome": row["nome"],
            "organizacao_id": row["organizacao_id"],
            "organizacao_nome": row["organizacao_nome"],
            "estado": "Ativo",
            "role": row["role"],
        }


class RideService:
    """Serviço de gestão de docas e início de viagens por QR Code (UC-01.S1 / CR-01)."""

    MAX_CONTINUOUS_RIDE_MINUTES = 90  # BR-07 (CR-01)
    OUT_OF_DOCK_PENALTY_EUR = 10.0  # BR-04 (UC-04.S2)

    def __init__(
        self,
        conn: sqlite3.Connection,
        iot_simulator: IoTLockSimulator | None = None,
    ) -> None:
        self.conn = conn
        self.iot_simulator = iot_simulator or IoTLockSimulator()

    @staticmethod
    def compute_out_of_dock_penalty(distance_m: float, radius_m: float, force: bool) -> float:
        """Devolve a penalização (10,00 EUR) quando há encerramento forçado fora de geofence."""
        if distance_m > radius_m and force:
            return RideService.OUT_OF_DOCK_PENALTY_EUR
        return 0.0

    @staticmethod
    def evaluate_session_duration(duracao_seg: int) -> dict[str, object]:
        """Avalia a duração acumulada da sessão face ao limite de 90 min (BR-07, CR-01)."""
        duracao_min = max(0, int(duracao_seg // 60))
        excedido = duracao_seg > RideService.MAX_CONTINUOUS_RIDE_MINUTES * 60
        aviso = (
            f"Limite máximo de sessão contínua excedido ({duracao_min} min > "
            f"{RideService.MAX_CONTINUOUS_RIDE_MINUTES} min) — devolva a e-bike numa doca oficial (BR-07, CR-01)."
            if excedido
            else None
        )
        return {
            "duracao_min": duracao_min,
            "limite_sessao_min": RideService.MAX_CONTINUOUS_RIDE_MINUTES,
            "limite_sessao_excedido": excedido,
            "aviso_limite_sessao": aviso,
        }

    def _ensure_overtime_alert(
        self, ebike_id: str, viagem_id: str, duracao_min: int, ts: str
    ) -> None:
        """Regista alerta operacional de excesso de duração sem duplicar para a mesma e-bike."""
        existing = self.conn.execute(
            """
            SELECT 1 FROM alertas_manutencao
            WHERE ebike_id = ? AND tipo = 'LIMITE_SESSAO_EXCEDIDO' AND resolvido = 0
            """,
            (ebike_id,),
        ).fetchone()
        if existing is None:
            self.conn.execute(
                """
                INSERT INTO alertas_manutencao
                    (id, ebike_id, tipo, severidade, mensagem, criado_em, resolvido)
                VALUES (?, ?, 'LIMITE_SESSAO_EXCEDIDO', 'ALTA', ?, ?, 0)
                """,
                (
                    f"ALT-{uuid4().hex[:8].upper()}",
                    ebike_id,
                    f"Viagem {viagem_id} ({ebike_id}) excedeu limite contínuo de "
                    f"{self.MAX_CONTINUOUS_RIDE_MINUTES} min ({duracao_min} min) (BR-07, CR-01).",
                    ts,
                ),
            )

    @staticmethod
    def compute_free_slots(capacidade: int, estacionadas: int) -> int:
        """Calcula o número de vagas livres disponíveis numa doca (UC-02.S1)."""
        return max(0, capacidade - estacionadas)

    def list_docas(self, query: str | None = None) -> list[dict[str, object]]:
        """Lista docas oficiais com filtro opcional q, vagas livres e e-bikes (UC-02.S1)."""
        ReservationService(self.conn).expire_overdue_reservations()
        cleaned_query = query.strip().lower() if query else ""
        if cleaned_query:
            pattern = f"%{cleaned_query}%"
            rows = self.conn.execute(
                """
                SELECT d.id, d.nome, d.latitude, d.longitude, d.raio_geofence_m, d.capacidade,
                       COUNT(e.id) AS ebikes_estacionadas,
                       COUNT(CASE WHEN e.estado = 'Disponivel' AND e.bateria_pct > 20 THEN 1 END)
                           AS ebikes_disponiveis
                FROM docas d
                LEFT JOIN ebikes e ON e.doca_id = d.id
                WHERE LOWER(d.nome) LIKE ? OR LOWER(d.id) LIKE ?
                GROUP BY d.id
                ORDER BY d.id
                """,
                (pattern, pattern),
            ).fetchall()
        else:
            rows = self.conn.execute(
                """
                SELECT d.id, d.nome, d.latitude, d.longitude, d.raio_geofence_m, d.capacidade,
                       COUNT(e.id) AS ebikes_estacionadas,
                       COUNT(CASE WHEN e.estado = 'Disponivel' AND e.bateria_pct > 20 THEN 1 END)
                           AS ebikes_disponiveis
                FROM docas d
                LEFT JOIN ebikes e ON e.doca_id = d.id
                GROUP BY d.id
                ORDER BY d.id
                """
            ).fetchall()

        bike_rows = self.conn.execute(
            """
            SELECT id, qr_code, estado, bateria_pct, doca_id
            FROM ebikes
            WHERE doca_id IS NOT NULL
            ORDER BY id
            """
        ).fetchall()
        bikes_by_dock: dict[str, list[dict[str, object]]] = {}
        for brow in bike_rows:
            d_id = str(brow["doca_id"])
            bikes_by_dock.setdefault(d_id, []).append(
                {
                    "id": brow["id"],
                    "qr_code": brow["qr_code"],
                    "estado": brow["estado"],
                    "bateria_pct": brow["bateria_pct"],
                }
            )

        result: list[dict[str, object]] = []
        for row in rows:
            item = dict(row)
            capacidade = int(row["capacidade"])
            estacionadas = int(row["ebikes_estacionadas"])
            item["vagas_livres"] = self.compute_free_slots(capacidade, estacionadas)
            item["ebikes"] = bikes_by_dock.get(str(row["id"]), [])
            result.append(item)
        return result

    @staticmethod
    def _validate_operating_hours() -> None:
        """Valida o horário operacional da rede: 06:00 às 00:00 (BR-01)."""
        override = os.environ.get("UNIBIKE_CURRENT_HOUR")
        hour = int(override) if override is not None else datetime.now().hour
        if not (6 <= hour < 24):
            raise RideError(
                "Rede encerrada: horário de funcionamento é das 06:00 às 00:00 (BR-01).",
                status_code=400,
            )

    @staticmethod
    def normalize_manual_code(code: str) -> str:
        """Normaliza um código alfanumérico manual removendo espaços e convertendo para maiúsculas."""
        return code.strip().upper()

    @staticmethod
    def select_nearest_candidate(
        candidates: list[dict[str, object]], ref_lat: float, ref_lon: float
    ) -> dict[str, object] | None:
        """Seleciona a e-bike funcional mais próxima por Haversine (desempate por maior bateria)."""
        if not candidates:
            return None
        scored: list[tuple[float, int, str, dict[str, object]]] = []
        for cand in candidates:
            lat_val = cand.get("latitude")
            lon_val = cand.get("longitude")
            bat_val = cand.get("bateria_pct")
            c_lat = float(lat_val) if isinstance(lat_val, int | float) else ref_lat
            c_lon = float(lon_val) if isinstance(lon_val, int | float) else ref_lon
            bat = int(bat_val) if isinstance(bat_val, int) else 0
            dist_m = round(haversine_meters(ref_lat, ref_lon, c_lat, c_lon), 1)
            enriched = dict(cand)
            enriched["distancia_m"] = dist_m
            scored.append((dist_m, -bat, str(cand.get("ebike_id", "")), enriched))
        scored.sort(key=lambda item: (item[0], item[1], item[2]))
        return scored[0][3]

    def find_nearest_functional_ebike(
        self,
        exclude_ebike_id: str,
        ref_lat: float | None = None,
        ref_lon: float | None = None,
    ) -> dict[str, object] | None:
        """Encontra a e-bike disponível (>20% bateria) mais próxima da e-bike recusada (UC-01.S3)."""
        rows = self.conn.execute(
            """
            SELECT e.id AS ebike_id, e.qr_code, e.codigo_manual, e.bateria_pct,
                   d.id AS doca_id, d.nome AS doca_nome, d.latitude, d.longitude
            FROM ebikes e
            JOIN docas d ON d.id = e.doca_id
            WHERE e.estado = 'Disponivel' AND e.bateria_pct > 20 AND e.id != ?
            """,
            (exclude_ebike_id,),
        ).fetchall()
        candidates = [dict(row) for row in rows]
        base_lat = ref_lat if ref_lat is not None else 40.6303
        base_lon = ref_lon if ref_lon is not None else -8.6575
        best = self.select_nearest_candidate(candidates, base_lat, base_lon)
        if best is None:
            return None
        return {
            "ebike_id": best["ebike_id"],
            "qr_code": best["qr_code"],
            "codigo_manual": best["codigo_manual"],
            "bateria_pct": best["bateria_pct"],
            "doca_id": best["doca_id"],
            "doca_nome": best["doca_nome"],
            "distancia_m": best["distancia_m"],
        }

    def unlock_by_qr(
        self,
        utilizador_id: str,
        qr_code: str | None = None,
        codigo_manual: str | None = None,
    ) -> dict[str, object]:
        """Valida regras de negócio e envia comando de desbloqueio IoT por QR ou código manual."""
        start = time.perf_counter()
        self._validate_operating_hours()
        ReservationService(self.conn).expire_overdue_reservations()

        cleaned_qr = qr_code.strip() if qr_code else ""
        cleaned_manual = self.normalize_manual_code(codigo_manual) if codigo_manual else ""
        if not cleaned_qr and not cleaned_manual:
            raise RideError("Código QR ou código manual inválido ou vazio.", status_code=400)

        active_ride = self.conn.execute(
            "SELECT id FROM viagens WHERE utilizador_id = ? AND estado = 'EmCurso'",
            (utilizador_id,),
        ).fetchone()
        if active_ride is not None:
            raise RideError(
                "Já possui uma viagem ativa em curso (BR-06).",
                status_code=400,
            )

        if cleaned_manual:
            metodo_desbloqueio = "codigo_manual"
            ebike = self.conn.execute(
                """
                SELECT id, qr_code, codigo_manual, estado, bateria_pct, doca_id, latitude, longitude
                FROM ebikes
                WHERE UPPER(codigo_manual) = ?
                """,
                (cleaned_manual,),
            ).fetchone()
            if ebike is None:
                raise RideError("Código manual de e-bike não encontrado.", status_code=404)
        else:
            metodo_desbloqueio = "qr_code"
            ebike = self.conn.execute(
                """
                SELECT id, qr_code, codigo_manual, estado, bateria_pct, doca_id, latitude, longitude
                FROM ebikes
                WHERE qr_code = ?
                """,
                (cleaned_qr,),
            ).fetchone()
            if ebike is None:
                raise RideError("Código QR de e-bike não encontrado.", status_code=404)

        def _raise_with_suggestion(base_message: str) -> None:
            ref_lat = float(ebike["latitude"]) if ebike["latitude"] is not None else None
            ref_lon = float(ebike["longitude"]) if ebike["longitude"] is not None else None
            suggestion = self.find_nearest_functional_ebike(str(ebike["id"]), ref_lat, ref_lon)
            if suggestion is not None:
                full_msg = (
                    f"{base_message} Sugestão mais próxima: {suggestion['ebike_id']} "
                    f"({suggestion['bateria_pct']}% em {suggestion['doca_nome']}, {suggestion['qr_code']})."
                )
            else:
                full_msg = base_message
            raise RideError(full_msg, status_code=400, extra={"sugestao_ebike": suggestion})

        own_reservation_id: str | None = None
        if ebike["estado"] == "Reservada":
            own_res = self.conn.execute(
                """
                SELECT id FROM reservas
                WHERE ebike_id = ? AND utilizador_id = ? AND estado = 'Ativa'
                """,
                (ebike["id"], utilizador_id),
            ).fetchone()
            if own_res is None:
                _raise_with_suggestion(
                    "Esta e-bike encontra-se reservada por outro utilizador (UC-03.S1)."
                )
            else:
                own_reservation_id = str(own_res["id"])
        elif ebike["estado"] != "Disponivel" or ebike["doca_id"] is None:
            _raise_with_suggestion("A e-bike não está disponível numa doca oficial.")

        if int(ebike["bateria_pct"]) <= 20:
            _raise_with_suggestion(
                "Bateria insuficiente (<= 20%) para iniciar viagem (BR-05)."
            )

        viagem_id = f"VG-{uuid4().hex[:8].upper()}"
        inicio_ts = datetime.now(UTC).isoformat()

        try:
            self.conn.execute("BEGIN IMMEDIATE")
            expected_state = "Reservada" if own_reservation_id else "Disponivel"
            updated = self.conn.execute(
                """
                UPDATE ebikes
                SET estado = 'Em Viagem', doca_id = NULL
                WHERE id = ? AND estado = ? AND bateria_pct > 20
                """,
                (ebike["id"], expected_state),
            )
            if updated.rowcount != 1:
                raise RideError(
                    "A e-bike deixou de estar disponível.",
                    status_code=400,
                )

            if not self.iot_simulator.send_unlock_command(ebike["id"]):
                raise RideError(
                    "Falha na confirmação de abertura da tranca IoT (RNF-01).",
                    status_code=503,
                )

            if own_reservation_id:
                self.conn.execute(
                    "UPDATE reservas SET estado = 'Consumida' WHERE id = ?",
                    (own_reservation_id,),
                )

            self.conn.execute(
                """
                INSERT INTO viagens (id, utilizador_id, ebike_id, doca_origem_id, estado, inicio_ts)
                VALUES (?, ?, ?, ?, 'EmCurso', ?)
                """,
                (viagem_id, utilizador_id, ebike["id"], ebike["doca_id"], inicio_ts),
            )
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        return {
            "cadeado_aberto": True,
            "metodo_desbloqueio": metodo_desbloqueio,
            "elapsed_ms": elapsed_ms,
            "ebike_estado": "Em Viagem",
            "viagem": {
                "id": viagem_id,
                "utilizador_id": utilizador_id,
                "ebike_id": ebike["id"],
                "doca_origem_id": ebike["doca_id"],
                "estado": "EmCurso",
                "inicio_ts": inicio_ts,
            },
        }

    def get_active_ride(
        self, utilizador_id: str, duracao_simulada_min: int | None = None
    ) -> dict[str, object]:
        """Devolve os detalhes da viagem ativa em curso do utilizador com estado BR-07 (CR-01)."""
        row = self.conn.execute(
            """
            SELECT v.id, v.utilizador_id, v.ebike_id, v.doca_origem_id, v.estado, v.inicio_ts,
                   d.nome AS doca_origem_nome
            FROM viagens v
            JOIN docas d ON d.id = v.doca_origem_id
            WHERE v.utilizador_id = ? AND v.estado = 'EmCurso'
            """,
            (utilizador_id,),
        ).fetchone()
        if row is None:
            raise RideError("Utilizador sem viagem ativa no momento.", status_code=404)

        now = datetime.now(UTC)
        if duracao_simulada_min is not None and os.environ.get("UNIBIKE_ENV") != "production":
            duracao_seg = max(0, duracao_simulada_min * 60)
        else:
            inicio_dt = datetime.fromisoformat(row["inicio_ts"])
            if inicio_dt.tzinfo is None:
                inicio_dt = inicio_dt.replace(tzinfo=UTC)
            duracao_seg = max(0, int((now - inicio_dt).total_seconds()))

        duration_info = self.evaluate_session_duration(duracao_seg)
        if duration_info["limite_sessao_excedido"]:
            dur_min = duration_info["duracao_min"]
            self._ensure_overtime_alert(
                str(row["ebike_id"]),
                str(row["id"]),
                int(dur_min) if isinstance(dur_min, int) else 0,
                now.isoformat(),
            )
            self.conn.commit()

        result = dict(row)
        result.update(duration_info)
        return result

    def lock_and_end_ride(
        self,
        utilizador_id: str,
        viagem_id: str,
        doca_destino_id: str,
        latitude: float,
        longitude: float,
        duracao_simulada_min: int | None = None,
        forcar_fora_doca: bool = False,
    ) -> dict[str, object]:
        """Valida geofence (BR-04), limite 90 min (BR-07), trata abandono fora de doca (UC-04.S2) e calcula CO2."""
        start = time.perf_counter()
        ride = self.conn.execute(
            """
            SELECT v.id, v.utilizador_id, v.ebike_id, v.doca_origem_id, v.inicio_ts,
                   u.organizacao_id
            FROM viagens v
            JOIN utilizadores u ON u.id = v.utilizador_id
            WHERE v.id = ? AND v.utilizador_id = ? AND v.estado = 'EmCurso'
            """,
            (viagem_id, utilizador_id),
        ).fetchone()
        if ride is None:
            raise RideError("Viagem ativa não encontrada para este utilizador.", status_code=404)

        dest_dock = self.conn.execute(
            """
            SELECT id, nome, latitude, longitude, raio_geofence_m
            FROM docas
            WHERE id = ?
            """,
            (doca_destino_id,),
        ).fetchone()
        if dest_dock is None:
            raise RideError("Doca de destino não encontrada.", status_code=404)

        dist_to_dock_m = haversine_meters(
            latitude, longitude, float(dest_dock["latitude"]), float(dest_dock["longitude"])
        )
        radius_m = float(dest_dock["raio_geofence_m"])
        outside_geofence = dist_to_dock_m > radius_m
        if outside_geofence and not forcar_fora_doca:
            raise RideError(
                f"Bicicleta fora do raio de geofence da doca oficial ({dist_to_dock_m:.1f}m > "
                f"{dest_dock['raio_geofence_m']}m) (BR-04).",
                status_code=400,
            )

        penalizacao_eur = self.compute_out_of_dock_penalty(
            dist_to_dock_m, radius_m, forcar_fora_doca
        )
        abandono_fora_doca = outside_geofence and forcar_fora_doca
        aviso_penalizacao = (
            f"Abandono fora de doca oficial ({dist_to_dock_m:.1f}m > {radius_m}m): "
            f"taxa de penalização de {penalizacao_eur:.2f} € aplicada e recolha urgente acionada (BR-04, UC-04.S2)."
            if abandono_fora_doca
            else None
        )
        viagem_estado = "ConcluidaForaDoca" if abandono_fora_doca else "Concluida"
        ebike_estado = "Recolha Urgente" if abandono_fora_doca else "Disponivel"
        final_doca_id = None if abandono_fora_doca else doca_destino_id
        final_lat = latitude if abandono_fora_doca else float(dest_dock["latitude"])
        final_lon = longitude if abandono_fora_doca else float(dest_dock["longitude"])

        origin_dock = self.conn.execute(
            "SELECT latitude, longitude FROM docas WHERE id = ?",
            (ride["doca_origem_id"],),
        ).fetchone()
        ride_meters = (
            haversine_meters(
                float(origin_dock["latitude"]),
                float(origin_dock["longitude"]),
                final_lat,
                final_lon,
            )
            if origin_dock
            else 0.0
        )
        distancia_km = round(ride_meters / 1000.0, 2) if ride_meters >= 50 else 0.50
        co2_poupado_kg = round(distancia_km * CO2_KG_PER_KM, 2)

        fim_dt = datetime.now(UTC)
        if duracao_simulada_min is not None and os.environ.get("UNIBIKE_ENV") != "production":
            duracao_seg = max(1, duracao_simulada_min * 60)
        else:
            inicio_dt = datetime.fromisoformat(ride["inicio_ts"])
            if inicio_dt.tzinfo is None:
                inicio_dt = inicio_dt.replace(tzinfo=UTC)
            duracao_seg = max(1, int((fim_dt - inicio_dt).total_seconds()))
        fim_ts = fim_dt.isoformat()
        duration_info = self.evaluate_session_duration(duracao_seg)

        try:
            self.conn.execute("BEGIN IMMEDIATE")
            if not self.iot_simulator.send_lock_command(ride["ebike_id"]):
                raise RideError(
                    "Falha na confirmação do bloqueio físico da tranca IoT (RNF-06).",
                    status_code=503,
                )

            self.conn.execute(
                """
                UPDATE viagens
                SET doca_destino_id = ?, estado = ?,
                    distancia_km = ?, co2_poupado_kg = ?, fim_ts = ?
                WHERE id = ? AND estado = 'EmCurso'
                """,
                (final_doca_id, viagem_estado, distancia_km, co2_poupado_kg, fim_ts, viagem_id),
            )
            self.conn.execute(
                """
                UPDATE ebikes
                SET estado = ?, doca_id = ?, latitude = ?, longitude = ?, ultimo_heartbeat = ?
                WHERE id = ?
                """,
                (
                    ebike_estado,
                    final_doca_id,
                    final_lat,
                    final_lon,
                    fim_ts,
                    ride["ebike_id"],
                ),
            )
            self.conn.execute(
                """
                INSERT INTO metricas_esg (organizacao_id, total_viagens, total_km, total_co2_poupado_kg)
                VALUES (?, 1, ?, ?)
                ON CONFLICT(organizacao_id) DO UPDATE SET
                    total_viagens = total_viagens + 1,
                    total_km = ROUND(total_km + excluded.total_km, 2),
                    total_co2_poupado_kg = ROUND(total_co2_poupado_kg + excluded.total_co2_poupado_kg, 2)
                """,
                (ride["organizacao_id"], distancia_km, co2_poupado_kg),
            )
            if abandono_fora_doca:
                self.conn.execute(
                    """
                    INSERT INTO alertas_manutencao
                        (id, ebike_id, tipo, severidade, mensagem, criado_em, resolvido)
                    VALUES (?, ?, 'ABANDONO_FORA_DOCA', 'PRIORITARIA', ?, ?, 0)
                    """,
                    (
                        f"ALT-{uuid4().hex[:8].upper()}",
                        ride["ebike_id"],
                        f"e-Bike {ride['ebike_id']} abandonada fora de doca oficial "
                        f"({final_lat:.4f}, {final_lon:.4f}) — Recolha Urgente (BR-04, UC-04.S2).",
                        fim_ts,
                    ),
                )
            if duration_info["limite_sessao_excedido"]:
                dur_min = duration_info["duracao_min"]
                self._ensure_overtime_alert(
                    str(ride["ebike_id"]),
                    viagem_id,
                    int(dur_min) if isinstance(dur_min, int) else 0,
                    fim_ts,
                )
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        return {
            "cadeado_fechado": True,
            "elapsed_ms": elapsed_ms,
            "ebike_estado": ebike_estado,
            "doca_destino_nome": None if abandono_fora_doca else dest_dock["nome"],
            "abandono_fora_doca": abandono_fora_doca,
            "penalizacao_eur": penalizacao_eur,
            "aviso_penalizacao": aviso_penalizacao,
            "duracao_seg": duracao_seg,
            "duracao_min": duration_info["duracao_min"],
            "limite_sessao_min": duration_info["limite_sessao_min"],
            "limite_sessao_excedido": duration_info["limite_sessao_excedido"],
            "aviso_limite_sessao": duration_info["aviso_limite_sessao"],
            "distancia_km": distancia_km,
            "co2_poupado_kg": co2_poupado_kg,
            "viagem": {
                "id": viagem_id,
                "ebike_id": ride["ebike_id"],
                "doca_origem_id": ride["doca_origem_id"],
                "doca_destino_id": final_doca_id,
                "estado": viagem_estado,
                "distancia_km": distancia_km,
                "co2_poupado_kg": co2_poupado_kg,
                "inicio_ts": ride["inicio_ts"],
                "fim_ts": fim_ts,
            },
        }


class ReservationService:
    """Serviço de reservas antecipadas de e-bikes (UC-03.S1)."""

    RESERVATION_DURATION_MINUTES = 15  # Duração da reserva em minutos (UC-03.S1)

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    @staticmethod
    def is_expired(expira_em_iso: str, reference_time: datetime | None = None) -> bool:
        """Verifica se o prazo de validade da reserva já foi ultrapassado."""
        now = reference_time or datetime.now(UTC)
        exp_dt = datetime.fromisoformat(expira_em_iso)
        if exp_dt.tzinfo is None:
            exp_dt = exp_dt.replace(tzinfo=UTC)
        return now >= exp_dt

    def expire_overdue_reservations(self, reference_time: datetime | None = None) -> list[str]:
        """Expira automaticamente reservas cujo prazo terminou e devolve e-bikes a 'Disponivel'."""
        now = reference_time or datetime.now(UTC)
        rows = self.conn.execute(
            "SELECT id, ebike_id, expira_em FROM reservas WHERE estado = 'Ativa'"
        ).fetchall()
        expired_ids: list[str] = []
        for row in rows:
            if self.is_expired(str(row["expira_em"]), reference_time=now):
                self.conn.execute(
                    "UPDATE reservas SET estado = 'Expirada' WHERE id = ?",
                    (row["id"],),
                )
                self.conn.execute(
                    "UPDATE ebikes SET estado = 'Disponivel' WHERE id = ? AND estado = 'Reservada'",
                    (row["ebike_id"],),
                )
                expired_ids.append(str(row["id"]))
        if expired_ids:
            self.conn.commit()
        return expired_ids

    def create_reservation(self, utilizador_id: str, ebike_id: str) -> dict[str, object]:
        """Reserva uma e-bike disponível (>20% bateria) bloqueando-a a outros utilizadores."""
        self.expire_overdue_reservations()

        active_ride = self.conn.execute(
            "SELECT id FROM viagens WHERE utilizador_id = ? AND estado = 'EmCurso'",
            (utilizador_id,),
        ).fetchone()
        if active_ride is not None:
            raise ReservationError(
                "Não pode reservar enquanto possui uma viagem ativa (BR-06).",
                status_code=400,
            )

        active_res = self.conn.execute(
            "SELECT id FROM reservas WHERE utilizador_id = ? AND estado = 'Ativa'",
            (utilizador_id,),
        ).fetchone()
        if active_res is not None:
            raise ReservationError(
                "Já possui uma reserva ativa em curso (BR-06).",
                status_code=400,
            )

        bike = self.conn.execute(
            "SELECT id, estado, bateria_pct, doca_id FROM ebikes WHERE id = ?",
            (ebike_id,),
        ).fetchone()
        if bike is None:
            raise ReservationError("e-Bike não encontrada.", status_code=404)
        if bike["estado"] != "Disponivel" or bike["doca_id"] is None:
            raise ReservationError(
                "A e-bike não está disponível para reserva.",
                status_code=400,
            )
        if int(bike["bateria_pct"]) <= 20:
            raise ReservationError(
                "Bateria insuficiente (<= 20%) para reservar esta e-bike (BR-05).",
                status_code=400,
            )

        now = datetime.now(UTC)
        expira_dt = now + timedelta(minutes=self.RESERVATION_DURATION_MINUTES)
        res_id = f"RES-{uuid4().hex[:8].upper()}"
        criada_em = now.isoformat()
        expira_em = expira_dt.isoformat()

        try:
            self.conn.execute("BEGIN IMMEDIATE")
            updated = self.conn.execute(
                """
                UPDATE ebikes
                SET estado = 'Reservada'
                WHERE id = ? AND estado = 'Disponivel' AND bateria_pct > 20
                """,
                (ebike_id,),
            )
            if updated.rowcount != 1:
                raise ReservationError("A e-bike deixou de estar disponível.", status_code=400)
            self.conn.execute(
                """
                INSERT INTO reservas (id, utilizador_id, ebike_id, estado, criada_em, expira_em)
                VALUES (?, ?, ?, 'Ativa', ?, ?)
                """,
                (res_id, utilizador_id, ebike_id, criada_em, expira_em),
            )
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

        return {
            "id": res_id,
            "utilizador_id": utilizador_id,
            "ebike_id": ebike_id,
            "ebike_estado": "Reservada",
            "estado": "Ativa",
            "duracao_min": self.RESERVATION_DURATION_MINUTES,
            "criada_em": criada_em,
            "expira_em": expira_em,
            "segundos_restantes": self.RESERVATION_DURATION_MINUTES * 60,
        }

    def get_active_reservation(
        self, utilizador_id: str, simular_expiracao: bool = False
    ) -> dict[str, object]:
        """Consulta a reserva ativa e expira automaticamente se o prazo terminou (CT-03.2)."""
        now = datetime.now(UTC)
        if simular_expiracao and os.environ.get("UNIBIKE_ENV") != "production":
            future_ref = now + timedelta(minutes=self.RESERVATION_DURATION_MINUTES + 1)
            expired_ids = self.expire_overdue_reservations(reference_time=future_ref)
        else:
            expired_ids = self.expire_overdue_reservations(reference_time=now)

        row = self.conn.execute(
            """
            SELECT id, utilizador_id, ebike_id, estado, criada_em, expira_em
            FROM reservas
            WHERE utilizador_id = ? AND estado = 'Ativa'
            """,
            (utilizador_id,),
        ).fetchone()
        if row is not None:
            exp_dt = datetime.fromisoformat(row["expira_em"])
            if exp_dt.tzinfo is None:
                exp_dt = exp_dt.replace(tzinfo=UTC)
            remaining = max(0, int((exp_dt - now).total_seconds()))
            return {
                "id": row["id"],
                "utilizador_id": row["utilizador_id"],
                "ebike_id": row["ebike_id"],
                "ebike_estado": "Reservada",
                "estado": "Ativa",
                "duracao_min": self.RESERVATION_DURATION_MINUTES,
                "criada_em": row["criada_em"],
                "expira_em": row["expira_em"],
                "segundos_restantes": remaining,
            }

        if expired_ids or simular_expiracao:
            expired_row = self.conn.execute(
                """
                SELECT id, ebike_id, expira_em
                FROM reservas
                WHERE utilizador_id = ? AND estado = 'Expirada'
                ORDER BY expira_em DESC LIMIT 1
                """,
                (utilizador_id,),
            ).fetchone()
            if expired_row is not None:
                return {
                    "id": expired_row["id"],
                    "ebike_id": expired_row["ebike_id"],
                    "ebike_estado": "Disponivel",
                    "estado": "Expirada",
                    "mensagem": "Reserva expirada após 15 minutos — a e-bike voltou a ficar disponível (CT-03.2).",
                }

        raise ReservationError("Utilizador sem reserva ativa no momento.", status_code=404)

    def cancel_reservation(self, utilizador_id: str, reserva_id: str) -> dict[str, object]:
        """Cancela uma reserva ativa antes do prazo e repõe a e-bike em 'Disponivel'."""
        self.expire_overdue_reservations()
        row = self.conn.execute(
            """
            SELECT id, ebike_id FROM reservas
            WHERE id = ? AND utilizador_id = ? AND estado = 'Ativa'
            """,
            (reserva_id, utilizador_id),
        ).fetchone()
        if row is None:
            raise ReservationError("Reserva ativa não encontrada para este utilizador.", status_code=404)

        self.conn.execute("UPDATE reservas SET estado = 'Cancelada' WHERE id = ?", (reserva_id,))
        self.conn.execute(
            "UPDATE ebikes SET estado = 'Disponivel' WHERE id = ? AND estado = 'Reservada'",
            (row["ebike_id"],),
        )
        self.conn.commit()
        return {
            "id": reserva_id,
            "ebike_id": row["ebike_id"],
            "ebike_estado": "Disponivel",
            "estado": "Cancelada",
        }


class TelemetryService:
    """Serviço de ingestão de telemetria e monitorização da frota (UC-06.S1 / CR-01)."""

    HEARTBEAT_TIMEOUT_SECONDS = 2 * 3600  # 2 horas (CT-06.3)
    CRITICAL_BATTERY_THRESHOLD_PCT = 20  # BR-05 (CR-01: subiu de 15% para 20%)

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    @staticmethod
    def classify_battery_color(bateria_pct: int) -> str:
        """Classifica nível de carga por cor conforme CT-06.1 e BR-05."""
        if bateria_pct > 50:
            return "verde"
        if bateria_pct >= 20:
            return "amarelo"
        return "vermelho"

    def ingest_telemetry(
        self,
        ebike_id: str,
        bateria_pct: int,
        latitude: float,
        longitude: float,
        timestamp: str | None = None,
    ) -> dict[str, object]:
        """Processa pacote de telemetria IoT e gera alerta se carga < 20% (BR-05, CR-01)."""
        if not (0 <= bateria_pct <= 100):
            raise TelemetryError("Percentagem de bateria inválida (0-100).", status_code=400)

        bike = self.conn.execute(
            "SELECT id, estado FROM ebikes WHERE id = ?",
            (ebike_id,),
        ).fetchone()
        if bike is None:
            raise TelemetryError("e-Bike não encontrada.", status_code=404)

        ts = timestamp or datetime.now(UTC).isoformat()
        new_estado = "Disponivel" if bike["estado"] == "Sem Sinal / Offline" else bike["estado"]

        log_id = f"TEL-{uuid4().hex[:8].upper()}"
        self.conn.execute(
            """
            INSERT INTO telemetria_logs (id, ebike_id, bateria_pct, latitude, longitude, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (log_id, ebike_id, bateria_pct, latitude, longitude, ts),
        )
        self.conn.execute(
            """
            UPDATE ebikes
            SET bateria_pct = ?, latitude = ?, longitude = ?, ultimo_heartbeat = ?, estado = ?
            WHERE id = ?
            """,
            (bateria_pct, latitude, longitude, ts, new_estado, ebike_id),
        )

        alerta_gerado = False
        if bateria_pct < self.CRITICAL_BATTERY_THRESHOLD_PCT:
            self.conn.execute(
                """
                INSERT INTO alertas_manutencao
                    (id, ebike_id, tipo, severidade, mensagem, criado_em, resolvido)
                VALUES (?, ?, 'BATERIA_CRITICA', 'ALTA', ?, ?, 0)
                """,
                (
                    f"ALT-{uuid4().hex[:8].upper()}",
                    ebike_id,
                    f"Bateria crítica ({bateria_pct}% < {self.CRITICAL_BATTERY_THRESHOLD_PCT}%) — "
                    "requer recolha/recarga (BR-05, CR-01).",
                    ts,
                ),
            )
            alerta_gerado = True

        self.conn.commit()
        return {
            "log_id": log_id,
            "ebike_id": ebike_id,
            "bateria_pct": bateria_pct,
            "cor_bateria": self.classify_battery_color(bateria_pct),
            "alerta_bateria_critica": alerta_gerado,
            "timestamp": ts,
        }

    def check_heartbeats(self, reference_time: datetime | None = None) -> list[str]:
        """Sinaliza como 'Sem Sinal / Offline' e-bikes sem telemetria há mais de 2 horas."""
        now = reference_time or datetime.now(UTC)
        rows = self.conn.execute(
            "SELECT id, estado, ultimo_heartbeat FROM ebikes WHERE ultimo_heartbeat IS NOT NULL"
        ).fetchall()

        marked_offline: list[str] = []
        for row in rows:
            last_hb = datetime.fromisoformat(row["ultimo_heartbeat"])
            if last_hb.tzinfo is None:
                last_hb = last_hb.replace(tzinfo=UTC)
            elapsed = (now - last_hb).total_seconds()
            if elapsed > self.HEARTBEAT_TIMEOUT_SECONDS and row["estado"] != "Sem Sinal / Offline":
                self.conn.execute(
                    "UPDATE ebikes SET estado = 'Sem Sinal / Offline' WHERE id = ?",
                    (row["id"],),
                )
                self.conn.execute(
                    """
                    INSERT INTO alertas_manutencao
                        (id, ebike_id, tipo, severidade, mensagem, criado_em, resolvido)
                    VALUES (?, ?, 'SEM_SINAL', 'PRIORITARIA', ?, ?, 0)
                    """,
                    (
                        f"ALT-{uuid4().hex[:8].upper()}",
                        row["id"],
                        f"e-Bike {row['id']} sem sinal de telemetria há mais de 2 horas (CT-06.3).",
                        now.isoformat(),
                    ),
                )
                marked_offline.append(row["id"])

        if marked_offline:
            self.conn.commit()
        return marked_offline

    def get_live_telemetry(self, reference_time: datetime | None = None) -> dict[str, object]:
        """Devolve estado consolidado da frota para a consola operacional (RNF-02 <= 30s)."""
        self.check_heartbeats(reference_time)
        bikes = self.conn.execute(
            """
            SELECT id, qr_code, estado, bateria_pct, latitude, longitude, doca_id, ultimo_heartbeat
            FROM ebikes
            ORDER BY id
            """
        ).fetchall()
        enriched_bikes = [
            {
                **dict(b),
                "cor_bateria": self.classify_battery_color(int(b["bateria_pct"])),
            }
            for b in bikes
        ]

        alerts = self.conn.execute(
            """
            SELECT id, ebike_id, tipo, severidade, mensagem, criado_em
            FROM alertas_manutencao
            WHERE resolvido = 0
            ORDER BY criado_em DESC
            """
        ).fetchall()

        return {
            "refresh_interval_s": 15,
            "ebikes": enriched_bikes,
            "alertas": [dict(a) for a in alerts],
        }


class ESGService:
    """Serviço de consulta agregada e exportação de relatórios ESG (UC-08.S1)."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    @staticmethod
    def _build_minimal_pdf(lines: list[str]) -> bytes:
        """Constrói um documento PDF 1.4 válido sem dependências externas (< 5s)."""
        escaped_ops = []
        y = 760
        for line in lines:
            safe = (
                line.replace("\\", "\\\\")
                .replace("(", "\\(")
                .replace(")", "\\)")
                .encode("latin-1", "replace")
                .decode("latin-1")
            )
            escaped_ops.append(f"BT /F1 12 Tf 50 {y} Td ({safe}) Tj ET")
            y -= 20

        stream_data = "\n".join(escaped_ops).encode("latin-1")
        objects = [
            b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
            b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
            (
                b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n"
            ),
            (
                f"4 0 obj << /Length {len(stream_data)} >>\nstream\n".encode("ascii")
                + stream_data
                + b"\nendstream\nendobj\n"
            ),
            b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        ]

        buffer = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for obj in objects:
            offsets.append(len(buffer))
            buffer.extend(obj)

        xref_pos = len(buffer)
        buffer.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
        for off in offsets[1:]:
            buffer.extend(f"{off:010d} 00000 n \n".encode("ascii"))
        buffer.extend(
            f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
                "ascii"
            )
        )
        return bytes(buffer)

    def get_dashboard(
        self,
        organizacao_id: str,
        data_inicio: str | None = None,
        data_fim: str | None = None,
    ) -> dict[str, object]:
        """Devolve indicadores consolidados e estritamente anónimos da organização (BR-03)."""
        org = self.conn.execute(
            "SELECT id, nome FROM organizacoes WHERE id = ?",
            (organizacao_id,),
        ).fetchone()
        if org is None:
            raise ESGError("Organização cliente não encontrada.", status_code=404)

        if data_inicio or data_fim:
            start_ts = f"{data_inicio}T00:00:00" if data_inicio else "1970-01-01T00:00:00"
            end_ts = f"{data_fim}T23:59:59.999999" if data_fim else "9999-12-31T23:59:59"
            row = self.conn.execute(
                """
                SELECT
                    COUNT(v.id) AS total_viagens,
                    COALESCE(ROUND(SUM(v.distancia_km), 2), 0.0) AS total_km,
                    COALESCE(ROUND(SUM(v.co2_poupado_kg), 2), 0.0) AS total_co2_poupado_kg
                FROM viagens v
                JOIN utilizadores u ON u.id = v.utilizador_id
                WHERE u.organizacao_id = ?
                  AND v.estado = 'Concluida'
                  AND v.fim_ts >= ?
                  AND v.fim_ts <= ?
                """,
                (organizacao_id, start_ts, end_ts),
            ).fetchone()
            total_viagens = int(row["total_viagens"])
            total_km = float(row["total_km"])
            total_co2 = float(row["total_co2_poupado_kg"])
        else:
            row = self.conn.execute(
                """
                SELECT total_viagens, total_km, total_co2_poupado_kg
                FROM metricas_esg
                WHERE organizacao_id = ?
                """,
                (organizacao_id,),
            ).fetchone()
            total_viagens = int(row["total_viagens"]) if row else 0
            total_km = float(row["total_km"]) if row else 0.0
            total_co2 = float(row["total_co2_poupado_kg"]) if row else 0.0

        mensagem_sugestao = (
            "Sem viagens registadas no período selecionado. Sugerimos alargar o intervalo de datas."
            if total_viagens == 0
            else None
        )
        return {
            "organizacao_id": org["id"],
            "organizacao_nome": org["nome"],
            "periodo": {"data_inicio": data_inicio, "data_fim": data_fim},
            "total_viagens": total_viagens,
            "total_km": total_km,
            "total_co2_poupado_kg": total_co2,
            "mensagem_sugestao": mensagem_sugestao,
        }

    def export_report(
        self,
        organizacao_id: str,
        formato: str = "pdf",
        data_inicio: str | None = None,
        data_fim: str | None = None,
    ) -> tuple[bytes, str, str]:
        """Gera relatório executivo anónimo em PDF ou CSV em < 5s (RNF-04)."""
        summary = self.get_dashboard(organizacao_id, data_inicio, data_fim)
        fmt = formato.strip().lower()
        if fmt not in {"pdf", "csv"}:
            raise ESGError("Formato de exportação inválido (use 'pdf' ou 'csv').", status_code=400)

        if fmt == "csv":
            csv_content = (
                "organizacao_id,organizacao_nome,data_inicio,data_fim,"
                "total_viagens,total_km,total_co2_poupado_kg\n"
                f"{summary['organizacao_id']},{summary['organizacao_nome']},"
                f"{data_inicio or ''},{data_fim or ''},"
                f"{summary['total_viagens']},{summary['total_km']},"
                f"{summary['total_co2_poupado_kg']}\n"
            ).encode()
            return csv_content, "text/csv; charset=utf-8", "relatorio-esg.csv"

        lines = [
            "Uni-Bike - Relatorio Executivo ESG (Ambito 3)",
            f"Organizacao: {summary['organizacao_nome']} ({summary['organizacao_id']})",
            f"Periodo: {data_inicio or 'Global'} ate {data_fim or 'Atual'}",
            f"Total de Viagens Realizadas: {summary['total_viagens']}",
            f"Distancia Total Percorrida (km): {summary['total_km']}",
            f"Emissoes CO2 Evitadas (kg): {summary['total_co2_poupado_kg']}",
            "Nota RGPD: Dados estritamente agregados e anonimos.",
        ]
        pdf_bytes = self._build_minimal_pdf(lines)
        return pdf_bytes, "application/pdf", "relatorio-esg.pdf"
