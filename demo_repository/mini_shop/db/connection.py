"""In-memory database connection."""
from ..config import DATABASE_URL


class Database:
    def __init__(self, url):
        self.url = url
        self.tables = {}
        self.sequences = {}

    def table(self, name):
        return self.tables.setdefault(name, {})

    def next_id(self, name):
        self.sequences[name] = self.sequences.get(name, 0) + 1
        return self.sequences[name]


def connect(url=DATABASE_URL):
    """Open a new database connection."""
    if not url.startswith("memory://"):
        raise ValueError(f"unsupported database url: {url}")
    return Database(url)
