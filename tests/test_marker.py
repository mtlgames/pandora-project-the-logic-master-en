"""Marker coverage, measured limits and binary safety. No ROM needed."""
from collections import Counter
import json
from pathlib import Path
import struct
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import marker
import vwf
from extract import pack_table
from windows import ROOT, assignments, boxes


def test_ascii():
    assert "".join(vwf.FONT) == "".join(map(chr, range(32, 127)))
    assert len(set(vwf.FONT.values())) == 95
    assert all(1 <= vwf.width(c) <= 8 for c in vwf.FONT)
    data = bytearray(32788)
    struct.pack_into("<II", data, 4, 12, len(data))
    struct.pack_into("<HH", data, 16, 64, 256)
    out = vwf.install(data)
    assert out[:20+208*128] == data[:20+208*128]
    for c, cols in vwf.FONT.items():
        _, u, v, w, h, page, _, _ = vwf.glyph(c)
        assert u+w <= 256 and v+h <= 256 and page == 14
        assert vwf.glyph(c, 8)[2] == v+2
        for y in range(8):
            start = 20 + (v+2+y)*128 + u//2
            pixels = int.from_bytes(out[start:start+4], "little")
            assert pixels == sum(((b >> y) & 1) << (i*4) for i, b in enumerate(cols))
    assert vwf.record("W  i\nA") == (b"\x05" + vwf.glyph("W") + 2*vwf.glyph(" ")
                                      + vwf.glyph("i") + b"\x02" + vwf.glyph("A") + b"\x03")


def test_relocate_tables_and_lookup():
    t0 = {"file": "SC00.DAT", "index": 0, "start": 4, "count": 1, "refs": [{"ptr": 0}]}
    t1 = {"file": "SC00.DAT", "index": 1, "start": 10, "count": 1, "refs": [{"ptr": 2}], "lookup": {}}
    old = pack_table([b"\0\3"])
    lookup = pack_table([vwf.record("ABC")])
    original = struct.pack("<HH", 4, 10) + old + lookup
    new = vwf.record("Wider")
    output = marker.rebuild(original, [t0, t1], {"SC00:t0:s0": new})
    assert output == struct.pack("<HH", 4, 4+len(pack_table([new]))) + pack_table([new]) + lookup
    with pytest.raises(ValueError, match="wrong source"):
        marker.rebuild(b"\0\0" + original[2:], [t0], {"SC00:t0:s0": new})


@pytest.mark.parametrize("message", ["A", "Longer than the original table"])
def test_anm_resume(message):
    t = {"file": "ANM000.DAT", "index": 0, "start": 2, "count": 1, "refs": [{"ptr": 0}]}
    original = b"\2\0" + pack_table([vwf.record("Short")]) + b"\x1cNEXT"
    raw = vwf.record(message)
    output = marker.rebuild(original, [t], {"ANM000:t0:s0": raw})
    assert output[len(original)-5:len(original)] == b"\x1cNEXT"
    pos = struct.unpack_from("<H", output)[0]
    assert pos == (2 if message == "A" else len(original))
    assert output[pos:pos+len(raw)+4] == pack_table([raw])


def test_window_coverage_and_jp_calibration():
    limits = boxes()
    ids = set()
    groups = set()
    excess = Counter()
    for p in (ROOT / "script").glob("*.json"):
        for e in json.loads(p.read_text(encoding="utf8"))["entries"]:
            for key, name in assignments(e):
                assert key not in ids
                ids.add(key)
                groups.add(name)
                width, rows, _ = limits[name]
                lines = e["jp"].split(r"\n")
                assert len(lines) <= rows
                # Run indexes count a newline once. A 01 space advances by the preceding width.
                widths = [12] * sum(len(s)+1 for s in lines)
                for start, advance, _, _ in e.get("runs", []):
                    widths[start:] = [advance]*(len(widths)-start)
                offset = 0
                for i, line in enumerate(lines):
                    px = sum(widths[offset:offset+len(line)])
                    offset += len(line)+1
                    if px > width:
                        # The three known layouts are explained in docs/re/marker.md.
                        if name == "direction":
                            assert px == 60 and 16 <= int(key.split(":s")[1]) <= 19
                        elif name == "debug_settings":
                            assert i == 0 and px <= 216
                        else:
                            assert key[:6] in ("ANM027", "ANM066", "ANM112", "ANM122") and px == 252
                        excess[name] += 1
    assert excess == {"direction": 4, "debug_settings": 6, "unit_info": 4}
    assert len(ids) == 1953+87
    assert groups == set(limits)
