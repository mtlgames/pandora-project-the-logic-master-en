"""The name entry without kana tabs keeps every size and refuses data it doesn't know."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import name_entry
from debug.save import _SC14_CHARS
from textfmt import NAME_CODES

SCRIPT, PACK = ROOT / "work/tree/DAT/SC06.DAT", ROOT / "work/tree/BIN/B00.NXT"
needs_tree = pytest.mark.skipif(not SCRIPT.exists(), reason="no unpacked disc")


@needs_tree
def test_script_edits_stay_in_the_bytecode():
    old = SCRIPT.read_bytes()
    new = name_entry.patch_script(old)
    changed = [i for i in range(len(old)) if old[i] != new[i]]
    assert len(new) == len(old) and changed and max(changed) < 10790  # the first string table
    # slots 0 to 4 open A, a, 0, symbols and leave; none is left that opens a kana keyboard
    assert struct.unpack_from("<4H", new, 0x97) == (0xC1, 0xC6, 0xD5, 0xDA)
    with pytest.raises(ValueError):
        name_entry.patch_script(new)


@needs_tree
def test_only_the_symbol_keys_change():
    old = PACK.read_bytes()
    new = name_entry.patch_keys(old)
    start, end = struct.unpack_from("<2I", old, 4 * name_entry.SYMBOLS)
    assert len(new) == len(old) and new[:start] == old[:start] and new[end:] == old[end:]
    assert new != old


def test_the_redrawn_keys_type_the_codes_of_the_name_alphabet():
    third_row = "?、。．・：★♥"
    assert third_row in _SC14_CHARS
    assert {third_row[k] for k in name_entry.GLYPHS} == {NAME_CODES[","], NAME_CODES["'"]}
