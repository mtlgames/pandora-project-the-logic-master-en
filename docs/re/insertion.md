# Inserting the English text

`tools/insert.py` (called by `tools/build.py`) writes it; `tools/textfmt.py` turns `en` into records and enforces
every limit below. `tools/verify.py` reads the built disc back: no write outside the ranges listed here, only the
four control codes, every English string reachable through its script's own pointers, audio untouched.
Records that stay as shipped (SC29 debug menu) get a drawn 12px blank for each `01`, which is now 4px.
All 22 routes of `tools/debug/marker_tour.py --english` boot without GPU errors.

## Engine changes the text relies on

EXE file offset = address - 0x80139800.

| Where | Original | Change | Why |
|---|---|---|---|
| `0x80158268` | `andi $v0, $t3, 0xff` (width of the last glyph) | `ori $v0, $zero, 4` | a space (01) is 4px and costs no sprite or packet |
| `0x80159CA4` | `ori $a0, $zero, 0x2a30` (300 sprites) | `0x3f48` (450) | long pages need more than 300 glyphs (`textfmt.MAX_SPRITES`) |
| `0x80159D70` | `0x360` (24 sprites) | `40*36` | Pool 3 labels |
| `SC08` bank 2 at `0x3453` | packet counts 450 1000 50 5 5 5 | second count to 1400 | the training page and the editor draw together |
| `DAT/SC06.DAT`, `BIN/B00.NXT` | kana tabs, `、` `。` keys | `name_entry.patch_script`, `name_entry.patch_keys` | D10 |
| 254-glyph lookup tables of every script | fullwidth glyphs | Latin, digit and punctuation cells get the English font's records, `、` becomes `,`, `。` becomes `'` | proportional names (02:0e reads each width) |

Heap left in the original (`tools/debug/pools.lua`): at least 477 KB in training and 194 KB in a live battle, so
these buffers fit.

## Findings

- **Verified** (logged with `tools/debug/names.lua`): names are copied with strcpy from their 20-byte slots into the
  string registers at `0x801D6EF0`, 16 bytes each, and drawn right after. A 19-character name runs into the next
  register. The exchange and versus screens copy one name at a time and draw it once, so nothing visible is
  overwritten there. **Guess** for the other screens: check every one that shows a long name.
- SC07 draws its values at fixed places: `textfmt.layout` puts the brackets around them. The value covers x+12 to
  x+48 of the Japanese `(`.
- With the English text the largest script files are SC17 (54,907 bytes), SC20 (53,274) and SC03 (52,950). All table
  starts and lengths stay under 64 KB.
- Three SC11 counters are blank in English (`batches.BLANK_ENGLISH`): one space, no sprite.

## Bytecode seen in SC06

Read from the disassembly of the tab menu and proved by the edits in `tools/name_entry.py`. Words are little-endian.

| Bytes | Meaning |
|---|---|
| `10 addr` | goto |
| `16 addr bank` / `17` | call / return |
| `1c addr` | go on in a sprite script |
| `1d` | end |
| `3f r value` | register = value |
| `40 r value` | register += value (signed) |
| `44 a b` | register a = register b |
| `45 3f value`, `41 r cond`, `3f addr` | compare register r with value, branch (cond 0: equal) |
| `7c 00 table` | jump through a table of addresses, index in register 0 |
| `1f r mask mask addr` | branch on pad buttons |
| `51 x y`, `52 w h`, `59 u v` ×4 | sprite position, size, texture corners |
