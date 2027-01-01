# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Done: v1.0 published 2027-01-01 (D12), https://github.com/mtlgames/pandora-project-the-logic-master-en/releases/tag/v1.0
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
  - Phase 8: built `tools/tour.py` (backed by `pool.py`), `tools/debug/cover.lua`, `tools/debug/nameview.lua`,
    `tools/debug/stress_tour.lua`, `docs/visual-qa-brief.md`, and 3 verified stress saves (`work/saves/stress_widest.mcd`,
    `stress_min.mcd`, `stress_mission.mcd`); added `build/strings.tsv` and `build/text.tsv` exports to `tools/build.py`.
    Independent visual QA (`vqa.py claude:claude-sonnet-5-6` paired with JP twins in `work/qa/sheets_jp/`) caught and
    we fixed: (1) `ANM133` truncated at 241 sprites on a full 20-unit dock (raised both `SC03` and `SC12` VM `05` packet
    counts to 800); (2) chevron-shaped `,` and `;` glyphs in `tools/vwf.py`; (3) `SC11` Record Card 4-digit overlap and
    off-centre title (shifted label origin `x=52 -> 46`, suffixes `+6`, title `x=165` -> `inkbox.py` exact `121/121` while
    keeping full glossary labels); (4) `SC20` palette help right-edge overflow & header centring (all lines `<=160px`,
    titles centred); (5) `TRA00..08` right-edge margins (`<=290px`), `TRA02` missing blank line, `TRA06` SELECT line break,
    and all 27 1-word orphan lines; (6) `SC07` direction spacing (`Front( 0)`..`Right( 6)`); (7) restored native 12×12
    English headers (`EDIT`/`COPY`/`PASTE`/`CUT`, `-START-`/`--END--` bars in `SC03`/`SC08`/`SC09`/`SC12`/`SC18`, 1,414
    translated entries total). Re-reviewed affected story chapters (`claude:claude-sonnet-5-6`, all 5 `ok`).
    Final gates: `qa_gate.py check` **76/76 sheets ok** (0 issues, 0 stale, 0 polish unticked), `textcover.py`
    **1,953/1,953 strings shown** (0 waived, 0 failing), `inkbox.py` `121/121`, `ocr_jp.py` 0 real Japanese,
    `tools/check.py` (56 tests) and `tools/build.py --check` + smoke pass. BIN SHA-1
    `5f4c360ec08a798b1d29fd276aff31e0570eb399`.
  - Phase 9:
    - Agent playtested all 5 chapters on the release candidate (`docs/playtester-brief.md`, `work/playtest/ch1_menus`..`ch5_units` + `ch4_ending`; reports exported to `docs/bugs.md`). Playtesting caught two real bugs and two original-behavior non-bugs:
      1. **Fixed:** all 153 `02:19` 0-based `SC14` default unit names (all 150 `MDL/U*/ANM000..149.DAT` Shop purchase defaults + all 3 `DAT/SC16.DAT` Dock Make starter units) were still Japanese katakana; swept the entire disc for `02:19` / 0-based `SC14` runs, relocated all 153 to English at EOF (`< 0x8000`) in `tools/insert.py`, verified in `tools/verify.py` and `tests/test_english.py`, and visually confirmed under `--debugger`.
      2. **Fixed:** `SC06` Name Entry underline cursor drifted right at a fixed 12px step over proportional English letters; patched `02:0e` (`0x80159214..0x80159444`, verified zero warnings with `armips -erroronwarning`) to store exact rendered pixel width `$s1` (or `0` when empty) into unused bank-4 `reg[0x2b]` (`0x801D7446`) and patched `SC06@0x1523` to read it (`tools/name_entry.py`, `tools/required.py`). Visually confirmed under `--debugger`.
      3. **Waived (original game behavior):** `SAVE: New / Old / No Save` (pre-rendered English buttons in `BIN/B00.NXT`, D11) and `SC13` Battle Control 1P unit selector `UNIT1` at `x=0` (confirmed identical on unmodified JP disc).
    - Full re-tour on final build `8ea015f7cf1edea1ca5cfd7a54248154d821de24` (42 scenes, 3 stress saves, 15 coverage blocks): 74/78 sheets carried pixel-identical; 2-pass visual QA (`vqa.py claude:claude-sonnet-5-6 --passes 2`) passed 4/4 updated sheets with 0 issues -> `qa_gate.py check` **78/78 ok**, `qa_gate.py scope` **0 scenes to re-tour**, `textcover.py` **1,953/1,953 shown**.
    - Committed 4 final-build page screenshots (`docs/screenshots/01-title.png`..`04-menu.png`), filled `README.md` + `docs/release/README.md`, and wrote `tools/release.py` (patches Redump Track 01 only so players keep their original `.cue` and Tracks 02–14 untouched).
    - `python -X utf8 tools/release.py --version 1.0 --force` passed every gate: `tools/check.py` (57 tests), `build.py --check`, smoke, `jp_left.py --sjis` (0 runs), both QA manifests (78/78 + 5/5 story), 4 page screenshots, `textcover.py` (1,953/1,953), `boxes.py` (0 problems), `polish.md` + `bugs.md` all ticked, README placeholders, `debug_off`, Track 01 extraction (`57,555,792` B, CRC32 `B1745B0A`, SHA-1 `f71e31f2c145adbdd364a2bac1fd8dc109b029e2`), xdelta3 (`307,477` B, SHA-1 `eea5c9a21f993b76861291c5c2f52430ab71b2dc`), byte-exact re-apply, `patchaudit.py` (`0.7 MB` carried, 0 original bytes), and `release/Pandora_Project_EN_v1.0.zip` (`311,981` B, the published copy is SHA-1 `4787bc9e8e35513c32a42a88a4071954c9dc5aea`; zip timestamps change it on every run, the patch's does not). Also verified cold-boot smoke on a clean Redump multi-track folder with only Track 01 patched.
- **Next:** Player bug reports (GitHub issues). The disk was cleaned with the skill's `clean.py` after publishing: fetch the tools and rebuild before further work. Never publish another release without the user (D9).
- **Open bugs:** none.
- **Not checked:** GUI keyboard input (headless PCSX-Redux only) and real PS1 hardware.
- **Waiting on the user:** nothing blocks. Two defaults the owner may want to overrule: the name entry lost its
  hiragana and katakana keyboards (D10), and Latin abbreviations of the original such as ATM and AP stay (D11).
