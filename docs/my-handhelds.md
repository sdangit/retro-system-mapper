# My handhelds

## Get started

If you have a release ZIP, extract the entire archive and open `index.html`. Each page shows the website version in its footer.

Run `make build` from the repository root with Python 3.9 or newer and Node.js on your path, then open `dist/index.html`. The generated site works offline. The initial view uses **Display first**, **Aspect fit**, and **Allow other aspect ratios**. The starting collection is the RG CubeXX, six-button Pocket Classic, G350, RG477V, Pocket Nova, and RG SP, in that order. Each documented source mode gets one primary when a target qualifies. **Allow overlap** adds qualifying handhelds in that primary’s aspect-ratio group with the same original or fallback screen arrangement. A manual primary can come from any qualifying group and determines where that mode overlaps. Mode links in the handheld table open the corresponding Display Explorer comparison.

## Edit your collection

Open **Edit my handhelds**, expand **Add a handheld** if needed, type a brand or model, select the matching device and choose **Add handheld**.

Under **Collection order**, choose **Reorder** to show move arrows for the whole list. Use the arrows on a group heading to move its handhelds together, or use the arrows on a handheld to move it within its group. Each move takes effect immediately. Choose **Done** or close **Edit my handhelds** to hide the controls.

![Collection editor with a MagicX Zero 40 search result on the left and move arrows for aspect groups and individual handhelds on the right.](images/collection-reorder.png)

Clear **Group by aspect ratio** to move a handheld across groups. Each row shows the handheld’s aspect ratio in either order. When adding to a custom order, a new handheld joins its last matching group or goes before the first wider group. **Sort by aspect ratio** restores narrowest-to-widest order and keeps the current device order within each group. Both tables follow this order, and the first handheld wins any remaining tie for a single placement.

While reordering, choose **Remove** on a handheld to remove it individually. To empty the collection, choose **Remove all handhelds…** below the list and confirm the count. Mapping preferences and system selections are kept. Both overview tables and the Display Explorer follow the edited collection. The browser saves the selection locally.

Keep the generated `dist/models/` folder beside the HTML files when copying the site. The folder CLI uses your [exported mapping](command-line.md#create-a-device-folder-tree). The standalone inventory and arcade tools retain their existing device settings. See [handheld catalog coverage](handheld-models.md).

## Mapping settings

Clear **Allow other aspect ratios** to require a matching panel shape. **Min. coverage** uses aspect-fit coverage in both scaling modes and defaults to 60%. **Integer fit** also requires at least 1× and ranks display fit by the area the integer-scaled picture actually uses. A mode needs a known source grid for integer fit. Where a core offers a verified smaller output, the mapper can use it if native 1× exceeds the panel. With equal coverage, the higher integer multiplier or larger aspect-fit rendering wins. Both panels of a paired system must qualify.

Two optional screen-layout fallbacks let a single display show both game screens or a dual-screen handheld use its best panel for a single-screen game. For DS, DSi and 3DS on one panel, choose equal scale or maximize the upper or lower screen. The mapper compares stacked and side-by-side layouts. Qualifying devices with the original screen arrangement get automatic priority. The handheld table names each selected fallback layout, and its link opens that preview.

Choose **Controls first** to prioritize native controls and original button layout. Click a matrix cell to inspect coverage, controls and the reason for a placement or exclusion. RetroCatalog estimates can break ties within a panel-shape group. Collection order settles remaining ties. Open **Mapping settings** to change how systems are assigned. Turn on **Edit primaries** beside the table switch, then select a system or mode in either table. Choose a qualifying handheld or **Automatic** and select **Apply**. Turn off editing to use the usual Display Explorer links. Emulator availability and gameplay research are available on the Review page. [Display calculations](display.md) · [Performance estimates](performance.md)

## Read and filter the table

Search by system name or folder alias beside the table switch. Open **Filters** to narrow either view by category or placement. Select **Hide display modes** for shorter system names. In **By handheld**, expand a system name to choose among its mapped modes. The **System matrix** keeps one row per mode because assignments can differ. **Clear filters** restores the full labels and clears the search. Select a handheld’s column heading to read its performance estimates and sources.

## Choose systems in System Explorer

Open **System explorer** to choose the systems you want to map. Search by name or folder alias, or group by category, generation, or release decade. Click a group name to collapse or expand its rows, or use **Collapse all groups** for a compact index.

Search opens matching groups and clearing it restores your previous layout. Group checkboxes and bulk selection apply to every matching system, including those inside collapsed groups.

![System Explorer filtered to Game Boy, with Game Boy Color unchecked and one exclusion pending beside Discard changes and Apply changes.](images/system-selection.png)

Pending edits stay in the same browser tab when you switch views or reload. Select **Apply changes** to use them for mapping, or **Discard changes** to return to the saved selection. Each exclusion covers all modes of a system and removes it from both mapping tables, unmapped counts, and the folder export. New catalog entries start included. Display Explorer and the research pages still cover the full catalog.

## Backup and restore

In **My handhelds → Backup & restore**, choose **Export settings** to download a portable JSON file. Its default name is `retro-system-mapper-settings-YYYY-MM-DD_HH-mm-ss.json` using local time. You can rename the file. **Import settings** previews the backup date, app version, counts and any entries unavailable in the destination catalog. **Restore settings** replaces this installation’s preferences and recalculates placements. The preview also offers **Export current settings** before replacement.

The file includes handhelds in order, mapping rules, manual picks, applied exclusions, pending system edits, theme, and the current tab’s view preferences. Display Explorer comparisons, table filters, system grouping and collapsed groups resume in the destination tab. Pending edits still require **Apply changes**. Backup files work across browsers and site paths, including beta and stable versions that support the backup format. The folder mapping export remains available for the folder CLI.

## Explore the evidence

Open **Game notes** beside a system to see exceptions such as a keypad used during setup or a stylus gesture. The mapper checks standard gameplay controls. A physical binding and a complete touchscreen scheme can qualify independently. A virtual stylus moved with a stick counts as physical input. Game notes never change scores, break ties or prevent a handheld from being **Primary** or **Also fits**. Screen and layout requirements still apply.

For Bally Astrocade, FinalBurn Neo uses the D-pad, a face button and the left stick for the rotary knob. Turn off analog-to-digital conversion to keep the knob separate from movement. Start supplies keypad 1. Some games need more keys. On a handheld without sticks, use [MAME’s analog input assignments](https://docs.mamedev.org/usingmame/ui.html) to turn the knob in steps with two shoulder buttons. Display Explorer uses MAME’s reference picture for the system, so the control and display references can come from different cores.

The **mapping review** lists core input bindings for each system. A documented way to operate the standard controller through a handheld’s recorded controls qualifies as an alternate binding. Each route identifies the core, setup and limitations. Optional controllers and game-specific bindings appear alongside it. For example, the six-button Pocket Classic can place Jaguar Pro Controller actions on its upper face buttons after a RetroArch remap. Its touchscreen can also host the Jaguar keypad. Browse the **Libretro core index** to see which systems each core names, including machines that share a frontend folder or have no ES-DE entry. The **MAME machine index** groups software-bearing machines by driver and preserves model variants. The **discovery review** covers additional systems and unresolved frontend names. You can also print the mapping report as JSON with `python3 -m tools.mapping`.

Open the **display explorer** to inspect a specific pairing. The picker searches the full system matrix by system name, canonical ID and recorded frontend folder aliases. For example, `gba` finds Game Boy Advance and `nds` finds both Nintendo DS and Nintendo DSi. Use the arrow keys and Enter to select a result, or Escape to return to the current comparison. The [display guide](display.md) explains the calculations. The [coverage notes](explorer-coverage.md) distinguish measured pixel modes, TV output modes and monitor-only comparisons. Select a source video mode to compare panel usage at integer scale and aspect fit. To export a standalone Display Explorer for the built-in handhelds, run `python3 -m tools.explorer --output display.html`. For NTSC NES and SNES, compare the active picture inside its CRT reference frame. The Nintendo DS illustrates the two-screen requirement. The **arcade inventory** lets you look up individual drivers and sets.

Use `python3 -m tools.arcade_plan /path/to/ROMs/mame --catalog mame` or substitute `fbneo` for both names to preview a split of your own archives and their dependencies. The overview has separate **Horizontal (4:3)** and **Vertical (3:4 · TATE)** rows for MAME and FBNeo. Choose the **Arcade** category to view them alongside arcade boards. The **ES-DE folder index** covers all 195 upstream names across the seven pinned profiles, including shared folders and OS-specific placeholders. [Arcade sources and counting rules](arcade-displays.md)
