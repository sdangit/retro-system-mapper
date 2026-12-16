"use strict";

const DEFAULT_MINIMUM_COVERAGE = 60;

const layoutLabels = {
  stacked: "stacked",
  side_by_side: "side by side",
  upper: "upper panel",
  lower: "lower panel",
  left: "left panel",
  right: "right panel",
};

const pickKey = (key, mode) => JSON.stringify([key, mode.name]);

function mappingStorageKey() {
  return MapperState.keys.mapping;
}

function readMappingSettings(rows) {
  const directory = location.pathname.replace(/[^/]*$/, "");
  const defaults = {
    priority: "display",
    scaling: "aspect",
    allowDifferent: true,
    minimum: DEFAULT_MINIMUM_COVERAGE,
    placement: "overlap",
    picks: {},
    combineScreens: false,
    screenEmphasis: "equal",
    useOnePanel: false,
  };
  try {
    const previous = (prefix) =>
      [directory + "index.html", directory]
        .map((path) => localStorage.getItem("retro-system-mapper:" + prefix + ":" + path))
        .find(Boolean);
    const saved = JSON.parse(previous("criteria:v2") || "{}");
    if (!saved.picks) {
      const old = JSON.parse(previous("criteria:v1") || previous("placement:v1") || "{}");
      saved.priority =
        old.priority?.find((p) => ["controller", "display"].includes(p)) === "controller"
          ? "controls"
          : "display";
      saved.scaling = old.scaling || defaults.scaling;
      saved.placement = old.placement || defaults.placement;
      saved.picks = {};
      for (const [key, id] of Object.entries(old.picks || {})) {
        const modes = rows[key]?.display_modes;
        if (modes?.length)
          saved.picks[pickKey(key, modes.find((m) => m.name === old.modeOverrides?.[key]) || modes[0])] = id;
      }
    }
    for (const [key, row] of Object.entries(rows)) {
      const oldKey = pickKey(key, { name: "" });
      const current = pickKey(key, row.display_modes[0]);
      if (oldKey !== current && saved.picks[oldKey]) {
        saved.picks[current] ??= saved.picks[oldKey];
        delete saved.picks[oldKey];
      }
    }
    return { ...defaults, ...saved };
  } catch {
    return defaults;
  }
}

function compareFit(a, b) {
  for (let i = 0; i < a.length; i++) {
    if (a[i] !== b[i]) return a[i] - b[i];
  }
  return 0;
}

const emphasisLabels = {
  equal: "Equal scale",
  upper: "Maximize upper screen",
  lower: "Maximize lower screen",
};

function geometryIssue(s, settings) {
  const different = s.source !== s.target;
  if (different && !settings.allowDifferent)
    return { mismatch: true, issue: "Requires " + s.source + " · target is " + s.target + "." };
  const minimum = settings.minimum ?? DEFAULT_MINIMUM_COVERAGE;
  if (different && s.aspect_coverage < minimum)
    return {
      issue:
        s.label +
        " has " +
        Number(s.aspect_coverage.toFixed(1)) +
        "% aspect-fit coverage. Minimum is " +
        minimum +
        "%.",
    };
  if (settings.scaling === "integer") {
    if (s.scale == null) return { issue: s.label + " · source resolution unknown." };
    if (!s.scale) return { issue: s.label + " · minimum aspect-correct 1× fit exceeds panel dimensions." };
  }
  return null;
}

function selectedEmphasis(measure, settings) {
  const requested = settings.screenEmphasis;
  const preferred = measure?.emphases?.[requested];
  if (!preferred) return "equal";
  const sameScale =
    settings.scaling === "integer"
      ? preferred.scales[0] === preferred.scales[1]
      : preferred.equal_aspect_scale;
  if (sameScale) return "equal";
  return geometryIssue(preferred, settings) && !geometryIssue(measure, settings) ? "equal" : requested;
}

// Assess a system mode on one target before comparing it with the collection.
function assessFit(row, mode, facts, settings) {
  if (row.per_title_layout) return { issue: "Screen layout varies by model." };
  if (facts.limit) return { issue: facts.limit };
  const screens = mode.measures.map((i) => facts.display[i]);
  if (!screens.length || screens.some((s) => !s))
    return { issue: "Source or target display geometry unknown." };
  const integer = settings.scaling === "integer";
  if (integer && mode.layout)
    return { issue: "Segmented LCDs have no native pixel grid for integer scaling." };
  const incompatible = screens.find((s) => s.issue);
  if (incompatible) return { issue: incompatible.issue };
  const coverage = [],
    detail = [],
    notes = [];
  for (const s of screens) {
    const different = s.source !== s.target;
    const issue = geometryIssue(s, settings);
    if (issue) return issue;
    const aspectFit = Number(s.aspect_coverage.toFixed(1)) + "%";
    const percent = integer ? s.integer_coverage : s.aspect_coverage;
    const used = Number(percent.toFixed(1)) + "%";
    coverage.push(percent);
    detail.push(integer ? s.scale : s.pixels);
    const scalingNote = integer
      ? used +
        " coverage at " +
        (s.scales ? s.scales.join("× / ") : s.scale) +
        (s.whole_lines ? "× whole scanlines" : "× integer scale") +
        (s.output_setting ? " using " + s.output_setting : "")
      : s.pixels.toLocaleString("en-US") + " active pixels";
    notes.push(
      s.label +
        " · " +
        (different || !integer ? aspectFit + " aspect-fit coverage · " : "") +
        scalingNote +
        ".",
    );
  }
  const [controller, controlNote] = facts.controller;
  if (controller === 1 || (controller == null && !row.controller_per_title)) return { issue: controlNote };
  notes.push(controlNote);
  // Compare the least well-served physical panel first, then the remaining panels.
  const ascending = (a, b) => a - b;
  const display = [...coverage.sort(ascending), ...detail.sort(ascending)];
  if (integer) display.unshift(screens.some((s) => s.output_setting) ? 0 : 1);
  const controls = controller ?? 0;
  return {
    reason: notes.join(" "),
    group: screens.map((s) => s.target).join("/"),
    fit: settings.priority === "controls" ? [controls, ...display] : [...display, controls],
  };
}

function rankPlacements(row, modeIndex = 0, settings = {}, preference = "") {
  const mode = row.display_modes[modeIndex];
  const eligible = [],
    reasons = {},
    states = {};
  let ratioMismatches = 0;
  const layouts = {};
  const emphases = {};
  for (const [id, facts] of Object.entries(row.devices)) {
    const alternatives = facts.fallbacks?.[modeIndex];
    const candidates = Object.entries(alternatives || {}).filter(([name]) =>
      ["stacked", "side_by_side"].includes(name) ? settings.combineScreens : settings.useOnePanel,
    );
    if (facts.fallback_only && !candidates.length) continue;
    let result = assessFit(row, mode, facts, settings);
    if (candidates.length) {
      const fits = candidates.map(([name, measure]) => {
        const emphasis = selectedEmphasis(measure, settings);
        const preferred = measure.emphases && settings.screenEmphasis && settings.screenEmphasis !== "equal";
        const label = preferred ? layoutLabels[name] + " · " + emphasisLabels[emphasis] : layoutLabels[name];
        const selected = measure.emphases?.[emphasis] || measure;
        const parts = settings.scaling === "integer" ? selected.integer_parts : selected.aspect_parts;
        const favoredPixels = preferred && parts ? parts[settings.screenEmphasis === "upper" ? 0 : 1] : 0;
        const fit = assessFit(
          row,
          { ...mode, measures: [0] },
          {
            ...facts,
            limit: facts.fallback_limit,
            display: [{ ...selected, label }],
          },
          settings,
        );
        if (preferred && !fit.issue) {
          fit.fit.splice(settings.priority === "controls" ? 1 : 0, 0, Number(emphasis !== "equal"));
          if (emphasis === "equal") fit.reason += " Equal scale meets the settings for this layout.";
        }
        return { ...fit, layout: name, emphasis: measure.emphases ? emphasis : null, favoredPixels };
      });
      const passing = fits
        .filter((f) => !f.issue)
        .sort((a, b) => b.favoredPixels - a.favoredPixels || compareFit(b.fit, a.fit));
      result = passing[0] || {
        issue: [...new Set(fits.map((f) => f.issue))].join(" "),
        mismatch: fits.every((f) => f.mismatch),
      };
      if (passing.length) {
        layouts[id] = result.layout;
        if (result.emphasis) emphases[id] = result.emphasis;
      }
    }
    reasons[id] = result.issue || result.reason;
    if (result.mismatch) ratioMismatches++;
    if (!result.issue) eligible.push({ id, facts, ...result });
  }
  if (!eligible.length) {
    const pairedCandidates =
      mode.shape === "Dual screen" ? Object.keys(row.devices).filter((id) => !row.devices[id].limit) : [];
    const issues = [
      ...new Set(
        pairedCandidates.length ? pairedCandidates.map((id) => reasons[id]) : Object.values(reasons),
      ),
    ];
    let outside = issues.length === 1 ? issues[0] : "No qualifying target for this mode.";
    if (ratioMismatches && ratioMismatches === Object.keys(reasons).length && mode.shape !== "Dual screen") {
      outside = "No " + mode.shape + " display in the selected collection.";
    }
    return { first: "", available: [], leaders: [], states, reasons, outside };
  }
  const original = eligible.filter((p) => !p.layout);
  let peers = original.length ? original : eligible;
  for (let i = 0; i < peers[0].fit.length && peers.length > 1; i++) {
    const best = Math.max(...peers.map((p) => p.fit[i]));
    peers = peers.filter((p) => p.fit[i] === best);
  }
  // Performance comparisons are local to targets with the same panel shape(s).
  const groups = new Map();
  for (const p of peers) {
    if (!groups.has(p.group)) groups.set(p.group, []);
    groups.get(p.group).push(p);
  }
  const leaders = new Set();
  for (const group of groups.values()) {
    let winners = group;
    if (group.length > 1) {
      const direct = group.every((p) => Number.isFinite(p.facts.catalog_score));
      const band = group[0].facts.proxy?.anchor;
      const comparable =
        direct ||
        (band && group.every((p) => p.facts.proxy?.anchor === band && Number.isFinite(p.facts.proxy.score)));
      if (comparable) {
        const score = (p) => (direct ? p.facts.catalog_score : p.facts.proxy.score);
        const best = Math.max(...group.map(score));
        winners = group.filter((p) => score(p) === best);
        for (const p of group)
          reasons[p.id] +=
            " RetroCatalog " +
            (direct ? row.name : band + " band") +
            " estimate · " +
            score(p) +
            "/100" +
            (p.facts.catalog_upcoming ? " (pre-release)" : "") +
            ".";
      }
    }
    for (const p of winners) {
      leaders.add(p.id);
      if (winners.length < group.length)
        reasons[p.id] += " Higher performance estimate among equal display and control fits.";
    }
  }
  const automatic = peers.find((p) => leaders.has(p.id));
  const manual = eligible.find((p) => p.id === preference);
  const primary = manual || automatic;
  const first = primary.id;
  if (manual) reasons[first] += " Chosen by you.";
  else if (leaders.size > 1) reasons[first] += " Collection order decided the remaining tie.";
  for (const p of eligible) {
    if (Boolean(p.layout) !== Boolean(primary.layout)) {
      reasons[p.id] += p.layout
        ? " Available as a screen-layout fallback."
        : " Uses the original physical screen arrangement.";
    } else if (p.group === primary.group) states[p.id] = p.id === first ? "primary" : "secondary";
    else
      reasons[p.id] +=
        " Eligible for a manual primary pick. Automatic overlap is limited to the primary’s " +
        primary.group +
        " group.";
  }
  return {
    first,
    automatic: automatic.id,
    available: eligible.map((p) => p.id),
    leaders: [...leaders],
    states,
    reasons,
    layouts,
    emphases,
    outside: "",
  };
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { rankPlacements };
  if (require.main === module) {
    const rows = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
    const settings = { allowDifferent: process.argv.includes("--allow-different") };
    const ranked = Object.fromEntries(
      Object.entries(rows).map(([id, row]) => [
        id,
        row.display_modes.map((_, i) => rankPlacements(row, i, settings)),
      ]),
    );
    process.stdout.write(JSON.stringify(ranked));
  }
}
