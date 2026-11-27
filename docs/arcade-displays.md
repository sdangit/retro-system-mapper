# Arcade display inventory

The overview compares two common single-raster layouts for each of MAME and FinalBurn Neo. Search for `mame`, `fbneo`, `FinalBurn Neo` or `TATE` in either overview table. The horizontal layout uses a 4:3 reference frame. The vertical layout uses its 3:4 portrait counterpart. The mapper measures how much of each handheld panel the picture fills in the device’s usual playing position. It makes no shared pixel-resolution or integer-scale assumption across the sets.

The [arcade lookup](../dist/arcade.html) shows the actual recorded displays for a shortname such as `pacman` or `punchout`, or a driver family such as `cps1`. These four recommendations share their parent emulator's ES-DE launch routes. The folders `arcade`, `mame` and `fbneo` retain their upstream names and identities. A launcher listing establishes a frontend route. Game speed, controls and installation depend on the board and the handheld.

## What the counts measure

| Pinned input | Counted sets | Horizontal single raster | Vertical single raster | Remaining |
| --- | ---: | ---: | ---: | ---: |
| MAME 0.289, coin-input subset | 19,224 | 12,332 | 3,254 | 353 multiple displays, 104 vector, 2 LCD, 3,179 without a declared display |
| FBNeo 1.0.0.03, arcade-only DAT | 8,815 | 6,026 | 2,687 | 102 vector |

Counts include 12,410 MAME clones and 6,077 FBNeo clones. The MAME subset requires runnable, nonmechanical, non-BIOS, non-device entries declaring a coin input. This includes gambling machines and misses arcade games without a declared coin input. A runnable flag describes the machine entry. Driver completeness and title playability require separate evidence. [MAME XML command](https://docs.mamedev.org/commandline/commandline-all.html#listxml)

FBNeo supplies an intended aspect independently of orientation. Across all 8,815 sets, 6,028 report 4:3 (68.4%), 2,708 report 3:4 (30.7%) and 79 report another ratio. Requiring both a single raster and matching orientation and aspect yields 5,942 horizontal 4:3 and 2,686 vertical 3:4. For example, the FBNeo Punch-Out!! driver combines the displays into a single 2:3 picture. In MAME, the machine exposes two separate displays. Both records are available in the lookup. [Pinned FBNeo arcade DAT](https://github.com/libretro/FBNeo/blob/85c89235d5358aa3282d78d837e7682f77dee82f/dats/FinalBurn%20Neo%20%28ClrMame%20Pro%20XML%2C%20Arcade%20only%29.dat)

MAME reports the screen type, raster dimensions and cabinet rotation. Rotations of 90° and 270° place a conventional monitor vertically. The 4:3 and 3:4 comparison frames are estimates. An individual machine can have a widescreen monitor, an overlay, multiple displays or another presentation that needs its own evidence. For Pac-Man, MAME's 288 × 224 raster rotates 90° while FBNeo supplies the already oriented 224 × 288 grid and a 3:4 aspect. [MAME Pac-Man driver](https://github.com/mamedev/mame/blob/mame0289/src/mame/pacman/pacman.cpp)

## Geometry and packaging sources

MAME's official release also distributes the machine XML as a metadata-only archive. Version 0.289's archive has SHA-256 `d5d8f40223aef8afddbb846c003402d4e348d07d3a867e6686267895ddbd2817`. The committed inventory records the digest of the locally generated **uncompressed** XML used here. [Official MAME release XML](https://github.com/mamedev/mame/releases/download/mame0289/mame0289lx.zip)

Pleasuredome publishes separate DATs for split, merged and non-merged packaging. Its 0.289 split DAT at revision `38d93f48ee669d8c414dfc71e937e69e0d7e4919` contains one XML with 43,394 machine names and ROM declarations. It has no display elements or cabinet rotation fields. Of the coin-input subset above, 18,981 shortnames occur in that DAT. The packaging DAT and the emulator's machine model answer different questions. The inspected metadata archive has SHA-256 `285bf73908c6628529621f5d71cbda5197e7c14c0d6bb6082a5b88608df231c3`. [Pinned split DAT](https://github.com/pleasuredome/pleasuredome/blob/38d93f48ee669d8c414dfc71e937e69e0d7e4919/mame/MAME%200.289%20ROMs%20%28split%29.zip) · [Pleasuredome packaging definitions](https://pleasuredome.github.io/pleasuredome/mame/)

## Preview a folder split

From the repository root, pass the existing arcade folder to the read-only CLI. It prints a JSON manifest and uses the same display-fit ranking as the overview with the owned devices from `data/devices.json`. Browser-local edits apply only inside that browser.

```sh
python3 -m tools.arcade_plan /path/to/ROMs/fbneo --catalog fbneo
python3 -m tools.arcade_plan /path/to/ROMs/mame --catalog mame
```

Each group lists matched games and the archives needed at its destination. A dependency shared by both orientations can appear at both destinations. The manifest flags absent parent or BIOS archives, other media such as samples or CHDs, ambiguous filenames and special display layouts for review. Set verification here uses shortnames and declared dependencies. Packaged variants can differ, and a fully non-merged archive may already contain its parent or BIOS data. Gameplay and archive contents require separate checks.

With the current owned inventory, horizontal sets target Pocket Nova and vertical sets target RG CubeXX. ES-DE folder names are marked as suggestions. A handheld with an unknown stock ROM path still gets its display group. Supply `--vertical-folder NAME` once its folder is confirmed to include it in the destination manifest. The corresponding horizontal option works the same way. Use `--horizontal-device ID` and `--vertical-device ID` to override the target within the eligible owned inventory. Files stay in place throughout the preview.

## Reproduce the inventories

A normal site build reads the committed snapshots. To refresh them with the pinned sources and MAME 0.289, run the following from the repository root.

```sh
python3 -m tools.catalog fetch
mame -noreadconfig -listxml > .cache/mame-0.289.xml
python3 -m tools.arcade_sets --mame .cache/mame-0.289.xml
python3 -m tools.mapping_routes --directories > data/imports/esde-directories.json
python3 -m tools.mapping_routes --check
make build
```

All seven upstream ES-DE profiles are covered. They declare 195 unique directory names (194 on Haiku, where `vircon32` is absent). Of those names, 180 resolve to one canonical entry and `nds` is shared by Nintendo DS and DSi. The remaining 14 have identity review notes in the [folder index](../dist/directories.html). It distinguishes a listed launcher, a placeholder and an absent definition for each OS. [Pinned ES-DE system configurations](https://git.es-de.org/application/es-de-frontend/src/commit/273f3c207f9c487281232006fd54c95bcf41c592/resources/systems)
