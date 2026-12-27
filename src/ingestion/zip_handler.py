"""فك ZIP بأمان: بنفحص كل الـ entries الأول، وبعدين نفك."""
import shutil
import stat
import zipfile
import zlib
from pathlib import Path, PurePosixPath

from config.settings import IngestionLimits


class UnsafeArchiveError(Exception):
    """الأرشيف تالف أو خطر."""


def _check_entry(info: zipfile.ZipInfo, limits: IngestionLimits) -> None:
    name = info.filename.replace("\\", "/")          # نوحّد الفواصل عشان Windows
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or ":" in name:
        raise UnsafeArchiveError(f"unsafe path: {info.filename}")   # path traversal
    if stat.S_ISLNK(info.external_attr >> 16):        # symlink ممكن يشاور برا الفولدر
        raise UnsafeArchiveError(f"symlink not allowed: {info.filename}")
    if info.flag_bits & 0x1:                          # ملف متشفر
        raise UnsafeArchiveError(f"encrypted entry: {info.filename}")
    ratio = info.file_size / max(info.compress_size, 1)
    if info.file_size > 1024 * 1024 and ratio > limits.max_compression_ratio:
        raise UnsafeArchiveError(f"suspicious compression ratio: {info.filename}")


def safe_extract(zip_path: Path, destination: Path,
                 limits: IngestionLimits = IngestionLimits()) -> Path:
    """يفك الأرشيف في فولدر جديد. لو أي حاجة غلط، مفيش حاجة بتفضل."""
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(destination)            # عمرنا ما نكتب فوق فولدر موجود
    try:
        with zipfile.ZipFile(zip_path) as archive:
            entries = archive.infolist()
            if len(entries) > limits.max_zip_entries:
                raise UnsafeArchiveError("too many entries")
            if sum(e.file_size for e in entries) > limits.max_total_bytes:
                raise UnsafeArchiveError("archive too large")
            for info in entries:
                _check_entry(info, limits)
            destination.mkdir(parents=True)
            for info in entries:
                target = destination / info.filename.replace("\\", "/")
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
    except (zipfile.BadZipFile, zlib.error, OSError, NotImplementedError) as error:
        shutil.rmtree(destination, ignore_errors=True)    # ننضف الفك الناقص
        raise UnsafeArchiveError(f"cannot extract archive: {error}") from error
    return destination
