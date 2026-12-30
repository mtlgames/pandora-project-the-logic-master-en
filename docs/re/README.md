# Reverse-engineering notes

One file per subsystem (overview, EXE/CD loader, text engine, graphics survey). Every finding is marked **verified**
(with how it was proven) or **guess**.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [overview.md](overview.md) | game metadata, staff/publisher, prior-work search, disc & directory inventory | verified |
| [exe-cd.md](exe-cd.md) | `SLPS_003.47` header, RAM map, bitmap heap, hardcoded 927-entry CD LBA/size table, save headers, free-space candidates | verified (free-space candidates marked guess) |
| [text.md](text.md) | script VM, 8-byte native-VWF glyph strings, 4 control codes, 5 table-ref opcodes, sprite pool limits (incl. 24-glyph Pool 3), `EVE` 1-byte names & `SC14` table, all 36 script files | verified |
| [extraction.md](extraction.md) | JSON format, embedded unit descriptions in 150 ANM files, name fields, roundtrips and coverage scan | verified |
| [marker.md](marker.md) | English font, packet buffers, relocation, window assignments and marker tour | verified |
| [insertion.md](insertion.md) | what the English build must patch, name registers, byte budgets, VM opcodes of the name entry | mixed, marked per item |
| [graphics.md](graphics.md) | `.NXT` format, full static sweep of `BIN/`, `EVE/`, `SHI/`, `UTEX/`, `STR/MOVIE000.STR`, graphics-text survey | verified |
| [leads.md](leads.md) | initial Phase 0 notes | superseded by the 4 files above |
