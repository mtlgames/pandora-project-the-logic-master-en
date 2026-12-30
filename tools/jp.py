"""Original Pandora sprite and SC14 name codecs. See docs/re/extraction.md."""

from functools import cache
from pathlib import Path

from debug.save import _SC14_CHARS
from tbl import Table

TBL = Path(__file__).resolve().parents[1] / "tbl"
NAMES = Table(["00={end}"] + [f"{i:02x}={c}" for i, c in enumerate(_SC14_CHARS, 1)])


def cells(w, h):
    """Yield UV, texture page and character. The 8px alphabet wraps after digit 3."""
    if (w, h) == (12, 12):
        for page, index in [(14, 1), (15, 3)]:
            rows = (TBL / f"b01-{index}.txt").read_text(encoding="utf8").splitlines()
            for y, row in enumerate(rows):
                for x, c in enumerate(row):
                    if page != 15 or c != "・":
                        yield x * w, y * h, page, c
    elif (w, h) == (8, 8):
        for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789&!.,'()"):
            yield (i % 31) * w, 176 + i // 31 * h, 14, c
    elif (w, h) == (4, 8):
        for i, c in enumerate("0123456789 "):
            yield i * w, 168, 14, c
    elif (w, h) == (12, 16):
        for i, c in enumerate("0123456789"):
            yield i * w, 192, 14, c
    else:
        raise ValueError(f"unknown sprite size {w}x{h}")


@cache
def sprites(w, h, clut):
    lines = [r"02=\n", "03={end}"]
    if h == 12:  # ASCII spaces in small fonts are drawn blank tiles instead.
        lines.append(r"01=\s")
    for u, v, page, c in cells(w, h):
        code = bytes((0, u, v, w, h, page, clut, 0))
        lines.append(code.hex() + "=" + (r"\s" if c == " " else c))
    return Table(lines)


def decode_record(raw):
    """Keep palette and size changes separately so the JP line stays readable."""
    pos, count = 1, 0
    runs, text = [], []
    style = (12, 12, 16)
    while pos < len(raw):
        op = raw[pos]
        if op == 0:
            style = tuple(raw[pos + 3:pos + 5]) + (raw[pos + 6],)
            count += 1
        if not runs or tuple(runs[-1][1:]) != style:
            runs.append([len(text), *style])
        codec = sprites(*style)
        size = 1 if op else 8
        token = raw[pos:pos + size]
        value, used = codec.decode(token, length=len(token))
        if used != size or token not in codec.dec and token not in codec.ctrl:
            raise ValueError(f"unmapped sprite/control at +{pos:#x}: {token.hex()} ({value})")
        pos += size
        if value == "{end}":
            if pos != len(raw) or count != raw[0]:
                raise ValueError(f"bad record length or glyph count {count} vs {raw[0]}")
            return {"jp": "".join(text), "runs": runs}
        text.append(value)
    raise ValueError("missing record terminator")


def encode_record(entry):
    chars = entry["jp"].split(r"\n")
    text = "\n".join(chars)
    out = bytearray([0])
    runs = entry["runs"]
    for i, (start, w, h, clut) in enumerate(runs):
        stop = runs[i + 1][0] if i + 1 < len(runs) else len(text)
        codec = sprites(w, h, clut)
        for c in text[start:stop]:
            code = codec.encode(r"\n" if c == "\n" else c)
            out[0] += len(code) == 8
            out.extend(code)
    out.extend(codec.encode("{end}"))
    return bytes(out)


def decode_name(slot):
    """Both 38 and 89 draw ー. Keep alternate byte positions out of the JP text."""
    text, aliases = [], []
    for i, code in enumerate(slot):
        if code == 0:
            return {"jp": "".join(text), "aliases": aliases}
        key = bytes([code])
        if key not in NAMES.dec:
            raise ValueError(f"unknown SC14 name code {code:#x}")
        c = NAMES.dec[key]
        if NAMES.enc[c] != key:
            aliases.append([i, code])
        text.append(c)
    raise ValueError("unterminated name")


def encode_name(entry):
    raw = bytearray(NAMES.encode(entry["jp"] + "{end}"))
    for i, code in entry["aliases"]:
        if NAMES.dec[bytes([code])] != entry["jp"][i]:
            raise ValueError("SC14 alternate code does not match its character")
        raw[i] = code
    if len(raw) > 20:
        raise ValueError("name exceeds slot")
    return bytes(raw)
