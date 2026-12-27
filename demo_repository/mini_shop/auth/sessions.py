"""Login sessions."""
import secrets
import time

from ..config import SESSION_TTL_SECONDS
from ..utils.errors import AuthenticationError


class SessionStore:
    def __init__(self):
        self.sessions = {}

    def create_session(self, user_id):
        token = secrets.token_hex(16)
        self.sessions[token] = (user_id, time.time() + SESSION_TTL_SECONDS)
        return token

    def require_user_id(self, token):
        user_id, expires_at = self.sessions.get(token, (None, 0))
        if user_id is None or expires_at < time.time():
            self.sessions.pop(token, None)
            raise AuthenticationError("session is invalid or expired")
        return user_id

    def revoke(self, token):
        self.sessions.pop(token, None)
