"""Cold boots on the marker disc, or on the English one (--english: shots in work/qa/tour/). Run a subset with
positional route names."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from marker import QA, IMAGE, PY
from build import ROOT
from save import fix_dir_xor

# Start after WARP. Keys 75 frames apart, @ captures just before the next input.
ROUTES = {
    "train": ("train_00", 400, "@page circle @second"),
    "hub": ("main_hub", 200, "r2 @help"),
    "dock": ("dock_control_1p", 220, "circle triangle @info"),
    "battle": ("battle_live", 220, "select circle - circle - circle - circle - circle - @memory"),
    "edit": ("logic_edit", 280, "@grid circle circle circle circle @command right circle right circle @sensor"),
    "shop": ("unit_shop", 300, "cross down down circle @list"),
    "record": ("record_card", 280, "circle circle @table"),
    "brief": ("event_mission_brief", 260, "@page"),
    "exchange": ("unit_exchange", 240, "circle @names"),
    "credits": ("ending_local", 460, "@roll"),
    "help": ("logic_edit", 280, "circle circle circle r2 @page"),
    "match": ("match_options", 280, "circle cross circle @maps cross down circle @music"),
    "local": ("event_local", 280, "@table up circle circle - - - @versus"),
    "mission": ("event_mission", 280, "@table"),
    "target": ("test_fight", 280, "@table"),
    "result": ("battle_result", 160, "@stats"),
    "debug": ("debug_menu", 280, "@menu down down down down down down circle @settings"),
    "formation": ("dock_control_1p", 220, "right circle @list"),
    "files": ("dock_control_1p", 220, "right right circle circle circle - - - - - - @list"),
    "load": ("logic_load", 260, "circle - - - - - - @list"),
    "move": ("logic_edit", 280, "circle circle down down down circle right right right circle circle circle @sector"),
    "rotate": ("logic_edit", 280, "circle circle down down down circle right right right right circle circle circle @sector"),
}


def logic_card(path):
    """One logic program in a new card. No player save required."""
    card = bytearray(131072)
    card[:2] = b"MC"
    fix_dir_xor(card, 0)
    for i in range(1, 16):
        a = i*128
        card[a] = 0xA0
        card[a+8:a+10] = b"\xff\xff"
        fix_dir_xor(card, i)
    card[128] = 0x51
    card[133] = 0x20
    card[138:158] = b"BISLPS-00347PLOGIC01"
    fix_dir_xor(card, 1)
    card[8192:8196] = b"SC\x11\x01"
    card[8448:8456] = b"LOGIC01\0"
    path.write_bytes(card)


def tour(name, image=IMAGE, out=QA):
    scene, start, sequence = ROUTES[name]
    base = {line.split()[0]: int(line.split()[2]) for line in
            (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf8").splitlines()
            if line and not line.startswith("#")}
    actions, shots = [], []
    for key in sequence.split():
        if key != "-":
            actions.append(f"{start}:{key}")
        if key.startswith("@"):
            shots.append(key[1:])
            start += 5
        else:
            start += 75
    if name == "train":
        shots.append("list")
    dest = out / name
    for shot in shots:
        (dest / (shot + ".png")).unlink(missing_ok=True)
    cmd = PY + ["tools/skill.py", "emu.py", image, "--out", dest, "--script", "tools/debug/warp.lua",
                "--var", f"SCENE='{scene}'", "--var", f"FOLLOW='{' '.join(actions)}'",
                "--frames", str(base[scene]+start+40)]
    if name == "exchange" and image == IMAGE:
        names = [line.split("\t")[3] for line in (QA / "text.tsv").read_text(encoding="utf8").splitlines()[1:3]]
        cmd.extend(["--var", f"TEST_DOCK='{names[0]}'", "--var", f"TEST_UNIT='{names[1]}'"])
    if name == "battle":
        cmd.extend(["--debugger", "--script", "tools/debug/measure.lua"])
    if name in ("files", "load"):
        card = out / (name + ".mcd")
        card.parent.mkdir(parents=True, exist_ok=True)
        logic_card(card)
        cmd.extend(["--sav", card])
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace")
    missing = [shot for shot in shots if not (dest / (shot + ".png")).exists()]
    log = (dest / "emulator.log").read_bytes() if (dest / "emulator.log").exists() else b""
    if b"GPU timeout" in log or log.count(b"unknown GPU data word") > 1 or b"read from unknown address" in log:
        print(name, "GPU or invalid address errors", flush=True)
        return False
    if p.returncode or missing:
        print(name, "missing", missing, p.stdout[-600:], p.stderr[-600:], flush=True)
        return False
    print(name, " ".join(shots), flush=True)
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--english", action="store_true", help="tour build/pandora_en.cue")
    opts = parser.parse_args()
    target = (ROOT / "build/pandora_en.cue", ROOT / "work/qa/tour") if opts.english else (IMAGE, QA)
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(lambda n: tour(n, *target), opts.names or ROUTES))
    sys.exit(0 if all(results) else 1)
