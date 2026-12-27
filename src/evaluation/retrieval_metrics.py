"""المقاييس على مستوى الأدلة المطلوبة: كل دليل بيتحسب مرة واحدة بس."""
import math


def matches(chunk, item) -> bool:
    if chunk.path != item["file"]:
        return False
    symbol = item["symbol"]
    return symbol is None or chunk.symbol == symbol or (chunk.symbol or "").startswith(symbol + ".")


def score(chunks: list, expected: list) -> dict:
    gains, found = [], set()
    for chunk in chunks[:10]:
        new = {i for i, item in enumerate(expected) if i not in found and matches(chunk, item)}
        found |= new
        gains.append(len(new))
    top5 = chunks[:5]
    relevant5 = sum(any(matches(c, e) for e in expected) for c in top5)
    rank = next((r for r, g in enumerate(gains, 1) if g), 0)
    dcg = sum(1 / math.log2(r + 1) for r, g in enumerate(gains, 1) if g)
    ideal = sum(1 / math.log2(r + 1) for r in range(1, min(len(expected), 10) + 1))
    return {
        "recall@5": sum(any(matches(c, e) for c in top5) for e in expected) / len(expected),
        "recall@10": len(found) / len(expected),
        "precision@5": relevant5 / 5,
        "mrr": 1 / rank if rank else 0.0,
        "ndcg@10": dcg / ideal,
    }
