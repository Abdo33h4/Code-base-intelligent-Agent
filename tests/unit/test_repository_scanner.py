import pytest

from config.settings import IngestionLimits
from src.ingestion.repository_scanner import scan_repository


def write(root, name, data=b"x = 1\n"):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def paths(report):
    return [f.path for f in report.files]


def test_excluded_dirs_and_non_python(tmp_path):
    for name in ["b.py", "a/c.py", ".venv/lib.py", "node_modules/x.py", "__pycache__/y.py", "readme.md"]:
        write(tmp_path, name)
    assert paths(scan_repository(tmp_path)) == ["a/c.py", "b.py"]


def test_gitignore_nested_and_negation(tmp_path):
    write(tmp_path, ".gitignore", b"build/\n*_tmp.py\n")
    write(tmp_path, "sub/.gitignore", b"!keep_tmp.py\n")
    for name in ["build/a.py", "x_tmp.py", "sub/keep_tmp.py", "sub/drop_tmp.py", "ok.py"]:
        write(tmp_path, name)
    assert paths(scan_repository(tmp_path)) == ["ok.py", "sub/keep_tmp.py"]


def test_binary_large_and_generated(tmp_path):
    write(tmp_path, "bin.py", b"\x00\x01")
    write(tmp_path, "big.py", b"#" * 100)
    write(tmp_path, "gen.py", b"# Generated code. DO NOT EDIT.\n")
    write(tmp_path, "ok.py", b'msg = "do not edit"\n')
    report = scan_repository(tmp_path, IngestionLimits(max_source_bytes=50))
    assert paths(report) == ["ok.py"]
    assert report.skipped == {"binary": 1, "too_large": 1, "generated": 1}


def test_hash_changes_with_content(tmp_path):
    write(tmp_path, "a.py")
    first = scan_repository(tmp_path).files[0].sha256
    assert scan_repository(tmp_path).files[0].sha256 == first
    write(tmp_path, "a.py", b"x = 2\n")
    assert scan_repository(tmp_path).files[0].sha256 != first


def test_empty_and_missing_repository(tmp_path):
    assert paths(scan_repository(tmp_path)) == []
    with pytest.raises(NotADirectoryError):
        scan_repository(tmp_path / "nope")


def test_symlink_is_skipped(tmp_path):
    write(tmp_path, "ok.py")
    try:
        (tmp_path / "link.py").symlink_to(tmp_path / "ok.py")
    except OSError:
        pytest.skip("creating symlinks needs extra privileges on this system")
    report = scan_repository(tmp_path)
    assert paths(report) == ["ok.py"]
    assert report.skipped == {"symlink": 1}
