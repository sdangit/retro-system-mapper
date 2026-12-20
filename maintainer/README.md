# Maintaining Retro System Mapper

Run the commands below from the repository root. To build the offline site or use it with your collection, see the [user guide](../README.md).

For feature branches, local checks, stable and beta deployments, and versioned releases, see the [publishing workflow](publishing.md). The [preservation research](../docs/research/preservation-display-research.md) links the No-Intro, Redump and TOSEC censuses.

## What feeds the build

`make build` reads the catalogs in `data/` and the templates and scripts in `web/`. The site builder runs the same JavaScript ranking code used in the browser. It writes the pages, model profiles and JSON reports into `dist/` and includes `VERSION`, `LICENSE` and `DATA-SOURCES.txt` in the site and release ZIP.

The following modules regenerate or verify inputs used by that build. Run them with `python3 -m maintainer.MODULE`, using the environment with the development dependencies for `crosswalk`.

| Module | Output used downstream |
| --- | --- |
| `catalog` | Fetches the locked metadata cache used by the importers and the inventory CLI. Its report supplies `data/imports/baseline.json` for launcher evidence and discovery. |
| `mapping_routes` | Builds the ES-DE folder and mapping-route indexes used by the folder CLI, Directory index and system assessments. |
| `crosswalk` | Builds the Batocera system crosswalk used in the Discovery review. |
| `discovery_audit` | Reproduces the MAME machine projection used alongside the [line-numbered discovery backlog](../data/discovery-backlog.md) to build the Discovery review. |
| `arcade_sets` | Builds `arcade-displays.json` for the arcade comparison and `mame-machines.json` for organizing full machine ROM collections from the same MAME XML. |
| `extra_platform_leads` | Reproduces the platform evidence report distributed with the site. |
| `handheld_models` | Builds the handheld catalog used to generate the browser picker and model profiles. |
| `core_inputs` | Reads the Libretro core-info and docs GitHub tarballs at the revisions in the module, in that order, plus the locked ES-DE cache. Rebuilds the core index, system associations and documented RetroPad tables in `data/imports/libretro-cores.json`. |

The pinned core inventory reconciles 349 core-info files and 264 library guides. Twelve guide-only cores bring the total to 361. The importer reads the declared platform independently of the database and ES-DE launcher. Reviewed secondary targets, grouped models, ports, utilities and the remaining database labels live in [the system review](../data/libretro-system-review.json). A launcher can still identify a candidate when the core documentation offers no corresponding hardware claim. The Mapping Review page exposes each source separately.

Rebuild the core inventory with the two pinned GitHub archives and the locked ES-DE cache. The MAME machine index joins names in the full Libretro driver registry to machines with original software lists in MAME 0.289. The importer checks the registry digest and the MAME version. Each variant retains its shortname, source driver, software lists and reported driver status. Version-specific arcade cores keep their own scope.

```sh
python3 -m maintainer.core_inputs /path/to/core-info.tar.gz /path/to/libretro-docs.tar.gz
mame -noreadconfig -listxml > .cache/mame-0.289.xml
python3 -m maintainer.core_machines /path/to/mame.lst .cache/mame-0.289.xml
```

Download `mame.lst` from the [pinned full Libretro MAME registry](https://github.com/libretro/mame/blob/cbcc82810e126c0fdb6fbae4ecef66bf71ff3dde/src/mame/mame.lst).

The [physical and touch input audit](../docs/research/input-methods.md) covers system eligibility and game-specific exceptions. The [controller inventory](../docs/research/input-inventory.md) preserves the pre-change baseline. Run `python3 -m maintainer.input_audit` to compare current data without changing placement rules.

The database-name crosswalk lives in `data/libretro-databases.json`. Files in `data/core-inputs/` record reviewed system/core pairs. Each route names the physical controls needed and cites the source through its record. Put exceptions in `game_note` on the controller profile. Record independently usable control schemes as separate routes. A general route requiring touch alongside physical controls must document the unavoidable shared task in `mixed_reason`. A route scoped to `per_title` and an optional controller in `variants` are informational. An empty route list records an unresolved binding. The offline review page and its downloadable corpus include the evidence used for these decisions.

The public commands live in [tools](../tools/). Their shared implementation and the site builder live in [tools/_shared](../tools/_shared/). The [test suite](../tests/) validates the build and commands. The [archive](archive/) holds the dated research ledger and a one-time staging audit.

## Test the project

Use Python and Node.js 26 for development. Install the Python development dependencies and the locked JavaScript development tools once. The checks then run offline using the committed catalogs. Make uses the local virtual environment when present. Set `PYTHON` to use a different interpreter.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r maintainer/requirements-dev.txt
npm ci --ignore-scripts
npx --no-install playwright install --only-shell chromium
make check
make browser-test
```

| Command | What it does |
| --- | --- |
| `make test` | Runs Python unittest and the Node tests for keyboard input and saved settings. |
| `make browser-test` | Builds the site, serves it on loopback and runs Playwright against desktop, 320-pixel portrait and short landscape layouts. |
| `make lint` | Checks Python with Ruff and browser scripts and styles with Biome. |
| `make format` / `make format-check` | Applies or checks formatting for Python, standalone JavaScript and complete CSS stylesheets. HTML templates, the dark palette declaration fragment and catalog data retain their source formatting. |
| `make coverage` | Runs the tests and reports Python statement and branch coverage and JavaScript line coverage. Python HTML and JavaScript LCOV reports are under `.cache/coverage/`. |
| `make check` | Runs lint, formatting checks, the tests with coverage, the site build and link checks. |

JavaScript line coverage measures the Node tests and the Node processes started by the Python suite. The separate browser suite exercises the generated pages and reports pass/fail. It covers opening a placement, switching handhelds with the keyboard, applying a saved System Explorer draft, and page reflow. It also runs axe against representative states of the three interactive views in light and dark themes. Traces for local failures are under `.cache/browser-tests/`. The pull request check runs both suites before uploading a beta.

After installing Playwright and Chromium, run `make build` followed by `node tests/browser/guide-screenshots.cjs` to refresh the nine guide images from the offline site. Review the examples in the README and guides when changing labels, layouts or defaults.

Maintain the preservation selections in `data/system-sets.json`. Assign each selectable system to exactly one tier in `data/system-popularity.json`. The build derives the three cumulative popularity presets from the thresholds in `tools/_shared/system_sets.py`. Update the expected counts in `tests/test_system_sets.py` and the browser tests when membership changes. Check membership and overlap totals in [System sets](../docs/my-handhelds.md#system-sets) after catalog changes.

For changes to a custom picker or sticky controls, also try keyboard navigation at browser zoom and check that focus stays visible. Automated scans cover only part of accessibility. [Playwright accessibility testing](https://playwright.dev/docs/accessibility-testing) · [W3C combobox keyboard patterns](https://www.w3.org/WAI/ARIA/apg/patterns/combobox/).

## What to keep when moving machines

A fresh checkout needs Python and Node.js for `make build`. The committed `data/` catalogs, imports and hand-reviewed records are the build inputs. The build regenerates the website and all device profiles into `dist/`. Tests additionally use the packages in `requirements-dev.txt`. One source-reproduction test runs only when the matching ES-DE files are cached.

| Local inputs | Recovery and use |
| --- | --- |
| `.cache/sources/` | The lockfile records the URL or MAME command and expected digest. Use the fetch commands below to reproduce source comparisons or use the library inventory CLI. Matching the original MAME-generated bytes requires a matching MAME build. |
| `.cache/handheld-models/<date>/` | The committed model catalog contains the normalized profiles and both input hashes. Keep the original listing HTML and sheet CSV for a byte-identical historical reimport. The public listing and spreadsheet change over time. |
| No-Intro Daily Pack, Redump and TOSEC | The committed inventories under `data/imports/` are available on every clone. Keep the manually obtained, extracted No-Intro pack and the dated Redump ZIPs if you want to repeat that exact census. Redump updates its downloads. The TOSEC release has a versioned download and recorded SHA-256. [Preservation research](../docs/research/preservation-display-research.md) |
| `.cache/fbneo-dats/` | Keep matching emulator DATs if you use the revision-specific arcade organizer examples. The pinned site inventory and a collection's rebuild DAT can cover different revisions. The October 2026 arcade example uses FBNeo commit `b9888da256e4e2f81bd50bb5679bd1cb63964e07` and DAT SHA-256 `ae9b46b15548858c58dd4b0cf8709f888da6f59d3c44e5c7067f8318733a3c37`. |
| Plans, audits, staging inventories and generated selection DATs | Recreate them against your own library and its matching DATs. Save historical results privately if you need the record of that particular collection. |
| Browser preferences and mapping exports | Version 2 settings backups preserve all custom sets, drafts, collections and picks from browser storage. A mapping JSON export preserves a snapshot for the folder CLI. A Git clone carries the built-in defaults. |

Store reviewed hand edits and portable catalogs under `data/` in version control. The root cache mixes downloads with personal paths and library inventories. Keep any exact historical raw inputs you need in a separate private backup.

## Populate the source cache

To reproduce the upstream import, install the matching MAME 0.289 build on the path as `mame`. Run `fetch` once with network access to populate the local source cache. The source lock identifies the precise MAME metadata command and digest. A differently packaged build can change its build string or XML and will require a reviewed lock update.

```sh
python3 -m maintainer.catalog fetch
python3 -m maintainer.catalog check
python3 -m maintainer.catalog report
python3 -m maintainer.catalog records > .cache/frontend-records.json
```

`fetch` fills the ignored cache with pinned metadata and generates XML from MAME's own machine definitions. `report` prints the compact import. `records` also shows each OS-specific path, extension list and launch template. The tool treats these templates as data. Source-import commands operate on upstream metadata.

## Verify the imported evidence

After populating the cache, compare the committed indexes with their pinned sources.

```sh
python3 -m maintainer.mapping_routes --check
python3 -m maintainer.extra_platform_leads --check
.venv/bin/python -m maintainer.crosswalk --check
```

## Refresh arcade inventories

A normal site build reads the committed snapshots. To refresh them with the pinned sources and MAME 0.289, run the following from the repository root.

```sh
python3 -m maintainer.catalog fetch
mame -noreadconfig -listxml > .cache/mame-0.289.xml
python3 -m maintainer.arcade_sets --mame .cache/mame-0.289.xml
python3 -m maintainer.mapping_routes --directories > data/imports/esde-directories.json
python3 -m maintainer.mapping_routes --check
make build
```

## Refresh handheld models

Download the public listing and the first sheet tab as CSV. Run the importer with both files, review the model IDs, variant changes and sheet matches, then rebuild. The output stores the observation date and both source digests.

```sh
curl -fsSL https://retrocatalog.com/retro-handhelds -o /tmp/retrocatalog.html
curl -fsSL 'https://docs.google.com/spreadsheets/d/1irg60f9qsZOkhp0cwOU7Cy4rJQeyusEUzTNQzhoTYTU/gviz/tq?tqx=out:csv&gid=0&headers=0' -o /tmp/handhelds.csv
python3 -m maintainer.handheld_models /tmp/retrocatalog.html /tmp/handhelds.csv
make build
```

## Catalog files

| File | Contents |
| --- | --- |
| [Canonical catalog](../data/catalog.json) and [aliases](../data/aliases.json) | Reviewed entries spanning hardware, engines, runtimes, sets, services, collections and four arcade display layouts. A source key can resolve to several candidates. |
| [Devices](../data/devices.json) and [candidate assignments](../data/assignment-candidates.json) | Six active devices, two reference models, three prospective hardware profiles, one computer fallback and provisional roles. |
| [Display modes](../data/display-modes.json) | Handheld pixel grids, CRT active pictures and TV output timings with their intended display geometry. |
| [Compatibility](../data/compatibility.json) | mGBA observations across five ES-DE configurations, plus all GBA launch options in the pinned Android profile. Every performance result is still untested. |
| [Source lock](../data/sources.lock.json), [references](../data/references.json) and [reviewed source relationships](../data/source-links.json) | Source revisions, content digests, field evidence and typed links across projects. |
| [Import baseline](../data/imports/baseline.json) | Per-profile coverage, unresolved keys, 166 NES and SNES launch options across seven ES-DE profiles, core and firmware metadata, arcade games and a Pokémon mini software list. |
| [Schemas](../schemas/) and [tests](../tests/test_catalog.py) | Data contracts, joins, geometry, physical-screen eligibility, import integrity and platform scoping. |

## Mapping evidence

The **mapping review** covers every canonical entry and records the proposed destinations, conditions and upstream launcher evidence. The matrix includes systems, runtimes and engines. Collections, emulator sets and storefronts refer back to the member system in the review. The **discovery review** also accounts for names from the project discussion and unresolved frontend records. Its test suggestions are preliminary. See the [discovery mapping notes](docs/discovery-mapping.md) for the underlying inventories and their overlap. The [staging key audit](archive/staging-mapping.md) accounts for all 16 unresolved source keys in the saved local inventory.

The source-linked [hardware research](../data/conditional-hardware-research.json) and [platform research](../data/conditional-platform-research.json) cover every system that originally had a Conditional or Candidate placement. A gameplay report records the model, outcome, and software or title when known. A firmware or core listing carries less weight. [Reviewed decisions](../data/assignment-decisions.json) cite the findings that earned each promotion. For example, both the RG477V and Pocket Nova have demonstrated NES and SNES gameplay and render the same modeled active picture. Only the Nova is in the current test inventory, so it becomes primary in the reviewed gameplay assessment. **To test** identifies weaker leads in the evidence review. When the reviewed device and its installed platform have a concrete launcher, the mapper can name a first trial. The overview computes its own placements from the selected criteria.

## Project guide

- [Proposed iCloud settings sync](docs/icloud-settings-sync.md) covers Apple authentication, offline conflicts, and the beta feasibility test after developer account renewal.
- [Original requirements and mapping policy](archive/requirements.md) covers ownership, practical controls, computer fallback and overlap.
- [Historical architecture and delivery plan](archive/design.md) covers source reconciliation, performance evidence, the future library CLI and web gap analyzer.
- [Research ledger](archive/research.md) records what the sources actually establish, open hardware questions and the next import passes.
- [Discovery backlog](../data/discovery-backlog.md) preserves the breadth of the earlier conversation, including unverified systems and ecosystem names.
- [Discovery mapping](docs/discovery-mapping.md) documents report generation and the pinned MAME projection.
- [Staging audit](archive/staging-mapping.md) records the unresolved folder keys from one local inventory.
