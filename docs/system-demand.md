# Estimating original-system demand

The performance criterion compares an original system’s estimated demand with the target handheld’s demonstrated range. The estimates assume ordinary play at the original rendering resolution. Exact handheld and emulator observations take precedence over estimates. The separate emulator-support criterion accounts for the available software route.

| Tier | Reference workload |
| --- | --- |
| 1 | Early 2D consoles and handhelds, base 8-bit microcomputers |
| 2 | Later 2D platforms and first-generation PlayStation |
| 3 | Nintendo 64, Dreamcast and PSP |
| 4 | GameCube, Wii and PS2 |
| 5 | Wii U, PS3, Xbox 360 and Switch |
| 6 | PS4 and Xbox One class |

Each entry records its basis. `system` uses a named reference system, a related hardware family or a specific architectural consideration. `era` uses a broader design or generation comparison. Both represent project estimates. The numbers express ordering, so a two-tier gap has no fixed frame-rate meaning. `varies` leaves the tier empty for entries such as DOS, which can target very different machines, and entries with too little evidence for a useful estimate. A direct device observation still applies when the original system has no tier. Each row is keyed to a canonical ID in [the demand catalog](../data/system-demand.json).

The Flycast family illustrates how to estimate a less familiar board. NAOMI, Atomiswave and System SP share enough of the Dreamcast platform to start in the same band. NAOMI 2 has added graphics hardware and gets a higher estimate. The Jaguar also receives extra headroom because its emulator handles GPU, DSP and blitter timing. These adjustments are inferences from emulator documentation. A reported result for the particular title and device gives a stronger basis for placement. [Libretro arcade platforms](https://docs.libretro.com/guides/arcade-getting-started/) · [Flycast](https://docs.libretro.com/library/flycast/) · [Virtual Jaguar](https://docs.libretro.com/library/virtual_jaguar/)

Record internal rendering resolution separately from final display scaling. A PSP frame that fits the panel at 3× can still originate from 1× internal rendering. PPSSPP’s internal resolution setting changes GPU work. Dolphin also documents differences in host CPU and GPU requirements, and MAME describes how implementation and accuracy can change the cost of emulating a machine. [PPSSPP graphics settings](https://www.ppsspp.org/docs/settings/graphics/) · [Dolphin FAQ](https://dolphin-emu.org/docs/faq/) · [MAME introduction](https://docs.mamedev.org/initialsetup/mameintro.html)
