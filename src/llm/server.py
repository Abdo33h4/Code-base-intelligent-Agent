"""HTTP صغير حوالين الموديل (stdlib بس). أي طلب من غير الـ token بيترفض."""
import hmac
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def make_server(llm, model_name: str, token: str, port: int = 8000) -> ThreadingHTTPServer:
    lock = threading.Lock()                               # GPU واحد: طلب واحد في المرة

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass                                          # منسجلش الـ prompts

        def _send(self, status, body):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _allowed(self):
            if hmac.compare_digest(self.headers.get("X-Token", "").encode(), token.encode()):
                return True
            self._send(401, {"error": "wrong token"})
            return False

        def do_GET(self):
            if self._allowed():
                self._send(200, {"model": model_name})

        def do_POST(self):
            if not self._allowed():
                return
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 200_000:
                    return self._send(413, {"error": "bad request size"})
                prompt = json.loads(self.rfile.read(size))["prompt"]
                with lock:
                    text = llm(prompt)
                    truncated = bool(getattr(llm, "truncated", False))
                self._send(200, {"text": text, "truncated": truncated})
            except Exception as error:
                self._send(500, {"error": f"{type(error).__name__}: {error}"})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
