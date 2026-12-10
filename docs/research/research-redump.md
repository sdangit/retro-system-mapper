# Redump disc and display research

On December 9, 2026, the public Redump index offered **107 main DATs and five Extras DATs**. All 112 downloaded without an account. Every ZIP member passed its CRC check and parsed as XML. This includes Wii U, PlayStation 4, PlayStation 5 and Xbox Series X. The index listed no additional DATs marked as restricted. The project moved to redump.info in June 2026. [Official downloads](https://redump.info/downloads) · [Redump staff announcement](https://forum.redump.info/viewtopic.php?p=117559)

The main DATs contain **138,679 distinct disc IDs**, **94,654 discs categorized as Games**, and 601,606 file records such as tracks and cuesheets. Regions, revisions and discs in multi-disc releases have separate IDs. A compilation can contain dozens of games on one disc. The Extras DATs add 23,957 file records for 6,542 disc IDs already present in the main DATs. Twenty-one main DATs contain zero discs in the Games category. The per-DAT inventory records the official URL, source version, SHA-256 of the decompressed DAT, category counts and file counts for every download. [Per-DAT inventory](../../data/imports/redump-dat-inventory.json)

## What the DATs tell us about displays

Across all 112 files, each software record contains a disc ID, name and some combination of description, category, serial, version and file metadata. The file entries provide names, sizes and checksums. **Zero DATs supply structured raster dimensions, pixel aspect or intended display aspect.** A scan of all main-record names also found zero explicit width-by-height expressions with three or four digits on each axis. A disc ID identifies the edition to look up in a manual, emulator specification or engine source. [Redump’s description of DATs](https://redump.info/about)

| Computer or runtime family | Disc IDs | Categorized Games | Display evidence |
|---|---:|---:|---|
| IBM PC compatible | 62,717 | 43,670 | One verified DOS example is Doom II. Other games and OS configurations need their own evidence. |
| Apple Macintosh | 1,540 | 812 | Editions and multi-disc parts can be selected by ID. The DAT does not identify the Mac model or configured monitor. |
| Fujitsu FM Towns | 949 | 581 | Geartowns reports a 640 × 480 startup mode, then follows the active video mode. The DAT supplies no count of games using 640 × 480. |
| Palm OS | 162 | 94 | Some discs distribute multiple games across Palm devices. The mapper’s m515 frame is specific to that hardware profile. |
| NEC PC-98 | 145 | 125 | The mapper has a 640 × 400 mode. Disc records cannot establish its prevalence. |
| Microsoft Pocket PC | 82 | 41 | A host and display model are needed to assign geometry. |
| Acorn Archimedes and Risc PC | 79 | 7 | Most of these discs are educational software, coverdiscs or multimedia. Mode 12 remains a specific RISC OS example. |
| Sharp X68000 | 32 | 1 | Optical media give a very small sample of this computer’s games. |
| Atari ST series | 4 | 0 | Three multimedia discs and one demo. These records cannot settle the TT or Falcon game-display questions. |
| NEC PC-88 | 4 | 2 | Two more discs are demos. |
| Symbian | 3 | 1 | The catalog covers one game disc across this broad OS family. |
| Cybiko | 2 | 1 | The game disc lists 35 games. Three MAME handheld profiles agree on the LCD raster. |

Counts use the main system DAT and the exact category `Games`. For FM Towns the core explicitly follows the active mode. For PC-98 the core documents its own 8:5 output aspect. The mapper’s existing display records identify the precise examples used in the comparison. [Geartowns video geometry](https://docs.libretro.com/library/geartowns/) · [Neko Project II Kai geometry](https://docs.libretro.com/library/neko_project_ii_kai/) · [Mapper modes](../../data/display-modes.json)

### Cross-checks against identified software and machines

- **Doom II, IBM PC compatible.** Redump disc 18391 identifies a US copy of v1.666. The published engine source defines a 320 × 200 framebuffer. Chocolate Doom documents the same framebuffer in the original release and its intended 4:3 display. This gives the mapper a sourced DOS presentation example with non-square pixels. Computing screen shape directly from 320 ÷ 200 would yield the wrong display fit. The count of Redump Games discs using this mode is unknown. [Disc 18391](https://redump.info/disc/18391) · [id Software’s renderer dimensions](https://github.com/id-Software/DOOM/blob/master/linuxdoom-1.10/doomdef.h#L89-L106) · [Chocolate Doom display documentation](https://www.chocolate-doom.org/wiki/index.php/Screen_resolution)
- **Cybiko Game CD, Volume I.** Redump’s disc 116854 names 35 included games. The other Cybiko disc is an Xtreme installation CD. MAME 0.289 reports a single 160 × 100 LCD for all three machine IDs, `cybikov1`, `cybikov2` and `cybikoxt`. Each driver reports imperfect status. This is a candidate hardware raster, with physical pixel shape and per-game use still unverified. The capture can be repeated with `mame -noreadconfig -listxml 'cybiko*'`. [Disc contents](https://redump.info/disc/116854) · [MAME 0.289 Cybiko driver](https://github.com/mamedev/mame/blob/mame0289/src/mame/cybiko/cybiko.cpp)

## Catalog discovery

Forty-two main DAT labels have a reviewed relationship to an existing mapper catalog entry. These links include broader families such as IBM PC and Amiga. They identify a place to start checking individual releases. For example, the IBM PC DAT spans DOS and later systems. A match to that family does not assign all of its discs a common operating system or video mode. [Inventory with catalog links](../../data/imports/redump-dat-inventory.json)

The remaining 65 labels include candidate hardware, arcade satellite terminals, peripheral update discs and generic formats such as audio CD and DVD-Video. Among the examples with Games discs, the ZAPiT Game Wave has 16, Apple Pippin has 10, Funworld Photo Play has nine, and Memorex VIS has six. Other labels chiefly identify installation or distribution media. For example, the single Newton disc, three Psion discs, two Sharp Zaurus discs and six TI series discs contain zero records categorized as Games. These classifications cover only published optical-disc records. Virtual machines without an optical-disc category need evidence from their runtime or software catalog. [Redump collection scope](https://wiki.redump.info/Redump) · [Full inventory](../../data/imports/redump-dat-inventory.json)

## Reproduce the census

Use the dated downloads index saved as `index.html` beside its ZIPs. Name the main ZIPs by system code and prefix Extras ZIPs with `extras-`. Run from the repository root.

```sh
python3 -m maintainer.redump_inventory .cache/preservation-dats/redump .cache/redump-census.json --date 2026-12-09
cmp .cache/redump-census.json data/imports/redump-dat-inventory.json
```
