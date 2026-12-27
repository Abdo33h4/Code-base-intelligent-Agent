"""تأثير التغيير من الـ graph. القوائم دي بيكتبها الكود مش الـ LLM."""
import re


def find_targets(query: str, graph) -> list[str]:
    names = set(re.findall(r"[A-Za-z_][\w.]*\w", query))
    targets = []
    for node, symbol in graph.symbols.items():
        short = symbol.qualname.rsplit(".", 1)[-1]
        specific = "_" in short or short[:1].isupper() or f"{short}()" in query
        if symbol.qualname in names or (specific and short in names):
            targets.append(node)
    return targets


def analyze(targets: list[str], graph) -> dict:
    report = {"targets": targets, "confirmed": {}, "possible": {}}
    for target in targets:
        result = graph.impact(target)
        report["confirmed"].update(result["confirmed"])
        report["possible"].update(result["possible"])
    for node in report["confirmed"]:
        report["possible"].pop(node, None)
    return report


def render(report: dict) -> str:
    lines = [f"Target: {', '.join(report['targets'])}"]
    for title, key in (("Confirmed dependants", "confirmed"), ("Possible (not proven) dependants", "possible")):
        lines.append(f"{title}:")
        lines += [f"  - {node} (depth {depth})" for node, depth in sorted(report[key].items())] or ["  - none found"]
    lines.append("Static analysis can miss dynamic calls, so this list may be incomplete.")
    return "\n".join(lines)
