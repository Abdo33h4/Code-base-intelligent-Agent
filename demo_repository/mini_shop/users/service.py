"""User use cases."""
from .models import User


class UserService:
    def __init__(self, repository):
        self.repository = repository

    def get_user(self, email):
        """Return the user with this email, or None."""
        return self.repository.find_by_email(email)

    def create_user(self, email, password_hash, name):
        user = User(email=email, password=password_hash, name=name)
        return self.repository.save(user)

    def deactivate(self, email):
        user = self.get_user(email)
        if user is None:
            return False
        user.active = False
        self.repository.save(user)
        return True

    def display_name(self, user_id):
        return self.repository.require(user_id).name
