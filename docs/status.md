# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build is next; phase 2 (debug tool) is done. No build yet.
- **Done:**
  - Phase 0: repo wired, tools fetched, emulator self-check passed, `tools/routes/boot.txt` boots to Game Select.
  - Phase 1: full verified recon in `docs/re/` (`overview.md`, `exe-cd.md`, `text.md`, `graphics.md`). Prior work: none.
    No compression anywhere. Text lives in two formats: (1) 114 self-contained string tables at EOF of 24 `DAT/SC*.DAT`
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
- **Next (phase 3):** Identity build — write `tools/build.py` (starting with `tools/check_rom.py`, packing `work/tree/` via
  `mkpsxiso` using `work/layout.xml` and updating the 927-entry CD LBA/size table in `SLPS_003.47` when needed) and an
  identity test proving an unedited unpack/repack produces a byte-identical disc image to `rom/`.
- **Open bugs:** none.
- **Not checked:** keyboard input in the emulator's GUI window (unattended run).
- **Waiting on the user:** nothing.
