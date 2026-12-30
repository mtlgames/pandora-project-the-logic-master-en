"""check.py: the repo's one-command check (the pre-commit hook runs it). Exit 0 only when every part passes.

Parts run side by side because none depends on another; each part's output is printed whole when it ends:
- rom:   the dump matches rom.sha1 (skipped, and said so, on a clone without rom/)
- tests: pytest over tests/; with a dump, tests/test_english.py builds the English disc into a temporary folder,
         runs tools/verify.py on it (readback, write audit, required patches, Japanese cells, polish list), checks
         every string has a box, and checks that broken copies are refused
- extract: original disc coverage and script source roundtrips
- text:  tools/batches.py check + lint, once that file exists (phase 6)
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def parts():
    if any((ROOT / "rom").glob("*.bin")):
        yield "rom", PY + ["tools/check_rom.py"]
        yield "extract", PY + ["tools/extract.py", "--check"]
    else:
        print("SKIP rom: no dump in rom/")
    if any((ROOT / "tests").glob("test_*.py")):
        # no:faulthandler: unicorn (tests/test_english.py) handles its own access violations on Windows, and the
        # handler would print a stack for each.
        yield "tests", PY + ["-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:faulthandler", "tests"]
    else:
        print("SKIP tests: none yet")
    if (ROOT / "tools/batches.py").exists():
        yield "text-check", PY + ["tools/batches.py", "check"]
        yield "text-lint", PY + ["tools/batches.py", "lint"]


def run(part):
    name, cmd = part
    r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                       errors="replace")
    return name, r.returncode, r.stdout.strip()


def main():
    todo = list(parts())
    failed = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name, code, out in pool.map(run, todo):
            print(f"{'ok  ' if code == 0 else 'FAIL'} {name}" + (f"\n{out}" if code or name == "tests" else ""))
            if code:
                failed.append(name)
    if failed:
        sys.exit("check failed: " + ", ".join(failed))
    print("check ok")


if __name__ == "__main__":
    main()
