"""Sesiones del administrador sobre JWT (RF-19, ADR-010).

Cada login abre una sesión con un `sid` que heredan todos sus access y refresh.
Revocar el `sid` los invalida a todos. La sesión tiene un fin fijo: rotar el
refresh no lo mueve.
"""
from datetime import UTC, datetime
from uuid import uuid4

from rest_framework_simplejwt.exceptions import TokenBackendError, TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.state import token_backend
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from apps.application.registry import get_repository

SESSION_CLAIM = "sid"


def start_session(user) -> RefreshToken:
    refresh = RefreshToken.for_user(user)
    refresh[SESSION_CLAIM] = uuid4().hex
    # `for_user` registró el token antes de tener `sid`: se guarda la versión final.
    get_repository("session").record_refresh_token(refresh["jti"], str(refresh))
    return refresh


def access_for(refresh: RefreshToken) -> AccessToken:
    """Access de la sesión, sin pasar nunca su fin."""
    access = refresh.access_token
    access["exp"] = min(access["exp"], refresh["exp"])
    return access


def decode(raw: str | None) -> dict | None:
    """Claims de un token con firma y vigencia válidas; `None` si no lo es."""
    if not raw:
        return None
    try:
        return token_backend.decode(raw, verify=True)
    except (TokenBackendError, TokenError):
        return None


def revoke_session(claims: dict | None) -> None:
    if not claims or SESSION_CLAIM not in claims:
        return
    # Cota superior: ningún token de la sesión vive más que un refresh.
    expires_at = datetime.now(UTC) + api_settings.REFRESH_TOKEN_LIFETIME
    get_repository("session").revoke(claims[SESSION_CLAIM], expires_at)


def is_revoked(claims) -> bool:
    session_id = claims.get(SESSION_CLAIM)
    return not session_id or get_repository("session").is_revoked(session_id)


def revoke_all_sessions(user_id) -> None:
    for raw in get_repository("session").outstanding_refresh_tokens(user_id):
        revoke_session(decode(raw))
