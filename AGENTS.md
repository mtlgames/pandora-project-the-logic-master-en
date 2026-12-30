# Pandora Project: The Logic Master (PS1, SLPS-00347) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<SKILL_DIR>/SKILL.md`; `python tools/skill.py` prints the directory holding its SKILL.md). Read it before ROM, text or QA work.

## Commands (run from repo root, in Git Bash)
- Once per clone: `git config core.hooksPath tools/hooks`
- Build:    `python -X utf8 tools/build.py`  -> `build/pandora_en.cue` + `.bin` (checks the dump, stages `work/tree/` + `work/layout.xml` if present, inserts `script/` via `tools/insert.py`). `--check` reads the disc back (`tools/verify.py`); `--identity` tests a fresh unpack/repack.
- Check:    `python -X utf8 tools/check.py`  (tests + lint, side by side; the pre-commit hook runs this)
- Extract:  `python -X utf8 tools/extract.py --check` (original disc coverage + byte roundtrips, see `docs/re/extraction.md`). Use `--dump` to create missing script files only.
- Marker:   `python -X utf8 tools/marker.py --check` (isolated build, smoke, cold boots, pixel comparisons and width gate). Use `tools/windows.py` assignments and `docs/boxes.tsv` limits for translation. See `docs/re/marker.md`.
- Text:     `python -X utf8 tools/batches.py check|lint|fit|fix|pairs|chapters` (markup and limits: `tools/textfmt.py`). Reviews by codex: `tools/review.py pairs|story`. What the English build must patch: `docs/re/insertion.md`; name entry without kana: `tools/name_entry.py`.
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/pandora_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (before phase 3, on the original disc: the `--smoke` command in `docs/status.json` phase 0)
- Warp:     `python -X utf8 tools/skill.py emu.py "rom/Pandora Project - The Logic Master (Japan).cue" --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='name'" --frames 2400 --sheet` (39 scenes: `tools/debug/scenes.tsv`; regen all + saves: `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom "rom/Pandora Project - The Logic Master (Japan).cue" --warp tools/debug/warp.lua --out work/states --jobs 3 --resume --sav-cases "work/saves/*.mcd" --sav-route "600 -;6 start;114 -;6 start;114 -;6 start;114 -;6 start;114 -;6 start;114 -;6 start;600 -;8 circle;180 -;8 circle;180 -;8 circle;360 -" --sav-flag 0x801D8360=0x01`; save editor: `tools/debug/save.py`; string viewer: `tools/debug/strview.py`; never ask the user to play to a scene)
- Release:  `python -X utf8 tools/release.py` (patch + verify; never publish without the user; written in phase 9)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/Pandora Project - The Logic Master (Japan).cue` (14 tracks: 1 data, 13 CD audio; gitignored; SHA-1 of every track in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: this repo's own PCSX-Redux in `tools/pcsx/` (release `qa-3`, https://github.com/mtlgames/pcsx-redux/releases/download/qa-3/pcsx-redux-qa-f22bab49-win64.zip); BIOS SCPH-5500 in `tools/bios/`. Also in `tools/`: mkpsxiso v2.30, armips v0.11.0, xdelta3 v3.1.0. All gitignored: `fetch_emu.py pcsx|psx-bios|mkpsxiso|armips|xdelta3`; URLs in each `SOURCE.txt`.
- Unpacked disc: `work/tree/` + `work/layout.xml` (`dumpsxiso`). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`. Gotchas: `docs/skill-gotchas.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- The machine is shared: emulators run at idle priority, so `exit 124` with "0 s of CPU" means starved by other programs, not a broken build. Rerun when the CPU is free.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
