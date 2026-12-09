# No-Intro DAT census and display evidence

This census uses the December 9, 2026 DAT-o-MATIC Daily Pack with the **DAT, Aftermarket** options. All 434 DATs parsed as XML. The inventory records each source path, header ID, label, version, SHA-256, record count, file count, categories and occurrences of dimensions in names. The 434 files have 401 distinct header labels. Thirty-three numbered editions have a corresponding dated label. Fifty-one DATs are in an Aftermarket subdirectory. [Official download guide](https://wiki.no-intro.org/index.php?title=DAT-o-MATIC_Guide) · [Per-DAT inventory](../../data/imports/nointro-dat-inventory.json)

| Pack branch | DATs | Set records | File records | Sets explicitly categorized as Games |
|---|---:|---:|---:|---:|
| No-Intro | 341 | 258,157 | 2,018,941 | 37,718 |
| Non-Game | 3 | 694 | 1,438 | 13 |
| Non-Redump | 37 | 2,216 | 12,507 | 51 |
| Redump Custom | 7 | 14,275 | 14,283 | 12,851 |
| Source Code | 19 | 133 | 245 | 3 |
| Unofficial | 27 | 24,316 | 129,460 | 192 |
| **Total** | **434** | **299,791** | **2,176,874** | **50,828** |

These totals count XML records in each file. Region, revision, disk number, aftermarket releases, numbered editions, alternate dump formats, DLC and non-game assets affect the interpretation. A single platform may have several DATs. For example, Atari ST has both logical media and flux. Across all six branches 236,685 set records omit the category, including all 242 in the dated SG-1000 / SC-3000 DAT. A count of explicitly labeled Games therefore undercounts software recognizable as games, and a raw set count can count one title several times. The seven Redump Custom DATs in this pack are a separate distribution from the official Redump census. [Inventory](../../data/imports/nointro-dat-inventory.json) · [Redump coverage](research-redump.md)

## Where the DATs supply game-specific dimensions

No set or file element has a structured screen, width, height or resolution field. A search for dimension pairs in set names across the entire pack found seven DATs with hits. Two provide especially clear evidence for gameplay profiles. The other five include examples such as a C64 game titled *10x10*, an EPUB asset, a SpotPass identifier and wallpapers. File names produce additional asset and identifier hits. The inventory keeps these counts separately. [Inventory and observed XML fields](../../data/imports/nointro-dat-inventory.json)

**Java ME.** The J2ME DAT contains 309 software records. Exactly 305 name one handset-build size, across 26 distinct sizes. Of those, 218 are portrait, 62 square and 25 landscape. Among the 250 records explicitly categorized as Games, 246 give a size. The 56 *Peggle* records alone name 13 different sizes. Build frequency describes this preservation sample, and the handset label identifies the target size for that build. The game's visible picture can occupy a smaller rectangle. [No-Intro Daily Pack](https://datomatic.no-intro.org/index.php?page=download&op=daily&s=31) · [Per-DAT counts](../../data/imports/nointro-dat-inventory.json)

| Target size in build name | All records | Games-category records | Aspect |
|---|---:|---:|---|
| 240 × 320 | 63 | 51 | 3:4 |
| 128 × 128 | 51 | 41 | 1:1 |
| 128 × 160 | 46 | 31 | 4:5 |
| 176 × 208 | 43 | 36 | 11:13 |
| 176 × 220 | 27 | 17 | 4:5 |
| 320 × 240 | 8 | 8 | 4:3 |

The mapper’s current 240 × 320 and 320 × 240 FreeJ2ME-Plus presets account for 71 of the 305 labeled builds by exact size. The core documents 15 of the 26 observed sizes, covering 278 records, including 221 categorized as Games. The strongest additional candidates are **128 × 128, 128 × 160, 176 × 208 and 176 × 220**. These four cover a further 167 records. The two 4:5 settings use the same shape in aspect fit and different source grids in integer fit. Some builds name a height such as 298 or 299 pixels, which requires further evidence before treating it as a selectable full phone framebuffer. [FreeJ2ME-Plus phone-resolution options](https://docs.libretro.com/library/freej2me_plus/) · [Current mapper source modes](../../data/display-modes.json)

**Palm OS.** The Palm OS Digital DAT contains 594 records. Six explicitly labeled HiRes records pair *Snails*, *Solitaire* and *Trivial Pursuit* with **320 × 320** and **480 × 320** builds of each title. These are leads for device-specific Palm presets. The existing mapper profile represents the Mu core’s Palm m515 frame including its input area. A matching emulator/device profile is needed to turn these six release labels into a high-resolution mapper mode. [Per-DAT inventory](../../data/imports/nointro-dat-inventory.json) · [Existing Palm frame](../../data/display-modes.json)

## Retro computer records matched to MAME

For the dated standard exports below, each DAT set qualified as a match if at least one of its ROM SHA-1 values appeared in the named MAME 0.289 software list. The full inventory also records how many MAME entries and distinct hashes matched. The shared SG-1000 / SC-3000 source illustrates why a cross-check matters. SG-1000 cartridges and SC-3000-specific BASIC cartridges share a No-Intro label. The MAME lists identify useful hardware-specific samples. A given set can contain multiple components, especially on disk-based systems. [MAME 0.289 software lists](https://github.com/mamedev/mame/tree/mame0289/hash) · [Inventory and per-list joins](../../data/imports/nointro-dat-inventory.json)

| No-Intro dated DAT | Sets | MAME list | Sets with a matching component |
|---|---:|---|---:|
| Acorn Archimedes | 294 | archimedes | 110 |
| Atari ST | 404 | st_flop | 304 |
| IBM PC and Compatibles (Flux) | 332 | ibm5150, ibm5150_cass, ibm5150_hdd | 0 |
| MSX | 945 | msx1_cart | 847 |
| MSX2 | 198 | msx2_cart | 192 |
| NEC PC-98 | 24 | pc98, pc98_flop_orig, pc98_hdd | 0 |
| Sega SG-1000 / SC-3000 | 242 | sg1000 | 209 |
| Sega SG-1000 / SC-3000 | 242 | sc3000_cart | 24 |
| Sharp X68000 (Flux) | 1 | x68k_flop | 0 |

For example, *Air Supremacy* matches MAME Archimedes entry `airsuprm`, and *10th Frame* matches Atari ST entry `10frame`. The latter identifies an ST release without establishing a Falcon or TT display mode. The mismatches across flux and decoded disk images can reflect the representation of the same software. Use the joined titles to measure a core’s reported mode or consult a hardware-specific manual. [Archimedes software list](https://github.com/mamedev/mame/blob/mame0289/hash/archimedes.xml) · [Atari ST software list](https://github.com/mamedev/mame/blob/mame0289/hash/st_flop.xml) · [Unresolved computer and virtual displays](preservation-display-research.md)

The official Game & Watch DAT in this pack independently confirms the previous comparison’s 53 set records. The file entry for *Boxing* includes a separate 256-byte melody. A model identifier or checksum can join these records to LCD artwork; the DAT contains no LCD dimensions. [Game & Watch physical-layout census](../explorer-coverage.md#nintendo-game--watch-layout-coverage)

## Reproduce

Run the census against an extracted Daily pack. Supply the directory of software-list XMLs from MAME 0.289 to reproduce the computer joins.

```sh
python3 -m maintainer.nointro_inventory "/path/to/extracted/No-Intro Love Pack (DAT) (Aftermarket) (2026-12-09)" data/imports/nointro-dat-inventory.json --mame-hash-dir /path/to/mame/hash
```
