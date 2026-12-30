# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translation and graphics redraws are next. The marker width gate passed.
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
- **Next (phase 6):** Use `tools/windows.py` assignments and `docs/boxes.tsv` for batches. Include 1,953
  IDs and preserve the 292 data rows. The JSON box hints are still the original table names. Plan SC07
  operand spacing, CLUT runs, icons and SC12 byte budgets before dispatch. Follow the skill for graphics,
  glossary, translation and independent reviews. The normal build still stages the original tree.
- **Open bugs:** none.
- **Not checked:** GUI keyboard input, full string coverage and translated gameplay. The marker tour
  samples each window. Recheck actual name lengths, palette changes and memory use after insertion.
- **Waiting on the user:** nothing.
