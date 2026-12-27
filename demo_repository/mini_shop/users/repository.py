"""User persistence."""
from ..db.base import BaseRepository
from ..utils.validators import normalize_email


class UserRepository(BaseRepository):
    table_name = "users"

    def find_by_email(self, email):
        wanted = normalize_email(email)
        for user in self.all():
            if user.email == wanted:
                return user
        return None
