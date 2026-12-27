import io
import zipfile
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.ingestion.zip_handler import UnsafeArchiveError
from src.workspace import EmptyRepositoryError, open_zip

APP = str(Path(__file__).parents[2] / "app.py")


def zipped(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        for name, text in files.items():
            z.writestr(name, text)
    return buffer.getvalue()


def start():
    app = AppTest.from_file(APP, default_timeout=60).run()
    next(b for b in app.sidebar.button if b.label == "Use demo repository").click().run()
    assert not app.exception
    return app


def test_upload_to_answerless_search():
    ws = open_zip(zipped({"proj/a.py": "def hello():\n    return 1\n"}), "proj.zip")
    state = ws.agent.ask("hello")
    assert state["status"] == "generation_failed" and "a.py lines 1-2" in state["answer"]


def test_bad_uploads():
    with pytest.raises(UnsafeArchiveError):
        open_zip(b"junk", "x.zip")
    with pytest.raises(EmptyRepositoryError):
        open_zip(zipped({"readme.md": "hi"}), "x.zip")


def test_every_page_renders():
    app = start()
    for page in ["Dashboard", "Explorer", "Graph", "Ask", "Bug", "Impact", "Evaluation"]:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, page


def test_ask_without_model_and_empty_question():
    app = start()
    app.sidebar.radio[0].set_value("Ask").run()
    app.button(key="run_Ask").click().run()
    assert "Write a question" in app.warning[0].value
    app.text_area[0].input("register_user").run()
    app.button(key="run_Ask").click().run()
    assert not app.exception and "generation_failed" in app.error[0].value


def test_impact_page():
    app = start()
    app.sidebar.radio[0].set_value("Impact").run()
    app.selectbox[0].set_value("users/service.py::UserService.get_user").run()
    assert "auth/login.py::login" in app.text[0].value


def test_graph_dot_has_solid_and_dashed_edges():
    from src.graph.visualize import neighbourhood
    from src.workspace import open_directory

    ws = open_directory(Path(__file__).parents[2] / "demo_repository/mini_shop", "shop")
    dot = neighbourhood(ws.graph, "users/service.py::UserService.get_user")
    assert "style=dashed" in dot and "style=solid" in dot and "UserService.get_user\\n" in dot
