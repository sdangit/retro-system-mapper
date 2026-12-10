"use strict";
// Exercise the same embedded and lazy-loaded records the offline overview reads.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { rankPlacements } = require("../web/placement-ranking.js");
const dist = process.argv[2];
const page = fs.readFileSync(path.join(dist, "index.html"), "utf8");
const db = JSON.parse(page.match(/<script id="criteria-data" type="application\/json">(.*?)<\/script>/s)[1]);
const scores = JSON.parse(fs.readFileSync(path.join(__dirname, "../data/handheld-models.json"))).models;
const crosswalk = JSON.parse(fs.readFileSync(0, "utf8"));
const dataDir = path.join(__dirname, "../data");
const originals = new Map(
  JSON.parse(fs.readFileSync(path.join(dataDir, "catalog.json"))).map((r) => [r.id, r]),
);
const inventory = new Map(
  JSON.parse(fs.readFileSync(path.join(dataDir, "devices.json"))).map((d) => [d.id, d]),
);
let grades = 0,
  comparisons = 0;

for (const model of scores) {
  let profile = db.performance.devices[model.id];
  if (!Object.hasOwn(db.devices, model.id)) {
    const asset = fs.readFileSync(path.join(dist, "models", model.id + ".js"), "utf8").trim();
    const data = JSON.parse(asset.slice(asset.indexOf("]=") + 2, -1));
    profile = data.performance;
    for (const [key, fact] of Object.entries(data.facts)) db.rows[key].devices[model.id] = fact;
  }
  const dualOnly = inventory.get(model.id)?.dual_screen_only ?? model.physical_screens === 2;
  for (const [key, row] of Object.entries(db.rows)) {
    const inScope =
      !dualOnly ||
      originals.get(key).required_physical_screens === 2 ||
      row.display_modes.some((m) => m.layout === "stacked" || m.layout === "side_by_side");
    assert.equal(
      Boolean(row.devices[model.id] && !row.devices[model.id].fallback_only),
      inScope,
      model.id + " scope " + key,
    );
  }
  assert.ok(profile, model.id + " missing performance profile");
  assert.equal(profile.catalog_upcoming, model.upcoming);
  assert.equal(profile.anchor_scores.currentGen, model.performance_scores.currentGen);
  for (const [code, key] of Object.entries(crosswalk)) {
    const expected = model.performance_scores[code];
    const entry = profile.systems[key];
    assert.equal(entry?.catalog_score, expected, model.id + " profile " + key);
    if (expected !== undefined) {
      grades++;
      assert.ok(entry.sources.includes(profile.score_source));
    }
    const fact = db.rows[key].devices[model.id];
    if (fact) {
      assert.equal(fact.catalog_score, expected ?? null, model.id + " matrix " + key);
      assert.equal(fact.catalog_upcoming, model.upcoming);
    }
  }
}

// Adding other devices may move the primary but cannot change an individual fit.
for (const [key, row] of Object.entries(db.rows)) {
  for (const [i, mode] of row.display_modes.entries()) {
    for (const scaling of ["aspect", "integer"])
      for (const allowDifferent of [false, true]) {
        const options = { scaling, allowDifferent };
        const full = rankPlacements(row, i, options);
        assert.equal(Object.values(full.states).filter((v) => v === "primary").length, full.first ? 1 : 0);
        for (const [id, f] of Object.entries(row.devices)) {
          const screens = mode.measures.map((j) => f.display[j]);
          const eligible =
            !row.per_title_layout &&
            !f.limit &&
            f.controller[0] !== 1 &&
            (f.controller[0] !== null || row.controller_per_title) &&
            screens.every(
              (s) =>
                s &&
                !s.issue &&
                (scaling !== "integer" || s.scale >= 1) &&
                (s.target === s.source || (allowDifferent && s.aspect_coverage >= 60)),
            );
          const single = rankPlacements({ ...row, devices: { [id]: f } }, i, options);
          assert.equal(single.first, eligible ? id : "", [key, id, mode.name, scaling].join(" "));
          assert.equal(full.available.includes(id), eligible);
          const sharedGroup =
            eligible &&
            mode.measures.every((j) => f.display[j].target === row.devices[full.first].display[j].target);
          assert.equal(Boolean(full.states[id]), sharedGroup);
          comparisons++;
        }
      }
  }
}
console.log(
  scores.length + " models, " + grades + " named grades, " + comparisons + " independent fit checks.",
);
