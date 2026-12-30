# Save file layout (`BISLPS-00347DOCKFILE` on PS1 Memory Card `.mcd`)

Verified by MIPS disassembly of `SLPS_003.47` (`0x8015C13C` save dock, `0x8015C278` load dock, `0x8015D044` copy to RAM, `0x80164DB0`–`0x8016550C` ranking/magic check) and game-written card dumps.

## PS1 Memory Card (`.mcd`, 131,072 bytes = 16 blocks × 8,192 bytes)
- Block 0 (`0x0000`–`0x1FFF`): header frame (`MC`, 128 B) + 15 directory entry frames (`slot = 1..15`, 128 B each at `slot * 0x80`).
  - Directory entry `+0x00`: `0x51` (in-use first block)
  - Directory entry `+0x0A` (20 B): ASCII filename `BISLPS-00347DOCKFILE`
  - Directory entry `+0x7F` (1 B): XOR checksum of bytes `0x00..0x7E`
- Data block (`slot * 0x2000`, 1 block = 8,192 B):
  - `+0x000` (128 B): PS1 save title frame (`SC\x11\x01ＰＡＮＤＯＲＡ　ＰＲＯＪＥＣＴ　ＤＯＣＫ` + CLUT)
  - `+0x080` (128 B): 16×16 4bpp save icon
  - `+0x100` (1,280 B written = 10 × 128 B frames; **first `0x4C0` = 1,216 B loaded into `0x801D8360`**): raw `Dock` struct.
  - **No in-file checksum.** Validity is checked solely by the magic word `0x000004C2` at `Dock + 0x4BC` (`0x801654CC`).

## `Dock` struct (`0x4C0` = 1,216 bytes; RAM `0x801D8360` 1P, `0x801D8820` 2P)
Identical layout to Entry 0 of `EVE/RANK00–04/EVE*.DAT`.

| Offset | Size | Type | Meaning |
|---|---:|---|---|
| `+0x000` | 2 | `u16` | Active/registered flag (`1` = active, `0` = unregistered) |
| `+0x002` | 20 | `char[20]` | Dock name (1-byte `SC14` encoding, NUL-terminated, max 19 chars) |
| `+0x016` | 40 | `u16[20]` | Owned unit model IDs (`0..149`, `0xFFFF` = empty slot) |
| `+0x03E` | 10 | `u16[5]` | Active battle formation (slot indices `0..19` into owned units, `0xFFFF` = empty) |
| `+0x048` | 10 | `u16[5]` | Team unit levels / costs |
| `+0x052` | 126 | `u8[126]` | Per-unit camo/color & logic slot bindings |
| `+0x0D0` | 480 | `20 × 24 B` | Logic program names / references |
| `+0x2B0` | 400 | `20 × 20 B` | Individual unit names (1-byte `SC14` encoding, NUL-terminated) |
| `+0x44C` | 2 | `u16` | Money (`0..32000`, capped at `0x7D00` in `0x80153474`) |
| `+0x44E` | 2 | `u16` | Event Battle total count (`stat[0]`) |
| `+0x450` | 2 | `u16` | Event Battle wins (`stat[1]`) |
| `+0x452` | 2 | `u16` | Event Battle losses (`stat[2]`) |
| `+0x454` | 2 | `u16` | Match Battle total count (`stat[3]`) |
| `+0x456` | 2 | `u16` | Match Battle wins (`stat[4]`) |
| `+0x458` | 2 | `u16` | Match Battle losses (`stat[5]`) |
| `+0x45A` | 2 | `u16` | Clears / mission counter (`stat[6]`) |
| `+0x462` | 2 | `u16` | Current Event Battle tier (`0`=Local, `1`=Domestic, `2`=World, `3..10`=Mission stages 1..8) |
| `+0x464` | 2 | `u16` | Player entry ID in ranking ladder (`19` for tiers `0..2`, `0xFFFF` for Mission tiers `3..10`) |
| `+0x466` | 2 | `u16` | Selected opponent / current mission index (`0xFFFF` = none) |
| `+0x468` | 2 | `u16` | Entry count in current ladder (`20` for tiers `0..2`; `{3:5, 4:5, 5:2, 6:1, 7:1, 8:2, 9:1, 10:1}` for Missions) |
| `+0x46A` | 40 | `u16[20]` | Ranking ladder team IDs (`0..19`, unused `0xFFFF`) |
| `+0x492` | 40 | `u16[20]` | Ranking ladder points (`105, 100, ..., 10`, unused `0xFFFF`) |
| `+0x4BC` | 4 | `u32` | Magic version word (`0x000004C2`) |
