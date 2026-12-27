import stat
import zipfile

import pytest

from config.settings import IngestionLimits
from src.ingestion.zip_handler import UnsafeArchiveError, safe_extract


def make_zip(path, entries, compression=zipfile.ZIP_STORED):
    with zipfile.ZipFile(path, "w", compression) as z:
        for name, data in entries:
            z.writestr(name, data)
    return path


def test_extracts_normal_archive(tmp_path):
    out = safe_extract(make_zip(tmp_path / "a.zip", [("pkg/a.py", "x = 1")]), tmp_path / "out")
    assert (out / "pkg/a.py").read_text() == "x = 1"


@pytest.mark.parametrize("name", ["../evil.py", "a/../../evil.py", "/abs.py", "..\\evil.py", "C:/x.py"])
def test_rejects_traversal(tmp_path, name):
    with pytest.raises(UnsafeArchiveError):
        safe_extract(make_zip(tmp_path / "a.zip", [("ok.py", ""), (name, "")]), tmp_path / "out")
    assert not (tmp_path / "out").exists()
    assert not (tmp_path / "evil.py").exists()


def test_rejects_symlink(tmp_path):
    info = zipfile.ZipInfo("link.py")
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    with pytest.raises(UnsafeArchiveError):
        safe_extract(make_zip(tmp_path / "a.zip", [(info, "/etc/passwd")]), tmp_path / "out")


@pytest.mark.parametrize("limits", [IngestionLimits(max_zip_entries=1), IngestionLimits(max_total_bytes=3)])
def test_rejects_limits(tmp_path, limits):
    path = make_zip(tmp_path / "a.zip", [("a.py", "abc"), ("b.py", "abc")])
    with pytest.raises(UnsafeArchiveError):
        safe_extract(path, tmp_path / "out", limits)


def test_rejects_zip_bomb_ratio(tmp_path):
    path = make_zip(tmp_path / "a.zip", [("big.py", "0" * 3_000_000)], zipfile.ZIP_DEFLATED)
    with pytest.raises(UnsafeArchiveError):
        safe_extract(path, tmp_path / "out")


def test_rejects_invalid_zip(tmp_path):
    (tmp_path / "a.zip").write_text("not a zip")
    with pytest.raises(UnsafeArchiveError):
        safe_extract(tmp_path / "a.zip", tmp_path / "out")


def test_conflicting_entries_leave_nothing(tmp_path):
    path = make_zip(tmp_path / "a.zip", [("a", "file"), ("a/b.py", "")])
    with pytest.raises(UnsafeArchiveError):
        safe_extract(path, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_never_overwrites_existing_folder(tmp_path):
    with pytest.raises(FileExistsError):
        safe_extract(make_zip(tmp_path / "a.zip", [("a.py", "")]), tmp_path)
