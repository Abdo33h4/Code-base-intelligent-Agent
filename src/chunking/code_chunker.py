"""Chunks على حدود الكود. النص بتاع كل chunk هو نفس سطور الملف بالظبط (مهم للـ citations)."""
from dataclasses import dataclass

from src.parsing.python_parser import ParsedFile, Symbol


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    path: str
    symbol: str | None
    kind: str
    start_line: int
    end_line: int
    text: str
    header: str          # سياق للـ embedding بس، مش بيتحسب من الـ citation


def _make(parsed, symbol, kind, start, end, extra="") -> Chunk:
    header = f"# {parsed.path}" + (f" :: {symbol}" if symbol else "") + extra
    return Chunk(f"{parsed.path}:{start}-{end}", parsed.path, symbol, kind, start, end,
                 "\n".join(parsed.lines[start - 1:end]), header)


def _windows(start: int, end: int, size: int, boundaries=()) -> list[tuple[int, int]]:
    """يقسم المدى لأجزاء <= size، ويفضّل يقطع عند بداية statement."""
    parts = []
    while end - start + 1 > size:
        cuts = [b for b in boundaries if start < b <= start + size]
        cut = max(cuts) if cuts else start + size
        parts.append((start, cut - 1))
        start = cut
    parts.append((start, end))
    return parts


def chunk_file(parsed: ParsedFile, max_lines: int = 80) -> list[Chunk]:
    if parsed.error:
        return [_make(parsed, None, "text", a, b)
                for a, b in _windows(1, len(parsed.lines), max_lines) if parsed.lines]
    chunks: list[Chunk] = []
    owners = [s for s in parsed.symbols if not s.in_function]   # الـ nested جوه أبوها
    covered: set[int] = set()

    def boundaries(symbol: Symbol) -> list[int]:
        return sorted({line for line in range(symbol.body_line, symbol.end_line + 1)
                       if parsed.lines[line - 1].strip() and not parsed.lines[line - 2].strip()})

    for s in (s for s in owners if s.kind != "class"):
        signature = "\n".join(parsed.lines[s.start_line - 1:max(s.body_line - 1, s.start_line)])
        parts = _windows(s.start_line, s.end_line, max_lines, boundaries(s))
        for i, (a, b) in enumerate(parts):
            extra = f"\n# continued:\n{signature}" if i else ""
            chunks.append(_make(parsed, s.qualname, s.kind, a, b, extra))
        covered.update(range(s.start_line, s.end_line + 1))

    def leftovers(start, end, symbol, kind, taken):
        """السطور اللي مش تابعة لأي function (imports, constants, class attributes)."""
        run = []
        for line in range(start, end + 2):
            if line <= end and line not in taken:
                run.append(line)
                continue
            text = [n for n in run if parsed.lines[n - 1].strip()]
            if text:
                for a, b in _windows(text[0], text[-1], max_lines):
                    chunks.append(_make(parsed, symbol, kind, a, b))
                    covered.update(range(a, b + 1))
            run = []

    classes = sorted((s for s in owners if s.kind == "class"),
                     key=lambda s: s.end_line - s.start_line)      # الداخلي الأول
    for s in classes:
        leftovers(s.start_line, s.end_line, s.qualname, "class", covered)
    leftovers(1, len(parsed.lines), None, "module", covered)
    return sorted(chunks, key=lambda c: (c.start_line, c.end_line))
