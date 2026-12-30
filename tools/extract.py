"""Dump or verify script JSON against the original PS1 Track 01, independent of work/tree."""

import argparse
import json
import re
import struct
from collections import Counter, defaultdict
from pathlib import Path

import check_rom
from build import ROOT, TRACK1, disc_files, read_data
from debug.save import _SC14_CHARS
from debug.strview import parse_string_tables
from jp import decode_name, decode_record, encode_name, encode_record

SCRIPT = ROOT / "script"
OP_FIELDS = {0: 8, 4: 9, 5: 12, 14: 9, 23: 12}
UNUSED = {("SC03", 2), ("SC10", 2), ("SC12", 2), ("SC16", 1), ("SC16", 2), ("SC19", 1)}
# Scan independently of the parser, including outside the known text files.
SPRITE = re.compile(rb"\x00..(?:\x0c\x0c[\x0e\x0f]|[\x04\x08]\x08\x0e|\x0c\x10\x0e)[\x00\x10-\x16]\x00", re.S)
# RANK03 program padding and stale bytes after a one-letter program name (docs/re/extraction.md).
RESIDUE = {
    "EVE/RANK03/EVE10.DAT": set(range(13524, 13588, 8)),
    "EVE/RANK03/EVE14.DAT": {19865, 26073},
    "EVE/RANK03/EVE16.DAT": {13661},
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def references(data, tables):
    """Find unaligned table operands in the bytecode preceding the tables."""
    targets = {start: [] for start, _ in tables}
    used = set()
    for match in re.finditer(rb"(?=\x02([\x00\x04\x05\x0e\x17]))", data[:tables[0][0]]):
        op = match[1][0]
        ptr = match.start() + OP_FIELDS[op]
        if ptr + 4 > tables[0][0]:
            continue  # An opcode-shaped operand cannot extend into the first table.
        target = struct.unpack_from("<H", data, ptr)[0]
        # SC08's 02:17 contains 02:0e in its operands, matching the same field.
        if target in targets and ptr not in used:
            used.add(ptr)
            ref = {"op": f"02:{op:02x}", "ptr": ptr}
            if op == 0:
                ref["pool"] = 2 if data[ptr + 3] else 3
            targets[target].append(ref)
    return targets


def pack_table(records):
    cursor = 2 * (len(records) + 1)
    offsets = [cursor]
    for raw in records:
        cursor += len(raw)
        offsets.append(cursor)
    return struct.pack(f"<{len(offsets)}H", *offsets) + b"".join(records)


def entry(key, decoded, lang, box, limit=0):
    return {"id": key, **decoded, lang: "", "box": box, "max": limit, "status": "source", "notes": ""}


def extract_tables(doc, path, data, lang, counts):
    stem = Path(path).stem
    unit = stem.startswith("ANM")
    tables = parse_string_tables(data)
    if not tables:
        require(stem in {"SC01", "SC02", "SC05"}, f"{path}: no tables")
        return set()
    targets = references(data, tables)
    found = set()
    cursor = tables[0][0]
    for index, (start, records) in enumerate(tables):
        require(cursor == start, f"{path}: table gap at {cursor:#x}")
        refs = targets[start]
        require(bool(refs) == ((stem, index) not in UNUSED), f"{path}: unexpected references at {start:#x}")
        lookup = not refs or any(ref["op"] != "02:00" for ref in refs)
        require(not lookup or len(records) == 1, f"{path}: ambiguous font table")
        if unit:
            require(refs == [{"op": "02:00", "ptr": 0x185, "pool": 2}], f"{path}: ANM pointer")
        table = {"file": path, "index": index, "start": start, "refs": refs, "count": len(records)}
        doc["tables"].append(table)
        cursor += 2 * (len(records) + 1)
        encoded = []
        for i, raw in enumerate(records):
            key = f"{stem}:t{index}:s{i}"
            decoded = decode_record(raw)
            packed = encode_record(decoded)
            require(raw == packed, f"{key}: record roundtrip")
            if stem == "SC14" and index == 1:
                require(decoded["jp"] == _SC14_CHARS, "SC14 name alphabet mismatch")
            if lookup:
                table["lookup"] = {"status": "data", **decoded}
                counts["fonts"] += 1
            else:
                row = entry(key, decoded, lang, "unit_info" if unit else f"{stem}:t{index}")
                row.update(ptr=start + 2 * i, offset=cursor)
                doc["entries"].append(row)
            encoded.append(packed)
            pos = 1
            while pos < len(raw) - 1:
                if raw[pos] == 0:
                    found.add(cursor + pos)
                    pos += 8
                else:
                    pos += 1
            cursor += len(raw)
        block = pack_table(encoded)
        require(data[start:cursor] == block, f"{path}: offset table or sentinel mismatch at {start:#x}")
        for ref in refs:
            ptr = ref["ptr"]
            require(data[ptr:ptr + 2] == struct.pack("<H", start), f"{path}: bad pointer at {ptr:#x}")
        counts["refs"] += len(refs)
        counts["tables"] += 1
        counts["records"] += len(records)
        counts["table_bytes"] += len(block)
    if unit:
        require(len(tables) == 1 and data[cursor] == 0x1C, f"{path}: unexpected ANM continuation")
    else:
        require(cursor == len(data), f"{path}: trailing bytes")
    return found


def extract_names(doc, path, data, lang, counts, names):
    rank, stem = Path(path).parent.name, Path(path).stem
    base = struct.unpack_from("<I", data)[0]
    offsets = list(struct.unpack_from(f"<{base // 4}I", data)) + [len(data)]
    require(base % 4 == 0 and offsets[1] - base in (1216, 1236), f"{path}: dock size")
    for a, b in zip(offsets[1:], offsets[2:]):
        program = data[a:a + 8].split(b"\0")[0]
        require(b - a == 6208 and len(program) < 8 and all(32 <= c <= 126 or c == 254 for c in program),
                f"{path}: unexpected logic program at {a:#x}")
        counts["programs"] += 1
    slots = [("dock", base + 2)] + [(f"unit{i}", base + 0x2B0 + 20 * i) for i in range(20)]
    for label, offset in slots:
        slot = data[offset:offset + 20]
        decoded = decode_name(slot)
        encoded = encode_name(decoded)
        # After the first NUL everything belongs to the original slot, including stale bytes.
        require(encoded + slot[len(encoded):] == slot, f"{path}: name roundtrip at {offset:#x}")
        if not decoded["jp"]:
            require(label != "dock", f"{path}: missing dock")
            counts["empty"] += 1
            continue
        if len(encoded) >= 4:
            names.add(encoded)
        kind = "dock" if label == "dock" else "unit"
        row = entry(f"{rank}:{stem}:{label}", decoded, lang, f"eve_{kind}", 19)
        row.update(file=path, offset=offset, size=20)
        doc["entries"].append(row)
        counts[kind] += 1
    return {offset for _, offset in slots}


EXPECTED = Counter(scripts=36, units=150, opponents=87, tables=264, refs=561, records=1969,
                   table_bytes=486561, fonts=33, sprites=59319, dock=87, unit=222, empty=1518, programs=270)


def extract(lang):
    check_rom.check()
    docs = defaultdict(lambda: {"tables": [], "entries": []})
    counts = Counter()
    names = set()
    files = {}
    name_slots = {}
    with TRACK1.open("rb") as stream:
        for path, extent in sorted(disc_files(TRACK1).items()):
            if path.endswith((".STR", ".DA")):
                continue
            data = bytes(read_data(stream, *extent))
            files[path] = data
            found = set()
            if path.startswith("EVE/RANK") and path.endswith(".DAT"):
                counts["opponents"] += 1
                name_slots[path] = extract_names(docs[Path(path).parent.name], path, data, lang, counts, names)
            elif path.startswith(("DAT/SC", "TRA/TRA")) and path.endswith(".DAT"):
                counts["scripts"] += 1
                found = extract_tables(docs[Path(path).stem], path, data, lang, counts)
            elif path.startswith("MDL/U") and path.endswith(".DAT"):
                counts["units"] += 1
                found = extract_tables(docs[Path(path).parent.name], path, data, lang, counts)
            scanned = {m.start() for m in SPRITE.finditer(data)}
            diff = scanned ^ (found | RESIDUE.get(path, set()))
            require(not diff, f"{path}: unexplained sprite offsets {sorted(diff)[:8]}")
            counts["sprites"] += len(found)
    require(counts == EXPECTED, f"coverage: missing {EXPECTED - counts}, extra {counts - EXPECTED}")
    pattern = re.compile(b"|".join(map(re.escape, sorted(names))))
    for path, data in files.items():
        for hit in pattern.finditer(data):
            require(hit.start() in name_slots.get(path, ()), f"{path}: possible duplicate EVE name at {hit.start():#x}")
    return {name: doc for name, doc in docs.items() if doc["tables"] or doc["entries"]}


def verify(doc, actual, name, lang):
    require(doc["tables"] == actual["tables"], f"{name}: table metadata or font changed")
    require(len(doc["entries"]) == len(actual["entries"]), f"{name}: missing or extra entries")
    for original, row in zip(doc["entries"], actual["entries"]):
        for field, value in original.items():
            if field not in {lang, "box", "max", "status", "notes"}:
                require(row[field] == value, f"{original['id']}: {field} differs from original")
        require(isinstance(row[lang], str), f"{original['id']}: invalid {lang} field")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="verify checked-in source and coverage")
    mode.add_argument("--dump", action="store_true", help="create missing JSON files only")
    parser.add_argument("--lang", default="en", help="translation field (default en)")
    args = parser.parse_args()
    require(re.fullmatch("[a-z]{2}", args.lang) and args.lang not in {"id", "jp"}, "invalid language field")
    docs = extract(args.lang)
    if args.dump:
        SCRIPT.mkdir(exist_ok=True)
    ids = set()
    for name, doc in docs.items():
        path = SCRIPT / f"{name}.json"
        if args.dump and not path.exists():
            with path.open("x", encoding="utf8", newline="\n") as f:
                json.dump(doc, f, ensure_ascii=False, indent=1)
                f.write("\n")
        verify(doc, json.loads(path.read_text(encoding="utf8")), name, args.lang)
        for row in doc["entries"]:
            require(row["id"] not in ids, f"duplicate ID {row['id']}")
            ids.add(row["id"])
    for path in SCRIPT.rglob("*.json"):
        if path != SCRIPT / path.name or path.stem not in docs:
            extra = json.loads(path.read_text(encoding="utf8"))
            require(isinstance(extra, dict) and "entries" not in extra, f"unexpected script {path}")
    print(f"Roundtrip OK: {len(docs)} files, {len(ids)} text IDs, 33 font records. "
          "264 tables (486561 bytes), 561 references, 59319 sprites, 1827 name slots.")


if __name__ == "__main__":
    main()
