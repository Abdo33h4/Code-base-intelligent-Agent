from pathlib import Path

from src.chunking.code_chunker import chunk_file
from src.parsing.python_parser import parse_source

SAMPLE = b'''import os
from .db import get as fetch

LIMIT = 3


class Service(Base):
    name = "s"

    @property
    def user(self):
        return self.repo.find(1)

    async def run(self, a, *args, b=1, **kw):
        def inner():
            helper()
        HANDLERS[a]()
        super().run()
    tail = 1


if __name__ == "__main__":
    main()
'''


def test_symbols_lines_and_calls():
    parsed = parse_source("s.py", SAMPLE)
    s = {x.qualname: x for x in parsed.symbols}
    assert (s["Service"].start_line, s["Service"].end_line, s["Service"].bases) == (7, 19, ["Base"])
    assert (s["Service.user"].start_line, s["Service.user"].end_line) == (10, 12)
    assert s["Service.run"].params == ["self", "a", "args", "b", "kw"]
    assert [c for c, _ in s["Service.run"].calls] == ["<dynamic>", "super().run", "super"]
    assert [c for c, _ in s["Service.run.inner"].calls] == ["helper"]
    assert parsed.module_calls == [("main", 23)]
    assert [(i.module, i.name, i.level) for i in parsed.imports] == [("os", None, 0), ("db", "get", 1)]


def assert_exact_and_complete(parsed, chunks):
    covered = set()
    for c in chunks:
        assert c.text == "\n".join(parsed.lines[c.start_line - 1:c.end_line])
        covered.update(range(c.start_line, c.end_line + 1))
    assert {i for i, line in enumerate(parsed.lines, 1) if line.strip()} <= covered


def test_chunks_are_exact_and_complete():
    parsed = parse_source("s.py", SAMPLE)
    chunks = chunk_file(parsed)
    assert_exact_and_complete(parsed, chunks)
    assert [c.symbol for c in chunks if c.kind == "method"] == ["Service.user", "Service.run"]


def test_large_function_is_split_with_signature():
    body = "".join(f"    x{i} = {i}\n\n" for i in range(30))
    parsed = parse_source("big.py", ("def big(a):\n" + body).encode())
    chunks = chunk_file(parsed, max_lines=20)
    assert len(chunks) > 1 and all(c.end_line - c.start_line < 20 for c in chunks)
    assert "def big(a):" in chunks[1].header
    assert_exact_and_complete(parsed, chunks)


def test_syntax_error_and_odd_line_breaks():
    broken = parse_source("x.py", b"def (:\n  pass\n")
    assert broken.error and chunk_file(broken)[0].kind == "text"
    odd = parse_source("y.py", 'a = "\u2028"\r\ndef f():\r\n    pass\r\n'.encode())
    assert odd.symbols[0].start_line == 2
    assert chunk_file(odd)[-1].text == "def f():\n    pass"
    assert chunk_file(parse_source("e.py", b"")) == []


def test_invariant_on_this_project():
    for path in Path(__file__).parents[2].rglob("*.py"):
        parsed = parse_source(path.name, path.read_bytes())
        assert parsed.error is None
        assert_exact_and_complete(parsed, chunk_file(parsed, max_lines=15))
