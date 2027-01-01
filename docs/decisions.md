# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 come from the harness prompt that starts every unattended run (the owner's standing answers).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-31 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-31 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-31 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-31 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first; the owner gave no other ruling. |
| D5 | 2026-12-31 | Graphics text left in Japanese | none (default), list | None: translate titles, menus, banners and cards. The original Japanese logo stays only if the game has no official English version. |
| D6 | 2026-12-31 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint. |
| D7 | 2026-12-31 | Saves, memory cards or savestates the user already has | - | None: build the debug tool as usual. |
| D8 | 2026-12-31 | Review agent for independent reviews | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py` (the harness's setting wins over this file). |
| D9 | 2026-12-31 | How far a run goes | - | Commit and push to main at each phase end. Never run `gh release create` or change the repo's visibility: the run ends at a built and verified release zip. |
| D10 | 2026-12-31 | Kana keyboards in the name entry (the agent's default under D5; the owner may overrule it) | keep the tabs, redraw their grids, remove the tabs | Removed. D5 leaves no graphics in Japanese, and names typed in kana would need Japanese glyphs beside the English font. A, a, 0, symbols and OK remain, and the keys `、` `。` type `,` and `'`. |
| D11 | 2026-12-31 | Latin text of the original (ATM, AP, APFSDS, HP, CPU, LMS, the debug menu's "CONTROLE"), flagged by a reviewer (the agent's default) | expand or correct it, keep it | Kept as the developers wrote it. D4 is about abbreviations a translator would add. |
| D12 | 2027-01-01 | Publish v1.0 | - | The owner asked to publish and then clean up: repo made public under `mtlgames`, release v1.0. D10 and D11 shipped as the agent's defaults, listed in both READMEs; the owner has not ruled on them. |
