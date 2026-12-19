const assert = require("node:assert/strict");
const fs = require("node:fs");
const test = require("node:test");
const vm = require("node:vm");

const context = vm.createContext({});
for (const file of ["placement-ranking", "placement-diagnostics"])
  vm.runInContext(fs.readFileSync("web/" + file + ".js", "utf8"), context);
const { diagnosePlacement, rankPlacements } = context;

function example() {
  return {
    display_modes: [{ measures: [0], shape: "3:4" }],
    devices: {
      pad: {
        controller: [3, "Complete"],
        display: [
          { label: "Panel", source: "3:4", target: "4:3", aspect_coverage: 56.25, pixels: 43200, scale: 0 },
        ],
      },
    },
  };
}
const settings = { minimum: 60, scaling: "aspect", allowDifferent: true };

test("independent display and control failures suppress ineffective suggestions", () => {
  const row = example();
  row.devices.pad.controller = [1, "Missing buttons"];
  const result = diagnosePlacement(row, 0, ["pad"], { ...settings, scaling: "integer" });
  assert.deepEqual(
    Array.from(result.comparisons[0].best.issues, (issue) => issue.kind),
    ["coverage", "integer", "controls"],
  );
  assert.equal(result.suggestions.length, 0);
  assert.equal(result.kind, "multiple");
});

test("a verified suggestion accounts for manual primaries and the limiting screen", () => {
  const row = example();
  row.display_modes[0].measures.push(1);
  row.devices.pad.display.push({ ...row.devices.pad.display[0], aspect_coverage: 49.9 });
  row.devices.second = structuredClone(row.devices.pad);
  const result = diagnosePlacement(row, 0, ["pad", "second"], settings, "second");
  assert.match(result.summary, /49.9%/);
  assert.equal(result.suggestions[0].value, 49);
  assert.equal(result.suggestions[0].first, "second");
  assert.equal(rankPlacements(row, 0, settings).first, "");
});

test("isolated ratio and integer failures point to their respective settings", () => {
  const row = example();
  for (const [options, expected] of [
    [{ allowDifferent: false }, "allowDifferent"],
    [{ scaling: "integer" }, "scaling"],
  ]) {
    const result = diagnosePlacement(row, 0, ["pad"], { ...settings, minimum: 50, ...options });
    assert.equal(result.suggestions.length, 1);
    assert.equal(result.suggestions[0].option, expected);
  }
  row.devices = {};
  assert.equal(diagnosePlacement(row, 0, [], settings).kind, "empty");
});

test("analog travel wins equal bindings while display priority respects coverage", () => {
  const row = example();
  row.devices.pad.controller = [2, "Bumper binding"];
  row.devices.pad.digital_trigger_binding = true;
  row.devices.analog = structuredClone(row.devices.pad);
  delete row.devices.analog.digital_trigger_binding;
  const options = { ...settings, minimum: 50, priority: "controls" };
  assert.equal(rankPlacements(row, 0, options).first, "analog");
  row.devices.pad.display[0].aspect_coverage = 75;
  assert.equal(rankPlacements(row, 0, options).first, "analog");
  assert.equal(rankPlacements(row, 0, { ...options, priority: "display" }).first, "pad");
});

test("mixed control failures identify missing and unverified inputs separately", () => {
  const row = example();
  row.devices.pad.controller = [1, "Missing stick"];
  row.devices.pad.missing_controls = ["sticks (1 of 2)"];
  row.devices.second = structuredClone(row.devices.pad);
  delete row.devices.second.missing_controls;
  row.devices.second.controller = [null, "Unknown motion"];
  row.devices.second.unverified_controls = ["motion input"];
  const result = diagnosePlacement(row, 0, ["pad", "second"], { ...settings, minimum: 50 });
  assert.equal(result.group, "Different blockers by handheld");
  assert.deepEqual([...result.breakdown.keys()], ["Missing sticks (1 of 2)", "Unverified motion input"]);
});

test("native arrangement only breaks ties and enabled panels share overlap", () => {
  const row = example();
  const single = row.devices.pad;
  const screen = single.display[0];
  const upper = { ...screen };
  const dual = { controller: [3, "Complete"], fallback_only: true, display: [], fallbacks: [{ upper }] };
  row.devices = { dual, single };
  const options = { ...settings, allowDifferent: true, minimum: 50, useOnePanel: true, priority: "controls" };
  const tie = rankPlacements(row, 0, options);
  assert.equal(tie.first, "single");
  assert.equal(tie.states.dual, "secondary");
  assert.match(tie.reasons.single, /Original screen arrangement/);
  upper.pixels++;
  assert.equal(rankPlacements(row, 0, options).first, "dual");
  dual.controller = [2, "Alternative binding"];
  assert.equal(rankPlacements(row, 0, options).first, "single");
  assert.equal(rankPlacements(row, 0, { ...options, priority: "display" }).first, "dual");
  assert.equal(rankPlacements(row, 0, options, "dual").first, "dual");
  assert.equal(rankPlacements(row, 0, { ...options, useOnePanel: false }, "dual").first, "single");
});

test("composed and independent screens compare coverage and picture detail in either order", () => {
  const screen = {
    source: "4:3",
    target: "4:3",
    label: "Panel",
    aspect_coverage: 100,
    integer_coverage: 100,
    scale: 2,
    pixels: 200,
  };
  const native = { controller: [3, "Complete"], display: [screen, screen] };
  const stacked = {
    ...screen,
    source: "2:3",
    target: "2:3",
    pixels: 400,
    aspect_parts: [200, 200],
    scales: [2, 2],
  };
  const combined = {
    controller: [3, "Complete"],
    fallback_only: true,
    display: [],
    fallbacks: [{ stacked }],
  };
  for (const devices of [
    { native, combined },
    { combined, native },
  ]) {
    const row = { display_modes: [{ measures: [0, 1], shape: "Dual screen" }], devices };
    for (const scaling of ["aspect", "integer"]) {
      const options = { combineScreens: true, scaling };
      assert.equal(rankPlacements(row, 0, options).first, "native");
      stacked.aspect_parts = [300, 300];
      stacked.scales = [3, 3];
      assert.equal(rankPlacements(row, 0, options).first, "combined");
      assert.equal(rankPlacements(row, 0, { ...options, combineScreens: false }).first, "native");
      stacked.aspect_parts = [200, 200];
      stacked.scales = [2, 2];
    }
  }
});
