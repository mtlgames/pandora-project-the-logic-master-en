"""Unit tests for tools/debug/strview.py string table parser across all unpacked script files."""
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import strview  # noqa: E402


def test_parse_all_script_tables():
    tree = ROOT / "work/tree"
    if not (tree / "DAT/SC00.DAT").exists():
        pytest.skip("unpacked work/tree not present")
    files = sorted((tree / "DAT").glob("SC*.DAT")) + sorted((tree / "TRA").glob("TRA*.DAT"))
    total_tables = 0
    total_strings = 0
    for f in files:
        tables = strview.parse_string_tables(f.read_bytes())
        total_tables += len(tables)
        total_strings += sum(len(entries) for _, entries in tables)
    # Verified Phase 1 totals (docs/re/text.md): 114 tables, 1,819 strings across 33 text-bearing files
    assert total_tables == 114
    assert total_strings == 1819
