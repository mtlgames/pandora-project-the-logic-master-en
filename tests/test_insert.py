"""The insertion build's own patches: name glyph tables, kept spaces and engine words. No ROM needed."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import build
import insert
import vwf
from debug.save import _SC14_CHARS


def test_name_table_gets_english_glyphs_where_the_font_has_them():
    old = bytes((0, 0, 12, 12, 14, 17, 0))
    record = bytes((0, 1)) + old[1:]
    raw = struct.pack("<HH", 4, 4 + 1 + 8 * 254 + 1) + b"\xfe" + record * 254 + b"\x03"
    out = insert.patch_names(raw)
    assert len(out) == len(raw)
    cell = lambda char: out[5 + 8 * _SC14_CHARS.index(char):][:8]
    assert cell("A") == vwf.glyph("A", 12, 17)
    assert cell("。") == vwf.glyph("'", 12, 17) and cell("、") == vwf.glyph(",", 12, 17)
    assert cell("あ") == record and cell("★") == record


def test_kept_spaces_keep_their_12px():
    glyph = bytes((0, 0, 0, 12, 12, 14, 17, 0))
    out = insert.keep_spaces(b"\x01" + glyph + b"\x01\x02\x03")
    assert out == b"\x02" + glyph + insert.blank_cell(17) + b"\x02\x03"
    with pytest.raises(ValueError):
        insert.keep_spaces(b"\x00\x01\x03")


def test_code_patch_refuses_other_instructions():
    words = insert.code_words()
    exe = bytearray(max(words) - build.BASE + 4)
    for address, (old, _) in words.items():
        struct.pack_into("<I", exe, address - build.BASE, old)
    new = insert.patch_code(exe)
    assert struct.unpack_from("<I", new, 0x80159CA4 - build.BASE)[0] == 0x34043F48
    with pytest.raises(ValueError):
        insert.patch_code(new)
