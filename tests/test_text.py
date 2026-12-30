"""The English markup of tools/textfmt.py and the script adapter of tools/batches.py."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import batches
import textfmt
import vwf


@pytest.fixture(scope="module")
def script():
    return batches.index()


def test_wrap_fills_lines_and_keeps_breaks_indents_and_colors():
    text = "{16}one two three\\n\\n    four five"
    lines = textfmt.wrap(text, textfmt.pixels("one two")).split("\\n")
    assert lines == ["{16}one two", "three", "", "    four", "five"]
    assert all(textfmt.pixels(line) <= textfmt.pixels("one two") for line in lines if line != "    four")
    assert textfmt.pixels("{16}A{21}★") == vwf.width("A") + 12


def test_tagged_shows_color_changes_only_when_there_are_several(script):
    assert "{" not in script["SC07:t0:s0"]["jp"]
    assert script["TRA00:t0:s0"]["jp"].startswith("{21}")


def test_parameter_boxes_stay_where_the_game_draws_the_values(script):
    entry = script["SC07:t1:s0"]
    starts = textfmt.slots(entry)
    assert starts == [[0, 72], [0]]
    rows = [row for row, _ in textfmt.layout(entry, "(   ) + (   ): sum\\n(   )")]
    brackets = [[(x, c) for x, c, _ in row if c in "()"] for row in rows]
    assert [x + vwf.width("(") for row in brackets for x, c in row if c == "("] == [12, 84, 12]
    assert [x for row in brackets for x, c in row if c == ")"] == [48, 120, 48]
    assert any("runs into" in p for p in textfmt.problems(entry, "(   ) plus and (   )\\n(   )"))
    assert any("missing" in p for p in textfmt.problems(entry, "(   ) + (   )\\nsum"))
    assert any("more parameter" in p for p in textfmt.problems(entry, "(   )(   )(   )\\n(   )"))


def test_encode_places_every_glyph_and_spends_no_sprite_on_spaces(script):
    entry = script["SC00:t0:s1"]
    raw = textfmt.encode(entry, "a b\\nc")
    assert raw[0] == 3 and raw[-1] == 3
    assert raw[1:9] == vwf.glyph("a", 12, entry["runs"][0][3])
    assert raw[9] == 1 and raw[18] == 2
    assert textfmt.sprites(entry, "a b\\nc") == 3


def test_name_limits(script):
    name = next(e for k, e in script.items() if e["box"] == "eve_unit")
    assert textfmt.problems(name, "Panhead No. 1") == []
    assert any("slot holds" in p for p in textfmt.problems(name, "a" * 20))
    assert any("alphabet" in p for p in textfmt.problems(name, "Panhead @"))


def test_colors_must_match(script):
    entry = next(e for e in script.values() if e["box"] == "unit_info")
    assert any("colors differ" in p for p in batches.width_problems(entry, "Hopebeck"))
    assert batches.width_problems(entry, entry["en"]) == []


def test_merge_writes_only_the_translation(tmp_path):
    source = ROOT / "script/TRA00.json"
    before = json.loads(source.read_text(encoding="utf-8"))
    path, doc, entries = next(d for d in batches.docs() if d[0].name == "TRA00.json")
    entries[0]["en"] = "changed"
    copy = tmp_path / "TRA00.json"
    copy.write_bytes(source.read_bytes())
    batches.write_doc(copy, doc)
    after = json.loads(copy.read_text(encoding="utf-8"))
    assert after[batches.ENTRIES][0].pop("en") == "changed"
    before[batches.ENTRIES][0].pop("en")
    assert after == before
