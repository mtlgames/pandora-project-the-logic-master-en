"""Resolve each extracted ID to its screen field. JSON box is the source table hint."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Large-page branches in each TRA bank's 7c 0a dispatch (other indices use 8 rows).
LONG_PAGES = ((0, 3), (0, 3), (0, 3), (0, 3), (0, 3, 20), (0, 2, 12),
              (0, 2, 20, 21), (0,), (0, 6))


def group(key):
    stem, table, row = key.split(":")
    if stem.startswith("RANK"):
        return "eve_dock" if row == "dock" else "eve_unit"
    t, i = int(table[1:]), int(row[1:])
    if stem.startswith("TRA"):
        return "training" if i in LONG_PAGES[int(stem[3:])] else "instruction"
    if stem.startswith("ANM"):
        return "unit_info"
    if stem == "SC03":
        if i == 1:
            return "formation"
        if i in (7, 8):
            return "logic_file"
    if stem == "SC07":
        if t < 4:
            return "command"
        if t < 8:
            return "register"
        if i < 16:
            return "sensor"
        if i < 20:
            return "direction"
        if i == 20:
            return "direction_label"
        return "sector_label" if i in (33, 34, 47) else "sector"
    if stem == "SC08":
        if t == 0 or i in (5, 6):
            return "lesson"
        if i < 5:
            return "mode"
    if stem == "SC09" and i in (1, 2):
        return "logic_load"
    if stem == "SC11":
        if i == 23:
            return "record_title"
        if 2 <= i <= 10:
            return "record"
        if i < 15 or i in (21, 22):
            return "record_suffix"
    if stem == "SC12" and (t or i in (2, 3)):
        return "shop"
    if stem == "SC13":
        if t == 1:
            return "diagnostic"
        return "logic_name" if i == 4 else "page"
    if stem == "SC15":
        return "result" if i < 4 else "result_suffix"
    if stem == "SC17" and t:
        if t < 21:
            return "briefing"
        return "mission" if t >= 24 else "ranking"
    if stem == "SC18" and (t != 2 or i < 2):
        return "map" if t == 0 else "music"
    if stem == "SC19" and t == 3:
        return "target"
    if stem == "SC20":
        return "help"
    if stem in ("SC21", "SC22", "SC23", "SC24"):
        return "credits"
    if stem == "SC29":
        if i == 0:
            return "cursor"
        if i in (1, 2):
            return "debug_menu"
        if i == 3 or 30 <= i <= 34:
            return "debug_settings"
        if i > 34:
            return "debug_mode"
    return "operator"


def boxes():
    result = {}
    for line in (ROOT / "docs/boxes.tsv").read_text(encoding="utf8").splitlines()[1:]:
        name, wrap, width, shot, note = line.split("\t")
        result[name] = int(width), int(note.split()[0]), shot
    return result


def is_data(e):
    """Retain blank cells, credit spacing and unused index-zero sentinels."""
    return not e["jp"].strip() or e["id"] in ("SC03:t0:s0", "SC11:t0:s0", "SC11:t0:s1")


def assignments(e):
    """All screen limits for one source row, independent of translation progress."""
    if not is_data(e):
        name = group(e["id"])
        yield e["id"], name
        if name == "eve_dock":
            yield e["id"] + "#2", "eve_vs"
