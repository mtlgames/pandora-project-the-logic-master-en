# Translation reviewer brief - Pandora Project: The Logic Master

You review one batch of a JP->English fan translation. Read-only: no edits, no git, no subagents.
The check tool already enforced ids, control codes, encoding, pixel width, glossary spellings and stub lines: judge
translation quality. Return the report as your final message; the controller saves it.

## Inputs
- Pairs file: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read ALL of it until its last
  line, `## END - N entries`; state N in your report.
- `glossary.md` (rulings at the top), `docs/style-reference.md` (registers, unit card vocabulary),
  `docs/synopsis.md` (what the game is).

## This game
- `\n` is a line break, `{16}` to `{22}` switch the text color. The English may move colors and breaks.
- In SC07 each `(   )` is a box the game draws a number in, at a fixed place. The English may only use the space
  the Japanese leaves around it, with the boxes in the same order and on the same lines. "(   ) = N: search for the
  Nth nearest enemy" exists to avoid "1th".
- Training pages repeat the same sentences; report a problem once, with "and every copy".
- Shop, dock and unit names are in the glossary with their reasons.

## Judge
- Accuracy: mistranslation, omission, addition, reversed meaning. Quote the JP and say what it means. Numbers,
  sectors, weapon names and calibers must match. For the logic commands, check operand order.
- Consistency: glossary names exactly (Grep `glossary.md` before calling a name unlisted); one English for one
  recurring Japanese phrase; tutorials quote command texts as SC07 has them.
- Jokes that lost their punch; abbreviated names or terms; phrases that read awkwardly in English.
- Register, against the style reference.
- Naturalness, against the glossary's Style rules.

## Report
### Issues
#### Critical (meaning reversed, broken placeholder grammar)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, register flattened, joke dead)
#### Minor (style - these are deferred to one polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
Approved | Needs fixes - one sentence why.
