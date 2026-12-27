import threading
import urllib.error

import pytest

from src.llm.remote import RemoteGenerator
from src.llm.server import make_server


@pytest.fixture
def url():
    def llm(prompt):
        if prompt == "boom":
            raise RuntimeError("out of memory")
        return "echo: " + prompt
    server = make_server(llm, "fake-model", "secret", port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def test_round_trip_over_http(url):
    client = RemoteGenerator(url, "secret")
    assert client.check() == "fake-model"
    assert client("مرحبا") == "echo: مرحبا" and client.truncated is False


def test_wrong_token_and_model_failure(url):
    with pytest.raises(urllib.error.HTTPError, match="401"):
        RemoteGenerator(url, "nope").check()
    with pytest.raises(urllib.error.HTTPError, match="500"):
        RemoteGenerator(url, "secret")("boom")
    with pytest.raises(ValueError):
        RemoteGenerator("abc", "x")
