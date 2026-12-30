# Engine spike and measured windows

Run `python -X utf8 tools/marker.py --check` from the repository root. It verifies the dump, unpacks a temporary
tree, inserts markers, rebuilds the CD table and checks the packed DAT and B01 bytes against the staging tree.
It writes `build/marker/pandora_en.cue` and its BIN, leaving the normal build and `work/tree` alone.
The check runs the boot smoke test, 22 cold boots in PCSX-Redux, pixel comparisons and the skill's
`boxes.py`. Use `python -X utf8 tools/debug/marker_tour.py record battle` to repeat just those routes on
an existing marker disc. The shots, regenerated on demand, are under `work/qa/marker/`.

## Which lines to translate

Call `windows.assignments(entry)` for the actual (ID, group) pairs. Call `windows.boxes()` for the
(pixel limit, rows, proof path) per group. The source JSON's `box` and `max` describe extraction only.
The VM can use a single table for a selector, a footer and a portrait message. Use the measured assignments
in all batch exports. Keep each source ID once, applying the smallest limit over its variants.
`work/qa/marker/text.tsv` shows the resolved assignments. All line breaks are stored. Convert the two
characters `\n` to an actual newline before calling `vwf.record`. Measure with `vwf.pixels` per line.

* 1,953 marker IDs cover 1,644 sprite messages and labels plus 309 fixed names. Most tags give the hex
  ordinal in the TSV, starting at 1. Small numeric fields use a single local base-36 digit.
  Dock names have another 87 rows with suffix `#2` for the versus header.
* Preserve the 292 IDs in `data.txt` verbatim. These are 289 blank cells or vertical spacers, the initial
  period in SC03 and two heart placeholders in SC11. The visible SC29 heart cursor gets its own test.
  The 33 original lookup records stay outside the translation set.
* EVE names use SC14 bytes. The exchange route seeds a dock with the first marker names and the
  event route loads an actual opponent from the rebuilt disc. Both pass at 12 dock and 16 unit
  characters in the 12px font. Keep the NUL and the rest of the 20-byte field. Test names at
  the limit again in the translated game. The original's 16-byte VM string registers are too small for a
  19-byte name; the English build moves them (insertion.md).
* In SC07 command sentences, the VM places numbers and register names independently at fixed x/y.
  The first command tests its first line with 144px clear for the operands, then fills the second line.
  Preserve each original parameter slot and its position when translating. For example, in the first
  command the two 36px values start at x112 and x184. The register width is separate from the sentence.
  Add a token or explicit padding in the translation encoder. A plain English space is only 4px.
* The training bank's `7c 0a` jump table selects a frame per page. In TRA00, targets 0x286 and 0x27e
  select the tall and short frames. The equivalent dispatch in each TRA bank gives `windows.LONG_PAGES`.
  The first two pages of lesson 1 exercise both heights. One line in the tall frame includes two
  consecutive blank glyphs and the page covers every character from space through tilde.

## Width calibration

[boxes.tsv](../boxes.tsv) records the safe advances and the row count at the start of the note.
`marker_pixels.py` checks every sampled line at its measured x coordinate, including the last row.
It compares the expected ink and gaps with the captured pixels. Vertical scrolling can change y.
The marker tour also rejects GPU timeouts, repeated unknown GPU words and invalid reads.
The stock emulator logs one unknown GPU word at boot.

`tests/test_marker.py` measures the original JP runs against all groups. These are the exceptions.

* SC07 directions occupy 60px starting at x202. The adjacent label starts at x256 with a
  fullwidth blank in Japanese. Use 52px for English directions to leave a gap before that label.
* Six SC29 settings headings span up to 216px without a value on that row. Use the tighter 120px
  limit for the whole string to leave space on rows with a live value.
* ANM027, 066, 112 and 122 have one 252px line each. At x59 the last cell would cross the frame.
  Reflow those four descriptions within 240px. No JP row count exceeds the measured limits.

## Engine and insertion

The font uses the spare strip on B01 page 1, y208 through 243. Each glyph has an individual width
including its right gap. Blank sprites avoid opcode 01's dependence on the preceding letter.
Keep the 8px form for credits and battle page IDs. The rest use the 12px form. The marker uses
the first CLUT of a record. Translation still needs positioned color changes and original icon glyphs.

Use `marker.rebuild` with encoded records keyed by ID. It preserves lookup tables, relocates all
referenced tables and keeps the code after embedded ANM data at the same address. An oversized ANM
record goes at EOF with the operand at 0x185 retargeted. ANM000 exercised this path in the dock.
Table starts and relative offsets must each fit in 16 bits. In SC12, 150 full-width rows of
ordinary test text moved subsequent tables past 0xffff. Wide W glyphs reach the same 192px with
fewer sprites. Check aggregate byte lengths during translation, especially SC12 and SC07.

Two separate capacities matter.

1. Pool 2 has 300 sprites per string. The count byte saturates at 255. Pool 3's allocation at
   0x80159d70 now requests 40 × 36 bytes instead of 24 × 36. The interpreter route checks a
   36-sprite SC13 diagnostic and both small fields in the real battle memory panel.
2. VM opcode 05 at 0x801461c0 takes six LE16 counts. The first two control pairs of 40-byte
   packet arrays allocated at 0x80146450/64 and 0x8014658c/a0. A full record card broke even
   with the second count raised from 200 to 800. Raising both to 512 fixed it. Other symptoms
   included stalled rankings and missing characters on the result screen. Use the tested settings
   in `marker.PACKETS` when inserting English. Repeat the cold boots after changing the live script.

For exploration on the original, `python -X utf8 tools/debug/measure.py info:dock_control_1p:circle:triangle`
replays the keys from the phase 2 state, with a frame per step and renderer logs at 0x8015810c.
The marker gate always boots fresh. It proves representative windows, not every ID or gameplay
path. The later translation review, graphics survey, live coverage and release checks still apply.
