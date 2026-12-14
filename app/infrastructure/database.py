"""Persistência SQLite e gestão de esquema para o sistema Uni-Bike."""

import os
import sqlite3
from collections.abc import Iterator
from pathlib import Path

DEFAULT_DB_PATH = (
    Path("/tmp/unibike.db")
    if os.environ.get("VERCEL")
    else Path(__file__).resolve().parent.parent.parent / "unibike.db"
)


def get_db_path() -> str:
    """Devolve o caminho configurado para a base de dados SQLite."""
    return os.environ.get("UNIBIKE_DB_PATH", str(DEFAULT_DB_PATH))


def get_connection() -> sqlite3.Connection:
    """Abre uma ligação SQLite com row_factory configurado para acesso por nome de coluna."""
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(conn: sqlite3.Connection | None = None) -> None:
    """Cria as tabelas base do modelo de domínio se ainda não existirem."""
    own_conn = conn is None
    if conn is None:
        conn = get_connection()

    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS organizacoes (
                id TEXT PRIMARY KEY,
                nome TEXT NOT NULL,
                dominio_email TEXT NOT NULL UNIQUE,
                contrato_ativo INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS utilizadores (
                id TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                nome TEXT NOT NULL,
                organizacao_id TEXT NOT NULL,
                ativo INTEGER NOT NULL DEFAULT 1,
                password TEXT NOT NULL DEFAULT 'demo123',
                role TEXT NOT NULL DEFAULT 'user',
                FOREIGN KEY (organizacao_id) REFERENCES organizacoes(id)
            );

            CREATE TABLE IF NOT EXISTS docas (
                id TEXT PRIMARY KEY,
                nome TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                raio_geofence_m REAL NOT NULL DEFAULT 15.0,
                capacidade INTEGER NOT NULL DEFAULT 10
            );

            CREATE TABLE IF NOT EXISTS ebikes (
                id TEXT PRIMARY KEY,
                qr_code TEXT NOT NULL UNIQUE,
                codigo_manual TEXT UNIQUE,
                estado TEXT NOT NULL DEFAULT 'Disponivel',
                bateria_pct INTEGER NOT NULL DEFAULT 100,
                latitude REAL,
                longitude REAL,
                doca_id TEXT,
                ultimo_heartbeat TEXT,
                FOREIGN KEY (doca_id) REFERENCES docas(id)
            );

            CREATE TABLE IF NOT EXISTS viagens (
                id TEXT PRIMARY KEY,
                utilizador_id TEXT NOT NULL,
                ebike_id TEXT NOT NULL,
                doca_origem_id TEXT NOT NULL,
                doca_destino_id TEXT,
                estado TEXT NOT NULL DEFAULT 'EmCurso',
                distancia_km REAL NOT NULL DEFAULT 0.0,
                co2_poupado_kg REAL NOT NULL DEFAULT 0.0,
                inicio_ts TEXT NOT NULL,
                fim_ts TEXT,
                FOREIGN KEY (utilizador_id) REFERENCES utilizadores(id),
                FOREIGN KEY (ebike_id) REFERENCES ebikes(id),
                FOREIGN KEY (doca_origem_id) REFERENCES docas(id),
                FOREIGN KEY (doca_destino_id) REFERENCES docas(id)
            );

            CREATE TABLE IF NOT EXISTS metricas_esg (
                organizacao_id TEXT PRIMARY KEY,
                total_viagens INTEGER NOT NULL DEFAULT 0,
                total_km REAL NOT NULL DEFAULT 0.0,
                total_co2_poupado_kg REAL NOT NULL DEFAULT 0.0,
                FOREIGN KEY (organizacao_id) REFERENCES organizacoes(id)
            );

            CREATE TABLE IF NOT EXISTS telemetria_logs (
                id TEXT PRIMARY KEY,
                ebike_id TEXT NOT NULL,
                bateria_pct INTEGER NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (ebike_id) REFERENCES ebikes(id)
            );

            CREATE TABLE IF NOT EXISTS alertas_manutencao (
                id TEXT PRIMARY KEY,
                ebike_id TEXT NOT NULL,
                tipo TEXT NOT NULL,
                severidade TEXT NOT NULL,
                mensagem TEXT NOT NULL,
                criado_em TEXT NOT NULL,
                resolvido INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (ebike_id) REFERENCES ebikes(id)
            );

            CREATE TABLE IF NOT EXISTS reservas (
                id TEXT PRIMARY KEY,
                utilizador_id TEXT NOT NULL,
                ebike_id TEXT NOT NULL,
                estado TEXT NOT NULL DEFAULT 'Ativa',
                criada_em TEXT NOT NULL,
                expira_em TEXT NOT NULL,
                FOREIGN KEY (utilizador_id) REFERENCES utilizadores(id),
                FOREIGN KEY (ebike_id) REFERENCES ebikes(id)
            );
            """
        )
        ebike_cols = {
            row["name"] for row in conn.execute("PRAGMA table_info(ebikes)").fetchall()
        }
        if "codigo_manual" not in ebike_cols:
            conn.execute("ALTER TABLE ebikes ADD COLUMN codigo_manual TEXT")
        conn.commit()
    finally:
        if own_conn:
            conn.close()


def seed_initial_data(conn: sqlite3.Connection | None = None) -> None:
    """Insere dados iniciais mínimos (organizações, utilizadores, docas e e-bikes) de forma idempotente."""
    own_conn = conn is None
    if conn is None:
        conn = get_connection()

    try:
        conn.execute(
            """
            INSERT OR IGNORE INTO organizacoes (id, nome, dominio_email, contrato_ativo)
            VALUES ('ORG-VELOTECH', 'VeloTech Solutions', 'velotech.pt', 1);
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO organizacoes (id, nome, dominio_email, contrato_ativo)
            VALUES ('ORG-INATIVA', 'InovaCorp Expirada', 'expirada.pt', 0);
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO utilizadores (id, email, nome, organizacao_id, ativo, password, role)
            VALUES ('USR-001', 'colaborador@velotech.pt', 'Utilizador Demo', 'ORG-VELOTECH', 1, 'demo123', 'user');
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO utilizadores (id, email, nome, organizacao_id, ativo, password, role)
            VALUES ('USR-ADMIN', 'admin@velotech.pt', 'Admin VeloTech', 'ORG-VELOTECH', 1, 'admin123', 'admin');
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO utilizadores (id, email, nome, organizacao_id, ativo, password, role)
            VALUES ('USR-002', 'suspenso@velotech.pt', 'Utilizador Suspenso', 'ORG-VELOTECH', 0, 'demo123', 'user');
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO utilizadores (id, email, nome, organizacao_id, ativo, password, role)
            VALUES ('USR-003', 'colab@expirada.pt', 'Colaborador Inativo', 'ORG-INATIVA', 1, 'demo123', 'user');
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO docas (id, nome, latitude, longitude, raio_geofence_m, capacidade)
            VALUES
                ('DOCA-01', 'Cais Norte', 40.6303, -8.6575, 15.0, 12),
                ('DOCA-02', 'Cais Sul', 40.6332, -8.6594, 15.0, 23),
                ('DOCA-03', 'Campus Reitoria', 40.6255, -8.6520, 15.0, 16),
                ('DOCA-04', 'Parque da Cidade', 40.6375, -8.6630, 15.0, 14),
                ('DOCA-05', 'Polo Tecnológico', 40.6280, -8.6470, 15.0, 18);
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO ebikes (id, qr_code, codigo_manual, estado, bateria_pct, latitude, longitude, doca_id)
            VALUES
                ('BIKE-001', 'QR-BIKE-001', 'MAN-001', 'Disponivel', 85, 40.6303, -8.6575, 'DOCA-01'),
                ('BIKE-002', 'QR-BIKE-002', 'MAN-002', 'Disponivel', 92, 40.6303, -8.6575, 'DOCA-01'),
                ('BIKE-003', 'QR-BIKE-003', 'MAN-003', 'Disponivel', 74, 40.6332, -8.6594, 'DOCA-02'),
                ('BIKE-004', 'QR-BIKE-004', 'MAN-004', 'Disponivel', 45, 40.6332, -8.6594, 'DOCA-02'),
                ('BIKE-005', 'QR-BIKE-005', 'MAN-005', 'Disponivel', 88, 40.6255, -8.6520, 'DOCA-03'),
                ('BIKE-006', 'QR-BIKE-006', 'MAN-006', 'Disponivel', 65, 40.6255, -8.6520, 'DOCA-03'),
                ('BIKE-007', 'QR-BIKE-007', 'MAN-007', 'Disponivel', 95, 40.6375, -8.6630, 'DOCA-04'),
                ('BIKE-008', 'QR-BIKE-008', 'MAN-008', 'Disponivel', 54, 40.6375, -8.6630, 'DOCA-04'),
                ('BIKE-009', 'QR-BIKE-009', 'MAN-009', 'Disponivel', 79, 40.6280, -8.6470, 'DOCA-05'),
                ('BIKE-010', 'QR-BIKE-010', 'MAN-010', 'Disponivel', 38, 40.6280, -8.6470, 'DOCA-05');
            """
        )
        for bike_id, man_code in [
            ("BIKE-001", "MAN-001"),
            ("BIKE-002", "MAN-002"),
            ("BIKE-003", "MAN-003"),
            ("BIKE-004", "MAN-004"),
            ("BIKE-005", "MAN-005"),
            ("BIKE-006", "MAN-006"),
            ("BIKE-007", "MAN-007"),
            ("BIKE-008", "MAN-008"),
            ("BIKE-009", "MAN-009"),
            ("BIKE-010", "MAN-010"),
        ]:
            conn.execute(
                "UPDATE ebikes SET codigo_manual = ? WHERE id = ? AND codigo_manual IS NULL",
                (man_code, bike_id),
            )
        conn.execute(
            """
            INSERT OR IGNORE INTO metricas_esg (organizacao_id, total_viagens, total_km, total_co2_poupado_kg)
            VALUES ('ORG-VELOTECH', 0, 0.0, 0.0);
            """
        )
        ebike_cols = {
            row["name"] for row in conn.execute("PRAGMA table_info(ebikes)").fetchall()
        }
        if "codigo_manual" not in ebike_cols:
            conn.execute("ALTER TABLE ebikes ADD COLUMN codigo_manual TEXT")
        conn.commit()
    finally:
        if own_conn:
            conn.close()


def reset_and_seed_db(conn: sqlite3.Connection | None = None) -> None:
    """Limpa todas as tabelas e repõe os dados iniciais determinísticos (RT-01)."""
    own_conn = conn is None
    if conn is None:
        conn = get_connection()

    try:
        conn.executescript(
            """
            DELETE FROM alertas_manutencao;
            DELETE FROM telemetria_logs;
            DELETE FROM reservas;
            DELETE FROM viagens;
            DELETE FROM metricas_esg;
            DELETE FROM ebikes;
            DELETE FROM docas;
            DELETE FROM utilizadores;
            DELETE FROM organizacoes;
            """
        )
        ebike_cols = {
            row["name"] for row in conn.execute("PRAGMA table_info(ebikes)").fetchall()
        }
        if "codigo_manual" not in ebike_cols:
            conn.execute("ALTER TABLE ebikes ADD COLUMN codigo_manual TEXT")
        conn.commit()
        seed_initial_data(conn)
    finally:
        if own_conn:
            conn.close()


def get_db() -> Iterator[sqlite3.Connection]:
    """Dependência FastAPI para obter e fechar a ligação SQLite por pedido."""
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()
