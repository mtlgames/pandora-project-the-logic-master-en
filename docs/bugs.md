# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2026-12-31 playtest - pandora_en.cue sha1 3774e4096625
Evidence: `work/playtest/ch1_menus-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in build 8ea015f7) step 0022-0024 - text - Name Entry (SC06) - underline input cursor drifts progressively to the right of the typed text because the cursor still advances at the original fixed-width 12px step while typed characters render proportionally (~6-7px wide), leaving a widening blank gap (~25px after 5 characters) that looks like trailing spaces - `Test9      _` (Fixed: `02:0e` writes exact rendered pixel width to unused bank-4 `reg[0x2b]` and `SC06@0x1523` reads it; verified cold-boot under `--debugger` in `work/playtest/verify_fix_cursor/typed.png` and `verify_fix_shop/hihat.png`.)

## 2026-12-31 playtest - pandora_en.cue sha1 3774e4096625
Evidence: `work/playtest/ch2_logic-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] waived: original game behavior (D11) - step 0035 - wording - SAVE prompt (after Logic End) - "Old" is ambiguous on a Save menu alongside "New" and "No Save"; it is not immediately clear whether it means "Overwrite" an existing logic slot or keep the old version (budget reached before selecting it to check its sub-prompt) - "New" / "Old" / "No Save" (Pre-rendered English button graphics shipped in original `BIN/B00.NXT`.)

## 2026-12-31 playtest - pandora_en.cue sha1 3774e4096625
Evidence: `work/playtest/ch4_events-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] waived: original game behavior - step 0013 - text - Battle Control / 1P Unit Selector (`ch4_events/0013.png`) - The first letter `U` of the unit name overlaps the left purple border frame of the dark-blue name box (drawn flush on column 0 of the outer border instead of padded inside the interior like `Normal` on `0016.png` or `PANDORA` on `0007.png`) - "UNIT1" (Verified identical on the unmodified Japanese disc in `work/playtest/_jp_ch4_0013/final.png`: original `SC13@0x0D83` draws at `x=0`.)

## 2026-12-31 playtest - pandora_en.cue sha1 3774e4096625
Evidence: `work/playtest/ch5_units-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in build 8ea015f7) step 0019 - text - Unit Shop (SC12) / Name Entry - Default pre-filled unit name when registering a newly purchased unit (Hopebeck) is still in Japanese katakana instead of English "Hopebeck" - "ホープベック" (Fixed: swept whole disc for `02:19` 0-based `SC14` default names and relocated all 150 `ANM000..149.DAT` default unit names + all 3 `SC16.DAT` starter unit names to English; verified cold-boot under `--debugger` in `work/playtest/verify_fix_shop/hopebeck.png`.)
- [x] (fixed in build 8ea015f7) step 0023 - text - Unit Shop (SC12) / Name Entry - Default pre-filled unit name when registering a newly purchased unit (Hi-Hat) is still in Japanese katakana instead of English "Hi-Hat" (systematic across purchased units; pressing OK registers the unit with the Japanese name) - "ハイハット" (Fixed across all 150 `ANM*.DAT` units and all 3 `SC16.DAT` starter units, verified in `tools/verify.py` and `tests/test_english.py`.)
