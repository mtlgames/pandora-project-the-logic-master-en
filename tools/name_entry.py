"""Name entry without its two kana tabs (docs/decisions.md D10), as edits to SC06's bytecode and the key graphics.

The insertion build calls patch_script on DAT/SC06.DAT (before the string tables move) and patch_keys on
BIN/B00.NXT. All edits keep their size. `python -X utf8 tools/name_entry.py` builds a test disc with only these
changes in build/name_entry/ and shoots every tab into work/qa/name_entry/.

The tab menu is seven slots of register 0. The tabs move up by two, so the first five slots become A, a, 0, symbols
and OK, and the last two go. The shorter menu for logic names (A, 0, OK) has its own tables and stays.
"""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "work/qa/name_entry"
IMAGE = ROOT / "build/name_entry/pandora_en.cue"

EDITS = [  # offset in SC06.DAT, original, new
    (0x5B, "45 3f 06 00 41 00 00", "45 3f 04 00 41 00 00"),  # OK is slot 4 now: leave the menu
    (0x97, "a3 00 b2 00 c1 00 c6 00 d5 00 da 00", "c1 00 c6 00 d5 00 da 00 da 00 da 00"),  # slot -> keyboard
    (0x13C2, "40 2f 07 00", "40 2f 09 00"),  # slot -> help text
    (0x14C8, "45 3f 06 00 41 00 00", "45 3f 04 00 41 00 00"),  # the cursor stops at slot 4
    (0x1523, "3f 3d 0c 00 44 3e 01", "44 3e 2b 10 2f 15 00"),  # underline cursor x = reg[0x2b] (pixel width from 02:0e)
    (0x1591, "16 e9 15 00", "10 99 15 00"),  # don't draw slots 5 and 6
    (0x168E, "09 28 26 28 43 28 60 28 7d 28 9a 28 b7 28", "43 28 60 28 7d 28 9a 28 b7 28 b7 28 b7 28"),  # slot -> grid
]
# Slot sprites: offset, then the row of the tab in B00.NXT[16] (its texture v) before and after.
TABS = [(0x2588, 0xBC, 0x8C), (0x25A5, 0xAC, 0x9C), (0x25C2, 0x8C, 0xCC), (0x25DF, 0x9C, 0xDC), (0x25FC, 0xCC, 0xEC)]

SYMBOLS = 15  # B00.NXT entry with the symbol keys
INK, SHADOW, KEY = 1, 6, 5  # palette indices: a glyph pixel, the pixel below it, the key's face
# Keys of the third row, 16px apart: the Japanese comma and full stop become , and ' (codes of 、 and 。)
GLYPHS = {1: [(0, 51), (1, 51), (0, 52), (1, 52), (1, 53), (0, 54)],
          2: [(0, 45), (1, 45), (0, 46), (1, 46), (1, 47), (0, 48)]}


def spans(data):
    """(offset, length) of every write patch_script makes to the original SC06."""
    edits = [(off, len(bytes.fromhex(new))) for off, _, new in EDITS]
    return edits + [(data.index(0x59, start) + 1, 8) for start, _, _ in TABS]


def patch_script(data):
    data = bytearray(data)
    for off, old, new in EDITS:
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        if data[off:off + len(old)] != old or len(old) != len(new):
            raise ValueError(f"unexpected SC06 bytecode at {off:#x}")
        data[off:off + len(new)] = new
    for start, old, new in TABS:
        off = data.index(0x59, start) + 1  # opcode 59: the quad's four (u, v) corners
        corners = lambda v: bytes((0xCC, v, 0xFC, v, 0xCC, v + 16, 0xFC, v + 16))
        if data[off:off + 8] != corners(old):
            raise ValueError(f"unexpected tab sprite at {start:#x}")
        data[off:off + 8] = corners(new)
    return bytes(data)


def patch_keys(pack):
    pack = bytearray(pack)
    start = struct.unpack_from("<I", pack, 4 * SYMBOLS)[0]
    if struct.unpack_from("<IHH", pack, start) != (0, 44, 64):
        raise ValueError("unexpected symbol keys in B00.NXT")

    def put(x, y, color):
        off, shift = start + 8 + y * 88 + x // 2, 4 * (x & 1)
        pack[off] = pack[off] & ~(15 << shift) | color << shift

    for key, ink in GLYPHS.items():
        left = 8 + 16 * key
        for y in range(44, 56):
            for x in range(left + 3, left + 14):
                put(x, y, KEY)
        for color, below in ((SHADOW, 1), (INK, 0)):
            for x, y in ink:
                put(left + 7 + x, y + below, color)
    return bytes(pack)


def main():
    import build
    with tempfile.TemporaryDirectory(dir=build.WORK) as temp:
        stage = Path(temp)
        build.unpack(stage)
        for name, patch in (("DAT/SC06.DAT", patch_script), ("BIN/B00.NXT", patch_keys)):
            path = stage / "tree" / name
            path.write_bytes(patch(path.read_bytes()))
        image = build.pack(stage)
        IMAGE.parent.mkdir(exist_ok=True, parents=True)
        image.replace(IMAGE.with_suffix(".bin"))
        image.with_suffix(".cue").replace(IMAGE)
    # After the warp, a key or a shot every 60 frames: type "Ab0,'" through the four grids, then go past both ends.
    keys = ("@menu circle circle @upper cross down circle right circle @lower cross down circle circle @digits cross down "
            "circle down down right circle right circle @symbols cross down @ok down @end up up up up up @top").split()
    follow = " ".join(f"{120 + 60 * i}:{key}" for i, key in enumerate(keys))
    shots = [key[1:] for key in keys if key.startswith("@")]
    for shot in shots:
        (QA / f"{shot}.png").unlink(missing_ok=True)
    subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", IMAGE, "--out", QA,
                    "--script", "tools/debug/warp.lua", "--var", "SCENE='name_entry'", "--var", f"FOLLOW='{follow}'",
                    "--frames", str(2550 + 200 + 60 * len(keys))], cwd=ROOT, check=True)
    missing = [shot for shot in shots if not (QA / f"{shot}.png").exists()]
    print("missing shots:", missing or "none")
    return bool(missing)


if __name__ == "__main__":
    sys.exit(main())
