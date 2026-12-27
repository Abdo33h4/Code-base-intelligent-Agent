from src.verification.citations import BUILTINS


def test_python_keywords_are_known_identifiers():
    for name in ("try", "except", "finally", "raise", "return", "class", "def"):
        assert name in BUILTINS
