# Unresolved staging folder keys

All 16 keys occur in the staging inventory's **untested** lane. Twelve have an existing ES-DE discovery review, two match reviewed Batocera keys, and two have only a possible family or runtime interpretation. The counts describe folder keys. They establish neither the identity of individual files nor an installed emulator. This audit used only `source_key` and `lane` from the cached inventory.

| Staging key | Disposition |
| --- | --- |
| `amigademos` | **Local collection lead.** “Amiga demos” suggests the Amiga family. The pinned macOS profile has `amiga`; the local label leaves the model, chipset and packaging open. |
| `cdi` | **Cross-profile candidate.** Batocera explicitly maps this key to `philips.cd-i`. The macOS ES-DE profile calls that system `cdimono1`. Confirm which layout supplied the staging key. |
| `cps` | The ES-DE umbrella spans CPS generations. Identify the arcade machine before choosing CPS1, CPS2 or CPS3. |
| `doom` | ES-DE lists multiple Doom launch options. Resolve the data and required source port at software level. |
| `kodi` | ES-DE identifies Kodi as a media-center launcher. Exclude it from counts of original systems. |
| `moto` | ES-DE identifies the Thomson MO/TO family. TO8 is one canonical member; verify the model. |
| `msx` | The generic ES-DE MSX key leaves MSX1, MSX2, MSX2+ and turbo R unresolved. |
| `neogeo` | Resolve AES versus MVS and the game/BIOS set. An AES or MVS interpretation provides no basis for assigning Neo Geo CD. |
| `oric` | ES-DE names an Oric family. The Atmos record is a candidate pending machine identification. |
| `pc` | ES-DE names IBM PC. Identify the original hardware and operating environment before choosing a DOS or Windows runtime. |
| `pet` | **Cross-profile candidate.** Batocera maps this exact key to `commodore.pet`. The pinned macOS ES-DE profile has no corresponding `pet` entry. |
| `quake` | The macOS profile lists routes for more than one Quake engine. Identify the required game data, generation and port. |
| `spectravideo` | The macOS profile uses the family name. Batocera narrows its own key to SV-328; the discovery ledger distinguishes SVI-318 and SVI-328. |
| `tanodragon` | ES-DE identifies Tano Dragon. Resolve model, firmware and media before using a Dragon 32 record. |
| `ti99` | ES-DE names the TI-99 family. The discovery ledger distinguishes TI-99/4 and TI-99/4A. Verify model and peripherals. |
| `zcode` | **Local runtime lead.** Z-machine story data is a plausible interpretation. The reviewed macOS key is `zmachine` for `runtime.z-machine`. Confirm the format before choosing an interpreter. |

The reviewed decisions and source-specific keys are available in the [discovery register](../../data/discovery-review.json), [Batocera crosswalk](../../data/imports/batocera.json) and [ES-DE aliases](../../data/aliases.json). Profile revisions and content hashes are in the [source lock](../../data/sources.lock.json).
