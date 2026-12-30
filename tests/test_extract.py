"""Regression tests for both text formats, also runnable without a disc."""

import struct
import sys
from copy import deepcopy
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from debug.strview import parse_string_tables  # noqa: E402
from extract import pack_table, references, verify  # noqa: E402
from jp import decode_name, decode_record, encode_name, encode_record  # noqa: E402


def test_palette_controls_and_drawn_blank():
    raw = bytes.fromhex("03 01 0000000c0c0e1000 02 02 0090540c0c0f1600 00b4900c0c0e1000 01 03")
    row = decode_record(raw)
    assert row["jp"] == r" あ\n\n多　 "
    assert row["runs"] == [[0, 12, 12, 16], [4, 12, 12, 22], [5, 12, 12, 16]]
    assert encode_record(row) == raw


def test_credit_tiles_and_clut_zero():
    raw = bytes.fromhex("03 00d0b008080e0000 0000b008080e1000 0000b808080e1000 03")
    row = decode_record(raw)
    assert row["jp"] == " A4"
    assert encode_record(row) == raw


@pytest.mark.parametrize("hexdata", ["00 04 03", "00 03 01", "01 01 03", "00 01", "01 00ffff0c0c0e1000 03"])
def test_invalid_records_never_truncate(hexdata):
    with pytest.raises(ValueError):
        decode_record(bytes.fromhex(hexdata))


def test_name_aliases_and_slot_tail():
    slot = bytes.fromhex("38 89 fe fd 00 ff") + bytes(14)
    row = decode_name(slot)
    assert row == {"jp": "ーー　　", "aliases": [[1, 137], [2, 254]]}
    assert encode_name(row) == slot[:5]
    assert decode_name(b"\0" + bytes([0xff]) * 19)["jp"] == ""
    with pytest.raises(ValueError, match="unterminated"):
        decode_name(bytes([1]) * 20)


def test_embedded_description_and_continuation():
    data = bytearray(501)
    data[0x17D:0x18B] = bytes.fromhex("02 00 00 00 00 00 00 04") + struct.pack("<H", 501) + bytes.fromhex("3f 01 02 14")
    raw = bytes.fromhex("01 0090540c0c0f1000 03")
    data.extend(pack_table([raw]) + b"\x1c\x20\x00")
    tables = parse_string_tables(data)
    assert tables == [(501, [raw])]
    assert references(data, tables) == {501: [{"op": "02:00", "ptr": 389, "pool": 2}]}


def test_overlapping_sc08_operand_patterns():
    data = bytes.fromhex("02 17 0d 02 0e 00 08 00 02 00 12 00 10 00 00 00")
    assert references(data, [(16, [])]) == {16: [{"op": "02:17", "ptr": 12}]}


def test_verify_preserves_translation_but_catches_source_drift():
    doc = {"tables": [], "entries": [{"id": "test", "jp": "あ", "en": "", "ptr": 4}]}
    translated = deepcopy(doc)
    translated["entries"][0]["en"] = "Ah"
    verify(doc, translated, "demo", "en")
    translated["entries"][0]["ptr"] = 6
    with pytest.raises(ValueError, match="ptr"):
        verify(doc, translated, "demo", "en")
