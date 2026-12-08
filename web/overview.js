(async () => {
  "use strict";
  const db = JSON.parse(document.getElementById("criteria-data").textContent);
  const $ = id => document.getElementById(id);
  function element(tag, text) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function link(text, url) {
    const anchor = element("a",text);
    anchor.href = url;
    return anchor;
  }
  const criteria = Array.from($("criteria").querySelectorAll("input"));
  const storage = "retro-system-mapper:criteria:v1:" + location.pathname;
  let saved = {};
  try {
    saved = JSON.parse(localStorage.getItem(storage)) || {};
    if (!saved.picks) {
      const old = JSON.parse(localStorage.getItem("retro-system-mapper:placement:v1:" + location.pathname));
      if (old) Object.assign(saved,{placement:old.placement,picks:old.picks});
    }
  } catch { /* Keep offline defaults if the browser disables storage. */ }
  const inputs = new Map(criteria.map(c => [c.value, c]));
  const defaultOrder = [...inputs.keys()];
  const storedOrder = Array.isArray(saved.priority) ? saved.priority.filter(id => inputs.has(id)) : [];
  let priority = [...new Set([...storedOrder, ...defaultOrder])];
  const criterionName = id => inputs.get(id).parentElement.textContent.trim();
  const enabledOrder = () => priority.filter(id => inputs.get(id).checked);
  function moveButtons(name, items, index, applyOrder) {
    return [-1, 1].map(step => {
      const position = index + step;
      const button = element("button", step < 0 ? "↑" : "↓");
      button.type = "button";
      button.disabled = position < 0 || position >= items.length;
      const label = "Move " + name + (step < 0 ? " up" : " down");
      button.setAttribute("aria-label", label);
      button.onclick = async () => {
        const next = [...items];
        [next[index], next[position]] = [next[position], next[index]];
        await applyOrder(next);
        const other = "Move " + name + (step < 0 ? " down" : " up");
        const target = document.querySelector('button[aria-label="' + CSS.escape(label) + '"]:enabled')
                    || document.querySelector('button[aria-label="' + CSS.escape(other) + '"]:enabled');
        target?.focus({preventScroll:true});
      };
      return button;
    });
  }
  function showPriority() {
    let previous = $("criteria").querySelector("legend");
    for (const id of priority) {
      const label = inputs.get(id).parentElement;
      if (previous.nextElementSibling !== label) previous.after(label);
      previous = label;
    }
    const list = $("priority-order");
    const rows = priority.map((id, index) => {
      const item = element("li");
      const name = criterionName(id);
      item.append(element("span", name + (inputs.get(id).checked ? "" : " · off")));
      item.append(...moveButtons(name, priority, index, next => { priority = next; save(); }));
      return item;
    });
    list.replaceChildren(...rows);
  }
  $("priority-reset").onclick = () => { priority = [...defaultOrder]; save(); };
  const picks = new Map(Object.entries(saved.picks || {}));
  if (Array.isArray(saved.criteria) && criteria.some(c => saved.criteria.includes(c.value))) {
    for (const c of criteria) c.checked = saved.criteria.includes(c.value);
  }
  $("scaling").value = saved.scaling === "integer" ? "integer" : "aspect";
  $("placement").value = saved.placement === "single" ? "single" : "overlap";
  const columns = Array.from(document.querySelectorAll("#by-handheld tbody td"));
  const devices = columns.map(column => column.dataset.device);
  const defaults = Object.keys(db.devices);
  const reserved = new Set(Array.from(document.querySelectorAll("#by-handheld thead th")).filter(th=>th.querySelector("small")).map(th=>th.dataset.device));
  const modelIndex = new Map(db.models.map(model => [model.id,model]));
  const originalFacts = Object.fromEntries(Object.entries(db.rows).map(([key,row])=>[key,row.devices]));
  const collection = HandheldCollection.settings(defaults);
  let collectionOrder = collection.order;
  let selected = collection.ids.filter(id => modelIndex.has(id) || defaults.includes(id));
  const table = document.querySelector("#matrix tbody");
  const names = new Map(Array.from(table.rows, tr => [tr.dataset.system,tr.querySelector("th a").textContent]));
  const modeOverrides = new Map();
  for (const [key, name] of names) {
    const modes = db.rows[key].display_modes;
    if (!modes.length) continue;
    const label = element("label", name);
    const select = element("select");
    select.setAttribute("aria-label", "Display mode for " + name);
    modes.forEach((mode, i) => select.add(new Option((i === 0 ? "Default · " : "") + mode.name, mode.name)));
    const savedMode = saved.modeOverrides?.[key];
    if (modes.slice(1).some(mode => mode.name === savedMode)) {
      modeOverrides.set(key, savedMode);
      select.value = savedMode;
    }
    select.onchange = () => {
      if (select.selectedIndex === 0) modeOverrides.delete(key);
      else modeOverrides.set(key, select.value);
      save();
    };
    label.append(select);
    $("mode-choices").append(label);
  }
  const labels = db.labels;
  const deviceName = id => db.devices[id];
  const tierNames = ["", "Early 2D", "Late 2D and PlayStation", "N64, Dreamcast and PSP",
    "GameCube, Wii and PS2", "Wii U, PS3, Xbox 360 and Switch", "PS4 and Xbox One class"];
  const profilePicker = $("performance-device");
  for (const id of devices) profilePicker.add(new Option(deviceName(id),id));
  function sourceLinks(parent, refs) {
    for (const ref of refs) {
      const source = db.performance.sources[ref];
      if (source?.url) parent.append(" · ",link(source.title || source.description,source.url));
    }
  }
  function showProfile() {
    const panel = $("performance-profile");
    const profile = db.performance.devices[profilePicker.value];
    panel.replaceChildren();
    if (!profile) {
      panel.append(element("p","Performance research pending for this model."));
      return;
    }
    const lead = element("p",profile.comfortable_tier == null ? "System-specific estimates" : "Estimated comfortable range · " + tierNames[profile.comfortable_tier]);
    if (profile.catalog_upcoming) lead.append(" · RetroCatalog lists this model as upcoming. Its scores are pre-release estimates.");
    sourceLinks(lead, profile.sources || []);
    const observations = element("ul");
    for (const [key, entry] of Object.entries(profile.systems).sort(([a],[b]) => names.get(a).localeCompare(names.get(b)))) {
      const li = element("li");
      const score = entry.catalog_score == null ? "" : " · RetroCatalog " + entry.catalog_score + "/100";
      li.append(element("strong", names.get(key) + " · " + entry.rating + score), " · " + entry.note);
      sourceLinks(li,entry.sources);
      observations.append(li);
    }
    panel.append(lead);
    if (profile.score_source) panel.append(element("p", "RetroCatalog scores are editorial estimates. 100/100 is its highest grade. Individual games, emulator builds and settings can vary."));
    if (Number.isFinite(profile.anchor_scores?.currentGen)) {
      const modern = element("li", "Modern · RetroCatalog " + profile.anchor_scores.currentGen + "/100 · Broad category");
      sourceLinks(modern, [profile.score_source]);
      observations.append(modern);
    }
    panel.append(observations);
  }
  profilePicker.onchange = showProfile;
  function labeledItem(key, role, target, reason) {
    const item = element("li");
    Object.assign(item.dataset,{system:key,kind:db.rows[key].kind,state:role});
    const a = link(names.get(key),target);
    a.title = reason;
    if (db.marks[role]) {
      const mark = element("span",db.marks[role]);
      mark.className = "assignment-mark";
      mark.setAttribute("aria-hidden","true");
      mark.title = labels[role];
      a.setAttribute("aria-describedby","key-" + role);
      item.append(mark);
    }
    item.append(a);
    return item;
  }
  function inspect(key, id, reason, sourceMode) {
    const dialog = $("fit-info");
    dialog.querySelector("h2").textContent = names.get(key) + " · " + deviceName(id);
    dialog.querySelector("p").textContent = reason;
    const links = dialog.querySelector("div");
    links.replaceChildren(link("Compare displays",displayLink(key,id,sourceMode)), " · ",link("System evidence","review.html#" + key));
    const active = enabledOrder();
    if (active.includes("controller") && db.rows[key].controller_source) {
      links.append(" · ",link("Original controller and bindings", db.rows[key].controller_source));
      if (db.rows[key].binding_source)
        links.append(" · ",link("Emulator key mapping", db.rows[key].binding_source));
      const model = modelIndex.get(id);
      if (model?.hardware) links.append(" · ", link("Handheld hardware", model.hardware));
      if (model?.sheet) links.append(" · ", link("Handheld controls", model.sheet));
    }
    dialog.querySelector("p").append(" Priority order: " + active.map(criterionName).join(" → ") + ".");
    const history = db.rows[key].history;
    if (history.year) links.append(" · ", link("Release year " + history.year, db.history_sources[history.year_source.split("#")[0]]));
    if (history.generation) {
      links.append(" · ", link("Gen " + history.generation + " · " + history.generation_family, db.history_sources[history.generation_source]));
      if (history.generation_note) dialog.querySelector("p").append(" " + history.generation_note);
    }
    const evidenceProfile = db.performance.devices[id];
    if (criteria.find(c => c.value === "performance").checked ||
        (criteria.find(c => c.value === "support").checked && (evidenceProfile?.systems[key]?.route_os || evidenceProfile?.systems[key]?.support_note))) {
      const profile = db.performance.devices[id];
      const refs = profile?.systems[key]?.sources || profile?.sources || [];
      sourceLinks(links,new Set([...refs, ...(profile?.score_source ? [profile.score_source] : [])]));
    }
    dialog.showModal();
  }
  function displayLink(key, id, sourceMode) {
    const params = new URLSearchParams({collection:JSON.stringify(selected), scaling:$("scaling").value});
    if (!key) return "display.html?" + params;
    params.set("system", key);
    params.set("device", id);
    if (sourceMode > 0) params.set("mode", sourceMode);
    return "display.html?" + params + "#system-" + key;
  }
  const exportButton = $("export-mapping");
  let snapshot;
  exportButton.onclick = () => {
    const url = URL.createObjectURL(new Blob([JSON.stringify(snapshot, null, 2) + "\n"], {type:"application/json"}));
    const download = link("Download mapping", url);
    download.download = "handheld-mapping.json";
    document.body.append(download);
    download.click();
    download.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  function draw() {
    const active = enabledOrder();
    if (!active.length) {
      criteria[0].checked = true;
      active.push("display");
    }
    document.querySelector('.mast nav a[href^="display.html"]').href = displayLink();
    showPriority();
    for (const c of criteria) c.disabled = active.length === 1 && c.checked;
    $("performance-guide").hidden = !active.includes("performance");
    $("scaling").disabled = !active.includes("display");
    const single = $("placement").value === "single";
    $("display-modes").hidden = !single || !active.includes("display");
    snapshot = {format:"retro-system-mapper/folders-v1", catalog_sha256:db.catalog_sha256,
      devices:[...selected], collectionOrder, modeOverrides:Object.fromEntries(modeOverrides), criteria:active, priority:[...priority], scaling:$("scaling").value,
      placement:$("placement").value, picks:Object.fromEntries(picks), systems:{}};
    const buckets = new Map();
    const visibleRoles = new Set();
    const lists = columns.map(() => element("ul"));
    const matrix = document.createDocumentFragment();
    const choices = document.createDocumentFragment();
    const previousChoice = document.activeElement?.dataset.preference;
    for (const [key,name] of names) {
      const facts = db.rows[key];
      const sourceMode = single && facts.display_modes.length
        ? Math.max(0, facts.display_modes.findIndex(mode => mode.name === modeOverrides.get(key))) : null;
      const result = rankPlacements(facts,active,$("scaling").value,sourceMode);
      const available = devices.filter(id => db.marks[result.states[id]]);
      const manual = single && available.includes(picks.get(key));
      const chosen = manual ? picks.get(key) : result.first;
      const destinations = available.filter(id => !single || chosen === id);
      snapshot.systems[key] = {targets:Object.fromEntries(destinations.map(id =>
        [id, manual ? "selected" : result.states[id]])), outside:result.outside};
      if ($("shape").value && !facts.shapes.includes($("shape").value)) continue;
      const row = element("tr");
      Object.assign(row.dataset,{system:key,kind:facts.kind,default:result.first});
      const header = element("th");
      header.scope = "row";
      header.append(link(name,"review.html#" + key));
      if (result.outside) {
        header.append(element("small",result.outside));
        if (!buckets.has(result.outside)) buckets.set(result.outside,[]);
        buckets.get(result.outside).push(key);
      }
      row.append(header);
      if (single && available.length > 1) {
        const label = element("label",name);
        label.dataset.kind = facts.kind;
        const select = element("select");
        select.dataset.preference = key;
        select.setAttribute("aria-label","Preferred handheld for " + name);
        select.add(new Option("Default · " + deviceName(result.first),""));
        for (const id of available) select.add(new Option(deviceName(id),id));
        select.value = manual ? chosen : "";
        select.onchange = () => {
          if (select.value) picks.set(key,select.value);
          else picks.delete(key);
          save();
        };
        label.append(select);
        choices.append(label);
      }
      devices.forEach((id,index) => {
        const cell = element("td");
        const state = result.states[id];
        if (state && (!single || chosen === id || state === "excluded")) {
          const role = manual && chosen === id ? "selected" : state;
          let reason = result.reasons[id];
          if (single && !manual && id === chosen && result.tied) reason += " First in your collection order among the remaining tied handhelds.";
          cell.dataset.state = role;
          cell.title = reason;
          const button = element("button",labels[role]);
          button.type = "button";
          button.className = "fit-button";
          button.setAttribute("aria-label",name + " on " + deviceName(id) + " · " + labels[role]);
          button.onclick = () => inspect(key,id,reason,result.sourceModes?.[id]);
          cell.append(button);
          if (db.marks[role]) {
            visibleRoles.add(role);
            lists[index].append(labeledItem(key,role,displayLink(key,id,result.sourceModes?.[id]),reason));
          }
        }
        row.append(cell);
      });
      matrix.append(row);
    }
    table.replaceChildren(matrix);
    columns.forEach((col,index) => col.replaceChildren(lists[index]));
    $("choices").replaceChildren(choices);
    $("choices").hidden = !single;
    if (previousChoice) Array.from($("choices").querySelectorAll("select")).find(s => s.dataset.preference === previousChoice)?.focus({preventScroll:true});
    $("outside").replaceChildren();
    for (const [label,ids] of buckets) {
      const section = element("details");
      section.className = "outside";
      const summary = element("summary",label + " ");
      const count = element("span","(" + ids.length + ")");
      count.className = "total";
      summary.append(count);
      const ul = element("ul");
      for (const id of ids) ul.append(labeledItem(id,"unplaced","review.html#" + id,label));
      section.append(summary,ul);
      $("outside").append(section);
    }
    for (const li of document.querySelectorAll(".assignment-key li")) li.hidden = !visibleRoles.has(li.dataset.key);
    document.dispatchEvent(new Event("placements-updated"));
  }
  function save() {
    draw();
    try {
      localStorage.setItem(storage,JSON.stringify({priority, criteria:enabledOrder(), modeOverrides:Object.fromEntries(modeOverrides),
        placement:$("placement").value,scaling:$("scaling").value,picks:Object.fromEntries(picks)}));
    } catch { /* Session-only changes still apply. */ }
  }
  $("criteria").onchange = save;
  $("placement").onchange = save;
  $("shape").onchange = draw;
  const search = $("model-query"), results = $("model-results"), status = $("collection-status");
  const normalize = text => text.toLowerCase().replace(/plus/g,"+").replace(/[^a-z0-9+]/g,"");
  const ordered = [...db.models].sort((a,b)=>a.name.localeCompare(b.name));
  function showModel() {
    const m=modelIndex.get(results.value), box=$("model-details");
    box.replaceChildren();
    if (!m) return;
    box.append(element("span",[m.chip,m.resolution,m.os.join(" / ")].filter(Boolean).join(" · ")),
               " · ",link("RetroCatalog",m.source));
    if (m.sheet) box.append(" · ",link("Handhelds sheet",m.sheet));
  }
  results.onchange=showModel;
  function filterModels() {
    const term = normalize(search.value);
    results.replaceChildren();
    for (const model of ordered) {
      if (selected.includes(model.id)) continue;
      if (![model.name,model.id,...model.aliases].some(name => normalize(name).includes(term))) continue;
      results.add(new Option(model.name,model.id));
    }
    results.selectedIndex = results.length ? 0 : -1;
    showModel();
    $("add-model").disabled = !results.length;
    status.textContent = results.length ? results.length + " matching models" : "No matching models";
  }
  const aspectOf = new Map(db.handheld_groups.flatMap(g => g.devices.map(id => [id,g.label])));
  function collectionGroups(ids, order) {
    if (order === "aspect") {
      const included = new Set(ids);
      return db.handheld_groups.map(g => ({label:g.label, members:g.devices.filter(id => included.has(id))}))
        .filter(g => g.members.length);
    }
    const groups = [];
    for (const id of ids) {
      const label = aspectOf.get(id);
      // In individual order each contiguous run gets its own table header.
      let group = order === "individual" ? groups[groups.length - 1] : groups.find(g => g.label === label);
      if (group?.label !== label) {
        group = {label, members:[]};
        groups.push(group);
      }
      group.members.push(id);
    }
    return groups;
  }
  function showCollectionOrder(groups) {
    const individual = collectionOrder === "individual";
    $("group-collection").checked = !individual;
    function deviceRow(ids, index, move) {
      const id = ids[index], name = deviceName(id);
      const row = element("li", name);
      row.append(...moveButtons(name, ids, index, move));
      const remove = element("button","Remove");
      remove.type="button"; remove.setAttribute("aria-label","Remove " + name);
      remove.onclick=()=>updateCollection(selected.filter(existing=>existing!==id),true);
      row.append(remove);
      return row;
    }
    const applyGroups = next => updateCollection(next.flatMap(g => g.members), true, "grouped");
    const rows = individual
      ? selected.map((_, i) => deviceRow(selected, i, next => updateCollection(next, true)))
      : groups.map((group, i) => {
        const row = element("li", group.label);
        row.append(...moveButtons(group.label + " group", groups, i, applyGroups));
        const members = element("ol");
        members.append(...group.members.map((_, j) => deviceRow(group.members, j, next =>
          applyGroups(groups.map(g => g === group ? {...g, members:next} : g)))));
        row.append(members);
        return row;
      });
    $("owned-models").replaceChildren(...rows);
  }
  $("group-collection").onchange = () =>
    updateCollection(selected, true, $("group-collection").checked ? "grouped" : "individual");

  async function updateCollection(requested, persist, order = collectionOrder) {
    const editor = $("collection");
    editor.inert = true;
    exportButton.disabled = true;
    try {
      const groups = collectionGroups(requested, order);
      const ids = groups.flatMap(g => g.members);
      const loaded = await Promise.all(ids.filter(id=>!defaults.includes(id)).map(id=>HandheldCollection.load(id)));
      const extra = new Map(loaded.map(p=>[p.device.id,p]));
      for (const p of loaded) {
        db.devices[p.device.id] = p.device.name;
        if (p.performance) db.performance.devices[p.device.id] = p.performance;
        Object.assign(db.performance.sources,p.sources);
      }
      for (const [key,row] of Object.entries(db.rows)) {
        row.devices = {};
        for (const id of ids) {
          const f = originalFacts[key][id] || extra.get(id)?.facts[key];
          if (f) row.devices[id] = f;
        }
      }
      const headers = ids.map(id => {
        const th = element("th",deviceName(id)); th.scope="col"; th.dataset.device=id;
        if (extra.get(id)?.device.dual_screen_only || reserved.has(id)) th.append(element("br"),element("small","Dual-screen only"));
        return th;
      });
      for (const section of ["by-handheld", "matrix"]) {
        const grid = document.querySelector("#" + section + " table");
        grid.querySelectorAll("colgroup").forEach(group => group.remove());
        const ratioRow = grid.tHead.rows[0];
        const systemHeader = ratioRow.querySelector("[rowspan]");
        ratioRow.replaceChildren();
        if (systemHeader) {
          ratioRow.append(systemHeader);
          grid.insertBefore(element("colgroup"),grid.tHead);
        }
        for (const group of groups) {
          const colgroup = element("colgroup");
          colgroup.span = group.members.length;
          grid.insertBefore(colgroup,grid.tHead);
          const th = element("th",group.label);
          th.scope = "colgroup";
          th.colSpan = group.members.length;
          ratioRow.append(th);
        }
        grid.tHead.rows[1].replaceChildren(...headers.map(th => th.cloneNode(true)));
      }
      const cells = ids.map(id => { const cell=element("td"); cell.dataset.device=id; return cell; });
      document.querySelector("#by-handheld tbody tr").replaceChildren(...cells);
      columns.splice(0,columns.length,...cells);
      devices.splice(0,devices.length,...ids);
      selected = [...ids];
      collectionOrder = order;
      showCollectionOrder(groups);
      const current = profilePicker.value;
      profilePicker.replaceChildren(...ids.map(id => new Option(deviceName(id),id)));
      if (ids.includes(current)) profilePicker.value=current;
      showProfile();
      draw();
      filterModels();
      if (persist) status.textContent=HandheldCollection.save(ids,order) ? "Collection saved · " + ids.length + " handhelds" : "Collection updated for this session. Browser storage is unavailable.";
    } catch {
      if (!persist && requested.some(id=>!defaults.includes(id))) await updateCollection(defaults,false);
      status.textContent = "Could not load a local model profile. Keep the models folder beside this page and retry.";
    } finally { editor.inert=false; exportButton.disabled = !snapshot; }
  }
  search.oninput = filterModels;
  $("add-model").onclick = () => {
    const id=results.value;
    if (id && !selected.includes(id)) updateCollection([...selected,id],true);
  };
  search.onkeydown = event => {
    if (event.key==="ArrowDown") { event.preventDefault(); results.focus(); }
    if (event.key==="Enter" && results.length===1) $("add-model").click();
  };
  results.onkeydown = event => { if (event.key==="Enter") { event.preventDefault(); $("add-model").click(); } };
  results.ondblclick=()=>$("add-model").click();
  $("collection").hidden=false;
  filterModels();
  await updateCollection(selected,false);
  $("criteria").hidden = false;
  $("shape-field").hidden = false;
  document.querySelector(".preferences").hidden = false;
})();
