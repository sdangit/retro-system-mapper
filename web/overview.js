(async () => {
  "use strict";
  const db = JSON.parse(document.getElementById("criteria-data").textContent);
  const $ = (id) => document.getElementById(id);
  function element(tag, text) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function link(text, url) {
    const anchor = element("a", text);
    anchor.href = url;
    return anchor;
  }
  let excludedSystems = SystemSelection.read();
  $("edit-primaries").checked = MapperState.view("table").editPrimaries;
  const hideModes = $("hide-modes");
  hideModes.checked = MapperState.view("table").hideModes;
  const saved = readMappingSettings(db.rows);
  function moveButtons(name, items, index, applyOrder) {
    return [-1, 1].map((step) => {
      const position = index + step;
      const button = element("button", step < 0 ? "↑" : "↓");
      button.type = "button";
      button.disabled = position < 0 || position >= items.length;
      const label = (step < 0 ? "Move up, " : "Move down, ") + name;
      button.setAttribute("aria-label", label);
      button.title = label;
      button.onclick = async () => {
        const next = [...items];
        [next[index], next[position]] = [next[position], next[index]];
        await applyOrder(next);
        const other = (step < 0 ? "Move down, " : "Move up, ") + name;
        const target =
          document.querySelector('button[aria-label="' + CSS.escape(label) + '"]:enabled') ||
          document.querySelector('button[aria-label="' + CSS.escape(other) + '"]:enabled');
        target?.focus();
      };
      return button;
    });
  }
  const picks = new Map(Object.entries(saved.picks || {}));
  $("priority").value = saved.priority === "controls" ? "controls" : "display";
  $("combine-screens").checked = saved.combineScreens === true;
  $("screen-emphasis").value = saved.screenEmphasis || "equal";
  $("use-one-panel").checked = saved.useOnePanel === true;
  $("allow-different").checked = saved.allowDifferent ?? true;
  $("minimum").value = Number.isFinite(saved.minimum)
    ? Math.min(100, Math.max(0, saved.minimum))
    : DEFAULT_MINIMUM_COVERAGE;
  $("scaling").value = saved.scaling === "integer" ? "integer" : "aspect";
  $("placement").value = saved.placement === "single" ? "single" : "overlap";
  const columns = Array.from(document.querySelectorAll("#by-handheld tbody td"));
  const devices = columns.map((column) => column.dataset.device);
  const defaults = Object.keys(db.devices);
  const reserved = new Set(
    Array.from(document.querySelectorAll("#by-handheld thead th"))
      .filter((th) => th.querySelector("small"))
      .map((th) => th.dataset.device),
  );
  const modelIndex = new Map(db.models.map((model) => [model.id, model]));
  const originalFacts = Object.fromEntries(Object.entries(db.rows).map(([key, row]) => [key, row.devices]));
  const collection = HandheldCollection.settings(defaults);
  let collectionOrder = collection.order;
  let selected = collection.ids.filter((id) => modelIndex.has(id) || defaults.includes(id));
  const table = document.querySelector("#matrix tbody");
  const names = new Map(Array.from(table.rows, (tr) => [tr.dataset.system, db.rows[tr.dataset.system].name]));
  const labels = db.labels;
  const deviceName = (id) => db.devices[id];
  const tierNames = [
    "",
    "Early 2D",
    "Late 2D and PlayStation",
    "N64, Dreamcast and PSP",
    "GameCube, Wii and PS2",
    "Wii U, PS3, Xbox 360 and Switch",
    "PS4 and Xbox One class",
  ];
  function sourceLinks(parent, refs) {
    for (const ref of refs) {
      const source = db.performance.sources[ref];
      if (source?.url) parent.append(" · ", link(source.title || source.description, source.url));
    }
  }
  function showProfile(id) {
    $("performance-title").textContent = deviceName(id) + " · Performance";
    const panel = $("performance-profile");
    const profile = db.performance.devices[id];
    panel.replaceChildren();
    if (!profile) {
      panel.append(element("p", "Performance research pending for this model."));
      return;
    }
    const lead = element(
      "p",
      profile.comfortable_tier == null
        ? "System-specific estimates"
        : "Estimated comfortable range · " + tierNames[profile.comfortable_tier],
    );
    if (profile.catalog_upcoming)
      lead.append(" · RetroCatalog lists this model as upcoming. Its scores are pre-release estimates.");
    sourceLinks(lead, profile.sources || []);
    const observations = element("ul");
    for (const [key, entry] of Object.entries(profile.systems).sort(([a], [b]) =>
      names.get(a).localeCompare(names.get(b)),
    )) {
      const li = element("li");
      const score = entry.catalog_score == null ? "" : " · RetroCatalog " + entry.catalog_score + "/100";
      li.append(element("strong", names.get(key) + " · " + entry.rating + score), " · " + entry.note);
      sourceLinks(li, entry.sources);
      observations.append(li);
    }
    panel.append(lead);
    if (profile.score_source)
      panel.append(
        element(
          "p",
          "RetroCatalog scores are editorial estimates. 100/100 is its highest grade. Individual games, emulator builds and settings can vary.",
        ),
      );
    if (Number.isFinite(profile.anchor_scores?.currentGen)) {
      const modern = element(
        "li",
        "Modern · RetroCatalog " + profile.anchor_scores.currentGen + "/100 · Broad category",
      );
      sourceLinks(modern, [profile.score_source]);
      observations.append(modern);
    }
    panel.append(observations);
  }
  document.querySelector(".table-views").addEventListener("click", (event) => {
    const header = event.target.closest(".profile-button");
    if (!header) return;
    showProfile(header.closest("th").dataset.device);
    $("performance-info").showModal();
  });

  function editButton(key, index, text) {
    const button = element("button", text);
    button.type = "button";
    button.className = "edit-entry";
    button.dataset.mode = index;
    button.setAttribute(
      "aria-label",
      "Change primary for " +
        [names.get(key), db.rows[key].display_modes[index].label].filter(Boolean).join(" · "),
    );
    button.onclick = () => {
      const mode = db.rows[key].display_modes[index];
      const preference = pickKey(key, mode);
      const result = rankPlacements(db.rows[key], index, settings(), picks.get(preference));
      const target = $("primary-target");
      $("primary-title").textContent = [names.get(key), mode.label].filter(Boolean).join(" · ");
      target.replaceChildren(
        new Option(
          result.automatic
            ? "Automatic · " + deviceName(result.automatic)
            : "Automatic · no qualifying handheld",
          "",
        ),
      );
      for (const id of result.available) {
        const layout = layoutLabels[result.layouts?.[id]];
        target.add(new Option([deviceName(id), layout].filter(Boolean).join(" · "), id));
      }
      target.value = result.available.includes(picks.get(preference)) ? picks.get(preference) : "";
      const dialog = $("primary-editor");
      $("apply-primary").onclick = () => {
        if (target.value) picks.set(preference, target.value);
        else picks.delete(preference);
        const previousCell = button.closest("td");
        const view = button.closest("section[id]");
        const choice = target.selectedOptions[0].text;
        dialog.close();
        save();
        const selector =
          '[data-system="' + CSS.escape(key) + '"] button.edit-entry[data-mode="' + index + '"]';
        const preferredCell =
          previousCell &&
          view.querySelector('td[data-device="' + CSS.escape(target.value || result.automatic || "") + '"]');
        const next =
          preferredCell?.querySelector(selector) || view.querySelector(selector) || $("edit-primaries");
        for (let detail = next.closest("details"); detail; detail = detail.parentElement.closest("details"))
          detail.open = true;
        next.focus({ preventScroll: true });
        $("primary-status").textContent = $("primary-title").textContent + " · " + choice;
      };
      dialog.showModal();
      target.focus();
    };
    return button;
  }
  function modeSuffix(text) {
    const span = element("span", text);
    span.className = "mode-suffix";
    return span;
  }
  function addGameNote(parent, key) {
    const note = db.rows[key].game_note;
    if (!note) return;
    const details = element("details");
    details.className = "game-note";
    const summary = element("summary", "Game notes");
    summary.setAttribute("aria-label", "Game notes for " + names.get(key));
    details.append(summary, element("span", note));
    parent.append(details);
  }
  function labeledItem(key, role, entries) {
    const item = element("li");
    Object.assign(item.dataset, { system: key, kind: db.rows[key].kind, state: role });
    if (db.marks[role]) {
      const mark = element("span", db.marks[role]);
      mark.className = "assignment-mark";
      mark.setAttribute("aria-hidden", "true");
      mark.title = labels[role];
      item.append(mark);
    }
    const base = names.get(key);
    const grouped = entries.length > 1;
    const folded = hideModes.checked && grouped;
    const text = element(folded ? "details" : "span");
    if (folded) {
      text.className = "mode-list";
      const summary = element("summary", base);
      if (db.marks[role]) summary.setAttribute("aria-describedby", "key-" + role);
      text.append(summary);
    } else if (grouped) text.append(base);
    const links = grouped ? modeSuffix(folded ? "" : " (") : text;
    if (grouped) text.append(links);
    entries.forEach(({ name, label, target, reason, mode }, i) => {
      if (i && !folded) links.append(", ");
      const textLabel = grouped ? label : base;
      const a = $("edit-primaries").checked ? editButton(key, mode, textLabel) : link(textLabel, target);
      if (!grouped && !hideModes.checked && label) a.append(modeSuffix(" (" + label + ")"));
      a.title = hideModes.checked ? name + " · " + reason : reason;
      if (hideModes.checked && !grouped && a.tagName === "A") a.setAttribute("aria-label", name);
      if (db.marks[role]) a.setAttribute("aria-describedby", "key-" + role);
      links.append(a);
    });
    if (grouped && !folded) links.append(")");
    const content = element("div");
    content.append(text);
    addGameNote(content, key);
    item.append(content);
    return item;
  }
  function inspect(key, id, reason, sourceMode, name, layout) {
    const dialog = $("fit-info");
    dialog.querySelector("h2").textContent = name + " · " + deviceName(id);
    const note = db.rows[key].game_note;
    dialog.querySelector("p").textContent = reason + (note ? " Game notes · " + note : "");
    const links = dialog.querySelector("div");
    links.replaceChildren(
      link("Compare displays", displayLink(key, id, sourceMode, layout)),
      " · ",
      link("Core bindings and system evidence", "review.html#" + key),
    );
    if (db.rows[key].controller_source) {
      links.append(" · ", link("Original controller and bindings", db.rows[key].controller_source));
      if (db.rows[key].binding_source)
        links.append(" · ", link("Emulator key mapping", db.rows[key].binding_source));
      const model = modelIndex.get(id);
      if (model?.hardware) links.append(" · ", link("Handheld hardware", model.hardware));
      if (model?.sheet) links.append(" · ", link("Handheld controls", model.sheet));
    }
    const history = db.rows[key].history;
    if (history.year)
      links.append(
        " · ",
        link("Release year " + history.year, db.history_sources[history.year_source.split("#")[0]]),
      );
    if (history.generation) {
      links.append(
        " · ",
        link(
          "Gen " + history.generation + " · " + history.generation_family,
          db.history_sources[history.generation_source],
        ),
      );
      if (history.generation_note) dialog.querySelector("p").append(" " + history.generation_note);
    }
    const profile = db.performance.devices[id];
    if (profile?.score_source) sourceLinks(links, [profile.score_source]);
    dialog.showModal();
  }
  function displayLink(key, id, sourceMode, layout) {
    const params = new URLSearchParams({ collection: JSON.stringify(selected), scaling: $("scaling").value });
    if (!key) return "display.html?" + params;
    params.set("system", key);
    params.set("device", id);
    if (layout) params.set("layout", layout);
    if (sourceMode != null) params.set("mode", sourceMode);
    return "display.html?" + params;
  }
  const exportButton = $("export-mapping");
  let snapshot;
  exportButton.onclick = () => downloadJson("handheld-mapping.json", snapshot);
  function settings() {
    return {
      priority: $("priority").value,
      scaling: $("scaling").value,
      allowDifferent: $("allow-different").checked,
      combineScreens: $("combine-screens").checked,
      screenEmphasis: $("screen-emphasis").value,
      useOnePanel: $("use-one-panel").checked,
      minimum: $("minimum").valueAsNumber,
      placement: $("placement").value,
      picks: Object.fromEntries(picks),
    };
  }

  function draw() {
    const options = settings();
    const count = [...names.keys()].filter((key) => !excludedSystems.has(key)).length;
    $("system-selection-link").textContent = "Systems included: " + count + " of " + names.size + " · Edit";
    $("screen-emphasis").disabled = !options.combineScreens;
    $("minimum").disabled = !options.allowDifferent;
    document.querySelector('.mast nav a[href^="display.html"]').href = displayLink();
    snapshot = {
      format: "retro-system-mapper/folders-v1",
      catalog_sha256: db.catalog_sha256,
      devices: [...selected],
      collectionOrder,
      ...options,
      systems: {},
    };
    snapshot.picks = {};
    $("placement-filter-empty").textContent = count
      ? "No systems match these filters."
      : "No systems included. Choose systems in System explorer.";
    const buckets = new Map(),
      visibleRoles = new Set();
    const lists = columns.map(() => element("ul"));
    const matrix = document.createDocumentFragment();
    for (const [key, base] of names) {
      if (excludedSystems.has(key)) continue;
      const facts = db.rows[key];
      const system = { targets: {}, modes: [], outside: "" };
      snapshot.systems[key] = system;
      const assignments = devices.map(() => new Map());
      for (const [i, mode] of facts.display_modes.entries()) {
        const name = mode.label ? base + " (" + mode.label + ")" : base;
        const preference = pickKey(key, mode);
        if (picks.has(preference)) snapshot.picks[preference] = picks.get(preference);
        const result = rankPlacements(facts, i, options, picks.get(preference));
        const targets = Object.fromEntries(
          Object.entries(result.states).filter(
            ([, role]) => options.placement === "overlap" || role === "primary",
          ),
        );
        const layouts = Object.fromEntries(
          Object.entries(result.layouts || {}).filter(([id]) => targets[id]),
        );
        system.modes.push({
          index: i,
          name: mode.name,
          primary: result.first,
          targets,
          layouts,
          emphases: Object.fromEntries(Object.entries(result.emphases || {}).filter(([id]) => targets[id])),
          outside: result.outside,
        });
        for (const [id, role] of Object.entries(targets)) {
          if (!system.targets[id] || role === "primary") system.targets[id] = role;
        }
        const row = element("tr");
        Object.assign(row.dataset, { system: key, kind: facts.kind, mode: i, default: result.first });
        const header = element("th");
        header.scope = "row";
        const action = $("edit-primaries").checked
          ? editButton(key, i, base)
          : link(base, "review.html#" + key);
        if (!hideModes.checked && mode.label) action.append(modeSuffix(" (" + mode.label + ")"));
        if (hideModes.checked && mode.label) {
          action.title = name;
          if (action.tagName === "A") action.setAttribute("aria-label", name);
        }
        header.append(action);
        addGameNote(header, key);
        if (result.outside) {
          header.append(element("small", result.outside));
          if (!buckets.has(result.outside)) buckets.set(result.outside, []);
          buckets
            .get(result.outside)
            .push([
              key,
              { name, label: mode.label, mode: i, target: "review.html#" + key, reason: result.outside },
            ]);
        }
        row.append(header);
        devices.forEach((id, index) => {
          const cell = element("td"),
            role = targets[id];
          const layout = result.layouts?.[id];
          const emphasis = result.emphases?.[id];
          const emphasisLabel =
            emphasis && options.screenEmphasis !== "equal" ? emphasisLabels[emphasis] : "";
          const pairedLCD = mode.layout === "stacked" || mode.layout === "side_by_side";
          const label =
            pairedLCD && layout
              ? mode.label + " → " + layoutLabels[layout] + " on one display"
              : [mode.label, layoutLabels[layout], emphasisLabel].filter(Boolean).join(" · ");
          const placementName = label ? base + " (" + label + ")" : base;
          const reason = result.reasons[id] || "Outside this device’s placement scope.";
          if (role || !result.states[id]) {
            const button = element("button", role ? labels[role] : "—");
            button.type = "button";
            button.className = "fit-button";
            button.title = reason;
            button.setAttribute(
              "aria-label",
              name + " on " + deviceName(id) + " · " + (labels[role] || reason),
            );
            button.onclick = () => inspect(key, id, reason, i, placementName, layout);
            cell.append(button);
          }
          if (role) {
            cell.dataset.state = role;
            visibleRoles.add(role);
            if (!assignments[index].has(role)) assignments[index].set(role, []);
            assignments[index]
              .get(role)
              .push({ name: placementName, label, mode: i, target: displayLink(key, id, i, layout), reason });
          }
          row.append(cell);
        });
        matrix.append(row);
      }
      if (!Object.keys(system.targets).length) {
        const issues = new Set(system.modes.map((m) => m.outside));
        system.outside = issues.size === 1 ? system.modes[0].outside : "No qualifying mode.";
      }
      assignments.forEach((roles, index) => {
        for (const [role, entries] of roles) lists[index].append(labeledItem(key, role, entries));
      });
    }
    table.replaceChildren(matrix);
    columns.forEach((col, index) => col.replaceChildren(lists[index]));
    $("outside").replaceChildren();
    for (const [label, entries] of buckets) {
      const section = element("details");
      section.className = "outside";
      const summary = element("summary", label + " ");
      const count = element("span", "(" + entries.length + ")");
      count.className = "total";
      summary.append(count);
      const ul = element("ul");
      if (hideModes.checked) {
        const systems = new Map();
        for (const [key, entry] of entries) {
          if (!systems.has(key)) systems.set(key, []);
          systems.get(key).push(entry);
        }
        for (const [key, modes] of systems) ul.append(labeledItem(key, "unplaced", modes));
      } else {
        for (const [key, entry] of entries) ul.append(labeledItem(key, "unplaced", [entry]));
      }
      section.append(summary, ul);
      $("outside").append(section);
    }
    for (const li of document.querySelectorAll(".assignment-key li"))
      li.hidden = !visibleRoles.has(li.dataset.key);
    document.dispatchEvent(new Event("placements-updated"));
  }
  function save() {
    const minimum = $("minimum");
    if (!minimum.value || !minimum.checkValidity())
      minimum.value = snapshot?.minimum ?? DEFAULT_MINIMUM_COVERAGE;
    draw();
    try {
      localStorage.setItem(mappingStorageKey(), JSON.stringify(settings()));
    } catch {
      /* Session-only changes still apply. */
    }
  }
  $("criteria").onchange = save;
  $("edit-primaries").onchange = draw;
  hideModes.onchange = draw;
  const search = $("model-query"),
    results = $("model-results"),
    status = $("collection-status");
  const normalize = (text) =>
    text
      .toLowerCase()
      .replace(/plus/g, "+")
      .replace(/[^a-z0-9+]/g, "");
  const ordered = [...db.models].sort((a, b) => a.name.localeCompare(b.name));
  function showModel() {
    const m = modelIndex.get(results.value),
      box = $("model-details");
    box.replaceChildren();
    if (!m) return;
    box.append(
      element("span", [m.chip, m.resolution, m.os.join(" / ")].filter(Boolean).join(" · ")),
      " · ",
      link("RetroCatalog", m.source),
    );
    if (m.sheet) box.append(" · ", link("Handhelds sheet", m.sheet));
  }
  results.onchange = showModel;
  function filterModels() {
    const term = normalize(search.value);
    results.replaceChildren();
    for (const model of ordered) {
      if (selected.includes(model.id)) continue;
      if (![model.name, model.id, ...model.aliases].some((name) => normalize(name).includes(term))) continue;
      results.add(new Option(model.name, model.id));
    }
    results.selectedIndex = results.length ? 0 : -1;
    showModel();
    $("add-model").disabled = !results.length;
    $("model-count").textContent = results.length
      ? results.length + " matching models"
      : "No matching models";
  }
  const aspectOf = new Map(db.handheld_groups.flatMap((g) => g.devices.map((id) => [id, g.label])));
  const aspectRank = new Map(db.handheld_groups.map((g, i) => [g.label, i]));
  const rankOf = (id) => aspectRank.get(aspectOf.get(id));
  function collectionGroups(ids, order) {
    if (order === "aspect") {
      const included = new Set(ids);
      return db.handheld_groups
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
  const picker = $("collection-picker");
  const wideEditor = matchMedia("(min-width: 52rem)");
  function setPickerLayout() {
    picker.open = wideEditor.matches || !selected.length || picker.contains(document.activeElement);
  }
  setPickerLayout();
  wideEditor.addEventListener("change", setPickerLayout);

  const list = $("owned-models");
  const reorder = $("reorder-collection");
  function setReordering(active) {
    list.classList.toggle("reordering", active);
    reorder.setAttribute("aria-expanded", String(active));
    reorder.textContent = active ? "Done" : "Reorder";
  }
  reorder.onclick = () => setReordering(!list.classList.contains("reordering"));
  $("collection").addEventListener("toggle", () => {
    if (!$("collection").open) setReordering(false);
  });

  const removeAllStart = $("remove-all-start");
  const removeAllPrompt = $("remove-all-prompt");
  function confirmRemoval(show) {
    removeAllStart.hidden = show;
    removeAllPrompt.hidden = !show;
    if (show) {
      $("remove-all-question").textContent =
        selected.length === 1 ? "Remove the only handheld?" : "Remove all " + selected.length + " handhelds?";
      $("remove-all-cancel").focus();
    }
  }
  removeAllStart.onclick = () => confirmRemoval(true);
  $("remove-all-cancel").onclick = () => {
    confirmRemoval(false);
    removeAllStart.focus();
  };
  $("remove-all-confirm").onclick = async () => {
    await updateCollection([], true);
    if (!selected.length) {
      search.value = "";
      filterModels();
      search.focus();
    }
  };

  function showCollectionOrder(groups) {
    const individual = collectionOrder === "individual";
    $("group-collection").checked = !individual;
    $("collection-empty").hidden = selected.length > 0;
    $("collection-removal").hidden = !selected.length;
    confirmRemoval(false);
    reorder.hidden = !selected.length;
    if (!selected.length) {
      picker.open = true;
      setReordering(false);
    }

    function orderRow(key, ratio, title, buttons, group = false) {
      const row = element("li");
      const heading = element("div");
      heading.className = group ? "order-row order-group" : "order-row";
      heading.dataset.key = key;
      const shape = element("span", ratio);
      shape.className = "order-aspect";
      const name = element("span", title);
      if (group) name.className = "order-group-count";
      heading.append(shape, name);
      if (buttons.length) {
        const actions = element("div");
        actions.className = "row-actions";
        actions.append(...buttons);
        heading.append(actions);
      }
      row.append(heading);
      return row;
    }
    function deviceRow(ids, index, move) {
      const id = ids[index],
        name = deviceName(id);
      const shape = aspectOf.get(id);
      const buttons = ids.length > 1 ? moveButtons(name, ids, index, move) : [];
      const remove = element("button", "Remove");
      remove.className = "remove-device";
      remove.type = "button";
      remove.setAttribute("aria-label", "Remove " + name);
      remove.onclick = async () => {
        const nextIndex = selected.indexOf(id);
        await updateCollection(
          selected.filter((existing) => existing !== id),
          true,
        );
        const nextId = selected[Math.min(nextIndex, selected.length - 1)];
        const target = nextId
          ? list.querySelector('[data-key="' + CSS.escape(nextId) + '"] .remove-device')
          : search;
        target?.focus();
      };
      return orderRow(id, shape, name, [...buttons, remove]);
    }
    const applyGroups = (next) =>
      updateCollection(
        next.flatMap((g) => g.members),
        true,
        "grouped",
      );
    const rows = individual
      ? selected.map((_, i) => deviceRow(selected, i, (next) => updateCollection(next, true)))
      : groups.map((group, i) => {
          const count = group.members.length;
          const row = orderRow(
            "group-" + group.label,
            group.label,
            count + (count === 1 ? " handheld" : " handhelds"),
            groups.length > 1 ? moveButtons(group.label + " group", groups, i, applyGroups) : [],
            true,
          );

          const members = element("ol");
          members.setAttribute("role", "list");
          members.append(
            ...group.members.map((_, j) =>
              deviceRow(group.members, j, (next) =>
                applyGroups(groups.map((g) => (g === group ? { ...g, members: next } : g))),
              ),
            ),
          );
          row.append(members);
          return row;
        });
    list.replaceChildren(...rows);
  }
  $("group-collection").onchange = () =>
    updateCollection(selected, true, $("group-collection").checked ? "grouped" : "individual");
  $("sort-aspect").onclick = () =>
    updateCollection(
      [...selected].sort((a, b) => rankOf(a) - rankOf(b)),
      true,
      "grouped",
    );

  async function updateCollection(requested, persist, order = collectionOrder) {
    const editor = $("collection");
    const previousFocus = editor.contains(document.activeElement) ? document.activeElement : null;
    editor.inert = true;
    exportButton.disabled = true;
    try {
      const groups = collectionGroups(requested, order);
      const ids = groups.flatMap((g) => g.members);
      const loaded = await Promise.all(
        ids.filter((id) => !defaults.includes(id)).map((id) => HandheldCollection.load(id)),
      );
      const extra = new Map(loaded.map((p) => [p.device.id, p]));
      for (const p of loaded) {
        db.devices[p.device.id] = p.device.name;
        if (p.performance) db.performance.devices[p.device.id] = p.performance;
        Object.assign(db.performance.sources, p.sources);
      }
      for (const [key, row] of Object.entries(db.rows)) {
        row.devices = {};
        for (const id of ids) {
          const f = originalFacts[key][id] || extra.get(id)?.facts[key];
          if (f) row.devices[id] = f;
        }
      }
      const headers = ids.map((id) => {
        const th = element("th");
        th.scope = "col";
        th.dataset.device = id;
        const profile = element("button", deviceName(id));
        profile.type = "button";
        profile.className = "profile-button";
        profile.setAttribute("aria-label", "View performance for " + deviceName(id));
        th.append(profile);
        if (extra.get(id)?.device.dual_screen_only || reserved.has(id))
          th.append(element("br"), element("small", "Dual-screen handheld"));
        return th;
      });
      for (const section of ["by-handheld", "matrix"]) {
        const grid = document.querySelector("#" + section + " table");
        grid.querySelectorAll("colgroup").forEach((group) => group.remove());
        const ratioRow = grid.tHead.rows[0];
        const systemHeader = ratioRow.querySelector("[rowspan]");
        ratioRow.replaceChildren();
        if (systemHeader) {
          ratioRow.append(systemHeader);
          grid.insertBefore(element("colgroup"), grid.tHead);
        }
        for (const group of groups) {
          const colgroup = element("colgroup");
          colgroup.span = group.members.length;
          grid.insertBefore(colgroup, grid.tHead);
          const th = element("th", group.label);
          th.scope = "colgroup";
          th.colSpan = group.members.length;
          ratioRow.append(th);
        }
        grid.tHead.rows[1].replaceChildren(...headers.map((th) => th.cloneNode(true)));
      }
      const cells = ids.map((id) => {
        const cell = element("td");
        cell.dataset.device = id;
        return cell;
      });
      document.querySelector("#by-handheld tbody tr").replaceChildren(...cells);
      columns.splice(0, columns.length, ...cells);
      devices.splice(0, devices.length, ...ids);
      selected = [...ids];
      collectionOrder = order;
      showCollectionOrder(groups);
      draw();
      filterModels();
      if (persist)
        status.textContent = HandheldCollection.save(ids, order)
          ? "Collection saved · " + ids.length + " handhelds"
          : "Collection updated for this session. Browser storage is unavailable.";
    } catch {
      if (!persist && requested.some((id) => !defaults.includes(id))) await updateCollection(defaults, false);
      status.textContent =
        "Could not load a local model profile. Keep the models folder beside this page and retry.";
    } finally {
      editor.inert = false;
      if (previousFocus?.isConnected && document.activeElement === document.body) {
        (previousFocus.disabled ? search : previousFocus).focus({ preventScroll: true });
      }
      exportButton.disabled = !snapshot;
    }
  }
  search.oninput = filterModels;
  $("add-model").onclick = () => {
    const id = results.value;
    if (!id || selected.includes(id)) return;
    const ranks = selected.map(rankOf);
    const rank = rankOf(id);
    const lastPeer = ranks.lastIndexOf(rank);
    const position = lastPeer >= 0 ? lastPeer + 1 : ranks.findIndex((r) => r > rank);
    const next = [...selected];
    next.splice(position < 0 ? next.length : position, 0, id);
    updateCollection(next, true);
  };
  HandheldCollection.bindPickerKeys(search, results, $("add-model"));
  results.ondblclick = () => $("add-model").click();
  $("collection").hidden = false;
  filterModels();
  await updateCollection(selected, false);
  setupBackup(db, () => ({ ids: [...selected], order: collectionOrder }), settings, defaults);
  $("mapping-settings").hidden = false;
  $("edit-mode-field").hidden = false;
  $("hide-modes-field").hidden = false;
  SystemSelection.onChange((next) => {
    excludedSystems = next;
    draw();
  });
})();
