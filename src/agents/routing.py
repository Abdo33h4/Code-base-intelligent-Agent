"""تحديد نوع السؤال بقواعد ثابتة (من غير LLM)."""
import re

BUG = re.compile(r"Traceback|\b\w*(?:Error|Exception):|\b(?:although|crash\w*|bug|not working|doesn't work|fails?)\b", re.I)
IMPACT = re.compile(r"\b(?:break\w*|affect\w*|impact\w*|depends?|dependants?|who calls|what calls|if i (?:modify|change)|changes?\?)", re.I)


def route(query: str) -> str:
    if BUG.search(query):
        return "bug"
    if IMPACT.search(query):
        return "impact"
    return "question"
