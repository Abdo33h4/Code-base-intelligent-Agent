"""ZIP أو فولدر -> repo متعمله index وجاهز للأسئلة. الـ UI والـ tests بيستخدموا ده."""
import tempfile
from dataclasses import dataclass
from pathlib import Path

from src.agents.workflow import CodebaseAgent
from src.graph.dependency_graph import CodeGraph
from src.ingestion.zip_handler import safe_extract
from src.pipeline import index_repository
from src.retrieval.hybrid_search import Retriever
from src.storage.metadata_store import MetadataStore


class EmptyRepositoryError(Exception):
    pass


@dataclass
class Workspace:
    name: str
    root: Path
    graph: CodeGraph
    report: dict
    agent: CodebaseAgent


def open_directory(root: Path, name: str, embedder=None, reranker=None, llm=None, judge=None) -> Workspace:
    store = MetadataStore()
    graph, report = index_repository(root, store)
    if not report["files"]:
        raise EmptyRepositoryError("no Python files found in this repository")
    agent = CodebaseAgent(Retriever(store, graph, embedder, reranker), root, llm, judge)
    return Workspace(name, Path(root), graph, report, agent)


def open_zip(data: bytes, name: str, **models) -> Workspace:
    base = Path(tempfile.mkdtemp(prefix="cia_"))
    (base / "upload.zip").write_bytes(data)
    root = safe_extract(base / "upload.zip", base / "repo")
    children = list(root.iterdir())
    if len(children) == 1 and children[0].is_dir():      # ZIP جواه فولدر واحد
        root = children[0]
    return open_directory(root, name, **models)
