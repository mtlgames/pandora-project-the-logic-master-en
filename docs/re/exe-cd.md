# Executable, RAM map, CD loader, and free space

All addresses are **verified** by MIPS disassembly of `work/tree/SLPS_003.47` (`disasm.py`) and cross-checked against `rom/Pandora Project - The Logic Master (Japan) (Track 01).bin`.

## PS-X EXE header (`SLPS_003.47`)
- File size: `0x64000` (409,600 B) = `0x800` header + `0x63800` payload.
- Load address (`T_ADDR`): `0x8013A000` (`armips` `.open` base: `0x80139800`).
- Entry (`PC0`): `0x8016EB04`. Stack (`SP`): `0x801FFFF0`.
- RAM-to-file offset: `file_off = ram_addr - 0x80139800`.

## RAM map (verified)
| RAM range | Size | Purpose |
|---|---|---|
| `0x80000000`–`0x8000FFFF` | 64 KB | PS1 BIOS kernel |
| `0x80010000`–`0x80139FFF` | 1,220,608 B (`0x12A000`) | Custom bitmap heap: `0x2540` (9,536) × 128-byte blocks. Allocator `0x8016489C`, free `0x8016481C`, bitmap at `0x801D409C`–`0x801D65DC`, cleared at boot by `0x801647E0`. The English build reserves its last 12 blocks (`0x80139A00`–`0x80139FFF`) for the string registers. |
| `0x8013A000`–`0x8013B3FF` | 5 KB | Read-only strings (file path templates, SDK messages) & switch jump tables |
| `0x8013B400`–`0x8017FDE7` | ~281 KB | MIPS game + PsyQ SDK code |
| `0x8017FDE8`–`0x8019D7FF` | ~121 KB | Initialized data: VM opcode tables, save headers, hardcoded CD file table (`0x80180958`–`0x801844B8`) |
| `0x8019D800`–`0x801Fxxxx` | BSS | Globals: sprite pools (`0x8019D5B8`–`0x8019D614`), heap bitmap (`0x801D409C`), 1-byte string slots (`0x801D6EF0`), VM regs (`0x801D71F0`), `CdlFILE` (`0x801D8348`), path scratch (`0x801D8CE0`) |
| `0x801FFFF0` | — | Stack top |

## Hardcoded CD LBA & size table (CRITICAL — verified)
The retail game **does not** call `CdSearchFile` at runtime. Instead:
- `0x80145B10(category, index)` dispatches via a 16-entry jump table at `0x8013A130` to index into 16-byte file records spanning `0x80180958`–`0x801844B8`.
- Each 16-byte record:
  ```c
  struct FileEntry {
      uint32_t mode;      // 3 = retail CD read (0 = dev host read via 0x801415b0)
      uint32_t name_ptr;  // optional ASCII name pointer in EXE, or 0
      uint32_t size;      // sector-aligned byte size ((file_size + 2047) & ~2047);
                          // exception: STR/MOVIE000.STR stores frame count 0x6B8 (1720)
      uint8_t  min, sec, frame, track; // BCD CdlLOC MSF (LBA = (m*60+s)*75 + f - 150)
  };
  ```
- At `0x80145F38`, the loader copies `min/sec/frame/track` and `size` directly into the global `CdlFILE` at `0x801D8348`. Callers (e.g. `0x8013BF84`, `0x8014CAE8`) then `malloc(size)` via `0x8016489C` and stream directly from that MSF via `0x801416D4`.
- **Verification:** All **927** entries (`w0 == 3`) in `0x80180958`–`0x801844B8` match their exact Track 01 ISO9660 LBA and sector-aligned byte size (with `MOVIE000.STR` at `0x80182378` storing frame count `1720`).
- **Build requirement:** Any rebuild that moves a file's LBA or changes its sector count **must** patch the matching `FileEntry` records in `SLPS_003.47` from the rebuilt ISO's ISO9660 directory tree.

### Table ranges by folder
| EXE RAM range | Entries | Files |
|---|---|---|
| `0x80180958`–`0x80180B28` | 27 | `DAT/SC00.DAT` .. `DAT/SC29.DAT` (note: slots 26–28 are zeroed) |
| `0x80180B38`–`0x80180BF8` | 13 | `MAP/MAP00.DAT` .. `MAP/MAP12.DAT` |
| `0x80180C18`–`0x80182238` | 353 | `MDL/U000/ANM000.ANM` .. `MDL/U140/MDL149.MDL` + `O0/`, `O1/` |
| `0x80182258`–`0x80182358` | 16 | `SND/VAB/*`, `SND/SEQ/*` |
| `0x80182378` | 1 | `STR/MOVIE000.STR` (`size` = `0x6B8` frames) |
| `0x80182398`–`0x80182788` | 64 | `UTEX/NO00/UTEC000.BIN` .. `UTEX/NO60/UTEC063.BIN` |
| `0x801827A8`–`0x80182818` | 8 | `BIN/B00.NXT` .. `BIN/B07.NXT` |
| `0x80182838` | 1 | `EVE/ENI/ENDMASK.NXT` |
| `0x80182848`–`0x80182878` | 4 | `BIN/*.PAL` |
| `0x80182888`–`0x801828D8` | 6 | `EVE/ENI/ALLEND.PAL` + `EVE/*RANK.NXT` |
| `0x801828F8`–`0x80183248` | 150 | `MDL/U000/ANM000.DAT` .. `MDL/U140/ANM149.DAT` |
| `0x80183268`–`0x80183BB8` | 150 | `SHI/SHI000/SUNIT000.NXT` .. `SHI/SHI140/SUNIT149.NXT` |
| `0x80183BD8`–`0x80183D48` | 22 | `MDL/EFE/*` |
| `0x80183D68`–`0x80184408` | 103 | `EVE/RANK00..04/EVE*.DAT` (87) + `EVE/ENI/ENDING00..15.NXT` (16) |
| `0x80184428`–`0x801844A8` | 9 | `TRA/TRA00.DAT` .. `TRA/TRA08.DAT` |

## Memory card headers in EXE (untouchable magic / already English)
- `0x80180368`: `SC\x11\x01ＰＡＮＤＯＲＡ　ＰＲＯＪＥＣＴ　ＤＯＣＫ` (fullwidth Shift-JIS)
- `0x80180468`: `SC\x11\x01ＰＡＮＤＯＲＡ　ＰＲＯＪＥＣＴ　ＬＯＧＩＣ・` (fullwidth Shift-JIS)
- `0x80180580`–`0x801805DD`: Shift-JIS fullwidth `　`, `０`–`９`, `Ａ`–`Ｚ` lookup table
- `0x801805E0`: `BISLPS-00347DOCKFILE` (save filename — **never modify**)
- `0x801805F8`: `BISLPS-00347P` (logic save filename prefix — **never modify**)

## Free space candidates in EXE
Zero-filled spans `>= 256 B` in `SLPS_003.47` (**guess** — verify no `lui`/pointer xrefs and trap-test before using):
- `0x8019B514`–`0x8019C57C` (4,200 B, file `0x61D14`–`0x62D7C`)
- `0x8019C748`–`0x8019CB60` (1,048 B, file `0x62F48`–`0x63360`)
- `0x8019D533`–`0x8019D800` (717 B, file `0x63D33`–`0x64000`)
- `0x80196844`–`0x80196B00` (700 B, file `0x5D044`–`0x5D300`)

Note: Because the text engine natively supports variable-width glyph quads (`w` per glyph), minimal or no new code is expected—the main EXE patch needed is likely a 1-instruction immediate raise for sprite Pool 3 (`0x80159D70`, see `text.md`), plus updating the CD LBA/size table.
