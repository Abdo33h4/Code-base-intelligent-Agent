"""دمج قوائم البحث مع الحفاظ على تغطية جوانب السؤال."""
import re

from src.retrieval.tokenizer import STOPWORDS, code_tokens


def query_variants(query: str) -> list[str]:
    """يقسم السؤال متعدد الجوانب لعبارات بحث، مع الاحتفاظ بالسؤال الأصلي."""
    parts = re.split(r"\s+(?:and|as well as|then)\s+|[,;\n]+", query, flags=re.I)
    parts = [part.strip(" \t?.!") for part in parts]
    parts = [part for part in parts
             if len({t for t in code_tokens(part) if t not in STOPWORDS}) >= 1]
    unique = list(dict.fromkeys(parts))
    if len(unique) <= 1:
        return [query]
    return [query] + [part for part in unique if part.lower() != query.strip().lower()]


def interleave(rankings: list[list[str]]) -> list[str]:
    """ياخد بالتبادل من كل بحث عشان جانب واحد ميسيطرش على أول النتائج."""
    merged = []
    seen = set()
    for rank in range(max((len(items) for items in rankings), default=0)):
        for items in rankings:
            if rank < len(items) and items[rank] not in seen:
                seen.add(items[rank])
                merged.append(items[rank])
    return merged



def rrf(rankings: list[list[str]], k: int = 60) -> list[str]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda item: (-scores[item], item))   # ترتيب ثابت عند التعادل
