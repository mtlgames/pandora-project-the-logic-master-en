# Overview, prior work, and game metadata

All findings below are **verified** from the disc in `rom.sha1` (`SLPS-00347`), `DAT/SC24.DAT` ending credits, `STR/MOVIE000.STR`, and web search (2026-12-31).

## Game metadata (for README)
- **Title:** *Pandora Project: The Logic Master* (`パンドラプロジェクト ザ・ロジックマスター`)
- **Platform:** PlayStation (PS1, NTSC-J)
- **Product ID:** `SLPS-00347`
- **Release date:** May 3, 1996
- **Developer & Publisher:** Team Bughouse (NK.System Co., Ltd. / On Demand Co., Ltd.)
- **Genre:** Logic-Making Simulation (autonomous mech programming & tournament battles)
- **Key staff** (verified verbatim from `DAT/SC24.DAT` and `STR/MOVIE000.STR`):
  - Executive Producers: Naoaki Kayumi (NK.System Co., Ltd.), Kimito Nomura (On Demand Co., Ltd.)
  - Director, Game Designer & Programmer: Hidekazu Funakoshi
  - Mechanical Designer & 3D Modeler: Takehiko Kishi
  - Edit Tool Builder & Programmer: Atsushi Horikawa
  - Character Designer & 2D Graphic Artist: Michiaki Takahashi
  - Music Composer & SE Creator: Osamu Maebara
  - Business & Publicity: Kimito Nomura, Seiji Nagata, Hiroshi Shimazaki

## Prior work
- **English fan translation / ROM-hacking tools:** None found. No existing patch, script dump, or extractor exists.
- **English reference guides:** Text walkthroughs and fan deep-dive diaries exist (GameFAQs, FC2) describing menu navigation and logic chips.

## Disc layout
- 14 tracks total: Track 01 (Mode 2 data, 944 ISO9660 files), Tracks 02–14 (CDDA BGM audio, `DA/BATTLE*.WAV`).
- **Compression:** None. Every text file, script, graphic (`.NXT`), palette (`.PAL`), and event dock (`.DAT`) inspected on Track 01 is **uncompressed** (verified by exact size calculations and full parsing).

## Directory inventory (`work/tree/`)
| Folder | Count | Contents | Translation scope |
|---|---|---|---|
| `.` | 3 | `SLPS_003.47`, `SYSTEM.CNF`, `license_data.dat` | EXE has hardcoded CD LBA/size table (must update on ISO rebuild) & sprite pool sizes; save titles already English |
| `BIN/` | 12 | `B00`–`B07.NXT` UI/font packs + 4 `.PAL` files | Fonts (`B01[1]`, `B01[3]`); UI art already English; optional kana keyboard tabs (`B00[13]`, `[14]`, `[16]`) |
| `DAT/` | 27 | `SC00`–`SC25.DAT`, `SC29.DAT` (UI/menu/mission/training/ending/debug scripts) | **Primary text target** (24 text-bearing files; `SC01/02/05` have 0 strings; `SC21–24` are already English credits) |
| `TRA/` | 9 | `TRA00`–`TRA08.DAT` (Training Center tutorial scripts) | **Primary text target** (9 files, 174 strings) |
| `EVE/` | 5 | `RANK.NXT`, `DOMERANK.NXT`, `WOLDRANK.NXT`, `MISRANK.NXT`, `TFIGRANK.NXT` | Already English banners |
| `EVE/ENI/` | 18 | `ALLEND.PAL`, `ENDMASK.NXT`, `ENDING00`–`15.NXT` | 3D mech renders + fade mask; no text |
| `EVE/RANK00–04/` | 87 | `EVE00`–`19.DAT` opponent teams & logic programs | **Secondary text target** (87 team/dock names + 222 opponent unit names in 1-byte custom encoding) |
| `MAP/` | 13 | `MAP00`–`12.DAT` arena data | Binary map geometry; no text |
| `MDL/` | 526 | `EFE/`, `O0/`, `O1/`, `U000`–`U140/` 3D models & animations | Binary 3D models/animations; no text |
| `SHI/` | 150 | `SHI000`–`140/SUNIT000`–`149.NXT` (all 648 B, 32×40 4bpp) | Mech silhouette icons; no text |
| `UTEX/` | 64 | `NO00`–`60/UTEC000`–`063.BIN` (64×64 4bpp) | Mech camo textures (`UTEC051` has decorative sutra camo; keep as art) |
| `SND/` | 17 | `SEQ/*.SEQ`, `VAB/*.VH/*.VB` | Music & SFX; no text |
| `STR/` | 1 | `MOVIE000.STR` (40.2 MB, 1,720 frames, 114.7 s) | Instrumental music + SFX (no voice); English UI/titles + bilingual staff cards |
| `DA/` | 13 | `BATTLE*.WAV` CDDA audio tracks | Music only |
