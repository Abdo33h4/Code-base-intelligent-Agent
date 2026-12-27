"""عميل للموديل اللي شغال على Kaggle. بنفس شكل QwenGenerator: llm(prompt) -> text."""
import json
import urllib.request


class RemoteGenerator:
    def __init__(self, url: str, token: str, timeout: int = 300):
        self.url, self.token, self.timeout = url.strip().rstrip("/"), token.strip(), timeout
        if not self.url.startswith(("http://", "https://")):
            raise ValueError("the model URL must start with http:// or https://")
        self.truncated = False

    def _request(self, path: str, payload: dict | None = None) -> dict:
        request = urllib.request.Request(
            self.url + path, data=None if payload is None else json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", "X-Token": self.token,
                     "User-Agent": "codebase-agent"})
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return json.load(response)

    def check(self) -> str:
        return self._request("/health")["model"]          # بيتأكد من الـ URL والـ token

    def __call__(self, prompt: str) -> str:
        result = self._request("/generate", {"prompt": prompt})
        self.truncated = result["truncated"]
        return result["text"]
