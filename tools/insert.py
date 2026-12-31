"""Write the English of script/ and the engine changes it needs into an unpacked disc tree (docs/re/insertion.md).

The tree must be an unmodified unpack: every patch checks the bytes it replaces. plan() records each write with its
original and new bytes; tools/verify.py checks the built disc against that record.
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
    # 02:0e (name renderer): when called by bank 4 (SC06 Name Entry), store exact rendered pixel width
    # ($s1, or 0 if empty) into unused bank-4 VM register 0x2b (0x801D7446) so the underline cursor tracks VWF.
    0x80159214: (0x00000000, 0x00008821),  # move $s1, $zero (in load-delay slot before empty-string exits)
    0x80159218: (0x1040007C, 0x10400079),  # beqz $v0, 0x80159400
    0x80159234: (0x10400075, 0x10400072),  # beqz $v0, 0x80159400
    0x80159310: (0x1040003E, 0x1040003B),  # beqz $v0, 0x80159400
    0x801593F0: (0x25620001, 0x256B0001),  # addiu $t3, $t3, 1
    0x801593F4: (0x00405821, 0x29620018),  # slti $v0, $t3, 0x18
    0x801593F8: (0x00021400, 0x1440FFC0),  # bnez $v0, 0x801592FC
    0x801593FC: (0x00021403, 0x254A0024),  # addiu $t2, $t2, 0x24
    0x80159400: (0x28420018, 0x92420016),  # lbu $v0, 0x16($s2) (task bank)
    0x80159404: (0x1440FFBD, 0x8E430058),  # lw $v1, 0x58($s2) (VM PC)
    0x80159408: (0x254A0024, 0x2442FFFC),  # addiu $v0, $v0, -4
    0x8015940C: (0x8E420058, 0x14400002),  # bnez $v0, 0x80159418
    0x80159410: (0x00000000, 0x3C01801D),  # lui $at, 0x801d
    0x80159414: (0x2442000D, 0xA4317446),  # sh $s1, 0x7446($at) -> breg(4, 0x2b)
    0x80159418: (0xAE420058, 0x2463000D),  # addiu $v1, $v1, 0x0d
    0x8015941C: (0x00001021, 0xAE430058),  # sw $v1, 0x58($s2)
    0x80159444: (0x00000000, 0x00001021),  # move $v0, $zero (in jr $ra delay slot)
}

# 02:19 starter unit default names in DAT/SC16.DAT (Dock Make): (op_offset, orig_ptr, SC12 unit id)
SC16_STARTERS = (
    (0x09FA, 0x0A31, "SC12:t1:s0"),   # Hopebeck
    (0x0A0C, 0x0A38, "SC12:t1:s5"),   # Hi-Hat
    (0x0A1E, 0x0A3E, "SC12:t1:s45"),  # Ainasta
)
ANM_DEFAULT_OP = 0x0154   # 02 19 15 58 0d in every MDL/U*/ANM*.DAT
ANM_DEFAULT_PTR = 0x0D58

# The VM's 48 string registers. The game spaces them 16 bytes apart at 0x801D6EF0 and copies 20-byte name slots into
# them. They move to the top 12 blocks of the game's 128-byte-block heap, 32 bytes each (docs/re/insertion.md).
STRINGS = 0x80139A00
STRING_STRIDE = 32
STRING_COUNT = 48
HEAP_INIT = 0x801647E0  # clears the heap's block map; rewritten to leave the last 12 blocks marked used
HEAP_OLD = (0x00001821, 0x00031400, 0x00021403, 0x3C01801D, 0x2421409C, 0x00220821, 0xA0200000, 0x24630001,
            0x3062FFFF, 0x2C422540, 0x1440FFF6, 0x00000000, 0xA7800204, 0x03E00008, 0x00000000)
HEAP_NEW = (
    0x00001821,  # move v1, zero
    0x3C01801D,  # lui at, 0x801d
    0x00230821,  # addu at, at, v1
    0x28622534,  # slti v0, v1, 0x2534
    0x38420001,  # xori v0, v0, 1
    0xA022409C,  # sb v0, 0x409c(at)
    0x24630001,  # addiu v1, v1, 1
    0x28622540,  # slti v0, v1, 0x2540
    0x1440FFF8,  # bnez v0, the lui
    0x00000000,
    0xA7800204,  # sh zero, 0x204(gp)
    0x03E00008,  # jr ra
    0x00000000, 0x00000000, 0x00000000,
)
# The addiu of each `lui r, 0x801d; addiu r, r, 0x6ef0` pair that addresses the registers, with its register number.
STRING_BASES = {
    1: (0x8013BD90, 0x80158D00, 0x80158E40, 0x8015972C, 0x8015A58C, 0x8015D354),
    2: (0x801572B8, 0x80159150, 0x8015954C, 0x801596B4, 0x8015A544, 0x8015D2D0, 0x8015D580, 0x8015DD50),
    3: (0x80158520, 0x801592F0, 0x80159494, 0x80159624, 0x8015974C, 0x8015A420, 0x8015D374),
    4: (0x80155E04, 0x80158458, 0x80158C30, 0x80158DE0, 0x80158F44, 0x80159074, 0x80159228, 0x8015A370,
        0x8015DE10, 0x8015E1E4),
    6: (0x801569DC, 0x80156B6C, 0x80156D64, 0x801574D4, 0x8015E0A4),
}
# The instruction that turns a register number into its offset: sll by 4, or sra by 12 after sll by 16.
STRING_SHIFTS = {
    0x8013BD80: 0x00101100, 0x80155DFC: 0x00103900, 0x801569D4: 0x00042303, 0x80156B64: 0x00042303,
    0x80156D5C: 0x00042303, 0x801572B0: 0x00052900, 0x801574CC: 0x00042303, 0x80158450: 0x00031100,
    0x80158524: 0x00141100, 0x80158C28: 0x00101900, 0x80158CF8: 0x00021900, 0x80158DD8: 0x00128100,
    0x80158F3C: 0x00103100, 0x8015906C: 0x00103100, 0x80159154: 0x00071900, 0x80159220: 0x00031100,
    0x801592F4: 0x00141100, 0x80159498: 0x00021100, 0x80159544: 0x00052900, 0x8015961C: 0x00052900,
    0x801596AC: 0x00042100, 0x80159724: 0x00021100, 0x80159750: 0x00071100, 0x8015A368: 0x00103100,
    0x8015A424: 0x00081100, 0x8015A53C: 0x00102100, 0x8015A548: 0x00052900, 0x8015A584: 0x00021100,
    0x8015D2C8: 0x00108303, 0x8015D34C: 0x00021303, 0x8015D378: 0x00021303, 0x8015D578: 0x00052B03,
    0x8015DD48: 0x00052B03, 0x8015DE04: 0x00029303, 0x8015E09C: 0x00042100, 0x8015E1C8: 0x0002A900,
}
# VM 05 packet arrays: marker.PACKETS, plus the logic editor (training + editor draw together) and SC03/SC12
# raised to 800 so a full 20-unit dock + longest unit description (ANM133, 243 sprites) never truncates.
PACKETS = {**marker.PACKETS, "SC03": [(0x3943, 250, 800)], "SC08": [(0x3453, 1000, 1400)], "SC12": [(0x2a27, 200, 800)]}
# The name alphabet's fullwidth punctuation, drawn with the English font. The inverse of textfmt.NAME_CODES, plus ：
NAME_GLYPHS = {**{code: char for char, code in textfmt.NAME_CODES.items()}, "：": ":"}


def script_docs():
    return [json.loads(p.read_text(encoding="utf8")) for p in sorted((ROOT / "script").glob("*.json"))]


# SC11 Record Card layout: move the 9 left-hand labels 6px left (x=52 -> 46) so full glossary
# labels ("Event Battle wins, losses" / "Match Battle wins, losses") clear 4-digit counts, keep
# the suffix columns at their original screen X (+6), and centre the "Record" title at x=165.
SC11_LAYOUT = (
    (0x1601, 0x0034, 0x002E),  # parent origin x: 52 -> 46
    (0x1649, 0x00C4, 0x00CA), (0x1651, 0x0080, 0x0086), (0x1659, 0x00C4, 0x00CA),
    (0x1661, 0x00C4, 0x00CA), (0x1669, 0x00C4, 0x00CA), (0x1671, 0x0080, 0x0086),
    (0x1679, 0x00C4, 0x00CA), (0x1681, 0x00C4, 0x00CA), (0x1689, 0x00C4, 0x00CA),
    (0x1691, 0x0080, 0x0086), (0x1699, 0x00C4, 0x00CA), (0x16A1, 0x00C4, 0x00CA),
    (0x16A9, 0x0068, 0x0077),  # "Record" title dx: 104 -> 119 (x=165, centred in box)
)


def patch_sc11_layout(data):
    out = bytearray(data)
    for off, old, new in SC11_LAYOUT:
        if struct.unpack_from("<H", out, off)[0] != old:
            raise ValueError(f"SC11: unexpected layout word at {off:#x}")
        struct.pack_into("<H", out, off, new)
    return bytes(out)


def expand_packets(stem, data):
    out = bytearray(data)
    for offset, before, after in PACKETS[stem]:
        if out[offset] != 5 or struct.unpack_from("<H", out, offset + 3)[0] != before:
            raise ValueError(f"{stem}: unexpected VM 05 at {offset:#x}")
        struct.pack_into("<H", out, offset + 3, after)
        if stem in ("SC03", "SC11", "SC12", "SC17", "SC19"):
            struct.pack_into("<H", out, offset + 1, after)
    return bytes(out)


def code_words():
    """Every EXE word the build changes: address -> (original, new)."""
    words = dict(CODE)
    high, low = divmod(STRINGS + 0x8000, 0x10000)
    low = (low - 0x8000) & 0xFFFF
    for reg, addresses in STRING_BASES.items():
        for address in addresses:
            words[address - 4] = (0x3C00801D | reg << 16, 0x3C000000 | reg << 16 | high)
            addiu = 0x24000000 | reg << 21 | reg << 16
            words[address] = (addiu | 0x6EF0, addiu | low)
    for address, old in STRING_SHIFTS.items():
        words[address] = (old, old + (1 << 6) if old & 63 == 0 else old - (1 << 6))
    words.update((HEAP_INIT + 4 * i, pair) for i, pair in enumerate(zip(HEAP_OLD, HEAP_NEW)))
    return words


def patch_code(exe):
    out = bytearray(exe)
    for address, (old, new) in code_words().items():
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


def default_name_bytes(en):
    """Opcode 02:19 adds +1 to each non-NUL byte when copying into a string register (0-based SC14)."""
    raw = name_bytes(en)
    if len(raw) > 20 or 0 in raw[:-1] or raw[-1] != 0:
        raise ValueError(f"default unit name {en!r} does not fit 02:19 encoding")
    return bytes(b - 1 for b in raw[:-1]) + b"\x00"


def script_index():
    """Tables and opponent names by disc path, and every other entry by id."""
    tables, names, entries = defaultdict(list), defaultdict(list), {}
    for doc in script_docs():
        for table in doc["tables"]:
            tables[table["file"]].append(table)
        for e in doc["entries"]:
            if e["id"].startswith("RANK"):
                names[e["file"]].append(e)
            else:
                entries[e["id"]] = e
    return tables, names, entries


def changed_runs(old, new):
    """(offset, length) of each run of differing bytes."""
    if len(old) != len(new):
        raise ValueError("a graphics pack changed size")
    out, start = [], None
    for i, (a, b) in enumerate(zip(old, new)):
        if a != b and start is None:
            start = i
        elif a == b and start is not None:
            out.append((start, i - start))
            start = None
    return out + ([(start, len(old) - start)] if start is not None else [])


class Plan:
    """files: path -> new bytes. writes: path -> (offset, original bytes, new bytes, writer), as romdiff takes them.
    Original bytes past the end of a file count as 0xFF."""

    def __init__(self, read):
        self.read, self.files, self.spans, self.translated = read, {}, defaultdict(list), 0

    def data(self, path):
        return self.files[path] if path in self.files else self.read(path)

    @property
    def writes(self):
        out = {}
        for path, spans in self.spans.items():
            old, new = self.read(path), self.files[path]
            size = max(len(old), len(new))
            old, new = old.ljust(size, b"\xff"), new.ljust(size, b"\xff")
            out[path] = [(off, old[off:off + n], new[off:off + n], writer) for off, n, writer in spans]
        return out


def plan(read):
    """Every changed file of the English build. read(path) returns the original bytes of a disc file."""
    tables, names, entries = script_index()
    out = Plan(read)

    sc06 = "DAT/SC06.DAT"
    out.spans[sc06] += [(off, n, "name entry") for off, n in name_entry.spans(read(sc06))]
    out.files[sc06] = name_entry.patch_script(read(sc06))

    for path, file_tables in tables.items():
        stem = Path(path).stem
        data = bytearray(out.data(path))
        records = {}
        for t in file_tables:
            start = t["start"]
            if "lookup" in t:
                if t["lookup"]["jp"] == _SC14_CHARS:
                    size = struct.unpack_from("<H", data, start + 2 * t["count"])[0]
                    data[start:start + size] = patch_names(data[start:start + size])
                continue
            for i in range(t["count"]):
                key = f"{stem}:t{t['index']}:s{i}"
                if entries[key]["en"]:
                    records[key] = textfmt.encode(entries[key], entries[key]["en"])
                    out.translated += 1
                else:
                    a, b = struct.unpack_from("<HH", data, start + 2 * i)
                    records[key] = keep_spaces(data[start + a:start + b])
        new = marker.rebuild(bytes(data), file_tables, records)
        out.files[path] = new
        size, first = len(read(path)), file_tables[0]["start"]
        if not stem.startswith("ANM"):
            region = (first, max(size, len(new)) - first)
        elif len(new) > size:  # the table moved to the end
            region = (size, len(new) - size)
        else:
            length = struct.unpack_from("<H", new, first + 2 * file_tables[0]["count"])[0]
            region = (first, length)
        out.spans[path] += [(ref["ptr"], 2, "table pointer") for t in file_tables for ref in t["refs"]]
        out.spans[path].append((*region, "string tables"))

        # Relocate 02:19 default unit names (0-based SC14) to EOF for all 150 ANM*.DAT and SC16 starter units.
        if stem.startswith("ANM"):
            unit_idx = int(stem[3:])
            en_name = entries[f"SC12:t1:s{unit_idx}"]["en"]
            raw_def = default_name_bytes(en_name)
            buf = bytearray(out.files[path])
            if buf[ANM_DEFAULT_OP:ANM_DEFAULT_OP + 5] != bytes((2, 0x19, 0x15)) + struct.pack("<H", ANM_DEFAULT_PTR):
                raise ValueError(f"{path}: unexpected 02:19 default name opcode at {ANM_DEFAULT_OP:#x}")
            pos = len(buf)
            if pos >= 0x8000:
                raise ValueError(f"{path}: 02:19 target {pos:#x} exceeds signed 16-bit offset")
            struct.pack_into("<H", buf, ANM_DEFAULT_OP + 3, pos)
            buf.extend(raw_def)
            out.files[path] = bytes(buf)
            out.spans[path].append((ANM_DEFAULT_OP + 3, 2, "default unit name pointer"))
            out.spans[path].append((pos, len(raw_def), "default unit name"))
        elif path == "DAT/SC16.DAT":
            buf = bytearray(out.files[path])
            tail_start = len(buf)
            for op_off, orig_ptr, unit_id in SC16_STARTERS:
                if buf[op_off:op_off + 5] != bytes((2, 0x19, 0)) + struct.pack("<H", orig_ptr):
                    raise ValueError(f"{path}: unexpected 02:19 starter opcode at {op_off:#x}")
                pos = len(buf)
                if pos >= 0x8000:
                    raise ValueError(f"{path}: 02:19 target {pos:#x} exceeds signed 16-bit offset")
                raw_def = default_name_bytes(entries[unit_id]["en"])
                struct.pack_into("<H", buf, op_off + 3, pos)
                buf.extend(raw_def)
                out.spans[path].append((op_off + 3, 2, "starter unit name pointer"))
            out.files[path] = bytes(buf)
            out.spans[path].append((tail_start, len(buf) - tail_start, "starter unit names"))

    for path, rows in names.items():
        data = bytearray(out.data(path))
        for e in rows:
            if not e["en"]:
                continue
            raw = name_bytes(e["en"])
            if len(raw) > e["size"]:
                raise ValueError(f"{e['id']}: name exceeds its slot")
            data[e["offset"]:e["offset"] + len(raw)] = raw
            out.spans[path].append((e["offset"], len(raw), e["id"]))
            out.translated += 1
        out.files[path] = bytes(data)

    sc11 = "DAT/SC11.DAT"
    out.files[sc11] = patch_sc11_layout(out.data(sc11))
    out.spans[sc11] += [(off, 2, "record card layout") for off, _, _ in SC11_LAYOUT]

    for stem, packets in PACKETS.items():
        path = f"DAT/{stem}.DAT"
        out.files[path] = expand_packets(stem, out.data(path))
        for off, _, _ in packets:
            if stem in ("SC03", "SC11", "SC12", "SC17", "SC19"):
                out.spans[path].append((off + 1, 4, "packet counts"))
            else:
                out.spans[path].append((off + 3, 2, "packet count"))

    for path, patch, writer in (("BIN/B01.NXT", vwf.install, "font"), ("BIN/B00.NXT", name_entry.patch_keys, "keys")):
        out.files[path] = patch(read(path))
        out.spans[path] += [(off, n, writer) for off, n in changed_runs(read(path), out.files[path])]

    out.files[build.EXE] = patch_code(read(build.EXE))
    out.spans[build.EXE] += [(a - build.BASE, 4, "code") for a in code_words()]
    return out


def insert(tree):
    out = plan(lambda path: (tree / path).read_bytes())
    for path, data in out.files.items():
        (tree / path).write_bytes(data)
    tables, names, _ = script_index()
    print(f"Inserted {out.translated} English strings into {len(tables)} scripts and {len(names)} opponent packs")
