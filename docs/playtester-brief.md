# Playtester brief - Pandora Project: The Logic Master

You play a translated PS1 build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (`build/pandora_en.cue`), a session dir of your own (`work/playtest/<ch>`), and a goal.
- Your session is already initialized at step 0000 with a verified start state and `--bios` saved in `SESSION/bios.txt`
  (and `--sav` copied into `SESSION/card.mcd` where used). Start by reading `SESSION/0000.png`, then send presses!
- Turn budget (default 40–60 calls). Stop at the goal or the budget, whichever comes first.
- Read `glossary.md` (binding names/terms) and `docs/visual-qa-brief.md` (standing non-bugs, e.g. D10 kana tabs
  removed in Name Entry, D11 original Latin abbreviations like `ATM`, `AP`, `APFSDS`, `HP`, `CPU`, `LMS`, `SYS`,
  `E-BAT`, `M-BAT`, `R-CARD`, `COLOR CONTROLE` on the debug menu).
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION circle                   # press circle, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION down down circle --gap 20 --wait 90
python -X utf8 tools/skill.py play.py SESSION --wait 120               # wait for animation/fade/loading
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 90 --every 30
python -X utf8 tools/skill.py play.py SESSION --back 2                 # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it.
- PS1 buttons: `cross`, `circle`, `square`, `triangle`, `l1`, `r1`, `l2`, `r2`, `start`, `select`, `up`, `down`,
  `left`, `right`.
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- `--back` then a replay reuses step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `select`, `start`, then `--back` and
  take another path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question, a tutorial instruction that
  doesn't match the actual button or palette name on screen.
- Freezes, black screens, a cursor that doesn't move, input that does nothing, corrupted saved names after
  name entry -> reload.

## Genre notes (Pandora Project: The Logic Master, PS1)
- **Confirm = `circle`**, **Cancel / Back = `cross`** (Japanese PS1 standard).
  - Exception on Game Select (the first blue prompt after Title): **`circle`** loads a memory card dock, **`cross`**
    starts without loading (goes straight to Main Hub).
- **Operator Help = `r2`**: on Main Hub, submenus, and inside the Logic Editor palette picker, pressing `r2` opens
  the operator help panel (`SC00`) or the Palette Manual (`SC20`) for the highlighted item/palette!
- **Unit Info = `triangle`**: in Dock Control / Shop unit lists, `triangle` (or selecting a unit) shows its full
  unit card (`ANM*.DAT`).
- **Training Center (`TRA00`..`TRA08`)**: instructions tell you when to press `select` (switches between the
  instruction box and the Logic Editor grid) or `circle` (advances pages).
- **Battle HUD (`SC01`/`SC13`)**: during a live battle, `select` opens the Battle Control menu (view, status,
  memory, option, retire).
- **Name Entry (`SC06`)**: 5 tabs (`A`, `a`, `0`, `♥`, `OK`). Confirm a tab with `circle`, move inside the grid,
  confirm letters with `circle`, back out to tabs with `cross`, choose `OK` to finish.
- **Loading screens**: some transitions (`NOW LOADING`, memory card checks) take 120–240 frames; if a screen is
  loading or fading, call `--wait 120` before assuming a freeze.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.sstate`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: `blocker` (freeze, can't progress), `text` (Japanese, overflow, garbage,
wrong name), `wording` (reads badly, misleading).
If you found zero issues, write `None.` under `### Issues`.
### Notes
Controls and screens learned, and what you verified cleanly.
