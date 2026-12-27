"""موديل عن طريق API رسمي متوافق مع OpenAI (Groq افتراضياً). نفس شكل llm(prompt) -> text."""
import json
import re
import time
import urllib.error
import urllib.request

GROQ_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = "openai/gpt-oss-120b"


class ApiError(Exception):
    pass


class ApiGenerator:
    def __init__(self, api_key: str, model: str = GROQ_MODEL, base_url: str = GROQ_URL):
        if not api_key.strip():
            raise ValueError("API key is empty")
        self.api_key, self.model, self.base_url = api_key.strip(), model, base_url.rstrip("/")
        self.truncated = False

    def _request(self, path: str, payload: dict | None = None) -> dict:
        request = urllib.request.Request(
            self.base_url + path, data=None if payload is None else json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json",
                     "User-Agent": "codebase-agent"})
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)

    def check(self) -> str:
        try:
            available = {m["id"] for m in self._request("/models")["data"]}
        except urllib.error.HTTPError as error:
            raise ApiError(f"HTTP {error.code}: check the API key") from error
        if self.model not in available:
            raise ApiError(f"model {self.model} is not available for this key")
        return self.model

    def __call__(self, prompt: str) -> str:
        payload = {"model": self.model, "messages": [{"role": "user", "content": prompt}],
                   "temperature": 0, "max_completion_tokens": 1500}
        if "gpt-oss" in self.model:
            payload["reasoning_effort"] = "low"          # عشان التفكير مياكلش الـ tokens
        for attempt in (1, 2):
            try:
                choice = self._request("/chat/completions", payload)["choices"][0]
                break
            except urllib.error.HTTPError as error:
                wait = float(error.headers.get("retry-after") or 0)
                if error.code == 429 and attempt == 1 and 0 < wait <= 65:
                    time.sleep(wait)                     # حد الدقيقة: نستنى مرة واحدة
                    continue
                detail = "rate limit reached, try again later" if error.code == 429 else "request rejected"
                raise ApiError(f"HTTP {error.code}: {detail}") from error
        self.truncated = choice.get("finish_reason") == "length"
        text = choice["message"].get("content") or ""
        if not text.strip():
            raise ApiError("the model returned an empty answer")
        return re.sub(r"【\s*(E\d+)[^】]*】", r"[\1]", text).strip()   # بعض الموديلات بتكتب 【E1】
