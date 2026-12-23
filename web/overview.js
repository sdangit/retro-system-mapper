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
  const catalogIds = Object.keys(db.rows);
  let systemSets = SystemSelection.load(catalogIds);
  let excludedSystems = SystemSelection.exclusions(catalogIds, systemSets);
  const editPrimaries = $("edit-primaries");
  const modeVisibility = $("mode-visibility");
  const reasonVisibility = $("reason-visibility");
  const noteVisibility = $("note-visibility");
  const preferences = MapperState.view("table");
  modeVisibility.value = preferences.modeVisibility;
  reasonVisibility.value = preferences.reasonVisibility;
  noteVisibility.value = preferences.noteVisibility;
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
  const picks = new Map();
  const session = $("primary-session");
  const revert = $("revert-primaries");
  const finish = $("finish-primaries");
  // Only undo picks changed in this tab that still match our last edit.
  const edits = new Map(Object.entries(MapperState.readTab("primaryEdits") || {}));
  function updateSession() {
    revert.disabled = !edits.size;
    $("primary-changes").textContent = edits.size + (edits.size === 1 ? " change" : " changes");
    MapperState.remember("primaryEdits", Object.fromEntries(edits));
  }
  function setEditing(enabled) {
    editPrimaries.setAttribute("aria-pressed", String(enabled));
    editPrimaries.textContent = enabled ? "Done editing" : "Edit primaries";
    session.hidden = !enabled;
    if (!enabled) edits.clear();
    updateSession();
  }

  function changePick(key, id) {
    const before = edits.has(key) ? edits.get(key).before : (picks.get(key) ?? null);
    if (id) picks.set(key, id);
    else picks.delete(key);
    if (!session.hidden && before !== id) edits.set(key, { before, after: id });
    else edits.delete(key);
  }
  function loadMapping() {
    const saved = readMappingSettings(db.rows);
    picks.clear();
    for (const [key, id] of Object.entries(saved.picks)) picks.set(key, id);
    for (const [key, edit] of edits) {
      if (edit?.after !== (picks.get(key) ?? null)) edits.delete(key);
    }
    $("priority").value = saved.priority === "controls" ? "controls" : "display";
    $("combine-screens").checked = saved.combineScreens === true;
    $("screen-emphasis").value = saved.screenEmphasis || "equal";
    $("use-one-panel").checked = saved.useOnePanel === true;
    $("allow-different").checked = saved.allowDifferent ?? true;
    $("minimum").value = Number.isFinite(saved.minimum)
      ? Math.min(100, Math.max(0, saved.minimum))
      : DEFAULT_MINIMUM_COVERAGE;
    $("scaling").value = saved.scaling === "integer" ? "integer" : "aspect";
    $("placement").value = ["single", "all"].includes(saved.placement) ? saved.placement : "overlap";
  }
  loadMapping();
  setEditing(preferences.editPrimaries);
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

  const manualSummary = $("manual-summary");
  const manager = $("manual-manager");
  const manualRows = new Map();
  const savedName = (id) => deviceName(id) || modelIndex.get(id)?.name || id;

  function updateManualSummary() {
    let active = 0;
    for (const [preference, id] of picks) {
      const row = manualRows.get(preference);
      if (!row) manualRows.set(preference, { name: preference, id, issue: "System or mode unavailable" });
      else if (!row.issue) active++;
    }
    manualSummary.hidden = !picks.size;
    const counts = active + " active · " + (picks.size - active) + " inactive";
    manualSummary.replaceChildren(manualPrimaryPin(), " Manual primaries · " + counts);
    $("manual-counts").textContent = counts;
  }

  manualSummary.onclick = () => {
    const list = $("manual-list");
    const apply = $("manual-apply");
    const reset = $("manual-reset");
    const pending = new Set();
    list.replaceChildren();
    function refresh() {
      apply.disabled = !pending.size;
      apply.textContent = pending.size ? "Apply (" + pending.size + ")" : "Apply";
      reset.textContent = pending.size === manualRows.size ? "Undo all" : "Reset all to automatic";
      for (const button of list.querySelectorAll("button")) {
        const marked = pending.has(button.value);
        const row = manualRows.get(button.value);
        const item = button.closest("li");
        item.querySelector("span").textContent = marked
          ? "Will reset to automatic"
          : row.issue
            ? "Inactive · " + row.issue
            : "Active";
        button.textContent = marked ? "Undo" : "Reset";
        button.setAttribute(
          "aria-label",
          (marked ? "Undo reset for " : "Reset to automatic for ") + row.name,
        );
        item.classList.toggle("pending-reset", marked);
      }
    }
    for (const [key, row] of manualRows) {
      const item = element("li");
      const text = element("div");
      const name = element("strong", row.name);
      const status = element("span");
      text.append(name, element("div", savedName(row.id)), status);
      const button = element("button");
      button.type = "button";
      button.value = key;
      button.onclick = () => {
        if (!pending.delete(key)) pending.add(key);
        refresh();
      };
      item.append(text, button);
      list.append(item);
    }
    reset.onclick = () => {
      if (pending.size === manualRows.size) pending.clear();
      else for (const key of manualRows.keys()) pending.add(key);
      refresh();
    };
    apply.onclick = () => {
      for (const key of pending) changePick(key, null);
      manager.close();
      save();
      if (!picks.size) editPrimaries.focus();
      $("primary-status").textContent = pending.size + " reset to automatic.";
    };
    refresh();
    manager.showModal();
    list.scrollTop = 0;
  };
  $("manual-cancel").onclick = () => manager.close();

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
      const savedPick = manualRows.get(preference);
      const warning = $("primary-inactive");
      warning.hidden = !savedPick?.issue;
      if (savedPick?.issue) {
        target.add(new Option("Keep inactive · " + savedName(savedPick.id), savedPick.id));
        warning.textContent = savedPick.issue + " Choose Automatic to clear this saved pick.";
      }
      target.value = savedPick?.id || "";
      const dialog = $("primary-editor");
      $("apply-primary").onclick = () => {
        changePick(preference, target.value || null);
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
  function hint(entries) {
    const body = element("div");
    body.className = "placement-hint";
    for (const { diagnosis, label } of entries) {
      const line = element("div");
      if (entries.length > 1) line.append(element("strong", label + " · "));
      if (diagnosis.mixed) {
        for (const [blockers, ids] of [...diagnosis.breakdown].slice(0, 3)) {
          const part = element("div");
          const targets = ids.length <= 2 ? ids.map(deviceName).join(", ") : ids.length + " handhelds";
          part.append(element("strong", targets), " · " + blockers);
          line.append(part);
        }
        if (diagnosis.breakdown.size > 3) line.append(element("div", "Open for all handhelds."));
      } else line.append(diagnosis.summary);
      const suggestion = diagnosis.suggestions[0];
      if (suggestion) line.append(element("div", suggestion.text));
      body.append(line);
    }
    return body;
  }

  function explain(key, entry, focusDevice) {
    const dialog = $("unplaced-info");
    const body = $("unplaced-body");
    const { diagnosis, mode, label } = entry;
    $("unplaced-title").textContent = names.get(key);
    if (label) $("unplaced-title").append(element("small", label));
    const summary = element("p", diagnosis.summary);
    summary.className = "diagnosis-summary";
    summary.dataset.problem = diagnosis.kind;
    body.replaceChildren(summary);
    const describe = (id, layout) => deviceName(id) + (layout ? " · " + layoutLabels[layout] : "");
    for (const suggestion of diagnosis.suggestions) {
      const box = element("div");
      box.className = "placement-suggestion";
      box.append(element("strong", suggestion.text));
      const target = (id) => describe(id, suggestion.layouts[id]);
      box.append(element("div", "★ Would be primary · " + target(suggestion.first)));
      if (suggestion.others.length)
        box.append(element("div", "◎ Would also fit · " + suggestion.others.map(target).join(", ")));
      body.append(box);
    }
    const actions = element("div");
    actions.className = "explanation-actions";
    const settingsButton = element("button", "Mapping settings");
    settingsButton.type = "button";
    settingsButton.onclick = () => {
      dialog.close();
      $("mapping-settings").open = true;
      const ids = {
        minimum: "minimum",
        scaling: "scaling",
        allowDifferent: "allow-different",
        useOnePanel: "use-one-panel",
        combineScreens: "combine-screens",
      };
      const control = $(ids[diagnosis.suggestions[0]?.option] || "priority");
      control.focus();
      control.scrollIntoView({ block: "center" });
    };
    actions.append(settingsButton, link("Full review", "review.html#" + key));
    body.append(actions);
    const grid = element("div");
    grid.className = "device-checks";
    const devices = [...diagnosis.comparisons];
    if (focusDevice) devices.sort((a, b) => Number(b.id === focusDevice) - Number(a.id === focusDevice));
    for (const { id, best, attempts, controller, blockers } of devices) {
      const card = element("section");
      card.append(element("h3", deviceName(id)));
      const control = best.issues.find((issue) => issue.control);
      const blocked = element("div", "Blocked · " + blockers);
      blocked.className = "device-blocker";
      blocked.dataset.problem =
        best.issues.find((issue) => ["controls", "layout"].includes(issue.kind))?.kind ||
        best.issues[0]?.kind ||
        "unknown";
      card.append(blocked);
      const tied = attempts.filter(
        (a) => a.coverage === best.coverage && a.issues.length === best.issues.length,
      );
      if (best.layout)
        card.append(element("div", "Best fit · " + tied.map((a) => layoutLabels[a.layout]).join(" / ")));
      if (best.screens.length) {
        const ratios = [...new Set(best.screens.map((s) => s.source + " → " + s.target))];
        card.append(element("div", ratios.join(" · ")));
        const coverage = element("strong", placementPercent(best.coverage) + " aspect fit");
        if (best.issues.some((issue) => issue.kind === "coverage")) {
          coverage.dataset.problem = "coverage";
          coverage.append(" · " + diagnosis.minimum + "% required");
        }
        card.append(coverage);
        const bar = element("div");
        bar.className = "coverage-bar";
        bar.setAttribute("aria-hidden", "true");
        bar.style.setProperty("--used", best.coverage + "%");
        if (best.screens.some((s) => s.source !== s.target))
          bar.style.setProperty("--threshold", diagnosis.minimum + "%");
        card.append(bar);
      }
      for (const other of attempts.slice(1)) {
        if (!tied.includes(other))
          card.append(element("div", layoutLabels[other.layout] + " · " + placementPercent(other.coverage)));
      }
      const problems = new Set();
      for (const { kind, issue } of best.issues) {
        if (kind === "coverage" || problems.has(issue) || blockers.includes(issue)) continue;
        problems.add(issue);
        if (control?.issue === issue) {
          const details = element("details");
          details.append(element("summary", "Control details"), element("p", issue));
          card.append(details);
        } else card.append(element("p", issue));
      }
      if (!controller) card.append(element("div", "Controls not assessed"));
      if (controller && !control) {
        const digital = db.rows[key].devices[id].digital_trigger_binding;
        const status = digital ? "✓ Controls pass with on/off triggers" : "✓ Controls pass";
        card.append(element("div", controller[0] == null ? "Controls vary by game" : status));
      }
      card.append(link("Compare displays", displayLink(key, id, mode, best.layout)));
      grid.append(card);
    }
    body.append(grid);
    dialog.showModal();
    dialog.scrollTop = 0;
  }

  function systemDetails(key, entries, role) {
    let visibility = modeVisibility.value;
    if (visibility === "auto") {
      // Matrix rows each represent one mode. Grouped lists need labels when placements split.
      const modes = snapshot.systems[key].modes;
      visibility = !role || modes.some((mode) => mode.primary !== modes[0].primary) ? "show" : "collapse";
    }
    const base = names.get(key);
    const content = element("div");
    content.className = "system-details";
    function action(entry, label, pinLabel = entry.manual && "Manual primary") {
      if (entry.diagnosis) {
        const button = element("button", label);
        button.type = "button";
        button.className = "explain-placement";
        button.setAttribute("aria-haspopup", "dialog");
        button.setAttribute("aria-label", "Why unplaced · " + entry.name);
        button.onclick = () => explain(key, entry);
        return button;
      }
      const node =
        editPrimaries.ariaPressed === "true" ? editButton(key, entry.mode, label) : link(label, entry.target);
      if (pinLabel) {
        node.append(manualPrimaryPin(pinLabel));
        if (node.hasAttribute("aria-label"))
          node.setAttribute("aria-label", node.getAttribute("aria-label") + " · " + pinLabel);
      }
      if (entry.reason) node.title = entry.reason;
      if (db.marks[role]) node.setAttribute("aria-describedby", "key-" + role);
      return node;
    }
    const first = entries[0];
    const pinLabel = entries.every((entry) => entry.manual)
      ? "Manual primary"
      : entries.some((entry) => entry.manual)
        ? "Manual primary in some modes"
        : "";
    const name = action(first, base, pinLabel);
    name.classList.add("system-name");
    if (first.label && name.tagName === "A" && (visibility !== "show" || entries.length > 1))
      name.setAttribute(
        "aria-label",
        (first.name || base + " (" + first.label + ")") + (pinLabel ? " · " + pinLabel : ""),
      );
    content.append(name);
    const folded = [];
    function section(visibility, title, body) {
      if (visibility === "collapse") {
        const heading = element("strong", title);
        heading.className = "detail-heading";
        folded.push({ title, heading, body });
      } else content.append(body);
    }
    if (first.diagnosis && reasonVisibility.value !== "hide")
      section(reasonVisibility.value, "Why unplaced", hint(entries));
    if (visibility !== "hide" && (first.label || entries.length > 1 || role === "partial")) {
      const modes = element("span");
      modes.className = "mode-suffix";
      if (entries.length === 1 && visibility === "show" && role !== "partial") {
        modes.textContent = first.label;
        name.append(modes);
      } else {
        if (role === "partial" && visibility === "show") modes.append(element("strong", "Unplaced modes"));
        for (const entry of entries)
          modes.append(action(entry, entry.label || db.rows[key].display_modes[entry.mode].name));
        section(visibility, first.diagnosis ? "Unplaced modes" : "Display modes", modes);
        if (role === "partial") {
          const mapped = element("div");
          mapped.className = "mapped-modes";
          if (visibility === "show") mapped.append(element("strong", "Mapped modes"));
          for (const mode of snapshot.systems[key].modes) {
            if (!mode.primary) continue;
            const label = db.rows[key].display_modes[mode.index].label || mode.name;
            mapped.append(element("div", label + " → " + deviceName(mode.primary)));
          }
          section(visibility, "Mapped modes", mapped);
        }
      }
    }
    const note = [db.rows[key].game_note, first.triggerNote].filter(Boolean).join(" ");
    if (note && noteVisibility.value !== "hide") {
      const body = element("span", note);
      body.className = "game-note";
      section(noteVisibility.value, "Game notes", body);
    }
    if (folded.length) {
      const details = element("details");
      details.className = "system-disclosure";
      const summary = element("summary");
      summary.setAttribute("aria-label", folded.map((s) => s.title).join(" and ") + " for " + base);
      details.append(summary);
      for (const { heading, body } of folded) details.append(heading, body);
      content.append(details);
    }
    return content;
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
    item.append(systemDetails(key, entries, role));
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
    $("system-set-name").textContent = systemSets.active;
    $("coverage-total").textContent = count;
    $("included-count").hidden = false;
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
      ? "No placements match these table filters."
      : "No systems included. Choose systems in System explorer.";
    manualRows.clear();
    const buckets = new Map();
    const partial = new Map();
    const lists = columns.map(() => element("ul"));
    const matrix = document.createDocumentFragment();
    for (const [key, base] of names) {
      const facts = db.rows[key];
      if (excludedSystems.has(key)) {
        if (picks.size)
          for (const mode of facts.display_modes) {
            const preference = pickKey(key, mode);
            if (picks.has(preference))
              manualRows.set(preference, {
                name: [base, mode.label].filter(Boolean).join(" · "),
                id: picks.get(preference),
                issue: "System excluded",
              });
          }
        continue;
      }
      const system = { targets: {}, modes: [], outside: "" };
      snapshot.systems[key] = system;
      const failed = [];
      const assignments = devices.map(() => new Map());
      for (const [i, mode] of facts.display_modes.entries()) {
        const name = mode.label ? base + " (" + mode.label + ")" : base;
        const preference = pickKey(key, mode);
        if (picks.has(preference)) snapshot.picks[preference] = picks.get(preference);
        const result = rankPlacements(facts, i, options, picks.get(preference));
        const pinned = picks.get(preference);
        const manual = !!pinned && pinned === result.first;
        if (pinned)
          manualRows.set(preference, {
            name,
            id: pinned,
            issue: manual
              ? ""
              : !devices.includes(pinned)
                ? "Handheld removed"
                : result.reasons[pinned] || "No qualifying layout",
          });
        const targets = Object.fromEntries(
          Object.entries(result.states).filter(
            ([, role]) => options.placement !== "single" || role === "primary",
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
        const entry = { name, label: mode.label, mode: i, target: "review.html#" + key };
        if (result.outside) {
          const diagnosis = diagnosePlacement(facts, i, devices, options, picks.get(preference));
          entry.diagnosis = diagnosis;
          row.dataset.unplaced = diagnosis.group;
          failed.push(entry);
        }
        header.append(systemDetails(key, [entry]));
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
          const reason =
            entry.diagnosis?.comparisons[index].blockers ||
            result.reasons[id] ||
            "Outside this device’s placement scope.";
          if (role || !result.states[id]) {
            const button = element("button", role ? labels[role] : "—");
            button.type = "button";
            button.className = "fit-button";
            if (manual && role === "primary") button.append(manualPrimaryPin());
            button.title = reason;
            button.setAttribute(
              "aria-label",
              name +
                " on " +
                deviceName(id) +
                " · " +
                (manual && role === "primary" ? "Manual primary" : labels[role] || reason),
            );
            button.onclick = entry.diagnosis
              ? () => explain(key, entry, id)
              : () => inspect(key, id, reason, i, placementName, layout);
            cell.append(button);
          }
          if (role) {
            cell.dataset.state = role;
            if (!assignments[index].has(role)) assignments[index].set(role, []);
            assignments[index].get(role).push({
              manual: manual && role === "primary",
              name: placementName,
              label,
              mode: i,
              target: displayLink(key, id, i, layout),
              reason,
              triggerNote: facts.devices[id]?.trigger_note,
            });
          }
          row.append(cell);
        });
        matrix.append(row);
      }
      if (!Object.keys(system.targets).length) {
        const issues = new Set(system.modes.map((m) => m.outside));
        system.outside = issues.size === 1 ? system.modes[0].outside : "No qualifying mode.";
      }
      if (failed.length) {
        if (failed.length === system.modes.length) {
          const reasons = new Set(failed.map((entry) => entry.diagnosis.group));
          const group = reasons.size === 1 ? failed[0].diagnosis.group : "Different blockers by mode";
          if (!buckets.has(group)) buckets.set(group, new Map());
          buckets.get(group).set(key, failed);
        } else {
          partial.set(key, failed);
        }
      }
      assignments.forEach((roles, index) => {
        for (const [role, entries] of roles) lists[index].append(labeledItem(key, role, entries));
      });
    }
    updateManualSummary();
    table.replaceChildren(matrix);
    columns.forEach((col, index) => col.replaceChildren(lists[index]));
    function disclosure(id, title) {
      const section = element("details");
      section.id = id;
      section.open = $(id)?.open ?? false;
      const summary = element("summary", title + " ");
      summary.append(element("span"));
      section.append(summary);
      return section;
    }
    const partialList = disclosure("partial-list", "Partially mapped systems");
    const unplacedList = disclosure("unplaced-list", "Unplaced systems");
    const ul = element("ul");
    for (const [key, entries] of partial) ul.append(labeledItem(key, "partial", entries));
    partialList.className = "outside";
    partialList.append(ul);
    for (const [label, systems] of buckets) {
      const section = element("details");
      section.className = "outside";
      const summary = element("summary", label + " ");
      summary.append(element("span"));
      const list = element("ul");
      for (const [key, entries] of systems) list.append(labeledItem(key, "unplaced", entries));
      section.append(summary, list);
      unplacedList.append(section);
    }
    $("outside").replaceChildren(partialList, unplacedList);
    document.dispatchEvent(new Event("placements-updated"));
  }
  function save() {
    if (!session.hidden) updateSession();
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
  editPrimaries.onclick = () => {
    setEditing(editPrimaries.ariaPressed !== "true");
    draw();
  };
  finish.onclick = () => {
    editPrimaries.click();
    editPrimaries.focus({ preventScroll: true });
  };
  revert.onclick = () => {
    for (const [key, { before }] of edits) changePick(key, before);
    save();
    finish.focus({ preventScroll: true });
    $("primary-status").textContent = "Primary changes reverted.";
  };
  modeVisibility.onchange = reasonVisibility.onchange = noteVisibility.onchange = draw;
  const search = $("model-query"),
    results = $("model-results"),
    status = $("collection-status");
  const normalize = (text) =>
    text
      .toLowerCase()
      .replace(/\+/g, "plus")
      .replace(/[^a-z0-9]/g, "");
  const ordered = db.models.toSorted((a, b) => a.name.localeCompare(b.name));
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
      selected.toSorted((a, b) => rankOf(a) - rankOf(b)),
      true,
      "grouped",
    );

  async function updateCollection(requested, persist, order = collectionOrder) {
    const editor = $("collection");
    const previousFocus = editor.contains(document.activeElement) ? document.activeElement : null;
    editor.inert = true;
    exportButton.disabled = true;
    try {
      const groups = HandheldCollection.groups(requested, order, db.handheld_groups);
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
        if (section === "by-handheld") grid.style.setProperty("--handheld-count", ids.length);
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
  await updateCollection(selected, false);
  setupBackup(db, () => ({ ids: [...selected], order: collectionOrder }), settings, defaults);
  $("mapping-settings").hidden = false;
  editPrimaries.hidden = false;
  $("detail-preferences").hidden = false;
  window.addEventListener("storage", (event) => {
    if (event.key !== MapperState.keys.mapping) return;
    loadMapping();
    updateSession();
    draw();
  });
  SystemSelection.onChange(() => {
    systemSets = SystemSelection.load(catalogIds);
    excludedSystems = SystemSelection.exclusions(catalogIds, systemSets);
    draw();
  });
})();
