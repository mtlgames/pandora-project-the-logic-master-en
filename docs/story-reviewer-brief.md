# Story reviewer brief - Pandora Project: The Logic Master

You read one chapter of a JP->English fan translation straight through, in the order the player meets the screens,
judging what per-batch review (single lines, +-2 context) can't see. The game has no dialogue: a chapter is a set of
menus, a manual, a tutorial course, a mission campaign or a unit catalog.
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs
- Chapter file: every line of the chapter in order, `>> id | speaker | JP` / `EN`. Read ALL of it before judging,
  until you reach its last line, `## END - N entries`; state N in your report.
- `docs/synopsis.md`, `docs/style-reference.md` (registers), `glossary.md` (rulings at the top).

`\n` is a line break, `{16}` to `{22}` switch the text color. In SC07 each `(   )` is a box the game draws a number in
at a fixed place, so the English is written around it.

## Judge, across the whole chapter
- Continuity: each tutorial step, menu flow or briefing follows from the one before; setups and references back are
  kept; nothing gives a later reveal away early.
- A player who can't read Japanese could follow it: a tutorial step names the right palette, cell and command, and a
  menu says what a button does in the same words as the screen it opens.
- One voice per register, all chapter. Name the line where it drifts.
- Tone: the briefings' menace grows toward the end; the staff's jokes keep their punch.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, an instruction that fails)
#### Important (register drift, same thing called two names, setup dropped, joke dead)
#### Minor (deferred to the polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
