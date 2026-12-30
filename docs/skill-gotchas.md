# Gotchas for the skill's retro

One line each: the reference file it belongs in, then the fact.

- `references/platform-ps1.md`: `fetch_emu.py mkpsxiso` unpacks into a versioned subfolder, so the tools are `tools/mkpsxiso/mkpsxiso-2.30-win64/{dumpsxiso,mkpsxiso}.exe`, not `tools/mkpsxiso/*.exe`.
- `references/emulator-qa.md`: with other programs at 100% CPU, every idle-priority `emu.py` run ends in exit 124, some as "the emulator froze: no CPU used for 180 s" (reads like a hang) and some as "got 0 s of CPU" (names the real cause). Measure the machine's load before suspecting the disc, the tracks or the build. Two back-to-back frozen boots plus `--selfcheck` retries cost 12 minutes; `--stall 45` finds it in one.
- `SKILL.md` §Step 0: context-mode trims any tool output above ~4 KB, so read `--help` and references in slices below that.
- `references/pipeline.md` §Extract: an EOF-only walker missed all 150 ANM unit descriptions. Scan even model directories for native sprite records and follow the VM operand to the table before the continuation code.
- `references/platform-ps1.md`: dumpsxiso names the audio exports WAV, while Track 01 lists DA files with LBAs on other tracks. Exclude those directory entries from a Form 1 text scan.
- `references/platform-ps1.md`: a scene can overflow its double-buffered GPU packet arrays even when each string fits its own sprite pool. Test simultaneous full-width rows and check the emulator log for excess unknown GPU words and GPU timeouts.
- `references/pipeline.md` §Width gate: the same tutorial table selected 8 or 13 lines through a VM jump table. Trace the dispatch and stress both branches. Check glyphs for identical bitmaps as well as missing characters.
