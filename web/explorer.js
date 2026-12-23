(async () => {
  "use strict";
  const db = JSON.parse(document.getElementById("catalog-data").textContent);
  let collectionWarning = "";
  if (db.editable_collection) {
    const inventory = new Map(db.devices.map((d) => [d.id, d]));
    const params = new URLSearchParams(location.search);
    let ids = HandheldCollection.settings([...inventory.keys()]).ids;
    if (params.has("collection")) {
      try {
        const request = JSON.parse(params.get("collection"));
        if (Array.isArray(request) && request.every((id) => typeof id === "string"))
          ids = [...new Set(request)];
      } catch {
        /* An invalid link uses the current collection. */
      }
    }
    try {
      const added = await Promise.all(
        ids.filter((id) => !inventory.has(id)).map((id) => HandheldCollection.load(id)),
      );
      for (const p of added) {
        inventory.set(p.device.id, p.device);
        Object.assign(db.sources, p.sources);
        for (const [key, facts] of Object.entries(p.facts)) db.mapping_rows[key].devices[p.device.id] = facts;
        for (const system of db.systems) {
          [system, ...system.alternate_modes].forEach((variant, i) => {
            variant.results[p.device.id] = p.views[system.id][i];
          });
        }
      }
      db.devices = ids.map((id) => inventory.get(id));
      for (const system of db.systems) {
        for (const variant of [system, ...system.alternate_modes]) {
          const groups = new Map();
          for (const d of db.devices) {
            const result = variant.results[d.id];
            delete result.same_geometry_as;
            if (!Object.keys(result.views).length) continue;
            const key = JSON.stringify([d.panel_px, result.views]);
            if (!groups.has(key)) groups.set(key, []);
            groups.get(key).push(d.id);
          }
          for (const peers of groups.values()) {
            if (peers.length > 1)
              for (const id of peers)
                variant.results[id].same_geometry_as = peers.filter((peer) => peer !== id);
          }
        }
      }
    } catch {
      collectionWarning = "A local model profile could not be loaded. Showing the bundled inventory.";
    }
    // Ranking uses collection order to resolve ties, including for individually ordered collections.
    for (const row of Object.values(db.mapping_rows)) {
      row.devices = Object.fromEntries(
        db.devices.filter((d) => row.devices[d.id]).map((d) => [d.id, row.devices[d.id]]),
      );
    }
    if (!db.devices.length) {
      const back = document.createElement("a");
      back.href = "index.html";
      back.textContent = "Add a handheld to compare displays";
      document.getElementById("explorer").replaceChildren(back);
      return;
    }
  }
  // Build the controls off-screen so a failed startup leaves the readable report in place.
  const explorer = document.createElement("div");
  explorer.append(document.getElementById("interactive-template").content.cloneNode(true));
  const $ = (id) => explorer.querySelector("#" + id);
  const el = (tag, text) => {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    return node;
  };
  const px = (size) => (size ? size.join(" × ") : "Unknown");
  const ratio = ([w, h]) => {
    let a = w,
      b = h;
    while (b) [a, b] = [b, a % b];
    return w / a + ":" + h / a;
  };
  let excludedSystems = db.mapping_rows ? SystemSelection.read(db.mapping_rows) : new Set();
  const pick = {
    system: db.systems.find((s) => s.id === "nintendo.game-boy-advance")?.id ?? db.systems[0].id,
    device: db.devices[0].id,
    profile: null,
    sourceMode: 0,
    contentAspect: "frame",
  };
  const query = new URLSearchParams(location.search);
  const sessionKey = db.editable_collection
    ? MapperState.keys.display
    : "retro-system-mapper:explorer:v1:" + location.pathname;
  let last = {};
  try {
    last = JSON.parse(sessionStorage.getItem(sessionKey)) || {};
  } catch {
    /* Use defaults. */
  }
  const deepLink = db.systems.some((s) => s.id === query.get("system"));
  const requestedSystem = deepLink ? query.get("system") : last.system;
  if (db.systems.some((s) => s.id === requestedSystem)) pick.system = requestedSystem;
  let mapping = db.mapping_rows && readMappingSettings(db.mapping_rows);
  const sameSystem = pick.system === last.system && !deepLink;
  const requestedDevice = query.get("device") || (!deepLink && last.device);
  const scaling =
    (deepLink ? query.get("scaling") : last.scaling) || query.get("scaling") || mapping?.scaling;
  pick.scaling = scaling === "integer" ? "integer" : "aspect";
  pick.systemLayouts = { ...last.systemLayouts };
  if (last.system && last.layout) pick.systemLayouts[last.system] ??= last.layout;
  pick.layout = query.get("layout") || (sameSystem && last.layout) || "";
  const balancePositions = { upper: 0, equal: 50, lower: 100 };
  pick.balance =
    deepLink && query.has("layout") && performance.getEntriesByType("navigation")[0]?.type !== "reload"
      ? null
      : (last.balance ?? balancePositions[last.emphasis] ?? null);
  pick.cropEnabled = last.cropEnabled === true;
  pick.cropLimit = Number.isFinite(last.cropLimit) ? last.cropLimit : 0;
  if (sameSystem) {
    pick.contentAspect = last.contentAspect ?? "frame";
    pick.profile = last.profile ?? null;
  }
  const layoutNames = {
    stacked: "Stacked",
    side_by_side: "Side by side",
    upper: "Upper panel",
    lower: "Lower panel",
    left: "Left panel",
    right: "Right panel",
  };
  const original = db.systems.find((s) => s.id === pick.system);
  const variants = [original, ...original.alternate_modes];
  const storedIndex =
    sameSystem && typeof last.modeName === "string"
      ? variants.findIndex((v) => (v.mode?.mode ?? "") === last.modeName)
      : last.sourceMode;
  const initialMode = Number(query.get("mode") ?? (sameSystem ? storedIndex : 0));
  if (Number.isInteger(initialMode) && initialMode >= 0 && initialMode < variants.length)
    pick.sourceMode = initialMode;
  if (db.devices.some((d) => d.id === requestedDevice)) pick.device = requestedDevice;
  else {
    const primary = savedPlacements(original.id)?.saved;
    const results = variants[pick.sourceMode].results;
    const supportsLayout = (id) => results[id]?.fallbacks?.[pick.layout];
    const requestedPanel =
      pick.layout && !supportsLayout(primary?.first)
        ? db.devices.find((device) => supportsLayout(device.id))
        : null;
    if (requestedPanel) pick.device = requestedPanel.id;
    else if (primary?.first) {
      pick.device = primary.first;
      if (!query.has("layout") && !(sameSystem && last.layout))
        pick.layout = primary.layouts?.[pick.device] || "";
    } else if (original.screen_pixels && !results[pick.device]?.screen_fits) {
      const candidate = db.devices.find((d) => results[d.id]?.screen_fits);
      if (candidate) pick.device = candidate.id;
    }
  }
  function remember() {
    const base = db.systems.find((s) => s.id === pick.system);
    pick.modeName = (pick.sourceMode ? base.alternate_modes[pick.sourceMode - 1] : base)?.mode?.mode ?? "";
    try {
      sessionStorage.setItem(sessionKey, JSON.stringify(pick));
    } catch {
      /* In-memory exploration still works. */
    }
  }

  function viewForScaling(views, scaling = pick.scaling) {
    if (scaling === "integer") {
      if (views["Integer scale"]) return "Integer scale";
      if (views["Whole scanlines"]) return "Whole scanlines";
      return null;
    }
    return Object.keys(views).find((key) => views[key].scale == null);
  }
  const kindNames = {
    console: "Consoles",
    handheld: "Handhelds",
    computer: "Computers",
    computer_family: "Computer families",
    fantasy_console: "Fantasy consoles",
    arcade_layout: "Arcade layouts",
    arcade_board: "Arcade boards",
    expansion: "Expansions",
    engine: "Engines",
    runtime: "Runtimes",
    adapter: "Adapters",
    dedicated_family: "Dedicated systems",
    interpreter: "Interpreters",
  };
  setupSystemPicker();
  const handheldPicker = $("preview-handheld");
  const handheldPosition = $("handheld-position");
  for (const device of db.devices) handheldPicker.add(new Option(device.name, device.id));
  if (db.devices.length === 1) {
    handheldPicker.hidden = $("previous-handheld").hidden = $("next-handheld").hidden = true;
    handheldPosition.textContent = db.devices[0].name;
  }
  function selectHandheld(id) {
    pick.device = id;
    render();
  }
  function cycleHandheld(step) {
    const next = (handheldPicker.selectedIndex + step + db.devices.length) % db.devices.length;
    selectHandheld(db.devices[next].id);
  }
  handheldPicker.onchange = () => selectHandheld(handheldPicker.value);
  $("previous-handheld").onclick = () => cycleHandheld(-1);
  $("next-handheld").onclick = () => cycleHandheld(1);
  $("scope").textContent =
    db.systems.length +
    " systems · " +
    db.systems.filter((s) => s.mode).length +
    " with source modes · " +
    db.systems.filter((s) => s.frame_dar && !s.mode).length +
    " with monitor references · " +
    db.devices.length +
    (db.devices.length === 1 ? " handheld" : " handhelds");

  pick.testGrid = last.testGrid === true;
  $("pattern").setAttribute("aria-pressed", String(pick.testGrid));
  $("active").classList.toggle("test", pick.testGrid);
  $("pattern").onclick = () => {
    const on = $("pattern").getAttribute("aria-pressed") !== "true";
    pick.testGrid = on;
    $("pattern").setAttribute("aria-pressed", String(on));
    $("active").classList.toggle("test", on);
    render();
  };
  function position(node, size, panel) {
    node.hidden = !size || size[0] <= 0 || size[1] <= 0;
    if (!node.hidden) {
      node.style.width = (100 * size[0]) / panel[0] + "%";
      node.style.height = (100 * size[1]) / panel[1] + "%";
    }
  }
  function paintLandscape() {
    // Original pixel landscape used as a legible viewport sample in every display mode.
    const c = $("landscape").getContext("2d");
    c.imageSmoothingEnabled = false;
    const rect = (x, y, w, h, color) => {
      c.fillStyle = color;
      c.fillRect(x, y, w, h);
    };
    const sky = ["#f39d72", "#f6ad7a", "#f7bd86", "#f7c98e", "#f5d69d"];
    sky.forEach((color, i) => rect(0, i * 19, 240, 19, color));
    for (let y = -18; y <= 18; y++) {
      const dx = Math.floor(Math.sqrt(18 * 18 - y * y));
      rect(153 - dx, 43 + y, 2 * dx + 1, 1, "#ffeab2");
    }
    [
      [13, 23, 23],
      [27, 21, 10],
      [72, 36, 13],
      [82, 34, 8],
      [168, 24, 16],
      [188, 46, 29],
      [200, 43, 9],
    ].forEach(([x, y, w]) => rect(x, y, w, 1, "#ffdfaa"));
    function ridge(points, color) {
      for (let i = 1; i < points.length; i++) {
        const [a, b] = points[i - 1],
          [x, y] = points[i];
        for (let k = a; k < x; k++) {
          const h = Math.round(b + ((y - b) * (k - a)) / (x - a));
          rect(k, h, 1, 112 - h, color);
        }
      }
    }
    ridge(
      [
        [0, 80],
        [30, 59],
        [40, 65],
        [66, 46],
        [79, 61],
        [96, 55],
        [117, 74],
        [138, 56],
        [151, 64],
        [169, 46],
        [188, 68],
        [204, 51],
        [225, 65],
        [240, 56],
      ],
      "#c17b69",
    );
    ridge(
      [
        [0, 84],
        [22, 73],
        [41, 82],
        [66, 61],
        [80, 77],
        [93, 70],
        [120, 87],
        [142, 73],
        [160, 82],
        [188, 61],
        [204, 79],
        [219, 72],
        [240, 83],
      ],
      "#966f61",
    );
    ridge(
      [
        [0, 92],
        [20, 81],
        [42, 88],
        [58, 76],
        [81, 90],
        [103, 78],
        [134, 98],
        [168, 79],
        [188, 88],
        [211, 74],
        [240, 89],
      ],
      "#617c6d",
    );
    rect(0, 98, 240, 62, "#8fae91");
    rect(0, 101, 240, 2, "#b7c396");
    function rng(i) {
      const n = Math.sin(i * 12.9898 + 78.233) * 43758.5453;
      return n - Math.floor(n);
    }
    for (let i = 0; i < 233; i++) {
      const x = Math.floor(rng(i + 347) * 240),
        y = 100 + Math.floor(rng(i + 833) * 60);
      rect(
        x,
        y,
        2 + Math.round(rng(i + 102) * 13),
        1,
        Math.abs(x - 151) < (y - 85) * 0.86 ? "#d7c699" : i % 2 ? "#72968a" : "#a9bb93",
      );
    }
    function tree(x, y, h, color) {
      rect(x, y - h, 1, h, color);
      for (let i = 1; i <= 3; i++) {
        const top = Math.floor(y - h + (i - 1) * h * 0.19),
          end = Math.floor(y - h + i * h * 0.26);
        for (let yy = top; yy <= end; yy++) {
          const half = Math.floor((yy - top) * 0.53);
          rect(x - half, yy, half * 2 + 1, 1, color);
        }
      }
    }
    for (let x = 0; x < 240; x++) {
      const y = 96 + Math.floor(3 * Math.sin(x * 0.044));
      if (x < 73 || x > 173) {
        rect(x, y, 1, 5, "#506f60");
        if (x % 3 === 0) tree(x, y, 4 + Math.floor(rng(x + 5) * 6), "#506f60");
      }
    }
    for (let x = 0; x < 90; x++) {
      const y = 108 + Math.floor(x * 0.32 + 2 * Math.sin(x * 0.15));
      rect(x, y, 1, Math.ceil(12 * (1 - x / 90)), "#3b6858");
      if (x % 4 === 0) tree(x, y, 7 + Math.floor(rng(x) * 16), "#386758");
    }
    for (let x = 0; x < 240; x++) {
      const y = 155 + Math.round(3 * Math.sin(x * 0.06)) - Math.max(0, Math.round((x - 175) * 0.22));
      rect(x, y, 1, 160 - y, "#214c44");
      if (x > 178 && x % 4 === 0) tree(x, y, 10 + Math.floor(rng(x) * 27), "#214c44");
      if (x < 38 && x % 5 === 0) tree(x, y, 6 + Math.floor(rng(x) * 17), "#214c44");
    }
  }
  paintLandscape();
  function fact(label, value) {
    const row = el("div");
    row.append(el("dt", label), el("dd", value));
    $("detail-list").append(row);
  }
  function actionButton(label, pressed, onClick) {
    const b = el("button", label);
    b.type = "button";
    b.setAttribute("aria-pressed", String(pressed));
    b.onclick = onClick;
    return b;
  }
  function fillPct(view, d, result) {
    if (view.scale == null && result?.aspect_coverage != null) return result.aspect_coverage;
    return (100 * (view.pixels ?? view.active[0] * view.active[1])) / (d.panel_px[0] * d.panel_px[1]);
  }
  function visibleSize(size, panel) {
    return size.map((n, i) => Math.min(n, panel[i]));
  }
  function pc(n) {
    return Number(n.toFixed(1)) + "%";
  }
  // Preserve any in-signal bars before positioning the output on the target panel.
  function pictureInFrame(frame, aspect) {
    if (!aspect) return null;
    if (aspect === "frame") return frame;
    const [w, h] = aspect.split(":").map(Number);
    const height = Math.min(frame[1], (frame[0] * h) / w);
    return [Math.round((height * w) / h), Math.round(height)];
  }
  function screenStatus(system, device, gate) {
    if (system.results[device.id].reason) return system.results[device.id].reason;
    if (gate === "excluded") return "Too few physical screens";
    if (gate === "pass") return "Screen count passes · " + system.screen_requirement;
    return device.physical_screens == null && system.screens != null
      ? "Handheld screen count unverified"
      : system.screen_requirement;
  }
  // Test one step above the strict fit, trimming the border before counting active pixels.
  function nextIntegerStep(mode, result, panel) {
    const whole = result.views["Whole scanlines"] || result.views["Integer scale"];
    if (!whole?.scale || !mode?.active_px || !panel || whole.parts || result.screen_fits) return null;
    const scale = whole.scale + 1;
    const increase = (n) => (n / whole.scale) * scale;
    let [w, h] = whole.active.map(increase);
    const view = { ...whole, scale };
    if (whole.frame) {
      const [sx, sy] = whole.output_px || mode.active_px;
      const [p, q] = whole.output_px ? [mode.display_dar[0] * sy, mode.display_dar[1] * sx] : mode.par;
      const width = (sx * p * scale) / q;
      // Match the CRT geometry's round-to-even for half pixels.
      const round = (n) => (n % 1 === 0.5 ? 2 * Math.round(n / 2) : Math.round(n));
      w = round(width);
      const lines = (whole.output_px ? sy : mode.reference_height_lines) * scale;
      view.frame = [round((lines * mode.display_dar[0]) / mode.display_dar[1]), lines];
      h = sy * scale;
    }
    const edge = (size, limit) => (100 * Math.ceil(Math.max(0, size - limit) / 2)) / size;
    if (whole.pixel_block) view.pixel_block = whole.pixel_block.map(increase);
    view.active = [w, h];
    const visible = visibleSize(view.active, panel);
    view.pixels = visible[0] * visible[1];
    return {
      scale,
      view,
      cost: Math.max(edge(w, panel[0]), edge(h, panel[1])),
      coverage: (100 * view.pixels) / (panel[0] * panel[1]),
    };
  }

  function cropThreshold(step) {
    return Math.ceil(step.cost * 1000) / 1000 + "%";
  }

  function previewIntegerSteps(system) {
    const steps = new Map();
    if (pick.scaling !== "integer" || system.screens === 2) return steps;
    for (const d of db.devices) {
      const result = system.results[d.id];
      if (result.panel) continue; // A playback-layout fallback has its own geometry.
      const step = nextIntegerStep(system.mode, result, d.panel_px);
      if (!step) continue;
      steps.set(d.id, step);
      step.applied = pick.cropEnabled && step.cost <= pick.cropLimit;
      if (step.applied) {
        const key = viewForScaling(result.views);
        system.results[d.id] = { ...result, views: { ...result.views, [key]: step.view } };
      }
    }
    return steps;
  }

  function savedPlacements(id) {
    const row = db.mapping_rows?.[id];
    const index = pick.sourceMode;
    const mode = row?.display_modes[index];
    if (!mode) return null;
    const manual = mapping.picks[pickKey(id, mode)];
    return { row, index, mode, manual, saved: rankPlacements(row, index, mapping, manual) };
  }

  function comparePlacements(system, steps) {
    const placements = savedPlacements(system.id);
    if (!placements) return null;
    const { row, index, mode, manual, saved } = placements;
    const settings = {
      ...mapping,
      scaling: pick.scaling,
      screenEmphasis:
        pick.balance === null
          ? mapping.screenEmphasis
          : pick.balance === 0
            ? "upper"
            : pick.balance === 100
              ? "lower"
              : "equal",
    };
    if (pick.layout) {
      if (["stacked", "side_by_side"].includes(pick.layout)) settings.combineScreens = true;
      else settings.useOnePanel = true;
    }
    const devices = {};
    const cropped = {};
    for (const [id, original] of Object.entries(row.devices)) {
      const facts = { ...original };
      const alternatives = facts.fallbacks?.[index];
      if (pick.layout && alternatives) {
        const selected = system.results[id]?.balanceMeasure || alternatives[pick.layout];
        facts.fallbacks = { ...facts.fallbacks, [index]: selected ? { [pick.layout]: selected } : {} };
      }
      devices[id] = facts;
      const step = steps.get(id),
        j = mode.measures[0];
      if (step?.applied && mode.measures.length === 1 && facts.display[j]?.scale) {
        const display = [...facts.display];
        display[j] = { ...display[j], scale: step.scale, integer_coverage: step.coverage };
        cropped[id] = { ...facts, display };
      }
    }
    // Compare against the same Explorer settings without cropping to isolate its effect.
    const uncropped = rankPlacements({ ...row, devices }, index, settings, manual);
    const preview = Object.keys(cropped).length
      ? rankPlacements({ ...row, devices: { ...devices, ...cropped } }, index, settings, manual)
      : uncropped;
    let label = "Preview primary";
    if (preview.first !== uncropped.first) label = "Primary with crop";
    else if (pick.scaling !== mapping.scaling)
      label = pick.scaling === "integer" ? "Integer primary" : "Aspect primary";
    return { saved, preview, manual, label };
  }

  const inches = (n) => n.toFixed(2) + "″";
  const areaText = (n) => n.toFixed(2) + " in²";

  function panelPair(device, result) {
    if (device.physical_screens !== 2) return null;
    const horizontal = device.panel_arrangement === "side_by_side";
    const sides = horizontal ? ["left", "right"] : ["upper", "lower"];
    const active = result.panel && sides.includes(pick.layout) ? pick.layout : sides[0];
    const inches = db.panel_inches[device.id];
    const panels = sides.map((side, i) => {
      const fit = result.screen_fits?.[side];
      const px = fit?.panel || device.panels?.[side]?.px;
      if (!px) return null;
      // Without both diagonals, align the adjacent edges at equal height or width.
      const unit = inches?.[0] && inches[1] ? inches[i] / Math.hypot(...px) : 1 / px[horizontal ? 0 : 1];
      return {
        side,
        label: layoutNames[side].split(" ")[0],
        px,
        fit,
        selected: !result.screen_fits && side === active && Object.keys(result.views).length > 0,
        size: px.map((n) => n * unit),
      };
    });
    return panels.every(Boolean) ? panels : null;
  }

  function arrangePair(container, panels, frames) {
    const horizontal = panels[0].side === "left";
    const bounds = panels[0].size.map((n, i) =>
      i === (horizontal ? 0 : 1) ? (n + panels[1].size[i]) * 1.045 : Math.max(n, panels[1].size[i]),
    );
    container.classList.add("panel-pair");
    container.classList.toggle("side-by-side", horizontal);
    container.style.setProperty("--pair-ratio", bounds[0] / bounds[1]);
    frames.forEach((frame, i) => position(frame, panels[i].size, bounds));
    container.replaceChildren(...frames);
  }

  function panelMetrics(card, panels, current) {
    function row(label, value) {
      const line = el("small");
      line.className = "panel-row";
      line.append(el("span", label), ...panels.map((panel, i) => el("span", value(panel, i))));
      card.append(line);
    }
    function coverage(fit, key) {
      return pc(fillPct({ active: fit[key] }, { panel_px: fit.panel }));
    }
    row("Panel", (p) => p.label);
    row("Ratio", (p) => ratio(p.px));
    row("Aspect", (p) => (p.fit?.aspect ? coverage(p.fit, "aspect") : "—"));
    row("Integer", (p) => (p.fit?.integer ? p.fit.scale + "×\n" + coverage(p.fit, "integer") : "—"));
    row("Image", (_, i) => {
      const image = current?.images.find((image) => image.index === i);
      return image ? inches(image.inches) : "—";
    });
  }

  function showPanels(panels, alternatives, picker) {
    const preview = $("paired-preview");
    const stage = $("stage");
    const active = panels.find((p) => p.selected);
    const caption = $("panel-aspect");
    caption.replaceChildren();
    if (!active && ratio(panels[0].px) === ratio(panels[1].px)) {
      caption.textContent = ratio(panels[0].px) + " both panels";
    } else {
      for (const p of panels) {
        if (caption.childNodes.length) caption.append(" · ");
        caption.append(el(p.selected ? "strong" : "span", p.label + " " + ratio(p.px)));
      }
    }
    if (preview.childElementCount) {
      arrangePair(preview, panels, Array.from(preview.children));
      return;
    }
    preview.hidden = false;
    $("panel").hidden = !active;
    if (active)
      stage.setAttribute("aria-label", stage.getAttribute("aria-label") + ". " + layoutNames[active.side]);
    const frames = panels.map((p) => {
      const selectable = !p.selected && alternatives[p.side];
      const frame = el(selectable ? "button" : "span");
      frame.className = "paired-frame";
      if (p.selected) frame.append($("panel"));
      else {
        frame.classList.add("inactive-panel");
        frame.textContent = "Inactive";
        if (selectable) {
          stage.setAttribute("role", "group");
          frame.type = "button";
          frame.title = "Use " + layoutNames[p.side].toLowerCase();
          if (!active) frame.textContent = frame.title;
          else frame.setAttribute("aria-label", "Inactive · " + frame.title);
          frame.onclick = (event) => {
            picker.value = p.side;
            picker.onchange();
            if (!event.detail) preview.querySelector("button")?.focus({ preventScroll: true });
          };
        }
      }
      return frame;
    });
    arrangePair(preview, panels, frames);
  }

  function physicalSize(system, device, result, scaling) {
    const diagonals = db.panel_inches[device.id];
    const images = [];
    function measure(label, size, panel, index = 0) {
      const diagonal = diagonals?.[index];
      if (!size || !panel || !diagonal) return;
      const ppi = Math.hypot(...panel) / diagonal;
      const [w, h] = visibleSize(size, panel).map((n) => n / ppi);
      images.push({ index, label, diagonal, ppi, w, h, inches: Math.hypot(w, h), area: w * h });
    }
    const view = result.views[viewForScaling(result.views, scaling)];
    const paired = result.screen_fits || view?.parts;
    const labels =
      system.mode?.layout === "side_by_side"
        ? ["Left", "Right"]
        : system.tv_output_panel
          ? ["TV frame", "GamePad"]
          : ["Upper", "Lower"];
    let coverage;
    let kind = "Visible image";
    if (result.screen_fits) {
      const sides = system.mode?.layout === "side_by_side" ? ["left", "right"] : ["upper", "lower"];
      if (!sides.some((side) => result.screen_fits[side]?.[scaling])) return null;
      sides.forEach((side, i) => {
        const fit = result.screen_fits[side];
        if (fit) measure(labels[i], fit[scaling], fit.panel, i);
      });
    } else if (view) {
      const panel = result.panel || device.panel_px;
      coverage = fillPct(view, { panel_px: panel }, result);
      if (view.parts) {
        view.parts.forEach((size, i) => measure(labels[i], size, panel));
      } else {
        let size = view.active;
        if (system.mode?.basis === "output" || view.frame_only) {
          kind = "Display frame";
          if (pick.contentAspect && pick.contentAspect !== "frame") {
            kind = "Example picture";
            size = pictureInFrame(size, pick.contentAspect);
            coverage = fillPct({ active: visibleSize(size, panel) }, { panel_px: panel });
          }
        }
        measure(kind, size, panel, result.panel && ["lower", "right"].includes(pick.layout) ? 1 : 0);
      }
    } else return null;
    // A partial pair has no comparable total. Never count the gap between images.
    const area =
      images.length === (paired ? 2 : 1) ? images.reduce((sum, image) => sum + image.area, 0) : null;
    return { images, area, coverage, view, kind };
  }

  function physicalDetails(size, separatePanels) {
    if (!size) return;
    const { images, area } = size;
    if (!images.length) {
      fact("Estimated image size", "Unavailable");
      return;
    }
    for (const [i, image] of images.entries()) {
      const { label, diagonal, ppi, w, h } = image;
      if (separatePanels || !i)
        fact(
          separatePanels ? label + " panel estimate" : "Panel estimate",
          inches(diagonal) + " · " + Math.round(ppi) + " PPI",
        );
      fact(label + " estimate", inches(image.inches) + " diagonal · " + areaText(image.area));
      fact(
        label + " dimensions",
        inches(w) + " × " + inches(h) + " · " + (w * 25.4).toFixed(1) + " × " + (h * 25.4).toFixed(1) + " mm",
      );
    }
    if (images.length > 1 || separatePanels)
      fact("Combined visible area", area == null ? "Unavailable" : areaText(area));
  }

  function sizeLine(scaling, size) {
    const whole = scaling === "integer";
    const view = size.view;
    const label = whole ? (view?.frame ? "Scanlines" : "Integer") : "Aspect";
    const scale = view?.scale ? " " + (view.scales?.join("×/") || view.scale) + "×" : "";
    const coverage = size.coverage == null ? "" : " · " + pc(size.coverage);
    const dimensions =
      size.area == null ? "Size unavailable" : size.images.map((image) => inches(image.inches)).join(" / ");
    const line = el("small", label + scale + coverage + " · " + dimensions);
    line.className = "size-line";
    if (scaling === pick.scaling) line.classList.add("current-size");
    return line;
  }

  function renderFleet(s, steps) {
    const oldFocus = document.activeElement?.dataset.device;
    $("crop-options").hidden = !steps.size;
    $("crop-enabled").checked = pick.cropEnabled;
    $("crop-limit").disabled = !pick.cropEnabled;
    if (document.activeElement !== $("crop-limit")) $("crop-limit").value = pick.cropLimit;
    const excluded = excludedSystems.has(s.id);
    const placements = comparePlacements(s, steps);
    const changed = placements && placements.saved.first !== placements.preview.first;
    const status = $("comparison-status");
    const name = (id) => db.devices.find((d) => d.id === id)?.name || "Unmapped";
    const messages = [];
    if (excluded) messages.push("Excluded from the current system set.");
    if (changed) {
      messages.push(
        (excluded ? "If included" : "My handhelds") +
          " · " +
          name(placements.saved.first) +
          " → " +
          placements.label +
          " · " +
          name(placements.preview.first),
      );
    } else if (placements && !placements.saved.first) {
      messages.push(
        excluded
          ? "This mode would be unplaced if included."
          : "This mode is unmapped in My handhelds and in this preview.",
      );
    } else if (excluded && placements) {
      messages.push("Potential placements show where this mode would fit if included.");
    }
    status.textContent = messages.join(" ");
    const sizes = new Map();
    const areas = [];
    for (const device of db.devices) {
      const result = s.results[device.id];
      const pair = {
        aspect: physicalSize(s, device, result, "aspect"),
        integer: physicalSize(s, device, result, "integer"),
      };
      sizes.set(device.id, pair);
      const area = pair[pick.scaling]?.area;
      if (area) areas.push(area);
    }
    const largest = areas.length > 1 ? Math.max(...areas) : 0;
    physicalDetails(sizes.get(pick.device)[pick.scaling], !!s.results[pick.device].screen_fits);
    $("devices").replaceChildren();
    for (const device of db.devices) {
      const r = s.results[device.id],
        d = r.panel ? { ...device, panel_px: r.panel } : device,
        v = r.views[viewForScaling(r.views)],
        selected = pick.device === d.id;
      const b = actionButton("", selected, () => selectHandheld(d.id));
      b.className = "card";
      b.dataset.device = d.id;
      const wrap = el("span"),
        mini = el("span"),
        picture = el("i");
      wrap.className = "mini-wrap";
      mini.className = "mini";
      if (d.panel_px) mini.style.setProperty("--ratio", d.panel_px[0] / d.panel_px[1]);
      const output = s.mode?.basis === "output";
      const frameOnly = v && (output || v.frame_only);
      const example = frameOnly ? pictureInFrame(v.active, pick.contentAspect) : null;
      if (v) {
        position(picture, visibleSize(example || v.active, d.panel_px), d.panel_px);
        if (v.parts) {
          picture.className = "mini-pair " + (pick.layout === "stacked" ? "stacked" : "tiled");
          for (const size of v.parts) {
            const part = el("span");
            position(part, size, v.active);
            picture.append(part);
          }
        }
      } else {
        picture.hidden = true;
      }
      mini.append(picture);
      const panels = panelPair(device, r);
      if (panels) {
        const group = el("span");
        const frames = panels.map((p) => {
          if (p.selected) return mini;
          const frame = el("span");
          frame.className = "mini";
          if (p.fit) {
            const image = el("i");
            position(image, p.fit[pick.scaling], p.px);
            frame.append(image);
          } else frame.classList.add("inactive-panel");
          return frame;
        });
        arrangePair(group, panels, frames);
        wrap.append(group);
      } else wrap.append(mini);
      b.append(wrap, el("b", d.name));
      const pair = sizes.get(d.id);
      const current = pair[pick.scaling];
      if (pair.aspect || pair.integer) {
        if (panels && r.screen_fits) panelMetrics(b, panels, current);
        else {
          const active = panels?.find((p) => p.selected);
          if (active) {
            const diagonal = db.panel_inches[d.id]?.[panels.indexOf(active)];
            b.append(
              el(
                "small",
                [layoutNames[active.side], ratio(active.px), diagonal && inches(diagonal)]
                  .filter(Boolean)
                  .join(" · "),
              ),
            );
          }
          if (pair.aspect?.kind && pair.aspect.kind !== "Visible image")
            b.append(el("small", pair.aspect.kind));
          else if (!active && current?.images.length)
            b.append(el("small", inches(current.images[0].diagonal) + " panel"));
          for (const [scaling, size] of Object.entries(pair)) {
            if (size) b.append(sizeLine(scaling, size));
          }
        }
        if (!pair.integer) b.append(el("small", r.lcd ? "Segmented LCD" : "No integer fit"));
        if (largest && current?.area && Math.abs(current.area - largest) < 1e-9) {
          const badge = el("span", "◇ Largest image · " + areaText(current.area));
          badge.className = "placement-role largest-image";
          b.append(badge);
        } else if (current?.area) b.append(el("small", "Visible area · " + areaText(current.area)));
      } else b.append(el("small", screenStatus(s, d, r.gate)));
      const role = placements?.saved.states[d.id];
      if (role === "primary" || (role === "secondary" && mapping.placement !== "single")) {
        const label = excluded
          ? role === "primary"
            ? "★ Potential primary"
            : "◎ Potential also fits"
          : role === "primary"
            ? "★ Primary"
            : "◎ Also fits";
        const badge = el(
          "span",
          label + (role === "primary" && placements.manual === d.id ? " · manual" : ""),
        );
        if (role === "primary" && placements.manual === d.id) badge.append(manualPrimaryPin());
        const layout = placements.saved.layouts?.[d.id];
        if (layout) badge.append(" · " + layoutNames[layout]);
        const emphasis = placements.saved.emphases?.[d.id];
        if (emphasis && mapping.screenEmphasis !== "equal") badge.append(" · " + emphasisLabels[emphasis]);
        badge.className = "placement-role";
        b.append(badge);
      }
      if (changed && placements.preview.first === d.id) {
        const badge = el("span", "☆ " + placements.label);
        badge.className = "placement-role preview-role";
        b.append(badge);
      }
      const step = steps.get(d.id);
      if (step && pick.cropEnabled) {
        const detail = step.cost ? cropThreshold(step) + " crop per edge" : "border trim only";
        b.append(el("small", step.scale + "× · " + detail + (step.applied ? " · applied" : "")));
      }
      $("devices").append(b);
      if (oldFocus === d.id) b.focus({ preventScroll: true });
    }
  }
  const profileNames = {
    "esde-android": "Android",
    "esde-linux": "Linux desktop",
    "esde-linuxarm": "Linux AArch64",
    "esde-haiku": "Haiku",
    "esde-unix": "FreeBSD",
    "esde-macos": "macOS",
    "esde-windows": "Windows",
  };
  function renderEvidence(s, d) {
    $("evidence-context").textContent = s.name + " · " + d.name;
    const mappingRow = db.mapping_rows?.[s.id];
    const gameNote = [mappingRow?.game_note, mappingRow?.devices[d.id]?.trigger_note]
      .filter(Boolean)
      .join(" ");
    $("control-notes").hidden = !gameNote;
    $("control-notes").querySelector("p").textContent = gameNote;
    const observations = db.routes.filter((r) => r.entity === s.id);
    for (const [profile, labels] of Object.entries(s.launchers || s.arcade_launchers || {})) {
      for (const label of labels) {
        observations.push({
          frontend_profile: profile,
          frontend_route: "listed",
          form: label.endsWith(" (Standalone)") ? "standalone" : "libretro_core",
          launcher_label: label,
        });
      }
    }
    const profiles = [...new Set(observations.map((r) => r.frontend_profile))];
    const profile =
      pick.profile ??
      (d.frontend === "ES-DE" && d.os === "Android" && profiles.includes("esde-android")
        ? "esde-android"
        : "");
    const fromProfile = observations.filter((r) => r.frontend_profile === profile);
    const routeBox = $("routes");
    routeBox.replaceChildren();
    $("routes-note").textContent = profiles.length
      ? d.frontend === "ES-DE" && d.os === "Android"
        ? "ES-DE configuration records document available launch commands. Installed builds and gameplay are unverified."
        : "This handheld’s installed launcher is unaudited. Explore ES-DE’s upstream profiles below."
      : "No launcher observations for this selection are included in this comparison.";
    if (profiles.length) {
      const label = el("label", "ES-DE source profile");
      label.className = "field route-field";
      const select = el("select");
      select.id = "profile";
      select.append(new Option("Select profile", ""));
      for (const p of profiles) select.append(new Option(profileNames[p] || p, p));
      select.value = profile;
      select.onchange = () => {
        pick.profile = select.value;
        remember();
        renderEvidence(s, d);
        $("profile").focus({ preventScroll: true });
      };
      label.append(select);
      routeBox.append(label);
      for (const [form, title] of [
        ["libretro_core", "RetroArch core routes"],
        ["standalone", "Standalone launch routes"],
      ]) {
        const group = fromProfile.filter((r) => r.form === form),
          listed = group.filter((r) => r.frontend_route === "listed");
        if (!group.length) continue;
        const details = el("details");
        details.append(el("summary", title + " · " + listed.length + " listed"));
        if (listed.length) details.append(el("p", listed.map((r) => r.launcher_label).join(", ")));
        const other = group.filter((r) => r.frontend_route !== "listed");
        if (other.length)
          details.append(
            el("p", other.map((r) => r.lookup_label + " (" + r.frontend_route + ")").join(", ")),
          );
        routeBox.append(details);
      }
    }
    if (s.arcade_launchers && db.editable_collection) {
      const link = el("a", "Arcade emulation and set compatibility");
      link.href = "arcade.html";
      routeBox.append(link);
    }
    $("checks").textContent =
      "The manufacturer or board definition supplies the panel dimensions. On-device controls and performance still need a gameplay test.";
    const ids = [
      ...new Set([...s.evidence, ...d.evidence, ...(profile ? [profile] : [])].map((x) => x.split("#")[0])),
    ];
    $("sources").replaceChildren();
    if (s.driver_url) {
      const link = el("a", "MAME machine definition");
      link.href = s.driver_url;
      const li = el("li");
      li.append(link);
      $("sources").append(li);
    }
    for (const key of ids) {
      const ref = db.sources[key];
      if (!ref) continue;
      const li = el("li"),
        desc =
          ref.description || (profileNames[key] ? "ES-DE · " + profileNames[key] : "") || ref.path || key;
      if (ref.url && /^https?:\/\//.test(ref.url)) {
        const a = el("a", desc);
        a.href = ref.url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        li.append(a);
      } else li.textContent = desc;
      $("sources").append(li);
    }
  }
  function appendScreen(container, label) {
    if (pick.testGrid) {
      container.append($("active").querySelector(".grid-art").cloneNode(true));
    } else {
      const art = $("landscape").cloneNode(false);
      art.removeAttribute("id");
      art.getContext("2d").drawImage($("landscape"), 0, 0);
      container.append(art);
    }
    container.append(el("b", label));
  }
  function renderPaired(fits, d, system) {
    const preview = $("paired-preview");
    const lcdInteger = system.mode?.layout && pick.scaling === "integer";
    $("detail-list").replaceChildren();
    $("views").replaceChildren();
    const descriptions = [];
    let visibleScreens = 0;
    const sideBySide = system.mode?.layout === "side_by_side";
    const labels = sideBySide
      ? { left: "Left", right: "Right" }
      : system.tv_output_panel
        ? { upper: "TV", lower: "GamePad" }
        : { upper: "Upper", lower: "Lower" };
    for (const [side, label] of Object.entries(labels)) {
      const fit = fits[side];
      const metric = side === "upper" || side === "left" ? "metric-a" : "metric-b";
      $(metric + "-label").textContent = label + (fit?.output_dar ? " frame · px" : " picture · px");
      if (!fit) {
        $(metric).textContent = "Unknown";
        fact(label + " panel", "Dimensions unknown");
        preview.append(el("span", label + " panel unknown"));
        continue;
      }
      const image = pick.scaling === "integer" ? fit.integer : fit.aspect;
      const frame = el("span");
      frame.className = "paired-frame";
      frame.style.aspectRatio = fit.panel.join("/");
      const active = el("span");
      active.className = "paired-active";
      position(active, image, fit.panel);
      if (!active.hidden) {
        appendScreen(active, label);
        visibleScreens++;
      }
      $(metric).textContent = image ? px(image) : lcdInteger ? "Undefined" : "No fit";
      frame.append(active);
      preview.append(frame);
      const bounds = image
        ? px(image) + " px"
        : fit.source_dar
          ? "integer scaling undefined"
          : fit.scale == null
            ? "source resolution unknown"
            : "no integer fit";
      descriptions.push(label + " " + bounds);
      if (fit.output_dar) {
        fact(label + " output aspect", fit.output_dar.join(":"));
      }
      const source = fit.source_dar ? fit.source_dar.join(":") + " LCD" : px(fit.source);
      fact(label + " source → panel", source + " → " + px(fit.panel) + " px");
      fact(label + " aspect fit", px(fit.aspect) + " px");
      fact(
        label + " integer scale",
        fit.scale
          ? fit.scale + "× · " + px(fit.integer) + " px"
          : fit.source_dar
            ? "Undefined for segmented LCDs"
            : "Does not fit",
      );
    }
    for (const [key, label] of [
      ["aspect", "Aspect fit"],
      ["integer", "Integer scale"],
    ]) {
      if (system.mode?.layout && key === "integer") continue;
      const button = actionButton(label, pick.scaling === key, () => {
        pick.scaling = key;
        render();
        $("views").querySelector('[aria-pressed="true"]').focus({ preventScroll: true });
      });
      $("views").append(button);
    }
    $("pattern").hidden = !visibleScreens;
    const sample = pick.testGrid ? "Calibration grid" : "Illustration";
    $("stage").setAttribute(
      "aria-label",
      [d.name, visibleScreens && sample, ...descriptions].filter(Boolean).join(". "),
    );
    $("diagram-caption").textContent = lcdInteger
      ? "Integer scaling is undefined for segmented LCDs."
      : !visibleScreens
        ? "No picture available at this scale"
        : system.tv_output_panel
          ? sample + " · TV and GamePad"
          : sample + " · " + (visibleScreens === 1 ? "one screen available" : "both screens");
    $("result-note").textContent = system.mode?.layout
      ? system.display_note
      : system.tv_output_panel
        ? system.mode?.note || system.display_note
        : "Standard 2D layout. Touch routing, emulator speed and internal rendering resolution depend on the software.";
  }
  function renderBalance(balance, position) {
    const slider = $("preview-emphasis");
    const integer = pick.scaling === "integer";
    const chosen = balance.sample(pick.scaling, position);
    const stops = balance.integerStops.map((stop) => stop.at);
    const marks = integer ? stops : balance.aspectMarks;
    slider.disabled = integer ? stops.length < 2 : !balance.enabledAspect;
    slider.value = chosen?.at ?? 50;
    const value = chosen
      ? chosen.scales.map((n, i) => (i === 0 ? "Upper " : "Lower ") + Number(n.toFixed(3)) + "×").join(" · ")
      : "No integer fit";
    slider.setAttribute("aria-valuetext", value);
    $("balance-value").textContent = value;
    $("balance-hint").textContent = !chosen
      ? "Both screens need room for 1×."
      : slider.disabled
        ? "Equal scale is the only layout at this size."
        : integer
          ? "Each stop is a whole-number scale pair."
          : marks.length
            ? "Notches mark whole-number scales on both screens."
            : "No exact integer pairs along this range.";
    const ticks = marks.map((at) => {
      const tick = el("i");
      tick.style.left = at + "%";
      return tick;
    });
    $("balance-marks").replaceChildren(...ticks);
    const update = (at) => {
      pick.balance = Math.max(0, Math.min(100, at));
      render();
    };
    slider.oninput = () => {
      const at = slider.valueAsNumber;
      const snap = integer
        ? balance.sample("integer", at).at
        : [50, ...marks].find((p) => Math.abs(p - at) < 0.5);
      update(snap ?? at);
    };
    slider.onkeydown = (event) => {
      const direction = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1 }[event.key];
      if (!direction && !["Home", "End"].includes(event.key)) return;
      event.preventDefault();
      if (event.key === "Home" || event.key === "End") {
        const edge = event.key === "Home" ? 0 : 100;
        update(integer ? balance.sample("integer", edge).at : edge);
      } else if (integer) {
        const i = stops.indexOf(chosen.at);
        update(stops[Math.max(0, Math.min(stops.length - 1, i + direction))]);
      } else {
        const at = slider.valueAsNumber;
        const next = at + direction * (event.shiftKey ? 10 : 1);
        const crossed = [50, ...marks].filter(
          (p) => (p - at) * direction > 1e-7 && (next - p) * direction >= 0,
        );
        update(crossed.sort((a, b) => direction * (a - b))[0] ?? next);
      }
    };
    $("balance-reset").disabled = pick.balance === null;
    $("balance-reset").textContent = mapping ? "Use mapping setting" : "Reset to equal";
    $("balance-reset").onclick = () => {
      pick.balance = null;
      render();
    };
  }
  function render() {
    const base = db.systems.find((x) => x.id === pick.system),
      device = db.devices.find((x) => x.id === pick.device);
    handheldPicker.value = device.id;
    if (db.devices.length > 1)
      handheldPosition.textContent = handheldPicker.selectedIndex + 1 + " of " + db.devices.length;
    const variants = [base, ...base.alternate_modes];
    const selected = variants[pick.sourceMode] || base;
    const s = { ...base, mode: selected.mode, results: { ...selected.results } };
    if (s.mode?.layout) {
      s.screens = s.mode.layout === "single" ? 1 : 2;
      s.screen_requirement = {
        single: "One physical screen",
        stacked: "Two stacked physical screens",
        side_by_side: "Two side-by-side physical screens",
      }[s.mode.layout];
    }
    const alternatives = selected.results[device.id].fallbacks || {};
    const layout = Object.hasOwn(alternatives, pick.layout) ? pick.layout : "";
    const alt = alternatives[layout];
    const d = alt ? { ...device, panel_px: alt.panel } : device;
    const picker = $("playback-layout");
    $("layout-field").hidden = !Object.keys(alternatives).length;
    picker.replaceChildren(
      new Option("Default physical layout", ""),
      ...Object.keys(alternatives).map((key) => new Option(layoutNames[key], key)),
    );
    picker.value = layout;
    picker.onchange = () => {
      pick.layout = picker.value;
      pick.systemLayouts[pick.system] = pick.layout;
      render();
    };
    $("emphasis-field").hidden = !alt?.emphases;
    const savedEmphasis = mapping?.screenEmphasis || "equal";
    if (Object.hasOwn(layoutNames, pick.layout)) {
      for (const [id, result] of Object.entries(selected.results)) {
        const fallback = result.fallbacks?.[pick.layout];
        if (!fallback) continue;
        const reason = layoutNames[pick.layout] + " fallback";
        s.results[id] = { ...fallback, gate: "pass", reason };
        if (!fallback.emphases) continue;

        const measure = db.mapping_rows?.[s.id]?.devices[id]?.fallbacks?.[pick.sourceMode]?.[pick.layout];
        const balance = screenBalance(fallback, s.screen_pixels, pick.layout);
        function positionFor(scaling) {
          if (pick.balance !== null) return pick.balance;
          const side = measure ? selectedEmphasis(measure, { ...mapping, scaling }) : savedEmphasis;
          return balance.mappingPosition(side, scaling);
        }
        const position = positionFor(pick.scaling);
        if (id === device.id) renderBalance(balance, position);
        const aspect = balance.geometry("aspect", positionFor("aspect"));
        const integer = balance.geometry("integer", positionFor("integer"));
        const views = { "Aspect fit": aspect.view };
        if (integer) views["Integer scale"] = integer.view;
        const composed = {
          ...fallback,
          views,
          gate: "pass",
          shape: aspect.view.active,
          aspect_coverage: aspect.coverage,
          reason,
        };
        // Preserve the exact source ratio and mapping rules until the user moves the slider.
        if (pick.balance === null) {
          const inherited = measure
            ? selectedEmphasis(measure, { ...mapping, scaling: "aspect" })
            : savedEmphasis;
          composed.shape = (fallback.emphases[inherited] || fallback).shape;
        } else if (measure && pick.balance > 0 && pick.balance < 100) {
          const [w, h] = fallback.panel;
          const matchesPanel = Math.abs(aspect.shape[0] * h - aspect.shape[1] * w) < 1e-6;
          composed.balanceMeasure = {
            source: matchesPanel
              ? measure.target
              : ratio(aspect.view.active) === measure.target
                ? "Custom screen layout"
                : ratio(aspect.view.active),
            target: measure.target,
            aspect_coverage: aspect.coverage,
            pixels: aspect.view.pixels,
            scale: integer?.view.scale || 0,
            scales: integer?.view.scales,
            integer_coverage: integer?.coverage ?? null,
          };
        }
        s.results[id] = composed;
      }
    }
    const steps = previewIntegerSteps(s);
    const crop = steps.get(d.id);
    const sourceSelect = $("source-mode");
    if (sourceSelect.dataset.system !== s.id) {
      sourceSelect.replaceChildren();
      if (variants.length > 1) {
        const groups = new Map();
        variants.forEach(({ mode }, i) => {
          const aspect =
            (mode.layout && mode.layout !== "single" ? "Paired " : "") + mode.display_dar.join(":");
          if (!groups.has(aspect)) {
            const group = el("optgroup");
            group.label = aspect + " display";
            groups.set(aspect, group);
            sourceSelect.append(group);
          }
          groups.get(aspect).append(new Option(mode.mode, String(i)));
        });
      }
      sourceSelect.dataset.system = s.id;
    }
    $("source-mode-field").hidden = variants.length < 2;
    sourceSelect.value = String(pick.sourceMode);
    sourceSelect.onchange = () => {
      pick.sourceMode = Number(sourceSelect.value);
      render();
    };
    const r = s.results[d.id],
      vkeys = Object.keys(r.views);
    const viewKey = viewForScaling(r.views);
    const view = r.views[viewKey],
      frameOnly = !!view?.frame_only,
      excluded = r.gate === "excluded",
      panel = d.panel_px;
    const output = s.mode?.basis === "output";
    const boundary = output || frameOnly;
    const contentSelect = $("content-aspect");
    $("content-field").hidden = !boundary || !view;
    contentSelect.value = pick.contentAspect;
    contentSelect.onchange = () => {
      pick.contentAspect = contentSelect.value;
      render();
    };
    const picture = boundary && view ? pictureInFrame(view.active, pick.contentAspect) : null;
    const assignment = db.assignments.find((a) => a.entity === s.id && a.device === d.id);
    const researchLink = $("system-research");
    if (researchLink) researchLink.hash = s.id;
    $("device-name").textContent = d.name;
    $("device-os").textContent = d.os + (d.frontend ? " · " + d.frontend : "");
    $("mode").textContent = s.name + (s.mode && variants.length === 1 ? " · " + s.mode.mode : "");
    const candidateLabels = {
      primary: "Primary",
      secondary: "Overlap",
      conditional: "Conditional",
      unranked: "Candidate · primary open",
      equivalent: "Equal fit",
      test_lead: "To test",
      first_try: "Try first",
      trial_option: "Alternate trial",
    };
    $("status").textContent = screenStatus(s, d, r.gate);
    $("status").classList.toggle("excluded", excluded);
    $("assignment").hidden = !assignment;
    const assignmentLabel = candidateLabels[assignment?.proposed_state];
    $("assignment").querySelector("summary").textContent = assignmentLabel
      ? "Assignment review · " + assignmentLabel
      : "Assignment reason";
    $("assignment-reason").textContent = assignment?.review_reason || assignment?.rationale || "";
    $("panel").style.setProperty("--ratio", panel ? panel[0] / panel[1] : 1);
    $("panel-aspect").textContent = panel ? ratio(panel) + " panel" : "Panel geometry unknown";
    $("panel").classList.toggle("crop-preview", !!crop?.applied);
    position($("aperture"), boundary ? view?.active : view?.frame, panel);
    position($("active"), boundary ? picture : view?.active, panel);
    $("gate-icon").hidden = !!view;
    $("gate-icon").textContent = excluded
      ? "×"
      : s.raster_example
        ? "Raster known"
        : s.kind === "runtime" || s.kind === "engine" || s.kind === "interpreter"
          ? "By game"
          : s.per_title
            ? "By title"
            : "See details";
    $("gate-icon").classList.toggle("text-label", !excluded);
    $("pattern").hidden = !view || (boundary && !picture);
    const screenRequirement =
      s.screens == null ? "Unknown" : s.screens + " physical screen" + (s.screens === 1 ? "" : "s");
    const ruleLabel = s.screen_count_is_policy ? "Collection rule · " : "";
    const illustration = pick.testGrid ? "Calibration grid" : "Illustrative image";
    $("diagram-caption").textContent = excluded
      ? ruleLabel + screenRequirement + " required"
      : boundary
        ? picture
          ? illustration +
            " · " +
            (pick.contentAspect === "frame"
              ? "fills the reference frame"
              : pick.contentAspect + " inside the reference frame")
          : "Frame outline · game picture unknown"
        : view?.frame
          ? illustration + " · dashed line shows CRT frame"
          : view
            ? illustration
            : !panel
              ? "Handheld panel dimensions unavailable"
              : s.per_title
                ? "Select a specific model to establish its screen shape"
                : "Preview unavailable · original picture shape unknown";
    if (pick.cropEnabled && crop) {
      const detail = crop.cost ? cropThreshold(crop) + " crop per edge" : "border trim only";
      $("diagram-caption").textContent =
        illustration +
        " · " +
        view.scale +
        "× · " +
        (crop.applied ? detail : crop.scale + "× needs " + detail);
    }
    $("stage").setAttribute(
      "aria-label",
      d.name +
        ", " +
        px(panel) +
        " panel. " +
        (view
          ? px(view.active) + (boundary ? " display frame." : " active image.")
          : $("diagram-caption").textContent),
    );
    $("metric-a").textContent = view ? pc(fillPct(view, d, r)) : (d.physical_screens ?? "Unknown");
    $("metric-a-label").textContent = view
      ? boundary
        ? "Panel used by frame"
        : "Panel area used"
      : "Physical screens available";
    $("metric-b").textContent = view
      ? view.scale != null
        ? view.pixel_block
          ? view.pixel_block.join(" × ")
          : view.scales
            ? view.scales.join("× / ") + "×"
            : view.scale + "×"
        : view.frame
          ? ratio(s.mode.display_dar)
          : ratio(r.shape || s.mode?.active_dar || s.mode?.display_dar || s.frame_dar)
      : (s.screens ?? s.screen_requirement);
    $("metric-b-label").textContent = view
      ? view.scale != null
        ? view.frame
          ? "Whole scanline scale"
          : view.pixel_block
            ? "Target pixels per source pixel"
            : output
              ? "Output integer scale"
              : "Integer scale"
        : view.frame || boundary
          ? "Frame aspect"
          : "Active aspect"
      : "Physical screens required";
    $("detail-list").replaceChildren();
    fact("Device panel", px(panel) + " px");
    if (view) {
      fact(boundary ? "Display frame" : "Active image", px(view.active) + " px");
      if (crop?.applied) fact("Visible on panel", px(visibleSize(view.active, panel)) + " px");
      if (view.frame) fact("CRT reference frame", px(view.frame) + " px");
      if (s.mode?.raster_px) fact(s.mode.raster_kind || "Original raster", px(s.mode.raster_px) + " px");
      if (view.output_setting) fact("Emulator output used", view.output_setting);
      if (s.mode?.scan)
        fact(
          "Output timing",
          s.mode.output_lines + " lines · " + s.mode.scan + " · " + s.mode.rate_class_hz + " Hz class",
        );
      if (s.mode?.par)
        fact(
          output ? "Output pixel aspect · frame aspect" : "Pixel aspect · active aspect",
          s.mode.par.join(":") + " PAR · " + s.mode.active_dar.join(":") + " DAR",
        );
      const proportional = r.views["Aspect fit"];
      const integral = r.views["Integer scale"];
      if (proportional && !integral)
        fact("Exact integer fit", r.lcd ? "Undefined for segmented LCDs" : "Does not fit this panel");
      if (proportional && s.mode?.active_px && !proportional.parts) {
        const factors = proportional.active.map((n, i) => Number((n / s.mode.active_px[i]).toFixed(3)) + "×");
        fact(
          output ? "Aspect-fit output scale" : "Aspect-fit scale",
          factors[0] === factors[1] ? factors[0] : factors.join(" horizontally · ") + " vertically",
        );
      }
      if (boundary) {
        fact("Game rendering and pixel scale", "Unknown for this title");
        if (picture && pick.contentAspect !== "frame") {
          const bars =
            picture[0] < view.active[0]
              ? "pillarboxed"
              : picture[1] < view.active[1]
                ? "letterboxed"
                : "fills frame";
          fact(
            "Illustrative picture",
            px(picture) +
              " px · " +
              bars +
              " · " +
              pc(fillPct({ active: visibleSize(picture, panel) }, d)) +
              " of panel",
          );
        }
      }
      if (r.same_geometry_as?.length)
        fact(
          "Same pixel geometry",
          db.devices
            .filter((other) => r.same_geometry_as.includes(other.id))
            .map((other) => other.name)
            .join(", "),
        );
    } else fact(s.screen_count_is_policy ? "Collection rule" : "Screen check", screenStatus(s, d, r.gate));
    if (s.raster_example && !s.mode) fact("MAME driver example", s.raster_example);
    if (s.display_note) fact("Original display", s.display_note);
    const oldView = document.activeElement?.dataset.view;
    $("views").replaceChildren();
    for (const key of vkeys) {
      const scaling = r.views[key].scale == null ? "aspect" : "integer";
      const label = scaling === "aspect" ? "Aspect fit" : "Integer scale";
      const b = actionButton(label, key === viewKey, () => {
        pick.scaling = scaling;
        render();
      });
      b.dataset.view = key;
      $("views").append(b);
      if (oldView === key) b.focus({ preventScroll: true });
    }
    $("result-note").textContent =
      r.reason ||
      (excluded
        ? "This handheld has too few physical displays for the selected system."
        : s.mode?.note
          ? s.mode.note
          : frameOnly
            ? "Fit of the selected monitor shape. Active picture, pixel aspect and overscan depend on the source mode."
            : !view
              ? !panel
                ? "Target panel dimensions are unknown."
                : s.display_note || "The catalog has no reference viewport for this selection."
              : view.frame
                ? "Border is included in the " +
                  ratio(s.mode.display_dar) +
                  " reference frame. Actual CRT overscan varies."
                : viewKey === "Integer scale"
                  ? "Whole source pixels, centered with no crop."
                  : "Aspect fit fills the largest available rectangle.");
    if (crop?.applied)
      $("result-note").textContent = "Coverage counts the portion of the scaled image visible on the panel.";
    if (pick.scaling === "integer" && !view && !excluded && vkeys.length) {
      const issue = r.lcd
        ? "Segmented LCDs have no native pixel grid for integer scaling."
        : Object.values(r.views).some((v) => v.frame_only)
          ? "Source resolution unknown."
          : "Minimum aspect-correct 1× fit exceeds panel dimensions.";
      $("result-note").textContent = issue;
      $("diagram-caption").textContent = issue;
      $("gate-icon").textContent = "No integer fit";
    }
    const stage = $("stage");
    stage.setAttribute("role", "img");
    if ($("panel").parentElement !== stage) stage.append($("panel"));
    $("paired-preview").replaceChildren();
    $("panel").hidden = !!r.screen_fits;
    $("paired-preview").hidden = !r.screen_fits;
    if (r.screen_fits) renderPaired(r.screen_fits, d, s);
    const stylus = s.screen_pixels?.upper && s.screen_pixels?.lower && d.ds_stylus;
    if (stylus && (view?.parts || r.screen_fits)) fact("Lower-screen input", stylus);
    $("panel").querySelector(".composed-pictures")?.remove();
    if (view?.parts) {
      const stack = pick.layout === "stacked";
      const pictures = el("div");
      pictures.className = "composed-pictures " + (stack ? "stacked" : "tiled");
      position(pictures, view.active, panel);
      $("active").hidden = true;
      $("pattern").hidden = pictures.hidden;
      const labels = s.mode?.layout === "side_by_side" ? ["Left", "Right"] : ["Upper", "Lower"];
      view.parts.forEach((size, i) => {
        const rect = el("span");
        position(rect, size, view.active);
        if (!rect.hidden) appendScreen(rect, labels[i]);
        pictures.append(rect);
        fact(
          labels[i] + " picture",
          px(size) + " px" + (view.scale ? " · " + (view.scales?.[i] || view.scale) + "×" : ""),
        );
      });
      $("panel").append(pictures);
      $("diagram-caption").textContent = layoutNames[pick.layout] + (pick.testGrid ? " · Grid" : " · Image");
      $("stage").setAttribute(
        "aria-label",
        d.name +
          ". " +
          illustration +
          ". " +
          layoutNames[pick.layout] +
          " on one panel. " +
          view.parts.map(px).join(" and "),
      );
    } else if (r.reason && !(alt && !view)) $("diagram-caption").textContent = r.reason;
    if (alt && s.mode?.layout && view)
      $("result-note").textContent =
        "Game & Watch LCD playfields. Repositioning requires separate screen views, such as MAME artwork layouts.";
    const panels = panelPair(device, r);
    if (panels) showPanels(panels, alternatives, picker);
    renderFleet(s, steps);
    renderEvidence(s, d);
    remember();
  }
  $("crop-enabled").onchange = () => {
    pick.cropEnabled = $("crop-enabled").checked;
    render();
  };
  function updateCropLimit() {
    const input = $("crop-limit");
    if (input.value && input.validity.valid && pick.cropLimit !== input.valueAsNumber) {
      pick.cropLimit = input.valueAsNumber;
      render();
    }
  }
  $("crop-limit").oninput = updateCropLimit;
  $("crop-limit").onchange = () => {
    updateCropLimit();
    $("crop-limit").value = pick.cropLimit;
  };
  $("crop-limit").onblur = () => {
    $("crop-limit").value = pick.cropLimit;
  };
  if (db.mapping_rows) {
    function refreshPlacements() {
      excludedSystems = SystemSelection.read(db.mapping_rows);
      mapping = readMappingSettings(db.mapping_rows);
      render();
    }
    SystemSelection.onChange(refreshPlacements);
    window.addEventListener("storage", (event) => {
      if (event.key === MapperState.keys.mapping) refreshPlacements();
    });
  }
  render();
  document.getElementById("explorer").replaceChildren(explorer);
  if (collectionWarning) document.getElementById("explorer").prepend(collectionWarning);

  function setupSystemPicker() {
    const picker = $("system-picker");
    const input = $("system");
    const list = $("system-options");
    const popup = $("system-popup");
    const empty = $("system-empty");
    const count = $("system-count");
    const toggle = $("system-toggle");

    function normalize(text) {
      return text
        .normalize("NFKD")
        .toLowerCase()
        .replace(/\p{M}/gu, "")
        .replace(/\+/g, " plus ")
        .replace(/[^\p{L}\p{N}]+/gu, " ")
        .trim();
    }

    const entries = db.systems
      .map((system) => {
        const terms = [system.name, system.id, ...(system.name_aliases || []), ...system.folder_aliases];
        return {
          system,
          group: kindNames[system.kind] || system.kind,
          terms: Array.from(new Set(terms.map(normalize))),
        };
      })
      .sort((a, b) => a.system.name.localeCompare(b.system.name, "en"));
    let options = [];
    let active = -1;

    function rank(entry, query) {
      if (entry.terms.includes(query)) return 0;
      if (entry.terms.some((term) => term.startsWith(query))) return 1;
      if (entry.terms.some((term) => term.includes(query))) return 2;
      return Infinity;
    }

    function highlight(index, center = false) {
      if (active >= 0) options[active].setAttribute("aria-selected", "false");
      active = index;
      if (index < 0) {
        input.removeAttribute("aria-activedescendant");
        return;
      }
      const option = options[index];
      option.setAttribute("aria-selected", "true");
      input.setAttribute("aria-activedescendant", option.id);
      const rect = option.getBoundingClientRect();
      const bounds = popup.getBoundingClientRect();
      if (center) popup.scrollTop += (rect.top + rect.bottom - bounds.top - bounds.bottom) / 2;
      else if (rect.top < bounds.top) popup.scrollTop += rect.top - bounds.top;
      else if (rect.bottom > bounds.bottom) popup.scrollTop += rect.bottom - bounds.bottom;
    }

    function showResults(text) {
      const query = normalize(text);
      const browsing = !text.trim();
      let matches;
      if (browsing) {
        matches = entries.toSorted((a, b) => a.group.localeCompare(b.group, "en"));
      } else {
        matches = query
          ? entries
              .map((entry) => ({ entry, score: rank(entry, query) }))
              .filter((match) => Number.isFinite(match.score))
              .sort((a, b) => a.score - b.score)
              .map((match) => match.entry)
          : [];
      }

      highlight(-1);
      options = [];
      const items = document.createDocumentFragment();
      let groupName;
      let parent = items;
      for (const { system, group } of matches) {
        if (browsing && group !== groupName) {
          parent = el("div");
          parent.setAttribute("role", "group");
          parent.setAttribute("aria-label", group);
          const heading = el("div", group);
          heading.className = "picker-heading";
          heading.setAttribute("aria-hidden", "true");
          parent.append(heading);
          items.append(parent);
          groupName = group;
        }
        const option = el("div", system.name);
        option.id = "system-option-" + system.id;
        option.dataset.system = system.id;
        option.setAttribute("role", "option");
        option.setAttribute("aria-selected", "false");
        options.push(option);
        parent.append(option);
      }
      list.replaceChildren(items);
      popup.hidden = false;
      input.setAttribute("aria-expanded", "true");
      empty.hidden = matches.length > 0;
      count.textContent = matches.length
        ? matches.length + (matches.length === 1 ? " match" : " matches")
        : "No matching systems";
      if (browsing)
        highlight(
          matches.findIndex((entry) => entry.system.id === pick.system),
          true,
        );
      else if (matches.length) highlight(0);
    }

    function close() {
      popup.hidden = true;
      input.setAttribute("aria-expanded", "false");
      highlight(-1);
      count.textContent = "";
      input.value = db.systems.find((system) => system.id === pick.system).name;
    }

    function open() {
      input.value = "";
      showResults("");
    }

    function choose(id) {
      if (id !== pick.system) {
        const previousLayout = $("playback-layout").value;
        if (previousLayout) pick.systemLayouts[pick.system] ??= previousLayout;
        const next = db.systems.find((system) => system.id === id);
        const alternatives = next.results[pick.device].fallbacks || {};
        pick.layout =
          pick.systemLayouts[id] ?? (Object.hasOwn(alternatives, previousLayout) ? previousLayout : "");
        pick.system = id;
        pick.sourceMode = 0;
        pick.contentAspect = "frame";
        pick.profile = null;
        render();
      }
      close();
      input.select();
    }

    close();
    input.addEventListener("focus", open);
    input.addEventListener("click", () => {
      if (popup.hidden) open();
    });
    input.addEventListener("input", () => showResults(input.value));
    input.addEventListener("keydown", (event) => {
      if (event.isComposing || event.keyCode === 229) return;
      if (event.key === "Escape" && !popup.hidden) {
        event.preventDefault();
        close();
        input.select();
      } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        if (popup.hidden) {
          open();
          return;
        }
        if (!options.length) return;
        const next =
          event.key === "ArrowDown"
            ? Math.min(active + 1, options.length - 1)
            : active < 0
              ? options.length - 1
              : Math.max(0, active - 1);
        highlight(next);
      } else if (event.key === "Enter" && !popup.hidden && active >= 0) {
        event.preventDefault();
        choose(options[active].dataset.system);
      }
    });
    toggle.addEventListener("mousedown", (event) => event.preventDefault());
    toggle.addEventListener("click", () => {
      if (popup.hidden) {
        input.focus();
        if (popup.hidden) open();
      } else {
        close();
        input.select();
      }
    });
    list.addEventListener("mousedown", (event) => event.preventDefault());
    list.addEventListener("click", (event) => {
      const option = event.target.closest('[role="option"]');
      if (option) choose(option.dataset.system);
    });
    picker.addEventListener("focusout", (event) => {
      if (!picker.contains(event.relatedTarget)) close();
    });
    document.addEventListener("pointerdown", (event) => {
      if (!popup.hidden && !picker.contains(event.target)) close();
    });
  }
})();
