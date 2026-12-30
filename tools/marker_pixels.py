"""Prove the actual marker glyphs reached every window. Read-only pixel comparisons."""
from functools import cache
import sys

from build import TRACK1, disc_files, read_data
from jp import cells
from skill import SCRIPTS
from windows import ROOT, boxes
import vwf

sys.path.append(SCRIPTS)
from sheet import read_png

# Representative IDs, left edge and line pitch in the 368x240 framebuffer.
PROOFS = {
    "SC00:t0:s1": (58, 13), "ANM000:t0:s0": (59, 16),
    "RANK00:EVE00:dock": (102, 0), "RANK00:EVE00:unit0": (102, 0),
    "RANK01:EVE10:dock#2": (192, 0),
    "SC03:t0:s1": (98, 0), "SC03:t0:s7": (142, 0), "SC09:t0:s1": (142, 0),
    "SC08:t0:s0": (80, 0), "SC08:t1:s1": (208, 0),
    "SC07:t0:s0": (100, 16), "SC07:t5:s0": (184, 0), "SC07:t8:s0": (148, 0),
    "SC07:t8:s16": (202, 0), "SC07:t8:s20": (256, 0),
    "SC07:t8:s27": (216, 0), "SC07:t8:s33": (252, 0),
    "SC11:t0:s23": (156, 0), "SC11:t0:s2": (52, 0), "SC11:t0:s11": (304, 0),
    "SC12:t1:s0": (80, 0), "SC13:t0:s0": (92, 0), "SC13:t0:s4": (48, 0),
    "SC13:t1:s0": (12, 0), "SC15:t0:s0": (72, 0), "SC15:t0:s4": (292, 0),
    "SC17:t3:s0": (59, 16), "SC17:t21:s12": (102, 0), "SC17:t24:s0": (102, 0),
    "SC19:t3:s0": (102, 0), "SC18:t0:s0": (80, 0), "SC18:t1:s1": (80, 0),
    "SC20:t0:s0": (100, 14), "TRA00:t0:s0": (36, 14), "TRA00:t0:s1": (36, 14),
    "SC21:t0:s0": (200, 0), "SC29:t0:s0": (82, 0), "SC29:t0:s1": (96, 14),
    "SC29:t0:s34": (96, 14), "SC29:t0:s35": (216, 0),
}


@cache
def alphabet():
    with TRACK1.open("rb") as stream:
        font = read_data(stream, *disc_files(TRACK1)["BIN/B01.NXT"])[0x3230:0xb230]
    return {c: [sum(((font[(v+y)*128+x//2] >> (4*(x%2))) & 1) << y for y in range(12))
                for x in range(u, u+12)] for u, v, page, c in cells(12, 12) if page == 14 and c.isascii()}


def columns(s, native):
    if native:
        return [col for c in s for col in alphabet()[c]]
    return [col for c in s for col in vwf.FONT[c].ljust(vwf.width(c), b"\0")]


@cache
def pixels(path):
    w, h, bpp, rows = read_png(path)
    if (w, h) != (368, 240):
        raise ValueError(f"{path} has the wrong dimensions")
    return [[row[i:i+3] for i in range(0, len(row), bpp)] for row in rows]


def matches(image, cols, x, y, height):
    # All ink in a line shares a palette. Find its color from the first set bit.
    anchor = next(i for i, c in enumerate(cols) if c)
    color = image[y+(cols[anchor] & -cols[anchor]).bit_length()-1][x+anchor]
    if max(color) < 80 or x + len(cols) > 368:
        return False
    for dx in range(anchor, len(cols)):
        bits = cols[dx]
        for dy in range(height):
            if bool(bits & (1 << dy)) != (image[y+dy][x+dx] == color):
                return False
    return True


def check(tsv):
    limits = boxes()
    seen = set()
    proved = set()
    errors = []
    for line in tsv.read_text(encoding="utf8").splitlines()[1:]:
        key, name, _, en = line.split("\t")
        if key not in PROOFS:
            continue
        x, step = PROOFS[key]
        width, rows, path = limits[name]
        shot = pixels(ROOT / path)
        native = name.startswith("eve_")
        height = 12 if native else 8
        lines = [columns(s, native) for s in en.split("\\n")]
        if len(lines) != rows or len(lines[0]) != width:
            errors.append(f"{key}: marker does not reach the full width and row count")
        def locate(left):
            return next((y for y in range(241-height-step*(len(lines)-1))
                         if all(matches(shot, cols, left, y+step*i, height) for i, cols in enumerate(lines))), None)
        y = locate(x)
        if y is None:
            nearby = next((a for a in range(x-12, x+13) if locate(a) is not None), None)
            errors.append(f"{name} {key} missing at x={x} (nearby match at {nearby})")
        seen.add(name)
        proved.add(key)
    if proved != set(PROOFS) or seen != set(limits) or errors:
        raise ValueError(f"unproven groups {set(limits)-seen}\n" + "\n".join(errors))
    print(f"Pixel match for {len(PROOFS)} samples across {len(seen)} boxes including all printable ASCII")


if __name__ == "__main__":
    check(ROOT / "work/qa/marker/text.tsv")
