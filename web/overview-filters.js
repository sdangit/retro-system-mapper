(() => {
  const views = document.querySelector(".table-views");
  const viewLinks = document.querySelectorAll(".view-links a");
  const controls = document.getElementById("placement-filter");
  const options = controls.querySelector(".placement-filter-options");
  const search = document.getElementById("system-search");
  const normalize = text => text.normalize("NFKD").toLowerCase().replace(/\p{M}/gu, "")
    .replace(/\+/g, "plus").replace(/[^\p{L}\p{N}]/gu, "");
  const terms = new Map(Object.entries(JSON.parse(document.getElementById("system-search-data").textContent))
    .map(([id, names]) => [id, names.map(normalize)]));
  const group = document.getElementById("group");
  const summary = document.getElementById("placement-filter-summary");
  const empty = document.getElementById("placement-filter-empty");
  let allowed = null;
  let labels = new Map();
  let list;
  let rows;
  let outside;
  let systemNodes;
  let highlighted;
  let hovered;
  let focused;

  const matrixView = () => location.hash === "#matrix";
  const matchesGroup = node => !group.value || node.dataset.kind === group.value;
  const allows = role => allowed === null || allowed.has(role);

  function renderFilters() {
    const query = normalize(search.value);
    const matches = new Set();
    for (const [id, names] of terms) {
      if (!query || names.some(name => name.includes(query))) matches.add(id);
    }
    let visible = 0;
    for (const item of list) {
      const shown = matches.has(item.dataset.system) && allows(item.dataset.state);
      item.classList.toggle("placement-filter-hidden", !shown);
      if (!matrixView() && shown && !item.hidden && matchesGroup(item)) visible++;
    }
    for (const {section, items, count} of outside) {
      let total = 0;
      for (const item of items) {
        const match = matches.has(item.dataset.system) && matchesGroup(item);
        item.classList.toggle("placement-filter-hidden", !match);
        if (match) total++;
      }
      const shown = total > 0 && allows("unplaced");
      count.textContent = "(" + total + ")";
      section.classList.toggle("placement-filter-hidden", !shown);
      if (query && shown && !section.hasAttribute("data-open-before-search")) {
        section.dataset.openBeforeSearch = String(section.open);
        section.open = true;
      } else if (!query && section.hasAttribute("data-open-before-search")) {
        section.open = section.dataset.openBeforeSearch === "true";
        delete section.dataset.openBeforeSearch;
      }
      if (!matrixView() && shown) visible += total;
    }
    for (const {row, cells, other} of rows) {
      let shown = allowed === null || (other && allows("unplaced"));
      for (const {cell, role} of cells) {
        const included = allows(role);
        cell.classList.toggle("placement-filter-masked", !included);
        if (included) shown = true;
      }
      shown = shown && matches.has(row.dataset.system);
      row.classList.toggle("placement-filter-hidden", !shown);
      if (matrixView() && shown && matchesGroup(row)) visible++;
    }
    for (const input of options.querySelectorAll("input")) input.checked = allows(input.value);
    summary.textContent = allowed === null ? "· All" : allowed.size === 1
      ? "· " + labels.get(Array.from(allowed)[0]) : "· " + allowed.size + " selected";
    empty.hidden = visible > 0;
  }

  function showOptions() {
    const previous = document.activeElement;
    const next = document.createDocumentFragment();
    for (const [role, label] of labels) {
      const wrapper = document.createElement("span");
      wrapper.className = "placement-filter-option";
      const text = document.createElement("label");
      const check = document.createElement("input");
      check.type = "checkbox";
      check.value = role;
      check.addEventListener("change", () => {
        if (allowed === null) allowed = new Set(labels.keys());
        if (check.checked) allowed.add(role);
        else allowed.delete(role);
        if ([...labels.keys()].every(key => allowed.has(key))) allowed = null;
        renderFilters();
      });
      text.append(check, label);
      const only = document.createElement("button");
      only.type = "button";
      only.value = role;
      only.textContent = "Only";
      only.setAttribute("aria-label", "Show only " + label);
      only.onclick = () => { allowed = new Set([role]); renderFilters(); };
      wrapper.append(text, only);
      next.append(wrapper);
    }
    const restoreFocus = options.contains(previous);
    options.replaceChildren(next);
    if (restoreFocus) {
      const replacement = Array.from(options.querySelectorAll("button, input")).find(
        node => node.tagName === previous.tagName && node.value === previous.value);
      (replacement || controls.querySelector("summary")).focus({preventScroll:true});
    }
    renderFilters();
  }

  function readTables() {
    const previous = labels;
    labels = new Map();
    systemNodes = new Map();
    for (const node of views.querySelectorAll(".system-highlight")) node.classList.remove("system-highlight");
    for (const node of views.querySelectorAll(".placement-filter-masked")) node.classList.remove("placement-filter-masked");
    for (const node of views.querySelectorAll("li[data-system],tr[data-system]")) {
      const id = node.dataset.system;
      if (!systemNodes.has(id)) systemNodes.set(id, []);
      systemNodes.get(id).push(node);
    }
    list = Array.from(views.querySelectorAll("#by-handheld td li[data-system][data-state]"));
    outside = Array.from(views.querySelectorAll("#by-handheld .outside"), section => ({
      section, items:Array.from(section.querySelectorAll("li[data-system]")), count:section.querySelector(".total")
    }));
    const outsideSystems = new Set(outside.flatMap(({items}) => items.map(node => node.dataset.system)));
    const tableLabels = new Map();
    rows = Array.from(views.querySelectorAll("#matrix tbody tr[data-system]"), row => {
      const cells = [];
      for (const cell of row.querySelectorAll("td[data-state]")) {
        const role = cell.dataset.state;
        const label = cell.textContent.trim();
        if (!role || !label || role === "no_proposal") continue;
        cells.push({cell, role});
        if (!tableLabels.has(role)) tableLabels.set(role, label);
      }
      return {row, cells, other:outsideSystems.has(row.dataset.system) || cells.length === 0};
    });
    const available = matrixView() ? new Set(tableLabels.keys()) :
      new Set(list.filter(item => !item.hidden).map(item => item.dataset.state));
    for (const key of document.querySelectorAll(".assignment-key [data-key]")) {
      const role = key.dataset.key;
      if (!available.has(role)) continue;
      const label = key.querySelector('[id]')?.textContent.trim() || tableLabels.get(role);
      if (label) labels.set(role, label);
    }
    for (const role of available) {
      if (!labels.has(role)) labels.set(role, tableLabels.get(role) || role.replaceAll("_", " "));
    }
    if (outsideSystems.size || (matrixView() && rows.some(entry => entry.other))) {
      labels.set("unplaced", "Unplaced");
    }
    // Keep a selected filter visible if the next criterion yields no such placements.
    for (const role of allowed || []) {
      if (!labels.has(role)) labels.set(role, previous.get(role) || role);
    }
    highlighted = null;
    focused = systemAt(document.activeElement);
    hovered = null;
    updateHighlight();
    showOptions();
  }

  function systemAt(element) {
    const node = element?.closest?.("li[data-system],tr[data-system]");
    return node && views.contains(node) ? node.dataset.system : null;
  }

  function updateHighlight() {
    const id = hovered || focused;
    if (id === highlighted) return;
    for (const node of systemNodes.get(highlighted) || []) node.classList.remove("system-highlight");
    for (const node of systemNodes.get(id) || []) node.classList.add("system-highlight");
    highlighted = id;
  }

  views.addEventListener("pointerover", event => { hovered = systemAt(event.target); updateHighlight(); });
  views.addEventListener("pointerout", event => { hovered = systemAt(event.relatedTarget); updateHighlight(); });
  views.addEventListener("focusin", event => { focused = systemAt(event.target); hovered = null; updateHighlight(); });
  views.addEventListener("focusout", event => { focused = systemAt(event.relatedTarget); updateHighlight(); });
  document.getElementById("placement-filter-all").onclick = () => { allowed = null; readTables(); };
  document.addEventListener("placements-updated", readTables);
  function syncView() {
    const active = matrixView() ? "matrix" : "by-handheld";
    if (document.body.dataset.tableView === active) return;
    document.body.dataset.tableView = active;
    for (const link of viewLinks) {
      if (link.hash === "#" + active) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
    readTables();
  }

  for (const link of viewLinks) {
    link.addEventListener("click", event => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      if (link.hash === "#" + document.body.dataset.tableView) return;
      // Switching tables is an in-place action. Keep the fragment shareable without jumping to the section.
      history.pushState(null, "", link.hash);
      syncView();
    });
  }
  window.addEventListener("popstate", syncView);
  window.addEventListener("hashchange", syncView);
  search.addEventListener("input", renderFilters);
  group.addEventListener("change", renderFilters);
  syncView();
  controls.hidden = false;
  document.getElementById("system-search-field").hidden = false;
})();
