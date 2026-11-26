"use strict";

// Used both by the offline browser and by the build for its script-free first view.
function rankPlacements(row, criteria, scaling) {
  const states = {}, reasons = {};
  let options = [];
  const useDisplay = criteria.includes("display"), usePerf = criteria.includes("performance");
  const useSupport = criteria.includes("support");
  for (const [id, f] of Object.entries(row.devices)) {
    if (f.limit) {
      states[id] = "excluded";
      reasons[id] = f.limit;
      continue;
    }
    const notes = [];
    let picture = [];
    if (useDisplay) {
      picture = f.display.map(([name, aspect, integer]) => {
        const whole = scaling === "integer" && integer !== null;
        const score = whole ? integer : aspect;
        notes.push(name + " · " + score + "% " + (whole ? "whole-step" : "proportional") + " panel coverage.");
        if (scaling === "integer" && integer === null && !row.output_only) notes.push("No source pixel grid for this comparison. Using proportional fit.");
        return score;
      });
      if (row.output_only && picture.length) notes.push("Coverage uses the full output. Game rendering size and borders depend on the title.");
    }
    let comfort = 0, spare = Infinity;
    if (usePerf) {
      const estimated = row.demand.tier != null && f.tier != null;
      const gap = estimated ? f.tier - row.demand.tier : null;
      if (f.rating) {
        comfort = {comfortable:3, mixed:2, poor:-1}[f.rating];
        notes.push("Reported performance · " + f.rating + ". " + f.note);
      } else if (estimated) {
        comfort = gap >= 0 ? 3 : 1;
        notes.push("Estimated from device tier " + f.tier + " and system tier " + row.demand.tier + ". " + row.demand.note);
      } else notes.push("Performance estimate unavailable. " + row.demand.note);
      if (gap !== null) spare = Math.abs(gap);
    }
    if (useSupport) notes.push(f.support[1]);
    if (useDisplay && !picture.length) notes.push("Source picture geometry is unknown or title-specific.");
    if (row.context) notes.push(row.context);
    reasons[id] = notes.join(" ");
    if (comfort < 0 || (useSupport && f.support[0] === 0)) continue;
    options.push({id, picture, comfort, spare, support:f.support[0]});
  }

  function keepBest(pool, value) {
    const best = Math.max(...pool.map(value));
    return pool.filter(x => value(x) === best);
  }
  let outside = "";
  if (!options.length) outside = "No handheld meets the selected criteria";
  else if (usePerf && options.every(x => x.comfort < 2)) {
    outside = options.some(x => x.comfort === 0) ? "Performance not established" : "Beyond researched performance range";
  }
  else if (useDisplay && options.every(x => !x.picture.length) && !usePerf && !useSupport) outside = "Picture geometry unknown";
  if (outside) {
    if (row.fallback === "reserved") outside += " · future device";
    if (row.fallback === "computer_candidate") outside += " · computer fallback";
    return {states, reasons, outside, first:""};
  }

  // A mixed result can supply a title-specific choice when no comfortable option is available.
  // With no direct observation, the projected hardware tier stays an estimate.
  if (usePerf) options = keepBest(options, x => x.comfort);
  if (useSupport && options.some(x => x.support >= 2)) options = options.filter(x => x.support >= 2);
  if (useDisplay && options.some(x => x.picture.length)) options = options.filter(x => x.picture.length);
  if (useDisplay && options.length && options[0].picture.length && scaling === "integer" &&
      options.every(x => x.picture.every(n => n === 0))) {
    // If no eligible panel fits the native grid, compare proportional fit explicitly.
    for (const x of options) {
      x.picture = row.devices[x.id].display.map(m => m[1]);
      reasons[x.id] += " No whole-step fit on any eligible panel. Compared proportional coverage instead.";
    }
  }
  function dominates(a, b) {
    return a.picture.every((v,i) => v >= b.picture[i]) && a.picture.some((v,i) => v > b.picture[i]);
  }
  // Alternative output shapes are independent choices. Recommend the best panel for each.
  const bestPerShape = useDisplay && row.output_only && options[0].picture.length > 1
    ? options[0].picture.map((_, i) => Math.max(...options.map(x => x.picture[i])))
    : null;
  const front = bestPerShape
    ? options.filter(x => x.picture.some((v,i) => v === bestPerShape[i]))
    : options.filter(x => !options.some(y => dominates(y,x)));
  let winners = front;
  if (useSupport) winners = keepBest(winners, x => x.support);
  if (usePerf && winners.some(x => Number.isFinite(x.spare))) {
    const min = Math.min(...winners.map(x => x.spare));
    winners = winners.filter(x => x.spare === min);
    if (winners.length < front.length) for (const x of winners) reasons[x.id] += " Uses the closest performance tier among the remaining fits.";
  }
  const differentModes = winners.some(x => x.picture.some((v,i) => v !== winners[0].picture[i]));
  const tag = usePerf && winners[0].comfort === 2 ? "limited" : winners.length === 1 ? "primary" : differentModes ? "mode" : "equivalent";
  for (const x of winners) states[x.id] = tag;
  // Only show meaningful overlaps. Five percentage points is the screen-area allowance.
  for (const x of options) {
    if (usePerf && x.comfort === 2) continue;
    if (!(x.id in states) && winners.some(w => x.picture.every((v,i) => v >= w.picture[i] - 5))) states[x.id] = "secondary";
  }
  return {states, reasons, first:winners[0].id, outside:""};
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {rankPlacements};
  if (require.main === module) {
    const rows = JSON.parse(require("node:fs").readFileSync(0,"utf8"));
    const defaults = Object.fromEntries(Object.entries(rows).map(([id,row]) =>
      [id,rankPlacements(row,["display"],"aspect")]));
    process.stdout.write(JSON.stringify(defaults));
  }
}
