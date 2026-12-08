# Organize MAME and FBNeo ROMs for the RG CubeXX

Run the commands below in the same terminal on the Mac with `roms2` mounted. The organizer ships with its display and dependency catalogs. Start in the repository:

```sh
cd /path/to/retro-system-mapper
```

`--list-vertical` prints one portrait machine shortname per line, such as `galaga`. The default action previews moves and dependency copies. Adding `--apply` sorts archives **inside the directory you pass** and verifies the resulting inventory. On the CubeXX, `--cubexx` uses these stock folder names:

| Source | Vertical | Other destinations |
| --- | --- | --- |
| MAME | `VARCADE/` | `MAME/` receives horizontal machines and machines with undetermined orientation, including multiple-screen systems. |
| FBNeo | `VARCADE/` | `FBNEO/` receives horizontal games. Ambiguous and unmatched games stay in place for review. |

The vertical list counts games. The destination folder can also contain parent, BIOS, and device ZIPs needed by those games. A JSON manifest is optional. To save one, add `--manifest PATH` with a new filename in an existing writable directory.

## Pleasuredome MAME 0.289

Set the paths once:

```sh
mame_root='/path/to/MAME'
merged="$mame_root/MAME 0.289 ROMs (merged)"
split="$mame_root/MAME 0.289 ROMs (split)"
nonmerged="$mame_root/MAME 0.289 ROMs (non-merged)"
```

| Collection | Packaging option | What travels with a game |
| --- | --- | --- |
| Merged | `merged` | The parent ZIP stays intact and follows the parent's orientation. The organizer includes available external BIOS and device ZIPs needed by the parent **or its embedded clones**. |
| Split | `split` | Each clone follows its own orientation. The organizer places its available parent, BIOS, and device ZIPs in the same destination, copying shared dependencies when needed in both folders. |
| This non-merged collection | `fully-non-merged` | Each game ZIP is expected to contain its parent ROMs, BIOS, and device ROMs. Your `galaga.zip` and `mslug3h.zip` each passed MAME 0.289 verification on their own. This mode skips extra dependency ZIP copies. |

The folder name `(non-merged)` alone selects the more conservative `non-merged` mode, which retains external BIOS and device ZIPs. Select `fully-non-merged` explicitly for this collection. CHDs and audio samples are separate in all three collections. The organizer reports external-media notes and leaves those files in their existing locations.

**List vertical games in one collection.** This example uses the fully non-merged set, which is convenient for picking individual game ZIPs:

```sh
python3 -m tools.arcade_organize "$nonmerged" --catalog mame --packaging fully-non-merged --cubexx --list-vertical
```

**Preview all three collections.** Define this shell function and run it without arguments. Each command prints its own summary in merged, split, then non-merged order.

```sh
organize_mame_sets() {
  python3 -m tools.arcade_organize "$merged" --catalog mame --packaging merged --cubexx "$@" &&
  python3 -m tools.arcade_organize "$split" --catalog mame --packaging split --cubexx "$@" &&
  python3 -m tools.arcade_organize "$nonmerged" --catalog mame --packaging fully-non-merged --cubexx "$@"
}
organize_mame_sets
```

**Apply the split** when the previews look right:

```sh
organize_mame_sets --apply
```

Each source gets its own `MAME/` and `VARCADE/` subfolders. To sort just one collection, run its individual command from the function with `--apply` in place of `"$@"`. After the active sort finishes, rerun the preview with the same options to check for zero pending moves and copies. A preview during a sort can see an inconsistent directory listing on the network volume.

### Copy one MAME release per family

Use these examples after sorting the non-merged machine set into `MAME/` and `VARCADE/`. Each block can run in a fresh terminal with `roms2` mounted and MAME 0.289 on the Mac’s `PATH`.

**Preview the selection.** This reads the source folders and explains which release wins in the *19XX* and *Repulse* families.

```sh
cd /path/to/retro-system-mapper
root='/path/to/MAME'
src="$root/MAME 0.289 ROMs (non-merged)"
out="$root/MAME 0.289 ROMs (CubeXX 1G1R)"

python3 -m tools.mame_1g1r "$src" --output "$out" \
  --explain 19xx --explain repulse
```

The preview for this collection selected 6,303 families, with 5,308 in `MAME/` and 995 in `VARCADE/`. It picked `19xxu.zip` from ten *19XX* releases and `repulse.zip` from six titles in the *Repulse* family.

**Copy and verify the curated set.** Each selected ZIP goes into the corresponding folder under `MAME 0.289 ROMs (CubeXX 1G1R)`.

```sh
cd /path/to/retro-system-mapper
root='/path/to/MAME'
src="$root/MAME 0.289 ROMs (non-merged)"
out="$root/MAME 0.289 ROMs (CubeXX 1G1R)"

python3 -m tools.mame_1g1r "$src" --output "$out" --apply
```

The selector uses MAME’s `cloneof` families and prefers USA, then World, then Europe. Within a region it prefers the latest identifiable build date and then the highest explicit revision. To keep *'99: The Last War* for the Repulse family, add `--prefer-set 99lstwar` to both the preview and copy commands. Use a fresh destination when changing an existing selection.

The export covers machine ROMs across the archive, including consoles and computers. It skips BIOS and device entries, non-runnable machines, preliminary drivers, and labeled bootlegs, hacks, demos, or prototypes. Machines with undetermined orientation keep their placement under `MAME/`. CHDs, external audio samples, and Software Lists are separate collections.

## Pleasuredome FBNeo

The CubeXX workflow uses the October 15, 2026 debug split set at revision `b9888da`. Its `arcade/` directory contains the game ZIPs and per-game CHD directories. The set also has a separate `samples/` directory. The stable `FBNeo 1.0.0.2 ROMs (split)/arcade` collection is a sibling under the same FBNeo root.

```sh
fbneo_root='/path/to/FBNeo'
fbneo_release='FBNeo 1.0.0.3 261015 GITb9888da debug ROMs'
fbneo_split="$fbneo_root/$fbneo_release (split)/arcade"
fbneo_rebuilt="$fbneo_root/$fbneo_release (fully non-merged)/arcade"
fbneo_dat="$PWD/.cache/fbneo-dats/pleasuredome-2026-10-15-b9888da/arcade.dat"
```

**Rebuild once with Igir.** The local DAT above was exported from the matching emulator revision and includes parent, clone, BIOS, and display information. Pleasuredome’s adjacent `(split).zip` DAT bundle describes the distributed split archives. Igir writes each rebuilt game ZIP to a separate output directory and copies loose CHDs into per-game subdirectories such as `kinst13/kinst.chd`.

```sh
npx --yes igir@5.8.1 copy zip test \
  --dat "$fbneo_dat" --input "$fbneo_split" --output "$fbneo_rebuilt" \
  --merge-roms fullnonmerged --zip-exclude '*.chd'
```

**After Igir finishes**, list the vertical games and preview the in-place sort of the rebuilt collection. The organizer accepts `--packaging` only for MAME. For FBNeo it follows the DAT’s dependencies and may place extra parent or BIOS ZIPs alongside games that already contain those ROMs.

```sh
organize_fbneo() {
  python3 -m tools.arcade_organize "$fbneo_rebuilt" --catalog fbneo \
    --dat "$fbneo_dat" --cubexx "$@"
}
organize_fbneo --list-vertical
organize_fbneo
```

Apply the preview to the rebuilt collection when ready.

```sh
organize_fbneo --apply
```

Copy the rebuilt collection’s `FBNEO/` and `VARCADE/` contents to the matching folders on the card. Games with companion directories, including the Killer Instinct sets, stay in place for review. Keep each required CHD with its game at the path expected by the handheld core. Games that use external audio samples also need the relevant packs from the split set’s `samples/` directory. Use one collection at a time when filling `VARCADE/` because MAME and FBNeo can use the same shortname for different ROM contents.

### Select one release per game family

If you already have the fully non-merged October set, start here. Igir scans the rebuilt `arcade/` folder recursively, including games you already sorted into `FBNEO/` and `VARCADE/`. Each example below can run in a fresh terminal.

**Preview the selection.** The selector reads the local emulator DAT and explains both example families. The October DAT selects 2,469 games, with 1,682 in `FBNEO/` and 787 in `VARCADE/`.

```sh
cd /path/to/retro-system-mapper
dat="$PWD/.cache/fbneo-dats/pleasuredome-2026-10-15-b9888da/arcade.dat"

python3 -m tools.arcade_1g1r --dat "$dat" --explain 19xx --explain 99lstwar
```

Within each family, the selector prefers an explicitly labeled **USA**, then **World**, then **Europe** release. Other and unlabeled regions remain eligible. Within the winning region it uses the latest recognized build date, then the highest explicit revision (numeric components sort numerically), then the DAT parent, then alphabetical shortname. `set 2`, a board or company name, and a shortname suffix do not establish release order. Region matching uses the title’s parenthesized qualifiers. A licensee such as Midway alone does not establish a region.

The selector skips BIOS/device entries, preliminary drivers, variants labeled as bootlegs, hacks, prototypes or demos, and games whose orientation needs review. Families with no eligible candidate are omitted. The DAT driver status describes the emulator build and does not establish compatibility with the stock handheld core.

The October DAT selects `19xxu` (USA) for *19XX*, and `repulse` for the family containing *Repulse*, *'99: The Last War*, and *Son of Phoenix*. To display *'99: The Last War* instead, add `--prefer-set 99lstwar` when generating the profiles. Repeat `--prefer-set` for other families, for example `--prefer-set pacman` for the Midway release. Omit `--output` to preview choices.

**Build and test the curated set.** The first command after the path definitions writes the selection DATs. Igir then uses them to create the two card folders directly under the sibling `(CubeXX 1G1R)` collection. Use a fresh destination for a changed selection because a copy run retains earlier output files.

```sh
cd /path/to/retro-system-mapper
root='/path/to/FBNeo'
release='FBNeo 1.0.0.3 261015 GITb9888da debug ROMs'
src="$root/$release (fully non-merged)/arcade"
out="$root/$release (CubeXX 1G1R)"
dat="$PWD/.cache/fbneo-dats/pleasuredome-2026-10-15-b9888da/arcade.dat"
profiles="$PWD/.cache/fbneo-1g1r/b9888da"

python3 -m tools.arcade_1g1r --dat "$dat" --output "$profiles" &&
  npx --yes igir@5.8.1 copy zip test \
    --dat "$profiles/*.dat" --input "$src" --output "$out" \
    --dir-dat-name --merge-roms fullnonmerged --zip-exclude '*.chd'
```

The profiles retain the selected games’ ROM and disk checksums. Igir can find the ROMs inside the already organized source and writes loose CHDs under their game directories. External sample packs still come from the split collection’s `samples/` folder.

For custom DATs, generic `horizontal/` and `vertical/` folder names, parent-only exports, and how ambiguous displays are classified, see the [arcade display guide](arcade-displays.md#organize-a-local-rom-folder-by-orientation).
