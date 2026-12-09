# Retro System Mapper

Map original systems to the handhelds and computers that suit their displays, controls and emulators. A system can have a primary home and overlap with other devices. The catalog also keeps systems that currently have no suitable destination.

RetroCatalog by Jipsony supplies handheld listings and performance grades. The community Handhelds spreadsheet maintained by u/timeisart supplies additional display and control details. The mapper uses those inputs to calculate display fit and recommendations. [Data source credits](DATA-SOURCES.txt)

The Game Boy Advance is a useful first example. Its 240 × 160 LCD image fits the newer RG SP at exactly 3× in both directions. That establishes a display match. The installed stock firmware, emulator build and input setup still need a gameplay check before deployment. The six-button Pocket Classic offers a different advantage for fighting games, while a two-display arcade title can rule out both handhelds before ranking starts.

## Open the handheld overview

If you have a release ZIP, extract the entire archive and open `index.html`. Each page shows the website version in its footer.

Run `make build` from the repository root with Python 3.9 or newer and Node.js on your path, then open [dist/index.html](dist/index.html). The generated site works offline. The initial view uses **Display first**, **Aspect fit**, and matching aspect ratios. Each documented source mode gets one primary when a target qualifies. **Allow overlap** adds qualifying handhelds in that primary’s aspect-ratio group. A manual primary can come from any qualifying group and determines where that mode overlaps. Mode links in the handheld table open the corresponding Display Explorer comparison.

Enable **Allow different aspect ratios** to consider other panel shapes. The minimum uses **aspect-fit coverage** in both scaling modes and defaults to 60%. **Integer fit** also requires at least 1× and ranks display fit by the area the integer-scaled picture actually uses. Unknown source resolution or a source too large for the panel leaves that mode unassigned. With equal coverage, the higher integer multiplier or larger aspect-fit rendering wins. Both panels of a paired system must qualify.

Two optional screen-layout fallbacks let a single display show both game screens or a dual-screen handheld use its best panel for a single-screen game. Qualifying devices with the original screen arrangement get automatic priority. The handheld table names each selected fallback layout, and its link opens that preview.

Choose **Controls first** to prioritize native controls and original button layout. Click a matrix cell to inspect coverage, controls and the reason for a placement or exclusion. RetroCatalog estimates can break ties within a panel-shape group. Collection order settles remaining ties. Under **Recommendation settings**, you can pick a primary for any mode among its qualifying targets. Emulator availability and gameplay research are available on the Review page. [Display calculations](docs/display.md) · [Performance estimates](docs/performance.md)

Open **Edit my handhelds**, type a brand or model, select the matching device and choose **Add handheld**. Under **Collection order**, move aspect-ratio groups and the handhelds within each group using the arrows. Clear **Group by aspect ratio** to move a handheld across groups. When adding to a custom order, a new handheld joins its last matching group or goes before the first wider group. **Sort groups by aspect ratio** restores narrowest-to-widest order and keeps the current device order within each group. Both tables follow this order, and the first handheld wins any remaining tie for a single placement. You can also remove a device here. Both overview tables and the Display Explorer follow the edited collection. The browser saves the selection locally. Keep the generated `dist/models/` folder beside the HTML files when copying the site. The folder CLI uses your [exported mapping](#create-a-device-folder-tree). The standalone inventory and arcade tools retain their existing device settings. See [handheld catalog coverage](docs/handheld-models.md).

The [mapping review](dist/review.html) lists core input bindings for each system. A documented way to operate the standard controller through a handheld’s recorded controls qualifies as an alternate binding. Each route identifies the core, setup and limitations. Optional controllers and game-specific bindings appear alongside it. For example, the six-button Pocket Classic can place Jaguar Pro Controller actions on its upper face buttons after a RetroArch remap. Its touchscreen can also host the Jaguar keypad. Browse the [Libretro core index](dist/review.html#libretro) to see which systems each core names, including machines that share a frontend folder or have no ES-DE entry. The [MAME machine index](dist/discovery.html#mame-machines) groups software-bearing machines by driver and preserves model variants. The [discovery review](dist/discovery.html) covers additional systems and unresolved frontend names. You can also print the mapping report as JSON with `python3 -m tools.mapping`.

Open the [display explorer](dist/display.html) to inspect a specific pairing. The picker searches the full system matrix by system name, canonical ID and recorded frontend folder aliases. For example, `gba` finds Game Boy Advance and `nds` finds both Nintendo DS and Nintendo DSi. Use the arrow keys and Enter to select a result, or Escape to return to the current comparison. The [display guide](docs/display.md) explains the calculations. The [coverage notes](docs/explorer-coverage.md) distinguish measured pixel modes, TV output modes and monitor-only comparisons. Select a source video mode to compare panel usage at integer scale and aspect fit. To export a standalone Display Explorer for the built-in handhelds, run `python3 -m tools.explorer --output display.html`. For NTSC NES and SNES, compare the active picture inside its CRT reference frame. The Nintendo DS illustrates the two-screen requirement. The [arcade inventory](dist/arcade.html) lets you look up individual drivers and sets.

Use `python3 -m tools.arcade_plan /path/to/ROMs/mame --catalog mame` or substitute `fbneo` for both names to preview a split of your own archives and their dependencies. The overview has separate **Horizontal (4:3)** and **Vertical (3:4 · TATE)** rows for MAME and FBNeo. Select **Arcade layouts** to see all four together. The [ES-DE folder index](dist/directories.html) covers all 195 upstream names across the seven pinned profiles, including shared folders and OS-specific placeholders. [Arcade sources and counting rules](docs/arcade-displays.md)

## Compare the owned handhelds

From the repository root, run either comparison offline with Python 3.9 or newer.

```sh
python3 -m tools.compare gba
python3 -m tools.compare ds
```

The GBA report shows the largest exact integer image on each full panel, the percentage of panel area it uses, and the upstream Android launcher choices. The DS, DSi and 3DS reports fit the upper and lower source images to each physical panel independently. Installed software and gameplay still need observation on each owned unit.

## Create a device folder tree

In the overview, open **Recommendation settings → Export folder mapping**. The JSON captures your devices, ranking settings, manual picks and assignments for every mode. Folder tools use the combined destinations for each system, creating one folder per target. Table filters affect only the display.

```sh
python3 -m tools.folders --create-folders --profile handheld-mapping.json --output ./handhelds
```

The command previews the directories. Add `--apply` to create them. It takes no ROM source. Running it again preserves the contents of existing directories. Each device gets its own directory, including devices with zero assignments. System directories use a recorded device folder or an unambiguous Android ES-DE folder on devices with that frontend. Otherwise they use the canonical system ID as a staging name. The preview labels which convention it used. A staging name may need translation before copying to a launcher.

To relocate an existing directory, specify its canonical system ID and its actual path. The name and location are yours. For example, this previews a move when the mapping assigns GBA to the RG SP.

```sh
python3 -m tools.folders --move-folders --profile handheld-mapping.json --output ./handhelds \
  --from-folder nintendo.game-boy-advance "./My cartridge backups" --device rg-sp
```

`--reorganize-folders` is an alias for `--move-folders`. Add `--apply` to move the **entire** named directory, including every file inside. Repeat `--from-folder SYSTEM_ID PATH` for more directories. A unique mapped target is automatic. For overlapping assignments, choose one destination with `--device`. The command checks the batch before starting and uses one same-filesystem rename per directory. Destinations must be absent or empty. An interruption can leave earlier moves completed. External playlist references, saves and dependencies outside the named directory need separate review.

## CRT, arcade and staging tools

The CubeXX arcade collections live under `/path/to/FBNeo` and `/path/to/MAME`. The [RG CubeXX arcade organizer guide](docs/arcade-organizer.md) covers the FBNeo rebuild and sorting by orientation. For a smaller card menu, use the full preview and export commands for [MAME 1G1R](docs/arcade-organizer.md#copy-one-mame-release-per-family) or [FBNeo 1G1R](docs/arcade-organizer.md#select-one-release-per-game-family).

To sort intact arcade archives into local `horizontal/` and `vertical/` folders, use `python3 -m tools.arcade_organize PATH --catalog fbneo` (or `mame`). Add `--apply` to execute the preview. [Organization and manifests](docs/arcade-displays.md#organize-a-local-rom-folder-by-orientation)

For a full MAME machine collection, `python3 -m tools.arcade_organize PATH --catalog mame --list-vertical` lists portrait machine shortnames. Use `--cubexx` to preview the RG CubeXX stock `MAME/` and `VARCADE/` folders. [Full MAME coverage and stock folder routing](docs/arcade-displays.md#find-vertical-machines-in-a-full-mame-set)

Run comparisons with `python3 -m tools.compare nes`, `snes`, `pacman`, `sf2` or `punchout` as the final argument. NES and SNES use the documented NTSC modes. Arcade results use each machine's display count, rotation and original controls.

For the inventory command, first [populate the source cache](maintainer/README.md#populate-the-source-cache). From the repository root, substitute the paths to your own folders. These tools print their results and keep the library read-only.

```sh
mkdir -p .cache
python3 -m tools.inventory /path/to/ROMs > .cache/inventory.json
python3 -m tools.staging_report .cache/inventory.json > .cache/inventory.html
python3 -m tools.gba_preview /path/to/ROMs/gba > .cache/gba-preview.json
python3 -m tools.gba_preview /path/to/ROMs/gba --target-rom-root /path/to/card/ROMS
```

Inventory uses the pinned macOS ES-DE profile from the source cache. Local systeminfo.txt can supply the folder's identity and extension list. The scanner reports untested folders under __UNUSED separately and checks local M3U/CUE references. It counts matching files independently of title identity, playability and archive contents. Two folders sharing a canonical ID keep separate counts. The HTML report and private filenames belong outside version control.

The RG SP preview covers native .gba files and records source sizes and relative paths. With an explicit destination it distinguishes new paths, matching content and conflicts. Identical-size existing files get SHA-256 comparisons. It accounts for case-insensitive destination names and avoids traversing symlinks. The preview does not change files and makes no claim about installed firmware, save compatibility or gameplay.

## Maintaining the project

For tests, source imports, design notes and archived research, see the [maintainer guide](maintainer/README.md).
