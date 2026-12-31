"""Text reviews by the project's review agent (docs/decisions.md D8), with the brief and everything it needs inline.

    python -X utf8 tools/review.py pairs [CHUNK ...]    split work/review/rest.txt (batches.py pairs --rest) by script
                                                        into work/review/<chunk>.txt and review them. Apply fixes with
                                                        batches.py fix FILE --since work/review/rest.txt
    python -X utf8 tools/review.py story [CHAPTER ...]  story pass over work/qa/story/chapters (batches.py chapters)

Reports go to work/review/<chunk>.report.md and work/qa/story/reports/<chapter>.md. Up to 4 reviewers run at once.
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
AGENT = os.environ.get("REVIEW_AGENT", "codex")
PAIRS = ROOT / "work/review"
CHAPTERS = ROOT / "work/qa/story/chapters"
CHUNKS = {"logic": r"SC(07|08|13|20)", "event": r"SC17|RANK", "training": r"TRA", "units": r"U\d", "menus": r"SC"}


def split():
    """Write the chunk files; returns the names of those with entries."""
    text = (PAIRS / "rest.txt").read_text(encoding="utf-8").split("## END")[0]
    found = {name: "" for name in CHUNKS}
    for section in re.split(r"^(?=## )", text, flags=re.M)[1:]:
        found[next(n for n, pattern in CHUNKS.items() if re.match(pattern, section[3:]))] += section
    for name, body in found.items():
        count = len(re.findall(r"^>> ", body, re.M))
        (PAIRS / f"{name}.txt").write_text(f"{body}## END - {count} entries\n", encoding="utf-8", newline="\n")
    return [name for name, body in found.items() if body]


def review(brief, text, out):
    docs = [brief, "docs/style-reference.md", "docs/synopsis.md", "glossary.md"]
    parts = ["Follow the first document. Everything it names is below: don't open files or run commands."]
    parts += [f"===== {d} =====\n{(ROOT / d).read_text(encoding='utf-8')}" for d in docs]
    parts.append(f"===== {text.name} =====\n{text.read_text(encoding='utf-8')}")
    out.parent.mkdir(parents=True, exist_ok=True)
    run = subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "review_agent.py"), AGENT, "--out", str(out)],
                         input="\n\n".join(parts), encoding="utf-8", capture_output=True)
    print(out.relative_to(ROOT).as_posix(), "ok" if run.returncode == 0 else run.stderr[-400:], flush=True)
    return run.returncode


def main():
    mode, names = sys.argv[1], sys.argv[2:]
    if mode == "pairs":
        found = split()
        jobs = [("docs/reviewer-brief.md", PAIRS / f"{n}.txt", PAIRS / f"{n}.report.md") for n in names or found]
    else:
        jobs = [("docs/story-reviewer-brief.md", p, CHAPTERS.parent / f"reports/{p.stem}.md")
                for p in sorted(CHAPTERS.glob("*.txt")) if not names or p.stem in names]
    with ThreadPoolExecutor(4) as pool:
        return max(pool.map(lambda job: review(*job), jobs), default=1)


if __name__ == "__main__":
    sys.exit(main())
