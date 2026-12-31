# Gotchas for the skill's retro

One line each: the reference file it belongs in, then the fact.

- `references/platform-ps1.md`: `fetch_emu.py mkpsxiso` unpacks into a versioned subfolder, so the tools are `tools/mkpsxiso/mkpsxiso-2.30-win64/{dumpsxiso,mkpsxiso}.exe`, not `tools/mkpsxiso/*.exe`.
- `references/emulator-qa.md`: with other programs at 100% CPU, every idle-priority `emu.py` run ends in exit 124, some as "the emulator froze: no CPU used for 180 s" (reads like a hang) and some as "got 0 s of CPU" (names the real cause). Measure the machine's load before suspecting the disc, the tracks or the build. Two back-to-back frozen boots plus `--selfcheck` retries cost 12 minutes; `--stall 45` finds it in one.
- `SKILL.md` §Step 0: context-mode trims any tool output above ~4 KB, so read `--help` and references in slices below that.
- `references/pipeline.md` §Extract: an EOF-only walker missed all 150 ANM unit descriptions. Scan even model directories for native sprite records and follow the VM operand to the table before the continuation code.
- `references/platform-ps1.md`: dumpsxiso names the audio exports WAV, while Track 01 lists DA files with LBAs on other tracks. Exclude those directory entries from a Form 1 text scan.
- `references/platform-ps1.md`: a scene can overflow its double-buffered GPU packet arrays even when each string fits its own sprite pool. Test simultaneous full-width rows and check the emulator log for excess unknown GPU words and GPU timeouts.
- `references/pipeline.md` §Width gate: the same tutorial table selected 8 or 13 lines through a VM jump table. Trace the dispatch and stress both branches. Check glyphs for identical bitmaps as well as missing characters.
- `references/translation.md` §Review: with a templated script (150 unit cards, tutorials that repeat 69 sentences) one author with phrase tables and a generator beat translator agents: every copy is identical, and a reviewer's fix to one phrase reaches all of them.
- `references/translation.md` §Review: `pairs --rest` works as the only batch review of a small game. Split it by `## file` section and send the parts to parallel reviewers; `fix --since work/review/rest.txt` still guards the lines.
- `assets/batches.py`: `check` calls a trailing one-word line a stub, so a wrapper needs a pass that narrows the paragraph until the last line has two words.
- `references/graphics.md` §Survey: a survey that says "keep the kana tabs, optional" is a waiver the owner didn't give. The menu was plain bytecode: six same-size edits and five texture rows removed the tabs.
- `assets/batches.py`: `qa_gate.py check` compares the story chapters with the manifest only, so a script line edited after `chapters` kept its old verdict and the phase 6 check passed. `lint` here renders the chapters again and compares (`stale_chapters`); the asset needs the same.
- `assets/batches.py`: `kind()` counts ・ as katakana, so `has_term` missed a glossary name beside one (ドライアード in チーム・ドライアード). Treat ・ as a separator.
- `references/translation.md` §Review: with 4 reviewers at once one `codex` run died with "memory allocation of 536870912 bytes failed" (exit 3221226505) and wrote no report; the old report stays on disk, so check the exit code and rerun that chapter alone.
- `references/translation.md` §Review: each story re-review finds new Minor notes. Fix Important ones, batch the cheap Minors once, then waive the rest in `polish.md`.
- `references/pipeline.md` §Checks: a verifier that allows byte ranges per file passes a build with a patch left out. Record each write's old and new bytes, run `romdiff.check` on every file, and pin engine patches literally.
- `references/emulator-qa.md`: unicorn (MIPS, Windows) raises access violations it handles itself; pytest's faulthandler prints each, so run with `-p no:faulthandler`. kseg0 addresses reach physical memory: map from 0.
- `references/emulator-qa.md`: on PCSX-Redux, `PCSX.getRegisters().GPR.n.*` returns signed 32-bit integers (negative for `0x80xxxxxx` RAM pointers), so range checks and pointer subtraction must wrap with `% 0x100000000`; also avoid 32-bit FNV multiplication by `16777619` in Lua doubles (exceeds 2^53) — use a small multiplier like `131`.
- `references/emulator-qa.md`: `qa_gate.py init` snapshots `git ls-files`; stage any newly added QA runner scripts before the final `qa_gate.py init` (or list them in `--ignore`), otherwise committing them makes `qa_gate.py check` flag the build stale.
