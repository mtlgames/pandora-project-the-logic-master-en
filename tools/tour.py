"""Phase 8 QA tour, JP reference tour, stress-save tour, and full text-coverage runner.

Usage:
    python -X utf8 tools/tour.py maps                     # build lookup maps for live coverage
    python -X utf8 tools/tour.py scenes [--jp] [NAMES..]  # in-context scenes + contact sheets
    python -X utf8 tools/tour.py stress [NAMES..]         # stress saves + zoomed name/number crops
    python -X utf8 tools/tour.py cover [NAMES..]          # full strview (1,644) + nameview (309) coverage
    python -X utf8 tools/tour.py all                      # maps + scenes + jp + stress + cover
"""
import argparse
import hashlib
import shutil
import struct
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import insert
import verify
import windows
from debug.save import fix_dir_xor
from skill import SCRIPTS as SCRIPTS_STR

SCRIPTS = Path(SCRIPTS_STR)
sys.path.append(SCRIPTS_STR)
from pool import run_cmd, run_pool

PY = [sys.executable, "-X", "utf8"]
EN_ROM = ROOT / "build/pandora_en.cue"
EN_BIN = ROOT / "build/pandora_en.bin"
JP_ROM = build.CUE
QA = ROOT / "work/qa"
COVER = QA / "cover"
SHEETS_EN = QA / "sheets"
SHEETS_JP = QA / "sheets_jp"

# Scene routes: name -> (warp_scene, start_dt, sequence, extra_opts)
# Keys 75 frames apart; @name takes a shot right before the next key.
# box_crop: optional (x,y,w,h) to also build a --zoom 2 dialogue-box contact sheet!
SCENES = {
    "title":          ("title", 120, "@title", {}),
    "game_select":    ("game_select", 120, "@select", {}),
    "hub":            ("main_hub", 180, "@hub r2 @help", {"box_crop": "50,12,268,140"}),
    "sys":            ("sys_dock_util", 160, "@menu circle @util down @load down @make", {}),
    "name_entry":     ("name_entry", 120,
                       "@menu - circle circle @upper - cross down circle right circle @lower - "
                       "cross down circle circle @digits - cross down circle down down right circle right circle @symbols - "
                       "cross down @ok down @end up up up up up @top",
                       {"zoom_crops": [("menu", "24,80,76,120"), ("symbols", "110,130,180,72")]}),
    "dock":           ("dock_control_1p", 200, "@menu circle @units triangle @info", {"box_crop": "50,32,268,162"}),
    "dock_2p":        ("dock_control_2p", 200, "@menu circle @units", {"zoom": 2}),
    "formation":      ("dock_control_1p", 200, "right circle @list", {}),
    "files":          ("dock_control_1p", 200, "right right circle circle circle - - - - - - @list", {"card": True, "zoom": 2}),
    "shop":           ("unit_shop", 260,
                       "@menu cross down down circle @list down down down @list2 circle down circle @info",
                       {"box_crop": "50,32,268,162", "zoom": 2}),
    "record":         ("record_card", 260, "circle circle @table", {"zoom": 2}),
    "logic_menu":     ("logic_menu", 160, "@menu", {}),
    "edit":           ("logic_edit", 240,
                       "@grid circle circle circle circle @command right circle right circle @sensor", {"zoom": 2}),
    "move":           ("logic_edit", 240,
                       "circle circle down down down circle right right right circle circle circle @sector", {"zoom": 2}),
    "rotate":         ("logic_edit", 240,
                       "circle circle down down down circle right right right right circle circle circle @sector", {"zoom": 2}),
    "help":           ("logic_edit", 240,
                       "circle circle circle r2 @p1 cross right r2 @p2 cross right r2 @p3 "
                       "cross down r2 @p4 cross right r2 @p5 cross down r2 @p6",
                       {"box_crop": "90,22,182,196", "zoom": 2}),
    "load":           ("logic_load", 240, "circle - - - - - - @list", {"card": True, "zoom": 2}),
    "train_00":       ("train_00", 360, "@p0 circle @p1 circle @p2 circle @p3", {"box_crop": "26,18,314,202", "train_list": True, "zoom": 2}),
    "train_01":       ("train_01", 360, "@p0 circle @p1 circle @p2 circle @p3", {"box_crop": "26,18,314,202", "zoom": 2}),
    "train_02":       ("train_02", 360, "@p0 circle @p1 circle @p2 circle @p3", {"box_crop": "26,18,314,202", "zoom": 2}),
    "train_03":       ("train_03", 360, "@p0 circle @p1 circle @p2 circle @p3", {"box_crop": "26,18,314,202", "zoom": 2}),
    "train_04":       ("train_04", 360, "@p0 circle @p1 circle @p2 circle @p3", {"box_crop": "26,18,314,202", "zoom": 2}),
    "train_05":       ("train_05", 360, "@p0 circle @p1 circle @p2 circle @p3", {"box_crop": "26,18,314,202", "zoom": 2}),
    "train_06":       ("train_06", 360, "@p0 circle @p1 circle @p2 circle @p3", {"box_crop": "26,18,314,202", "zoom": 2}),
    "train_07":       ("train_07", 360, "@p0 circle @p1 circle @p2 circle @p3", {"box_crop": "26,18,314,202", "zoom": 2}),
    "train_08":       ("train_08", 360, "@p0 circle @p1 circle @p2 circle @p3", {"box_crop": "26,18,314,202", "zoom": 2}),
    "event_menu":     ("event_menu", 160, "@menu", {}),
    "event_local":    ("event_local", 260, "@table up circle circle - - - @versus", {"zoom": 2}),
    "event_domestic": ("event_domestic", 260, "@table up circle circle - - - @versus", {"zoom": 2}),
    "event_world":    ("event_world", 260, "@table up circle circle - - - @versus", {"zoom": 2}),
    "event_mission":  ("event_mission", 260,
                       "@table - circle @brief1 - cross down circle @brief2 - cross down circle @brief3 "
                       "- cross down circle @brief4 - cross down circle @brief5",
                       {"box_crop": "50,32,268,180", "zoom": 2}),
    "target":         ("test_fight", 260, "@table circle @confirm", {"zoom": 2}),
    "match":          ("match_options", 260, "@menu circle cross circle @maps cross down circle @music", {"zoom": 2}),
    "battle":         ("battle_live", 200, "@hud select circle - circle - circle - circle - circle - @memory", {"zoom": 2}),
    "result":         ("battle_result", 160, "@stats", {"zoom": 2}),
    "exchange":       ("unit_exchange", 220, "@intro circle @names", {"zoom": 2}),
    "ending_local":   ("ending_local", 380, "@roll1 - - - @roll2 - - - @roll3", {}),
    "ending_domestic":("ending_domestic", 380, "@roll1 - - - @roll2 - - - @roll3", {}),
    "ending_world":   ("ending_world", 380, "@roll1 - - - @roll2 - - - @roll3", {}),
    "ending_mission": ("ending_mission", 380, "@roll1 - - - @roll2 - - - @roll3", {}),
    "debug":          ("debug_menu", 240, "@menu down down down down down down circle @settings", {}),
}

STRESS_CASES = {
    "stress_widest":  ("work/saves/stress_widest.mcd", 2, True),
    "stress_min":     ("work/saves/stress_min.mcd", 0, False),
    "stress_mission": ("work/saves/stress_mission.mcd", 3, False),
}


def hash32(data: bytes) -> int:
    h = 0
    for x in data:
        h = (h * 131 + x) & 0xFFFFFFFF
    return h


def load_string_ids() -> dict[str, str]:
    path = ROOT / "build/strings.tsv"
    if not path.exists():
        build.write_exports(ROOT / "build")
    out = {}
    for line in path.read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        sid, hid = line.split("\t")
        out[sid] = hid
    return out


def build_maps():
    """Write work/qa/cover/lookup.txt, lookup_names.txt, and copy build/strings.tsv into work/qa/cover/."""
    COVER.mkdir(parents=True, exist_ok=True)
    str_ids = load_string_ids()
    shutil.copy2(ROOT / "build/strings.tsv", COVER / "strings.tsv")

    listing = build.disc_files(EN_BIN)
    files = verify.read_files(EN_BIN, listing)
    tables, names, entries = insert.script_index()

    by_key = defaultdict(list)
    for path, ts in sorted(tables.items()):
        data = files[path]
        h0 = hash32(data[:128])
        stem = Path(path).stem
        for t in ts:
            if "lookup" in t:
                continue
            t_start = struct.unpack_from("<H", data, t["refs"][0]["ptr"])[0] if t["refs"] else t["start"]
            cnt = t["count"]
            offs = struct.unpack_from(f"<{cnt + 1}H", data, t_start)
            for i in range(cnt):
                eid = f"{stem}:t{t['index']}:s{i}"
                if windows.is_data(entries[eid]):
                    continue
                rec_off = t_start + offs[i]
                rec_bytes = data[rec_off:rec_off + 8].ljust(8, b"\x00")
                h1 = hash32(rec_bytes)
                k = f"{h0:08x}:{h1:08x}:{rec_off:04x}"
                by_key[k].append(str_ids[eid])
    lines = [f"{k}\t{' '.join(hids)}" for k, hids in sorted(by_key.items())]
    (COVER / "lookup.txt").write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")

    by_hex = defaultdict(list)
    for path, rows in sorted(names.items()):
        data = files[path]
        for e in rows:
            if windows.is_data(e):
                continue
            slot = data[e["offset"]:e["offset"] + e["size"]]
            raw = slot[:slot.index(0)]
            by_hex[raw.hex()].append(str_ids[e["id"]])
    name_lines = [f"{hx}\t{' '.join(hids)}" for hx, hids in sorted(by_hex.items())]
    (COVER / "lookup_names.txt").write_text("\n".join(name_lines) + "\n", encoding="utf8", newline="\n")
    print(f"maps ok: {len(lines)} sprite records, {len(name_lines)} distinct opponent names -> {COVER}")


def logic_card(path: Path):
    card = bytearray(131072)
    card[:2] = b"MC"
    fix_dir_xor(card, 0)
    for i in range(1, 16):
        a = i * 128
        card[a] = 0xA0
        card[a + 8:a + 10] = b"\xff\xff"
        fix_dir_xor(card, i)
    card[128] = 0x51
    card[133] = 0x20
    card[138:158] = b"BISLPS-00347PLOGIC01"
    fix_dir_xor(card, 1)
    card[8192:8196] = b"SC\x11\x01"
    card[8448:8456] = b"LOGIC01\0"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(card)


def scene_frames() -> dict[str, int]:
    return {
        line.split()[0]: int(line.split()[2])
        for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf8").splitlines()
        if line and not line.startswith("#")
    }


def make_sheet(shots: list[Path], out_png: Path, cols=2, div=1, crop=None, zoom=None, max_tiles=16):
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = PY + [str(SCRIPTS / "sheet.py"), *[str(s) for s in shots], "--out", str(out_png),
                "--cols", str(cols), "--max", str(max_tiles)]
    if crop:
        cmd += ["--crop", crop]
    if zoom:
        cmd += ["--zoom", str(zoom)]
    else:
        cmd += ["--div", str(div)]
    subprocess.run(cmd, cwd=ROOT, check=True)


def run_scene(name: str, jp: bool, base_frames: dict[str, int]) -> int:
    warp_scene, start, sequence, opts = SCENES[name]
    actions, shot_names = [], []
    t = start
    for tok in sequence.split():
        if tok != "-":
            actions.append(f"{t}:{tok}")
        if tok.startswith("@"):
            shot_names.append(tok[1:])
            t += 5
        else:
            t += 75
    if opts.get("train_list"):
        shot_names.insert(0, "list")

    out_dir = (QA / "tour_jp" / name) if jp else (COVER / name)
    out_dir.mkdir(parents=True, exist_ok=True)
    for s in shot_names:
        (out_dir / f"{s}.png").unlink(missing_ok=True)

    rom = JP_ROM if jp else EN_ROM
    cmd = PY + [
        str(SCRIPTS / "emu.py"), str(rom),
        "--out", str(out_dir),
        "--script", str(ROOT / "tools/debug/warp.lua"),
        "--var", f"SCENE='{warp_scene}'",
        "--var", f"FOLLOW='{' '.join(actions)}'",
        "--frames", str(base_frames[warp_scene] + t + 60),
    ]
    if not jp:
        cmd += [
            "--debugger",
            "--script", str(ROOT / "tools/debug/cover.lua"),
            "--var", f"COVER_MAP={str((COVER / 'lookup.txt').resolve())!r}",
            "--var", f"COVER_NAMES={str((COVER / 'lookup_names.txt').resolve())!r}",
        ]
    if opts.get("card"):
        card = out_dir / "logic.mcd"
        logic_card(card)
        cmd += ["--sav", str(card)]

    rc = run_cmd(cmd, out_dir / "tour.log", timeout=180)
    if rc != 0:
        print(f"FAIL {name} ({'jp' if jp else 'en'}): emu exit {rc}", flush=True)
        return rc

    shots = [out_dir / f"{s}.png" for s in shot_names]
    missing = [s.name for s in shots if not s.exists()]
    log_bytes = (out_dir / "emulator.log").read_bytes() if (out_dir / "emulator.log").exists() else b""
    if b"GPU timeout" in log_bytes or log_bytes.count(b"unknown GPU data word") > 1 or b"read from unknown address" in log_bytes:
        print(f"FAIL {name}: GPU or invalid read error", flush=True)
        return 2
    if missing:
        print(f"FAIL {name}: missing {missing}", flush=True)
        return 3

    sheet_dir = (SHEETS_JP if jp else SHEETS_EN) / name
    sheet_dir.mkdir(parents=True, exist_ok=True)
    # Remove any prior paginated sheets so stale pages never linger
    for old in sheet_dir.glob("sheet*.png"):
        old.unlink()
    # Full-frame sheet: zoomed 2x for text-dense screens (max 2 tiles/page so reviewers can read every glyph)
    if opts.get("zoom") == 2:
        if opts.get("box_crop") and name.startswith("train_"):
            # Training lessons already have zoomed sheet_box.png for all pages; keep sheet.png only for lesson list
            if opts.get("train_list"):
                make_sheet([out_dir / "list.png"], sheet_dir / "sheet.png", cols=1, zoom=2, max_tiles=1)
        else:
            make_sheet(shots, sheet_dir / "sheet.png", cols=1, zoom=2, max_tiles=2)
    else:
        make_sheet(shots, sheet_dir / "sheet.png", cols=2 if len(shots) > 1 else 1, div=1, max_tiles=8)
    # Optional zoomed dialogue-box crop sheet (EN and JP alike so twins match!)
    if opts.get("box_crop"):
        box_shots = [s for s in shots if s.stem not in ("hub", "menu", "units", "list", "list2", "table")]
        if box_shots:
            make_sheet(box_shots, sheet_dir / "sheet_box.png", cols=2 if len(box_shots) > 1 else 1,
                       crop=opts["box_crop"], zoom=2, max_tiles=6)
    # Optional custom zoomed graphics crops (e.g. name_entry tabs & symbol keys)
    if opts.get("zoom_crops") and not jp:
        crops = []
        for stem, rect in opts["zoom_crops"]:
            src = out_dir / f"{stem}.png"
            dst = out_dir / f"{stem}_zoom.png"
            make_sheet([src], dst, cols=1, crop=rect, zoom=3, max_tiles=1)
            crops.append(dst)
        make_sheet(crops, sheet_dir / "sheet_gfx.png", cols=len(crops), div=1, max_tiles=4)
    print(f"ok {name} ({'jp' if jp else 'en'}): {len(shots)} shots", flush=True)
    return 0


def run_stress(name: str) -> int:
    sav_rel, tier, check_names = STRESS_CASES[name]
    out_dir = COVER / name
    out_dir.mkdir(parents=True, exist_ok=True)
    shot_names = ["game_select", "card_load", "hub", "record", "shop_menu", "shop_list",
                  "dock_units", "dock_info", "formation", "event_table", "event_detail"]
    for s in shot_names:
        (out_dir / f"{s}.png").unlink(missing_ok=True)

    cmd = PY + [
        str(SCRIPTS / "emu.py"), str(EN_ROM),
        "--out", str(out_dir),
        "--sav", str(ROOT / sav_rel),
        "--debugger",
        "--script", str(ROOT / "tools/debug/stress_tour.lua"),
        "--var", f"STRESS_TIER={tier}",
        "--script", str(ROOT / "tools/debug/cover.lua"),
        "--var", f"COVER_MAP={str((COVER / 'lookup.txt').resolve())!r}",
        "--var", f"COVER_NAMES={str((COVER / 'lookup_names.txt').resolve())!r}",
        "--frames", "9500",
    ]
    if check_names:
        cmd += ["--script", str(ROOT / "tools/debug/names.lua")]

    rc = run_cmd(cmd, out_dir / "tour.log", timeout=240)
    if rc != 0:
        print(f"FAIL {name}: emu exit {rc}", flush=True)
        return rc

    shots = [out_dir / f"{s}.png" for s in shot_names if (out_dir / f"{s}.png").exists()]
    if len(shots) < 8:
        print(f"FAIL {name}: only {len(shots)} shots", flush=True)
        return 3

    if check_names:
        txt = (out_dir / "log.txt").read_text(encoding="utf8", errors="replace")
        if "RESERVED heap entries 12 of 12" not in txt:
            print(f"FAIL {name}: reserved heap entries not 12 of 12", flush=True)
            return 4

    sheet_dir = SHEETS_EN / name
    sheet_dir.mkdir(parents=True, exist_ok=True)
    for old in sheet_dir.glob("sheet*.png"):
        old.unlink()
    make_sheet(shots, sheet_dir / "sheet.png", cols=2, zoom=2, max_tiles=4)

    # Zoomed crops of name & number fields for visual QA
    zoom_specs = [
        ("record",       "40,36,288,168"),
        ("shop_menu",    "48,8,272,32"),
        ("dock_units",   "48,8,272,170"),
        ("formation",    "48,8,272,150"),
        ("event_table",  "48,20,272,190"),
        ("event_detail", "32,16,304,190"),
    ]
    zoomed = []
    for stem, rect in zoom_specs:
        src = out_dir / f"{stem}.png"
        if src.exists():
            dst = out_dir / f"{stem}_z2.png"
            make_sheet([src], dst, cols=1, crop=rect, zoom=2, max_tiles=1)
            zoomed.append(dst)
    if zoomed:
        make_sheet(zoomed, sheet_dir / "sheet_zoom.png", cols=2, div=1, max_tiles=6)
    print(f"ok {name}: {len(shots)} shots", flush=True)
    return 0


def run_cover_blocks(selected: list[str], force: bool) -> bool:
    """Run strview across ALL 1,644 sprite strings (in parallel blocks) + nameview across ALL 309 RANK names."""
    str_ids = load_string_ids()
    listing = build.disc_files(EN_BIN)
    files = verify.read_files(EN_BIN, listing)
    tables, names, entries = insert.script_index()

    # Collect all 1,644 live sprite records from the built English disc
    sprite_items = []
    for path, ts in sorted(tables.items()):
        data = files[path]
        stem = Path(path).stem
        for t in ts:
            if "lookup" in t:
                continue
            t_start = struct.unpack_from("<H", data, t["refs"][0]["ptr"])[0] if t["refs"] else t["start"]
            cnt = t["count"]
            offs = struct.unpack_from(f"<{cnt + 1}H", data, t_start)
            for i in range(cnt):
                eid = f"{stem}:t{t['index']}:s{i}"
                if windows.is_data(entries[eid]):
                    continue
                raw = data[t_start + offs[i]:t_start + offs[i + 1]]
                sprite_items.append((eid, str_ids[eid], raw))

    # Pack into byte-budgeted blocks (<= 72 KB and <= 160 strings each, well inside strview.lua's 96 KB buffer)
    blocks = {}
    cur_list, cur_bytes = [], 4
    bi = 1
    for item in sprite_items:
        need = 4 + len(item[2])
        if cur_list and (cur_bytes + need > 72000 or len(cur_list) >= 160):
            blocks[f"sv_{bi:02d}"] = cur_list
            bi += 1
            cur_list, cur_bytes = [], 4
        cur_list.append(item)
        cur_bytes += need
    if cur_list:
        blocks[f"sv_{bi:02d}"] = cur_list

    # Collect all 309 live opponent names (87 dock + 222 units) into batches of (1 dock + 5 units)
    docks, units = [], []
    for path, rows in sorted(names.items()):
        data = files[path]
        for e in rows:
            if windows.is_data(e):
                continue
            slot = data[e["offset"]:e["offset"] + e["size"]]
            raw_hex = slot[:slot.index(0)].hex()
            pair = (str_ids[e["id"]], raw_hex)
            if e["id"].endswith(":dock"):
                docks.append(pair)
            else:
                units.append(pair)
    name_batches = []
    ui = 0
    for di in range(max(len(docks), (len(units) + 4) // 5)):
        d_item = docks[di] if di < len(docks) else None
        u_items = units[ui:ui + 5]
        ui += 5
        row = [f"{d_item[0]}:{d_item[1]}" if d_item else "-"]
        for k in range(5):
            row.append(f"{u_items[k][0]}:{u_items[k][1]}" if k < len(u_items) else "-")
        name_batches.append("|".join(row))

    all_jobs = list(blocks.keys()) + ["nv_ranks"]
    todo = [j for j in all_jobs if not selected or j in selected]

    bin_hash = hashlib.sha1(EN_BIN.read_bytes()).hexdigest()[:16]

    def run_job(jname: str) -> int:
        out_dir = COVER / jname
        out_dir.mkdir(parents=True, exist_ok=True)
        if jname == "nv_ranks":
            bf = out_dir / "batches.txt"
            bf.write_text("\n".join(name_batches) + "\n", encoding="utf8", newline="\n")
            frames = 2800 + len(name_batches) * 105 + 400
            cmd = PY + [
                str(SCRIPTS / "emu.py"), str(EN_ROM),
                "--out", str(out_dir), "--debugger",
                "--script", str(ROOT / "tools/debug/nameview.lua"),
                "--var", f"NAMES_FILE={str(bf.resolve())!r}",
                "--frames", str(frames),
            ]
            rc = run_cmd(cmd, out_dir / "tour.log", timeout=360)
            if rc != 0:
                print(f"FAIL nv_ranks: emu exit {rc}", flush=True)
                return rc
            shots = sorted(out_dir.glob("s[0-9][0-9][0-9][0-9].png"))
            if len(shots) != len(name_batches):
                print(f"FAIL nv_ranks: got {len(shots)}/{len(name_batches)} shots", flush=True)
                return 3
            # Build zoomed contact sheets of ALL 309 opponent names for visual QA!
            sheet_dir = SHEETS_EN / "nv_ranks"
            sheet_dir.mkdir(parents=True, exist_ok=True)
            make_sheet(shots, sheet_dir / "sheet.png", cols=2, crop="48,10,308,148", zoom=2, max_tiles=8)
            print(f"ok nv_ranks: {len(shots)} batches", flush=True)
            return 0
        else:
            items = blocks[jname]
            # Pack strings.bin and ids.txt (with hex IDs so strview.lua logs `TEXT <hex_id>`!)
            bin_path = out_dir / "strings.bin"
            ids_path = out_dir / "ids.txt"
            header_size = 4 + 4 * len(items)
            offsets, body = [], bytearray()
            for _, _, raw in items:
                offsets.append(header_size + len(body))
                body.extend(raw)
            with open(bin_path, "wb") as f:
                f.write(struct.pack("<I", len(items)))
                for off in offsets:
                    f.write(struct.pack("<I", off))
                f.write(body)
            ids_path.write_text("\n".join(hid for _, hid, _ in items) + "\n", encoding="utf8", newline="\n")
            frames = 2700 + len(items) * 20 + 200
            cmd = PY + [
                str(SCRIPTS / "emu.py"), str(EN_ROM),
                "--out", str(out_dir), "--debugger",
                "--script", str(ROOT / "tools/debug/strview.lua"),
                "--var", f"VIEW_BIN={str(bin_path.resolve())!r}",
                "--var", f"VIEW_IDS={str(ids_path.resolve())!r}",
                "--frames", str(frames),
            ]
            rc = run_cmd(cmd, out_dir / "tour.log", timeout=300)
            if rc != 0:
                print(f"FAIL {jname}: emu exit {rc}", flush=True)
                return rc
            shots = sorted(out_dir.glob("s[0-9][0-9][0-9][0-9].png"))
            if len(shots) != len(items):
                print(f"FAIL {jname}: got {len(shots)}/{len(items)} shots", flush=True)
                return 3
            print(f"ok {jname}: {len(shots)} strings", flush=True)
            return 0

    key_fn = None if force else (lambda n: f"{bin_hash}:{n}")
    marker_fn = None if force else (lambda n: COVER / n / ".done")
    res = run_pool(todo, run_job, workers=4, key=key_fn, marker=marker_fn)
    failed = [k for k, v in res.items() if v.startswith("FAIL")]
    if failed:
        print("cover failed:", {k: res[k] for k in failed})
        return False
    print(f"cover ok: {len(todo)} blocks")
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["maps", "scenes", "stress", "cover", "all"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jp", action="store_true", help="tour original JP disc (scenes mode)")
    ap.add_argument("--force", action="store_true", help="ignore cached .done markers")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()

    bin_hash = hashlib.sha1(EN_BIN.read_bytes()).hexdigest()[:16] if EN_BIN.exists() else "none"

    if a.mode in ("maps", "all"):
        build_maps()

    if a.mode in ("scenes", "all"):
        base = scene_frames()
        names = a.names or list(SCENES.keys())
        for jp_flag in ([True] if a.jp else ([False, True] if a.mode == "all" else [False])):
            tag = "jp" if jp_flag else bin_hash
            mroot = (QA / "tour_jp") if jp_flag else COVER
            key_fn = None if a.force else (lambda n: f"{tag}:{n}")
            marker_fn = None if a.force else (lambda n: mroot / n / ".done")
            res = run_pool(names, lambda n: run_scene(n, jp_flag, base), workers=a.jobs,
                           key=key_fn, marker=marker_fn)
            failed = [k for k, v in res.items() if v.startswith("FAIL")]
            if failed:
                sys.exit(f"scenes ({'jp' if jp_flag else 'en'}) failed: {failed}")
            print(f"scenes ({'jp' if jp_flag else 'en'}) ok: {len(names)}")

    if a.mode in ("stress", "all"):
        names = a.names or list(STRESS_CASES.keys())
        key_fn = None if a.force else (lambda n: f"{bin_hash}:{n}")
        marker_fn = None if a.force else (lambda n: COVER / n / ".done")
        res = run_pool(names, run_stress, workers=min(3, a.jobs), key=key_fn, marker=marker_fn)
        failed = [k for k, v in res.items() if v.startswith("FAIL")]
        if failed:
            sys.exit(f"stress failed: {failed}")
        print(f"stress ok: {len(names)}")

    if a.mode in ("cover", "all"):
        if not run_cover_blocks(a.names if a.mode == "cover" else [], a.force):
            sys.exit(1)


if __name__ == "__main__":
    main()
