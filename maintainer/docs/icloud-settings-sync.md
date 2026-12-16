# Proposed iCloud settings sync

**Deferred until Apple Developer account renewal.** The mapper currently saves settings in the browser and offers a portable JSON backup. The proposed feature would let someone opt in on their Mac and iPad and use one collection on both. [Current backup and restore](../../docs/my-handhelds.md#backup-and-restore)

## Authentication and hosting

GitHub Pages can continue serving the static site. CloudKit JS can present Apple's sign-in and sign-out controls and detect an active CloudKit session. A signed-in user would read and write their own private database. The mapper would handle expired sessions and account changes. Apple documents an existing CloudKit-enabled app, a container, a schema, and web access as prerequisites. After renewal, verify provisioning and restrict the browser API token to the Pages origin. [CloudKit JS setup](https://developer.apple.com/documentation/cloudkitjs) · [Apple-managed sign-in](https://developer.apple.com/documentation/cloudkitjs/cloudkit.container/setupauth) · [Web token and allowed origins](https://developer.apple.com/documentation/cloudkit/obtaining-an-api-token-for-an-icloud-container)

## Settings to carry between devices

| Destination | Settings |
| --- | --- |
| Private iCloud record and local copy | Collection IDs, handheld order and grouping, mapping preferences, manual primary picks per system and mode, and applied system exclusions. Each device recalculates placements. |
| Browser profile | Appearance preference, so the Mac and iPad can follow their own system appearance or overrides. |
| Current tab | Unapplied system exclusions, searches, filters, collapsed groups, selected views, and Display Explorer comparisons and crop settings. |

Use one versioned settings record per user per channel. Stable and beta share a web origin, so give them distinct record names. JSON export and restore remains the manual transfer path between channels and includes the broader set of tab preferences. Reuse its portable IDs and validation for the synced fields. [Storage keys](../../web/settings-state.js) · [Backup format and restore](../../web/settings-backup.js)

## Connecting and editing

On first connection, fetch the private record. Seed a missing record from this device, or load an existing one onto a fresh browser. If both copies contain different custom settings, show the differences and let the user choose. An intentionally empty collection counts as a saved choice.

Save edits locally immediately. While offline, show **Saved on this device · Waiting for iCloud**. Keep the last synchronized settings and CloudKit change tag with the pending edits, scoped to the signed-in account and channel. On reconnect, send a local-only change or adopt a cloud-only change. On sign-out or session expiry, pause uploads. Resume pending uploads only for the matching account and channel. [CloudKit change tags](https://developer.apple.com/documentation/cloudkit/ckrecord/recordchangetag) · [CloudKit JS errors](https://developer.apple.com/documentation/cloudkitjs/errors/)

When both copies changed and differ, show **Local edit** and **iCloud save** with dates and times in the user's time zone. Summarize what changed, for example “This device added MagicX Zero 40. iCloud changed handheld order.” Use the change tag to detect conflicting writes. Device clocks are only a display aid.

- **Keep this device’s settings** writes the local copy against the reviewed cloud revision. If that revision changes again, refresh the comparison.
- **Use iCloud settings** replaces the local synced fields with the reviewed cloud copy.
- **Decide later** retains local edits and pauses uploads until the user resolves the conflict.

Defer automatic merging. Removing a handheld on one device while reordering it on another requires an explicit choice.

## Feasibility test after renewal

1. Provision the development container and enable browser authentication for the hosted beta.
2. On the Mac, sign in through the beta in Safari and write a disposable private test record. On the iPad, sign in to the same account and read it. Test sign-out and local use.
3. Using test settings, edit the Mac copy offline. First reconnect with the cloud copy unchanged and verify that the pending edit uploads. Repeat after editing the iPad copy and verify that both timestamps and choices appear. Confirm that a different account or channel cannot receive that pending write.
4. Once the hosted test passes, implement the opt-in sync flow with the existing collections and mapping logic. Keep JSON backup available for recovery and offline use.
