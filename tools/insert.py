"""Write the English of script/ and the engine changes it needs into an unpacked disc tree (docs/re/insertion.md).

The tree must be an unmodified unpack: every patch checks the bytes it replaces.
"""
import json
import struct
from collections import defaultdict
from pathlib import Path

import build
import marker
import name_entry
import textfmt
import vwf
from debug.save import _SC14_CHARS
from jp import NAMES, cells

ROOT = Path(__file__).resolve().parents[1]

# EXE words: address -> (original, new)
CODE = {
    0x80158268: (0x316200FF, 0x34020004),  # opcode 01 advances 4px, not the previous sprite's width
    0x80159CA4: (0x34042A30, 0x34040000 | textfmt.MAX_SPRITES * 36),  # Pool 2, per string
    0x80159D70: (0x34040360, 0x34040000 | textfmt.MAX_DIAGNOSTIC * 36),  # Pool 3 labels
}
# VM 05 packet arrays: marker.PACKETS, plus the logic editor, where the training page and the editor draw together.
PACKETS = {**marker.PACKETS, "SC08": [(0x3453, 1000, 1400)]}
# The name alphabet's fullwidth punctuation, drawn with the English font. The inverse of textfmt.NAME_CODES, plus ：
NAME_GLYPHS = {**{code: char for char, code in textfmt.NAME_CODES.items()}, "：": ":"}


def script_docs():
    return [json.loads(p.read_text(encoding="utf8")) for p in sorted((ROOT / "script").glob("*.json"))]


def expand_packets(stem, data):
    out = bytearray(data)
    for offset, before, after in PACKETS[stem]:
        if out[offset] != 5 or struct.unpack_from("<H", out, offset + 3)[0] != before:
            raise ValueError(f"{stem}: unexpected VM 05 at {offset:#x}")
        struct.pack_into("<H", out, offset + 3, after)
        if stem in ("SC11", "SC17", "SC19"):
            struct.pack_into("<H", out, offset + 1, after)
    return bytes(out)


def patch_code(exe):
    out = bytearray(exe)
    for address, (old, new) in CODE.items():
        offset = address - build.BASE
        if struct.unpack_from("<I", out, offset)[0] != old:
            raise ValueError(f"unexpected instruction at {address:#x}")
        struct.pack_into("<I", out, offset, new)
    return bytes(out)


def name_glyph(char, clut):
    """The English record for a cell of the name alphabet, or None where the original glyph stays (kana, symbols)."""
    char = NAME_GLYPHS.get(char, char)
    return vwf.glyph(char, 12, clut) if char in vwf.FONT else None


def patch_names(raw):
    """A 254-glyph table (offsets, count byte, one 8-byte record per name code, 03), Latin cells made proportional."""
    out = bytearray(raw)
    if len(out) != 4 + 1 + 8 * len(_SC14_CHARS) + 1:
        raise ValueError("unexpected name glyph table size")
    for i, char in enumerate(_SC14_CHARS):
        pos = 5 + 8 * i
        if out[pos] != 0 or out[pos + 7] != 0:
            raise ValueError(f"unexpected record for name code {i + 1:#x}")
        if record := name_glyph(char, out[pos + 6]):
            out[pos:pos + 8] = record
    return bytes(out)


def blank_cell(clut):
    u, v, page = next((u, v, page) for u, v, page, c in cells(12, 12) if c == "　")
    return bytes((0, u, v, 12, 12, page, clut, 0))


def keep_spaces(raw):
    """A record that stays as shipped: its 01 spaces advanced by the glyph before, so draw a 12px blank instead."""
    out, pos, clut, extra = bytearray(raw[:1]), 1, 16, 0
    while raw[pos] != 3:
        if raw[pos] == 0:
            width, clut = raw[pos + 3], raw[pos + 6]
            out += raw[pos:pos + 8]
            pos += 8
            continue
        if raw[pos] == 1:
            if pos == 1 or width != 12:
                raise ValueError("a kept space that doesn't follow a 12px glyph")
            out += blank_cell(clut)
            extra += 1
        else:
            out.append(raw[pos])
        pos += 1
    out[0] = min(255, out[0] + extra)
    return bytes(out) + b"\x03"


def name_bytes(en):
    return NAMES.encode("".join(textfmt.NAME_CODES.get(c, c) for c in en) + "{end}")


def insert(tree):
    tables, entries = defaultdict(list), {}
    names = defaultdict(list)
    for doc in script_docs():
        for table in doc["tables"]:
            tables[table["file"]].append(table)
        for e in doc["entries"]:
            if e["id"].startswith("RANK"):
                names[e["file"]].append(e)
            else:
                entries[e["id"]] = e

    name_entry_path = tree / "DAT/SC06.DAT"
    name_entry_path.write_bytes(name_entry.patch_script(name_entry_path.read_bytes()))
    translated = 0
    for path, file_tables in tables.items():
        target = tree / path
        data = bytearray(target.read_bytes())
        records = {}
        for t in file_tables:
            start = t["start"]
            if "lookup" in t:
                if t["lookup"]["jp"] == _SC14_CHARS:
                    size = struct.unpack_from("<H", data, start + 2 * t["count"])[0]
                    data[start:start + size] = patch_names(data[start:start + size])
                continue
            for i in range(t["count"]):
                key = f"{target.stem}:t{t['index']}:s{i}"
                if entries[key]["en"]:
                    records[key] = textfmt.encode(entries[key], entries[key]["en"])
                    translated += 1
                else:
                    a, b = struct.unpack_from("<HH", data, start + 2 * i)
                    records[key] = keep_spaces(data[start + a:start + b])
        target.write_bytes(marker.rebuild(bytes(data), file_tables, records))

    for path, rows in names.items():
        target = tree / path
        data = bytearray(target.read_bytes())
        for e in rows:
            if not e["en"]:
                continue
            raw = name_bytes(e["en"])
            if len(raw) > e["size"]:
                raise ValueError(f"{e['id']}: name exceeds its slot")
            data[e["offset"]:e["offset"] + len(raw)] = raw
            translated += 1
        target.write_bytes(data)

    for stem in PACKETS:
        target = tree / "DAT" / (stem + ".DAT")
        target.write_bytes(expand_packets(stem, target.read_bytes()))
    font = tree / "BIN/B01.NXT"
    font.write_bytes(vwf.install(font.read_bytes()))
    keys = tree / "BIN/B00.NXT"
    keys.write_bytes(name_entry.patch_keys(keys.read_bytes()))
    exe = tree / build.EXE
    exe.write_bytes(patch_code(exe.read_bytes()))
    print(f"Inserted {translated} English strings into {len(tables)} scripts and {len(names)} opponent packs")
