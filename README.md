# Retro System Mapper

Map original systems to the handhelds and computers that suit their displays, controls and emulators. A system can have a primary home and overlap with other devices. The catalog also keeps systems that currently have no suitable destination.

The Game Boy Advance is a useful first example. Its 240 × 160 LCD image fits the newer RG SP at exactly 3× in both directions. That establishes a display match. The installed stock firmware, emulator build and input setup still need a gameplay check before deployment. The six-button Pocket Classic offers a different advantage for fighting games, while a two-display arcade title can rule out both handhelds before ranking starts.

## What is here

| File | Contents |
| --- | --- |
| [Canonical catalog](data/catalog.json) and [aliases](data/aliases.json) | 192 reviewed entries spanning hardware, engines, runtimes, sets, services, collections and four arcade display layouts. A source key can resolve to several candidates. |
| [Devices](data/devices.json) and [candidate assignments](data/assignment-candidates.json) | Six active devices, two reference models, three prospective hardware profiles, one computer fallback and provisional roles. |
| [Display modes](data/display-modes.json) | GBA, NTSC NES and low-resolution NTSC SNES examples with separate active image, PAR and intended display geometry. |
| [Compatibility](data/compatibility.json) | mGBA observations across five ES-DE configurations, plus all GBA launch options in the pinned Android profile. Every performance result is still untested. |
| [Source lock](data/sources.lock.json), [references](data/references.json) and [reviewed source relationships](data/source-links.json) | Source revisions, content digests, field evidence and typed links across projects. |
| [Import baseline](data/imports/baseline.json) | Per-profile coverage, unresolved keys, 166 NES and SNES launch options across seven ES-DE profiles, core and firmware metadata, arcade games and a Pokémon mini software list. |
| [Schemas](schemas/) and [tests](tests/test_catalog.py) | Data contracts, joins, geometry, physical-screen eligibility, import integrity and platform scoping. |

## Open the handheld overview

Run `make build` with Python 3 and Node.js on your path, then open [dist/index.html](dist/index.html). The generated site works offline. It opens in **Display fit** with proportional scaling and the full active collection. Switch to **Prefer integer** to compare whole-pixel or CRT scanline coverage. When only a panel, output frame or monitor shape is known, the overview compares its proportional fit. Open a matrix cell to see the coverage for each shape. The Explorer can also compare whole-pixel scaling of a documented output grid.

Enable **Controller fit**, **Performance** or **Emulator support** alongside display fit, or use any criterion on its own. Under **Recommendation settings**, move criteria up or down to decide which breaks ties. Click a marked matrix cell to see what decided the placement and follow links to the underlying evidence. Use **Show placements → Only** for a single role. Hovering or focusing a system highlights each occurrence of that exact system. The group and picture-shape pickers narrow both tables. Single-device preferences live under **Recommendation settings**. The reviewed emulator and gameplay assessments remain available on the separate Review page. [Performance research](docs/performance.md) · [System-demand estimates](docs/system-demand.md)

```sh
make build
```

Open **Edit my handhelds**, type a brand or model, select the matching device and choose **Add handheld**. Remove a device from the same panel. Both overview tables and the Display Explorer follow the edited collection. The browser saves the selection locally. Keep the generated `dist/models/` folder beside the HTML files when copying the site. The command-line inventory still comes from `data/devices.json`. See [handheld catalog sources and refresh instructions](docs/handheld-models.md).

The [mapping review](dist/review.html) covers every canonical entry and records the proposed destinations, conditions and upstream launcher evidence. The matrix includes systems, runtimes and engines. Collections, emulator sets and storefronts refer back to the member system in the review. The [discovery review](dist/discovery.html) also accounts for names from the project discussion and unresolved frontend records. Its test suggestions are preliminary. See the [discovery mapping notes](docs/discovery-mapping.md) for the underlying inventories and their overlap. The [staging key audit](docs/staging-mapping.md) accounts for all 16 unresolved source keys in the saved local inventory.

The source-linked [hardware research](data/conditional-hardware-research.json) and [platform research](data/conditional-platform-research.json) cover every system that originally had a Conditional or Candidate placement. A gameplay report records the model, outcome, and software or title when known. A firmware or core listing carries less weight. [Reviewed decisions](data/assignment-decisions.json) cite the findings that earned each promotion. For example, both the RG477V and Pocket Nova have demonstrated NES and SNES gameplay and render the same modeled active picture. Only the Nova is in the current test inventory, so it becomes primary in the reviewed gameplay assessment. **To test** identifies weaker leads in the evidence review. When the reviewed device and its installed platform have a concrete launcher, the mapper can name a first trial. The overview computes its own placements from the selected criteria.

The build also produces `dist/mapping-review.json` and `dist/discovery-review.json`. Use the following commands to reproduce the assessment and verify its frontend evidence against the pinned source cache.

```sh
python3 -m tools.mapping
python3 -m tools.mapping_routes --check
python3 -m tools.extra_platform_leads --check
```

Open the [display explorer](dist/display.html) to inspect a specific pairing. The picker searches the full system matrix by system name, canonical ID and recorded frontend folder aliases. For example, `gba` finds Game Boy Advance and `nds` finds both Nintendo DS and Nintendo DSi. Use the arrow keys and Enter to select a result, or Escape to return to the current comparison. The [coverage notes](docs/explorer-coverage.md) distinguish measured pixel modes, TV output modes and monitor-only comparisons. Select a source video mode to compare panel usage at integer scale and aspect fit. The GBA preview compares integer scaling and aspect fit. For NTSC NES and SNES, compare the active picture inside its CRT reference frame. The Nintendo DS illustrates the two-screen requirement. The [arcade inventory](dist/arcade.html) lets you look up individual drivers and sets.

Use `python3 -m tools.arcade_plan /path/to/ROMs/mame --catalog mame` or substitute `fbneo` for both names to preview a split of your own archives and their dependencies. The overview has separate **Horizontal (4:3)** and **Vertical (3:4 · TATE)** rows for MAME and FBNeo. Select **Arcade layouts** to see all four together. The [ES-DE folder index](dist/directories.html) covers all 195 upstream names across the seven pinned profiles, including shared folders and OS-specific placeholders. [Arcade sources, counting rules and refresh commands](docs/arcade-displays.md)

## Compare the owned handhelds

From the repository root, run either comparison offline with Python 3.9 or newer.

```sh
python3 -m tools.compare gba
python3 -m tools.compare ds
```

The GBA report shows the largest exact integer image on each full panel, the percentage of panel area it uses, and the upstream Android launcher choices. The DS, DSi and 3DS reports fit the upper and lower source images to each physical panel independently. Installed software and gameplay still need observation on each owned unit.

## How to inspect or reproduce the data

The committed JSON files are usable offline. From the repository root, use Python 3.9 or newer. The test suite and Batocera importer use the packages in requirements-dev.txt.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m unittest discover -s tests -v
```

To reproduce the upstream import, install the matching MAME 0.289 build on the path as `mame`. This checkout already has a verified local metadata cache. A fresh checkout needs network access to populate it. The source lock identifies the precise MAME metadata command and digest. A differently packaged build can change its build string or XML and will require a reviewed lock update.

```sh
python3 tools/catalog.py fetch
python3 tools/catalog.py check
python3 tools/catalog.py report
python3 tools/catalog.py records > .cache/frontend-records.json
```

`fetch` fills the ignored cache with pinned metadata and generates XML from MAME's own machine definitions. `report` prints the compact import. `records` also shows each OS-specific path, extension list and launch template. The tool treats these templates as data. Source-import commands operate on upstream metadata.

## Project guide

- [Requirements and mapping policy](docs/requirements.md) covers ownership, practical controls, computer fallback and overlap.
- [Display fidelity](docs/display.md) explains what an intended circle, an overscan crop and an integer scale mean for matching.
- [Architecture and delivery plan](docs/design.md) covers source reconciliation, performance evidence, the future library CLI and web gap analyzer.
- [Research ledger](docs/research.md) records what the sources actually establish, open hardware questions and the next import passes.
- [Discovery backlog](docs/discovery-backlog.md) preserves the breadth of the earlier conversation, including unverified systems and ecosystem names.

The project includes a read-only staging inventory, a GBA deployment preview and the catalog, geometry and screen checks above. Full matching, dependency resolution, device writes and collection-level visual analysis are future milestones.

## CRT, arcade and staging tools

To sort intact arcade archives into local `horizontal/` and `vertical/` folders, use `python3 -m tools.arcade_organize PATH --catalog fbneo` (or `mame`). Add `--apply` to execute the preview. [Organization and manifests](docs/arcade-displays.md#organize-a-local-rom-folder-by-orientation)

Run comparisons with `python3 -m tools.compare nes`, `snes`, `pacman`, `sf2` or `punchout` as the final argument. NES and SNES use the documented NTSC modes. Arcade results use each machine's display count, rotation and original controls. Review all 261 Batocera source definitions with `.venv/bin/python -m tools.crosswalk --check`. Only explicit links in the source register count as reviewed.

From the repository root, substitute the paths to your own folders. These tools print their results and keep the library read-only.

```sh
python3 -m tools.inventory /path/to/ROMs > .cache/inventory.json
python3 -m tools.staging_report .cache/inventory.json > .cache/inventory.html
python3 -m tools.gba_preview /path/to/ROMs/gba > .cache/gba-preview.json
python3 -m tools.gba_preview /path/to/ROMs/gba --target-rom-root /path/to/card/ROMS
```

Inventory uses the pinned macOS ES-DE profile from the source cache. Local systeminfo.txt can supply the folder's identity and extension list. The scanner reports untested folders under __UNUSED separately and checks local M3U/CUE references. It counts matching files independently of title identity, playability and archive contents. Two folders sharing a canonical ID keep separate counts. The HTML report and private filenames belong outside version control.

The RG SP preview covers native .gba files and records source sizes and relative paths. With an explicit destination it distinguishes new paths, matching content and conflicts. Identical-size existing files get SHA-256 comparisons. It accounts for case-insensitive destination names and avoids traversing symlinks. The preview does not change files and makes no claim about installed firmware, save compatibility or gameplay.
