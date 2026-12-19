// This script runs only on My handhelds. Trial rankings never write to the saved mapping.
const placementReasons = {
  coverage: "Below minimum display coverage",
  ratio: "Different aspect ratios disabled",
  layout: "Incompatible screen layout",
  disabled: "Screen layout option disabled",
  integer: "Integer scaling unavailable",
  controls: "Missing required controls",
  unknown: "Insufficient information",
  multiple: "Multiple placement issues",
  empty: "No handhelds selected",
};

function placementPercent(value) {
  return Number(value.toFixed(2)) + "%";
}

function describeBlockers(best, facts, minimum) {
  const reasons = new Set();
  for (const { kind, issue, control } of best.issues) {
    if (control && issue === facts?.controller[1]) {
      if (facts.missing_controls) reasons.add("Missing " + facts.missing_controls.join(", "));
      if (facts.unverified_controls) reasons.add("Unverified " + facts.unverified_controls.join(", "));
      if (facts.missing_controls || facts.unverified_controls) continue;
    }
    if (kind === "coverage")
      reasons.add(placementPercent(best.coverage) + " coverage, below " + minimum + "%");
    else if (kind === "ratio") reasons.add("Aspect ratio mismatch");
    else if (kind === "integer") reasons.add("Integer scaling unavailable");
    else if (kind === "disabled") reasons.add("Screen layout option disabled");
    else reasons.add(issue.length <= 88 ? issue : placementReasons[kind]);
  }
  return [...reasons].join(" · ");
}

function diagnosePlacement(row, index, devices, settings, preference) {
  const mode = row.display_modes[index];
  const changes = new Map();
  function propose(option, value, kind, text) {
    changes.set(option, { option, value, kind, text });
  }
  function attempt(facts, layout, measure) {
    const target = layout ? fallbackFit(mode, facts, layout, measure, settings) : { mode, facts };
    const { screens, issues } = fitChecks(row, target.mode, target.facts, settings);
    const measured = screens.filter((s) => Number.isFinite(s?.aspect_coverage));
    const coverage = measured.length ? Math.min(...measured.map((s) => s.aspect_coverage)) : null;
    return { layout, screens: measured, coverage, issues };
  }
  const comparisons = devices.map((id) => {
    const facts = row.devices[id];
    const alternatives = Object.entries(facts?.fallbacks?.[index] || {});
    const enabled = alternatives.filter(([name]) => layoutEnabled(name, settings));
    for (const [name] of alternatives) {
      if (layoutEnabled(name, settings)) continue;
      if (name === "stacked" || name === "side_by_side")
        propose("combineScreens", true, "disabled", "Allow dual-screen games on single-screen handhelds.");
      else propose("useOnePanel", true, "disabled", "Allow single-screen games on dual-screen handhelds.");
    }
    let attempts;
    if (enabled.length) attempts = enabled.map(([name, measure]) => attempt(facts, name, measure));
    else if (!facts || facts.fallback_only) {
      const issue = alternatives.length
        ? { kind: "disabled", issue: "Single-screen games on dual-screen handhelds are disabled." }
        : {
            kind: "unknown",
            issue: row.per_title_layout
              ? "Screen requirements vary by title. No single-panel layout is confirmed."
              : "No verified layout for this mode on a dual-screen handheld.",
          };
      attempts = [{ screens: [], coverage: null, issues: [issue] }];
      const control = facts && controlIssue(row, facts);
      if (control) attempts[0].issues.push(control);
    } else attempts = [attempt(facts)];
    // Compare failed alternatives by independent obstacles, then by the least-covered panel.
    const obstacles = (a) => new Set(a.issues.map((issue) => issue.kind)).size;
    attempts.sort((a, b) => obstacles(a) - obstacles(b) || b.coverage - a.coverage);
    const best = attempts[0];
    return {
      id,
      attempts,
      best,
      controller: facts?.controller,
      blockers: describeBlockers(best, facts, settings.minimum),
    };
  });
  const attempts = comparisons.flatMap((device) => device.attempts);
  const issues = attempts.flatMap((a) => a.issues);
  const kinds = new Set(issues.map((issue) => issue.kind));
  const thresholds = attempts
    .filter((a) => a.issues.length && a.issues.every((issue) => issue.kind === "coverage"))
    .map((a) => Math.floor(Math.min(...a.issues.map((issue) => issue.coverage))));
  if (thresholds.length) {
    const value = Math.max(...thresholds);
    propose(
      "minimum",
      value,
      "coverage",
      "Lower minimum coverage from " + settings.minimum + "% to " + value + "%.",
    );
  }
  if (kinds.has("ratio")) propose("allowDifferent", true, "ratio", "Allow other aspect ratios.");
  if (settings.scaling === "integer" && (kinds.has("integer") || kinds.has("unknown")))
    propose("scaling", "aspect", "integer", "Switch from Integer fit to Aspect fit.");
  const suggestions = [];
  for (const change of changes.values()) {
    const trial = rankPlacements(row, index, { ...settings, [change.option]: change.value }, preference);
    if (!trial.first) continue;
    const others =
      settings.placement === "single" ? [] : devices.filter((id) => trial.states[id] === "secondary");
    suggestions.push({ ...change, first: trial.first, others, layouts: trial.layouts });
  }
  const common = [...kinds].filter((kind) =>
    attempts.every((a) => a.issues.some((issue) => issue.kind === kind)),
  );
  const kind = !devices.length
    ? "empty"
    : suggestions[0]?.kind ||
      (common.length === 1 ? common[0] : kinds.size === 1 ? [...kinds][0] : "multiple");
  const breakdown = new Map();
  for (const { id, blockers } of comparisons) {
    if (!breakdown.has(blockers)) breakdown.set(blockers, []);
    breakdown.get(blockers).push(id);
  }
  const mixed = breakdown.size > 1 && !issues.every((issue) => issue.kind === "coverage");
  const group = mixed
    ? "Different blockers by handheld"
    : issues.length && issues.every((issue) => issue.control) && kind !== "controls"
      ? "Missing or unverified controls"
      : placementReasons[kind];
  let summary = group;
  if (kind === "coverage") {
    const limiting = attempts
      .filter((a) => a.issues.some((issue) => issue.kind === "coverage"))
      .map((a) =>
        Math.min(...a.issues.filter((issue) => issue.kind === "coverage").map((issue) => issue.coverage)),
      );
    const best = Math.max(...limiting);
    const gap = Number((settings.minimum - best).toFixed(2));
    summary =
      "Best aspect fit " +
      placementPercent(best) +
      " · Minimum " +
      settings.minimum +
      "% · " +
      (gap || "<0.01") +
      (gap === 1 ? " percentage point" : " percentage points") +
      " short";
  } else if (kind === "empty") summary = "Add a handheld to check placement.";
  else if (breakdown.size === 1 && issues.some((issue) => issue.control)) summary = comparisons[0].blockers;
  else if (
    !suggestions.length &&
    new Set(issues.map((issue) => issue.issue)).size === 1 &&
    issues[0].issue.length < 130
  )
    summary = issues[0].issue;
  return { kind, group, summary, mixed, breakdown, comparisons, suggestions, minimum: settings.minimum };
}
