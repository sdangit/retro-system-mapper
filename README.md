# Retro System Mapper

Find a home for each retro system in your handheld collection. Compare how its picture fills each screen, how its original controls map to the handheld, and which device best fits each display mode. Emulator and firmware availability have separate evidence on the Review page.

![My handhelds shows Nintendo systems across five starter handhelds. The RG476H and Pocket Nova share 4:3 placements, and the AYN Thor handles dual-screen systems.](docs/images/my-handhelds-overview.png)

[Open Retro System Mapper](https://sdangit.github.io/retro-system-mapper/)

## Get started

Extract the complete release ZIP and open `index.html` in your browser. To build from a checkout, run `make build` from the repository root with Python and Node.js installed, then open `dist/index.html`. Keep the `models/` directory beside the pages so additional handheld profiles can load. The site works offline.

Edge and Brave can remember a different zoom level for each local file URL. To keep one browser zoom level across views, run `make serve` from your checkout and open [the local site](http://127.0.0.1:8000/).

1. Open **Edit my handhelds** and choose your devices.
2. Start with **Controls first** and **Aspect fit**. You can change either setting to try **Display first** or **Integer fit**.
3. Choose **Manage sets** to start with a built-in set or save your own selection. **Apply changes** updates the mapping.
4. Browse **By handheld** to see what to play on each device. Open a system to compare its display modes, or use **System matrix** to inspect why a placement qualifies.
5. Open **Partially mapped** or **Unplaced** to see what prevented a fit on each handheld and which settings could help.

The browser saves your collection locally. Use **Backup & restore → Export settings** to transfer your preferences and all custom sets. Use **Mapping settings → Export folder mapping** to [create a folder tree](docs/command-line.md#create-a-device-folder-tree) for the active set.

## Guides

- [My handhelds](docs/my-handhelds.md) covers placement, overlap, tie-breaks and changing your collection.
- [Display fit](docs/display.md) explains aspect coverage, integer scaling and dual-screen layouts. [Display Explorer coverage](docs/explorer-coverage.md) documents the underlying modes.
- [Handheld models](docs/handheld-models.md) and [performance estimates](docs/performance.md) describe the device data used in comparisons.
- [Command-line tools](docs/command-line.md) covers folder exports, arcade organization and local inventory.
- [Maintaining the project](maintainer/README.md) covers tests, feature branches, Pages deployments, releases and source imports.

RetroCatalog by Jipsony supplies handheld listings and performance grades. The community Handhelds spreadsheet maintained by u/timeisart supplies additional display and control details. [Data source credits](DATA-SOURCES.txt)

## License

Retro System Mapper’s original code and documentation are licensed under MIT. Third-party data and adapted material retain their applicable upstream terms. [MIT license](LICENSE) · [Third-party notices](DATA-SOURCES.txt)
