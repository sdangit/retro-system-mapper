# Preservation catalogs and unresolved displays

Display Explorer has 231 system entries in this snapshot. Sixty have neither a sourced display mode, paired-screen pixel dimensions nor an aspect-only frame. Nineteen of those are computers or computer families. Another 26 are engines, runtimes, interpreters or fantasy consoles. The other 15 are arcade boards, consoles, dedicated systems or expansions.

## Source coverage

- [TOSEC inventory](research-tosec.md) covers the official Complete pack released March 13, 2025. The Main, ISO and PIX branches each use a different mix of media. The [per-label counts](../data/imports/tosec-census.json) retain that distinction.
- [Redump inventory](research-redump.md) covers every primary DAT and Extras DAT in the public download index used for this audit. The [per-system counts](../data/imports/redump-dat-inventory.json) retain disc categories. Multi-disc games can have multiple disc IDs.
- [No-Intro inventory](research-no-intro.md) covers the supplied December 9, 2026 Daily DAT pack. All 427 entries in its index match local DATs, including three filed under the Non-Game directory. Seven additional Redump Custom DATs bring the total to 434. The No-Intro directory has 291 standard DATs and 50 separate Aftermarket DATs. Alternative export and media formats can describe the same platform. [Per-DAT counts](../data/imports/nointro-dat-inventory.json) · [DAT-o-MATIC Daily Pack](https://datomatic.no-intro.org/index.php?page=download&op=daily&s=31)

### Local software available for cross-checks

The mounted Myrient collection had 303 immediate No-Intro directories and 77 immediate Redump directories. Some hold BIOS files, keys, subchannels or alternate formats. File-level completeness requires a checksum comparison. Two small No-Intro collections were checked against the official pack by hashing the decompressed ZIP members. Arduboy matched all 539 distinct expected SHA-1s across 532 sets. Game & Watch matched all 53 main programs and was missing the 256-byte Boxing melody component.

A search of the first three directory levels on the volume located one TOSEC-named software collection, Sony PocketStation (2012-04-23). All 110 distinct local payload hashes matched the Sony PocketStation Various DAT in the 2025 pack. The separate one-entry Games DAT had no match. Other collections could be stored under different names or deeper paths.

## Computers with unresolved geometry

The table covers all 19 unresolved computer entries. The raster is the emulated machine’s reported display from MAME 0.289. It may include the border, reflect a startup mode, or depend on the attached monitor. The software column counts every software entry in each named MAME XML list. Shared lists occur on several machines. Revisions, utilities and operating systems can each have entries. Use the software lists to identify representative programs for a mode check. [Machine observations](../data/display-observations.json) · [MAME 0.289 software lists](https://github.com/mamedev/mame/tree/mame0289/hash)

| Mapper system | MAME machine | Reported screen raster | Software lists and entry counts |
|---|---|---|---|
| Amstrad PCW 8256 / 8512 | `pcw8256` | 720 × 256 | pcw (139) |
| Atari Falcon | `falcon30` | 512 × 312 | st_cart (5), st_flop (316), st_flop_demos (8) |
| Atari TT | `tt030` | 512 × 312 | st_cart (5), st_flop (316), st_flop_demos (8) |
| Commander X16 | — | — | — |
| Commodore CBM-II 500 series / P500 | `p500` | 418 × 235 | cbm2_cart (5), p500_flop (2) |
| Commodore CBM-II 600 / 700 series | `cbm610` | 768 × 312 | cbm2_cart (5), cbm2_flop (139) |
| Elektor TV Games Computer | — | — | — |
| Enterprise 64 / 128 | `ep128` | 800 × 280 | ep64_cart (15), ep64_cass (3), ep64_flop (164) |
| Galaksija | `galaxy` | 384 × 208 | galaxy (65) |
| IBM PC compatibles | `ibm5150` | — | ibm5150 (1,036), ibm5150_cass (1), ibm5150_hdd (14) |
| Project Oberon RISC machine | — | — | — |
| Rumbledethumps Picocomputer 6502 | — | — | — |
| Sega SC-3000 | `sc3000` | 280 × 216 | sc3000_cart (30), sc3000_cass (31), sg1000 (214) |
| Spectravideo SVI-318 / SVI-328 | `svi328` | — | svi318_cart (9), svi318_cass (201) |
| Terak 8510/a | `terak` | 640 × 240 | — |
| Thomson MO family | `mo5` | 864 × 294 | mo5_cart (47), mo5_cass (1,449), mo5_flop (77), mo5_qd (22) |
| Thomson TO7 / TO7-70 | `to7` | 864 × 294 | to7_cart (56), to7_cass (567), to7_qd (18), to_flop (1,052) |
| Thomson TO9 / TO9+ | `to9` | 864 × 294 | to7_cart (56), to7_cass (567), to7_qd (18), to_flop (1,052) |
| Videoton TV Computer | `tvc64` | 512 × 240 | tvc_cart (13), tvc_cass (252), tvc_flop (838) |

A dash means this cross-check supplied no value. The IBM 5150 illustrates one configuration of a much larger family. The PCW also reports a printer raster, which is excluded from the screen column.

## Checks against software records

**Amstrad PCW.** TOSEC’s PCW Games DAT has six set records, including separate 8256 and 9512 editions of *Nonamed* and three demo releases of *Tristam Island*. MAME’s PCW list has 139 disk records across all software categories, including *Batman* and *Head Over Heels*. The MAME hardware driver documents 720 × 256 PAL and 720 × 200 NTSC bitmaps. ZEsarPCW presents the uncropped 720 × 256 monochrome frame at 4:3. The mapper includes that core presentation. Neither inventory establishes the monitor’s pixel aspect or the active game viewport for all titles. [TOSEC release](https://tosecdev.org/downloads/category/59-2025-03-13) · [PCW software list](https://github.com/mamedev/mame/blob/mame0289/hash/pcw.xml) · [PCW driver](https://github.com/mamedev/mame/blob/mame0289/src/mame/amstrad/pcw.cpp) · [ZEsarPCW frontend geometry](https://github.com/retrodiv/ZEsarPCW-libretro/blob/23af8913c0ff22b9d89646ca9f98660db17f0057/src/libretro/libretro.c)

For six computer labels I joined the ROM SHA-1 fields in every Main-branch TOSEC Games set to the ROM SHA-1 fields across the corresponding MAME lists in the table above. A matching set shares at least one component. Separate editions and sets may share a component, and different disk formats may carry the same program with different hashes. These counts identify software records suitable for follow-up display checks. [TOSEC release](https://tosecdev.org/downloads/category/59-2025-03-13) · [MAME software lists](https://github.com/mamedev/mame/tree/mame0289/hash)

| TOSEC label | Games sets scanned | Sets with a match | Distinct shared SHA-1s | MAME software entries matched |
|---|---:|---:|---:|---:|
| Amstrad PCW | 6 | 0 | 0 | 0 |
| Enterprise 64 & 128 | 1,950 | 162 | 162 | 161 |
| Galaksija Galaksija | 68 | 47 | 47 | 47 |
| Spectravideo SVI-318 & SVI-328 | 34 | 0 | 0 | 0 |
| Thomson MO5 | 755 | 656 | 656 | 637 |
| Videoton TV-Computer | 287 | 243 | 243 | 243 |

**Commander X16.** TOSEC has 29 Games sets for the X16. Its VERA video controller specifies a 640 × 480 output coordinate space and independent horizontal and vertical scaling. The hardware reference explicitly describes 320 × 240 games. The mapper includes both as labeled 4:3 VERA canvas presets. The identities of the games using each setting still need verification. [VERA programmer’s reference](https://github.com/X16Community/x16-docs/blob/master/X16%20Reference%20-%2009%20-%20VERA%20Programmer%27s%20Reference.md)

**IBM PC compatibles.** MAME’s IBM 5150 software list includes separate CGA and EGA/Tandy disk parts for *Bombuzal* and an EGA requirement for *The Adventures of Captain Comic*. The adapter names can identify titles to check against emulator modes. A single adapter can offer several resolutions. Shared Atari ST lists likewise need a title-level check before their entries can characterize the Atari TT or Falcon. [IBM software list](https://github.com/mamedev/mame/blob/mame0289/hash/ibm5150.xml) · [ST software list](https://github.com/mamedev/mame/blob/mame0289/hash/st_flop.xml)

**CHIP-8.** The CHIP-8 database snapshot contains 521 programs, 585 distinct ROM SHA-1s and ten platform profiles. Joining each ROM’s declared `platforms` to `displayResolutions` gives the following possible grids before rotation. The count includes programs other than games. The separate `quirkyPlatforms` field describes additional compatibility and is excluded. Seven ROMs have a rotation field. A binary that can run at two resolutions still needs mode evidence before assigning it to just one grid. [Program metadata](https://github.com/chip-8/chip-8-database/blob/6952c3f7441c8dbbdb3cd6e2383a1f4a85cd57cc/database/programs.json) · [Platform profiles](https://github.com/chip-8/chip-8-database/blob/6952c3f7441c8dbbdb3cd6e2383a1f4a85cd57cc/database/platforms.json)

| Possible logical grids from declared platforms | Distinct ROM hashes |
|---|---:|
| 64 × 32 only | 310 |
| 64 × 32 or 128 × 64 | 247 |
| 64 × 64 only | 6 |
| No declared platform in this field | 22 |
| **Total** | **585** |

A SHA-1 comparison matched 67 ROM entries from MAME’s 71-entry CHIP-8 quickload list, including *15 Puzzle*, *Blinky* and *Blitz*. The 64 × 64 two-page variant matters for aspect grouping. The common 64 × 32 and 128 × 64 grids share a pixel-grid ratio but produce different integer scales. The mapper includes the two 2:1 grids documented by JAXE. Rotated programs and the two-page extension require separate presentation evidence. [JAXE core geometry](https://docs.libretro.com/library/jaxe/#core-provided-aspect-ratio) [MAME CHIP-8 quickloads](https://github.com/mamedev/mame/blob/mame0289/hash/chip8_quik.xml)

**Game-defined virtual screens.** Varvara programs can read and resize the screen where the host supports it. PuzzleScript games can specify a viewport in tiles with `flickscreen` or `zoomscreen`. Use a documented core or title viewport when one exists. These systems can also be labeled game-defined so the mapper distinguishes missing research from a deliberately variable display. [Varvara screen device](https://wiki.xxiivv.com/site/varvara.html) · [PuzzleScript viewport directives](https://www.puzzlescript.net/Documentation/prelude.html)
