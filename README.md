# Pandora Project: The Logic Master English translation

Unofficial English fan translation of **Pandora Project: The Logic Master** (*パンドラプロジェクト ザ・ロジックマスター*,
PlayStation / PS1, `SLPS-00347`, Team Bughouse / NK.System Co., Ltd. / On Demand Co., Ltd., 1996): the source text
and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a
memory card (`.mcd`) or screenshot helps most.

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

Known issues / notes:
- The two Japanese kana keyboard tabs (`あ`, `ア`) are removed from Name Entry (`SC06`) so player-entered names use
  the proportional English font (`docs/decisions.md` D10). Existing memory-card saves created on the Japanese disc
  still display any kana names already stored inside the save file.
- Original developer English abbreviations, pre-rendered UI buttons, and ending credits spellings (`ATM`, `AP`,
  `APFSDS`, `HP`, `CPU`, `LMS`, `SYS`, `E-BAT`, `M-BAT`, `R-CARD`, `New / Old / No Save`, and the original staff
  credits) are preserved as shipped (`docs/decisions.md` D11).
- Mech camouflage texture `UTEC051` retains its decorative Buddhist sutra pattern as original art.
- Always **cold-boot** the patched disc; do not load savestates taken on the Japanese disc or older patch versions.
  In-game memory card saves (`.mcd`) work across builds.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, verify, lint, tour, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Base dump

Verified against the Redump multi-track dump of **Pandora Project - The Logic Master (Japan)** (`SLPS-00347`, 14 tracks):
- **Track 01:** `Pandora Project - The Logic Master (Japan) (Track 01).bin`
  - Size: `57,155,952` bytes
  - CRC32: `EEC45923`
  - MD5: `6b7da618ec4cc92e2b7e35ba7bd55319`
  - SHA-1: `ee3c714e20acec32ba5eb8ece03c7e3929c920c3`
- Tracks 02–14 (CDDA audio) and the `.cue` sheet are unchanged; exact SHA-1 hashes for all 15 files are pinned in
  `rom.sha1`.

Tested in **PCSX-Redux** with Japanese PlayStation BIOS (`SCPH-5500`).

## Build your own patched disc

Needs Python 3.12+, `mkpsxiso` v2.30 (fetch with `python -X utf8 tools/skill.py fetch_emu.py mkpsxiso`), and your
own Redump dump of the Japanese game.

```sh
git clone https://github.com/minhnhattonthat/pandora-project-the-logic-master-en
cd pandora-project-the-logic-master-en
# copy all 14 .bin tracks and .cue to rom/
#   Track 01: 57,155,952 bytes, SHA-1 ee3c714e20acec32ba5eb8ece03c7e3929c920c3 (see rom.sha1)
python -X utf8 tools/build.py --check                  # -> build/pandora_en.cue + build/pandora_en.bin
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is NK.System Co., Ltd. / On Demand Co.,
Ltd.'s and is included only so the translation can be checked against it. *Pandora Project: The Logic Master* is
(c) 1996 Team Bughouse (NK.System Co., Ltd. / On Demand Co., Ltd.); this project is not affiliated with them.
Do not share pre-patched disc images.

The translation was made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google).
Corrections are very welcome.
