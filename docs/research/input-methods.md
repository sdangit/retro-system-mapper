# Physical controls and touch in system mapping

Audit of the December 17, 2026 catalog at `1e0683a` · [All 231 systems and their sources](input-inventory.md) · [Rebuild the inventory](../../maintainer/input_audit.py)

## Decision

**Let a complete standard play scheme qualify for Primary or Also fits. Put game-specific exceptions in a footnote with zero effect on eligibility, score, tie breaks or manual picks.** This also applies when the exception is important to the particular game. A system placement describes an ordinary way to play it. It cannot guarantee that every title, mode, accessory or setup screen works.

Do not set a library percentage. That would require a defined denominator, a rule for revisions and regional duplicates, a way to handle untested games and representative game-level evidence. The evidence here covers systems and emulator bindings. It cannot estimate how rare mixed play is.

No reviewed system establishes that every game requires both a physical controller and direct touchscreen input. **Eleven** entries currently allow a mixed mapping. Some model all controls on the original device. Others describe optional overlays. Neither establishes a library-wide requirement.

### A rule the mapper can apply

1. Identify an ordinary control scheme from the original controller and documented core defaults. A supported physical remap, a complete touch interface or an independently usable pointer substitute can be another scheme. Record its actual setup. A single playable outlier is insufficient evidence of a standard scheme.
2. Evaluate each scheme separately. A stick moving a virtual stylus counts as physical. A touchscreen overlay sending a RetroPad button counts as touch. A mouse is a pointer, and a drawn keypad operated by a D-pad is physical. Check that required actions can be used together without occupying the same axis or button.
3. Use the best supported complete scheme. Keep the current distinction between original and alternate bindings where justified. Never reward the mere presence of a touchscreen or downgrade a standard scheme for missing an optional feature. Check all viable routes before choosing one, independent of file order.
4. Require mixed input only when a documented common play or unavoidable startup step needs both, and no independently usable alternative covers it. Keep the evidence and scope with that decision. A title with a special control requirement gets a title note. Missing evidence stays unknown. Do not assume that removing a touch flag proves a keypad, pointer or boot screen works.
5. Preserve independent screen, layout, performance and controller checks. If a title is explicitly selected in a future game-level view, that view can show a stronger warning without changing system placement.

Example placement text for the G350 follows.

> **Also fits · Bally Astrocade**<br>
> Use the D-pad, trigger button and analog knob. Some games need more console keypad keys during setup. Configure those keys for the game.

For the proposed physical Astrocade route, I replayed Controls first, Aspect fit, 60% minimum and Overlap in collection order G350, RG477V, Pocket Nova. Giving each handheld the same alternate controller score of 2 produced **RG477V primary, G350 and Pocket Nova also fit**. This was a simulation. The original data excluded the G350. The subsequent beta update adds the physical FBNeo route.

## What the audit covered

The [catalog](../../data/catalog.json) has 249 entries. The 231 assignable entries comprise 78 gamepad profiles, 47 specialized profiles and 106 title-specific profiles. Ten collections, six emulator sets and two distribution entries do not have independent system placements. The inventory evaluates 65,835 controller comparisons against 285 handheld profiles.

The review cross-referenced [controller layouts](../../data/controller-layouts.json), [core records](../../data/core-inputs/), [controller scoring](../../tools/_shared/controllers.py), [hardware gates](../../tools/_shared/criteria.py) and [placement ranking](../../web/placement-ranking.js). It screened the 167 distinct primary source files cited by the core records for input handling, then examined touch, pointer, keypad, stylus and overlay cases in detail. The pinned BlastEm citation contains an embedded newline, removed for retrieval and inventory links. This was source review and simulation, without hardware playtesting or an exhaustive review of game manuals.

| Coverage | Findings |
|---|---|
| 222 systems with at least one core record | 242 system/core pairs. 143 have at least one general route, 62 have only title-specific routes and 37 have no established route. These counts refer to pairs. |
| 9 systems without core records | Xbox One, PS4 and Switch have hardware baselines. Future Pinball, MUGEN, Visual Pinball, Android, Flash and Solarus keep software-specific controls. No universal touch requirement is established. |
| 224 core routes counted separately per system | 151 general and 73 title-specific. Six general routes mix physical and touch. One is touch alone. The rest contain no explicit touch requirement, which does not rule out optional touch support. |
| 8 mixed baseline profiles | DS, DSi, 3DS, Wii U, Vita, Game.com, Coolbar and Nicai. Three also have mixed core routes. Jaguar, Jaguar CD and Astrocade add three more through core routes alone. |
| 1 separately modeled touch alternative | [Numero for TI-83](https://docs.libretro.com/library/numero/) already lists D-pad plus A and tapping calculator keys as separate alternatives. This is a useful pattern. |

The [inventory](input-inventory.md) records the current classifications, including gaps. Its counts are independent of display eligibility. A player can have analog controls and no verified touch capability. A missing touch value is unknown, not proof of absent hardware.

## The 11 mixed entries

### Bally Astrocade

The mapper’s only emulator route uses a US-101 touch keyboard alongside a physical pad. The original grip needs movement, fire and a knob. [MAME declares the knob as a paddle](https://github.com/libretro/mame/blob/cbcc82810e126c0fdb6fbae4ecef66bf71ff3dde/src/devices/bus/astrocde/joy.cpp#L40-L51). [Its libretro module](https://github.com/libretro/mame/blob/cbcc82810e126c0fdb6fbae4ecef66bf71ff3dde/src/osd/modules/input/input_retro.cpp#L1439-L1459) sends the left stick through a [helper that assigns horizontal motion to both movement and paddle](https://github.com/libretro/mame/blob/cbcc82810e126c0fdb6fbae4ecef66bf71ff3dde/src/osd/modules/input/assignmenthelper.cpp#L193-L219). For independent control, test a dedicated knob axis and D-pad-only movement. Do not promise independence from the default MAME assignment.

[FBNeo’s home driver](https://github.com/libretro/FBNeo/blob/85c89235d5358aa3282d78d837e7682f77dee82f/src/burn/drv/pre90s/d_astrocde.cpp#L329-L337) exposes a separate digital pad, trigger and relative X axis. [Its RetroPad binding](https://github.com/libretro/FBNeo/blob/85c89235d5358aa3282d78d837e7682f77dee82f/src/burner/libretro/retro_input.cpp#L2332-L2355) sends the left stick to that axis. [Start supplies keypad 1](https://github.com/libretro/FBNeo/blob/85c89235d5358aa3282d78d837e7682f77dee82f/src/burn/drv/pre90s/d_astrocde.cpp#L2438-L2452). This supports a physical grip route. Preserve which core supplies it, especially because the current display mode is from MAME.

The [Tornado Baseball instructions](https://ballyalley.com/cart_manuals/html_manuals/3001-tornado_baseball_et_all.html) describe selecting a game with the trigger and knob. [Amazing Maze](https://ballyalley.com/cart_manuals/html_manuals/amazing_maze.htm) also describes an equals-key step for certain scores. Keep keypad setup in the note. Start alone cannot substitute for the entire keypad.

### Jaguar and Jaguar CD

[Virtual Jaguar](https://docs.libretro.com/library/virtual_jaguar/) exposes standard gameplay buttons and a subset of keypad controls. Enabling core remapping exposes the remaining keys. The [Jaguar overlay](https://github.com/libretro/common-overlays/blob/8cc97a529fc642ec9e40e2c2f7e7e5c53ea88428/gamepads/Named_Overlays/Atari%20-%20Jaguar.cfg#L96-L185) can supply a keypad, but switches layouts. Do not assume every simultaneous fire/keypad combination works on touch alone. Retain the physical route and describe the overlay as optional. Document games needing chords or special peripherals separately. A controller missing the optional overlay should still be able to win.

### Nintendo DS, DSi and 3DS

[melonDS DS](https://docs.libretro.com/library/melonds_ds/) and [Citra](https://docs.libretro.com/library/citra/) provide a right-stick cursor and R3 press. Preserve the physical virtual stylus route. Direct touch is useful for handwriting and fast gestures. Citra can assign the same stick to the C-stick and cursor, so check conflicting actions. DSi-specific camera and microphone use requires title evidence. The DS examples below cannot establish DSiWare coverage.

- [Mario Kart DS](https://www.nintendo.com/eu/media/downloads/games_8/emanuals/nintendo_ds_21/Manual_NintendoDS_MarioKartDS_EN.pdf#page=4) documents button-based racing. Check menus and first-run setup separately.
- [Phantom Hourglass](https://www.nintendo.com/eu/media/downloads/games_8/emanuals/nintendo_ds_21/Manual_NintendoDS_TheLegendOfZeldaPhantomHourglass_EN.pdf#page=5) emphasizes the stylus and microphone. [Metroid Prime Hunters](https://www.nintendo.com/eu/media/downloads/games_8/emanuals/nintendo_ds_21/Manual_NintendoDS_MetroidPrimeHunters_EN.pdf#page=5) offers multiple control schemes.
- [Kid Icarus: Uprising](https://csassets.nintendo.com/noaext/image/private/t_KA_PDF_MIN/manual-3DS-kid-icarus-uprising-en?_a=DATAg1AAZAA0#page=7) combines movement, touch aiming and a shoulder button in its basic layout. [Super Mario 3D Land](https://www.nintendo.com/eu/media/downloads/games_8/quick_start_guide/QuickStartGuide_3DS_SuperMario3DLand_EN.pdf#page=2) uses buttons for movement and jumping and the lower screen for a stored item.

Keep native touch, virtual stylus and button-only play distinguishable. An individual gesture-heavy game should never bar a handheld that covers a standard scheme. Label button-only coverage honestly when neither stylus method is available.

### Wii U

[Cemu](https://docs.libretro.com/library/cemu/) maps GamePad buttons and the Pro Controller to RetroPad. Mouse or touch targets the GamePad picture. [Mario Kart 8](https://csassets.nintendo.com/noaext/image/private/t_KA_PDF/manual-WiiU-Mario_Kart_8?_a=DATC1RAAZAA0#page=10) supports Pro Controller play. [Kirby and the Rainbow Paintbrush](https://www.nintendo.com/en-gb/News/2015/May/In-shops-and-on-Nintendo-eShop-now-Kirby-and-the-Rainbow-Paintbrush-1007577.html) uses drawing for Kirby while other players can use physical controllers. This is also a player-role distinction.

Separate the ordinary GamePad button mapping, touch-dependent actions and Pro Controller compatibility. The hardware gate currently rejects a known non-touch lower panel independently of controller scoring. Review that gate together with the profile. All 20 dual-screen models currently record lower touch, so the separate veto is latent. A screen-count policy is a different decision.

### PlayStation Vita

[Vita3K](https://docs.libretro.com/library/vita3k/) exposes buttons and sticks on port one. The pointer controls the front surface or the rear surface while L2 is held. The mapper’s baseline can award a direct fit without checking that rear selector. Keep front, rear, motion and simultaneous touch requirements separate. [MouseCraft’s developer](https://blog.playstation.com/archive/2014/07/08/mousecraft-launches-tomorrow-ps4-ps3-ps-vita/) explicitly supports touch alone, traditional controls alone or both. [Tearaway](https://blog.playstation.com/?p=103848) uses rear interaction. Neither title should define the other’s requirements.

### Tiger Game.com

[The MAME driver](https://github.com/libretro/mame/blob/cbcc82810e126c0fdb6fbae4ecef66bf71ff3dde/src/mame/tiger/gamecom.cpp#L57-L87) exposes digital controls and a stylus press. Artwork handles grid position. [Tiger Casino](https://www.hasbro.com/common/instruct/CASINO.PDF#page=5) allows directional selection plus A in several menus but describes touching the cartridge at startup. [Frogger](https://www.hasbro.com/common/instruct/FROGGER.PDF) distinguishes play and setup controls. Record ordinary button play and flag the unresolved launch path. A successful button mapping for a running game does not establish that a pad can boot it from a clean configuration. Nor does a touchscreen specification alone prove the MAME grid receives its taps.

### Coolbar and Nicai

The [Coolbar core](https://github.com/AloysHF/CoolbarEmu/blob/9292e8984abdbfc7e06715c4eb99ad95808840f8/docs/RetroArch-Core.md#retropad-button-mapping) and [earlier Nicai revision](https://github.com/AloysHF/CoolbarEmu/blob/a8ff7d0f2f93c3c6f3e5296b84d8c42212e58ade/docs/RetroArch-Core.md) offer a RetroPad keypad layer and a pointer. A frontend mouse can also supply the pointer. The [compatibility log](https://github.com/AloysHF/CoolbarEmu/blob/9292e8984abdbfc7e06715c4eb99ad95808840f8/docs/Game-Compatibility.md) records touch shooting in A/23 and numeric-5 firing in A/99. Neither observation proves exclusive control for a complete playthrough. Model keypad and pointer independently. Keep known mixed sequences at title level. These are related runtimes, so counting them twice as independent evidence would exaggerate prevalence.

## Touch support outside those eleven

| Cases checked | What to preserve |
|---|---|
| NES, SNES-family, PlayStation and Master System | [FCEUmm](https://docs.libretro.com/library/fceumm/), [bsnes](https://docs.libretro.com/library/bsnes/), [Beetle PSX](https://docs.libretro.com/library/beetle_psx/) and [Gearsystem](https://docs.libretro.com/library/gearsystem/) offer pointer or touch options for particular gun devices. These belong with the relevant peripheral or game. |
| PS4, Switch, Xbox One | [DualShock 4](https://manuals.playstation.net/document/en/ps4/basic/pn_controller.html) has a controller touchpad. The [Switch](https://en-americas-support.nintendo.com/app/answers/detail/a_id/22633/~/nintendo-switch-system-diagram) has a screen digitizer. Preserve the catalog’s physical profiles and flag special actions separately. [XInput](https://learn.microsoft.com/en-us/windows/win32/api/xinput/ns-xinput-xinput_gamepad) describes a controller interface, without establishing an emulator route. |
| Palm OS, Java ME, Symbian, Android | [Mu](https://docs.libretro.com/library/mu/) uses the left stick and R1 for stylus actions. [FreeJ2ME Plus](https://docs.libretro.com/library/freej2me_plus/) moves a pointer by stick. EKA2L1 has separate key and pointer events. [Android controller support](https://developer.android.com/games/sdk/game-controller/controller-input) is application-specific. Keep software scope. |
| Pico, Copera, Wii, CD-i | PicoDrive can emulate a pen and page changes with buttons. A corresponding Copera route remains unresolved. [Dolphin](https://docs.libretro.com/library/dolphin/) exposes multiple controller types. [ZCdi](https://docs.libretro.com/library/zcdi/) can move a pointer from the pad. Test the full action set, including page turning and extensions. |
| Home computers, adventure engines, calculators | [DOSBox Pure](https://docs.libretro.com/library/dosbox_pure/), [ScummVM](https://docs.libretro.com/library/scummvm/), [VICE](https://docs.libretro.com/library/vice/) and [Theodore](https://docs.libretro.com/library/theodore/) have multiple input paths. A virtual keyboard may work with a pad. Typing long commands, using a mouse and occasional menu selection are different tasks. |
| Arcade, engines and fantasy consoles | [FBNeo](https://docs.libretro.com/library/fbneo/), [MAME 2003 Plus](https://docs.libretro.com/library/mame2003_plus/) and [Lindbergh](https://docs.libretro.com/library/linuxloader/) distinguish devices or games. Check credit/start separately from touch gameplay. [TIC-80](https://docs.libretro.com/library/tic80/) offers mouse interaction by touch. A supported API does not establish a requirement for all projects. |

## Stress test of a blanket ban

I disabled the current mixed control paths without adding replacements. The [inventory](input-inventory.md) shows all controller-level results. I also passed the resulting controller scores through [the existing ranker](../../web/placement-ranking.js) using all 285 models, the first source mode, Controls first, Aspect fit, 60% minimum, other ratios allowed and default physical layouts. These are counts of eligible candidates before selecting a winner or restricting overlap. They are neither game counts nor predictions of the proposed policy.

| System | Current candidates | With mixed paths withheld |
|---|---:|---:|
| Jaguar and Jaguar CD, each | 210 | 192 |
| Astrocade | 152 | 0 |
| DS and DSi, each | 20 | 10 |
| 3DS | 16 | 10 |
| Wii U | 10 | 0 |
| Vita | 133 | 0 |
| Game.com | 150 | 0 |
| Coolbar and Nicai, each | 11 | 0 |

Six entries lose every candidate because their current records lack a qualifying independent route. That demonstrates a catalog gap. It cannot prove mixed gameplay is mandatory. An independent touch-only route, such as Numero’s, was left intact.

## Implementation checks for a later policy change

- Add physical and touch alternatives before retiring a mixed route. Verify the core actually receives the intended input. Keep core identity, defaults, remaps and launch steps visible.
- Prove that adding a title warning leaves both a primary and an overlap placement unchanged. Repeat with a manual primary and both ranking priorities. In the G350 case, verify the knob can move without triggering left/right movement.
- Test clean startup, ordinary gameplay and one known exception per affected family. Include a game requiring simultaneous inputs and one with interchangeable control schemes. Treat these as regression examples, never a frequency estimate.
- Keep per-title exceptions separate from the current whole-profile `controller_per_title` bypass. That bypass can allow an unknown controller score. A footnote should leave the ordinary controller assessment intact.
- Continue to reject a demonstrated lack of necessary ordinary controls. Reserve an explicit mandatory mixed exception for evidence that rules out single-method routes for the shared task.
