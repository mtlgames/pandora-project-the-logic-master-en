# Inserting the English text

`tools/insert.py` (called by `tools/build.py`) writes it; `tools/textfmt.py` turns `en` into records and enforces
every limit below. `insert.plan` records each write with its original and new bytes. `tools/verify.py` reads the
built disc back:

- `tools/romdiff.py` on every decoded file: every changed byte is one of the recorded writes (a name write is the
  name and its NUL, a packet write is its 2 or 4 bytes), every write is there, none overlap;
- the CD table is derived again from the clean EXE and both ISO directories, all 927 records;
- each engine patch is compared with the literal bytes in `tools/required.py`, so a dropped patch fails;
- only the four control codes, every English string reachable through its script's own pointers;
- no text record or opponent name draws a Japanese cell (unused index-zero sentinels and blanks excepted);
- the movie's raw sectors and the audio tracks are unchanged, and the polish list is ticked.

`tests/test_english.py` builds the disc into a temporary folder, runs that readback, checks every string has a box
and that broken copies are refused. It is part of `tools/check.py`.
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
| `SC03` (`0x3943`), `SC12` (`0x2a27`) | first/second packet counts 250/250, 400/200 | both counts to 800 | full 20-unit dock + longest unit description (`ANM133`, 243 sprites) overflowed array 0 at 250 |
| `DAT/SC11.DAT` (`0x1601`, `0x1649`..`0x16A9`) | label origin x=52, title dx=104 | label origin x=46, suffixes +6, title dx=119 (x=165) | full glossary labels (`Event Battle wins, losses`, `Match Battle wins, losses`) clear 4-digit counts (`4999`) and `Record` centres dead-even (`121/121`) |
| `DAT/SC06.DAT`, `BIN/B00.NXT` | kana tabs, `、` `。` keys, fixed 12px cursor step (`0x1523`) | `name_entry.patch_script`, `name_entry.patch_keys` | D10; underline cursor reads proportional pixel width from unused bank-4 `reg[0x2b]` (`0x801D7446`) |
| `02:0e` (`0x80159214`..`0x80159444`) | redundant sign-ext in loop | writes rendered `$s1` width (or `0` when empty) to `0x801D7446` when `bank == 4` | Name Entry underline cursor tracks proportional English characters with zero drift |
| `DAT/SC16.DAT` (3 starter units), `MDL/U*/ANM000..149.DAT` (150 units) | `02:19` 0-based `SC14` Japanese default unit names | relocated English 0-based `SC14` names appended at EOF (`< 0x8000`) | newly created docks (`Dock Make`) and newly purchased units (`Shop -> Buy`) pre-fill English names instead of katakana |
| 36 `lui`/`addiu` pairs and 36 shifts (`insert.STRING_BASES`, `STRING_SHIFTS`) | 48 string registers of 16 bytes at `0x801D6EF0` | 32 bytes each at `0x80139A00` (`sll` 4 to 5, `sra` 12 to 11) | a 19-byte name and its NUL fit one register |
| `0x801647E0` (heap block map init) | clears blocks 0 to 0x253F | marks blocks 0x2534 to 0x253F used | reserves `0x80139A00`–`0x80139FFF` for the registers |
| 254-glyph lookup tables of every script | fullwidth glyphs | Latin, digit and punctuation cells get the English font's records, `、` becomes `,`, `。` becomes `'` | proportional names (02:0e reads each width) |

Heap left in the original (`tools/debug/pools.lua`): at least 477 KB in training and 194 KB in a live battle, so
these buffers fit.

## Findings

- **Verified:** names are copied with strcpy from their 20-byte slots into the string registers. In the original
  they are 16 bytes apart, so 16 characters or more run into the next register, and a live battle holds names in
  neighboring ones (registers 22, 23 and 24). Hence the move above. The 36 addressing sites are every `lui 0x801d`
  access in `0x801D6EF0`–`0x801D71EF`, and no code or data word points into `0x80138000`–`0x80139FFF`. With
  `tools/debug/names.lua` on the exchange, battle, versus, shop and formation routes, the 12 heap blocks stay
  reserved and only register code writes the new buffer (the BIOS does once before the game starts).
  `tests/test_english.py` runs the game's name copy with 15, 16 and 19 characters and a live neighbor.
- SC07 draws its values at fixed places: `textfmt.layout` puts the brackets around them. The value covers x+12 to
  x+48 of the Japanese `(`.
- With the English text the largest script files are SC17 (55,068 bytes), SC20 (53,518) and SC03 (52,965). All table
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
