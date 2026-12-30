"""Play a sequence of keys at fixed intervals from a warp state and log text draws."""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from build import CUE, ROOT
from skill import SKILL


def run(args, case):
    name, scene, *keys = case.split(":")
    dest = args.out / name
    sequence = ";".join(f"6 {k};{args.delay - 6} -" for k in keys)
    command = [sys.executable, "-X", "utf8", Path(SKILL) / "scripts/emu.py", args.rom,
               "--state-in", args.states / (scene + ".sstate"), "--out", dest,
               "--debugger", "--script", "tools/debug/measure.lua",
               "--route-str", "5 -;" + sequence, "--shot-every", str(args.delay)]
    p = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace")
    if p.returncode:
        print(p.stdout[-800:], p.stderr[-400:])
        p.check_returncode()
    lines = (dest / "log.txt").read_text(encoding="utf8").splitlines()
    print(name, [l for l in lines if "DRAW" in l][:8], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", nargs="+", help="label:scene:key:key:...")
    parser.add_argument("--states", default=Path("work/states"), type=Path)
    parser.add_argument("--rom", default=CUE, type=Path)
    parser.add_argument("--out", default=Path("work/qa/measure"), type=Path)
    parser.add_argument("--delay", default=75, type=int)
    opts = parser.parse_args()
    with ThreadPoolExecutor(3) as workers:
        list(workers.map(lambda case: run(opts, case), opts.cases))
