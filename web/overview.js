(() => {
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
  const picks = new Map(Object.entries(saved.picks || {}));
  if (Array.isArray(saved.criteria) && criteria.some(c => saved.criteria.includes(c.value))) {
    for (const c of criteria) c.checked = saved.criteria.includes(c.value);
  }
  $("scaling").value = saved.scaling === "integer" ? "integer" : "aspect";
  $("placement").value = saved.placement === "single" ? "single" : "overlap";
  const columns = Array.from(document.querySelectorAll("#by-handheld tbody td"));
  const devices = columns.map(column => column.dataset.device);
  const table = document.querySelector("#matrix tbody");
  const names = new Map(Array.from(table.rows, tr => [tr.dataset.system,tr.querySelector("th a").textContent]));
  const labels = db.labels;
  const deviceName = id => db.devices[id];
  const tierNames = ["", "Early 2D", "Late 2D and PlayStation", "N64, Dreamcast and PSP",
    "GameCube, Wii and PS2", "Wii U, PS3, Xbox 360 and Switch", "PS4 and Xbox One class"];
  const profilePicker = $("performance-device");
  for (const id of devices) profilePicker.add(new Option(deviceName(id),id));
  function sourceLinks(parent, refs) {
    for (const ref of refs) {
      const source = db.performance.sources[ref];
      parent.append(" · ",link(source.title,source.url));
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
    const lead = element("p","Estimated comfortable range · " + tierNames[profile.comfortable_tier]);
    const observations = element("ul");
    for (const [key, entry] of Object.entries(profile.systems).sort(([a],[b]) => names.get(a).localeCompare(names.get(b)))) {
      const li = element("li");
      li.append(element("strong", names.get(key) + " · " + entry.rating), " · " + entry.note);
      sourceLinks(li,entry.sources);
      observations.append(li);
    }
    panel.append(lead,observations);
  }
  profilePicker.onchange = showProfile;
  showProfile();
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
  function inspect(key, id, reason) {
    const dialog = $("fit-info");
    dialog.querySelector("h2").textContent = names.get(key) + " · " + deviceName(id);
    dialog.querySelector("p").textContent = reason;
    const links = dialog.querySelector("div");
    links.replaceChildren(link("Compare displays",displayLink(key,id)), " · ",link("System evidence","review.html#" + key));
    const evidenceProfile = db.performance.devices[id];
    if (criteria.find(c => c.value === "performance").checked ||
        (criteria.find(c => c.value === "support").checked && evidenceProfile?.systems[key]?.route_os)) {
      const profile = db.performance.devices[id];
      const refs = profile?.systems[key]?.sources || profile?.sources || [];
      sourceLinks(links,refs);
    }
    dialog.showModal();
  }
  const displayLink = (key,id) => "display.html?" + new URLSearchParams({device:id,system:key}) + "#system-" + key;
  function draw() {
    const active = criteria.filter(c => c.checked).map(c => c.value);
    if (!active.length) {
      criteria[0].checked = true;
      active.push("display");
    }
    for (const c of criteria) c.disabled = active.length === 1 && c.checked;
    $("performance-guide").hidden = !active.includes("performance");
    $("scaling").disabled = !active.includes("display");
    const single = $("placement").value === "single";
    const buckets = new Map();
    const visibleRoles = new Set();
    const lists = columns.map(() => element("ul"));
    const matrix = document.createDocumentFragment();
    const choices = document.createDocumentFragment();
    const previousChoice = document.activeElement?.dataset.preference;
    for (const [key,name] of names) {
      const facts = db.rows[key];
      if ($("shape").value && !facts.shapes.includes($("shape").value)) continue;
      const result = rankPlacements(facts,active,$("scaling").value);
      const available = devices.filter(id => db.marks[result.states[id]]);
      const manual = single && available.includes(picks.get(key));
      const chosen = manual ? picks.get(key) : result.first;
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
          const reason = result.reasons[id];
          cell.dataset.state = role;
          cell.title = reason;
          const button = element("button",labels[role]);
          button.type = "button";
          button.className = "fit-button";
          button.setAttribute("aria-label",name + " on " + deviceName(id) + " · " + labels[role]);
          button.onclick = () => inspect(key,id,reason);
          cell.append(button);
          if (db.marks[role]) {
            visibleRoles.add(role);
            lists[index].append(labeledItem(key,role,displayLink(key,id),reason));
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
      localStorage.setItem(storage,JSON.stringify({criteria:criteria.filter(c => c.checked).map(c => c.value),
        placement:$("placement").value,scaling:$("scaling").value,picks:Object.fromEntries(picks)}));
    } catch { /* Session-only changes still apply. */ }
  }
  $("criteria").onchange = save;
  $("placement").onchange = save;
  $("shape").onchange = draw;
  draw();
  $("criteria").hidden = false;
  $("shape-field").hidden = false;
  document.querySelector(".preferences").hidden = false;
})();
