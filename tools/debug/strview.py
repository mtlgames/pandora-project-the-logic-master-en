"""String viewer runner for Pandora Project: The Logic Master (SLPS-00347).

Extracts raw binary string records from SC, TRA or unit ANM*.DAT string tables, packs them for
tools/debug/strview.lua, and renders every requested string inside TRA00's in-game dialogue box via
PCSX-Redux (--debugger), logging `TEXT <id>` lines for textcover.py and saving a contact sheet.

Usage:
  python -X utf8 tools/debug/strview.py work/tree/DAT/SC17.DAT --table 1 --ids 0,1,2,3 --out work/qa/strview_sc17 --sheet
  python -X utf8 tools/debug/strview.py work/tree/DAT/SC00.DAT --all --out work/qa/strview_sc00 --sheet --state work/states/train_00.sstate
"""
import argparse
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ROM = ROOT / "rom/Pandora Project - The Logic Master (Japan).cue"


def parse_string_tables(data: bytes) -> list[tuple[int, list[bytes]]]:
    """Parse consecutive EOF tables, or the embedded unit description in ANM*.DAT.

    Returns list of (table_offset, [raw_string_entry_bytes, ...]) in file order.
    """
    # The ANM unit display script continues *after* its single table. The 02:00
    # instruction at 0x17d points to it. Check the full signature before following it.
    if (data[0x17D:0x185] == bytes.fromhex("02 00 00 00 00 00 00 04")
            and data[0x187:0x18B] == bytes.fromhex("3f 01 02 14")):
        start = struct.unpack_from("<H", data, 0x185)[0]
        first, size = struct.unpack_from("<HH", data, start)
        if first != 4 or size < 6 or start + size > len(data):
            raise ValueError("invalid ANM description table")
        return [(start, [data[start + first:start + size]])]
    end = len(data)
    tables = []
    # Walk backwards from EOF: each table starts at `pos` where offs[0] == (N+1)*2 and offs[N] == end - pos.
    while end >= 4:
        found = None
        # Search for valid table start ending at `end`
        min_start = max(0, end - 0xFFFE)
        for pos in range(end - 4, min_start - 1, -1):
            o0 = struct.unpack_from("<H", data, pos)[0]
            if o0 < 4 or (o0 & 1) or pos + o0 > end:
                continue
            n = o0 // 2 - 1
            if n <= 0 or n > 2000:
                continue
            last_off = struct.unpack_from("<H", data, pos + n * 2)[0]
            if pos + last_off != end:
                continue
            offs = struct.unpack_from(f"<{n + 1}H", data, pos)
            if not all(offs[i] < offs[i + 1] for i in range(n)):
                continue
            # Validate every string entry uses only valid control codes (00 <7B>, 01, 02, 03) and ends with 03
            ok = True
            entries = []
            for i in range(n):
                e = data[pos + offs[i] : pos + offs[i + 1]]
                if len(e) < 2 or e[-1] != 0x03:
                    ok = False
                    break
                p = 1
                while p < len(e) - 1:
                    op = e[p]
                    if op == 0x00:
                        if p + 8 > len(e) - 1 or e[p + 7] != 0x00:
                            ok = False
                            break
                        p += 8
                    elif op in (0x01, 0x02):
                        p += 1
                    else:
                        ok = False
                        break
                if not ok or p != len(e) - 1:
                    ok = False
                    break
                entries.append(e)
            if ok:
                found = (pos, entries)
                break
        if found is None:
            break
        tables.append(found)
        end = found[0]
    tables.reverse()
    return tables


def pack_strings(items: list[tuple[str, bytes]], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    bin_path = out_dir / "strings.bin"
    ids_path = out_dir / "ids.txt"
    header_size = 4 + 4 * len(items)
    offsets = []
    body = bytearray()
    for _, raw in items:
        offsets.append(header_size + len(body))
        body.extend(raw)
    with open(bin_path, "wb") as f:
        f.write(struct.pack("<I", len(items)))
        for off in offsets:
            f.write(struct.pack("<I", off))
        f.write(body)
    with open(ids_path, "w", encoding="utf-8") as f:
        for label, _ in items:
            f.write(label + "\n")
    return bin_path, ids_path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dat", type=Path, help="Script file (SC*.DAT, TRA*.DAT or ANM*.DAT)")
    ap.add_argument("--table", type=int, default=0, help="String table index within file (0-based)")
    ap.add_argument("--ids", help="Comma-separated string indices (e.g. 0,1,2) or ranges (e.g. 0-15)")
    ap.add_argument("--all", action="store_true", help="View all strings in the selected table (default table 0)")
    ap.add_argument("--rom", type=Path, default=DEFAULT_ROM)
    ap.add_argument("--state", type=Path, help="Optional train_00 savestate (default: cold boot)")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--sheet", action="store_true", help="Build sheet.png from captured string shots")
    ap.add_argument("--list", action="store_true", help="List tables and string counts in the file and exit")
    a = ap.parse_args(argv)

    data = a.dat.read_bytes()
    tables = parse_string_tables(data)
    if not tables:
        sys.exit(f"{a.dat}: no string tables found")

    if a.list:
        for ti, (off, entries) in enumerate(tables):
            print(f"table {ti:2d}: @0x{off:04X} ({len(entries)} strings)")
        return 0
    if not a.out:
        sys.exit("--out is required unless --list is given")

    stem = a.dat.stem
    selected: list[tuple[str, bytes]] = []
    if a.ids:
        if not (0 <= a.table < len(tables)):
            sys.exit(f"{a.dat}: table {a.table} out of range (0..{len(tables) - 1})")
        entries = tables[a.table][1]
        idxs = []
        for part in a.ids.split(","):
            part = part.strip()
            if "-" in part:
                lo, hi = map(int, part.split("-", 1))
                idxs.extend(range(lo, hi + 1))
            elif part:
                idxs.append(int(part))
        for i in idxs:
            if not (0 <= i < len(entries)):
                sys.exit(f"{a.dat} table {a.table}: string id {i} out of range (0..{len(entries) - 1})")
            selected.append((f"{stem}:t{a.table}:s{i}", entries[i]))
    elif a.all:
        if not (0 <= a.table < len(tables)):
            sys.exit(f"{a.dat}: table {a.table} out of range (0..{len(tables) - 1})")
        for i, raw in enumerate(tables[a.table][1]):
            selected.append((f"{stem}:t{a.table}:s{i}", raw))
    else:
        sys.exit("Pass --ids or --all (or --list)")

    bin_path, ids_path = pack_strings(selected, a.out)
    # Frame budget: 2700 for cold boot (or 60 for state) + 35 frames per string + 120 margin
    frames = (60 if a.state else 2700) + len(selected) * 35 + 120
    cmd = [
        sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "emu.py",
        str(a.rom), "--out", str(a.out), "--debugger",
        "--script", str(ROOT / "tools/debug/strview.lua"),
        "--var", f"VIEW_BIN={str(bin_path.resolve())!r}",
        "--var", f"VIEW_IDS={str(ids_path.resolve())!r}",
        "--frames", str(frames),
    ]
    if a.state:
        cmd += ["--state-in", str(a.state)]
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        return r.returncode

    if a.sheet:
        shots = sorted(a.out.glob("s[0-9][0-9][0-9][0-9].png"))
        if shots:
            sc = [sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "sheet.py",
                  *[str(s) for s in shots], "--out", str(a.out / "sheet.png"), "--cols", "4", "--div", "1"]
            subprocess.run(sc, cwd=ROOT, check=True)
    print(f"strview ok: {len(selected)} strings -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
