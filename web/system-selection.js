const SystemSelection = (() => {
  const keys = MapperState.keys;
  const all = "All systems";
  const presets = new Map([
    /* SYSTEM_PRESETS */
  ]);
  const builtins = [all, ...presets.keys()];
  const names = (sets) => [...builtins, ...sets.custom.map((s) => s.name)];
  const available = (sets, name) =>
    typeof name === "string" &&
    name.length > 0 &&
    name.length <= 60 &&
    name === name.trim() &&
    !/[\u0000-\u001f]/.test(name) &&
    !names(sets).some((n) => n.toLowerCase() === name.toLowerCase());
  function members(ids, sets, name = sets.active) {
    if (name === all) return new Set(ids);
    if (presets.has(name)) return new Set(presets.get(name));
    return new Set(sets.custom.find((s) => s.name === name).ids);
  }
  function exclusions(ids, sets) {
    const included = members(ids, sets);
    return new Set(ids.filter((id) => !included.has(id)));
  }
  function migrate(ids, excluded) {
    const included = ids.filter((id) => !excluded.has(id));
    if (included.length === ids.length) return { active: all, custom: [] };
    const name = "Custom set 1";
    return { active: name, custom: [{ name, ids: included }] };
  }
  function draft(ids, base, edits) {
    if (!edits) return null;
    const known = (id) => ids.includes(id);
    if (edits.work) return { base: validate(edits.base, known), work: validate(edits.work, known) };
    const selected = members(ids, base);
    const included = ids.filter((id) => (typeof edits[id] === "boolean" ? edits[id] : selected.has(id)));
    if (included.length === selected.size && included.every((id) => selected.has(id))) return null;
    const work = structuredClone(base);
    const custom = work.custom.find((s) => s.name === work.active);
    if (custom) custom.ids = included.sort();
    else {
      work.active = nextName(work);
      work.custom.push({ name: work.active, ids: included.sort() });
    }
    return { base, work };
  }
  function nextName(sets) {
    let i = 1;
    while (!available(sets, "Custom set " + i)) i++;
    return "Custom set " + i;
  }
  function validate(value, known) {
    if (!Array.isArray(value?.custom)) throw Error("Invalid system sets.");
    const sets = { active: value.active, custom: [] };
    // A user's set may predate a built-in with the same name.
    if (value.custom.some((item) => typeof item?.name !== "string")) throw Error("Invalid system set name.");
    const originalNames = new Set(value.custom.map((item) => item.name.toLowerCase()));
    if (originalNames.size !== value.custom.length) throw Error("Invalid or duplicate system set.");
    for (const item of value.custom) {
      let name = item.name;
      if (builtins.some((n) => n.toLowerCase() === name.toLowerCase())) {
        let suffix = 1;
        do {
          name = item.name + " (custom" + (suffix === 1 ? "" : " " + suffix) + ")";
          suffix++;
        } while (originalNames.has(name.toLowerCase()));
        if (value.active === item.name) sets.active = name;
      }
      if (
        !available(sets, name) ||
        !Array.isArray(item.ids) ||
        new Set(item.ids).size !== item.ids.length ||
        !item.ids.every((id) => typeof id === "string")
      )
        throw Error("Invalid or duplicate system set.");
      sets.custom.push({ name, ids: item.ids.filter(known) });
    }
    if (!names(sets).includes(sets.active)) throw Error("Unknown active system set.");
    return sets;
  }
  function load(ids) {
    try {
      const data = localStorage.getItem(keys.sets);
      if (data) return validate(JSON.parse(data), (id) => ids.includes(id));
      const old = JSON.parse(localStorage.getItem(keys.excluded));
      if (Array.isArray(old)) {
        const sets = migrate(ids, new Set(old));
        try {
          localStorage.setItem(keys.sets, JSON.stringify(sets));
        } catch {
          /* Still show the old selection. */
        }
        return sets;
      }
      // Older installations could use the whole catalog without ever saving a set.
      const existing =
        localStorage.getItem(keys.collection) ||
        localStorage.getItem(keys.mapping) ||
        MapperState.readTab("draft");
      const sets = { active: existing ? all : "Popular classics", custom: [] };
      try {
        save(sets);
      } catch {
        /* The initial selection can still be viewed. */
      }
      return sets;
    } catch {
      return { active: "Popular classics", custom: [] };
    }
  }
  function save(sets) {
    localStorage.setItem(keys.sets, JSON.stringify(sets));
  }
  function onChange(update) {
    window.addEventListener("storage", (event) => {
      if ([keys.sets, keys.excluded, null].includes(event.key)) update();
    });
    window.addEventListener("pageshow", (event) => {
      if (event.persisted) update();
    });
  }
  function read(rows) {
    const ids = Object.keys(rows);
    return exclusions(ids, load(ids));
  }
  return {
    draft,
    nextName,
    all,
    builtins,
    names,
    available,
    members,
    exclusions,
    migrate,
    validate,
    load,
    save,
    read,
    onChange,
  };
})();
