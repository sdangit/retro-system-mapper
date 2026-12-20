// The backup stores portable values. Each installation supplies its own storage paths.
const MapperState = (() => {
  const dir = location.pathname.replace(/[^/]*$/, "");
  const prefix = "retro-system-mapper:";
  const keys = {
    theme: prefix + "theme",
    palette: prefix + "palette",
    collection: prefix + "collection:v2:" + dir,
    primaryEdits: prefix + "primary-edits:v1:" + dir,
    mapping: prefix + "criteria:v2:" + dir + "index.html",
    sets: prefix + "system-sets:v1:" + dir,
    excluded: prefix + "excluded-systems:v1:" + dir,
    draft: prefix + "system-draft:v1:" + dir + "systems.html",
    display: prefix + "explorer:v1:" + dir + "display.html",
    restored: prefix + "restored:v1:" + dir,
  };
  const defaults = {
    table: {
      view: "by-handheld",
      search: "",
      category: "",
      roles: null,
      editPrimaries: false,
      modeVisibility: "auto",
      reasonVisibility: "show",
      noteVisibility: "collapse",
    },
    library: {
      search: "",
      show: "all",
      category: "",
      popularity: "",
      group: "category",
      sort: "name",
      collapsed: [],
      searchCollapsed: [],
    },
    arcade: { search: "", source: "" },
    directories: { search: "", profile: "" },
  };
  for (const name of Object.keys(defaults)) keys[name] = prefix + "view:" + name + ":v1:" + dir;

  function readTab(name) {
    try {
      return JSON.parse(sessionStorage.getItem(keys[name]));
    } catch {
      return null;
    }
  }
  function view(name) {
    const saved = readTab(name);
    if (name === "table" && saved?.hideModes === true) saved.modeVisibility ??= "collapse";
    return { ...defaults[name], ...saved };
  }
  function remember(name, value) {
    try {
      sessionStorage.setItem(keys[name], JSON.stringify(value));
    } catch {
      /* The current view still works. */
    }
  }
  // A cached page may still hold the preferences from before a replacement restore.
  try {
    const loaded = localStorage.getItem(keys.restored);
    window.addEventListener("pageshow", (event) => {
      if (event.persisted && loaded !== localStorage.getItem(keys.restored)) {
        event.stopImmediatePropagation();
        location.reload();
      }
    });
    window.addEventListener("storage", (event) => {
      if (event.key === keys.restored && event.newValue !== loaded) location.reload();
    });
  } catch {
    /* Storage can be disabled for offline files. */
  }
  return {
    keys,
    tableDefaults: defaults.table,
    readTab,
    view,
    remember,
    palettes: ["forest", "ocean", "plum", "ember"],
  };
})();
