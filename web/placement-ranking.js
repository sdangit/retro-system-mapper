"use strict";

// Used both by the offline browser and by the build for its script-free first view.
function rankPlacements(row, criteria, scaling, sourceMode = null) {
  const states = {}, reasons = {};
  if (row.per_title_layout) {
    return {states, reasons, outside:"Screen layout varies by model", first:""};
  }
  let options = [];
  let pendingInput = false;
  const useDisplay = criteria.includes("display"), usePerf = criteria.includes("performance");
  const useSupport = criteria.includes("support");
  const useController = criteria.includes("controller");
  const mode = useDisplay && row.display_modes?.[sourceMode];
  for (const [id, f] of Object.entries(row.devices)) {
    if (f.limit) {
      states[id] = "excluded";
      reasons[id] = f.limit;
      continue;
    }
    if (f.input_pending) {
      pendingInput = true;
      reasons[id] = "A practical way to type repeated commands has yet to be recorded.";
      continue;
    }
    const notes = [];
    let picture = [];
    if (useDisplay) {
      const measures = mode ? f.display.filter((_, i) => mode.measures.includes(i)) : f.display;
      if (mode) notes.push("Placement display mode · " + mode.name + ".");
      picture = measures.map(([name, aspect, integer]) => {
        const whole = scaling === "integer" && integer !== null;
        const score = whole ? integer : aspect;
        notes.push(name + " · " + (whole ? "Integer scale" : "Aspect fit") + " · " + score + "% panel coverage.");
        if (scaling === "integer" && integer === null) notes.push("Only the frame shape is known. Using Aspect fit.");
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
        notes.push((row.kind === "arcade_layout" ? "Arcade assessment" : "Reported performance") + " · " + f.rating + ". " + f.note);
      } else if (f.proxy) {
        comfort = f.proxy.score > 0 ? 2 : -1;
        notes.push("Generation " + f.proxy.generation + " estimate using RetroCatalog’s " + f.proxy.anchor +
          " score of " + f.proxy.score + "/100 on this handheld. Performance on the requested console is unverified.");
      } else if (row.demand.tier >= 5) {
        notes.push("This advanced workload needs performance evidence for this system on this model.");
      } else if (estimated) {
        comfort = gap >= 0 ? 3 : 1;
        notes.push("Estimated from device tier " + f.tier + " and system tier " + row.demand.tier + ". " + row.demand.note);
      } else notes.push("Performance estimate unavailable. " + row.demand.note);
      if (f.catalog_score != null) notes.push("RetroCatalog system score · " + f.catalog_score + "/100 (editorial estimate).");
      if (f.catalog_upcoming) notes.push("RetroCatalog lists this model as upcoming. Its scores are pre-release estimates.");
      if (gap !== null) spare = Math.abs(gap);
    }
    if (useSupport) notes.push(f.support[1]);
    if (useDisplay && !picture.length) notes.push("Source picture geometry is unknown or title-specific.");
    const controller = f.controller?.[0] ?? null;
    if (useController) notes.push(f.controller?.[1] || "Controller layout unreviewed for this system.");
    if (row.context) notes.push(row.context);
    reasons[id] = notes.join(" ");
    options.push({id, picture, controller, comfort, spare, support:f.support[0], score:f.catalog_score ?? f.proxy?.score, proxy:!!f.proxy, headroom:f.headroom, tier:f.tier});
  }

  function keepBest(pool, value) {
    const best = Math.max(...pool.map(value));
    return pool.filter(x => value(x) === best);
  }
  // Eligibility is the intersection of the selected criteria on the same device.
  // Keep the first unmet criterion so the overview can explain the fallback.
  let outside = "";
  if (!options.length) outside = pendingInput ? "Command entry unverified" : "No handheld meets the hardware requirements";
  if (!outside && useDisplay) {
    options = options.filter(x => x.picture.length);
    if (!options.length) outside = "Picture geometry unknown";
  }
  if (!outside && usePerf) {
    const pending = options.some(x => x.comfort === 0);
    options = options.filter(x => x.comfort >= 2);
    if (!options.length) outside = pending ? "Performance not established" : "Beyond researched performance range";
  }
  if (!outside && useSupport) {
    options = options.filter(x => x.support > 0);
    if (!options.length) outside = "Emulator support not established";
  }
  if (!outside && useController && criteria.length === 1) {
    const mismatch = options.some(x => x.controller === 1);
    options = options.filter(x => x.controller >= 2);
    if (!options.length) {
      if (row.controller_per_title) outside = "Controls depend on the game or model";
      else outside = mismatch ? "Controller layout needs review" : "Controller fit unverified";
    }
  }
  if (outside) {
    if (row.fallback === "reserved") outside += " · future device";
    if (row.fallback === "computer_candidate") outside += " · computer fallback";
    return {states, reasons, outside, first:""};
  }

  function dominates(a, b) {
    return a.picture.every((v,i) => v >= b.picture[i]) && a.picture.some((v,i) => v > b.picture[i]);
  }
  function bestPerformance(peers) {
    peers = keepBest(peers, x => x.comfort);
    peers = keepBest(peers, x => x.proxy ? 0 : 1);
    // An unscored peer has no numeric comparison. It cannot erase comparisons between scored peers.
    const scored = peers.filter(x => Number.isFinite(x.score));
    if (scored.length > 1) {
      const highest = Math.max(...scored.map(x => x.score));
      peers = peers.filter(x => !Number.isFinite(x.score) || x.score === highest);
    }
    if (peers.some(x => Number.isFinite(x.spare))) {
      const closest = keepBest(peers, x => -x.spare);
      if (closest.length < peers.length) {
        for (const x of closest) reasons[x.id] += " Uses the closest performance tier among the remaining fits.";
      }
      peers = closest;
    }
    // For an easier workload, preserve headroom only when the same published
    // comparison places a device at least as high on every demanding anchor.
    if (peers.length > 1 && row.demand.tier != null) {
      const comparable = peers.filter(x => x.comfort === 3 && row.demand.tier < x.tier &&
        x.headroom?.length === 4 && x.headroom.every(Number.isFinite));
      const stronger = (a,b) => a.headroom.every((v,i) => v >= b.headroom[i]) && a.headroom.some((v,i) => v > b.headroom[i]);
      const reserve = new Set(comparable.filter(x => comparable.some(y => stronger(x,y))));
      if (reserve.size) {
        for (const x of comparable) {
          if (!reserve.has(x) && comparable.some(y => stronger(y,x))) {
            reasons[x.id] += " This lighter workload fits here. Another device has more published performance headroom for demanding systems.";
          }
        }
        peers = peers.filter(x => !reserve.has(x));
      }
    }
    return peers;
  }

  // Keep separate pools for alternative output shapes, so each mode can break
  // its own ties using the remaining criteria.
  let pools = [options];
  let displayCandidates = [];
  for (const criterion of criteria) {
    if (criterion === "display") {
      displayCandidates = pools.flat();
      pools = pools.flatMap(peers => {
        // Each source mode or physical screen has its own integer-fit limit.
        if (scaling === "integer") {
          peers[0].picture.forEach((_, i) => {
            if (peers.every(x => x.picture[i] === 0)) {
              for (const x of peers) {
                const [label, aspect] = row.devices[x.id].display[mode ? mode.measures[i] : i];
                x.picture[i] = aspect;
                reasons[x.id] += " " + label + " · Integer scale does not fit any remaining panel. Compared Aspect fit at " + aspect + "%.";
              }
            }
          });
        }
        if (row.output_only) {
          return peers[0].picture.map((_, i) => keepBest(peers, x => x.picture[i]));
        }
        return [peers.filter(x => !peers.some(y => dominates(y, x)))];
      });
    } else if (criterion === "performance") {
      pools = pools.map(bestPerformance);
    } else if (criterion === "support") {
      pools = pools.map(peers => keepBest(peers, x => x.support));
    } else if (criterion === "controller") {
      pools = pools.map(peers => keepBest(peers, x => x.controller ?? -1));
    }
  }
  const leaders = new Set(pools.flat());
  const winners = options.filter(x => leaders.has(x));
  const differentModes = winners.some(x => x.picture.some((v,i) => v !== winners[0].picture[i]));
  for (const x of winners) {
    if (useSupport && x.support === 1) states[x.id] = "lead";
    else if (usePerf && x.proxy) states[x.id] = "inferred";
    else if (usePerf && x.comfort === 2) states[x.id] = "limited";
    else if (useController && x.controller === 2) states[x.id] = "remap";
    else if (useController && x.controller === 1) states[x.id] = "control_gap";
    else states[x.id] = winners.length === 1 ? "primary" : differentModes ? "mode" : "equivalent";
  }
  // Overlap is a measured display fit within five percentage points of a winner.
  if (useDisplay) {
    for (const x of displayCandidates) {
      if (x.id in states || (usePerf && x.comfort < 3) || (useSupport && x.support < 2)) continue;
      if (useController && x.controller === 1) continue;
      if (winners.some(w => (!useController || (x.controller ?? -1) >= (w.controller ?? -1)) && (!useSupport || x.support >= w.support) &&
          x.picture.every((v,i) => v >= w.picture[i] - 5))) states[x.id] = "secondary";
    }
  }
  const sourceModes = {};
  if (mode) {
    for (const id of Object.keys(states)) sourceModes[id] = sourceMode;
  } else if (row.output_only && useDisplay) {
    pools.forEach((pool, i) => {
      for (const x of pool) sourceModes[x.id] ??= i;
    });
  }
  return {states, reasons, sourceModes, tied:winners.length > 1, first:winners[0].id, outside:""};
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
