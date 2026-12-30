"""Read a built disc back and compare it with the original: no write outside the allowed ranges, only the four
text control codes, every English string reachable through its script's pointers, and docs/polish.md ticked.

    python -X utf8 tools/verify.py [image.bin]     (default build/pandora_en.bin; build.py --check runs it)
"""
import struct
import sys
from pathlib import Path

import build
import insert
import name_entry
import textfmt
import vwf
from debug.save import _SC14_CHARS

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ROOT / "build/pandora_en.bin"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_files(image):
    listing = build.disc_files(image)
    out = {}
    with image.open("rb") as stream:
        for path, extent in listing.items():
            if not path.endswith((".STR", ".DA")):
                out[path] = bytes(build.read_data(stream, *extent))
    return out


def outside(path, old, new, allowed):
    """Same size, and every changed byte lies in an allowed range."""
    require(len(old) == len(new), f"{path}: size changed from {len(old)} to {len(new)}")
    extra = [i for i in range(len(old)) if old[i] != new[i] and not any(a <= i < b for a, b in allowed)]
    require(not extra, f"{path}: {len(extra)} bytes written outside the allowed ranges, first at {extra[:1]}")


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
    first = tables[0]["start"]
    allowed = [(ref["ptr"], ref["ptr"] + 2) for t in tables for ref in t["refs"]]
    allowed += [(off + 1, off + 5) for off, _, _ in insert.PACKETS.get(stem, [])]
    if stem == "SC06":
        allowed += [(off, off + len(bytes.fromhex(b))) for off, _, b in name_entry.EDITS]
        allowed += [(start, start + 40) for start, _, _ in name_entry.TABS]
    if stem.startswith("ANM"):
        size = struct.unpack_from("<H", old, first + 2 * tables[0]["count"])[0]
        ref = tables[0]["refs"][0]["ptr"]
        start = struct.unpack_from("<H", new, ref)[0]
        if start == first:  # fits in place
            allowed.append((first, first + size))
            outside(path, old, new, allowed)
        else:
            require(start == len(old), f"{path}: moved table is not at the old end")
            outside(path, old, new[:len(old)], allowed)
    else:
        outside(path, old[:first], new[:first], allowed)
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
            require(new[start:end] == want, f"{path}: font table {t['index']} differs")
            continue
        for i, record in enumerate(got):
            entry = entries[f"{stem}:t{t['index']}:s{i}"]
            if entry["en"]:
                require(record == textfmt.encode(entry, entry["en"]), f"{entry['id']}: wrong record on the disc")
                found += 1
            else:
                require(record == insert.keep_spaces(before[i]), f"{entry['id']}: untranslated record changed")
    if not stem.startswith("ANM"):
        require(end == len(new), f"{path}: unexplained bytes after the last table")
    return found


def check(image=IMAGE):
    original, built = read_files(build.TRACK1), read_files(image)
    require(original.keys() == built.keys(), "the disc's file list changed")
    tables, entries, names = {}, {}, {}
    for doc in insert.script_docs():
        for t in doc["tables"]:
            tables.setdefault(t["file"], []).append(t)
        for e in doc["entries"]:
            if e["id"].startswith("RANK"):
                names.setdefault(e["file"], []).append(e)
            else:
                entries[e["id"]] = e
    found = 0
    for path, old in original.items():
        new = built[path]
        if path in tables:
            found += check_script(path, old, new, tables[path], entries)
        elif path in names:
            outside(path, old, new, [(e["offset"], e["offset"] + e["size"]) for e in names[path]])
            for e in names[path]:
                if e["en"]:
                    raw = insert.name_bytes(e["en"])
                    require(new[e["offset"]:e["offset"] + len(raw)] == raw, f"{e['id']}: wrong name on the disc")
                    found += 1
        elif path.startswith("DAT/") and Path(path).stem in insert.PACKETS:  # no text of its own
            require(new == insert.expand_packets(Path(path).stem, old), f"{path}: more than the packet counts changed")
        elif path == "BIN/B01.NXT":
            require(new == vwf.install(old), f"{path}: not the original plus the English font")
        elif path == "BIN/B00.NXT":
            require(new == name_entry.patch_keys(old), f"{path}: not the original plus the two keys")
        elif path == build.EXE:
            patched = insert.patch_code(old)
            outside(path, patched, new, [(build.TABLE.start, build.TABLE.stop)])
        else:
            require(new == old, f"{path}: changed, but the build has no reason to touch it")
    want = sum(bool(e["en"]) for e in entries.values()) + sum(bool(e["en"]) for es in names.values() for e in es)
    require(found == want, f"{found} English strings on the disc, the script has {want}")

    audio = sorted(build.CUE.parent.glob("*.bin"))[1:]
    size = sum(p.stat().st_size for p in audio)
    with image.open("rb") as stream:
        stream.seek(-size, 2)
        for track in audio:
            require(stream.read(track.stat().st_size) == track.read_bytes(), f"{track.name}: audio changed")
    open_items = [line for line in (ROOT / "docs/polish.md").read_text(encoding="utf8").splitlines()
                  if line.startswith("- [ ]")]
    require(not open_items, f"docs/polish.md has {len(open_items)} unticked items")
    print(f"Verified: {found} English strings, {len(original)} files, {len(audio)} audio tracks, polish done")


if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else IMAGE)
