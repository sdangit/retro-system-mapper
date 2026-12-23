(() => {
  const $ = (id) => document.getElementById(id);
  const body = $("library-table").tBodies[0];
  const normalize = (text) =>
    text
      .normalize("NFKD")
      .toLowerCase()
      .replace(/\p{M}/gu, "")
      .replace(/\+/g, "plus")
      .replace(/[^\p{L}\p{N}]/gu, "");
  const rows = Array.from(body.querySelectorAll("tr[data-system]"), (node) => ({
    ...node.dataset,
    name: node.querySelector("a").textContent,
    node,
    terms: node.dataset.search.split("\n").map(normalize),
    check: node.querySelector("input"),
    primary: node.querySelector(".primary-cell"),
    year: Number(node.dataset.year),
  }));
  const categories = Array.from($("library-category").options).slice(1);
  const ids = rows.map((row) => row.system).sort();
  const sets = SystemSelection;
  let base = sets.load(ids);
  let work = structuredClone(base);
  let selected = sets.members(ids, work);
  let saved = sets.exclusions(ids, base);
  const changes = new Map();
  let matches = [];
  const included = (row) => selected.has(row.system);
  const dirty = () => JSON.stringify(work) !== JSON.stringify(base);
  const conflict = () => JSON.stringify(sets.load(ids)) !== JSON.stringify(base);

  function updateSelection() {
    selected = sets.members(ids, work);
    changes.clear();
    for (const id of ids) if (selected.has(id) === saved.has(id)) changes.set(id, selected.has(id));
    try {
      if (dirty()) MapperState.remember("draft", { base, work });
      else sessionStorage.removeItem(MapperState.keys.draft);
    } catch {
      /* Keep the current edits in this tab. */
    }
  }

  function createSet(name, members) {
    work.custom.push({ name, ids: [...members].sort() });
    work.active = name;
  }

  function edit(members) {
    const custom = work.custom.find((s) => s.name === work.active);
    if (custom) custom.ids = [...members].sort();
    else createSet(sets.nextName(work), members);
  }

  try {
    const draft = sets.draft(ids, base, MapperState.readTab("draft"));
    if (draft) {
      base = draft.base;
      saved = sets.exclusions(ids, base);
      work = draft.work;
    }
  } catch {
    /* Ignore invalid tab data. */
  }
  updateSelection();

  function change() {
    updateSelection();
    render();
  }
  function setIncluded(items, value) {
    const members = new Set(selected);
    for (const row of items) {
      if (value) members.add(row.system);
      else members.delete(row.system);
    }
    edit(members);
    change();
  }

  const active = $("active-set"),
    source = $("source-set");
  function populate(menu, value) {
    const options = menu === source ? [new Option("Choose set…", "")] : [];
    for (const [label, names] of [
      ["Built-in", sets.builtins],
      ["My sets", work.custom.map((s) => s.name)],
    ]) {
      const group = document.createElement("optgroup");
      group.label = label;
      for (const name of names) {
        if (menu === source && name === work.active) continue;
        const count = sets.members(ids, work, name).size;
        group.append(new Option(menu === source ? name : name + " (" + count + ")", name));
      }
      if (group.children.length) options.push(group);
    }
    menu.replaceChildren(...options);
    if ([...menu.options].some((o) => o.value === value)) menu.value = value;
  }
  let additions = new Set();
  function showSets() {
    populate(active, work.active);
    populate(source, source.value);
    additions = new Set(
      source.value ? [...sets.members(ids, work, source.value)].filter((id) => !selected.has(id)) : [],
    );
    const count = additions.size;
    $("add-set").textContent = count ? "Add " + count : source.value ? "Included" : "Add";
    $("add-set").disabled = !count;
    const filtered = count - matches.filter((row) => additions.has(row.system)).length;
    $("add-hint").textContent = count
      ? "“+ New” marks additions from " +
        source.value +
        ". " +
        (filtered ? "Add includes " + filtered + " hidden by filters. " : "")
      : "";
    const minimum = Object.hasOwn(db.popularityPresets, work.active) && db.popularityPresets[work.active];
    const builtin = sets.builtins.includes(work.active);
    $("rename-set").hidden = $("delete-set").hidden = builtin;
    const pending = dirty();
    const stale = pending && conflict();
    $("set-help").textContent = stale
      ? "Sets changed in another tab. Save as a new copy to keep this selection or discard changes to reload."
      : (minimum ? "Includes ratings of " + minimum + "/5 and up. " : "") +
        (builtin ? "Editing a built-in set creates a custom copy. " : "") +
        (pending
          ? "Select Apply changes to save all edits and activate “" + work.active + "”."
          : minimum
            ? ""
            : "Choose a set to load it, or add missing systems from another set.");
    $("apply-systems").disabled = !pending || stale;
    $("discard-systems").disabled = !pending;
  }
  source.onchange = () => render();
  $("add-set").onclick = () => {
    edit(new Set([...selected, ...additions]));
    change();
  };
  active.onchange = () => {
    work.active = active.value;
    change();
  };

  const dialog = $("set-dialog"),
    input = $("set-name");
  function openDialog(action) {
    const remove = action === "Delete",
      rename = action === "Rename";
    $("set-title").textContent = remove
      ? "Delete “" + work.active + "”?"
      : action === "Save as"
        ? "Save a copy"
        : action + " system set";
    input.parentElement.hidden = input.disabled = remove;
    input.value = rename ? work.active : sets.nextName(work);
    input.setCustomValidity("");
    $("set-warning").textContent = remove
      ? "All systems will become active. You can discard this change before applying."
      : action === "New"
        ? "Start with no systems included."
        : action === "Save as" && conflict()
          ? "This keeps only the current selection from your pending edits. Other pending changes will be discarded."
          : "";
    $("confirm-set").textContent = action === "New" ? "Create" : action;
    $("set-form").onsubmit = (event) => {
      event.preventDefault();
      const name = input.value.trim();
      const latest = sets.load(ids);
      const recover = action === "Save as" && conflict();
      if (!remove && !(rename && name === work.active) && !sets.available(recover ? latest : work, name)) {
        input.setCustomValidity("Enter a unique set name.");
        input.reportValidity();
        return;
      }
      if (remove) {
        work.custom = work.custom.filter((s) => s.name !== work.active);
        work.active = sets.all;
      } else if (rename) {
        work.custom.find((s) => s.name === work.active).name = name;
        work.active = name;
      } else {
        if (recover) {
          base = latest;
          saved = sets.exclusions(ids, base);
          work = structuredClone(base);
        }
        createSet(name, action === "New" ? [] : selected);
      }
      dialog.close();
      change();
      active.focus();
    };
    dialog.showModal();
    if (!remove) input.select();
  }
  input.oninput = () => input.setCustomValidity("");
  if (!("commandForElement" in HTMLButtonElement.prototype)) {
    $("cancel-set").onclick = () => dialog.close();
  }
  $("new-set").onclick = () => openDialog("New");
  $("copy-set").onclick = () => openDialog("Save as");
  $("rename-set").onclick = () => openDialog("Rename");
  $("delete-set").onclick = () => openDialog("Delete");
  $("system-sets").hidden = false;
  const db = JSON.parse($("criteria-data").textContent);
  const defaults = Object.keys(db.devices);
  const known = new Set(db.handheld_groups.flatMap((group) => group.devices));
  let revision = 0;

  function showMapping(row) {
    const cell = row.primary;
    const mapping = row.mapping;
    row.state = mapping?.state || "unknown";
    cell.dataset.state = row.state;
    const label = mapping?.label || "Unavailable";
    if (!mapping?.modes) {
      cell.textContent = label;
      if (mapping?.manual) cell.append(manualPrimaryPin());
      return;
    }
    const details = cell.querySelector("details") || document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = label;
    summary.setAttribute("aria-label", label + " · Primary by display mode for " + row.name);
    if (mapping.manual) {
      summary.append(manualPrimaryPin("Manual primary in one or more modes"));
      summary.setAttribute("aria-label", summary.getAttribute("aria-label") + " · Includes manual primaries");
    }
    details.replaceChildren(summary);
    for (const mode of mapping.modes) {
      const line = document.createElement("div");
      const title = document.createElement("strong");
      title.textContent = mode.name;
      line.append(title, mode.device);
      if (mode.manual) line.append(manualPrimaryPin());
      details.append(line);
    }
    if (!details.isConnected) cell.replaceChildren(details);
  }

  function summarize(key, ids, settings) {
    const facts = db.rows[key];
    const devices = {};
    for (const id of ids) {
      const device = facts.devices[id] || HandheldCollection.profiles[id]?.facts[key];
      if (device) devices[id] = device;
    }
    const modes = facts.display_modes.map((mode, index) => {
      const pick = settings.picks[pickKey(key, mode)];
      const { first } = rankPlacements({ ...facts, devices }, index, settings, pick);
      return {
        name: mode.label || mode.name,
        id: first,
        manual: !!first && first === pick,
        device: db.devices[first] || "Unplaced",
      };
    });
    const unique = [...new Set(modes.map((mode) => mode.id).filter(Boolean))];
    if (!unique.length) return { state: "unplaced", label: "Unplaced" };
    const partial = modes.some((mode) => !mode.id);
    const manual = modes.some((mode) => mode.manual);
    const extra = unique.length > 1 ? " + " + (unique.length - 1) : "";
    return {
      state: partial ? "partial" : "mapped",
      label: db.devices[unique[0]] + extra + (partial ? " · Partial" : ""),
      manual,
      modes: partial || extra || (manual && modes.length > 1) ? modes : null,
    };
  }

  async function refreshMappings() {
    const current = ++revision;
    const { ids, order } = HandheldCollection.settings(defaults);
    const groups = HandheldCollection.groups(
      ids.filter((id) => known.has(id)),
      order,
      db.handheld_groups,
    );
    const selected = groups.flatMap((group) => group.members);
    const settings = readMappingSettings(db.rows);
    const added = selected.filter((id) => !defaults.includes(id));
    // Only render an interim list when waiting for additional device profiles.
    if (current === 1 && added.length) render();
    try {
      const profiles = await Promise.all(added.map(HandheldCollection.load));
      if (current !== revision) return;
      for (const profile of profiles) db.devices[profile.device.id] = profile.device.name;
      for (const row of rows) row.mapping = summarize(row.system, selected, settings);
    } catch (error) {
      if (current !== revision) return;
      console.error(error);
      for (const row of rows) row.mapping = null;
    }
    for (const row of rows) showMapping(row);
    render();
  }

  function groupRows(items, field) {
    const groups = new Map();
    for (const row of items) {
      let label = row[field];
      if (field === "decade") label = row.year ? Math.floor(row.year / 10) * 10 + "s" : "";
      if (!groups.has(label)) groups.set(label, []);
      groups.get(label).push(row);
    }
    return [...groups].sort(([a], [b]) => {
      if (field === "popularity") return b - a;
      if (field === "category")
        return categories.findIndex((o) => o.value === a) - categories.findIndex((o) => o.value === b);
      return Number(!a) - Number(!b) || a.localeCompare(b, "en", { numeric: true });
    });
  }

  const headings = new Map();
  const lastView = MapperState.view("library");
  for (const key of ["search", "show", "category", "popularity", "group", "sort"])
    $("library-" + key).value = lastView[key];
  const browseCollapsed = new Set(lastView.collapsed);
  const searchCollapsed = new Set(lastView.searchCollapsed);
  let collapsed = browseCollapsed;
  let matchingGroups = [];

  function heading(label, items, subgroup = false) {
    const key = label + (subgroup ? "-subgroup" : "");
    if (!headings.has(key)) {
      const tr = document.createElement("tr");
      tr.className = subgroup ? "group-row subgroup" : "group-row";
      const th = document.createElement("th");
      const wrapper = document.createElement("div"),
        check = document.createElement("input");
      wrapper.className = "group-controls";
      const toggle = document.createElement("button");
      toggle.type = "button";
      toggle.className = "group-toggle";
      toggle.textContent = label;
      toggle.onclick = () => {
        if (collapsed.has(key)) collapsed.delete(key);
        else collapsed.add(key);
        render();
      };
      const detail = document.createElement("small");
      check.type = "checkbox";
      check.dataset.group = key;
      check.setAttribute("aria-label", "Include " + label);
      const target = document.createElement("label");
      target.className = "include-target";
      target.append(check);
      wrapper.append(target, toggle, detail);
      th.append(wrapper);
      tr.append(th);
      headings.set(key, { tr, th, check, toggle, detail });
    }
    const { tr, th, check, toggle, detail } = headings.get(key);
    matchingGroups.push(key);
    const expanded = !collapsed.has(key);
    toggle.setAttribute("aria-expanded", String(expanded));
    th.colSpan = $("library-group").value === "decade" ? 7 : 6;
    const count = items.filter(included).length;
    check.checked = count === items.length;
    check.indeterminate = count > 0 && count < items.length;
    check.onchange = () => setIncluded(items, check.checked);
    detail.textContent = count + " of " + items.length + " included";
    if (!expanded) {
      const added = items.filter((row) => additions.has(row.system)).length;
      if (added) {
        const badge = document.createElement("span");
        badge.className = "set-addition";
        badge.textContent = "+ " + added + " new";
        detail.append(badge);
      }
    }
    return { tr, expanded };
  }

  function updateTable(ordered) {
    const visible = new Set(ordered);
    const focusedRow = document.activeElement.closest("tr");
    let focusTarget;
    if (focusedRow?.parentNode === body && !visible.has(focusedRow)) {
      // A change in the Included or Excluded view can remove the focused row.
      let next = focusedRow.nextElementSibling,
        previous = focusedRow.previousElementSibling;
      while (next && !visible.has(next)) next = next.nextElementSibling;
      while (previous && !visible.has(previous)) previous = previous.previousElementSibling;
      focusTarget = (next || previous)?.querySelector("input") || $("library-show");
    }
    for (const node of Array.from(body.rows)) {
      if (!visible.has(node)) node.remove();
    }
    // Preserve connected rows and browser scroll anchors on checkbox changes.
    let cursor = body.firstElementChild;
    for (const node of ordered) {
      if (node === cursor) cursor = cursor.nextElementSibling;
      else body.insertBefore(node, cursor);
    }
    focusTarget?.focus({ preventScroll: true });
  }

  function render(message) {
    const query = normalize($("library-search").value);
    const category = $("library-category").value;
    const popularity = $("library-popularity").value;
    const show = $("library-show").value,
      group = $("library-group").value,
      sort = $("library-sort").value;
    matches = rows.filter(
      (row) =>
        Number(row.popularity) >= Number(popularity) &&
        (!category || row.category === category) &&
        (!query || row.terms.some((term) => term.includes(query))) &&
        (show === "all" ||
          (show === "included" || show === "excluded"
            ? included(row) === (show === "included")
            : row.state === show)),
    );
    matches.sort((a, b) => {
      if (sort === "popularity") return b.popularity - a.popularity || a.name.localeCompare(b.name);
      if (sort !== "name" && a.year !== b.year) {
        if (!a.year || !b.year) return a.year ? -1 : 1;
        return sort === "oldest" ? a.year - b.year : b.year - a.year;
      }
      return a.name.localeCompare(b.name);
    });
    matchingGroups = [];
    collapsed = query ? searchCollapsed : browseCollapsed;
    MapperState.remember("library", {
      search: $("library-search").value,
      show,
      category,
      popularity,
      group,
      sort,
      collapsed: [...browseCollapsed],
      searchCollapsed: [...searchCollapsed],
    });
    showSets();
    const ordered = [];
    for (const row of matches) {
      row.check.checked = included(row);
      row.marker.hidden = !additions.has(row.system);
    }
    const appendRows = (items, depth) => {
      for (const row of items) {
        row.node.dataset.depth = depth;
        ordered.push(row.node);
      }
    };
    if (group === "none") appendRows(matches, 0);
    else
      for (const [label, items] of groupRows(matches, group)) {
        const parent = heading(
          group === "popularity"
            ? label + "/5 · " + db.popularityLabels[label]
            : label || (group === "generation" ? "No assigned generation" : "Unknown year"),
          items,
        );
        ordered.push(parent.tr);
        const option = categories.find((o) => o.value === label);
        if (group === "category" && option.dataset.kinds.includes(" ")) {
          for (const [kind, members] of groupRows(items, "kind")) {
            const child = heading(kind, members, true);
            if (parent.expanded) {
              ordered.push(child.tr);
              if (child.expanded) appendRows(members, 2);
            }
          }
        } else if (parent.expanded) appendRows(items, 1);
      }
    updateTable(ordered);
    $("group-disclosures").hidden = !matchingGroups.length;
    $("collapse-groups").disabled = matchingGroups.every((key) => collapsed.has(key));
    $("expand-groups").disabled = matchingGroups.every((key) => !collapsed.has(key));
    $("library-table").className = "by-" + group;
    $("library-empty").hidden = !!matches.length;
    const total = rows.filter(included).length;
    $("library-count").textContent = total + " included · " + (rows.length - total) + " excluded";
    for (const [id, include] of [
      ["include-matches", true],
      ["exclude-matches", false],
    ]) {
      const button = $(id);
      button.textContent =
        (include ? "Include " : "Exclude ") + matches.length + (matches.length === 1 ? " match" : " matches");
      button.disabled = !matches.some((row) => included(row) !== include);
    }
    const added = [...changes.values()].filter(Boolean).length,
      removed = changes.size - added;
    const counts = [added && "Include " + added];
    if (removed) {
      counts.push(removed + (removed === 1 ? " pending exclusion" : " pending exclusions"));
      const pending = rows.filter((row) => changes.get(row.system) === false);
      for (const [state, label] of [
        ["mapped", "mapped"],
        ["partial", "partially mapped"],
        ["unplaced", "unplaced"],
        ["unknown", "unavailable"],
      ]) {
        const count = pending.filter((row) => row.state === state).length;
        if (count) counts.push(count + " " + label);
      }
    }
    $("library-status").textContent =
      message ?? (counts.filter(Boolean).join(" · ") || (dirty() ? "Pending set changes" : ""));
  }

  for (const row of rows) {
    row.marker = document.createElement("span");
    row.marker.className = "set-addition";
    row.marker.textContent = "+ New";
    row.node.querySelector("th").append(row.marker);
    row.check.disabled = false;
    row.check.onchange = () => setIncluded([row], row.check.checked);
  }
  $("include-matches").onclick = () => setIncluded(matches, true);
  $("exclude-matches").onclick = () => setIncluded(matches, false);
  function resetSets(message) {
    base = sets.load(ids);
    saved = sets.exclusions(ids, base);
    work = structuredClone(base);
    updateSelection();
    render(message);
  }
  $("discard-systems").onclick = () => resetSets("Changes discarded.");
  $("apply-systems").onclick = () => {
    if (conflict()) return render();
    try {
      sets.save(work);
    } catch {
      render("Could not save the selection. Check browser storage and try again.");
      return;
    }
    resetSets("Selection saved.");
  };
  sets.onChange(() => {
    if (dirty()) render();
    else resetSets();
  });
  $("collapse-groups").onclick = () => {
    for (const key of matchingGroups) collapsed.add(key);
    render();
    $("expand-groups").focus({ preventScroll: true });
  };
  $("expand-groups").onclick = () => {
    for (const key of matchingGroups) collapsed.delete(key);
    render();
    $("collapse-groups").focus({ preventScroll: true });
  };
  $("library-search").oninput = () => {
    searchCollapsed.clear();
    render();
  };
  for (const id of [
    "library-show",
    "library-category",
    "library-popularity",
    "library-group",
    "library-sort",
  ])
    $(id).onchange = () => render();
  for (const node of document.querySelectorAll(".library-controls,.library-actions,.library-save"))
    node.hidden = false;
  for (const cell of $("library-table").querySelectorAll(".primary-cell")) cell.hidden = false;
  window.addEventListener("storage", (event) => {
    if ([MapperState.keys.collection, MapperState.keys.mapping, null].includes(event.key)) refreshMappings();
  });
  window.addEventListener("pageshow", (event) => {
    if (event.persisted) refreshMappings();
  });
  refreshMappings();
})();
