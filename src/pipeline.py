"""نقطة الدخول للـ indexing."""
import time
from pathlib import Path

from src.chunking.code_chunker import chunk_file
from src.graph.dependency_graph import CodeGraph
from src.ingestion.repository_scanner import scan_repository
from src.parsing.python_parser import parse_source
from src.storage.metadata_store import MetadataStore


def index_repository(root: Path, store: MetadataStore) -> tuple[CodeGraph, dict]:
    started = time.perf_counter()
    scan = scan_repository(root)
    old = store.file_hashes()
    parsed_files, changed = [], 0
    for source in scan.files:
        parsed = parse_source(source.path, (Path(root) / source.path).read_bytes())
        parsed_files.append(parsed)                      # الـ graph محتاج كل الملفات
        if old.get(source.path) != source.sha256:
            store.replace_file(source.path, source.sha256, chunk_file(parsed))
            changed += 1
    removed = set(old) - {f.path for f in scan.files}
    for path in removed:
        store.delete_file(path)
    graph = CodeGraph(parsed_files)
    report = {
        "files": len(scan.files), "changed": changed, "unchanged": len(scan.files) - changed,
        "removed": len(removed), "skipped": dict(scan.skipped),
        "parse_errors": [f.path for f in parsed_files if f.error],
        "symbols": sum(len(f.symbols) for f in parsed_files), "chunks": len(store.chunks()),
        "edges": graph.graph.number_of_edges(), "seconds": round(time.perf_counter() - started, 3),
    }
    return graph, report
