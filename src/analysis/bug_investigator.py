"""استخراج أدلة من رسالة الخطأ: frames الـ traceback والـ attribute المذكور."""
import re

FRAME = re.compile(r'File "([^"]+)", line (\d+)')
ATTRIBUTE = re.compile(r"has no attribute '(\w+)'")


def bug_evidence(query: str, retriever) -> list[str]:
    """chunk ids مؤكدة من نص الخطأ، قبل أي بحث."""
    chunks = list(retriever.chunks.values())
    ids: list[str] = []
    for file, line in reversed(FRAME.findall(query)):      # أعمق frame الأول
        path = file.replace("\\", "/")
        ids += [c.chunk_id for c in chunks
                if (path == c.path or path.endswith("/" + c.path)) and c.start_line <= int(line) <= c.end_line]
    missing = ATTRIBUTE.search(query)
    if missing:
        access = re.compile(rf"\.{missing.group(1)}\b")      # مين بيقرا .password ؟
        users = [c for c in chunks if c.kind in ("function", "method") and access.search(c.text)
                 and "tests/" not in c.path]
        ids += [c.chunk_id for c in users[:3]]
    ids = list(dict.fromkeys(ids))
    frontier = ids[:]
    for _ in range(2):                      # نتتبع الـ callees خطوتين، حتى غير المؤكدة (فرضيات)
        found = []
        for chunk_id in frontier:
            c = retriever.chunks[chunk_id]
            node = f"{c.path}::{c.symbol}"
            if node in retriever.graph.graph:
                for _, target, data in retriever.graph.graph.out_edges(node, data=True):
                    if data["kind"] == "calls":
                        found += retriever.by_node.get(target, [])
        frontier = [i for i in dict.fromkeys(found) if i not in ids]
        ids += frontier
    return ids[:7]
