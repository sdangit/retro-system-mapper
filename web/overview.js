"use strict";
const matrix = document.querySelector("#matrix table");
const devices = Array.from(matrix.querySelectorAll("thead [data-device]"));
const placement = document.getElementById("placement");
const choices = document.getElementById("choices");
const key = "retro-system-mapper:placement:v1:" + location.pathname;
let saved = {};
try {
  saved = JSON.parse(localStorage.getItem(key)) || {};
} catch { /* The tables also work when browser storage is unavailable. */ }
placement.value = saved.placement === "single" ? "single" : "overlap";
const picks = new Map(Object.entries(saved.picks || {}));
const rows = Array.from(matrix.tBodies[0].rows, row => {
  const candidates = Array.from(row.cells).slice(1).flatMap((cell, index) => {
    const state = cell.dataset.state;
    if (!state || state === "reserved" || state === "excluded" || state === "test_lead") return [];
    return [{cell, index, id: devices[index].dataset.device, state, label: cell.textContent}];
  });
  const primaries = candidates.filter(c => c.state === "primary");
  const defaultChoice = candidates.length === 1 ? candidates[0] : primaries.length === 1 ? primaries[0] : null;
  const system = row.dataset.system;
  if (!candidates.some(c => c.id === picks.get(system))) picks.delete(system);
  if (candidates.length > 1) {
    const label = document.createElement("label");
    label.dataset.kind = row.dataset.kind;
    label.append(row.cells[0].textContent);
    const select = document.createElement("select");
    select.setAttribute("aria-label", "Preferred handheld for " + row.cells[0].textContent);
    select.add(new Option(defaultChoice ? "Default · " + devices[defaultChoice.index].textContent : "Choose handheld", ""));
    for (const c of candidates) select.add(new Option(devices[c.index].textContent, c.id));
    select.value = picks.get(system) || "";
    select.onchange = () => {
      if (select.value) picks.set(system, select.value);
      else picks.delete(system);
      saveAndDraw();
    };
    label.append(select);
    choices.append(label);
  }
  const pending = document.createElement("small");
  pending.textContent = "Choose in preferences";
  pending.hidden = true;
  row.cells[0].append(pending);
  return {system, candidates, defaultChoice, pending};
});
const nameColumns = Array.from(document.querySelectorAll("#by-handheld tbody td"));
const statusKeys = new Map(Array.from(document.querySelectorAll(".assignment-key li"), item => [item.dataset.key, item]));

function draw() {
  const single = placement.value === "single";
  const selected = new Map();
  let unresolved = 0;
  let hasSelection = false;
  choices.hidden = !single;
  for (const {system, candidates, defaultChoice, pending} of rows) {
    const chosen = picks.get(system) || defaultChoice?.id;
    selected.set(system, chosen);
    pending.hidden = !(single && candidates.length > 1 && !chosen);
    if (!pending.hidden) unresolved++;
    for (const c of candidates) {
      c.cell.textContent = !single ? c.label : c.id !== chosen ? "" :
        (picks.has(system) && c.state !== "conditional" ? "Selected" : c.label);
    }
  }
  document.getElementById("ties").textContent = unresolved ? " · " + unresolved + " awaiting a choice" : "";
  for (const column of nameColumns) {
    for (const item of column.querySelectorAll("li")) {
      item.hidden = single && selected.get(item.dataset.system) !== column.dataset.device;
      const explicit = single && picks.get(item.dataset.system) === column.dataset.device && item.dataset.state !== "conditional";
      const state = explicit ? "selected" : item.dataset.state;
      hasSelection ||= explicit;
      const legend = statusKeys.get(state);
      const mark = item.querySelector(".assignment-mark");
      mark.textContent = legend.querySelector(".assignment-mark").textContent;
      mark.title = document.getElementById("key-" + state).textContent;
      item.querySelector("a").setAttribute("aria-describedby", "key-" + state);
    }
  }
  statusKeys.get("selected").hidden = !hasSelection;
}

function saveAndDraw() {
  try {
    localStorage.setItem(key, JSON.stringify({placement:placement.value, picks:Object.fromEntries(picks)}));
  } catch { /* Apply the preference for this visit. */ }
  draw();
}
placement.onchange = saveAndDraw;
draw();
document.querySelector(".preferences").hidden = false;
