# Pandora Project: The Logic Master - English Translation v{VERSION}

Unofficial English fan translation of **Pandora Project: The Logic Master** (*パンドラプロジェクト ザ・ロジックマスター*,
PlayStation / PS1, `SLPS-00347`, 1996, Team Bughouse / NK.System Co., Ltd. / On Demand Co., Ltd.).

This release contains **only an xdelta3 patch** for Track 01 and this README. No game data or pre-patched disc images
are included; you need your own Redump dump of the Japanese game.

## How to patch

This game is a 14-track PlayStation disc (1 data track + 13 CDDA audio tracks). Only **Track 01** is patched — keep
your original `.cue` file and `Track 02.bin` through `Track 14.bin` completely untouched!

1. Make a working copy of your Japanese Redump folder containing:
   - `Pandora Project - The Logic Master (Japan).cue`
   - `Pandora Project - The Logic Master (Japan) (Track 01).bin`
   - `Pandora Project - The Logic Master (Japan) (Track 02).bin` .. `(Track 14).bin`
2. Apply `Pandora_Project_EN_v{VERSION}.xdelta` to **Track 01** using **xdelta UI**, **Delta Patcher**, or the command
   line:
   ```sh
   xdelta3 -d -s "Pandora Project - The Logic Master (Japan) (Track 01).bin" Pandora_Project_EN_v{VERSION}.xdelta "Pandora Project - The Logic Master (Japan) (Track 01)_en.bin"
   ```
3. Replace `Pandora Project - The Logic Master (Japan) (Track 01).bin` in your working copy with the patched output
   file (keeping the exact filename referenced in your `.cue` sheet).
4. Load `Pandora Project - The Logic Master (Japan).cue` in your PlayStation emulator or ODE.

**Important — Cold boot:** Always cold-boot the patched disc. Do not load savestates created on the Japanese disc or
an older version of this patch (savestates hold old file offsets and VRAM). In-game memory card saves (`.mcd`) carry
over cleanly.

## Checksums (Track 01)

- **Original (Redump, `SLPS-00347`, Track 01):**
  `{BASE}`
  (MD5 `6b7da618ec4cc92e2b7e35ba7bd55319`; Tracks 02–14 and `.cue` are unmodified.)
- **Patched Track 01 (`v{VERSION}`):**
  `{PATCHED}`

## Translation status

| Part | Status |
|---|---|
| Menus, dock utility, shop, record card, system messages | Translated |
| Logic Editor commands, palette manual, battle HUD & diagnostics | Translated |
| Training Center (all 9 interactive lessons) | Translated |
| Event Battle rankings, all 18 Mission briefings, 150 unit cards, 87 opponent teams & 222 opponent units | Translated |
| Default unit names (Dock Make starters & Shop purchases) | Translated |
| Title screen, logos, banners & UI graphics | Already English in original release |
| Name entry | Translated (5 English tabs: `A`, `a`, `0`, `♥` with `,` and `'`, `OK`; kana tabs removed; proportional cursor) |
| Intro FMV (`MOVIE000.STR`) & ending credits (`SC21`–`SC24`) | Already English / instrumental in original release (kept as shipped) |

## Emulator testing

Tested in **PCSX-Redux** with Japanese PlayStation BIOS (`SCPH-5500`).

## Known issues & notes

- The two Japanese kana keyboard tabs (`あ`, `ア`) are removed from Name Entry (`SC06`) so newly entered names use the
  proportional English font. Existing Japanese memory-card saves keep any kana names already stored in the save file.
- Original developer English abbreviations, pre-rendered UI graphics, and ending credits spellings (`ATM`, `AP`,
  `APFSDS`, `HP`, `CPU`, `LMS`, `SYS`, `E-BAT`, `M-BAT`, `R-CARD`, `New / Old / No Save`, and the original staff
  credits) are preserved as shipped.
- Mech camouflage texture `UTEC051` keeps its decorative kanji pattern as original art.

## Credits & disclosure

- Original game: Team Bughouse (NK.System Co., Ltd. / On Demand Co., Ltd.), 1996.
- English fan translation, tools, and custom proportional font: MIT licensed (see the project repository).
- Made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google). Bug reports and
  corrections are welcome on the project's GitHub Issues page.
- Unofficial fan translation. Not affiliated with NK.System Co., Ltd. or On Demand Co., Ltd. Do not distribute
  pre-patched ROMs or disc images.
