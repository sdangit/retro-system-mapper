"use strict";

// Positions describe a relative preference that can travel between handhelds.
function screenBalance(fallback, pixels, layout) {
  const axis = layout === "stacked" ? 1 : 0;
  const cross = 1 - axis;
  const sizes = [pixels.upper, pixels.lower];
  const panel = fallback.panel;
  const bounds = (parts) => {
    const size = parts[0].map((n, i) => Math.max(n, parts[1][i]));
    size[axis] = parts[0][axis] + parts[1][axis];
    return size;
  };
  const native = bounds(sizes);
  const equal = Math.min(panel[0] / native[0], panel[1] / native[1]);
  const whole = Math.floor(equal);
  const integerStops = whole ? [{ at: 50, scales: [whole, whole] }] : [];
  const aspectMarks = new Set();
  const ends = [];
  const nearWhole = (n) => Math.abs(n - Math.round(n)) < 1e-9;
  if (nearWhole(equal)) aspectMarks.add(50);

  for (const [i, side] of ["upper", "lower"].entries()) {
    const other = 1 - i;
    const direction = i === 0 ? -1 : 1;
    const limit = fallback.emphases[side];
    const fitted = limit?.views["Aspect fit"].scales;
    const end = fitted && fitted[i] > equal + 1e-9 ? fitted : [equal, equal];
    ends.push(end);
    const delta = end.map((value) => value - equal);
    // Intersect this continuous segment with the integer scale grid.
    const dimension = Math.abs(delta[0]) >= Math.abs(delta[1]) ? 0 : 1;
    if (Math.abs(delta[dimension]) > 1e-9) {
      const lo = Math.ceil(Math.min(equal, end[dimension]));
      const hi = Math.floor(Math.max(equal, end[dimension]));
      for (let n = lo; n <= hi; n++) {
        const t = (n - equal) / delta[dimension];
        if (nearWhole(equal + t * delta[1 - dimension])) aspectMarks.add(50 + direction * 50 * t);
      }
    }

    const maxWhole = limit?.views["Integer scale"].scales[i] || whole;
    for (let k = whole + 1; k <= maxWhole; k++) {
      const scales = [k, k];
      scales[other] = Math.floor(
        Math.min(panel[cross] / sizes[other][cross], (panel[axis] - k * sizes[i][axis]) / sizes[other][axis]),
      );
      integerStops.push({ at: 50 + (direction * 50 * (k - whole)) / (maxWhole - whole), scales });
    }
  }
  integerStops.sort((a, b) => a.at - b.at);
  const enabledAspect = ends.some((end) => end.some((k) => Math.abs(k - equal) > 1e-9));
  function nearest(stops, position) {
    return stops.reduce((best, stop) =>
      Math.abs(stop.at - position) < Math.abs(best.at - position) ? stop : best,
    );
  }
  function sample(scaling, position) {
    if (scaling === "integer") return integerStops.length ? nearest(integerStops, position) : null;
    if (!enabledAspect) return { at: 50, scales: [equal, equal] };
    const end = ends[position <= 50 ? 0 : 1];
    if (end.every((k) => Math.abs(k - equal) < 1e-9)) return { at: 50, scales: [equal, equal] };
    const weight = Math.abs(position - 50) / 50;
    return { at: position, scales: end.map((k) => equal + weight * (k - equal)) };
  }
  function mappingPosition(side, scaling) {
    const limit = fallback.emphases[side];
    if (!limit) return 50;
    if (scaling === "integer") {
      const pair = limit.views["Integer scale"].scales;
      return integerStops.find((stop) => stop.scales.every((n, i) => n === pair[i]))?.at ?? 50;
    }
    const target = limit.views["Aspect fit"].scales;
    if (target.every((n) => Math.abs(n - equal) < 1e-9)) return 50;
    return ends.findIndex((end) => end.every((n, i) => Math.abs(n - target[i]) < 1e-9)) === 0 ? 0 : 100;
  }
  function geometry(scaling, position) {
    const chosen = sample(scaling, position);
    if (!chosen) return null;
    const exact = sizes.map((size, i) => size.map((n) => n * chosen.scales[i]));
    const shape = bounds(exact);
    // Reuse the catalog rectangles at the midpoint and endpoints, including pixel rounding.
    const preset =
      chosen.at === 50
        ? fallback
        : chosen.at === 0
          ? fallback.emphases.upper
          : chosen.at === 100
            ? fallback.emphases.lower
            : null;
    const presetView = preset?.views[scaling === "integer" ? "Integer scale" : "Aspect fit"];
    if (presetView) {
      return {
        view: presetView,
        shape,
        coverage:
          scaling === "aspect" ? preset.aspect_coverage : (100 * presetView.pixels) / (panel[0] * panel[1]),
      };
    }
    const active = shape.map(Math.round);
    const parts = exact.map((size) => size.map(Math.round));
    const other = position <= 50 ? 1 : 0;
    parts[other][axis] = active[axis] - parts[1 - other][axis];
    const view = { active, parts, pixels: parts.reduce((sum, [w, h]) => sum + w * h, 0) };
    if (scaling === "integer") {
      view.scale = Math.max(...chosen.scales);
      if (chosen.scales[0] !== chosen.scales[1]) view.scales = chosen.scales;
    }
    return {
      view,
      shape,
      coverage: (100 * exact.reduce((sum, [w, h]) => sum + w * h, 0)) / (panel[0] * panel[1]),
    };
  }
  return {
    sample,
    mappingPosition,
    geometry,
    integerStops,
    aspectMarks: [...aspectMarks].sort((a, b) => a - b),
    enabledAspect,
  };
}

if (typeof module !== "undefined" && module.exports) module.exports = { screenBalance };
