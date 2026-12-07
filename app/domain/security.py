"""Utilitários de segurança e tokens JWT (HS256) para sessões sem estado (RNF-06)."""

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any


def _get_jwt_secret() -> bytes:
    """Obtém a chave secreta usada para assinar tokens JWT."""
    return os.environ.get("UNIBIKE_JWT_SECRET", "unibike-dev-secret-key").encode("utf-8")


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def create_jwt_token(payload: dict[str, Any], expires_in_seconds: int = 3600) -> str:
    """Emite um token JWT assinado com HMAC-SHA256 e expiração configurada."""
    header = {"alg": "HS256", "typ": "JWT"}
    now = int(time.time())
    claims = {**payload, "iat": now, "exp": now + expires_in_seconds}

    encoded_header = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    encoded_payload = _b64url_encode(json.dumps(claims, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")

    signature = hmac.new(_get_jwt_secret(), signing_input, hashlib.sha256).digest()
    encoded_signature = _b64url_encode(signature)
    return f"{encoded_header}.{encoded_payload}.{encoded_signature}"


def decode_jwt_token(token: str) -> dict[str, Any]:
    """Valida assinatura e expiração de um token JWT e devolve as respetivas claims."""
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Token JWT malformado.")

    encoded_header, encoded_payload, encoded_signature = parts
    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    expected_sig = hmac.new(_get_jwt_secret(), signing_input, hashlib.sha256).digest()

    try:
        provided_sig = _b64url_decode(encoded_signature)
        payload = json.loads(_b64url_decode(encoded_payload).decode("utf-8"))
    except Exception as exc:
        raise ValueError("Token JWT inválido.") from exc

    if not hmac.compare_digest(expected_sig, provided_sig):
        raise ValueError("Assinatura do token JWT inválida.")

    if not isinstance(payload, dict):
        raise ValueError("Payload do token JWT inválido.")

    if int(payload.get("exp", 0)) < int(time.time()):
        raise ValueError("Token JWT expirado.")

    return payload
