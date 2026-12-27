"""يمشي على الـ repo ويطلع ملفات Python المقبولة + تقرير بالمتجاهَل."""
import hashlib
import os
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from pathspec import GitIgnoreSpec

from config.settings import EXCLUDED_DIRS, IngestionLimits
from src.ingestion.file_filter import skip_reason


@dataclass(frozen=True)
class SourceFile:
    path: str        # المسار النسبي بصيغة posix (ده اللي هيظهر في الـ citations)
    size: int
    sha256: str      # عشان منعيدش معالجة ملف متغيرش


@dataclass
class ScanReport:
    files: list[SourceFile] = field(default_factory=list)
    skipped: Counter = field(default_factory=Counter)


def _is_ignored(path: Path, specs: list, is_dir: bool) -> bool:
    ignored = False
    for base, spec in specs:                  # الأعمق بييجي الآخر فبيكسب
        relative = path.relative_to(base).as_posix() + ("/" if is_dir else "")
        result = spec.check_file(relative).include
        if result is not None:
            ignored = result
    return ignored


def scan_repository(root: Path, limits: IngestionLimits = IngestionLimits()) -> ScanReport:
    root = Path(root)
    if not root.is_dir():
        raise NotADirectoryError(root)
    report = ScanReport()
    inherited: dict[Path, list] = {root: []}  # قواعد .gitignore لكل فولدر
    for current, dirs, names in os.walk(root, followlinks=False):
        here = Path(current)
        specs = list(inherited[here])
        gitignore = here / ".gitignore"
        if gitignore.is_file() and not gitignore.is_symlink():
            lines = gitignore.read_text(encoding="utf-8", errors="replace").splitlines()
            specs.append((here, GitIgnoreSpec.from_lines(lines)))
        kept = []
        for name in sorted(dirs):
            child = here / name
            if name in EXCLUDED_DIRS or child.is_symlink() or _is_ignored(child, specs, True):
                report.skipped["excluded_dir"] += 1
                continue
            kept.append(name)
            inherited[child] = specs
        dirs[:] = kept                        # os.walk مش هيدخل الباقي
        for name in sorted(names):
            path = here / name
            if _is_ignored(path, specs, False):
                report.skipped["gitignored"] += 1
                continue
            reason = skip_reason(path, limits.max_source_bytes)
            if reason:
                report.skipped[reason] += 1
                continue
            data = path.read_bytes()
            report.files.append(SourceFile(path.relative_to(root).as_posix(),
                                           len(data), hashlib.sha256(data).hexdigest()))
    report.files.sort(key=lambda f: f.path)   # ترتيب ثابت = نتيجة قابلة للتكرار
    return report
