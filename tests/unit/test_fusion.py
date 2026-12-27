from src.retrieval.fusion import interleave, query_variants
from src.retrieval.tokenizer import code_tokens


def test_multi_aspect_query_is_split_and_keeps_original():
    variants = query_variants("Explain borrowing, returning and fines")
    assert variants[0] == "Explain borrowing, returning and fines"
    assert "Explain borrowing" in variants
    assert "returning" in variants
    assert "fines" in variants


def test_interleave_preserves_coverage_across_query_aspects():
    merged = interleave([["borrow", "shared"], ["return", "shared"], ["fine"]])
    assert merged[:3] == ["borrow", "return", "fine"]
    assert len(merged) == len(set(merged))


def test_single_aspect_query_is_not_changed():
    query = "Where is product stock decremented?"
    assert query_variants(query) == [query]


def test_common_inflections_match_code_symbols():
    assert "borrow" in code_tokens("borrowing")
    assert "return" in code_tokens("returning")
    assert "fine" in code_tokens("fines")
