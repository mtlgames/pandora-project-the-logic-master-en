"""Pandora's proportional Latin type. Each hex byte is a column, bit 0 at top."""
from struct import unpack_from

# 8x12 slots, 32 per row, white index 1 on transparent 0. Row 8 for descenders.
COLUMNS = """
00 5f 030003 147f147f14 242a7f2a12 2313086462 3649552250 03
1c2241 41221c 14083e0814 08083e0808 805020 08080808 60 40201008040201
3e5149453e 40427f4040 6251494946 2241494936 1814127f10 2745454539 3e49494932 0101710907
3649494936 264949493e 36 805600 08142241 14141414 41221408 0201590906
3e415d555d511e 7e0909097e 7f49494936 3e41414122 7f4141413e 7f49494941 7f09090901 3e4141497a
7f0808087f 417f41 2040413f01 7f08142241 7f40404040 7f02040804027f 7f020408107f 3e4141413e
7f09090906 3e4151215e 7f09192946 2649494932 01017f0101 3f4040403f 0f3040300f 1f60100c10601f
6314081463 0304780403 6151494543 7f4141 01020408102040 41417f 0402010204 4040404040
010204 2054545478 7f44444438 3844444428 384444447f 3854545418 087e0901 18a4a4a47c
7f04040478 7d 4080847d 7f102844 3f40 7c040478040478 7c04040478 3844444438
fc24242418 18242424fc 7c080404 4854545424 043f4440 3c4040407c 1c2040201c 3c4030403c
4428102844 1ca0a0a07c 4464544c44 083641 7f 413608 0804081008
""".split()
FONT = {chr(32 + i): bytes.fromhex(cols) for i, cols in enumerate(COLUMNS)}


def width(c):
    return 4 if c == " " else len(FONT[c]) + 1


def pixels(text):
    return sum(map(width, text))


def install(data):
    image = bytearray(data)
    start, end = unpack_from("<II", data, 4)
    if end - start != 32776 or unpack_from("<HH", data, start+4) != (64, 256):
        raise ValueError("unexpected B01 font page")
    for i, cols in enumerate(FONT.values()):
        for y in range(12):
            j = start + 8 + (208 + i//32 * 12 + y) * 128 + i%32 * 4
            dots = sum(((col >> (y-2)) & 1) << (4*x) for x, col in enumerate(cols)) if y >= 2 else 0
            image[j:j+4] = dots.to_bytes(4, "little")
    return bytes(image)


def glyph(c, h=12, clut=16):
    i = ord(c) - 32
    return bytes((0, i%32 * 8, 208 + i//32 * 12 + (2 if h == 8 else 0), width(c), h, 14, clut, 0))


def record(text, h=12, clut=16):
    # Opcode 01 advances by the *previous* sprite width. Use a real blank instead.
    count = len(text) - text.count("\n")
    return bytes([min(255, count)]) + b"".join(
        b"\x02" if c == "\n" else glyph(c, h, clut) for c in text) + b"\x03"
