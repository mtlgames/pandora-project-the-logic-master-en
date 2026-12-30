"""check_rom.py must refuse a wrong or missing dump: every later offset assumes the pinned one."""
import hashlib
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import check_rom  # noqa: E402


def listing(tmp_path, monkeypatch, data, sha):
    monkeypatch.setattr(check_rom, "ROOT", tmp_path)
    (tmp_path / "rom").mkdir()
    if data is not None:
        (tmp_path / "rom" / "a b (Track 01).bin").write_bytes(data)
    f = tmp_path / "rom.sha1"
    f.write_text(f"# header\n{sha}  rom/a b (Track 01).bin\n", encoding="utf-8")
    return f


def test_accepts_the_pinned_dump(tmp_path, monkeypatch):
    check_rom.check(listing(tmp_path, monkeypatch, b"disc", hashlib.sha1(b"disc").hexdigest()))


def test_refuses_another_dump(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="expected"):
        check_rom.check(listing(tmp_path, monkeypatch, b"patched", hashlib.sha1(b"disc").hexdigest()))


def test_refuses_a_missing_dump(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="missing"):
        check_rom.check(listing(tmp_path, monkeypatch, None, hashlib.sha1(b"disc").hexdigest()))


def test_repo_listing_pins_every_track():
    lines = (Path(__file__).resolve().parents[1] / "rom.sha1").read_text(encoding="utf-8").splitlines()
    bins = [l for l in lines if l.endswith(".bin") and not l.startswith("#")]
    assert len(bins) == 14
