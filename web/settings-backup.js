"use strict";

function downloadJson(filename, value) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2) + "\n"], { type: "application/json" }),
  );
  const link = document.createElement("a");
  link.download = filename;
  link.href = url;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

const legacyBackup = "retro-system-mapper/settings-v1";
const backupFormat = "retro-system-mapper/settings-v2";
function backupFilename(date) {
  const two = (n) => String(n).padStart(2, "0");
  return (
    "retro-system-mapper-settings-" +
    date.getFullYear() +
    "-" +
    two(date.getMonth() + 1) +
    "-" +
    two(date.getDate()) +
    "_" +
    two(date.getHours()) +
    "-" +
    two(date.getMinutes()) +
    "-" +
    two(date.getSeconds()) +
    ".json"
  );
}

function createSettingsBackup(db, collection, mapping, theme, date) {
  const last = MapperState.readTab("display") || {};
  const system = last.system ?? "nintendo.game-boy-advance";
  const mode = last.modeName ?? db.rows[system]?.display_modes[last.sourceMode ?? 0]?.name ?? "";
  const picks = Object.entries(mapping.picks).map(([key, device]) => {
    const [system, mode] = JSON.parse(key);
    return { system, mode, device };
  });
  const ids = Object.keys(db.rows);
  const sets = SystemSelection.load(ids);
  const draft = SystemSelection.draft(ids, sets, MapperState.readTab("draft"));
  return {
    format: backupFormat,
    appVersion: db.appVersion,
    exportedAt: date.toISOString(),
    catalogSha256: db.catalog_sha256,
    collection,
    mapping: { ...mapping, picks },
    systems: { sets, draft },
    theme,
    palette: document.documentElement.dataset.palette || "forest",
    views: {
      table: MapperState.view("table"),
      library: MapperState.view("library"),
      arcade: MapperState.view("arcade"),
      directories: MapperState.view("directories"),
      display: {
        system,
        mode,
        device: last.device ?? null,
        scaling: last.scaling ?? mapping.scaling,
        layout: last.layout ?? "",
        systemLayouts: last.systemLayouts ?? {},
        balance: last.balance ?? { upper: 0, equal: 50, lower: 100 }[last.emphasis] ?? null,
        contentAspect: last.contentAspect ?? "frame",
        profile: last.profile ?? null,
        cropEnabled: last.cropEnabled ?? false,
        cropLimit: last.cropLimit ?? 0,
        testGrid: last.testGrid ?? false,
      },
    },
  };
}

// Build a plan using only recognized fields. Never read a storage key or URL from the file.
function prepareSettingsRestore(file, db, categories) {
  const object = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
  const text = (v) => typeof v === "string";
  const boolean = (v) => typeof v === "boolean";
  const oneOf =
    (...values) =>
    (v) =>
      values.includes(v);
  const range = (max) => (v) => Number.isFinite(v) && v >= 0 && v <= max;
  const list = Array.isArray;
  const texts = (v) => list(v) && v.every(text) && new Set(v).size === v.length;
  function fields(source, schema, path) {
    if (!object(source)) throw Error("Missing or invalid " + path + ".");
    const result = {};
    for (const [name, valid] of Object.entries(schema)) {
      if (!Object.hasOwn(source, name) || !valid(source[name]))
        throw Error("Invalid " + path + "." + name + ".");
      result[name] = source[name];
    }
    return result;
  }
  if (file?.format !== backupFormat && file?.format !== legacyBackup) {
    throw Error(
      file?.format === "retro-system-mapper/folders-v1"
        ? "This is a folder mapping. Choose a settings backup."
        : "Unrecognized settings backup format or version.",
    );
  }
  fields(
    file,
    {
      appVersion: text,
      exportedAt: (v) => text(v) && /(?:Z|[+-]\d\d:\d\d)$/.test(v) && Number.isFinite(Date.parse(v)),
      catalogSha256: (v) => text(v) && /^[a-f0-9]{64}$/.test(v),
      theme: oneOf("system", "dark", "light"),
      views: object,
    },
    "backup",
  );
  const warnings = new Set();
  const palette = MapperState.palettes.includes(file.palette) ? file.palette : "forest";
  if (file.palette !== undefined && file.palette !== palette) warnings.add("Unknown palette. Using Forest.");
  const devices = new Set([...Object.keys(db.devices), ...db.models.map((model) => model.id)]);
  const systems = new Set(Object.keys(db.rows));
  function known(ids, value, label) {
    if (ids.has(value)) return true;
    warnings.add(label + " · " + value);
    return false;
  }
  function availableMode(system, name) {
    const index = db.rows[system].display_modes.findIndex((mode) => mode.name === name);
    if (index < 0) warnings.add("Source mode · " + system + " · " + name);
    return index;
  }
  const collection = fields(
    file.collection,
    { ids: texts, order: oneOf("grouped", "individual", "aspect") },
    "collection",
  );
  collection.ids = collection.ids.filter((id) => known(devices, id, "Handheld"));
  const scaling = oneOf("integer", "aspect");
  const mapping = fields(
    { screenEmphasis: "equal", ...file.mapping },
    {
      priority: oneOf("display", "controls"),
      scaling,
      minimum: (v) => Number.isInteger(v) && range(100)(v),
      allowDifferent: boolean,
      combineScreens: boolean,
      screenEmphasis: oneOf("equal", "upper", "lower"),
      useOnePanel: boolean,
      placement: oneOf("single", "overlap", "all"),
      picks: list,
    },
    "mapping",
  );
  const picks = {};
  for (const item of mapping.picks) {
    const { system, mode, device } = fields(
      item,
      { system: text, mode: text, device: text },
      "manual primary",
    );
    const key = JSON.stringify([system, mode]);
    if (
      !known(systems, system, "Manual primary system") ||
      !known(devices, device, "Manual primary handheld") ||
      availableMode(system, mode) < 0
    )
      continue;
    if (Object.hasOwn(picks, key)) throw Error("Duplicate manual primary for " + system + " · " + mode + ".");
    picks[key] = device;
  }
  mapping.picks = picks;
  const ids = [...systems];
  let sets, draft;
  if (file.format === legacyBackup) {
    const selection = fields(file.systems, { excluded: texts, draft: list }, "systems");
    const excluded = new Set(selection.excluded.filter((id) => known(systems, id, "Excluded system")));
    const edits = Object.create(null);
    for (const item of selection.draft) {
      const { system, include } = fields(item, { system: text, include: boolean }, "pending edit");
      if (!known(systems, system, "Pending edit")) continue;
      if (Object.hasOwn(edits, system) || include !== excluded.has(system))
        throw Error("Conflicting pending edit for " + system + ".");
      edits[system] = include;
    }
    sets = SystemSelection.migrate(ids, excluded);
    draft = SystemSelection.draft(ids, sets, edits);
  } else {
    const selection = fields(
      file.systems,
      { sets: object, draft: (v) => v === null || object(v) },
      "systems",
    );
    const validate = (value) => SystemSelection.validate(value, (id) => known(systems, id, "Set member"));
    sets = validate(selection.sets);
    draft = selection.draft && { base: validate(selection.draft.base), work: validate(selection.draft.work) };
  }
  const excluded = SystemSelection.exclusions(ids, sets);
  const views = file.views;
  const table = fields(
    {
      modeVisibility: views.table?.hideModes === true ? "collapse" : "show",
      reasonVisibility: "collapse",
      noteVisibility: "collapse",
      ...views.table,
    },
    {
      view: oneOf("by-handheld", "matrix"),
      search: text,
      category: text,
      editPrimaries: boolean,
      modeVisibility: oneOf("auto", "show", "collapse", "hide"),
      reasonVisibility: oneOf("show", "collapse", "hide"),
      noteVisibility: oneOf("show", "collapse", "hide"),
      roles: (v) => v === null || (texts(v) && v.every(oneOf("primary", "secondary", "unplaced"))),
    },
    "table",
  );
  const library = fields(
    { popularity: "", ...views.library },
    {
      search: text,
      show: oneOf("all", "included", "excluded", "mapped", "partial", "unplaced"),
      category: text,
      popularity: oneOf("", "2", "3", "4", "5"),
      group: oneOf("category", "popularity", "generation", "decade", "none"),
      sort: oneOf("name", "popularity", "oldest", "newest"),
      collapsed: texts,
      searchCollapsed: texts,
    },
    "system explorer",
  );
  for (const view of [table, library])
    if (view.category && !known(categories, view.category, "Category")) view.category = "";
  const groups = new Set(db.systemGroups);
  library.collapsed = library.collapsed.filter((key) => known(groups, key, "Collapsed group"));
  library.searchCollapsed = library.searchCollapsed.filter((key) =>
    known(groups, key, "Collapsed search group"),
  );
  const arcade = fields(views.arcade, { search: text, source: oneOf("", "mame", "fbneo") }, "arcade");
  const directories = fields(views.directories, { search: text, profile: text }, "directories");
  const profiles = new Set(["", ...db.routeProfiles]);
  if (!known(profiles, directories.profile, "Directory profile")) directories.profile = "";
  const playbackLayout = oneOf("", "stacked", "side_by_side", "upper", "lower", "left", "right");
  const display = fields(
    {
      systemLayouts: {},
      balance: { upper: 0, equal: 50, lower: 100 }[views.display?.emphasis] ?? null,
      ...views.display,
    },
    {
      system: text,
      mode: text,
      device: (v) => v === null || text(v),
      scaling,
      layout: playbackLayout,
      systemLayouts: (v) => object(v) && Object.values(v).every(playbackLayout),
      balance: (v) => v === null || range(100)(v),
      contentAspect: oneOf("frame", "", "4:3", "16:9"),
      profile: (v) => v === null || text(v),
      cropEnabled: boolean,
      cropLimit: range(50),
      testGrid: boolean,
    },
    "display explorer",
  );
  display.systemLayouts = Object.fromEntries(
    Object.entries(display.systemLayouts).filter(([id]) => known(systems, id, "Playback layout system")),
  );
  if (display.profile !== null && !known(profiles, display.profile, "Emulator profile"))
    display.profile = null;
  if (known(systems, display.system, "Display Explorer system"))
    display.sourceMode = Math.max(0, availableMode(display.system, display.mode));
  else {
    display.system = systems.has("nintendo.game-boy-advance")
      ? "nintendo.game-boy-advance"
      : Object.keys(db.rows)[0];
    display.sourceMode = 0;
    display.layout = "";
  }
  display.modeName = db.rows[display.system].display_modes[display.sourceMode].name;
  delete display.mode;
  if (
    display.device !== null &&
    !known(new Set(collection.ids), display.device, "Display Explorer handheld outside collection")
  ) {
    display.device = collection.ids[0] ?? null;
  }
  return {
    collection,
    mapping,
    sets,
    excluded: [...excluded],
    draft,
    theme: file.theme,
    palette,
    views: { table, library, display, arcade, directories },
    warnings: [...warnings],
  };
}

function restoreSettings(plan) {
  const keys = MapperState.keys;
  const entries = [
    [localStorage, keys.collection, JSON.stringify(plan.collection)],
    [localStorage, keys.mapping, JSON.stringify(plan.mapping)],
    [localStorage, keys.sets, JSON.stringify(plan.sets)],
    [localStorage, keys.excluded, null],
    [localStorage, keys.theme, plan.theme],
    [localStorage, keys.palette, plan.palette],
    [sessionStorage, keys.primaryEdits, null],
    [sessionStorage, keys.draft, plan.draft ? JSON.stringify(plan.draft) : null],
    ...Object.entries(plan.views).map(([key, value]) => [sessionStorage, keys[key], JSON.stringify(value)]),
    [localStorage, keys.restored, Date.now() + "-" + Math.random()],
  ];
  const original = entries.map(([store, key]) => store.getItem(key));
  const write = (store, key, value) => (value === null ? store.removeItem(key) : store.setItem(key, value));
  let count = 0;
  try {
    for (const [store, key, value] of entries) {
      write(store, key, value);
      count++;
    }
  } catch (error) {
    while (count) {
      count--;
      const [store, key] = entries[count];
      write(store, key, original[count]);
    }
    throw error;
  }
}

function setupBackup(db, currentCollection, currentMapping, bundledDevices) {
  const $ = (id) => document.getElementById(id);
  const fileInput = $("settings-file"),
    dialog = $("restore-settings"),
    status = $("backup-status");
  const categories = new Set(Array.from($("group").options, (option) => option.value));
  let pending = null;
  function download() {
    try {
      const now = new Date();
      downloadJson(
        backupFilename(now),
        createSettingsBackup(
          db,
          currentCollection(),
          currentMapping(),
          document.documentElement.dataset.theme || "system",
          now,
        ),
      );
    } catch {
      (dialog.open ? $("restore-error") : status).textContent =
        "Could not export settings from this browser.";
    }
  }
  $("export-settings").onclick = $("backup-before-restore").onclick = download;
  $("import-settings").onclick = () => {
    fileInput.value = "";
    fileInput.click();
  };
  fileInput.onchange = async () => {
    const file = fileInput.files[0];
    if (!file) return;
    pending = null;
    status.textContent = "";
    try {
      const input = JSON.parse(await file.text());
      const plan = prepareSettingsRestore(input, db, categories);
      $("restore-origin").textContent =
        "Exported " + new Date(input.exportedAt).toLocaleString() + " · v" + input.appVersion;
      const count = (n, singular, plural = singular + "s") => n + " " + (n === 1 ? singular : plural);
      $("restore-counts").textContent = [
        count(plan.collection.ids.length, "handheld"),
        count(plan.excluded.length, "excluded system"),
        count(Object.keys(plan.mapping.picks).length, "manual primary", "manual primaries"),
        count(plan.sets.custom.length, "custom set"),
        "Active set · " + plan.sets.active,
        ...(plan.draft ? ["Includes pending set edits"] : []),
      ].join(" · ");
      $("restore-skips").replaceChildren(
        ...plan.warnings.map((warning) => {
          const li = document.createElement("li");
          li.textContent = warning;
          return li;
        }),
      );
      $("restore-skips-box").hidden = !plan.warnings.length;
      $("restore-catalog").hidden = db.catalog_sha256 === input.catalogSha256;
      $("restore-error").textContent = "";
      pending = plan;
      dialog.showModal();
    } catch (error) {
      status.textContent = error instanceof SyntaxError ? "This file contains invalid JSON." : error.message;
    }
  };
  $("confirm-restore").onclick = async () => {
    if (!pending) return;
    const plan = pending;
    dialog.inert = true;
    try {
      await Promise.all(
        plan.collection.ids
          .filter((id) => !bundledDevices.includes(id))
          .map((id) => HandheldCollection.load(id)),
      );
      restoreSettings(plan);
    } catch (error) {
      $("restore-error").textContent = "Could not restore settings. " + error.message;
      dialog.inert = false;
      return;
    }
    const url = new URL(location.href);
    url.searchParams.delete("rsm-theme");
    url.searchParams.delete("rsm-palette");
    url.hash = plan.views.table.view === "matrix" ? "matrix" : "";
    history.replaceState({ ...history.state, settingsRestored: true }, "", url);
    location.reload();
  };
  if (history.state?.settingsRestored) {
    const state = { ...history.state };
    delete state.settingsRestored;
    history.replaceState(state, "");
    $("backup-settings").open = true;
    status.textContent = "Settings restored.";
  }
  $("backup-settings").hidden = false;
}
