# Retro System Mapper

Find a good home for each game across a collection of handhelds and computers. A recommendation should explain which screen, controls and emulator make the game playable there. The catalog also keeps systems that currently have no suitable destination.

The Game Boy Advance is a useful first example. Its 240 × 160 LCD image fits the newer RG SP at exactly 3× in both directions. That establishes a display match. The installed stock firmware, emulator build and input setup still need a gameplay check before deployment. The six-button Pocket Classic offers a different advantage for fighting games, while a two-display arcade title can rule out both handhelds before ranking starts.

## What is here

| File | Contents |
| --- | --- |
| [Canonical catalog](data/catalog.json) and [aliases](data/aliases.json) | 62 reviewed identities spanning hardware, engines, runtimes, sets, services and collections. A source key can resolve to several candidates. |
| [Devices](data/devices.json) and [candidate assignments](data/assignment-candidates.json) | Six owned devices, three prospective hardware profiles, one computer fallback and provisional roles. |
| [Display modes](data/display-modes.json) | Two sourced examples with separate active image, PAR and intended display geometry. |
| [Compatibility](data/compatibility.json) | mGBA observations across five ES-DE configurations, plus all GBA launch options in the pinned Android profile. Every performance result is still untested. |
| [Source lock](data/sources.lock.json), [references](data/references.json) and [reviewed source relationships](data/source-links.json) | Source revisions, content digests, field evidence and typed links across projects. |
| [Import baseline](data/imports/baseline.json) | Per-profile coverage, unresolved keys, core metadata and firmware references, sample arcade games and a Pokémon mini software list. |
| [Schemas](schemas/) and [tests](tests/test_catalog.py) | Data contracts, joins, geometry, physical-screen eligibility, import integrity and platform scoping. |

## Compare the owned handhelds

From the repository root, run either comparison offline with Python 3.9 or newer.

```sh
python3 -m tools.compare gba
python3 -m tools.compare ds
```

The GBA report shows the largest exact integer image on each full panel, the percentage of panel area it uses, and the upstream Android launcher choices. The DS report checks the independent-display requirement before considering scaling or emulator routes. Installed software and gameplay still need observation on each owned unit.

## How to inspect or reproduce the data

The committed JSON files are usable offline. From the repository root, use Python 3.9 or newer. Only the test suite needs the development dependency.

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

`fetch` fills the ignored cache with pinned metadata and generates XML from MAME's own machine definitions. `report` prints the compact import. `records` also shows each OS-specific path, extension list and launch template. The tool treats these templates as data. No command here scans a game library, deploys files or downloads game or BIOS images.

## Project guide

- [Requirements and mapping policy](docs/requirements.md) covers ownership, practical controls, computer fallback and overlap.
- [Display fidelity](docs/display.md) explains what an intended circle, an overscan crop and an integer scale mean for matching.
- [Architecture and delivery plan](docs/design.md) covers source reconciliation, performance evidence, the future library CLI and web gap analyzer.
- [Research ledger](docs/research.md) records what the sources actually establish, open hardware questions and the next import passes.
- [Discovery backlog](docs/discovery-backlog.md) preserves the breadth of the earlier conversation, including unverified systems and ecosystem names.

The working implementation covers catalog import, reconciliation, evidence validation and the physical-screen gate. The full ranking engine, personal library scanner, deployment planner and web interface are planned.
