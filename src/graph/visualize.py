"""يحول جزء من الـ graph لـ DOT. Streamlit بيرسمه من غير تثبيت Graphviz."""
import json

from src.graph.dependency_graph import CodeGraph


def _quote(text: str) -> str:
    return json.dumps(text, ensure_ascii=False).replace("\\\\n", "\\n")


def _dot(nodes, edges, center=None) -> str:
    lines = ['digraph G {', 'rankdir=LR; bgcolor="white";',
             'node [shape=box style="rounded,filled" fillcolor="#e8eefc" fontname="Arial"];',
             'edge [fontname="Arial" fontsize=10];']
    for node in sorted(nodes):
        path, _, symbol = node.partition("::")
        label = f"{symbol}\n{path}" if symbol else path
        color = ' fillcolor="#ffd27f"' if node == center else ""
        lines.append(f"{_quote(node)} [label={_quote(label)}{color}];")
    for source, target, data in sorted(edges, key=lambda e: e[:2]):
        style = "dashed" if data["confidence"] == "uncertain" else "solid"
        lines.append(f'{_quote(source)} -> {_quote(target)} [label="{data["kind"]}" style={style}];')
    return "\n".join(lines + ["}"])


def file_graph(graph: CodeGraph, include_tests: bool = False) -> str:
    """مين من الملفات بيعمل import لمين."""
    edges = [(a, b, d) for a, b, d in graph.graph.edges(data=True)
             if d["kind"] == "imports" and (include_tests or not (a + b).count("tests/"))]
    return _dot({n for a, b, _ in edges for n in (a, b)}, edges)


def neighbourhood(graph: CodeGraph, center: str, depth: int = 1) -> str:
    """function أو class ومين حواليها (اللي بتناديهم واللي بينادوها)."""
    relations = [(a, b, d) for a, b, d in graph.graph.edges(data=True) if d["kind"] in ("calls", "inherits")]
    nodes = {center}
    for _ in range(depth):
        nodes |= {n for a, b, _ in relations if a in nodes or b in nodes for n in (a, b)}
    return _dot(nodes, [(a, b, d) for a, b, d in relations if a in nodes and b in nodes], center)
