# Estimating original-system demand

Workload tiers describe the original system at its native rendering resolution. My Handhelds uses the tier together with generation to select a comparable performance estimate when display fit, control fit and screen arrangement are tied. Gameplay observations and emulator routes remain available in the evidence views. [Performance tie-breaks](performance.md)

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

## Release years and generations

Each sourced year or generation links to its evidence in the System review and matrix details. All 53 consoles and 25 handhelds currently compared have a source-listed release year. The pinned Batocera definitions retain their original years even when a manufacturer, museum or historical timeline establishes an earlier launch. Regional dates can differ. The catalog prefers a documented first launch where available. Definitions with an unspecified region still carry their source.

The generation field records its comparison family (home console, handheld or hybrid). The Wikipedia timeline is the reference for the major systems and has separate handheld tables. Where a handheld appears in two periods, the catalog follows its table entry and records the other mention. Other documented classifications carry their own source. Release years alone never assign a generation. Console generations and emulation workload tiers have independent meanings. [System history](../data/system-history.json) · [Console and handheld timeline](https://en.wikipedia.org/wiki/History_of_video_game_consoles#Home_console_history_timeline_by_generation)

System Explorer dates computer families from the first model and add-ons from their own release. The Amiga family starts with the Amiga 1000 in 1985. The Amiga 600 and 1200 each have a 1992 entry. The Spectrum Next starts with the board shipped to backers in 2017. The cased computer followed in 2020. For arcade boards, a dated commercial game can establish the year. Sega records Sports Jam on NAOMI GD-ROM in December 2000. [Amiga 1000](https://www.computerhistory.org/revolution/personal-computers/17/298/1177) · [Spectrum Next history](https://www.specnext.com/the-zx-spectrum-next-history-so-far/) · [Sega arcade history](https://www.sega.jp/history/arcade/product/15563/)

Software entries use a documented public release of the named engine or runtime, including a downloadable preview. OpenBOR dates to the named open-source project in 2005. The original Beats of Rage game shipped in 2003. Omicron’s author published a release in 2018, three years before its first tagged GitHub release. [OpenBOR project history](https://github.com/DCurrent/openbor#history) · [Omicron release](https://github.com/msx80/Omicron/commit/f7dd4820bcf6f28acbab945efe630b1a7eedff12)

The horizontal and vertical MAME and FBNeo entries group arcade machines from many years. Each layout therefore has an empty year. Five runtime dates also remain open after the December 2026 review.

- **Coolbar CBE and Sunplus Native32.** HippOS lists 2005 and 2008 respectively. The available format documentation describes an era of use, and the launch years still need corroboration. [HippOS system list](https://hippos-linux.org/docs/systems/list/) · [Native32 format history](https://aloyshf.github.io/Native32Emu/)
- **Nicai / MStar CBE and SnowFish / SFA.** Libretro dates Nicai to roughly 2005–2011. SnowFish records date its STEP software to 2007, but the release date of the SFA application format remains unclear. [Nicai format](https://docs.libretro.com/library/nicaiemu/) · [SnowFish software registrations](https://static.cninfo.com.cn/finalpage/2016-03-17/1202051557.PDF#page=45) · [SFA format](https://docs.libretro.com/library/snowfishemu/)
- **Sunplus SPMP8000.** The Letcool N350JP documents a gaming handheld using the chip in 2010. Earlier reporting describes the Sunplus 8000 chip in 2008. Neither dates the first public release of the native game platform. [Letcool hardware](https://handheldsarena.com/brands/letcool/) · [Contemporary chip coverage](https://www.paperblog.fr/996530/mp3-sunplus-8000-nouvelle-puce-chinoise-pour-pmp/amp)
