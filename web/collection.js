// Both pages use the same IDs and local build assets. No search or add needs a network request.
const HandheldCollection = (() => {
  const profiles = Object.create(null);
  const pending = new Map();
  const storageKey = "retro-system-mapper:collection:v1:" + location.pathname.replace(/[^/]*$/, "");
  const orderKey = MapperState.keys.collection;
  function settings(defaults) {
    try {
      const saved = JSON.parse(localStorage.getItem(orderKey));
      const ids = Array.isArray(saved?.ids) ? saved.ids : JSON.parse(localStorage.getItem(storageKey));
      if (Array.isArray(ids))
        return {
          ids: [...new Set(ids.filter((id) => typeof id === "string"))],
          order: ["grouped", "individual"].includes(saved?.order) ? saved.order : "aspect",
        };
    } catch {
      /* The current session can still use the picker. */
    }
    return { ids: [...defaults], order: "grouped" };
  }
  function save(ids, order) {
    try {
      localStorage.setItem(orderKey, JSON.stringify({ ids, order }));
      return true;
    } catch {
      return false;
    }
  }
  function load(id) {
    if (profiles[id]) return Promise.resolve(profiles[id]);
    if (!/^[a-z0-9-]+$/.test(id)) return Promise.reject(new Error("Unknown model"));
    if (!pending.has(id)) {
      pending.set(
        id,
        new Promise((resolve, reject) => {
          const tag = document.createElement("script");
          tag.src = "models/" + id + ".js";
          tag.onload = () => (profiles[id] ? resolve(profiles[id]) : reject(new Error("Missing profile")));
          tag.onerror = () => {
            pending.delete(id);
            reject(new Error("Missing profile"));
          };
          document.head.append(tag);
        }),
      );
    }
    return pending.get(id);
  }
  function bindPickerKeys(search, results, add) {
    function handleKey(event) {
      // Some input methods send 229 on the key that confirms a conversion.
      if (event.isComposing || event.keyCode === 229) return;
      if (event.currentTarget === search && event.key === "ArrowDown") {
        event.preventDefault();
        results.focus();
      } else if (event.key === "Enter" && (event.currentTarget === results || results.length === 1)) {
        event.preventDefault();
        add.click();
      }
    }
    search.addEventListener("keydown", handleKey);
    results.addEventListener("keydown", handleKey);
  }
  function collectionGroups(ids, order, catalog) {
    const aspectOf = new Map(catalog.flatMap((g) => g.devices.map((id) => [id, g.label])));
    if (order === "aspect") {
      const included = new Set(ids);
      return catalog
        .map((g) => ({ label: g.label, members: g.devices.filter((id) => included.has(id)) }))
        .filter((g) => g.members.length);
    }
    const groups = [];
    for (const id of ids) {
      const label = aspectOf.get(id);
      // In individual order each contiguous run gets its own table header.
      let group = order === "individual" ? groups[groups.length - 1] : groups.find((g) => g.label === label);
      if (group?.label !== label) {
        group = { label, members: [] };
        groups.push(group);
      }
      group.members.push(id);
    }
    return groups;
  }
  return { profiles, settings, save, load, bindPickerKeys, groups: collectionGroups };
})();
