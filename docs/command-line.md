# Command-line tools

## Compare the built-in handhelds

From the repository root, run either comparison offline with Python 3.9 or newer.

```sh
python3 -m tools.compare gba
python3 -m tools.compare ds
```

The GBA report shows the largest exact integer image on each full panel, the percentage of panel area it uses, and the upstream Android launcher choices. The DS, DSi and 3DS reports fit the upper and lower source images to each physical panel independently. The report uses the built-in device profiles.

## Create a device folder tree

In the overview, open **Mapping settings → Export folder mapping**. The JSON captures your devices, ranking settings, manual picks and assignments for the applied system set. Excluded systems and pending edits stay out of the export. **All qualifying handhelds** can create destinations across aspect groups. To transfer all custom sets and drafts, use [Export settings](my-handhelds.md#backup-and-restore). Folder tools use the combined destinations for each system, creating one folder per target. Table filters affect only the display.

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

The [RG CubeXX arcade organizer guide](arcade-organizer.md) covers the FBNeo rebuild and sorting by orientation. For a smaller card menu, use the full preview and export commands for [MAME 1G1R](arcade-organizer.md#copy-one-mame-release-per-family) or [FBNeo 1G1R](arcade-organizer.md#select-one-release-per-game-family).

To sort intact arcade archives into local `horizontal/` and `vertical/` folders, use `python3 -m tools.arcade_organize PATH --catalog fbneo` (or `mame`). Add `--apply` to execute the preview. [Organization and manifests](arcade-displays.md#organize-a-local-rom-folder-by-orientation)

For a full MAME machine collection, `python3 -m tools.arcade_organize PATH --catalog mame --list-vertical` lists portrait machine shortnames. Use `--cubexx` to preview the RG CubeXX stock `MAME/` and `VARCADE/` folders. [Full MAME coverage and stock folder routing](arcade-displays.md#find-vertical-machines-in-a-full-mame-set)

Run comparisons with `python3 -m tools.compare nes`, `snes`, `pacman`, `sf2` or `punchout` as the final argument. NES and SNES use the documented NTSC modes. Arcade results use each machine's display count, rotation and original controls.

For the inventory command, first [populate the source cache](../maintainer/README.md#populate-the-source-cache). From the repository root, substitute the paths to your own folders. These tools print their results and keep the library read-only.

```sh
mkdir -p .cache
python3 -m tools.inventory /path/to/ROMs > .cache/inventory.json
python3 -m tools.staging_report .cache/inventory.json > .cache/inventory.html
python3 -m tools.gba_preview /path/to/ROMs/gba > .cache/gba-preview.json
python3 -m tools.gba_preview /path/to/ROMs/gba --target-rom-root /path/to/card/ROMS
```

Inventory uses the pinned macOS ES-DE profile from the source cache. Local systeminfo.txt can supply the folder's identity and extension list. The scanner reports untested folders under __UNUSED separately and checks local M3U/CUE references. It counts matching files independently of title identity, playability and archive contents. Two folders sharing a canonical ID keep separate counts. The HTML report and private filenames belong outside version control.

The RG SP preview covers native .gba files and records source sizes and relative paths. With an explicit destination it distinguishes new paths, matching content and conflicts. Identical-size existing files get SHA-256 comparisons. It accounts for case-insensitive destination names and avoids traversing symlinks. The preview does not change files and makes no claim about installed firmware, save compatibility or gameplay.
