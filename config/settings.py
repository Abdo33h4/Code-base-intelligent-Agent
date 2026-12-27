"""إعدادات الـ ingestion: كل الحدود في مكان واحد."""
from dataclasses import dataclass


@dataclass(frozen=True)
class IngestionLimits:
    max_zip_entries: int = 5_000                 # أقصى عدد entries جوه الـ ZIP
    max_total_bytes: int = 200 * 1024 * 1024     # أقصى حجم بعد الفك
    max_compression_ratio: int = 200             # أعلى من كده غالباً zip bomb
    max_source_bytes: int = 1024 * 1024          # ملف Python أكبر من 1MB بنتجاهله


EXCLUDED_DIRS = frozenset({".git", "venv", ".venv", "__pycache__", "node_modules"})
