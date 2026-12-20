(() => {
  const views = document.querySelector(".table-views");
  const viewLinks = document.querySelectorAll(".view-links a");
  const controls = document.getElementById("placement-filter");
  const toggle = document.getElementById("filter-toggle");
  function showFilters(open) {
    controls.hidden = !open;
    toggle.setAttribute("aria-expanded", String(open));
  }
  toggle.onclick = () => showFilters(controls.hidden);
  showFilters(false);
  toggle.hidden = false;
  const options = controls.querySelector(".placement-filter-options");
  const search = document.getElementById("system-search");
  const normalize = (text) =>
    text
      .normalize("NFKD")
      .toLowerCase()
      .replace(/\p{M}/gu, "")
      .replace(/\+/g, "plus")
      .replace(/[^\p{L}\p{N}]/gu, "");
  const terms = new Map(
    Object.entries(JSON.parse(document.getElementById("system-search-data").textContent)).map(
      ([id, names]) => [id, names.map(normalize)],
    ),
  );
  const group = document.getElementById("group");
  const defaults = MapperState.tableDefaults;
  const modes = document.getElementById("mode-visibility");
  const reasons = document.getElementById("reason-visibility");
  const notes = document.getElementById("note-visibility");
  const summary = document.getElementById("placement-filter-summary");
  const empty = document.getElementById("placement-filter-empty");
  const last = MapperState.view("table");
  search.value = last.search;
  group.value = last.category;
  if (!location.hash && last.view === "matrix") history.replaceState(history.state, "", "#matrix");
  let allowed = last.roles === null ? null : new Set(last.roles);
  let labels = new Map();
  let list;
  let rows;
  let outside;
  let systemNodes;
  let highlighted;
  let keyboardHighlight = false;
  let scroller,
    compact,
    columns = [];
  let headerFrame;

  const matrixView = () => location.hash === "#matrix";
  const matchesGroup = (node) =>
    !group.value || group.selectedOptions[0].dataset.kinds.split(" ").includes(node.dataset.kind);
  const allows = (role) => allowed === null || allowed.has(role);

  function scheduleHeaders() {
    if (!headerFrame) headerFrame = requestAnimationFrame(updateHeaders);
  }

  function readHeaders() {
    if (compact) {
      compact.classList.remove("is-pinned");
      compact.replaceChildren();
    }
    for (const { header } of columns) {
      delete header.dataset.offscreen;
      header.removeAttribute("aria-description");
    }
    const section = document.getElementById(matrixView() ? "matrix" : "by-handheld");
    scroller = section.querySelector(".table-scroll");
    compact = section.querySelector(".compact-headers");
    columns = Array.from(scroller.querySelectorAll('thead th[scope="col"]'), (header) => {
      const label = document.createElement("span");
      // The device name precedes the optional second line for dual-screen handhelds.
      label.textContent = header.firstChild.textContent;
      if (header.dataset.device) label.dataset.device = header.dataset.device;
      else label.className = "system-column";
      return { header, label };
    });
    compact.replaceChildren(...columns.map((column) => column.label));
    scheduleHeaders();
  }

  function updateHeaders() {
    headerFrame = null;
    const pin = compact.getBoundingClientRect();
    const head = scroller.querySelector("thead").getBoundingClientRect();
    const pinned = head.bottom <= pin.height && pin.bottom > 0 && head.height > 0;
    const top = pinned ? pin.bottom : 0;
    const bottom = document.documentElement.clientHeight;
    const above = new Set(),
      below = new Set();
    for (const node of systemNodes.get(highlighted) || []) {
      if (!scroller.contains(node)) continue;
      const rect = node.getBoundingClientRect();
      if (!rect.height) continue; // Excludes filtered rows and list entries.
      const offscreen = rect.bottom <= top ? above : rect.top >= bottom ? below : null;
      if (!offscreen) continue;
      if (node.tagName === "LI") {
        offscreen.add(node.closest("td").cellIndex);
      } else {
        for (const cell of node.querySelectorAll("td[data-state]:not(.placement-filter-masked)")) {
          if (cell.dataset.state !== "no_proposal") offscreen.add(cell.cellIndex);
        }
      }
    }
    // Read table geometry before positioning labels to avoid reflow per column.
    const origin = pin.left + compact.clientLeft;
    const bounds = pinned ? columns.map(({ header }) => header.getBoundingClientRect()) : [];
    compact.classList.toggle("is-pinned", pinned);
    columns.forEach(({ header, label }, index) => {
      if (pinned) {
        label.style.left = bounds[index].left - origin + "px";
        label.style.width = bounds[index].width + "px";
      }
      const up = above.has(index),
        down = below.has(index);
      const arrow = up && down ? "↕" : up ? "↑" : down ? "↓" : undefined;
      if (header.dataset.offscreen === arrow) return;
      if (arrow) {
        header.dataset.offscreen = label.dataset.offscreen = arrow;
        const direction = up && down ? "above and below" : up ? "above" : "below";
        header.setAttribute(
          "aria-description",
          "Highlighted system has placements " + direction + " the viewport.",
        );
      } else {
        delete header.dataset.offscreen;
        delete label.dataset.offscreen;
        header.removeAttribute("aria-description");
      }
    });
  }

  const coverage = document.getElementById("coverage-counts");
  for (const button of coverage.querySelectorAll("button")) {
    button.onclick = () => {
      const section = document.getElementById(button.getAttribute("aria-controls"));
      section.open = true;
      section.querySelector("summary").focus({ preventScroll: true });
      section.scrollIntoView({ block: "start" });
    };
  }

  function updateCounts(byDevice, collection, filtered) {
    const { primary, partial, unplaced } = collection;
    const total = document.getElementById("coverage-total").textContent;
    document.getElementById("matching-systems").textContent =
      filtered && total ? "Showing " + (primary.size + unplaced) + " of " + total + " systems" : "";
    document.getElementById("coverage-full").textContent = primary.size - partial;
    document.getElementById("coverage-partial").textContent = partial;
    document.getElementById("coverage-unplaced").textContent = unplaced;
    for (const button of coverage.querySelectorAll("button")) {
      button.disabled = matrixView() || button.querySelector("strong").textContent === "0";
    }
    coverage.hidden = !document.getElementById("unplaced-list");
    const overlap = document.getElementById("placement").value !== "single";
    for (const entry of document.querySelectorAll(".assignment-key li")) {
      const role = entry.dataset.key;
      entry.hidden = role === "secondary" && !overlap;
      entry.querySelector("strong").textContent = collection[role].size;
      entry.classList.toggle("filtered-role", !allows(role));
    }
    for (const header of views.querySelectorAll("thead th[data-device], .compact-headers > [data-device]")) {
      const systems = byDevice.get(header.dataset.device);
      let primary = 0;
      for (const role of systems.values()) if (role === "primary") primary++;
      const secondary = systems.size - primary;
      let counts = header.querySelector(".placement-counts");
      if (!counts) {
        counts = document.createElement("span");
        counts.className = "placement-counts";
        counts.setAttribute("role", "img");
        header.append(counts);
      }
      counts.textContent = "★ " + primary + (overlap ? "\u2003◎ " + secondary : "");
      counts.title = "Primary: " + primary + (overlap ? ", Also fits: " + secondary : "");
      counts.setAttribute("aria-label", counts.title);
    }
  }

  function renderFilters() {
    MapperState.remember("table", {
      view: matrixView() ? "matrix" : "by-handheld",
      search: search.value,
      category: group.value,
      roles: allowed === null ? null : [...allowed],
      modeVisibility: modes.value,
      reasonVisibility: reasons.value,
      noteVisibility: notes.value,
      editPrimaries: document.getElementById("edit-primaries").ariaPressed === "true",
    });
    const query = normalize(search.value);
    const matches = new Set();
    for (const [id, names] of terms) {
      if (!query || names.some((name) => name.includes(query))) matches.add(id);
    }
    // Both views share the same assignments. Count each matching system once per device.
    const byDevice = new Map();
    for (const col of views.querySelectorAll("#by-handheld td[data-device]"))
      byDevice.set(col.dataset.device, new Map());
    const collection = { primary: new Set(), secondary: new Set(), partial: 0, unplaced: 0 };
    let visible = 0;
    for (const item of list) {
      const { system, state } = item.dataset;
      const matched = matches.has(system) && !item.hidden && matchesGroup(item);
      if (matched) collection[state].add(system);
      const shown = matches.has(system) && allows(state);
      item.classList.toggle("placement-filter-hidden", !shown);
      if (shown && matched) {
        if (!matrixView()) visible++;
        const systems = byDevice.get(item.closest("td").dataset.device);
        if (state === "primary" || !systems.has(system)) systems.set(system, state);
      }
    }
    for (const { section, items, count } of outside) {
      let total = 0;
      for (const item of items) {
        const match = matches.has(item.dataset.system) && matchesGroup(item);
        item.classList.toggle("placement-filter-hidden", !match);
        if (match) total++;
      }
      if (section.id === "partial-list") collection.partial = total;
      else if (section.id === "unplaced-list") collection.unplaced = total;
      const shown = total > 0;
      count.textContent = "(" + total + ")";
      section.classList.toggle("placement-filter-hidden", !shown);
      if (query && shown && !section.hasAttribute("data-open-before-search")) {
        section.dataset.openBeforeSearch = String(section.open);
        section.open = true;
      } else if (!query && section.hasAttribute("data-open-before-search")) {
        section.open = section.dataset.openBeforeSearch === "true";
        delete section.dataset.openBeforeSearch;
      }
    }
    updateCounts(byDevice, collection, query || group.value);
    for (const { row, cells, other } of rows) {
      let shown = allowed === null || (other && allows("unplaced"));
      for (const { cell, role } of cells) {
        const included = allows(role);
        cell.classList.toggle("placement-filter-masked", !included);
        if (included) shown = true;
      }
      shown = shown && matches.has(row.dataset.system);
      row.classList.toggle("placement-filter-hidden", !shown);
      if (matrixView() && shown && matchesGroup(row)) visible++;
    }
    for (const input of options.querySelectorAll("input")) {
      input.checked = allows(input.value);
      input.disabled = input.checked && allowed?.size === 1;
    }
    const count = [
      query,
      group.value,
      allowed !== null,
      modes.value !== defaults.modeVisibility,
      reasons.value !== defaults.reasonVisibility,
      notes.value !== defaults.noteVisibility,
    ].filter(Boolean).length;
    summary.textContent = count ? " (" + count + ")" : "";
    document.getElementById("placement-filter-all").disabled = !count;
    empty.hidden = visible > 0;
    scroller.closest(".placement-table").hidden = !visible;
    scheduleHeaders();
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
        if ([...labels.keys()].every((key) => allowed.has(key))) allowed = null;
        renderFilters();
      });
      text.append(check, label);
      const only = document.createElement("button");
      only.type = "button";
      only.value = role;
      only.textContent = "Only";
      only.setAttribute("aria-label", "Show only " + label);
      only.onclick = () => {
        allowed = new Set([role]);
        renderFilters();
      };
      wrapper.append(text, only);
      next.append(wrapper);
    }
    const restoreFocus = options.contains(previous);
    options.replaceChildren(next);
    if (restoreFocus) {
      const replacement = Array.from(options.querySelectorAll("button, input")).find(
        (node) => node.tagName === previous.tagName && node.value === previous.value,
      );
      (replacement || toggle).focus({ preventScroll: true });
    }
    renderFilters();
  }

  function readTables() {
    labels = new Map();
    systemNodes = new Map();
    for (const node of views.querySelectorAll(".system-highlight")) node.classList.remove("system-highlight");
    for (const node of views.querySelectorAll(".placement-filter-masked"))
      node.classList.remove("placement-filter-masked");
    for (const node of views.querySelectorAll("li[data-system],tr[data-system]")) {
      const id = node.dataset.system;
      if (!systemNodes.has(id)) systemNodes.set(id, []);
      systemNodes.get(id).push(node);
    }
    list = Array.from(views.querySelectorAll("#by-handheld td li[data-system][data-state]"));
    outside = Array.from(
      views.querySelectorAll("#outside > details[id], #unplaced-list > details"),
      (section) => ({
        section,
        items: Array.from(section.querySelectorAll("li[data-system]")),
        count: section.querySelector(":scope > summary > span"),
      }),
    );
    const tableLabels = new Map();
    rows = Array.from(views.querySelectorAll("#matrix tbody tr[data-system]"), (row) => {
      const cells = [];
      for (const cell of row.querySelectorAll("td[data-state]")) {
        const role = cell.dataset.state;
        const label = cell.textContent.trim();
        if (!role || !label || role === "no_proposal") continue;
        cells.push({ cell, role });
        if (!tableLabels.has(role)) tableLabels.set(role, label);
      }
      return { row, cells, other: !!row.dataset.unplaced };
    });
    const available = matrixView()
      ? new Set(tableLabels.keys())
      : new Set(list.filter((item) => !item.hidden).map((item) => item.dataset.state));
    for (const key of document.querySelectorAll(".assignment-key [data-key]")) {
      const role = key.dataset.key;
      if (!available.has(role)) continue;
      const label = key.querySelector("[id]")?.textContent.trim() || tableLabels.get(role);
      if (label) labels.set(role, label);
    }
    for (const role of available) {
      if (!labels.has(role)) labels.set(role, tableLabels.get(role) || role.replaceAll("_", " "));
    }
    if (matrixView() && rows.some((entry) => entry.other)) labels.set("unplaced", "Unplaced modes");
    if (document.getElementById("unplaced-list") && allowed) {
      allowed = new Set([...allowed].filter((role) => labels.has(role)));
      if (!allowed.size || allowed.size === labels.size) allowed = null;
    }
    document.getElementById("role-filters").hidden = labels.size < 2;
    highlighted = null;
    readHeaders();
    updateHighlight(
      document.activeElement?.matches(":focus-visible") ? systemAt(document.activeElement) : null,
      true,
    );
    showOptions();
  }

  function systemAt(element) {
    const node = element?.closest?.("li[data-system],tr[data-system]");
    return node && views.contains(node) ? node.dataset.system : null;
  }

  function updateHighlight(id, fromKeyboard = false) {
    keyboardHighlight = Boolean(id) && fromKeyboard;
    if (id === highlighted) return;
    for (const node of systemNodes.get(highlighted) || []) node.classList.remove("system-highlight");
    for (const node of systemNodes.get(id) || []) node.classList.add("system-highlight");
    highlighted = id;
    scheduleHeaders();
  }

  function highlightPointer(event) {
    updateHighlight(systemAt(event.target));
  }
  views.addEventListener("pointermove", highlightPointer);
  views.addEventListener("pointerdown", highlightPointer);
  views.addEventListener("pointerout", (event) => {
    // Keyboard navigation may scroll the table underneath a stationary pointer.
    if (!keyboardHighlight) updateHighlight(systemAt(event.relatedTarget));
  });
  views.addEventListener("focusin", (event) => {
    if (event.target.matches(":focus-visible")) updateHighlight(systemAt(event.target), true);
  });
  views.addEventListener("focusout", () => {
    if (keyboardHighlight) updateHighlight(null);
  });
  views.addEventListener("keydown", (event) => {
    updateHighlight(systemAt(event.target), true);
  });
  document.getElementById("placement-filter-all").onclick = () => {
    allowed = null;
    search.value = group.value = "";
    if (
      modes.value !== defaults.modeVisibility ||
      reasons.value !== defaults.reasonVisibility ||
      notes.value !== defaults.noteVisibility
    ) {
      modes.value = defaults.modeVisibility;
      reasons.value = defaults.reasonVisibility;
      notes.value = defaults.noteVisibility;
      modes.dispatchEvent(new Event("change"));
    } else readTables();
    toggle.focus();
  };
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
    link.addEventListener("click", (event) => {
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
  window.addEventListener("scroll", scheduleHeaders, { passive: true });
  window.addEventListener("resize", scheduleHeaders);
  for (const region of views.querySelectorAll(".table-scroll"))
    region.addEventListener("scroll", scheduleHeaders, { passive: true });
  if (window.ResizeObserver) {
    const resize = new ResizeObserver(scheduleHeaders);
    resize.observe(document.querySelector("main"));
    for (const head of views.querySelectorAll("thead")) resize.observe(head);
  }
  syncView();

  document.getElementById("placement-filter-all").hidden = false;
  search.hidden = false;
})();
