"""Generic repository on top of the database."""
from ..utils.errors import NotFoundError


class BaseRepository:
    table_name = ""

    def __init__(self, database):
        self.database = database

    def save(self, entity):
        if entity.id is None:
            entity.id = self.database.next_id(self.table_name)
        self.database.table(self.table_name)[entity.id] = entity
        return entity

    def find(self, entity_id):
        return self.database.table(self.table_name).get(entity_id)

    def require(self, entity_id):
        entity = self.find(entity_id)
        if entity is None:
            raise NotFoundError(f"{self.table_name} {entity_id} not found")
        return entity

    def all(self):
        return list(self.database.table(self.table_name).values())
