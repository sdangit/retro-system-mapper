# My handhelds

## Get started

If you have a release ZIP, extract the entire archive and open `index.html`. Each page shows the website version in its footer.

Run `make build` from the repository root with Python 3.9 or newer and Node.js on your path, then open `dist/index.html`. The generated site works offline. The initial view uses **Controls first**, **Aspect fit**, and **Allow other aspect ratios**. The starting collection is the Anbernic RG Rotate, Anbernic RG476H, Retroid Pocket Nova, Retroid Pocket 6 and AYN Thor, in that order. The Rotate shows how a square panel handles vertical arcade games. The two 4:3 handhelds demonstrate overlap, the Pocket 6 covers widescreen games and the Thor handles dual-screen systems. A saved collection takes precedence over these starters. Each documented source mode gets one primary when a target qualifies. Mode links in the handheld table open the corresponding Display Explorer comparison.

**Mapping settings → Placement** controls where else a mode appears. All three options keep the same primary and respect manual picks.

- **Overlap in primary aspect group** (default) adds qualifying handhelds with the same panel aspect ratios as the primary. For single-screen games this uses the selected panel, even on a dual-screen handheld.
- **All qualifying handhelds** adds every other handheld that passes your controls, layout, scaling and coverage requirements. For example, a 1:1 CubeXX can show a vertical arcade mode under Also fits when a 3:5 Zero 40 is primary. The folder mapping export includes these additional destinations.
- **Primary only** keeps one destination per qualifying mode.

![Searching for TATE in System matrix shows both vertical arcade modes as primary on the Zero 40 and Also fits on the CubeXX.](images/placement-overlap.png)

## Edit your collection

Open **Edit my handhelds**, expand **Add a handheld** if needed, type a brand or model, select the matching device and choose **Add handheld**.

Under **Collection order**, choose **Reorder** to show move arrows for the whole list. Use the arrows on a group heading to move its handhelds together, or use the arrows on a handheld to move it within its group. Each move takes effect immediately. Choose **Done** or close **Edit my handhelds** to hide the controls.

![Collection editor with a MagicX Zero 40 search result on the left and move arrows for aspect groups and individual handhelds on the right.](images/collection-reorder.png)

Clear **Group by aspect ratio** to move a handheld across groups. Each row shows the handheld’s aspect ratio in either order. When adding to a custom order, a new handheld joins its last matching group or goes before the first wider group. **Sort by aspect ratio** restores narrowest-to-widest order and keeps the current device order within each group. Both tables follow this order, and the first handheld wins any remaining tie for a single placement.

While reordering, choose **Remove** on a handheld to remove it individually. To empty the collection, choose **Remove all handhelds…** below the list and confirm the count. Mapping preferences and system selections are kept. Both overview tables and the Display Explorer follow the edited collection. The browser saves the selection locally.

Keep the generated `dist/models/` folder beside the HTML files when copying the site. The folder CLI uses your [exported mapping](command-line.md#create-a-device-folder-tree). The standalone inventory and arcade tools retain their existing device settings. See [handheld catalog coverage](handheld-models.md).

## Mapping settings

Clear **Allow other aspect ratios** to require a matching panel shape. **Min. coverage** uses aspect-fit coverage in both scaling modes and defaults to 60%. **Integer fit** also requires at least 1× and ranks display fit by the area the integer-scaled picture actually uses. A mode needs a known source grid for integer fit. Where a core offers a verified smaller output, the mapper can use it if native 1× exceeds the panel. With equal coverage, the higher integer multiplier or larger aspect-fit rendering wins. Both panels of a paired system must qualify.

Two optional screen-layout fallbacks let a single display show both game screens or a dual-screen handheld use its best panel for a single-screen game. For DS, DSi and 3DS on one panel, choose equal scale or maximize the upper or lower screen. The mapper compares stacked and side-by-side layouts. All enabled layouts compete on your display and control criteria. The original screen arrangement breaks a tie before performance and collection order. The handheld table names each selected fallback layout, and its link opens that preview.

**Controls first** prioritizes native controls and the original button layout. Choose **Display first** to prioritize the screen fit. Click a matrix cell to inspect coverage, controls and the reason for a placement or exclusion. RetroCatalog estimates can break ties within a panel-shape group. Collection order settles remaining ties. Open **Mapping settings** to change how systems are assigned.

Turn on **Edit primaries** beside the table switch, then select a system or mode in either table. Choose a qualifying handheld or **Automatic** and select **Apply**. Each change takes effect immediately.

While editing, a bar stays at the bottom of the screen. It counts the display modes whose manual assignments differ from when you started, even if you change the same mode several times. **Revert changes** restores those assignments and keeps editing open. It leaves filters, mapping settings and your handheld collection alone. Reloading in the same tab keeps the session. Select **Done editing** in the bar or above the table to keep your changes, end the session and restore the usual Display Explorer links.

Emulator availability and gameplay research are available on the Review page. [Display calculations](display.md) · [Performance estimates](performance.md)

### Manual primaries

An outlined pushpin marks a manual primary in both tables and in System Explorer and Display Explorer. Picks are saved per display mode, even when you pick the same handheld the mapper would choose automatically. Expand grouped modes to see which ones have pins.

Choose **Manual primaries** beside the placement legend to review all saved picks across system sets. Removing a handheld, excluding a system or changing criteria can make a pick inactive. The mapper uses automatic placement for included systems until the saved handheld qualifies again. Re-adding a handheld restores eligible picks.

Choose **Reset** for one pick or **Reset all to automatic** for the entire list, including inactive picks. Review your changes and choose **Apply** to save them. **Cancel** discards the changes.

## Read and filter the table

The active set name and included count appear above the table toolbar. Choose **Manage sets** to open System Explorer. Each included system counts once toward coverage. **Fully mapped** means every display mode has a primary handheld. **Partially mapped** means some modes have a primary. **Unplaced** means none do. Search and category narrow the coverage totals. A separate **Showing** count compares matches with the full set, whose included count stays visible. Applied exclusions remove systems from all counts on My handhelds. Pending edits take effect when you choose **Apply changes** in System Explorer.

The placement legend counts systems with at least one **Primary** or **Also fits** placement. A system can appear in both counts. Primary includes fully and partially mapped systems. **Filters → Show in table** changes which placements and handheld counts appear in the table. The coverage totals, placement legend and lists below the table stay available. In **System matrix**, **Unplaced modes** includes failed modes of partially mapped systems.

Each handheld header counts unique systems matching the current filters. **★** counts primary assignments and **◎** counts Also fits. If different modes of a system match both roles on one handheld, it counts once as Primary. Filtering to Also fits alone counts only the matching modes, still once per system. Primary only placement hides the ◎ count.

Search by system name or folder alias beside the table switch. Open **Filters** to narrow either view by category or placement. Select a handheld’s column heading to read its performance estimates and sources.

Under **Filters → Additional information**, **Display modes** starts on **Auto**. In **By handheld**, mode labels appear inline when modes have different primary handhelds or only some modes are mapped. For example, Atari Lynx shows which handheld gets Portrait and which gets Landscape. Other mode labels stay behind the arrow. In **System matrix**, Auto shows mode labels on every row that has one.

**Why unplaced** starts on **Show** so you can read the reason immediately. **Game notes** starts on **Collapse**. You can choose **Show**, **Collapse** or **Hide** for each detail. One arrow opens all collapsed sections for that entry. **Clear filters** clears the search, shows all categories and roles, and restores these detail defaults.

In **By handheld**, selecting the system name opens the first mapped mode. Select a specific mode from the list when several are available. The **System matrix** keeps one row per mode because assignments can differ.

![With Display modes collapsed, the arrow beside Atari Lynx reveals its Portrait mode on the RG Rotate.](images/table-filters.png)

## Find out why a mode is unplaced

In **By handheld**, select **Partially mapped** or **Unplaced** above the table to open the corresponding list below the columns. Each system appears once, even when several modes fail. Partially mapped systems show which modes have a primary and which failed. Unplaced systems are grouped by reason. Expand a reason group to see its systems. Select the arrow beside a system for a short explanation, or select the name for a handheld comparison. In **System matrix**, select an unplaced mode’s name or a dash in its row. Selecting a dash puts that handheld first.

When handhelds fail different checks, look under **Different blockers by handheld**. The arrow lists each reason alongside the affected handhelds. The dialog shows the full list. **Missing** indicates a confirmed shortfall. **Unverified** means the mapper lacks evidence for a required input.

The comparison shows the best attempted layout and the requirements that prevented placement. The bar measures aspect-fit coverage, with a marker at your minimum for different aspect ratios. For example, a vertical 3:4 game fills 56.25% of a 4:3 panel. With a 60% minimum, it falls short by 3.75 percentage points.

Suggestions appear only when the mapper verifies that changing one setting would place the mode. **Mapping settings** opens the controls without applying changes. **Compare displays** opens the attempted layout in Display Explorer. **Full review** opens the system’s reference information.

![Lowering minimum coverage to 56% would place vertical MAME on the DS Plus upper panel and the DDS lower panel.](images/why-unplaced.png)

## Choose systems in System Explorer

Open **System explorer** to choose the systems you want to map. Search by name or folder alias, or group by category, popularity, generation, or release decade. Click a group name to collapse or expand its rows, or use **Collapse all groups** for a compact index.

### System sets

New installations start with **Popular classics**. Choose **System set** to load a different selection, then **Apply changes** to update My handhelds. An existing collection or mapping configuration that previously used the full catalog keeps **All systems**. Saved custom sets keep their members.

| System set | Rating | Systems |
| --- | --- | ---: |
| Essentials | 4–5 | 30 |
| Popular classics | 3–5 | 58 |
| Extended classics | 2–5 | 90 |
| All systems | 1–5 | 231 |

Popularity is an editorial estimate of how common each system is in handheld emulation collections. The five levels run from specialist (1) through enthusiast (2), popular (3), very popular (4) and core (5). We consider handheld community interest, emulator availability and established game libraries. These are estimates without usage telemetry. Ratings affect preset membership only. The mapper still ranks handhelds using the same placement rules.

Use **Popularity** to filter by a minimum rating, **Group by → Popularity** to select individual tiers or **Sort by → Most popular** to order each group. Select **Group by → None** for one ranked list. Filters leave your selection intact until you edit it. For example, choose **Essentials** and add **Popular classics** to include 28 more systems. Changing a built-in selection creates a named custom copy. Older exclusions migrate to **Custom set 1**.

The preservation sets match platforms in the project’s saved inventories. They include software beyond games, such as demos and educational titles. Membership does not guarantee that a particular title is preserved or playable.

| Built-in set | Systems | Inventory |
| --- | ---: | --- |
| No-Intro | 94 | [No-Intro branch of the Daily Pack](research/research-no-intro.md) |
| Redump | 42 | [Main disc DATs](research/research-redump.md) |
| TOSEC | 118 | [Main TOSEC branch](research/research-tosec.md) |
| TOSEC-ISO | 34 | [TOSEC disc image branch](research/research-tosec.md) |

Together these sets cover 151 unique systems. For example, load **No-Intro** and add **Redump** to get 117 systems. The 19 systems they share count once.

Use **New** for an empty set or **Save as** to copy the current selection. **Add from** includes missing members of another set and leaves existing selections intact. Its button shows how many systems will be added. **+ New** marks those systems in the table. Collapsed groups show how many additions they contain, and a message calls out any additions hidden by filters. These operations cover every system in the chosen set, even when a search or filter is active. Copies are independent. Custom sets keep their explicit membership when the catalog grows.

With a search for `sony`, **+ New** marks PlayStation 2 and PlayStation 4. **Add 23** also includes 21 systems outside the search. You can clear the search to review them before adding.

![No-Intro selected with a preview of the 23 systems Redump would add.](images/system-set-additions.png)

**Rename** and **Delete** apply to custom sets. Deleting the selected set switches to **All systems**. You can edit multiple sets before choosing **Apply changes**, which saves all pending edits locally and activates the selected set. **Discard changes** cancels all pending set edits. Switching sets leaves handhelds, ranking and display preferences alone.

### Review placements

**Primary handheld** shows where a system would map with your current handhelds and settings, even when excluded. A plus sign and number indicate additional primaries across display modes. **Partial** means some modes have no primary. Expand either entry to see each mode. **Unplaced** means no mode has a primary.

Use **Show** to filter for fully mapped, partially mapped or unplaced systems. These filters cover both included and excluded systems. The pending exclusion counts cover only systems you’re about to exclude. Changing your handhelds, criteria or manual picks in another tab updates the mappings without discarding pending edits.

Search opens matching groups and clearing it restores your previous layout. Group checkboxes and bulk selection apply to every matching system, including those inside collapsed groups.

![System Explorer filtered to Game Boy, with Game Boy Color unchecked and one exclusion pending beside Discard changes and Apply changes.](images/system-selection.png)

Pending edits stay in the same browser tab when you switch views or reload. Select **Apply changes** to use them for mapping, or **Discard changes** to return to the saved selection. Each exclusion covers all modes of a system and removes it from both mapping tables, unmapped counts, and the folder export. Display Explorer and the research pages still cover the full catalog.

## Appearance

Open the half-circle icon in the header. Choose **System** to follow your device’s light or dark setting, or select **Light** or **Dark** to keep it fixed. Choose a color palette independently. **Forest** is the original green, **Ocean** is blue, **Plum** is purple and **Ember** is warm orange. Checkmarks identify both active choices. The browser remembers them across pages and includes them in settings backups. Older backups use Forest.

## Backup and restore

In **My handhelds → Backup & restore**, choose **Export settings** to download a portable JSON file. Its default name is `retro-system-mapper-settings-YYYY-MM-DD_HH-mm-ss.json` using local time. You can rename the file. **Import settings** previews the backup date, app version, counts and any entries unavailable in the destination catalog. **Restore settings** replaces this installation’s preferences and recalculates placements. The preview also offers **Export current settings** before replacement.

The file includes handhelds in order, mapping rules, manual picks, all custom sets, the active set, pending system edits, theme, and the current tab’s view preferences. Display Explorer comparisons, table filters, system grouping and collapsed groups resume in the destination tab. Pending edits still require **Apply changes**. Version 2 backups include named sets. Older version 1 backups import automatically. Backup files work across browsers and site paths, including beta and stable versions that support the backup format. The folder mapping export remains available for the folder CLI.

## Explore the evidence

By default, select the arrow beside a system to read **Game notes** about exceptions such as a keypad used during setup or a stylus gesture. The mapper checks standard gameplay controls. A physical binding and a complete touchscreen scheme can qualify independently. A virtual stylus moved with a stick counts as physical input. Game notes never change scores, break ties or prevent a handheld from being **Primary** or **Also fits**. Screen and layout requirements still apply.

Dreamcast, GameCube, Xbox, Xbox 360, Xbox One, PS3 and PS4 prefer analog trigger travel. Two trigger buttons are still required. When travel is digital or unverified, the mapper assumes on/off input and flags the limitation in Game notes. Partial presses, gradual acceleration or braking may require extra bindings, and some games may be unplayable without them. Controls first favors the higher-fidelity binding. Display first compares display fit first.

For Bally Astrocade, FinalBurn Neo uses the D-pad, a face button and the left stick for the rotary knob. Turn off analog-to-digital conversion to keep the knob separate from movement. Start supplies keypad 1. Some games need more keys. On a handheld without sticks, use [MAME’s analog input assignments](https://docs.mamedev.org/usingmame/ui.html) to turn the knob in steps with two shoulder buttons. Display Explorer uses MAME’s reference picture for the system, so the control and display references can come from different cores.

The **mapping review** lists core input bindings for each system. A documented way to operate the standard controller through a handheld’s recorded controls qualifies as an alternate binding. Each route identifies the core, setup and limitations. Optional controllers and game-specific bindings appear alongside it. For example, the six-button Pocket Classic can place Jaguar Pro Controller actions on its upper face buttons after a RetroArch remap. Its touchscreen can also host the Jaguar keypad. Browse the **Libretro core index** to see which systems each core names, including machines that share a frontend folder or have no ES-DE entry. The **MAME machine index** groups software-bearing machines by driver and preserves model variants. The **discovery review** covers additional systems and unresolved frontend names. You can also print the mapping report as JSON with `python3 -m tools.mapping`.

Open the **display explorer** to inspect a specific pairing. The picker searches the full system matrix by system name, canonical ID and recorded frontend folder aliases. For example, `gba` finds Game Boy Advance and `nds` finds both Nintendo DS and Nintendo DSi. Use the arrow keys and Enter to select a result, or Escape to return to the current comparison. The [display guide](display.md) explains the calculations. The [coverage notes](explorer-coverage.md) distinguish measured pixel modes, TV output modes and monitor-only comparisons. Select a source video mode to compare panel usage at integer scale and aspect fit. To export a standalone Display Explorer for the built-in handhelds, run `python3 -m tools.explorer --output display.html`. For NTSC NES and SNES, compare the active picture inside its CRT reference frame. The Nintendo DS illustrates the two-screen requirement. The **arcade inventory** lets you look up individual drivers and sets.

Use `python3 -m tools.arcade_plan /path/to/ROMs/mame --catalog mame` or substitute `fbneo` for both names to preview a split of your own archives and their dependencies. The overview has separate **Horizontal (4:3)** and **Vertical (3:4 · TATE)** rows for MAME and FBNeo. Choose the **Arcade** category to view them alongside arcade boards. The **ES-DE folder index** covers all 195 upstream names across the seven pinned profiles, including shared folders and OS-specific placeholders. [Arcade sources and counting rules](arcade-displays.md)
