# First leads from setup (phase 1 starts here)

Seen while setting up. "Seen" means read directly from the unpacked files or a boot; everything else is a guess.

- Seen: EXE `SLPS_003.47` loads at 0x8013A000, size 0x63800, entry 0x8016EB04, stack 0x801FFF00 (PCSX-Redux boot log).
- Seen: a Shift-JIS scan with a kana filter over the raw (not decompressed) files found only a few hits in
  `EVE/ENI/ENDING14.NXT`, `BIN/B03.NXT` and `BIN/B00.NXT`, and they read as noise. So the text is not plain Shift-JIS in
  those files. **Guess:** a custom code = font cell encoding, possibly with compression on top.
- Seen: the EXE names its files (`grep '\\'` in its strings): `\DAT\SC%02d`, `\EVE\RANK%02d\EVE%02d.DAT`,
  `\TRA\TRA%02d.DAT`, `\BIN\B00-B07.NXT`, `\EVE\*RANK.NXT`, `\EVE\ENI\ENDING%02d.NXT`, `\SHI\SHI%03d\SUNIT%03d.NXT`.
- Seen: `EVE/RANK00/EVE00.DAT` and `BIN/B00.NXT` start with a table of ascending 32-bit offsets.
- **Guess:** `DAT/SCxx.DAT` and `TRA/TRAxx.DAT` hold scripts as 16-bit codes mixed with single bytes (`TRA00.DAT` from
  0x04 repeats `1C xx 02 1C 39 02`, `3F 5F`, `0A`).
- **Guess:** `.NXT` files are graphics with `.PAL` palettes; the font may be in one of `BIN/B0x.NXT`.
- Seen: one movie, `STR/MOVIE000.STR` (the intro). Whether it has voices is not checked.
- Seen: the menu after the title shows a small pixel font of kana and icons beside a portrait
  (`tools/routes/boot.txt` ends there); the title logo is already in English.
