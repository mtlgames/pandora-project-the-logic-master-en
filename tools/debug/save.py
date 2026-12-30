"""PS1 Memory Card (.mcd) save editor for Pandora Project: The Logic Master (SLPS-00347).

Edits the 1,216-byte Dock struct inside BISLPS-00347DOCKFILE on a game-written 128 KB PS1 memory card image.
Never generates a card from zeros: always start from a game-written base (e.g. work/saves/base.mcd).

Usage:
  python -X utf8 tools/debug/save.py inspect work/saves/base.mcd
  python -X utf8 tools/debug/save.py edit work/saves/base.mcd work/saves/world.mcd \
      --dock-name PANDORA --money 32000 --tier 2 --units 0,5,45,100,149 --team 0,1,2,3,4
"""
import argparse
import struct
import sys
from pathlib import Path

MCD_SIZE = 131072
BLOCK_SIZE = 0x2000
DOCK_FILENAME = b"BISLPS-00347DOCKFILE"
DOCK_PAYLOAD_OFF = 0x100  # after 0x80 SC header + 0x80 16x16 icon
DOCK_SIZE = 0x4C0         # 1,216 bytes
DOCK_MAGIC = 0x04C2

# Verified 1-byte SC14 encoding table (0x01..0xFE, docs/re/text.md)
_SC14_CHARS = (
    "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもらりるれろやゆよわをんっゃゅょぁぃぅぇぉー"
    "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ"
    "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモラリルレロヤユヨワヲンッャュョァィゥェォー"
    "ガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポ"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    "0123456789"
    "ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ+-*#$%()&!?、。．・：★♥　　"
)
assert len(_SC14_CHARS) == 0xFE

CHAR_TO_BYTE = {}
for _i, _ch in enumerate(_SC14_CHARS, 1):
    if _ch not in CHAR_TO_BYTE:
        CHAR_TO_BYTE[_ch] = _i
CHAR_TO_BYTE[" "] = 0xFE  # ASCII space -> 0xFE space

MISSION_STAGE_COUNTS = {3: 5, 4: 5, 5: 2, 6: 1, 7: 1, 8: 2, 9: 1, 10: 1}


def encode_sc14(text: str, max_len: int = 19) -> bytes:
    out = bytearray()
    for ch in text:
        if ch not in CHAR_TO_BYTE:
            raise ValueError(f"Character {ch!r} not in SC14 1-byte table")
        out.append(CHAR_TO_BYTE[ch])
    if len(out) > max_len:
        raise ValueError(f"Name {text!r} is {len(out)} bytes, max {max_len}")
    return bytes(out)


def decode_sc14(raw: bytes) -> str:
    end = raw.find(0)
    if end >= 0:
        raw = raw[:end]
    out = []
    for b in raw:
        if 1 <= b <= 0xFE:
            ch = _SC14_CHARS[b - 1]
            out.append(" " if b in (0xFD, 0xFE) else ch)
        else:
            out.append(f"\\x{b:02X}")
    return "".join(out)


def fix_dir_xor(card: bytearray, slot: int) -> None:
    """Recompute PS1 memory card directory frame XOR byte (byte 127 = xor(bytes 0..126))."""
    off = slot * 128
    x = 0
    for b in card[off : off + 127]:
        x ^= b
    card[off + 127] = x


def find_dock_slot(card: bytes) -> int:
    if len(card) != MCD_SIZE or card[:2] != b"MC":
        raise ValueError("Not a valid 128 KB PS1 memory card image (missing MC header)")
    for slot in range(1, 16):
        off = slot * 128
        state = card[off]
        if state == 0x51:  # in-use first block
            fname = card[off + 10 : off + 30].split(b"\x00", 1)[0]
            if fname == DOCK_FILENAME:
                return slot
    raise ValueError(f"{DOCK_FILENAME.decode()} not found in memory card directory")


def read_dock(card: bytes) -> tuple[int, bytearray]:
    slot = find_dock_slot(card)
    base = slot * BLOCK_SIZE + DOCK_PAYLOAD_OFF
    dock = bytearray(card[base : base + DOCK_SIZE])
    magic = struct.unpack_from("<I", dock, 0x4BC)[0]
    if magic != DOCK_MAGIC:
        raise ValueError(f"Unexpected Dock magic 0x{magic:08X} (expected 0x{DOCK_MAGIC:08X})")
    return slot, dock


def write_dock(card: bytearray, slot: int, dock: bytes) -> None:
    if len(dock) != DOCK_SIZE:
        raise ValueError(f"Dock payload must be {DOCK_SIZE} bytes, got {len(dock)}")
    base = slot * BLOCK_SIZE + DOCK_PAYLOAD_OFF
    card[base : base + DOCK_SIZE] = dock
    fix_dir_xor(card, slot)


def set_name_field(dock: bytearray, offset: int, text: str) -> None:
    enc = encode_sc14(text, 19)
    dock[offset : offset + 20] = enc + b"\x00" * (20 - len(enc))


def set_tier(dock: bytearray, tier: int, rank: int | None = None) -> None:
    if not (0 <= tier <= 10):
        raise ValueError(f"tier must be 0..10, got {tier}")
    struct.pack_into("<H", dock, 0x462, tier)
    struct.pack_into("<H", dock, 0x466, 0xFFFF)
    for i in range(20):
        struct.pack_into("<H", dock, 0x46A + i * 2, 0xFFFF)
        struct.pack_into("<H", dock, 0x492 + i * 2, 0xFFFF)
    if tier <= 2:
        cnt = 20
        player_rank = 19 if rank is None else rank
        if not (0 <= player_rank < cnt):
            raise ValueError(f"rank must be 0..19 for tier {tier}, got {player_rank}")
        struct.pack_into("<H", dock, 0x464, 19)  # player entry ID is 19
        struct.pack_into("<H", dock, 0x468, cnt)
        order = [i for i in range(19)]
        order.insert(player_rank, 19)
        for pos, team_id in enumerate(order):
            struct.pack_into("<H", dock, 0x46A + pos * 2, team_id)
            struct.pack_into("<H", dock, 0x492 + pos * 2, 105 - pos * 5)
    else:
        cnt = MISSION_STAGE_COUNTS[tier]
        struct.pack_into("<H", dock, 0x464, 0xFFFF)
        struct.pack_into("<H", dock, 0x468, cnt)
        for pos in range(cnt):
            struct.pack_into("<H", dock, 0x46A + pos * 2, pos)
            struct.pack_into("<H", dock, 0x492 + pos * 2, 105 - pos * 5)


def inspect_dock(path: Path) -> dict:
    card = path.read_bytes()
    slot, dock = read_dock(card)
    active = struct.unpack_from("<H", dock, 0x000)[0]
    name = decode_sc14(bytes(dock[0x002:0x016]))
    units = [struct.unpack_from("<H", dock, 0x016 + i * 2)[0] for i in range(20)]
    team = [struct.unpack_from("<H", dock, 0x03E + i * 2)[0] for i in range(5)]
    unit_names = [decode_sc14(bytes(dock[0x2B0 + i * 20 : 0x2B0 + (i + 1) * 20])) for i in range(20)]
    money = struct.unpack_from("<H", dock, 0x44C)[0]
    ev_tot, ev_won, ev_lost, m_tot, m_won, m_lost, clears = struct.unpack_from("<7H", dock, 0x44E)
    tier, player_id, opp_id, ladder_cnt = struct.unpack_from("<4H", dock, 0x462)
    return {
        "slot": slot,
        "active": active,
        "dock_name": name,
        "units": [u for u in units if u != 0xFFFF],
        "team": [t for t in team if t != 0xFFFF],
        "unit_names": [n for n, u in zip(unit_names, units) if u != 0xFFFF],
        "money": money,
        "event_stats": (ev_tot, ev_won, ev_lost),
        "match_stats": (m_tot, m_won, m_lost),
        "clears": clears,
        "tier": tier,
        "player_id": player_id,
        "ladder_cnt": ladder_cnt,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_in = sub.add_parser("inspect", help="Print fields of BISLPS-00347DOCKFILE in a .mcd")
    p_in.add_argument("mcd", type=Path)

    p_ed = sub.add_parser("edit", help="Edit a copy of a game-written .mcd")
    p_ed.add_argument("src", type=Path)
    p_ed.add_argument("dst", type=Path)
    p_ed.add_argument("--dock-name", help="Dock name (max 19 chars in SC14 table)")
    p_ed.add_argument("--money", type=int, help="Money (0..32000)")
    p_ed.add_argument("--units", help="Comma-separated unit model IDs (0..149, max 20)")
    p_ed.add_argument("--team", help="Comma-separated active formation slot indices (0..19, max 5)")
    p_ed.add_argument("--unit-names", help="Comma-separated unit names for slots 0..K-1")
    p_ed.add_argument("--event-stats", help="total,won,lost")
    p_ed.add_argument("--match-stats", help="total,won,lost")
    p_ed.add_argument("--tier", type=int, help="Event tier: 0=Local, 1=Domestic, 2=World, 3..10=Mission stages 1..8")
    p_ed.add_argument("--rank", type=int, help="Player rank position 0..19 (for tier 0..2)")

    a = ap.parse_args(argv)
    if a.cmd == "inspect":
        info = inspect_dock(a.mcd)
        for k, v in info.items():
            print(f"{k}: {v}")
        return 0

    card = bytearray(a.src.read_bytes())
    slot, dock = read_dock(card)
    struct.pack_into("<H", dock, 0x000, 1)

    if a.dock_name is not None:
        set_name_field(dock, 0x002, a.dock_name)
    if a.money is not None:
        if not (0 <= a.money <= 32000):
            sys.exit("money must be 0..32000")
        struct.pack_into("<H", dock, 0x44C, a.money)
    if a.units is not None:
        ids = [int(x) for x in a.units.split(",") if x.strip()]
        if len(ids) > 20 or any(not (0 <= u <= 149) for u in ids):
            sys.exit("units: up to 20 IDs in 0..149")
        for i in range(20):
            struct.pack_into("<H", dock, 0x016 + i * 2, ids[i] if i < len(ids) else 0xFFFF)
    if a.team is not None:
        idxs = [int(x) for x in a.team.split(",") if x.strip()]
        if len(idxs) > 5 or any(not (0 <= t <= 19) for t in idxs):
            sys.exit("team: up to 5 slot indices in 0..19")
        for i in range(5):
            struct.pack_into("<H", dock, 0x03E + i * 2, idxs[i] if i < len(idxs) else 0xFFFF)
    if a.unit_names is not None:
        names = a.unit_names.split(",")
        if len(names) > 20:
            sys.exit("unit-names: max 20")
        for i, nm in enumerate(names):
            set_name_field(dock, 0x2B0 + i * 20, nm)
    if a.event_stats is not None:
        vals = [int(x) for x in a.event_stats.split(",")]
        if len(vals) != 3:
            sys.exit("event-stats: want total,won,lost")
        struct.pack_into("<3H", dock, 0x44E, *vals)
    if a.match_stats is not None:
        vals = [int(x) for x in a.match_stats.split(",")]
        if len(vals) != 3:
            sys.exit("match-stats: want total,won,lost")
        struct.pack_into("<3H", dock, 0x454, *vals)
    if a.tier is not None:
        set_tier(dock, a.tier, a.rank)

    struct.pack_into("<I", dock, 0x4BC, DOCK_MAGIC)
    write_dock(card, slot, dock)
    a.dst.parent.mkdir(parents=True, exist_ok=True)
    a.dst.write_bytes(card)
    print(f"wrote {a.dst} (slot {slot})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
