# Graphics-text survey

**Verified** by unpacking and rendering every `.NXT` / `.BIN` image asset on Track 01 (`BIN/B00`–`B07.NXT`, `EVE/*.NXT`, `EVE/ENI/*.NXT`, `SHI/*/*.NXT`, `UTEX/*/*.BIN`) and inspecting all 57 sampled frames + audio of `STR/MOVIE000.STR`.

## `.NXT` container & image format (verified)
- **Single `.NXT` image** (`B07.NXT`, `EVE/*.NXT`, `EVE/ENI/*.NXT`, `SHI/*/*.NXT`, `UTEX/*/*.BIN`):
  ```c
  struct NxtImage {
      uint32_t fmt;   // 0 = 4bpp linear (2 px/byte, width = w*4 px), 1 = 8bpp linear (1 px/byte, width = w*2 px)
      uint16_t w;     // width in 16-bit PS1 VRAM halfwords
      uint16_t h;     // height in pixels
      uint8_t  pix[w * 2 * h];
  };
  ```
- **`.NXT` pack** (`BIN/B00.NXT`–`B06.NXT`): begins with `N` ascending `uint32_t` offsets (`N = offs[0] / 4`), each pointing to an uncompressed `NxtImage`.
- **Palettes:** 15-bit BGR PS1 CLUTs in `BIN/ALL00.PAL`, `BIN/ALLOP.PAL`, `BIN/SBTEX00.PAL`, `BIN/UCOLOR.PAL`, `EVE/ENI/ALLEND.PAL`.

## Assets already in English or containing no text (verified)
| Asset | Entries | Verified visual status |
|---|---:|---|
| `BIN/B00.NXT` (except `[13]`, `[14]`, `[16]`) | 51 | **All English** (`SYS`, `LOGIC`, `E-BAT`, `M-BAT`, `SHOP`, `R-CARD`, `EXIT`, `MAIN`, `DOCK CONTROL`, `EVENT BATTLE`, `MATCH BATTLE`, `UNIT EXCHANGE`, `LOGIC EDIT`, `SAVE`, `LOAD`, `DELETE`, `1P/2P Dock Utility`, logic chip icons, `A-Z` `[11]`, `a-z` `[12]`, symbols `[15]`, `0-9` `[17]`) |
| `BIN/B01.NXT` (`[0]`, `[2]`, `[4]`–`[7]`) | 6 | Operator portrait `[0]`, **English** title logo `[2]` (*Pandora Project THE LOGIC MASTER*), window gradient `[4]`, **English** `FIGHT!` `[5]`, `NOW LOADING` `[6]`, CD icon `[7]` |
| `BIN/B02.NXT` | 6 | **All English** (`1P`, `2P`, `COM`, `TOTAL LEVEL`, `VS`, `MACHEVNTBL` letters) |
| `BIN/B03.NXT` | 11 | **All English** (`BATTLE CONTROL`, `MEMORY`, `VIEW`, `OPTION`, `STATUS`, `TIME`, `PAGE`, camera/sound buttons) |
| `BIN/B04.NXT` | 6 | **All English** (`MACHEVNTBL`, `WONLOST`, `DOCK NAME`, `MONEY`) |
| `BIN/B05.NXT` | 5 | Title screen mech art, **English** title logo, `PUSH START` |
| `BIN/B06.NXT` | 6 | **All English** (`DOCK NAME`, `UNIT NAME`, `BODY`, `WEAPON 1/2`, `WON`, `LOST`, duplicate of `B00[0]`) |
| `BIN/B07.NXT` | 1 | **English** (`FIGHT IS OVER!!`) |
| `EVE/*.NXT` | 5 | **All English** (`LOCAL RANKING`, `DOMESTIC RANKING`, `WORLD RANKING`, `MISSION`, `TEST FIGHT`) |
| `EVE/ENI/ENDING00`–`15.NXT`, `ENDMASK.NXT` | 17 | 16 3D mech renders + 1 gradient fade mask; zero text |
| `SHI/SHI000`–`140/SUNIT000`–`149.NXT` | 150 | 32×40 4bpp mech silhouettes (all 648 B); zero text |
| `UTEX/NO00`–`60/UTEC000`–`063.BIN` | 64 | 64×64 4bpp mech camo textures (`UTEC051.BIN` is a decorative Buddhist sutra `南無阿弥陀仏` camo pattern — keep as art) |
| `STR/MOVIE000.STR` | 1 | 1,720 frames, 114.7 s instrumental music + SFX (no voiceover). All UI/titles/signs are English; 6 staff cards already print English roles & romanized names right beneath stylized kanji. Keep untouched. |

## Tile/texture-drawn Japanese elements (survey table)
Because almost all UI graphics in *Pandora Project* were originally drawn in English, **zero** menus, banners, title logos, or battle HUD graphics require English redrawing. The only Japanese tile assets on the disc are the font sheets, and on the name-entry screen the kana input tabs and two punctuation keys:

| # | Screen / Use | Asset | Size / fmt | Japanese content | Plan / Status |
|---|---|---|---|---|---|
| 1 | Global text font 1 | `BIN/B01.NXT[1]` | 256×256 4bpp | Hiragana, katakana, ASCII, symbols, icons, small 8×8 & 4×8 fonts (`y=208..255` free) | **Font edit (Phase 5):** add proportional English glyphs (using free space or `B01[3]`) while preserving existing cells |
| 2 | Global text font 2 | `BIN/B01.NXT[3]` | 256×256 4bpp | 441 kanji cells (12×12) | **Font edit (Phase 5):** free canvas for English glyphs once JP text is replaced |
| 3 | Name entry, hiragana keyboard | `BIN/B00.NXT[13]` | 176×112 4bpp | Hiragana input grid | **Removed from the screen** (D10): `tools/name_entry.py` drops the tab that opens it. The asset stays on the disc and is never drawn |
| 4 | Name entry, katakana keyboard | `BIN/B00.NXT[14]` | 176×112 4bpp | Katakana input grid | **Removed from the screen**, as #3 |
| 5 | Name entry, tab bar | `BIN/B00.NXT[16]` | 48×140 4bpp | Tabs `ア` and `あ` beside `A`, `a`, `0`, `♥`, `OK` | **Removed from the screen**: the menu has five tabs, A, a, 0, ♥ and OK |
| 6 | Name entry, symbol keys | `BIN/B00.NXT[15]` | 176×64 4bpp | Keys `、` and `。` | **Redrawn** as `,` and `'` (`name_entry.patch_keys`) |

Proof of rows 3 to 6: `python -X utf8 tools/name_entry.py` builds a test disc and shoots the menu, all four
keyboards and both ends of the cursor from a cold boot (`work/qa/name_entry/`).

> Note: Confirm during the Phase 5 marker-build tour across all screens (reached via the Phase 2 debug tool) that no other Japanese graphic appears at runtime.
