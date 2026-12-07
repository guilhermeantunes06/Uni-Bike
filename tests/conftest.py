"""Fixtures partilhadas para testes de serviço/API e E2E com Playwright."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import APIRequestContext, Playwright


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_health(base_url: str, timeout_s: float = 12.0) -> None:
    deadline = time.monotonic() + timeout_s
    health_url = f"{base_url}/api/health"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(health_url, timeout=1.0) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.15)
    raise RuntimeError(f"Servidor FastAPI não respondeu em {health_url} dentro de {timeout_s}s.")


@pytest.fixture(scope="session")
def live_server_url() -> Iterator[str]:
    """Arranca automaticamente um servidor FastAPI isolado para testes Playwright."""
    external_url = os.environ.get("UNIBIKE_BASE_URL")
    if external_url:
        _wait_for_health(external_url)
        yield external_url.rstrip("/")
        return

    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory(prefix="unibike_pw_") as tmp_dir:
        db_file = Path(tmp_dir) / "playwright_unibike.db"
        env = os.environ.copy()
        env["UNIBIKE_DB_PATH"] = str(db_file)
        env["UNIBIKE_ENV"] = "test"
        env["UNIBIKE_CURRENT_HOUR"] = "14"

        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--log-level",
                "warning",
            ],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            _wait_for_health(base_url)
            yield base_url
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


@pytest.fixture()
def api_request(
    playwright: Playwright, live_server_url: str
) -> Iterator[APIRequestContext]:
    """Cliente HTTP nativo do Playwright (fixture request) com reposição determinística da BD."""
    context = playwright.request.new_context(base_url=live_server_url)
    reset_resp = context.post("/api/test/reset")
    assert reset_resp.status == 200
    try:
        yield context
    finally:
        context.dispose()


@pytest.fixture()
def reset_live_db(api_request: APIRequestContext, live_server_url: str) -> str:
    """Garante base de dados limpa antes de cada teste E2E de interface (RT-01)."""
    resp = api_request.post("/api/test/reset")
    assert resp.status == 200
    return live_server_url
