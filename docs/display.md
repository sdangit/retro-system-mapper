# Display fidelity

Choose the intended presentation of the game. A circle drawn to look round on the original monitor should look round on the handheld. A known calibration pattern has stronger evidential value than assuming every moon or logo was drawn as a circle. Give a documented title-specific choice precedence over a platform default.

## Display measurements

| Quantity | Meaning |
| --- | --- |
| Video mode and region | Identify the timing, interlace or high-resolution mode, and PAL/NTSC region. Games can switch modes within a frame sequence. |
| Source raster | Sample grid supplied by the emulator. Record what borders or blanking the core includes. |
| Active image | Pixel rectangle carrying picture content. Track offsets when known. |
| Pixel aspect ratio (PAR) | Physical width divided by height of one source pixel in this mode. |
| Active-image DAR | Active width divided by active height, multiplied by PAR. Use rational pairs. |
| Intended display DAR | Geometry of the original monitor, television, cabinet or built-in panel. It can include border outside the active image. |
| Overscan | Record the crop on each edge when known, its region/core/title scope and whether a user selected it. Unknown crop is distinct from a zero crop. |
| Target | Physical display count, panel pixels, physical dimensions, orientation, usable viewport and touch capabilities. |

For original LCD handhelds, research the physical display and pixel shape. For a CRT, the usual television format is a useful default, with regional timing, border and artwork exceptions. For arcade, apply the cabinet rotation to each monitor before fitting it. For vector and segmented displays, model physical geometry and artwork explicitly. Boot resolution or a screenshot's dimensions alone do not settle those cases.

## Worked checks

Nintendo specifies a 240 × 160 raster and a 61.2 × 40.8 mm screen for GBA. Both ratios reduce to 3:2. An RG SP's 720 × 480 panel gives an exact 3× fit with square source pixels. [Nintendo technical data](https://www.nintendo.com/en-gb/Support/Legacy-system/Technical-data-619479.html) · [Anbernic RG SP](https://anbernic.com/products/rg-sp)

![Display Explorer showing the Game Boy Advance raster at 3× integer scale on the RG SP, filling all 720 × 480 panel pixels for an estimated 3.40-inch picture.](images/display-integer-fit.png)

The NTSC NES timing example uses 256 × 240 active samples and 8:7 PAR. Its active-image DAR is 128:105. Including horizontal border to form a 280 × 240 reference frame produces 4:3 at that same PAR. Overscan on a specific television can hide more. Keep the active image and reference frame separate when drawing the preview. [NESdev timing derivation and measurements](https://www.nesdev.org/w/index.php?title=Overscan&oldid=22760)

For a 256 × 224 mode using 8:7 PAR, raw grid aspect is 8:7 and corrected active aspect is 64:49. Neither value alone describes a full CRT. A SNES candidate therefore gets no automatic advantage from the Pocket Classic's near-8:7 screen. Likewise, DOS 320 × 200 artwork intended for a 4:3 monitor should be evaluated at its intended geometry. Raw pixels, forced full-frame 4:3 and widescreen hacks are alternate presentations with explicit labels.

## Scaling calculations

For a square-pixel target of W × H and an active image of w × h at PAR p:q, compare four policies. Apply the chosen crop/border and rotate to the cabinet's viewing orientation first.

| Mode | Calculation |
| --- | --- |
| Raw integer | Use k = floor(min(W/w, H/h)). Show (kw, kh) and label the square-pixel assumption. |
| Corrected integer height | Use k = floor(min(H/h, Wq/(wp))). Source scanlines have integer height k. The ideal width is kwp/q, possibly fractional. |
| Corrected fractional fit | Fit the intended rectangle proportionally within W × H. Report rounding, bars and occupied area. |
| Exact corrected integer axes | Reduce p:q. A source pixel occupies kp × kq target pixels. Use k = floor(min(W/(wp), H/(hq))). |

A zero integer factor means the chosen mode cannot fit at native size. At 8:7 PAR, exact blocks for a 256 × 224 image start at 2048 × 1568. Show fractional correction as a viable presentation when exact blocks cannot fit. Track image area, physical diagonal and pixel consistency separately. Do not silently crop gameplay to improve utilization.

## Game rendering, output and target fit

Select a source mode before comparing devices. For example, 1280 × 720 and 1920 × 1080 have the same 16:9 shape but different integer fits. A sampled output can be scaled by a whole number even if the game was rendered internally at a lower or changing resolution. The Explorer labels that calculation as output scaling.

For a core with several output resolutions, the mapper tries its native or documented reference output first. If it has no 1× fit on a panel, the mapper can try a verified smaller output for the same presentation and name the required setting. Within the display comparison a reference-output fit wins over a reduced-output fit. The minimum aspect coverage and the user's controls priority still apply. Higher internal render settings add no placement credit.

Supermodel sends its chosen resolution to RetroArch. Its native 496 × 384 frame has 384 source lines in a 4:3 viewport. A 640 × 480 G350 fits those lines at 1× in a 512 × 384 picture. A 320 × 240 panel can use the Half setting and display a 256 × 192 picture. [Supermodel options](https://docs.libretro.com/library/supermodel/#core-options) · [Frontend output dimensions](https://github.com/sgiannop/Libretro-Supermodel/blob/9b4aece23e968207b69dd662c0e5b7d2dbce39a9/Src/OSD/libretro/libretro.cpp#L624-L648)


For a TV mode, fit the transmitted frame to the target panel first. A game can fill that frame, place a 4:3 picture inside a 16:9 frame with side bars, or place a widescreen picture inside a 4:3 frame with top and bottom bars. The picture selector illustrates these scenarios. It starts with the picture filling the reference frame. A game-specific finding must identify the render grid, intended picture aspect and in-signal crop before a game-pixel scale or a placement based on that crop can be inferred. Cropping bars in an emulator is a different presentation.

My Handhelds ranks each documented source mode independently. The handheld table groups modes with the same role on the same device and links each mode to Display Explorer. N-Gage uses its single 176 × 208 portrait panel. Lynx and WonderSwan have separate landscape and portrait placements. Exact aspect-ratio matching compares the intended display or CRT frame shape with the target panel. Enabling other shapes applies the selected minimum to each panel’s aspect-fit coverage in both scaling modes. The default is 60%. Aspect-fit coverage uses the geometric picture area before rounding to panel pixels. A 3:4 arcade frame therefore uses exactly 75% of a square panel and qualifies at a 75% minimum. Integer fit requires at least 1×. Among handhelds using the same output preference it compares actual integer-scaled coverage, then the scale multiplier. Controls first compares controller fit before these display measurements. By default, overlap requires matching target panel aspect ratios for every panel in use. Choose **All qualifying handhelds** to include other shapes or **Primary only** to omit secondary placements.

Integer fit requires a known source grid or documented CRT scanline reference and a whole multiplier of at least 1×. Aspect fit can use a frame known only by shape. For equal coverage, prefer the larger integer multiplier or the greater rendered pixel count under aspect fit. For Vectrex the comparison uses the VecX core’s 33:41 viewport. Integer scaling of the vector image is undefined. [VecX geometry implementation](https://github.com/libretro/libretro-vecx/blob/dccff5402a16d1ea7c112095a8e42632bf149506/libretro.c)

## Comparing handhelds in Display Explorer

Display notes appear alongside the preview measurements. Under **Evidence**, **Control notes** lists game-specific input requirements and trigger limitations for the selected system and handheld when applicable.

On a first visit, Display Explorer opens Game Boy Advance on its primary handheld. Links to a specific system and mode also open on its primary when no handheld is specified. A link requesting a particular panel or layout favors a handheld that supports it.

Cards follow collection order. **★ Primary** and **◎ Also fits** show the placements in My handhelds for the selected source mode. The checkmark identifies the handheld in the viewport. A hollow star marks a different winner in Display Explorer. **☆ Primary with crop** means the extra integer step changed the winner. When the uncropped winner already differs from My handhelds, **☆ Integer primary** or **☆ Aspect primary** identifies the selected scaling mode. Other preview changes use **☆ Preview primary**. A manual primary keeps its place while it qualifies.

For a system outside the active set, **★ Potential primary** and **◎ Potential also fits** show where that mode would map if included. The comparison uses your saved mapping settings and any qualifying manual primary. If no handheld qualifies, the comparison says the mode would be unplaced. Exploring these systems leaves your set, counts and exported placements unchanged.

The viewport and comparison cards show both physical panels of a dual-screen handheld. Their relative sizes use the recorded diagonals when both are known. For a single picture, tap **Inactive** to switch panels when the playback layout allows it. Only the selected panel contributes to coverage and visible area. The viewport footer shows the panel aspect ratios and highlights the selected panel.

For a single picture, cards show the estimated visible diagonal for each scaling mode. For two pictures on separate panels, cards show each panel’s aspect and integer coverage, integer multiplier and visible diagonal at the selected scale. **◇ Largest image** marks the largest visible area at the selected scale when at least two handhelds can be measured. Ties share the badge. This comparison includes handhelds outside the mapping criteria and never changes placement. A larger panel can show a larger picture even with more empty space.

The inspector estimates pixels per inch from the panel’s pixel diagonal and advertised size, assuming square display pixels. It converts the visible picture to inches and millimeters. Cropped pixels, CRT borders and gaps between pictures contribute no area. Paired diagonals appear in upper/lower or left/right order, and the comparison adds their areas. For TV output the estimate describes the displayed frame or selected example picture. Missing or ambiguous sizes and incomplete pairs cannot win the comparison.

Use the arrows above the preview image to cycle through your collection. The arrows wrap from the last handheld to the first and back. Select the handheld name to jump directly to another device while keeping the current comparison settings.

Choose **Test grid** to replace the illustration with a grid in each visible picture. For dual-screen systems, the labels stay visible on separate panels and in stacked or side-by-side layouts. The grid follows each picture as you adjust screen balance. Your choice stays active when switching systems or handhelds in the same tab.

Under integer scaling, **Compare next integer step** shows the crop each single-screen raster needs to gain one whole step on each handheld. The limit applies separately to each edge of the centered active image. A 0% limit allows trimming a CRT border while keeping the whole active image. The calculation requires an existing 1× or larger fit and preserves the mapping’s aspect-ratio and controller criteria. When the limit covers the next step, the viewport zooms to that scale and clips the picture at the panel edges. The coverage percentage counts the visible picture area. Actual games may place important content in the cropped area.

Scaling and the crop experiment travel with you across handhelds, systems, and views in the same tab. Returning through the navigation restores the last comparison. Opening a specific table entry takes you to its handheld, source mode, and mapping scale. Selecting a different system keeps the current handheld and opens its default source mode. On a first visit, a system inherits the current playback layout if it supports it. When you return, the Explorer recalls the layout you chose for that system in this tab.

## Independent LCDs

### Optional screen layouts

My Handhelds offers two independent collection preferences. With **Allow dual-screen games on single-screen handhelds**, it compares a vertical stack and a side-by-side layout on one continuous panel. The pictures touch edges. **Equal scale** gives both the same multiplier. Aspect coverage counts their combined visible area, including the narrower lower picture on a 3DS. Integer fit requires a whole multiplier of at least 1× for each picture. For example, two DS pictures use 90% of a MagicX Zero 40 when stacked and 66.7% of an Odin 3 side by side. DS and DSi cores offer both arrangements. Game & Watch uses MAME’s independently addressable playfields. A different arrangement can require a custom artwork layout. The Wii U retains its collection rule requiring a separate TV and GamePad. [DeSmuME layouts](https://docs.libretro.com/library/desmume/) · [MAME artwork layouts](https://docs.mamedev.org/techspecs/layout_files.html)

For DS, DSi and 3DS, **Maximize upper screen** and **Maximize lower screen** reserve native 1× space for the other picture, enlarge the selected picture as far as the panel allows, then grow the other picture into the remaining space. The upper picture stays above in a stack and on the left when tiled. For example, on a 1920 × 1080 Odin 3 or Retroid Pocket 6, a DS tiled with its upper screen maximized uses 1440 × 1080 and 480 × 360 in aspect fit (83.3% combined). Integer fit uses 1280 × 960 and 512 × 384 (5× and 2×, 68.7%). If both pictures cannot fit at 1×, aspect fit can scale them down equally. Integer fit requires at least 1× for both. DeSmuME and Citra offer larger-screen layouts with their own sizing and input options. [DeSmuME layout options](https://docs.libretro.com/library/desmume/#core-options) · [Citra layout and pointer options](https://docs.libretro.com/library/citra/#core-options)

On each handheld, the mapper compares eligible stacked and tiled layouts by the area of the favored picture first. Among eligible fallback handhelds, the display comparison prefers a layout that honors the requested emphasis. Equal scale can still qualify when the requested sizes exceed the panel or miss the aspect-fit threshold. Controls first evaluates the controller before that preference. In Display Explorer, choose a playback layout and adjust **Screen balance** to try a different split in the current tab. The midpoint gives both pictures the same scale. Aspect fit changes continuously, with notches wherever both pictures reach whole-number scales. Integer fit snaps to the available pairs. For a DS tiled on a 1920 × 1080 panel, these are 5×/2×, 4×/3×, 3×/3×, 3×/4× and 2×/5×. A single feasible pair fixes the slider at that result. **Use mapping setting** restores the saved preference. Each picture keeps its original aspect and the lower picture retains stylus input in either position. The core’s pointer settings determine how taps reach it.

With **Allow single-screen games on dual-screen handhelds**, the mapper compares each documented panel separately. The chosen panel alone supplies the area for the coverage calculation. An exact tie uses the upper panel on stacked handhelds.

Both options start off. Once enabled, qualifying layouts compete on the same display and control criteria. When comparing two game screens on one panel with two separate panels, the shared panel’s combined coverage applies to both pictures. The mapper compares the lesser coverage first, then the greater, then picture detail. The original physical layout breaks ties before performance and collection order. A manual primary can come from any eligible layout.

The default **Overlap in primary aspect group** follows the aspect ratios of the panels in use. **All qualifying handhelds** allows overlap across groups. A 4:3 display can overlap with a 4:3 panel on a dual-screen handheld playing a single-screen game. A pair of independent panels remains a separate group from a single panel showing both pictures. Display Explorer opens the selected playback layout from the table.

### Game & Watch

My Handhelds treats Nintendo Game & Watch as one system with six layout presets. The ratios describe the visible LCD playfield. A simulator may also show the illustrated case around that playfield. Models in the same layout can have slightly different proportions. [MAME Game & Watch driver](https://github.com/mamedev/mame/blob/mame0289/src/mame/handheld/hh_sm510.cpp) · [Libretro GW display geometry](https://docs.libretro.com/library/gw/#geometry-and-timing)

| Layout | Reference picture | Physical panels for placement |
|---|---|---|
| Landscape | 3:2 | One |
| Widescreen | 16:9 | One |
| Ultra-wide | 32:9 | One |
| Portrait | 9:16 | One |
| Dual, stacked | Two 3:2 pictures | Upper and lower |
| Dual, side by side | Two 3:2 pictures | Left and right |

By default each dual layout requires two panels in the original arrangement. In aspect-fit mode both panels must meet the selected coverage threshold. For example, two 3:2 playfields on an RG DS each use about 89% of a 4:3 panel. A side-by-side game needs left and right panels even though the RG DS has the right panel count. The original LCDs use individually shaped segments, so the presets provide an aspect fit and leave integer scaling undefined. [MAME display definitions](https://github.com/mamedev/mame/blob/mame0289/src/mame/handheld/hh_sm510.cpp)

### Nintendo DS and 3DS

DS and DSi have two 256 × 192 source pictures. In the standard 2D layout the 3DS uses a 400 × 240 upper picture and a 320 × 240 lower touch picture. Its stereoscopic upper panel allocates 400 columns to each eye. [Nintendo 3DS specifications](https://www.nintendo.co.jp/hardware/3dsseries/specs/index.html)

The model maps upper to upper and lower to lower. It reports proportional fit and the largest exact integer scale independently for each picture. Display Explorer can preview single-screen software on the default upper panel. By default My Handhelds reserves dedicated dual-screen devices for two-screen placements. The RG DS has a 640 × 480 panel in each position. DS gets a 2× integer fit or a 2.5× proportional fit on both. For 3DS, the upper picture fits at 640 × 384 with 48-pixel bars above and below, or at 1× integer. The lower picture fills its panel at 2× integer. [RG DS specifications](https://win.anbernic.com/product/637.html)

Each required panel must qualify independently. Compare the lower of the two coverage percentages first, then the higher. Equal coverage is resolved by comparing integer multipliers or rendered pixel counts in the same order, smallest first. Missing panel dimensions leave the pairing unassigned. Each panel diagram illustrates pixel coverage within that panel. Physical diagonals and hinge gaps are outside this calculation. These calculations assume a borderless viewport. A working emulator and independent output routing still need verification. Lower-screen touch and virtual stylus support are reported separately for games that use them.
