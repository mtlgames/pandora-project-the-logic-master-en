"""Exercise the real PS1 disc tools without changing the project's unpacked tree."""

import struct
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build  # noqa: E402


def test_msf_rollover():
    assert build.msf(0) == bytes.fromhex("00 02 00")
    assert build.msf(4349) == bytes.fromhex("00 59 74")
    assert build.msf(4350) == bytes.fromhex("01 00 00")


@pytest.fixture
def project(tmp_path):
    if not build.CUE.exists() or not (build.KIT / "mkpsxiso.exe").exists():
        pytest.skip("original disc and mkpsxiso required")
    # pytest retains tmp_path across sessions. Discard the disc-sized files now.
    with tempfile.TemporaryDirectory(dir=tmp_path) as tmp:
        build.unpack(Path(tmp))
        yield Path(tmp)


def test_disc_identity(project):
    build.verify_identity(build.pack(project))


def test_growing_scene_updates_cd_table(project):
    scene = project / "tree/DAT/SC00.DAT"
    payload = scene.read_bytes() + b"!" * 2048
    scene.write_bytes(payload)
    image = build.pack(project)
    files = build.disc_files(image)
    with image.open("rb") as stream:
        assert build.read_data(stream, *files["DAT/SC00.DAT"]) == payload
        exe = build.read_data(stream, *files[build.EXE])

    # SC00 now spans 16 sectors starting at 614. SC01 and the movie move one sector.
    assert files["DAT/SC01.DAT"][0] == 630
    assert files[build.MOVIE][0] == 6933
    assert struct.unpack_from("<I4s", exe, 0x80180958 - build.BASE + 8) == (32768, bytes.fromhex("00 10 14 00"))
    assert struct.unpack_from("<I4s", exe, 0x80180968 - build.BASE + 8) == (8192, bytes.fromhex("00 10 30 00"))
    assert struct.unpack_from("<I4s", exe, 0x80182378 - build.BASE + 8) == (1720, bytes.fromhex("01 34 33 00"))
