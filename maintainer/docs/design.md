# Architecture and delivery plan

The catalog, evidence and decision rules form a shared library for the future CLI and website. Both clients should request the same eligibility decision and explanation for the same inputs. Keep personal paths, files and overrides local. Public research data should remain reusable with a different device collection.

## Editing a handheld collection

The build packages the shared model catalog and comparison facts. **Edit my handhelds** searches that catalog offline and saves the selected model IDs in the browser. Adding or removing a model updates the overview and Explorer. Custom hardware, installed OS selection and preference overrides belong to the settings revamp.

During the settings revamp, consider a per-handheld option labeled **Allow single-screen systems on this device** for dual-screen handhelds. Default it off for the RG DS. Enabling it would let single-screen originals compete for placement under the selected criteria. Originals that require two physical screens would still require a dual-screen handheld.

On save, the browser should evaluate the edited collection with the same rules used by the CLI. Refresh the overview, matrix and display comparisons together. Preserve eligible choices, reopen ties when a chosen device is removed, and explain which evidence applies to a new unit. If the model has no gameplay evidence, it can still show a display comparison when its panel is known. Editing a collection should work offline with the installed catalog and require no site rebuild.

## Import and reconciliation

1. Select the upstream project, exact revision, configuration path and platform. Save a digest, retrieval date and any local generator version. Preserve upstream licensing and attribution. The cache holds original metadata locally. Tracked files hold selected facts and reviewed links.
2. Parse records in their native namespace. Keep source key, profile, raw folder path, extensions and launch alternatives together. Never execute a launch command while importing it. A folder can name an emulator distribution, a platform, a runtime, an adapter or a collection.
3. Use reviewed exact links to canonical IDs. For future review suggestions, normalize case, punctuation, regional names and manufacturer names, preserving the original values. A fuzzy match, a file extension or a shared BIOS alone cannot authorize a merge. Keep collisions and conflicts in a review queue.
4. Store many-to-one aliases and one-to-many candidates. Genesis and Mega Drive can share one platform ID and retain regional paths. Famicom Disk System keeps an expansion identity and base dependency. Super Game Boy is an adapter. A game filed under `nds` needs more evidence to distinguish DS and DSi. Ports, favorites, recently played, storefronts and multi-instance views need their own semantics.
5. Keep reviewed IDs stable across renames and source refreshes. A split or merger needs an explicit migration and retained prior ID. Diff source removals, new keys, changed launchers and changed mappings before replacing a baseline. Keep unresolved systems out of automated deployments.

In the seed, ES-DE profiles share one reviewed key table. Observations retain their OS-specific source identity, path and commands. Introduce a profile-specific override if the same key changes meaning in one configuration. Other projects have explicit, typed relationships in `data/source-links.json`. A MiSTer tag for a machine is a discovery lead. It does not supply an Android core or a ROM path.

## Compatibility is a relationship

A meaningful observation needs the original platform or game, emulator and packaging form (standalone or Libretro core), host such as RetroArch, frontend and route, device/architecture, OS/firmware build, emulator build, graphics backend and settings. Android packages and intents, Linux distributions and ABIs, Windows builds and macOS builds may each differ. Keep Raspberry Pi model, board image and architecture explicit when researching Pi targets. A generic AArch64 Linux route does not identify the G350 firmware or any particular Pi. The user's additional term “pic” is unresolved and has no inferred OS mapping.

Record these questions independently.

| Question | Evidence that answers it |
| --- | --- |
| Does the frontend provide a route for this form? | Exact label and command from its OS-specific configuration. Distinguish listed, missing and placeholder. A manually installed emulator might still run. |
| Is a compatible binary available? | Release artifact, distribution package or installed binary with OS, ABI, version and relevant dependencies. |
| How mature is the port? | Maintainer release status such as experimental, stable or deprecated with date and scope. Missing flags remain unknown. A core-level flag does not assign maturity to every platform port. |
| How well does a title run? | A recorded device test with build, graphics driver/API, core options, internal resolution, original refresh, speed/frame pacing, audio, input and sample duration. Separate “boots” from sustained playable speed. |
| What can deploy? | Passing hard gates, resolved dependencies and explicit assignment policy. Surface instability, game exceptions and missing evidence. |

The seed records both forms of mGBA across Android, Linux desktop, Linux AArch64, macOS and Windows. Android ES-DE lists the core and omits the standalone route. The desktop Linux profile lists both. No inference about mGBA binary availability follows from the missing route. The pinned ParaLLEl Xbox metadata explicitly marks its core experimental. Keep that flag attached to the core. A passing test for a core must not populate its standalone sibling's performance row.

Use versioned evidence for performance claims. Record who tested, date, release identifier or hash, game region/revision, duration, scenes, settings, observed speed relative to target, stutter and input/audio defects. Where results conflict, preserve both observations and their environments. Manufacturer support lists, core listings and MAME driver status cannot substitute for a test. An experimental port can be considered for a conditional experiment with a stated limitation. Untested entries do not become primary through scoring.

## Arcade and software metadata

Keep the board or hardware family, game release, emulator machine name, ROM set/version and frontend folder in separate fields. Resolve a MAME software shortname within its software list. A MAME device or BIOS entry must never become a playable game during import.

The included MAME extract distinguishes the Pac-Man clone and its Puck Man parent, Street Fighter II's six-button controls, and Punch-Out!!'s two displays. Raw monitor dimensions and rotation belong to each display. The next layer adds cabinet aspect, monitor arrangement, control device by player, buttons/ways, analog axes, required peripherals, orientation, game overrides and tested substitutions. A driver source filename helps identify a board but needs review for drivers covering multiple boards. Device references in XML can identify emulated chips as well as devices needing media. Check ROM and disk requirements before treating a reference as a missing file.

## Local library and deployment CLI

Folder creation is independent of library inventory. The overview exports an offline snapshot of resolved assignments. The folder CLI can create a blank layout from that snapshot with no source library. A separate opt-in whole-directory move accepts explicit system-to-path bindings and one destination per source. Both operations preview by default. An empty tree represents organization preferences, including conditional placements. File-level deployment uses the additional checks below.

Design the workflow as inventory → identify → resolve dependencies → preview → apply an explicitly selected manifest. Dry-run is the default. Keep the source library read-only throughout. Standalone import commands in this milestone handle upstream metadata only.

- Identify local entries using directory hints, extension, headers, archive members and scoped hashes from verified DATs. Record region, revision, variants and confidence. Preserve ambiguities for review. File names and ZIP extensions alone are weak evidence.
- Translate identities through the selected target's real folder conventions, emulator paths and Android storage permissions. Preserve case-sensitive names. Resolve region aliases with a declared destination preference. Detect case folding, invalid paths, symlink escapes, duplicate names and unavailable storage before proposing writes.
- Group CUE sheets with every referenced track, and M3U playlists with every disc. Preserve relative references, disc order and subdirectories. A CHD may carry a parent dependency. Avoid appearing to cover a title when only one disc is present.
- Resolve BIOS, firmware, keys, arcade parent/clone relationships, set version, merged/split/non-merged layouts, samples, CHDs and device media. Optional firmware can become required for a particular game or feature. Report missing or conflicting components. The tool only identifies locally supplied material.
- Track battery saves, memory cards and save states independently from content. Record the emulator/core/version and save format. Treat bidirectional changes, incompatible states and shared memory cards as explicit conflicts. Keep game lists, scraped art, manuals, videos, favorites, play history and custom mappings associated with the correct frontend IDs and relative paths.
- A manifest should include schema/catalog version, source and target profile, assignment reason and state, normalized source/destination paths, byte lengths and digests, groups/dependency edges, planned action, preconditions, missing dependencies, space estimate and conflicts. A copied path must be traceable back to its manifest entry.
- A preview reports copy, already-present, skipped, blocked and conflicting entries. Default behavior avoids overwriting, renaming, pruning or deleting user files. Future apply rechecks input and destination preconditions, stages copies, verifies content before final placement and journals successfully completed groups. Reruns skip identical files and can resume after media removal or partial failure. Save conflicts and stale plans require review. Retain previous manifests for audit.

## Web and collection analysis

The offline site opens with an alphabetical list under each owned handheld. The matrix presents the same placements by system. Display fit is the only initial criterion. Each criterion can be used alone or combined in the browser. The build runs the same JavaScript ranking function in Node to produce the script-free default tables.

Physical-screen policy and known baseline input requirements apply in every view. Aspect fit compares active picture coverage, or the reference monitor shape when only that is known. Integer scale compares whole pixel blocks or whole CRT scanlines. Single placement compares the selected source mode, defaulting to the first mode in catalog order. Overlap compares all modeled modes. Each paired LCD contributes its own measurement in both placements. A device must match or improve every comparable measure to dominate another. If the remaining leaders trade advantages across modes, mark them as mode-dependent. Output-only timings do not supply a game picture. Other fits can appear within five percentage points of a winner in every modeled view.

Performance uses the sourced device/system rating where available, then compares a system or era demand estimate with the handheld’s comfortable range. Prefer a comfortable placement over mixed results. Among comparable fits, use the closest adequate performance tier to keep more capable devices available for heavier workloads. A system above all researched ranges needs a specific report. Emulator support uses the installed OS family and prioritizes demonstrated or documented model routes over generic platform listings. The system evidence page retains the original reviewed assignments. Saved per-system choices apply among currently offered devices in single-placement mode.

Provide a filterable system × device matrix with primary, overlap, conditional, reserved, excluded and unknown states. Selecting a cell should expose gates, source dates, emulator route, performance observations and per-title exceptions. Compare scaled viewports using actual display dimensions, bars, pixel geometry, regions and rotation. Show what remains unknown when a target is only a future profile.

Answer two separate collection questions. For a user's local game inventory, show playable coverage, ambiguous identification, missing dependencies, duplicates, titles with overlapping homes, and titles with no usable destination. For a device collection, compare current coverage with a hypothetical dual-screen, 16:9 or 16:10 device. Count newly eligible titles/systems separately from improvements to existing assignments. Distinguish a hard screen exclusion from missing performance evidence. Report coverage denominators and filters so an engine, a storefront or two regional aliases cannot inflate a hardware count.

## Milestones and acceptance

| Milestone | Acceptance check |
| --- | --- |
| Seed and source audit (implemented) | Validate JSON and joins offline. Reproduce the baseline with verified input hashes. Retain ambiguous DS/DSi keys, profile-specific routes, experimental flags and real arcade metadata. |
| Broaden import coverage | Parse full Batocera YAML, Recalbox declarations/board overrides, MiSTer core lists and MRA metadata, EmuDeck tables, Libretro DAT/RDB families and standalone compatibility lists. Add removed/changed-record review and license checks before publishing larger derivatives. |
| Inventory and matching | Audit installed device software. Add per-title display and input exceptions, emulator-build evidence and source-backed deployment aliases. Exercise keyboard-heavy C64, analog racing, a two-screen arcade title and an unknown environment. |
| Planner and local apply | Synthetic fixtures cover relative paths, multidisc sets, missing BIOS, unchanged copies, save collisions, insufficient space, stale plans and interrupted retries. A default run makes no changes to game folders. |
| Web and gap analysis | Render the same decisions as the CLI. Demonstrate how adding a second physical screen changes eligibility and how adding widescreen can improve an already covered title. |
