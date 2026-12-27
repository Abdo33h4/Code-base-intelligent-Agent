"""قرار: الملف ده ندخله في الـ index ولا لأ، وليه."""
from pathlib import Path

GENERATED_SUFFIXES = ("_pb2.py", "_pb2_grpc.py")
GENERATED_MARKERS = (b"@generated", b"do not edit")


def skip_reason(path: Path, max_bytes: int) -> str | None:
    """يرجّع سبب التجاهل، أو None لو الملف مقبول."""
    if path.is_symlink():
        return "symlink"
    if path.suffix != ".py":
        return "not_python"
    if path.stat().st_size > max_bytes:
        return "too_large"
    data = path.read_bytes()
    if b"\x00" in data[:8192]:                        # null byte معناه binary
        return "binary"
    header = b"\n".join(data.splitlines()[:5]).lower()  # أول 5 سطور بس
    comments = b"\n".join(l for l in header.splitlines() if l.lstrip().startswith(b"#"))
    if path.name.endswith(GENERATED_SUFFIXES) or any(m in comments for m in GENERATED_MARKERS):
        return "generated"
    return None
