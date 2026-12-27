"""SQLite: hashes الملفات + الـ chunks + فهرس FTS5 (BM25)."""
import sqlite3
from pathlib import Path

from src.chunking.code_chunker import Chunk
from src.retrieval.tokenizer import STOPWORDS, code_tokens

SCHEMA = """
CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, sha256 TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS chunks (chunk_id TEXT, path TEXT, symbol TEXT, kind TEXT,
    start_line INTEGER, end_line INTEGER, text TEXT, header TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    chunk_id UNINDEXED, path_column UNINDEXED, symbol, path, body,
    tokenize = "unicode61 tokenchars '_'");
"""


class MetadataStore:
    def __init__(self, db_path: Path | str = ":memory:"):
        self.db = sqlite3.connect(db_path, check_same_thread=False)
        self.db.executescript(SCHEMA)

    def file_hashes(self) -> dict[str, str]:
        return dict(self.db.execute("SELECT path, sha256 FROM files"))

    def delete_file(self, path: str) -> None:
        with self.db:
            self.db.execute("DELETE FROM files WHERE path = ?", (path,))
            self.db.execute("DELETE FROM chunks WHERE path = ?", (path,))
            self.db.execute("DELETE FROM chunks_fts WHERE path_column = ?", (path,))

    def replace_file(self, path: str, sha256: str, chunks: list[Chunk]) -> None:
        self.delete_file(path)
        with self.db:                                # transaction واحدة
            self.db.execute("INSERT INTO files VALUES (?, ?)", (path, sha256))
            for c in chunks:
                self.db.execute("INSERT INTO chunks VALUES (?,?,?,?,?,?,?,?)",
                                (c.chunk_id, c.path, c.symbol, c.kind, c.start_line,
                                 c.end_line, c.text, c.header))
                self.db.execute("INSERT INTO chunks_fts VALUES (?,?,?,?,?)",
                                (c.chunk_id, c.path, " ".join(code_tokens(c.symbol or "")),
                                 " ".join(code_tokens(c.path)), " ".join(code_tokens(c.text))))

    def chunks(self) -> list[Chunk]:
        rows = self.db.execute("SELECT * FROM chunks ORDER BY path, start_line, end_line")
        return [Chunk(*row) for row in rows]

    def find_symbol(self, name: str) -> list[Chunk]:
        """بحث دقيق: get_user أو UserService.get_user."""
        return [c for c in self.chunks()
                if c.symbol and (c.symbol == name or c.symbol.endswith("." + name))]

    def keyword_search(self, query: str, k: int = 10) -> list[tuple[str, float]]:
        terms = dict.fromkeys(t for t in code_tokens(query) if t not in STOPWORDS)
        if not terms:
            return []
        match = " OR ".join(f'"{t}"' for t in terms)      # quotes عشان مفيش syntax injection
        rows = self.db.execute(
            "SELECT chunk_id, bm25(chunks_fts, 0, 0, 5.0, 2.0, 1.0) AS score FROM chunks_fts "
            "WHERE chunks_fts MATCH ? ORDER BY score, chunk_id LIMIT ?", (match, k))
        return [(chunk_id, -score) for chunk_id, score in rows]
