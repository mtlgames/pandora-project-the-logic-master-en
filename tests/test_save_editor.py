"""Unit tests for tools/debug/save.py (SC14 1-byte codec and Dock struct editing)."""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/debug"))
import save  # noqa: E402


def make_synthetic_card() -> bytearray:
    card = bytearray(save.MCD_SIZE)
    card[0:2] = b"MC"
    card[127] = ord("M") ^ ord("C")
    # Directory entry 1
    card[128] = 0x51
    struct.pack_into("<I", card, 128 + 4, 0x2000)
    struct.pack_into("<H", card, 128 + 8, 0xFFFF)
    card[128 + 10 : 128 + 10 + len(save.DOCK_FILENAME)] = save.DOCK_FILENAME
    save.fix_dir_xor(card, 1)
    # Block 1 Dock payload
    base = save.BLOCK_SIZE + save.DOCK_PAYLOAD_OFF
    struct.pack_into("<H", card, base, 1)
    struct.pack_into("<I", card, base + 0x4BC, save.DOCK_MAGIC)
    return card


def test_sc14_roundtrip():
    for s in ["PANDORA", "Unit 01", "テスト", "WWWWWWWWWWWWWWWWWWW"]:
        enc = save.encode_sc14(s)
        assert len(enc) <= 19
        assert save.decode_sc14(enc) == s


def test_edit_and_inspect_roundtrip(tmp_path):
    src = tmp_path / "base.mcd"
    dst = tmp_path / "edited.mcd"
    src.write_bytes(make_synthetic_card())

    rc = save.main([
        "edit", str(src), str(dst),
        "--dock-name", "LOGICMASTER",
        "--money", "32000",
        "--units", "0,5,45,149",
        "--team", "0,1,2,3",
        "--unit-names", "ALPHA,BETA,GAMMA,DELTA",
        "--event-stats", "25,20,5",
        "--match-stats", "10,8,2",
        "--tier", "2",
        "--rank", "0",
    ])
    assert rc == 0

    info = save.inspect_dock(dst)
    assert info["dock_name"] == "LOGICMASTER"
    assert info["money"] == 32000
    assert info["units"] == [0, 5, 45, 149]
    assert info["team"] == [0, 1, 2, 3]
    assert info["unit_names"] == ["ALPHA", "BETA", "GAMMA", "DELTA"]
    assert info["event_stats"] == (25, 20, 5)
    assert info["match_stats"] == (10, 8, 2)
    assert info["tier"] == 2
    assert info["ladder_cnt"] == 20
