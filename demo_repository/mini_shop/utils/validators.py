"""Input validation helpers."""
from ..config import MIN_PASSWORD_LENGTH
from .errors import ValidationError


def normalize_email(email):
    return email.strip().lower()


def validate_email(email):
    email = normalize_email(email)
    local, _, domain = email.partition("@")
    if not local or "." not in domain:
        raise ValidationError(f"invalid email: {email}")
    return email


def validate_password(password):
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError("password is too short")
    if password.isalpha() or password.isdigit():
        raise ValidationError("password needs letters and digits")


def validate_quantity(quantity):
    if quantity <= 0:
        raise ValidationError("quantity must be positive")
