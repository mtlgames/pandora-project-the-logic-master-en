"""English markup: measure, wrap and encode. The insertion build and tools/batches.py share it.

`en` in script/*.json is ASCII plus the icons of the game's own 12px font. Two characters `\\n` break a line.
{16} to {22} switch the text color from there on (the CLUT numbers of `runs`); a line that has several colors in
the original carries them inline. In SC07 commands each `(   )` is a parameter box. The game draws the value at a
fixed place, so the encoder puts the brackets around that place instead of letting the text move them.

Spaces are opcode 01. The build changes its handler to a constant 4px advance (insert.py), so they cost neither a
sprite nor a GPU packet.
"""
import re
from functools import cache

import vwf
from jp import _SC14_CHARS, cells
from windows import assignments, boxes, group

COLOR = re.compile(r"\{(\d+)\}")
SLOT = "(   )"
MAX_SPRITES = 450  # Pool 2 after insert.py raises it from 300
MAX_DIAGNOSTIC = 40  # Pool 3
NAME_BYTES = 19  # 20-byte slot with its NUL
# The name alphabet has fullwidth punctuation only. 、 and 。 become , and ' in its glyph tables (insert.py) and on
# the keys of the name entry (name_entry.py).
NAME_CODES = {" ": "　", ".": "．", ",": "、", "'": "。"}
BLANK = 4


@cache
def icons():
    """Characters kept from the original font, 12px wide: button shapes, arrows, stars, hearts."""
    return {c: (u, v) for u, v, page, c in cells(12, 12)
            if page == 14 and c in "○×△□▲▼◀▶★♥"}


def char_width(c):
    return 12 if c in icons() else vwf.width(c)


def pixels(line):
    return sum(map(char_width, COLOR.sub("", line)))


def tagged(entry):
    """The original with its color changes inline, as translators and reviewers see it."""
    runs = entry.get("runs") or []
    if len({r[3] for r in runs}) < 2 or any(r[1:3] != [12, 12] for r in runs):
        return entry["jp"]
    text = entry["jp"].replace("\\n", "\n")
    stops = [r[0] for r in runs[1:]] + [len(text)]
    return "".join(f"{{{r[3]}}}{text[r[0]:stop]}" for r, stop in zip(runs, stops)).replace("\n", "\\n")


def limits(entry):
    """(width, rows) over every window that shows this row."""
    sizes = boxes()
    found = [sizes[name] for _, name in assignments(entry)]
    return (min(f[0] for f in found), min(f[1] for f in found)) if found else (0, 0)


def wrap(text, width):
    """Fill lines word by word. `\\n` in the text stays a break; colors continue across it."""
    out = []
    for paragraph in text.split("\\n"):
        line = None
        for word in paragraph.split(" "):
            trial = word if line is None else line + " " + word
            if line and line.strip() and pixels(trial) > width:
                out.append(line)
                line = word
            else:
                line = trial
        out.append(line)
    return "\\n".join(out)


def slots(entry):
    """Pixel x of each parameter box per line, read from the original fullwidth layout."""
    jp = COLOR.sub("", entry["jp"])
    return [[12 * m.start() for m in re.finditer(r"\(   \)", line)] for line in jp.split("\\n")]


def layout(entry, en):
    """Yield (x, char, color) per line, x being the pen position. Raises ValueError when boxes collide."""
    runs = entry.get("runs") or [[0, 12, 12, 16]]
    color = runs[0][3] or 16
    command = group(entry["id"]) == "command"
    boxes_at = slots(entry) if command else []
    for n, line in enumerate(en.split("\\n")):
        x, row = 0, []
        starts = iter(boxes_at[n] if n < len(boxes_at) else [])
        pos = 0
        while pos < len(line):
            if m := COLOR.match(line, pos):
                color, pos = int(m[1]), m.end()
                continue
            if command and line.startswith(SLOT, pos):
                start = next(starts, None)
                if start is None:
                    raise ValueError("more parameter boxes than the Japanese line")
                # The value covers start+12 to start+48. "(" and ")" hug it.
                if x > start + 12 - vwf.width("("):
                    raise ValueError(f"text runs into the parameter box at x{start} by "
                                     f"{x - start - 12 + vwf.width('(')}px")
                row += [(start + 12 - vwf.width("("), "(", color), (start + 48, ")", color)]
                x, pos = start + 48 + vwf.width(")"), pos + len(SLOT)
                continue
            row.append((x, line[pos], color))
            x += char_width(line[pos])
            pos += 1
        if next(starts, None) is not None:
            raise ValueError("a parameter box is missing")
        yield row, x
    if any(boxes_at[en.count("\\n") + 1:]):  # a dropped last line takes its box along; the value is still drawn
        raise ValueError("a parameter box is missing: the Japanese has one on a line the English lacks")


def glyph(c, color):
    if c in icons():
        u, v = icons()[c]
        return bytes((0, u, v, 12, 12, 14, color, 0))
    return vwf.glyph(c, 12, color)


def gap(n, color):
    """Exact blank advance: 4px spaces, then one narrow slice of the drawn blank glyph."""
    u, v = vwf.glyph(" ")[1:3]
    rest = n % BLANK
    return b"\x01" * (n // BLANK) + (bytes((0, u, v, rest, 12, 14, color, 0)) if rest else b"")


def encode(entry, en):
    out, sprites = bytearray([0]), 0
    for n, (row, _) in enumerate(layout(entry, en)):
        if n:
            out.append(2)
        pen = 0
        for x, c, color in row:
            if x > pen:
                blank = gap(x - pen, color)
                sprites += len(blank) > (x - pen) // BLANK
                out += blank
            if c == " ":
                out.append(1)
            else:
                out += glyph(c, color)
                sprites += 1
            pen = x + char_width(c)
    if len(out) > 1 and out[1] == 2:
        raise ValueError("a blank first line has no height")  # opcode 02 uses the previous sprite's
    out[0] = min(255, sprites)
    return bytes(out) + b"\x03"


def sprites(entry, en):
    raw, pos, count = encode(entry, en), 1, 0
    while raw[pos] != 3:
        count += raw[pos] == 0
        pos += 8 if raw[pos] == 0 else 1
    return count


def problems(entry, en):
    """Everything about the box: line widths, rows, parameter boxes, sprite pool, name length and alphabet."""
    width, rows = limits(entry)
    name = group(entry["id"])
    if name.startswith("eve_"):
        out = []
        if len(en) > NAME_BYTES:
            out.append(f"name has {len(en)} characters, the slot holds {NAME_BYTES}")
        if bad := {c for c in en if NAME_CODES.get(c, c) not in _SC14_CHARS or not (" " <= c <= "~" or c in icons())}:
            out.append(f"not in the name alphabet: {sorted(bad)}")
        elif pixels(en) > width:
            out.append(f"{pixels(en)}px, over the {width}px limit")
        return out
    out = []
    lines = en.split("\\n")
    if len(lines) > rows:
        out.append(f"{len(lines)} lines, the box holds {rows}")
    try:
        for n, (_, w) in enumerate(layout(entry, en), 1):
            if w > width:
                out.append(f"line {n} is {w}px, over the {width}px limit")
        cap = MAX_DIAGNOSTIC if name in ("diagnostic", "page", "logic_name") else MAX_SPRITES
        if (count := sprites(entry, en)) > cap:
            out.append(f"{count} sprites, the pool holds {cap}")
    except ValueError as error:
        out.append(str(error))
    except KeyError as error:
        out.append(f"no glyph for {error}")
    return out
