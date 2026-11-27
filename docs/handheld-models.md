# Local handheld model catalog

The November 26, 2026 snapshot contains 283 selectable profiles from 282 distinct RetroCatalog listings. Its About page credits the community Handhelds spreadsheet, manufacturers, reviewers and personal testing. Agreement between RetroCatalog and that sheet can reflect their shared source. Each saved profile carries the RetroCatalog identifier, hardware fields, output sizes, controls and available editorial performance scores. The existing inventory IDs preserve the owner's exact devices, installed software and prior evidence. [RetroCatalog listing](https://retrocatalog.com/retro-handhelds) · [Source credits](https://retrocatalog.com/articles/about) · [Handhelds spreadsheet](https://docs.google.com/spreadsheets/d/1irg60f9qsZOkhp0cwOU7Cy4rJQeyusEUzTNQzhoTYTU/edit?gid=0)

The Pocket Classic listing covers two layouts. The four-button and six-button profiles share a 1240 × 1080 display, a Snapdragon G1 Gen 2 and the family's published performance scores. Each has its own collection ID and face-button count. Existing selections of `pocket-classic` refer to the owner's six-button edition. The four-button edition uses `pocket-classic-4`. [Retroid specifications](https://www.goretroid.com/products/retroid-pocket-classic) · [Hands-on layout comparison](https://www.androidauthority.com/retroid-pocket-classic-review-3557622/)

A unique normalized model name and compatible manufacturer identify a spreadsheet match. The 242 matched profiles link to their original row and retain its display resolution and control descriptions. The other 40 retain the RetroCatalog evidence. This import uses RetroCatalog to establish membership. Spreadsheet-only entries, broadly named families and ambiguous editions need their own identity review before expansion.

The importer keeps differently sized upper and lower panels separate. A sheet entry explicitly identifying the same resolution twice can resolve the lower panel. Alternative resolutions separated by “or” stay on the profile until a hardware edition is identified. Nintendo stereoscopic handhelds use the effective upper picture width in 2D comparisons. The original slab Nintendo 2DS has two viewing areas on one LCD. Its profile retains both viewport sizes and records one physical screen for the current hardware gate. Source release dates and upcoming devices are supplied as listed.

The build generates a local search index plus a comparison asset for each model outside the initial collection. The browser reads only the added devices' assets. Both pages work from disk. Shared geometry and eligibility functions produce the same facts used by the existing overview. The importer retains up to 18 named system scores and the broad Modern score. Added and built-in handhelds use the same ranking rules. A reviewed comfortable tier takes precedence. For other models the highest fully scored workload below the advanced tiers supplies a rough range. Upcoming models retain their published grades and carry a pre-release label on performance estimates. Known-model reviews have priority. A listed OS is not evidence of an installed emulator.

## Refreshing the snapshot

Download the public listing and the first sheet tab as CSV. Run the importer with both files, review the model IDs, variant changes and sheet matches, then rebuild. The output stores the observation date and both source digests.

```sh
curl -fsSL https://retrocatalog.com/retro-handhelds -o /tmp/retrocatalog.html
curl -fsSL 'https://docs.google.com/spreadsheets/d/1irg60f9qsZOkhp0cwOU7Cy4rJQeyusEUzTNQzhoTYTU/gviz/tq?tqx=out:csv&gid=0&headers=0' -o /tmp/handhelds.csv
python3 -m tools.handheld_models /tmp/retrocatalog.html /tmp/handhelds.csv
make build
```
