"""يحسب أرقام سطور الأدلة من الكود نفسه بدل ما نكتبها بإيدينا."""
import json
from pathlib import Path

from src.parsing.python_parser import parse_source

ROOT = Path(__file__).parents[1]


def build_evidence() -> dict:
    repo = ROOT / "demo_repository" / "mini_shop"
    questions = json.loads((ROOT / "benchmark/questions.json").read_text(encoding="utf-8"))
    evidence = {}
    for q in questions:
        items = []
        for ref in q["expected"]:
            file, _, symbol = ref.partition("::")
            parsed = parse_source(file, (repo / file).read_bytes())
            if symbol:
                found = next(s for s in parsed.symbols if s.qualname == symbol)
                start, end = found.start_line, found.end_line
            else:
                start, end = 1, len(parsed.lines)
            items.append({"file": file, "symbol": symbol or None, "start_line": start, "end_line": end})
        evidence[q["id"]] = items
    return evidence


if __name__ == "__main__":
    out = ROOT / "benchmark/expected_evidence.json"
    out.write_text(json.dumps(build_evidence(), indent=2) + "\n", encoding="utf-8")
