# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool is next; phase 1 (research and recon) is done. No build yet.
- **Done:**
  - Phase 0: repo wired, tools fetched, emulator self-check passed, `tools/routes/boot.txt` boots to Game Select.
  - Phase 1: full verified recon in `docs/re/` (`overview.md`, `exe-cd.md`, `text.md`, `graphics.md`). Prior work: none.
    No compression anywhere. Text lives in two formats: (1) 114 self-contained string tables at EOF of 24 `DAT/SC*.DAT`
    and 9 `TRA/TRA*.DAT` files (1,819 strings total, 8-byte native-VWF `(u,v,w,h,tpage,clut)` records, 4 control codes
    `00/01/02/03`, 5 table-ref opcodes `02:00/04/05/0e/17`); (2) 87 `EVE/RANK00–04/EVE*.DAT` files (87 dock names + 222
    unit names in 1-byte `SC14.DAT` encoding). Critical engine findings: retail EXE uses a hardcoded 927-entry BCD MSF
    LBA + size table (`0x80180958`–`0x801844B8`) that must be updated on ISO rebuild; sprite Pool 3 (`02:00` with
    `pool_type==0`) is capped at 24 glyphs (`0x80159D70: ori $a0, 0x360`) and needs raising in Phase 5. Graphics survey:
    all UI menus/banners/title/HUD/credits (`SC21–24`) and intro movie (`MOVIE000.STR`, instrumental audio only) are
    already English; only the 2 font sheets (`BIN/B01.NXT[1],[3]`) and optional name-entry kana tabs (`B00[13],[14],[16]`)
    contain Japanese. Leftover debug menu found in `DAT/SC29.DAT` (`DEBUG FRENDS`).
- **Next (phase 2):** build the debug tool (`tools/debug/warp.lua`, `tools/debug/scenes.tsv`) to reach every `SCxx`,
  `TRAxx`, tournament/mission screen, ending (`SC21–24`), and string viewer from a cold boot (`scene_states.py regen`).
  Check `DAT/SC29.DAT` (`DEBUG FRENDS`) and the script-load state variable in RAM.
- **Open bugs:** none.
- **Not checked:** keyboard input in the emulator's GUI window (unattended run).
- **Waiting on the user:** nothing.
