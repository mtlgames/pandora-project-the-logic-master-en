"""Read a built disc back and compare it with the original.

- Every changed byte of every file is one of the writes insert.plan() records, with the recorded original and new
  bytes (tools/romdiff.py), or a field of the CD table that this file derives from both ISO directories itself.
- Each engine patch is present, byte for byte, as tools/required.py spells it out.
- Every record is reachable through its script's own pointers and uses only control codes 00-03.
- No text record or opponent name draws a Japanese character.
- The movie's sectors and the audio tracks are unchanged, and docs/polish.md is ticked.

    python -X utf8 tools/verify.py [image.bin]     (default build/pandora_en.bin; build.py --check runs it)
"""
import re
import struct
import sys
from functools import cache
from pathlib import Path

import build
import insert
import name_entry
import romdiff
import textfmt
import vwf
from debug.save import _SC14_CHARS
from jp import NAMES, cells
from required import REQUIRED
from windows import is_data

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ROOT / "build/pandora_en.bin"
# Kana, kanji, Japanese punctuation and halfwidth kana. The ideographic space (3000) is a blank.
JAPANESE = re.compile("[\u3001-\u30ff\u3400-\u9fff\uf900-\ufaff\uff61-\uff9f]")
CD_ENTRIES = 927


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_files(image, listing):
    with image.open("rb") as stream:
        return {path: bytes(build.read_data(stream, *extent)) for path, extent in listing.items()
                if not path.endswith((".STR", ".DA"))}


def cd_writes(exe, original, rebuilt):
    """The CD table records the built EXE must hold, derived from the clean EXE and both directories, as writes."""
    paths = {build.msf(lba): path for path, (lba, _) in original.items()}
    writes, seen = [], set()
    for off in build.TABLE:
        mode, name, size = struct.unpack_from("<III", exe, off)
        if mode != 3:
            continue
        path = paths.get(exe[off + 12:off + 15])
        require(path is not None, f"CD table: no original file at record {off:#x}")
        lba, length = rebuilt[path]
        if path != build.MOVIE:  # the movie's record holds its frame count
            size = (length + build.BLOCK - 1) // build.BLOCK * build.BLOCK
        want = struct.pack("<III", mode, name, size) + build.msf(lba) + exe[off + 15:off + 16]
        writes.append((off, exe[off:off + 16], want, f"CD record of {path}"))
        seen.add(path)
    require(len(writes) == CD_ENTRIES and len(seen) == CD_ENTRIES and build.MOVIE in seen,
            f"CD table: {len(writes)} records for {len(seen)} files, expected {CD_ENTRIES}")
    return writes


def merge_writes(code, table):
    """No code write may fall in the CD table."""
    for off, old, _, writer in code:
        require(off + len(old) <= build.TABLE.start or off >= build.TABLE.stop, f"{writer} at {off:#x} is in the CD table")
    return code + table


def audit(path, old, new, plan, writes):
    """Nothing but the writes, and every write made."""
    want = len(plan.files.get(path, old))
    require(len(new) == want, f"{path}: {len(new)} bytes, expected {want}")
    size = max(len(old), len(new))
    errors, _ = romdiff.check(old.ljust(size, b"\xff"), new.ljust(size, b"\xff"), [], writes)
    require(not errors, f"{path}: " + "; ".join(errors[:4]))


def check_required(built):
    for path, patches in REQUIRED.items():
        for off, want in patches.items():
            got = built[path][off:off + len(want) // 2].hex()
            require(got == want, f"{path}: required patch at {off:#x} is {got}, expected {want}")
    exe = built[build.EXE]
    for off in range(0x800, len(exe) - 4, 4):
        lui, addiu = struct.unpack_from("<II", exe, off)
        require(not (lui >> 26 == 15 and lui & 0xFFFF == 0x801D and addiu >> 26 == 9 and addiu & 0xFFFF == 0x6EF0),
                f"{build.EXE}: the old string registers are still addressed at file offset {off:#x}")


@cache
def japanese_cells():
    """(u, v, w, h, page) of every original cell that holds a Japanese character."""
    return {(u, v, w, h, page): c for w, h in ((12, 12), (8, 8), (4, 8), (12, 16))
            for u, v, page, c in cells(w, h) if JAPANESE.match(c)}


@cache
def english_cells():
    """Cells the build draws itself: the English font (installed over unused cells) and slices of its blank."""
    out = {tuple(vwf.glyph(c, 12, 0)[1:6]) for c in vwf.FONT}
    u, v = vwf.glyph(" ")[1:3]
    return out | {(u, v, w, 12, 14) for w in range(1, textfmt.BLANK)}


def check_cells(path, record):
    pos = 1
    while record[pos] != 3:
        if record[pos] == 0:
            key = tuple(record[pos + 1:pos + 6])
            if key not in english_cells() and key in japanese_cells():
                raise ValueError(f"{path}: a record draws the Japanese {japanese_cells()[key]!r}")
            pos += 8
        else:
            pos += 1


def check_name(path, slot):
    for code in slot[:slot.index(0)]:
        char = NAMES.dec[bytes([code])]
        char = insert.NAME_GLYPHS.get(char, char)
        require(not JAPANESE.match(char), f"{path}: a name draws the Japanese {char!r}")


def records(path, data, start, count):
    """Split a table into its records, checking offsets, control codes and glyph counts."""
    offsets = struct.unpack_from(f"<{count + 1}H", data, start)
    require(offsets[0] == 2 * (count + 1) and list(offsets) == sorted(offsets), f"{path}: bad table at {start:#x}")
    out = []
    for a, b in zip(offsets, offsets[1:]):
        raw = data[start + a:start + b]
        require(len(raw) == b - a, f"{path}: table at {start:#x} runs past the file")
        pos, glyphs = 1, 0
        while pos < len(raw) - 1:
            if raw[pos] == 0:
                require(raw[pos + 7] == 0, f"{path}: broken sprite record")
                glyphs += 1
                pos += 8
            else:
                require(raw[pos] in (1, 2), f"{path}: unknown control code {raw[pos]:#x}")
                pos += 1
        require(pos == len(raw) - 1 and raw[pos] == 3 and raw[0] == min(255, glyphs),
                f"{path}: record at {start + a:#x} has a bad end or glyph count")
        out.append(raw)
    return out


def check_script(path, old, new, tables, entries):
    """Returns the number of English records found through the script's own pointers."""
    stem = Path(path).stem
    found = 0
    for t in tables:
        if t["refs"]:
            starts = {struct.unpack_from("<H", new, ref["ptr"])[0] for ref in t["refs"]}
            require(len(starts) == 1, f"{path}: pointers to table {t['index']} disagree")
            start = starts.pop()
        else:  # an unreferenced font copy: it follows the table before it
            start = end
        got = records(path, new, start, t["count"])
        end = start + struct.unpack_from("<H", new, start + 2 * t["count"])[0]
        before = records(path, old, t["start"], t["count"])
        if "lookup" in t:
            a = t["start"]
            raw = old[a:a + struct.unpack_from("<H", old, a + 2 * t["count"])[0]]
            want = insert.patch_names(raw) if t["lookup"]["jp"] == _SC14_CHARS else raw
            require(t["lookup"]["jp"] != _SC14_CHARS or want != raw, f"{path}: name glyphs left as shipped")
            require(new[start:end] == want, f"{path}: font table {t['index']} differs")
            continue
        for i, record in enumerate(got):
            entry = entries[f"{stem}:t{t['index']}:s{i}"]
            if entry["en"]:
                require(record == textfmt.encode(entry, entry["en"]), f"{entry['id']}: wrong record on the disc")
                found += 1
            else:
                require(record == insert.keep_spaces(before[i]), f"{entry['id']}: untranslated record changed")
            if not is_data(entry):  # blanks and the unused index-zero sentinels are never drawn
                check_cells(entry["id"], record)
    if stem.startswith("ANM"):
        unit_idx = int(stem[3:])
        ptr = struct.unpack_from("<H", new, insert.ANM_DEFAULT_OP + 3)[0]
        want = insert.default_name_bytes(entries[f"SC12:t1:s{unit_idx}"]["en"])
        require(ptr < 0x8000 and new[ptr:ptr + len(want)] == want, f"{path}: wrong 02:19 default unit name")
        check_name(f"{path}:02:19", bytes(b + 1 for b in want[:-1]) + b"\x00")
    elif path == "DAT/SC16.DAT":
        tail = end
        for op_off, _, unit_id in insert.SC16_STARTERS:
            ptr = struct.unpack_from("<H", new, op_off + 3)[0]
            want = insert.default_name_bytes(entries[unit_id]["en"])
            require(ptr == tail and ptr < 0x8000 and new[ptr:ptr + len(want)] == want,
                    f"{path}: wrong 02:19 starter unit name for {unit_id}")
            check_name(f"{path}:02:19:{unit_id}", bytes(b + 1 for b in want[:-1]) + b"\x00")
            tail += len(want)
        require(tail == len(new), f"{path}: unexplained bytes after starter unit names")
    else:
        require(end == len(new), f"{path}: unexplained bytes after the last table")
    return found


def check_files(original, built, listing, built_listing, plan=None):
    """Every file but the movie and the audio entries. Returns the number of English strings found."""
    require(original.keys() == built.keys(), "the disc's file list changed")
    plan = plan or insert.plan(original.__getitem__)
    tables, names, entries = insert.script_index()
    check_required(built)
    for path in ("BIN/B01.NXT", "BIN/B00.NXT"):
        patch = vwf.install if path == "BIN/B01.NXT" else name_entry.patch_keys
        require(built[path] != original[path] and built[path] == patch(original[path]),
                f"{path}: not the original plus its graphics patch")
    writes = plan.writes
    found = 0
    for path, old in original.items():
        new = built[path]
        mine = writes.get(path, [])
        if path == build.EXE:
            mine = merge_writes(mine, cd_writes(old, listing, built_listing))
        audit(path, old, new, plan, mine)
        if path in tables:
            found += check_script(path, old, new, tables[path], entries)
        for e in names.get(path, []):
            slot = new[e["offset"]:e["offset"] + e["size"]]
            require(0 in slot, f"{e['id']}: unterminated name")
            check_name(e["id"], slot)
            if e["en"]:
                raw = insert.name_bytes(e["en"])
                require(slot[:len(raw)] == raw, f"{e['id']}: wrong name on the disc")
                found += 1
    want = sum(bool(e["en"]) for e in entries.values()) + sum(bool(e["en"]) for es in names.values() for e in es)
    require(found == want, f"{found} English strings on the disc, the script has {want}")
    return found


def check_movie(original, built, listing, built_listing):
    """Raw sectors, minus sync and address: the movie interleaves audio sectors that have no 2048-byte payload."""
    (lba, size), (new_lba, new_size) = listing[build.MOVIE], built_listing[build.MOVIE]
    require(size == new_size, f"{build.MOVIE}: size changed")
    original.seek(lba * build.RAW)
    built.seek(new_lba * build.RAW)
    for n in range((size + build.BLOCK - 1) // build.BLOCK):
        require(original.read(build.RAW)[16:] == built.read(build.RAW)[16:], f"{build.MOVIE}: sector {n} changed")


def check(image=IMAGE):
    listing, built_listing = build.disc_files(build.TRACK1), build.disc_files(image)
    require(listing.keys() == built_listing.keys(), "the disc's file list changed")
    original = read_files(build.TRACK1, listing)
    found = check_files(original, read_files(image, built_listing), listing, built_listing)
    with build.TRACK1.open("rb") as before, image.open("rb") as after:
        check_movie(before, after, listing, built_listing)

    audio = sorted(build.CUE.parent.glob("*.bin"))[1:]
    size = sum(p.stat().st_size for p in audio)
    with image.open("rb") as stream:
        stream.seek(-size, 2)
        for track in audio:
            require(stream.read(track.stat().st_size) == track.read_bytes(), f"{track.name}: audio changed")
    open_items = [line for line in (ROOT / "docs/polish.md").read_text(encoding="utf8").splitlines()
                  if line.startswith("- [ ]")]
    require(not open_items, f"docs/polish.md has {len(open_items)} unticked items")
    print(f"Verified: {found} English strings, {len(original)} files, the movie, {len(audio)} audio tracks, "
          "polish done")


if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else IMAGE)
