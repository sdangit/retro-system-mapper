# Arcade display inventory

The overview compares two common single-raster layouts for each of MAME and FinalBurn Neo. Search for `mame`, `fbneo`, `FinalBurn Neo` or `TATE` in either overview table. The horizontal layout uses a 4:3 reference frame. The vertical layout uses its 3:4 portrait counterpart. The mapper measures how much of each handheld panel the picture fills in the device’s usual playing position. Integer fit uses a named game in each orientation. Deathsmiles supplies a 320 × 240 landscape example. Mushihimesama supplies a 240 × 320 portrait example after cabinet rotation. The lookup gives the actual raster for each set.

For a 3:4 game, a square CubeXX uses 75% of its panel and a 3:5 Zero 40 uses 80%. With the Zero 40 as primary, choose [All qualifying handhelds](my-handhelds.md#get-started) to see the CubeXX under **Also fits** when both pass the other checks.

The **arcade lookup** shows the actual recorded displays for a shortname such as `pacman` or `punchout`, or a driver family such as `cps1`. These four recommendations share their parent emulator's ES-DE launch routes. The folders `arcade`, `mame` and `fbneo` retain their upstream names and identities. A launcher listing establishes a frontend route. Game speed, controls and installation depend on the board and the handheld.

Search for `19xxu` and leave **Inventory** set to **Both** to compare how the two catalogs describe the same vertical game. FBNeo gives the displayed 224 × 384 picture and its intended 3:4 shape. MAME gives the 384 × 224 grid and the cabinet’s 270° rotation.

![Two results for 19xxu. The Recorded display column shows a vertical raster for both drivers and a 270° rotation for MAME.](images/arcade-lookup.png)

## What the counts measure

| Pinned input | Counted sets | Horizontal single raster | Vertical single raster | Remaining |
| --- | ---: | ---: | ---: | ---: |
| MAME 0.289, coin-input subset | 19,224 | 12,332 | 3,254 | 353 multiple displays, 104 vector, 2 LCD, 3,179 without a declared display |
| FBNeo 1.0.0.03, arcade-only DAT | 8,815 | 6,026 | 2,687 | 102 vector |

Counts include 12,410 MAME clones and 6,077 FBNeo clones. The overview and arcade lookup use runnable, nonmechanical MAME entries declaring a coin input, excluding BIOS and device entries. This includes gambling machines and misses arcade games without a declared coin input. The MAME archive organizer and placement planner use the full 50,368-record index from the same XML. A runnable flag describes the machine entry. Driver completeness and title playability require separate evidence. [MAME XML command](https://docs.mamedev.org/commandline/commandline-all.html#listxml)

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

With the current owned inventory, horizontal sets target Pocket Nova and vertical sets target the RG CubeXX's owner-confirmed `VARCADE` folder. ES-DE folder names are marked as suggestions. Use `--vertical-folder NAME` or `--horizontal-folder NAME` to override a folder, and `--horizontal-device ID` or `--vertical-device ID` to override the target within the eligible owned inventory. Files stay in place throughout the preview.

All seven upstream ES-DE profiles are covered. They declare 195 unique directory names (194 on Haiku, where `vircon32` is absent). Of those names, 180 resolve to one canonical entry and `nds` is shared by Nintendo DS and DSi. The remaining 14 have identity review notes in the **folder index**. It distinguishes a listed launcher, a placeholder and an absent definition for each OS. [Pinned ES-DE system configurations](https://git.es-de.org/application/es-de-frontend/src/commit/273f3c207f9c487281232006fd54c95bcf41c592/resources/systems)

## Emulator routes and 2026 maintenance check

As of 2026-11-26, FinalBurn Neo is under active development. That day's upstream commit changed three emulated processors. The lookup uses the earlier pinned FBNeo DAT above. Verify a game's files against the DAT for the build on the handheld. [FBNeo commit b7a0816](https://github.com/finalburnneo/FBNeo/commit/b7a0816ec24f078f49a964b438a6dad8bbfabe5a) · [FBNeo core and DAT guide](https://docs.libretro.com/library/fbneo/)

| Emulator | RetroArch (libretro core) | Standalone app |
| --- | --- | --- |
| MAME | Android ARM64 builds include current arcade MAME and MAME 2003-Plus. The latter can suit slower handhelds and uses its own evolving DAT. The display inventory targets MAME 0.289. [Android builds](https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/) · [Core and set versions](https://docs.libretro.com/guides/arcade-getting-started/) | MAME supports Linux builds. On Android, MAME4droid Current specifies 0.289 at this check. The separate 0.139u1 app specifies 0.139 sets. [MAME Linux builds](https://docs.mamedev.org/initialsetup/compilingmame.html) · [MAME4droid Current](https://github.com/seleuco/MAME4droid-Current) · [0.139u1 developer listing](https://play.google.com/store/apps/details?id=com.seleuco.mame4droid) |
| FBNeo | The team maintains a libretro port. Android ARM64 has a published core. [Team FBNeo](https://github.com/finalburnneo/FBNeo) · [Android builds](https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/) | Upstream publishes a Linux x86-64 SDL2 build and describes its Linux standalone port as lacking active maintenance. ARM stock Linux and Android need a build for the specific device and OS. [Upstream builds and port status](https://github.com/finalburnneo/FBNeo/releases) |

On stock Linux, check the firmware's emulator menu for the selected core and version. For example, Anbernic lists arcade and MAME support for the RG CubeXX but leaves the emulator revisions unspecified. [RG CubeXX specifications](https://win.anbernic.com/product/486.html)

The original arcade board determines the workload. FBNeo covers a selection of 2D arcade hardware. MAME also covers polygon systems. Pac-Man, a CPS fighter and a later CAVE CV1000 shooter exercise different hardware even when all three fit the same handheld. Assess each game's speed and audio with its actual emulator settings. In FBNeo, rewind, runahead and shaders can add overhead. For MAME games that use polygon hardware, MAME4droid flags late-1990s 3D as demanding even on Android. [FBNeo CV1000 driver](https://github.com/finalburnneo/FBNeo/blob/master/src/burn/drv/cave/d_cv1k.cpp) · [FBNeo performance notes](https://docs.libretro.com/library/fbneo/) · [MAME4droid hardware guidance](https://github.com/seleuco/MAME4droid-Current)

Check cabinet controls separately. A six-button fighter can use the Pocket Classic's six face buttons. A driving game also needs steering and pedal mappings, and a trackball game needs a usable pointer or substitute. The six-button Pocket Classic has no analog stick. [Owned handheld controls](../data/devices.json) · [FBNeo control mapping](https://docs.libretro.com/library/fbneo/#mapping) · [MAME input configuration](https://docs.mamedev.org/usingmame/ui.html#configuring-inputs)

## Organize a local ROM folder by orientation

For MAME and FBNeo command examples, see the [RG CubeXX organizer guide](arcade-organizer.md).

Run these commands from the repository root. The first previews the split. The second moves the archives and saves the exact move and copy paths. Use a new filename for each manifest.

```sh
python3 -m tools.arcade_organize /path/to/fbneo_full --catalog fbneo
python3 -m tools.arcade_organize /path/to/fbneo_full --catalog fbneo --apply --manifest fbneo-moves.json
```

For a MAME collection use `--catalog mame`. Supply `--dat PATH` to use an FBNeo arcade XML DAT or MAME listxml for a particular emulator build. With the default FBNeo snapshot, selected older shortnames have additional [pinned historical records](../data/imports/fbneo-legacy-layouts.json). The optional `--verify-mame` argument uses a locally installed MAME matching the pinned version. For an otherwise unmatched FBNeo ZIP, it requires the same MAME shortname, all distinguishing ROM CRC/size pairs, and no unrecognized members before using MAME's screen record. The manifest identifies those matches. Compatibility with FBNeo needs separate evidence.

The organizer scans top-level ZIP and 7z files and its own `horizontal/` and `vertical/` directories. Each clone follows its own display. Differently oriented clones receive copies of required parent archives. Shared BIOS originals stay at the root, with copies in each folder that needs them. Dependency copies are byte-verified. Merged archives stay intact. An embedded clone cannot be moved independently. The organizer uses the recorded orientation for a single display, including vector displays and widescreen games. Conflicting aspect and orientation, multiple displays, unmatched names and companion directories are recorded for review. The manifest distinguishes absent dependencies and external-media notes from orientation. A game can have a known orientation and still require samples, a CHD, or an emulator-specific ROM path.

Existing metadata, saves, media directories and frontend configuration stay in place. A frontend that scans only the top level needs both subfolders added to its game paths. After an interruption, rerun with the same catalog and options. The organizer checks existing shared copies and refuses conflicting destinations.

### Find vertical machines in a full MAME set

The following commands list vertical machine shortnames and preview an in-place split for RG CubeXX stock OS. Run each against one merged, non-merged or split **machine ROM** collection. Add `--apply` to the second command to execute it. A manifest is optional.

```sh
python3 -m tools.arcade_organize "/path/to/MAME 0.289 ROMs (merged)" --catalog mame --list-vertical
python3 -m tools.arcade_organize "/path/to/MAME 0.289 ROMs (merged)" --catalog mame --cubexx
```

The offline index covers machines with and without coin inputs, consoles, computers, handhelds, mechanical machines, BIOSes and devices. A merged archive is placed by its own shortname. Games distributed as separate Software List cartridges or disks use their host machine and are outside this machine-ROM index.

Both archive tools recognize the `(merged)`, `(split)`, and `(non-merged)` suffixes on standard `MAME <version> ROMs (...)` folder names. For a renamed folder, select `--packaging merged`, `split`, or `non-merged` explicitly. The default for an unlabeled folder is split. A split clone brings along its available parent, BIOS and device archives. A merged parent brings along BIOS and device dependencies for the family, including variants inside the parent ZIP. Non-merged assumes parent ROMs are embedded and retains separate BIOS and device archives. For collections that also embed BIOS and device ROMs, such as Pleasuredome's non-merged release, select `--packaging fully-non-merged` to skip redundant ROM copies. All four modes retain external disk and sample notes. [MAME set packaging](https://pleasuredome.github.io/pleasuredome/mame/#merging-explained)

For raster CRTs and vector monitors the classifier uses the cabinet rotation. For LCD and SVG displays it applies rotation to the grid before comparing width and height. For example, Vectrex and Game & Watch *Spitball Sparky* are vertical. The GP32's 240 × 320 LCD rotates 270° and is presented horizontally. Machines with no screen, multiple screens, an ambiguous tall unrotated raster, or indeterminate geometry have no assigned orientation. The XML omits physical aspect overrides and the positions of multiple screens. [MAME screen aspect defaults](https://github.com/mamedev/mame/blob/mame0289/src/emu/screen.cpp#L729-L758)

With `--cubexx`, the organizer puts identified portrait machines and their available dependencies in `VARCADE/`. Horizontal and undetermined MAME machines go in `MAME/`. The preview counts undetermined machines separately and the optional manifest gives the reason for each. Unknown shortnames and archives with companion-directory conflicts stay for review. Support archives follow dependency rules. For an FBNeo source, `--cubexx` uses `FBNEO/` and `VARCADE/`. The folder names come from the owner's stock OS. Core revision, ROM compatibility and performance on the device require separate verification. [CubeXX inventory](../data/devices.json)

### Copy one parent set per game

Use `--copy-parents-to DIR` to build a smaller collection alongside the full set. The export selects the DAT parent (a playable entry without `cloneof`) and includes its available required BIOS and device archives. A missing parent has no automatic regional substitute. The parent's display determines the destination even when a clone has a different orientation. Merged ZIPs stay intact and may contain clone data internally.

```sh
python3 -m tools.arcade_organize /path/to/fbneo_full --catalog fbneo --verify-mame --copy-parents-to /path/to/fbneo_parents
```

The command previews the export. Add `--apply` to copy and verify the archives. An existing parent-only export can be resumed. Use `--manifest FILE` for the selected games, skipped clones, required archives and review notes.
