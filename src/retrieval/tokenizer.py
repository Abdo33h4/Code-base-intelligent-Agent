"""تقسيم الأسماء البرمجية: get_user -> get_user, get, user."""
import re

STOPWORDS = frozenset("a an and are at be by do does for how in is it of on or the this to what when where which who".split())


def _stem_common_english(word: str) -> str:
    """تطبيع بسيط لصيغ الجمع والتصريف الشائعة من غير dependency خارجية."""
    if len(word) > 5 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 5 and word.endswith("ing"):
        root = word[:-3]
        if len(root) > 2 and root[-1] == root[-2]:
            root = root[:-1]
        if root.endswith(("mak", "us", "writ", "giv", "tak")):
            root += "e"
        return root
    if len(word) > 4 and word.endswith("ed"):
        root = word[:-2]
        if root.endswith("i"):
            root = root[:-1] + "y"
        return root
    if len(word) > 4 and word.endswith("es") and word[:-2].endswith(("s", "x", "z", "ch", "sh")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def code_tokens(text: str) -> list[str]:
    tokens = []
    for word in re.findall(r"\w+", text):
        parts = [p.lower() for piece in word.split("_")
                 for p in re.findall(r"[A-Z]+(?=[A-Z][a-z]|\d|\b)|[A-Z]?[a-z]+|[A-Z]+|\d+", piece)]
        whole = word.lower()
        tokens.append(whole)                       # الاسم كامل للبحث الدقيق
        stem = _stem_common_english(whole)
        if stem != whole:
            tokens.append(stem)                    # borrowing -> borrow، fines -> fine
        tokens += [p for p in parts if p != whole]  # وأجزاؤه
    return tokens
