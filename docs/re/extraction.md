# Script extraction

Run `python -X utf8 tools/extract.py --check` from the repository root. It verifies the supported dump,
reads the ISO directory and the Mode 2 Form 1 data directly from Track 01, and compares the decoded source
with `script/*.json`. It works even when `work/tree` has been edited. Use `--dump` to create missing files.
Existing files are verified and never opened for writing. The default translation field is `--lang en`.

## Verified ranges

| Source | Files scanned | Tables | Records | Table bytes including offsets | VM pointer fields |
|---|---:|---:|---:|---:|---:|
| DAT/SC and TRA | 36 | 114 | 1,819 | 354,641 | 411 |
| MDL/U*/ANM*.DAT | 150 | 150 | 150 | 131,920 | 150 |

The first row includes 33 lookup records. The script has 1,786 scene and training rows, 150 unit description
rows and 309 opponent names, giving 2,245 independent text IDs. This includes English credits, blank tiles,
symbols, debug text and punctuation. Each ID stays independent even if its source repeats. Lookup tables
live in `tables[].lookup` with status `data`, outside the translation batches. SC14's 254-cell lookup
must decode to the save editor's exact alphabet. SC01, SC02 and SC05 have no tables.

Every table is rebuilt from the JP fields, including the glyph count, controls, sentinel and every LE16
record offset. Each table also records the absolute byte offset of each referencing VM operand in `refs`.
The five opcode forms in [text.md](text.md) account for 342, 30, 65, 18 and 106 operands respectively
in opcode order. In SC08 the 02:17 at 0x1bc6 contains bytes 02 0e at +3. Both patterns identify the
same field at 0x1bd2, so only the outer instruction owns it. The six previously identified unreferenced
font tables have empty reference lists.

### Embedded unit descriptions

A scan outside the SC/TRA text ranges found one table in every `MDL/Uxxx/ANMnnn.DAT` from 000 to 149.
These are separate from the `.ANM` files. Each 02:00 at 0x17d has a LE16 table address at 0x185, index
register 0x3f and pool selector 1 (Pool 2). The header is [4, size] and bytecode resumes at start + size
with 0x1c. **Preserve that continuation and its targets.** For longer English descriptions, a candidate
is to append a new table and retarget the operand, leaving the code in place. Verify the memory budget
and the live display before relying on this. An EOF-only parser missed all 150 records.

To see a source example in the training viewer, run
`python -X utf8 tools/debug/strview.py work/tree/MDL/U000/ANM000.DAT --all --out work/qa/extract_unit --state work/states/train_00.sstate`.
The proof frame `s0000.png` shows both weapon lines, colored labels and the star rating. This is a viewer
test. Phase 5 still needs to measure the actual unit information window.

### Fixed fields

All 87 EVE packs have one dock name and 20 unit slots apiece. Of the 1,740 unit slots, 222 are populated
and 1,518 start with NUL. Each name is re-encoded through its terminator and the original remainder of
the 20-byte slot is retained. Even 465 empty slots contain stale nonzero bytes after the terminator.
The 270 separate 6,208-byte program records have ASCII identifiers (two use FE for a blank) and stay intact.

## JSON and character tables

- One document per text-bearing SC/TRA file, group of ten ANM files, or EVE rank. IDs for sprite text
  match the viewer, e.g. `ANM000:t0:s0`. The table and string indices are zero-based. Each entry's
  `ptr` is the file offset of its table-relative LE16 index word and `offset` points to the count byte.
  Name IDs use rank, file and slot, with an absolute file offset and a 20-byte slot size.
- `jp` preserves whitespace. Literal backslash-n means opcode 02. A normal space in 12px text means 01,
  while a fullwidth space is a drawn tile. Small credits use drawn ASCII blanks. The leading count counts
  only sprite records. The final 03 is implicit. Each `runs` tuple gives the starting character index
  (a line break counts once), width, height and CLUT. Preserve the original runs for source validation.
  Reposition color changes for the target language when inserting. A zero `max` awaits measured limits.
- `tbl/b01-1.txt` and `tbl/b01-3.txt` are 12px grids in UV order. On sheet 3 only, ・ marks unused cells.
  All 409 referenced sheet 3 cells have mappings, including 46 additional cells used by unit descriptions.
  `tools/jp.py` builds per-size and per-palette tables with the skill's `tools/tbl.py`. The 8px alphabet
  starts at y=176 and wraps after 31 cells. Name `aliases` retain [character index, alternate byte] for
  visually identical 38/89 long vowels and FD/FE blanks. Preserve source typos such as 個定値 in JP.

## Independent scan and limits

The check scans all non-stream files, including the EXE and data outside parsed tables, for the known
sprite record layouts. It matches all 59,319 drawn cells to exact byte positions. Eleven additional
matches are accounted for in RANK03. EVE10 holds an unterminated fragment してしまいます。 in the
last 128 bytes of the BGOT logic program, preceded and followed by zeros. In EVE14 and EVE16 three
matches start at the NUL after one-letter program names. These bytes lack a string table and are kept
as data. The check also looks for additional copies of NUL-terminated opponent names at least three
bytes long outside their known slots. No extra copies were found.

This checks the identified formats and ranges. It cannot prove a character reading from bytes alone,
or rule out code-generated text, other encodings, or text drawn as pictures. The movie and CD audio
are outside the text scan. See [graphics.md](graphics.md) for graphics and the movie survey.
