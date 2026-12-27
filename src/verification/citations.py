
"""التحقق: كل [E#] موجود، ولسه مطابق للملف، ومفيش ملفات أو أسماء متألفة."""

import keyword
import re
from pathlib import Path

from src.parsing.python_parser import decode, split_lines

BUILTINS = {
    n for t in (list, dict, set, str) for n in dir(t)
} | set(keyword.kwlist)

CITE = re.compile(r"\[(E\d+(?:\s*,\s*E\d+)*)\]")


def cited_ids(answer: str) -> list[str]:
    return list(
        dict.fromkeys(
            i
            for group in CITE.findall(answer)
            for i in re.findall(r"E\d+", group)
        )
    )


def verify(answer: str, evidence: dict, root: Path, query: str) -> list[str]:
    """يرجّع قايمة مشاكل؛ فاضية يعني عدّى."""

    problems = []
    ids = cited_ids(answer)

    if not ids:
        problems.append("answer has no citations")

    for i in ids:
        if i not in evidence:
            problems.append(f"{i} was never retrieved")
            continue

        chunk = evidence[i]
        file = Path(root) / chunk.path
        lines = split_lines(decode(file.read_bytes())) if file.is_file() else []

        if "\n".join(lines[chunk.start_line - 1:chunk.end_line]) != chunk.text:
            problems.append(f"{i} no longer matches {chunk.path}")

    seen = query + "".join(
        f"\n{c.path}\n{c.symbol}\n{c.text}"
        for c in evidence.values()
    )

    for name in sorted(set(re.findall(r"[\w/]+\.py\b", answer))):
        if name not in seen:
            problems.append(f"unknown file: {name}")

    built = re.findall(r"(\w+_)\{", seen)

    def hypothetical(name):
        *owner, last = name.split(".")
        return all(part in seen for part in owner) and any(
            last.startswith(p)
            and last != p
            and last[len(p):].lower() in query.lower()
            for p in built
        )

    for name in sorted(
        set(re.findall(r"`([A-Za-z_][\w.]*)(?:\(\))?`", answer))
    ):
        escaped_name = re.escape(name)

        proposed = re.search(
            rf"`{escaped_name}(?:\(\))?`",
            answer
        )

        if proposed:
            before = answer[max(0, proposed.start() - 120):proposed.start()]
            after = answer[proposed.end():proposed.end() + 50]

            is_new_proposal = (
                re.search(
                    r"\b(new|proposed|dedicated|add|implement|create|"
                    r"introduce|define)\b",
                    before,
                    re.I
                )
                and re.search(
                    r"\b(method|function|class|helper|attribute)\b",
                    after,
                    re.I
                )
            )
        else:
            is_new_proposal = False

        if (
            name not in BUILTINS
            and not is_new_proposal
            and not hypothetical(name)
            and not all(part in seen for part in name.split("."))
        ):
            problems.append(f"unknown identifier: {name}")

    real = {
        line.strip()
        for c in evidence.values()
        for line in c.text.splitlines()
    }

    for block in re.findall(r"```[^\n]*\n(.*?)(?:```|\Z)", answer, re.S):
        if any(
            line.strip() and line.strip() not in real
            for line in block.splitlines()
        ):
            problems.append(
                "answer contains code that is not in the evidence; "
                "describe it in words"
            )
            break

    if re.search(r"\blines? \d+", answer, re.I):
        problems.append("answer wrote line numbers itself")

    return problems


def render_sources(ids: list[str], evidence: dict) -> str:
    return "\n".join(
        f"[{i}] {evidence[i].path} "
        f"lines {evidence[i].start_line}-{evidence[i].end_line}"
        + (f" ({evidence[i].symbol})" if evidence[i].symbol else "")
        for i in ids
        if i in evidence
    )
