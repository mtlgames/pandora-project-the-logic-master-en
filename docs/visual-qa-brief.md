# Visual-QA reviewer brief - Pandora Project: The Logic Master (PS1, SLPS-00347)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 tools/skill.py sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 tools/skill.py inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible (except decorative mech camouflage art `UTEC051` if visible on a 3D model);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- Name Entry (`SC06`) has 5 tabs (`A`, `a`, `0`, `♥`, `OK`) with the two kana tabs intentionally removed (D10), and the symbol grid's comma/apostrophe keys `,` `'` replacing `、` `。`;
- original developer Latin abbreviations and spellings preserved verbatim (D11), such as `ATM`, `AP`, `APFSDS`, `HP`, `CPU`, `LMS`, `SYS`, `E-BAT`, `M-BAT`, `R-CARD`, `MACHEVNTBL`, and `COLOR CONTROLE` on the leftover debug menu (`SC29`);
- `SC29` (`DEBUG FRENDS`) is a leftover developer debug menu unreachable in normal gameplay;
- string-viewer (`strview`) sheets display raw script strings inside Training Lesson 1's full-width box (300 px) to verify glyph rendering and encoding of every string ID; judge glyph corruption, garbage, Japanese, or broken breaks, not the surrounding Training background or missing dynamic number sprites in `SC07` `(   )` slots (which the Logic Editor fills at runtime);
- `SC07` command templates intentionally leave blank space inside `(   )` where the Logic Editor draws live numeric/register values;
- three opponent dock names (`     XX`, `     X`, `     V` in `RANK01:EVE19`, `RANK03:EVE05`, `RANK03:EVE10`) preserve the original Japanese's five leading spaces to centre those short mystery names in the ranking/versus boxes;
- the Match Options `#01..` list is the BGM music selector (it has no detail/briefing view);
- `ANM` unit cards (e.g. `Bioweapon Matter D9`, `Vig 2`) intentionally leave a blank second line under the unit title when the chassis has no special movement subtitle, matching the original Japanese layout;
- stress saves (`stress_widest`, `stress_mission`) intentionally fill name slots with 17-19 consecutive `W`s (`WWWW...`) to stress-test maximum rendered width; the proportional `W` glyph is 7px ink + 1px advance gap (8px total).

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
