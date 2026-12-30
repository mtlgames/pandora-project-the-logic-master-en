# Text engine, encoding, pointers, and text ranges

All format, opcode, and table findings below are **verified** by MIPS disassembly of `SLPS_003.47` and full parsing of all 36 `DAT/SC*.DAT` + `TRA/TRA*.DAT` files and all 87 `EVE/RANK*/*.DAT` files.

## Script VM overview
The game executes custom bytecode from `DAT/SC*.DAT` and `TRA/TRA*.DAT`, dynamically `malloc`'d into the `0x80010000` heap.
- Main opcode dispatch table: `0x8017FDE8` (241 entries, `0x00`–`0xF0`).
  - `0x00` (`0x80145F9C`): sub-opcode table `0x80180284`.
  - `0x01` (`0x80145FDC`): sub-opcode table `0x80180608` (172 entries).
  - `0x02` (`0x8014601C`): **text & display-list sub-opcode table `0x80180214` (85 entries)**.
- VM task struct (`$a0`): `0x54($a0)` = base pointer of loaded script buffer, `0x58($a0)` = PC offset, `0x16($a0)` = register bank index (128 B/bank in `0x801D71F0`), `0x70($a0)` = head of active glyph sprite chain.
- **No BIOS font calls** (`Krom2RawAdd` B0:51 is not linked). All text renders as GPU textured sprites from `BIN/B01.NXT[1]` and `BIN/B01.NXT[3]`.

## Format 1: Script string tables (`DAT/SC*.DAT` and `TRA/TRA*.DAT`)

The same table format also appears **inside** the 150 unit display scripts in `MDL/U*/ANM*.DAT`.
See [extraction.md](extraction.md) for the embedded pointers and continuation code.

### Container layout (verified: 0 trailing bytes across all 33 text-bearing SC/TRA files)
Every text-bearing `SC*.DAT` (24 of 27; `SC01`, `SC02`, `SC05` have 0 strings) and `TRA*.DAT` (all 9) places **1 to 32 consecutive string tables at the very end of the file**, immediately after the bytecode:
- **Offset table:** `(N + 1)` little-endian `uint16_t` offsets relative to the start of that table.
  - `offs[0] == (N + 1) * 2`
  - `offs[0] < offs[1] < ... < offs[N]`
  - `offs[N]` is the total byte length of the table (sentinel pointing to the next table or EOF).
- **Each string entry (`offs[i] .. offs[i+1]`):**
  - Byte 0: `uint8_t char_count` (skipped by the renderer at `0x80158110`; preserve accurate count on rebuild, capped at `0xFF` for tables like `SC14`).
  - Bytes `1..end`: stream of 4 control codes (**verified: zero other control codes exist across all 1,819 strings**):
    - `0x00 <u:u8> <v:u8> <w:u8> <h:u8> <tpage_idx:u8> <clut_idx:u8> 0x00` (8 bytes): emit a `0x24`-byte GPU sprite at `(x, y)` of size `w × h` with UV `(u, v)..(u+w, v+h)` from texture page `tpage_idx` (`0x0E` = `B01[1]`, `0x0F` = `B01[3]`) and CLUT `clut_idx` (typically `0x10` or `0x11`), then **advance `x += w + x_spacing`** (`0x8015824C`–`0x80158250`).
    - `0x01` (1 byte): space — `x += last_w + x_spacing` (`0x80158268`).
    - `0x02` (1 byte): newline — `x = start_x; y += last_h + y_spacing` (`0x80158280`).
    - `0x03` (1 byte): end of string (`0x80158294`).

### Native VWF capability (verified)
Because `02:00` (`0x8015803C`) and `02:0e` (`0x801591AC`) read `w` directly from each 8-byte glyph record, set the quad width to `w`, set `u1 = u + w`, and advance `x += w + x_spacing`, **the engine already supports proportional variable-width fonts with zero ASM changes**. Storing narrow English glyphs (e.g. 5–8 px wide × 12 px tall) in `B01.NXT[1]` or `[3]` and emitting their exact `w` byte gives ~1.8–2× horizontal capacity per line natively.

### Bytecode references to string tables (verified: 411 total across all 33 files)
Only **5 opcodes** read a `uint16_t` script-relative string-table offset (verified by auditing every `lw ?, 0x54(?)` in `SLPS_003.47` and matching all 114 tables):
| Opcode | Handler | Size | `tbl_off` byte offset | Purpose |
|---|---|---|---|---|
| `02:00` | `0x8015803C` | 12 B | `+8` (u16 LE) | Draw string `tbl[reg[+0xa]]` at `(x, y)` using Pool 3 (`+0xb == 0`) or Pool 2 (`+0xb != 0`) |
| `02:04` | `0x801583DC` | 13 B | `+9` (u16 LE) | Draw ASCII string from `0x801D6EF0[reg*16]` via font table `tbl[sub_off]` (Pool 1) |
| `02:05` | `0x80158694` | 16 B | `+12` (u16 LE) | Draw formatted integer from `0x801D6E88` via digit font table (Pool 0) |
| `02:0e` | `0x801591AC` | 13 B | `+9` (u16 LE) | Draw 1-byte encoded string from `0x801D6EF0[reg*16]` via 254-glyph table `tbl[sub_off]` (Pool 1) |
| `02:17` | `0x80159EB0` | 16 B | `+12` (u16 LE) | Draw formatted integer from VM register via digit font table (Pool 0) |

All 114 string tables either match one of these 5 opcodes or are one of 6 unreferenced duplicate font tables (`SC03@0xb041`, `SC10@0x23ed`, `SC12@0x80ff`, `SC16@0x3c68`, `SC16@0x416e`, `SC19@0x1cbc`).
- **Relocation rule:** Because table offsets are `uint16_t`, every table start in a script file must remain `< 0x10000`, and each table's sentinel length must remain `< 0x10000`. When any table grows/shrinks, rewrite the `tbl_off` field in every referencing `02:00`/`02:04`/`02:05`/`02:0e`/`02:17` opcode for all later tables in that file.

### Sprite pool glyph limits (`02:15`, `0x80159814` — CRITICAL, verified)
`02:15` allocates 4 pools of sprite arrays (`0x24` = 36 bytes per glyph):
| Pool | Used by | Allocation per slot | Max glyphs | Risk for English |
|---|---|---|---|---|
| Pool 0 | `02:05`, `02:17` (numbers) | `0x120` B | **8** | None (numeric) |
| Pool 1 | `02:04`, `02:0e` (names) | `0x360` B | **24** (also hard-capped at `0x18` in `02:0e` @ `0x80159400`) | Keep dock/unit/logic names `<= 19` bytes (20-byte field w/ NUL) |
| Pool 2 | `02:00` (`pool_type != 0`) | `0x2A30` B | **300** | Safe for dialogue/briefings/tutorials (verify longest English string `<= 300` glyphs) |
| Pool 3 | `02:00` (`pool_type == 0`) | `0x360` B | **24** (`0x80159D70: ori $a0, $zero, 0x360`) | **HIGH**: short JP labels/options can exceed 24 English chars! Raise `0x360` at `0x80159D70` in Phase 5 (e.g. to `0x900` = 64 glyphs). |

## Format 2: 1-byte encoded names (`EVE/RANK00–04/EVE*.DAT`)
- **87 files** (`RANK00`: 20, `RANK01`: 20, `RANK02`: 19, `RANK03`: 18, `RANK04`: 10).
- Pack format: ascending `uint32_t` offset table (`count = offs[0] / 4`).
  - Entry `[0]` (1,216 or 1,236 B): Opponent dock struct.
    - `e0 + 0x002` (20 B, NUL-terminated): **Opponent team/dock name** (87 strings).
    - `e0 + 0x2B0 + i*20` (`i = 0..19`, 20 B each, NUL-terminated): **Individual opponent unit names** (222 non-empty strings across all 87 files; unused slots have byte 0 = `0x00`, sometimes followed by stale bytes—never overwrite non-name bytes outside each 20-byte slot, and keep empty slots starting with `0x00`).
    - `e0 + 0x0D0`: ASCII logic program names (leave or check).
  - Entries `[1..K]` (6,208 B each): LMS logic programs starting with an ASCII name (all ASCII except 2 containing `0xFE` space).
- **1-byte character table (`0x01`–`0xFE`, verified verbatim from `DAT/SC14.DAT` `0x2A07`–`0x31F7`):**
  - `0x01`–`0x51` (81): `あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもらりるれろやゆよわをんっゃゅょぁぃぅぇぉーがぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ`
  - `0x52`–`0xA2` (81): `アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモラリルレロヤユヨワヲンッャュョァィゥェォーガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポ`
  - `0xA3`–`0xBC` (26): `ABCDEFGHIJKLMNOPQRSTUVWXYZ`
  - `0xBD`–`0xD6` (26): `abcdefghijklmnopqrstuvwxyz`
  - `0xD7`–`0xE0` (10): `0123456789`
  - `0xE1`–`0xFE` (30): `ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ+-*#$%()&!?、。．・：★♥　　` (`0xFD` and `0xFE` are spaces).
  - Note: Rendered via `02:0e` using the 254-glyph lookup table embedded in each script (`SC03`, `SC04`, `SC06`, `SC10`, `SC12`, `SC13`, `SC14`, `SC15`, `SC17`, `SC19`). Updating ASCII widths in those 254-glyph tables applies VWF to `EVE` and player-entered names automatically.

## Font sheets (`BIN/B01.NXT`)
- `B01[1]` (`tpage_idx = 0x0E`, 256×256 4bpp):
  - `y = 0..167` (rows 0–13, 12×12 cells, 20–21 cols/row): Hiragana, Katakana, `A-Z`, `a-z`, `0-9`, Roman numerals `Ⅰ`–`Ⅹ`, symbols, PlayStation button/arrow icons (`○△□×▲▼◀▶`), plus 3 extra kanji (`相迷彩`).
  - `y = 168..175`: 4×8 digits `0`–`9` in 3 color strips (white, gray, green) + 4×8 space at `u = 40`.
  - `y = 176..191`: 8×8 uppercase `ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789&!.,'()` (used by credits `SC21`–`SC24`).
  - `y = 192..207`: 12×16 7-segment digits `0`–`9`.
  - `y = 208..255`: **Unused free area (256×48 px)** (grid placeholder tiles).
- `B01[3]` (`tpage_idx = 0x0F`, 256×256 4bpp):
  - `y = 0..251` (21×21 = 441 cells of 12×12): Custom kanji set (363 distinct cells used in `SC`/`TRA`, another 46 in `ANM*.DAT`, mapped in `tbl/b01-3.txt`).

## Complete script file inventory (`DAT/SC*.DAT` & `TRA/TRA*.DAT`)
| File | Size (B) | Tables | Strings | Contents / Role |
|---|---:|---:|---:|---|
| `DAT/SC00.DAT` | 29,911 | 1 | 29 | Main hub / menu tooltips |
| `DAT/SC01.DAT` | 6,383 | 0 | 0 | No text (title/intro flow) |
| `DAT/SC02.DAT` | 4,018 | 0 | 0 | No text (flow/transition) |
| `DAT/SC03.DAT` | 47,859 | 5 | 61 | Dock control / unit inspection & 4 font tables |
| `DAT/SC04.DAT` | 21,288 | 3 | 8 | Unit exchange (1P/2P) + 2 font tables |
| `DAT/SC05.DAT` | 14,303 | 0 | 0 | No text (battle engine setup/control) |
| `DAT/SC06.DAT` | 15,468 | 2 | 17 | Name entry messages + 254-glyph font table |
| `DAT/SC07.DAT` | 40,390 | 11 | 176 | Logic editor — command/chip descriptions & parameters |
| `DAT/SC08.DAT` | 37,414 | 5 | 50 | Logic editor — palette/action lists & 3 font tables |
| `DAT/SC09.DAT` | 15,051 | 2 | 23 | Logic file load/select menu + ASCII font table |
| `DAT/SC10.DAT` | 11,235 | 3 | 13 | Logic memory card access + 2 font tables |
| `DAT/SC11.DAT` | 12,047 | 2 | 25 | Record card / stats labels + digit table |
| `DAT/SC12.DAT` | 35,761 | 5 | 180 | Unit Shop (27 UI strings + **150 unit names** + 3 font tables) |
| `DAT/SC13.DAT` | 41,394 | 5 | 47 | Battle HUD / status / debug labels + 3 font tables |
| `DAT/SC14.DAT` | 12,792 | 2 | 2 | Lookup font tables only (ASCII + 254-glyph table) |
| `DAT/SC15.DAT` | 10,783 | 3 | 8 | Battle result screen + 2 font tables |
| `DAT/SC16.DAT` | 16,972 | 3 | 37 | System / Memory Card dock utility + 2 font tables |
| `DAT/SC17.DAT` | 36,681 | 32 | 101 | Event Battle: UI (6), **18 mission briefings**, Local/Domestic/World opponent lists (57), Mission titles (18), 2 font tables |
| `DAT/SC18.DAT` | 10,174 | 3 | 33 | Match Battle options: **13 map names**, **12 BGM titles**, 8 option prompts |
| `DAT/SC19.DAT` | 9,898 | 4 | 14 | Test Fight: 2 prompts, **10 target names**, 2 font tables |
| `DAT/SC20.DAT` | 35,571 | 7 | 81 | Logic chip help / reference encyclopedia |
| `DAT/SC21.DAT` | 27,181 | 1 | 171 | Local Tournament ending + credits (**already English**, 8×8 font) |
| `DAT/SC22.DAT` | 27,245 | 1 | 171 | Domestic Tournament ending + credits (**already English**, 8×8 font) |
| `DAT/SC23.DAT` | 27,565 | 1 | 171 | World Tournament ending + credits (**already English**, 8×8 font) |
| `DAT/SC24.DAT` | 27,317 | 1 | 171 | Mission (True) ending + credits (**already English**, 8×8 font) |
| `DAT/SC25.DAT` | 8,688 | 1 | 18 | Title / Game Select & initial Memory Card prompts |
| `DAT/SC29.DAT` | 17,094 | 2 | 38 | **Leftover debug menu** (`DEBUG FRENDS`: Dock/Map/SEQ/DA/CRT controls) |
| `TRA/TRA00–08.DAT` | 180,820 | 9 | 174 | Training Center tutorials (9 lessons) |
