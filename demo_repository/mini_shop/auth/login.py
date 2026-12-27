"""Login flow."""
from ..utils.errors import AuthenticationError
from .passwords import verify_password


def login(user_service, sessions, email, password):
    user = user_service.get_user(email)
    if not verify_password(password, user.password):
        raise AuthenticationError("wrong email or password")
    if not user.active:
        raise AuthenticationError("account is disabled")
    return sessions.create_session(user.id)


def logout(sessions, token):
    sessions.revoke(token)
