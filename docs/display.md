# Display fidelity

Choose the intended presentation of the game. A circle drawn to look round on the original monitor should look round on the handheld. A known calibration pattern has stronger evidential value than assuming every moon or logo was drawn as a circle. Give a documented title-specific choice precedence over a platform default.

## What to record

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

The NTSC NES timing example uses 256 × 240 active samples and 8:7 PAR. Its active-image DAR is 128:105. Including horizontal border to form a 280 × 240 reference frame produces 4:3 at that same PAR. Overscan on a specific television can hide more. Keep the active image and reference frame separate when drawing the preview. [NESdev timing derivation and measurements](https://www.nesdev.org/w/index.php?title=Overscan&oldid=22760)

For a 256 × 224 mode using 8:7 PAR, raw grid aspect is 8:7 and corrected active aspect is 64:49. Neither value alone describes a full CRT. A SNES candidate therefore gets no automatic advantage from the Pocket Classic's near-8:7 screen. Likewise, DOS 320 × 200 artwork intended for a 4:3 monitor should be evaluated at its intended geometry. Raw pixels, forced full-frame 4:3 and widescreen hacks are alternate presentations with explicit labels.

## Scaling calculations for the future preview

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

For a TV mode, fit the transmitted frame to the target panel first. A game can fill that frame, place a 4:3 picture inside a 16:9 frame with side bars, or place a widescreen picture inside a 4:3 frame with top and bottom bars. The picture selector illustrates these scenarios. It defaults to unknown. A game-specific finding must identify the render grid, intended picture aspect and in-signal crop before a game-pixel scale or a placement based on that crop can be inferred. Cropping bars in an emulator is a different presentation.
