"use strict";
// Exercise the same embedded and lazy-loaded records the offline overview reads.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {rankPlacements} = require("../web/placement-ranking.js");
const dist = process.argv[2];
const page = fs.readFileSync(path.join(dist, "index.html"), "utf8");
const db = JSON.parse(page.match(/<script id="criteria-data" type="application\/json">(.*?)<\/script>/s)[1]);
const scores = JSON.parse(fs.readFileSync(path.join(__dirname, "../data/handheld-models.json"))).models;
const crosswalk = JSON.parse(fs.readFileSync(0, "utf8"));
const dataDir = path.join(__dirname, "../data");
const originals = new Map(JSON.parse(fs.readFileSync(path.join(dataDir, "catalog.json"))).map(r => [r.id, r]));
const inventory = new Map(JSON.parse(fs.readFileSync(path.join(dataDir, "devices.json"))).map(d => [d.id, d]));
let grades = 0, combinations = 0, pairs = 0, displayPairs = 0;

for (const model of scores) {
  let profile = db.performance.devices[model.id];
  if (!Object.hasOwn(db.devices, model.id)) {
    const asset = fs.readFileSync(path.join(dist, "models", model.id + ".js"), "utf8").trim();
    const data = JSON.parse(asset.slice(asset.indexOf("]=") + 2, -1));
    profile = data.performance;
    for (const [key, fact] of Object.entries(data.facts)) db.rows[key].devices[model.id] = fact;
  }
  const dualOnly = inventory.get(model.id)?.dual_screen_only ?? (model.physical_screens === 2);
  for (const [key,row] of Object.entries(db.rows)) {
    const inScope = !dualOnly || originals.get(key).required_physical_screens === 2;
    assert.equal(Object.hasOwn(row.devices, model.id), inScope, model.id + " scope " + key);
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

const criteriaSets = [["display"], ["performance"], ["support"], ["display","performance"],
  ["display","support"], ["performance","support"], ["display","performance","support"]];
const comfort = {comfortable:3, mixed:2, poor:-1};
for (const [key, row] of Object.entries(db.rows)) {
  const models = Object.entries(row.devices);
  for (const [id, f] of models) {
    const one = {...row, devices:{[id]:f}};
    const perfEligible = f.rating ? comfort[f.rating] >= 2 : f.proxy ? f.proxy.score > 0 :
      row.demand.tier != null && row.demand.tier < 5 && f.tier != null && f.tier >= row.demand.tier;
    for (const criteria of criteriaSets) {
      const display = criteria.includes("display"), performance = criteria.includes("performance");
      const support = criteria.includes("support");
      const eligible = originals.get(key).screen_rule !== "per-title" && !f.limit && !f.input_pending && (!display || f.display.length > 0) &&
        (!performance || perfEligible) && (!support || f.support[0] > 0);
      for (const scaling of display ? ["aspect","integer"] : ["aspect"]) {
        const actual = rankPlacements(one, criteria, scaling);
        combinations++;
        assert.equal(actual.first, eligible ? id : "", [key, id, criteria, scaling].join(" "));
        assert.equal(Boolean(actual.outside), !eligible);
      }
    }
  }
  // A comparable higher grade must win a performance-only head-to-head when
  // both layouts qualify and firsthand evidence does not favor the other model.
  const eligible = models.filter(([,f]) => !f.limit && !f.input_pending && f.catalog_score > 0 && comfort[f.rating] >= 2);
  for (let i = 0; i < eligible.length; i++) for (const peer of eligible.slice(i + 1)) {
    const pair = [eligible[i], peer];
    const [[winner, a], [, b]] = [...pair].sort((x,y) => y[1].catalog_score - x[1].catalog_score);
    if (a.catalog_score === b.catalog_score || comfort[a.rating] < comfort[b.rating]) continue;
    const match = {...row, devices:Object.fromEntries(pair)};
    const actual = rankPlacements(match, ["performance"], "aspect");
    assert.equal(actual.first, winner, [key, ...pair.map(([id]) => id)].join(" "));
    pairs++;
    if (!a.display.length || a.display.length !== b.display.length) continue;
    for (const scaling of ["aspect","integer"]) {
      const coverage = f => f.display.map(([,aspect,integer]) => scaling === "integer" ? integer ?? aspect : aspect);
      let aFit = coverage(a), bFit = coverage(b);
      for (let i = 0; i < aFit.length; i++) {
        if (aFit[i] === 0 && bFit[i] === 0) {
          aFit[i] = a.display[i][1];
          bFit[i] = b.display[i][1];
        }
      }
      if (aFit.every((v,i) => v >= bFit[i])) {
        const fit = rankPlacements(match, ["display","performance"], scaling);
        assert.equal(fit.first, winner, [key, scaling, ...pair.map(([id]) => id)].join(" "));
        displayPairs++;
      }
    }
  }
}

const plus = "rc-anbernic-rg-ds-plus", dds = "rc-anbernic-rg-dds";
for (const [key, expected] of [["nintendo.ds",plus], ["nintendo.dsi",plus], ["nintendo.3ds",dds]]) {
  const row = db.rows[key];
  for (const ids of [[dds,plus],[plus,dds]]) for (const scaling of ["aspect","integer"]) {
    const pair = {...row, devices:Object.fromEntries(ids.map(id => [id, row.devices[id]]))};
    for (const criteria of [["display"], ["display","performance"], ["performance"]]) {
      const result = rankPlacements(pair, criteria, scaling);
      assert.equal(result.first, expected, [key, criteria, scaling].join(" "));
      assert.equal(result.states[expected], "primary");
      if (expected === dds && criteria.includes("performance")) {
        assert.match(result.reasons[dds], /100\/100/);
        assert.match(result.reasons[dds], /pre-release/i);
      }
    }
  }
}
console.log(scores.length + " models, " + Object.keys(db.rows).length + " systems, " + grades +
  " named grades, " + combinations + " individual placements, " + pairs + " scored head-to-heads, " + displayPairs + " comparable display/performance head-to-heads.");
