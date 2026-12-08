"""Puerto de revocación de sesiones (RF-19)."""
from datetime import datetime
from typing import Any, Protocol


class SessionRepository(Protocol):
    def revoke(self, session_id: str, expires_at: datetime) -> None: ...

    def is_revoked(self, session_id: str) -> bool: ...

    def record_refresh_token(self, jti: str, token: str) -> None: ...

    def outstanding_refresh_tokens(self, user_id: Any) -> list[str]:
        """Refresh tokens aún vigentes emitidos a un usuario."""
        ...
