"""Build a cold-boot width test. --check also runs the marker tour and boxes.py."""
import argparse
import json
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import build
import check_rom
import vwf
from extract import pack_table
from jp import encode_name
from windows import ROOT, assignments, boxes, group, is_data

QA = ROOT / "work/qa/marker"
IMAGE = ROOT / "build/marker/pandora_en.cue"
PY = [sys.executable, "-X", "utf8"]
BREAK = "\\n"
TORTURE = "".join(map(chr, range(32, 127))) + "  End"
SAMPLES = {
    "SC00:t0:s1", "ANM000:t0:s0", "SC17:t3:s0", "SC20:t0:s0", "TRA00:t0:s0", "TRA00:t0:s1",
    "SC29:t0:s1", "SC29:t0:s34",
}
SMALL = {"page", "result_suffix", "record_suffix", "sector", "cursor"}
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# VM 05, textured packet arrays. The per-string sprite pool alone is insufficient:
# the game flattens all visible strings into double-buffered FT4s every frame.
PACKETS = {
    "SC00": [(0x13df, 100, 320)],
    "SC01": [(0x10, 150, 320), (0xab, 150, 320)],
    "SC03": [(0x3943, 250, 480)],
    "SC04": [(0x1045, 250, 400)],
    "SC10": [(0xac4, 100, 320)],
    "SC11": [(0x6e6, 200, 512)],
    "SC12": [(0x2a27, 200, 480)],
    "SC16": [(0xd95, 180, 320)],
    "SC17": [(0x1150, 250, 1024)],
    "SC18": [(0x854, 180, 480)],
    "SC19": [(0x79e, 250, 640)],
    **{f"SC{i}": [(0x321, 450, 800)] for i in range(21, 25)},
    "SC29": [(0xf0c, 100, 320)],
}


def expand_packets(stem, data):
    out = bytearray(data)
    for offset, before, after in PACKETS[stem]:
        if out[offset] != 5 or struct.unpack_from("<H", out, offset+3)[0] != before:
            raise ValueError(f"{stem}: unexpected VM 05 at {offset:#x}")
        struct.pack_into("<H", out, offset+3, after)
        if stem in ("SC11", "SC17", "SC19"):
            struct.pack_into("<H", out, offset+1, after)
    return bytes(out)


def fill(prefix, width):
    """Reach the measured advance exactly, with an inked final glyph."""
    for c in " The quick brown fox jumps over the lazy dog. 0123456789":
        if vwf.pixels(prefix + c) > width - 2:
            break
        prefix += c
    n = width - vwf.pixels(prefix)
    if n < 0 or n == 1:
        raise ValueError((prefix, n))
    return prefix + "l" * (n % 2) + "i" * ((n - 3 * (n % 2)) // 2)


def marker(e, index, name, width, rows):
    key = e["id"]
    i = int(key.split(":s")[-1]) if ":s" in key else 0
    if name.startswith("eve_"):
        # One-byte names go through the game's SC14 lookup and 16-byte VM register.
        return f"D{index:03X}abcdefgh" if name == "eve_dock" else f"U{index:03X}abcdefghijkl"
    if name in SMALL:
        c = DIGITS[i % 36]
        return fill(c, width)
    tag = f"[{index:03X}]"
    if name == "shop":
        # 150 names precede three more tables with 16-bit addresses.
        return fill(tag + "W" * ((width - vwf.pixels(tag) - 2) // 8), width)
    if name == "training" and key == "TRA00:t0:s0":
        lines = [fill(tag, width)] + [TORTURE[a:a+40] for a in range(0, len(TORTURE), 40)]
        return "\n".join(lines + [tag] * (rows-5) + [fill(tag, width)])
    if name == "diagnostic":
        # More than 24 sprites, including blanks, to exercise the former pool boundary.
        return fill(tag + " illi illi illi illi illi ", width)
    if name == "command":
        # Preserve an unobstructed band for the separate value sprites.
        return fill(" " * 36 + tag, width) + ("\n" + fill(tag, width) if key == "SC07:t0:s0" else "")
    if key in SAMPLES:
        return "\n".join([fill(tag, width)] + [tag] * (rows-2) + [fill(tag, width)])
    return fill(tag, width)


def rebuild(data, tables, records):
    """Rewrite EOF tables. Embedded ANM tables can grow without moving the code after them."""
    out = bytearray(data[:tables[0]["start"]])
    for t in tables:
        start = t["start"]
        size = struct.unpack_from("<H", data, start + t["count"]*2)[0]
        raw = data[start:start+size]
        if "lookup" not in t:
            stem = Path(t["file"]).stem
            raw = pack_table([records[f"{stem}:t{t['index']}:s{i}"] for i in range(t["count"])])
            if stem.startswith("ANM"):
                out = bytearray(data)
                if len(raw) <= size:
                    out[start:start+len(raw)] = raw
                    return bytes(out)
        offset = len(out)
        for ref in t["refs"]:
            ptr = ref["ptr"]
            if struct.unpack_from("<H", data, ptr)[0] != start:
                raise ValueError(f"wrong source for {t['file']}:{ptr}")
            struct.pack_into("<H", out, ptr, offset)
        out.extend(raw)
    return bytes(out)


def insert(tree):
    limits = boxes()
    files = defaultdict(list)
    names = defaultdict(list)
    records = {}
    lines = ["id\tgroup\tjp\ten"]
    extra = []
    skipped = []
    for source in sorted((ROOT / "script").glob("*.json")):
        doc = json.loads(source.read_text(encoding="utf8"))
        for t in doc["tables"]:
            files[t["file"]].append(t)
        for e in doc["entries"]:
            key = e["id"]
            name = group(key)
            if is_data(e):
                skipped.append(key)
                continue
            width, rows, _ = limits[name]
            text = marker(e, len(lines), name, width, rows)
            for alias, variant in assignments(e):
                line = "\t".join((alias, variant, e["jp"], text.replace("\n", BREAK)))
                (lines if alias == key else extra).append(line)
            if name.startswith("eve_"):
                raw = encode_name({"jp": text, "aliases": []})
                if any(12 * (len(raw)-1) > limits[g][0] for _, g in assignments(e)):
                    raise ValueError(f"{key} exceeds name window")
                names[e["file"]].append((e["offset"], raw))
                continue
            h = e["runs"][0][2]
            records[key] = vwf.record(text, h, e["runs"][0][3] or 16)
            count = len(text) - text.count("\n")
            if count > (40 if key.startswith("SC13") else 300):
                raise ValueError(f"{key} exceeds sprite pool ({count})")
            if max(map(vwf.pixels, text.split("\n"))) > width or text.count("\n") >= rows:
                raise ValueError(f"{key} exceeds {name}")
    for path, tables in files.items():
        target = tree / path
        data = target.read_bytes()
        for t in tables:
            if "lookup" in t:
                continue
            for i in range(t["count"]):
                key = f"{target.stem}:t{t['index']}:s{i}"
                if key in skipped:
                    a, b = struct.unpack_from("<HH", data, t["start"] + 2*i)
                    records[key] = data[t["start"]+a:t["start"]+b]
        target.write_bytes(rebuild(data, tables, records))
    for stem in PACKETS:
        target = tree / "DAT" / (stem + ".DAT")
        target.write_bytes(expand_packets(stem, target.read_bytes()))
    for path, fields in names.items():
        target = tree / path
        data = bytearray(target.read_bytes())
        for off, raw in fields:
            data[off:off+len(raw)] = raw
        target.write_bytes(data)
    font = tree / "BIN/B01.NXT"
    font.write_bytes(vwf.install(font.read_bytes()))
    exe = tree / build.EXE
    code = bytearray(exe.read_bytes())
    pc = 0x80159D70 - build.BASE
    if struct.unpack_from("<I", code, pc)[0] != 0x34040360:
        raise ValueError("unexpected Pool 3 allocation")
    struct.pack_into("<H", code, pc, 40*36)
    exe.write_bytes(code)
    QA.mkdir(exist_ok=True, parents=True)
    if (len(lines)-1, len(skipped), len(extra)) != (1953, 292, 87):
        raise ValueError("unexpected marker coverage")
    (QA / "text.tsv").write_text("\n".join(lines + extra) + "\n", encoding="utf8")
    (QA / "data.txt").write_text("\n".join(skipped) + "\n", encoding="utf8")
    print(f"{len(lines)-1} markers, {len(skipped)} spacers/symbols retained, {len(files)} scripts, {len(names)} opponent packs")


def disc():
    check_rom.check()
    build.WORK.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=build.WORK) as temp:
        stage = Path(temp)
        build.unpack(stage)
        insert(stage / "tree")
        image = build.pack(stage)
        layout = build.disc_files(image)
        with image.open("rb") as stream:
            for p in (stage / "tree").rglob("*"):
                key = p.relative_to(stage / "tree").as_posix()
                if key in layout and (key.endswith(".DAT") or key == "BIN/B01.NXT"):
                    if build.read_data(stream, *layout[key]) != p.read_bytes():
                        raise ValueError(f"wrong disc contents for {key}")
        IMAGE.parent.mkdir(exist_ok=True, parents=True)
        image.replace(IMAGE.with_suffix(".bin"))
        image.with_suffix(".cue").replace(IMAGE)
    print("Built", IMAGE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    disc()
    if args.check:
        subprocess.run(PY + ["tools/skill.py", "emu.py", IMAGE, "--out", QA / "smoke",
                             "--route", "tools/routes/boot.txt", "--smoke"], check=True)
        subprocess.run(PY + ["tools/debug/marker_tour.py"], check=True)
        subprocess.run(PY + ["tools/marker_pixels.py"], check=True)
        subprocess.run(PY + ["tools/skill.py", "boxes.py", QA / "text.tsv", "docs/boxes.tsv"], check=True)


if __name__ == "__main__":
    main()
