# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator is next. `build/pandora_en.cue` holds the whole English script and boots.
- **Done:**
  - Phase 0: repo wired, tools fetched, emulator self-check passed, `tools/routes/boot.txt` boots to Game Select.
  - Phase 1: full verified recon in `docs/re/` (`overview.md`, `exe-cd.md`, `text.md`, `graphics.md`). Prior work: none.
    Initial inventory (extended in phase 4): (1) 114 self-contained string tables at EOF of 24 `DAT/SC*.DAT`
    and 9 `TRA/TRA*.DAT` files (1,819 strings total, 8-byte native-VWF `(u,v,w,h,tpage,clut)` records, 4 control codes
    `00/01/02/03`, 5 table-ref opcodes `02:00/04/05/0e/17`); (2) 87 `EVE/RANK00–04/EVE*.DAT` files (87 dock names + 222
    unit names in 1-byte `SC14.DAT` encoding). Hardcoded 927-entry CD LBA/size table (`0x80180958`–`0x801844B8`) in EXE;
    sprite Pool 3 (`02:00`, `pool_type==0`) capped at 24 glyphs (`0x80159D70: ori $a0, 0x360`).
  - Phase 2: complete debug tool in `tools/debug/`:
    - `tools/debug/warp.lua` + `tools/debug/scenes.tsv`: 39 scenes covering every text-bearing `SC*.DAT` (`SC00`, `SC03`
      1P/2P, `SC04`, `SC06`, `SC07`, `SC08`, `SC09`, `SC11`, `SC12`, `SC13`, `SC15`, `SC16`, `SC17` Local/Domestic/World/
      Mission + Mission Briefing, `SC18`, `SC19`, `SC20`, `SC21–24` all 4 endings + credits, `SC25`, `SC29` `DEBUG FRENDS`)
      and all 9 `TRA00–08.DAT` tutorials from cold boot, plus opt-in `GOD=1` and `FAST=1`.
    - `tools/debug/save.py` + `tools/debug/save_layout.md`: PS1 `.mcd` save editor for `BISLPS-00347DOCKFILE` (1,216-byte
      `Dock` struct, magic `0x04C2`, no in-file checksum; PS1 dir XOR maintained) + 4 verified fixtures in `work/saves/`
      (`base.mcd`, `rich_world.mcd`, `mission_stage1.mcd`, `max_names.mcd`).
    - `tools/debug/strview.lua` + `tools/debug/strview.py`: hooks `02:00` (`0x8015810C`) on `TRA00`'s dialogue box to
      render any string ID from any `SC*.DAT`/`TRA*.DAT` table with `TEXT <id>` coverage logs and contact sheets.
    - Verified `scene_states.py regen` exits 0: **43/43 ok** (39 cold-boot states + proof shots in `work/states/`, 4 edited
      `.mcd` saves boot-loaded cleanly to Main Hub with active Dock `0x801D8360=0x01`), zero duplicate pictures; `tools/check.py`
      passes (7 unit tests in `tests/test_save_editor.py`, `tests/test_strview.py`).
  - Phase 3: `python -X utf8 tools/build.py --identity` passed. A fresh unpack and repack matched all 14 tracks
    byte for byte (299,788,272 bytes, combined SHA-1 `18c05c459c3731d7317ecd56c778da406cf91503`). The single-BIN
    cue preserves all split-file track indexes and pregaps. The normal build staged `work/tree/` and `work/layout.xml`
    in a temporary directory and produced the same image. Cold boot reached Game Select (`work/qa/smoke/final.png`).
    `tools/check.py` passes 10 tests including identity and a one-sector expansion of SC00. The builder updates
    927 CD records from the ISO directory, preserving the movie frame count, and repacks if the table changed.
  - Phase 4: `python -X utf8 tools/extract.py --check` passed against the original disc. The 53 script JSON
    files have 2,245 text IDs (1,786 scene/training rows, 150 unit descriptions, 309 opponent names) plus
    33 font records marked as data. All 264 tables, 561 VM references and 1,827 name slots checked.
    The full scan found 150 embedded tables under `MDL/U*/ANM*.DAT` missed in phase 1. The viewer now handles
    these too (proof `work/qa/extract_unit/s0000.png`). See `docs/re/extraction.md`. All 21 tests pass.
  - Phase 5: `python -X utf8 tools/marker.py --check` passed. The isolated disc in `build/marker/`
    passed smoke and 22 cold-boot routes. All 40 window groups matched the expected pixels, including
    the 95 printable ASCII glyphs, both tutorial heights, ANM000, opponent names and a 36-sprite battle
    diagnostic. `boxes.py` reported 0 problems. All 26 tests passed. See `docs/re/marker.md` for the font,
    packet buffer fixes, calibration and translation constraints. Proofs live in `work/qa/marker/`.
  - Phase 6: `script/` has English for all 1,380 rows with Japanese, and for 48 rows without any (names such as
    `BattleLiner`, labels such as `no unit`), 1,428 in total. The other 817 rows hold no Japanese (credits, blanks,
    other English) and stay as shipped, `en` empty. `batches.py check` and `lint` report 0 problems: pixel widths,
    rows, sprite counts, SC07 parameter boxes (a dropped line too), name lengths, colors, glossary. `lint` also fails
    when the story chapters in `work/qa/story/` aren't today's script and synopsis. Codex reviewed every line, then each of the
    5 chapters of `docs/synopsis.md`; all verdicts are `ok` (`work/qa/story/`). Its remaining minor notes are in
    `docs/polish.md`. Graphics: the only Japanese ones were the name entry's kana tabs and two punctuation keys.
    `tools/name_entry.py` removes and redraws them (D10), seen working in the emulator on a test disc.
  - Phase 7: `python -X utf8 tools/check.py && python -X utf8 tools/build.py --check` passed. `tools/insert.py`
    writes the 1,428 English strings, the engine changes (4px space, 450-sprite pool, SC08 packets, proportional
    name glyphs), the font and the name entry. `tools/verify.py` reads the disc back: no write outside the allowed
    ranges, only control codes 00-03, every string reachable through its pointers, 13 audio tracks untouched,
    polish list ticked. The build passed the boot smoke test and all 22 routes of
    `marker_tour.py --english` without GPU errors (shots in `work/qa/tour/`). The polish pass was done and the
    five story chapters re-reviewed: all `ok`.
  - Phase 7 review findings (2 Critical/Important groups, all fixed): the 48 string registers moved to 32 bytes
    each in 12 reserved heap blocks, so 19-character names no longer overwrite the next register; `verify.py` audits
    every write with `romdiff.py`, rederives the CD table, compares the movie, pins each engine patch
    (`tools/required.py`) and rejects Japanese cells; `check.py` now builds and verifies the English disc
    (`tests/test_english.py`). Re-run: check and `build.py --check` pass (56 tests), all 22 English routes pass,
    BIN SHA-1 `c1d5d25ed80c56621dd27d341c146af3e30aaa22`. Savestates of older English builds are stale.
- **Next (phase 8):**
  1. Tour every changed screen with the debug tool (the 22 routes are a start: they show one box per group, not
     every string), sheets to read-only visual-QA reviewers (codex, `vqa.py`), `qa_gate.py check` on
     `work/qa/manifest.tsv`. Then `inkbox.py`, stress saves and `textcover.py` (SKILL.md phase 8).
  2. Look closely at: the palette help's long parameter lines (right edge of the SC20 window), the Training Center
     pages, long names (16 to 19 characters), the name entry on the English disc, the logic-chip screens.
  - Also a minor review note left open: `SC17:t0:s2` reads “no deployed units registered” (waived in
    `docs/polish.md`; a fix needs a new story verdict).
  - A script edit now needs a new story verdict (`batches.py chapters`, `qa_gate.py init`,
    `tools/review.py story CHAPTER`, `qa_gate.py verdict`), or `lint` and the pre-commit hook fail.
    Don't rerun `work/tl/gen.py`: it would write the phase 6 text back.
- **Open bugs:** none.
- **Not checked:** most strings have not been seen on screen. Also open: GUI keyboard input, full string
  coverage, and most screens with a 16 to 19 character name (exchange, versus and battle were run).
- **Waiting on the user:** nothing blocks. Two defaults the owner may want to overrule: the name entry lost its
  hiragana and katakana keyboards (D10), and Latin abbreviations of the original such as ATM and AP stay (D11).
