# Discovery mapping pass

The discovery report covers each named item in the [original backlog](../../data/discovery-backlog.md), each Batocera definition without a reviewed target in the committed crosswalk, and each pending or ambiguous ES-DE key in all seven committed OS profiles. The current inputs contribute 473 discussion items, 126 Batocera definitions and 105 ES-DE profile/key observations. Explicit source-equivalence decisions give 572 review records. Several records can refer to the same canonical ID or a partly overlapping family. These counts describe review coverage.

Every record keeps its source label and position, exact or related canonical IDs, and a preliminary disposition. Exact identity links lead to the catalog's full device assessment. For an original system outside the catalog, a proposed test destination follows the owner's controls and display preferences. A keyboard-equipped computer is a first test for a typing-heavy machine. An arcade board generally requires a specific cabinet's physical screens, rotation and controls before a device can be proposed. Per-title display rules continue to apply to a family, and ambiguity between DS and DSi retains their shared two-screen exclusion. No discovery proposal establishes installed compatibility or deployability.

The [review annotations](../../data/discovery-review.json) contain selected cross-source equivalences, narrower or related identities, and MAME examples. Model aliases stay together when they describe a shared identity. Distinct model numbers and shorthand sequences get separate records. An original board family, engine, storefront, emulator folder and individual game keep their respective scopes. A generic ES-DE family folder may stay unresolved even when a similarly named Batocera definition maps to a particular model.

A separate [MAME metadata projection](../../data/imports/discovery-machines.json) checks 65 reviewed shortnames using the local 0.289 build. It records the generating command, build, raw XML SHA-256, MAME description, manufacturer, display declarations, controls and driver status. A family can have a representative machine. Its driver rating belongs to that machine/build. A preliminary driver withdraws a provisional device test when it is the only concrete route assessed; check another usable route first. A good MAME driver alone cannot establish performance on the owner's handheld.

From the repository root, print the offline report or independently reproduce its machine projection with the same MAME build.

```sh
python3 -m maintainer.discovery_audit
python3 -m maintainer.discovery_audit --machine-evidence
```
