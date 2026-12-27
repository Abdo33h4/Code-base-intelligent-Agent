"""Registration flow."""
from ..utils.errors import ValidationError
from ..utils.validators import validate_email, validate_password
from .passwords import hash_password


def register_user(user_service, email, password, name):
    email = validate_email(email)
    validate_password(password)
    if user_service.get_user(email) is not None:
        raise ValidationError("email is already registered")
    return user_service.create_user(email, hash_password(password), name)
