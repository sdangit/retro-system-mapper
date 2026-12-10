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
  const rows = Array.from(body.rows, (node) => ({
    ...node.dataset,
    name: node.querySelector("a").textContent,
    node,
    terms: node.dataset.search.split("\n").map(normalize),
    check: node.querySelector("input"),
    year: Number(node.dataset.year),
  }));
  const categories = Array.from($("library-category").options).slice(1);
  let saved = SystemSelection.read();
  const changes = new Map();
  const draftKey = MapperState.keys.draft;
  let matches = [];
  const included = (row) => changes.get(row.system) ?? !saved.has(row.system);

  function saveDraft() {
    try {
      if (changes.size) sessionStorage.setItem(draftKey, JSON.stringify(Object.fromEntries(changes)));
      else sessionStorage.removeItem(draftKey);
    } catch {
      /* The draft remains editable in this view. */
    }
  }

  function restoreDraft() {
    try {
      const draft = JSON.parse(sessionStorage.getItem(draftKey)) || {};
      changes.clear();
      for (const { system } of rows) {
        const include = draft[system];
        if (typeof include === "boolean" && include !== !saved.has(system)) changes.set(system, include);
      }
    } catch {
      /* Keep in-memory changes if storage is unavailable. */
    }
    saveDraft();
  }

  restoreDraft();

  function setIncluded(items, value) {
    for (const row of items) {
      if (value === !saved.has(row.system)) changes.delete(row.system);
      else changes.set(row.system, value);
    }
    saveDraft();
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
      if (field === "category")
        return categories.findIndex((o) => o.value === a) - categories.findIndex((o) => o.value === b);
      return Number(!a) - Number(!b) || a.localeCompare(b, "en", { numeric: true });
    });
  }

  const headings = new Map();
  const lastView = MapperState.view("library");
  for (const key of ["search", "show", "category", "group", "sort"])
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
    th.colSpan = $("library-group").value === "decade" ? 5 : 4;
    const count = items.filter(included).length;
    check.checked = count === items.length;
    check.indeterminate = count > 0 && count < items.length;
    check.onchange = () => setIncluded(items, check.checked);
    detail.textContent = count + " of " + items.length + " included";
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
    const show = $("library-show").value,
      group = $("library-group").value,
      sort = $("library-sort").value;
    matches = rows.filter(
      (row) =>
        (!category || row.category === category) &&
        (!query || row.terms.some((term) => term.includes(query))) &&
        (show === "all" || included(row) === (show === "included")),
    );
    matches.sort((a, b) => {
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
      group,
      sort,
      collapsed: [...browseCollapsed],
      searchCollapsed: [...searchCollapsed],
    });
    const ordered = [];
    for (const row of matches) row.check.checked = included(row);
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
          label || (group === "generation" ? "No assigned generation" : "Unknown year"),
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
    $("library-status").textContent =
      message ?? [added && "Include " + added, removed && "Exclude " + removed].filter(Boolean).join(" · ");
    $("apply-systems").disabled = $("discard-systems").disabled = changes.size === 0;
  }

  for (const row of rows) {
    row.check.disabled = false;
    row.check.onchange = () => setIncluded([row], row.check.checked);
  }
  $("include-matches").onclick = () => setIncluded(matches, true);
  $("exclude-matches").onclick = () => setIncluded(matches, false);
  $("discard-systems").onclick = () => {
    changes.clear();
    saveDraft();
    render("Changes discarded.");
  };
  $("apply-systems").onclick = () => {
    try {
      saved = SystemSelection.apply(changes);
      changes.clear();
      saveDraft();
      render("Selection saved.");
    } catch {
      render("Could not save the selection. Check browser storage and try again.");
    }
  };
  SystemSelection.onChange((next) => {
    saved = next;
    restoreDraft();
    render();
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
  for (const id of ["library-show", "library-category", "library-group", "library-sort"])
    $(id).onchange = () => render();
  for (const node of document.querySelectorAll(".library-controls,.library-actions,.library-save"))
    node.hidden = false;
  render();
})();
