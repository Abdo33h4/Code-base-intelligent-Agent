from ..errors import NotFoundError


class Repository:
    def __init__(self):
        self.items = {}

    def key_of(self, item):
        return item.id

    def save(self, item):
        self.items[self.key_of(item)] = item
        return item

    def find(self, key):
        return self.items.get(key)

    def require(self, key):
        item = self.find(key)
        if item is None:
            raise NotFoundError(f"not found: {key}")
        return item

    def all(self):
        return list(self.items.values())
