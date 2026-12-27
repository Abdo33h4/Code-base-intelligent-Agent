import shutil
from pathlib import Path

import numpy as np
import pytest

from src.pipeline import index_repository
from src.retrieval.tokenizer import code_tokens
from src.retrieval.vector_store import VectorStore
from src.storage.metadata_store import MetadataStore

SHOP = Path(__file__).parents[2] / "demo_repository/mini_shop"
GET_USER = "users/service.py::UserService.get_user"


@pytest.fixture(scope="module")
def indexed():
    store = MetadataStore()
    graph, report = index_repository(SHOP, store)
    return store, graph, report


def test_tokenizer():
    assert code_tokens("get_user") == ["get_user", "get", "user"]
    assert {"userservice", "user", "service"} <= set(code_tokens("UserService"))


def test_keyword_and_exact_search(indexed):
    store = indexed[0]
    assert store.keyword_search("register_user")[0][0].startswith("auth/register.py")
    assert [c.path for c in store.find_symbol("get_user")] == ["users/service.py"]
    assert store.keyword_search("card declined limit exceeded")[0][0].startswith("payments/gateway.py")
    assert store.keyword_search('" OR ( the') == []


def test_impact_separates_confirmed_and_possible(indexed):
    result = indexed[1].impact(GET_USER)
    assert "users/service.py::UserService.deactivate" in result["confirmed"]
    assert "auth/login.py::login" in result["possible"]
    assert "auth/register.py::register_user" in result["possible"]


def test_inheritance_and_dynamic_calls(indexed):
    graph = indexed[1]
    subclasses = graph.impact("db/base.py::BaseRepository", depth=1)["confirmed"]
    assert {"users/repository.py::UserRepository", "products/service.py::ProductRepository",
            "orders/service.py::OrderRepository"} <= set(subclasses)
    assert "payments/processor.py::PaymentProcessor.process_payment" in graph.dynamic
    with pytest.raises(KeyError):
        graph.impact("nope")


def test_reindex_is_reproducible_and_tracks_changes(tmp_path):
    repo = tmp_path / "shop"
    shutil.copytree(SHOP, repo, ignore=shutil.ignore_patterns("__pycache__"))
    store = MetadataStore(tmp_path / "index.db")
    first_graph, first = index_repository(repo, store)
    chunks = store.chunks()
    second_graph, second = index_repository(repo, store)
    assert second["changed"] == 0 and store.chunks() == chunks
    assert sorted(first_graph.graph.edges) == sorted(second_graph.graph.edges)
    (repo / "config.py").write_text("NEW_SETTING = 1\n")
    (repo / "main.py").unlink()
    _, third = index_repository(repo, store)
    assert (third["changed"], third["removed"]) == (1, 1)
    assert not any(c.path == "main.py" for c in store.chunks())
    assert store.keyword_search("NEW_SETTING")


def test_vector_store():
    vectors = np.array([[1.0, 0.0], [0.0, 2.0]])
    assert VectorStore(["a", "b"], vectors).search([0.1, 1.0])[0][0] == "b"
    assert vectors[1, 1] == 2.0
    with pytest.raises(ValueError):
        VectorStore(["a"], vectors)
