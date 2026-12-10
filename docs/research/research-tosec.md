# TOSEC DAT census and display evidence

The complete March 13, 2025 release contains 4,743 DATs. All 4,743 opened as Logiqx XML from the official ZIP. The archive is 100,621,631 bytes with SHA-256 `769dbd9cc6b28787a094fcaea83dd9ad91decfdec7de50db4af163fe96b9f25e`. The census contains every source label and branch, including documentation and systems outside the mapper. [Official release and download](https://tosecdev.org/downloads/category/59-2025-03-13) · [Full source-label census](../../data/imports/tosec-census.json)

| Archive branch | DATs | Source labels | Set records | File records | Sets in Games categories |
|---|---:|---:|---:|---:|---:|
| Main | 3,111 | 472 | 1,009,504 | 1,236,867 | 518,141 |
| ISO | 300 | 48 | 12,162 | 54,568 | 7,862 |
| PIX | 1,332 | 137 | 41,312 | 41,811 | — |
| **Total** | **4,743** | **544 distinct** | **1,062,978** | **1,333,246** | **526,003** |

A source label is the DAT filename prefix before its first category separator. Some labels identify families, software formats, or publication groups. Main and ISO together contain 506 distinct labels. Of these, 344 have a DAT with an explicit `Games` category. The count includes categories such as homebrew games, game compilations, builds, and patches. Each XML set counts once within its DAT. Multiple dumps, alternative media and multipart releases can represent one title. PIX covers scans and publications. The archive paths identify the three branches even when an individual DAT header uses a different category. [TOSEC naming convention](https://www.tosecdev.org/tosec-naming-convention)

## What identifies a display mode

Across every DAT, the game element carries only `name`. The file element carries `name`, `size`, `crc`, `md5`, and `sha1`. There are zero structured screen, width, height, or resolution fields. The naming convention's video flags occur in 6,945 set names across all branches. They describe television standards and display adapters. Even a named VGA adapter can run software at multiple resolutions. A missing flag gives no preference among modes. [XML field and video flag census](../../data/imports/tosec-census.json) · [TOSEC video flags](https://www.tosecdev.org/tosec-naming-convention)

A scan for standalone two- to four-digit dimension pairs such as `320x200` found 67 set names across all branches. Only five were in Games categories. Two refer to Sega 32X level expansions, one to a Dreamcast label, and the other two are the game titles *10X10* and *99x67 Maze*. File names also surface a TI-83 game's 15 × 15 icon. None of these identifies a verified gameplay framebuffer. The scan covers literal dimensions with an x or × separator, so free-form clues still need title-level review. [Reproduction script](../../maintainer/tosec_inventory.py)

## Retro computers

| TOSEC label | Main Games sets | What can be checked independently |
|---|---:|---|
| Videoton TV-Computer | 287 | Three hardware modes use 128 × 240, 256 × 240 and 512 × 240 pixels with 16, four and two colors respectively. The publication describes all three. 243 TOSEC sets share at least one component SHA-1 with MAME's TVC lists. A runtime trace or a title-specific source can establish which mode a game actually selects. [Hardware specifications](https://ajovomultja.hu/node/14) · [MAME cassette inventory](https://github.com/mamedev/mame/blob/mame0289/hash/tvc_cass.xml) |
| Enterprise 64 & 128 | 1,950 | The Nick chip supports line-programmed display modes. 162 sets match at least one component in MAME's Enterprise software lists. Disks one and two of *The Base* both point to one MAME entry. [Nick chip programmer's guide](https://www.ep128.hu/Ep_Konyv/Technical_Documentation_Nick_Chip_Programmers_Guide.html) · [MAME disk inventory](https://github.com/mamedev/mame/blob/mame0289/hash/ep64_flop.xml) |
| Galaksija / Galaksija Plus | 68 / 5 | Exact hashes match 47 base and three Plus sets in MAME. Original block graphics use 64 × 48 cells. Plus adds 256 × 208 graphics. The author of *Mastermind RK* independently identifies its Plus port as 256 × 208. That game-specific example does not measure how often the hardware uses that mode. [Hardware comparison](https://pcpress.rs/drugi-put-do-visoke-rezolucije/) · [Game author's port notes](https://sourceforge.net/projects/mastermindrk/files/) · [MAME cassette inventory](https://github.com/mamedev/mame/blob/mame0289/hash/galaxy.xml) |
| Amstrad PCW | 6 | MAME documents a 720 × 256 PAL and a 720 × 200 NTSC bitmap. TOSEC's six Games records include model-specific releases and demos. Pixel aspect and any game-specific viewport need separate evidence. [MAME hardware driver](https://github.com/mamedev/mame/blob/mame0289/src/mame/amstrad/pcw.cpp) |
| Thomson MO5 / MO6 / TO7 / TO8–TO9 family | 755 / 12 / 128 / 420 | The original MO5 and TO7 use a 320 × 200 graphics mode. Later machines support additional modes. Keeping the model labels separate preserves that distinction. TOSEC combines TO8, TO8D, TO9 and TO9+ in a single family label. [Graphics modes](https://grafx2.gitlab.io/grafX2/doxygen/html/group__moto.html) · [Technical manuals](https://dcmoto.pages-perso.free.fr/documentation/livres.html) |
| IBM PC Compatibles | 12,724 | Main has 240 video-flagged set names across all categories. An additional 1,148 Games-category records are in ISO. Identifying a game, its graphics adapter, and the running video mode are three distinct steps. [TOSEC video flags](https://www.tosecdev.org/tosec-naming-convention) |

The census also finds 29 Games-category sets for Commander X16, 34 for Spectravideo SVI-318/328 and 33 for Sega Computer 3000. Terak 8510A & 8600 has 18 Main sets and Atari Falcon030 has four. Neither of those two labels has a Main DAT explicitly categorized as Games. These counts quantify the available samples. Regional presets, per-model resolution evidence and hash-matching caveats for the mapper's unresolved systems appear in the companion report. [Source-label census](../../data/imports/tosec-census.json) · [Unresolved displays and software checks](preservation-display-research.md)

## Virtual systems

TOSEC has 59 game sets under RCA Chip-8 and 19 under RCA Superchip. Comparing every game-file SHA-1 with the CHIP-8 database at commit `6952c3f` matched 40 of the 59 and 12 of the 19. The database lists the intended platform first. Of the 40 matches from the Chip-8 DAT, 29 list original CHIP-8, two list CHIP-48, and **nine list Superchip**, including *Connect 4* and *Magic Square*. All 12 matches from the Superchip DAT list Superchip first. Original CHIP-8 supports a 64 × 32 grid. Superchip supports both 64 × 32 and 128 × 64, so a platform match alone leaves the game's active mode unresolved. [Pinned game metadata](https://github.com/chip-8/chip-8-database/blob/6952c3f7441c8dbbdb3cd6e2383a1f4a85cd57cc/database/programs.json) · [Platform selection semantics](https://github.com/chip-8/chip-8-database/blob/6952c3f7441c8dbbdb3cd6e2383a1f4a85cd57cc/README.md) · [CHIP-8 display-mode census](preservation-display-research.md)

Infocom Z-Machine has 167 Games-category sets. The interpreter writes the available window dimensions into supported story-file headers. Presentation can depend on host font, window and interpreter. A system-level native pixel grid would misdescribe many of these games. [Z-machine standard, header fields](https://www.inform-fiction.org/zmachine/standards/z1point1/sect11.html)

## Reproduce the inventory

Run the census against the downloaded official ZIP. The optional examples file records exactly which Games-category set names matched the dimension search.

```sh
python3 -m maintainer.tosec_inventory .cache/preservation-dats/tosec/TOSEC-v2025-03-13.zip data/imports/tosec-census.json --dimension-examples .cache/preservation-dats/tosec/game-dimension-text.json
```
