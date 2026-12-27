"""سيرفر محلي بيقلد شكل الـ API. مش بيثبت إن Groq نفسه شغال."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from src.llm.api import ApiError, ApiGenerator


@pytest.fixture
def server():
    state = {"calls": 0, "limit_first": False, "payload": None}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, body, headers=()):
            data = json.dumps(body).encode()
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers["Authorization"] != "Bearer good":
                return self.reply(401, {})
            self.reply(200, {"data": [{"id": "openai/gpt-oss-120b"}]})

        def do_POST(self):
            state["payload"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            state["calls"] += 1
            if state["limit_first"] and state["calls"] == 1:
                return self.reply(429, {}, [("retry-after", "0.01")])
            self.reply(200, {"choices": [{"finish_reason": "stop",
                                          "message": {"content": "Done 【E1】."}}]})

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}", state
    httpd.shutdown()
    httpd.server_close()


def test_answer_and_citation_format(server):
    client = ApiGenerator("good", base_url=server[0])
    assert client.check() == "openai/gpt-oss-120b"
    assert client("hi") == "Done [E1]." and server[1]["payload"]["reasoning_effort"] == "low"


def test_rate_limit_waits_once(server):
    server[1]["limit_first"] = True
    assert ApiGenerator("good", base_url=server[0])("hi") == "Done [E1]."
    assert server[1]["calls"] == 2


def test_bad_key_and_empty_key(server):
    with pytest.raises(ApiError, match="401"):
        ApiGenerator("bad", base_url=server[0]).check()
    with pytest.raises(ValueError):
        ApiGenerator("  ")
