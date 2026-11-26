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
  const defaultChoice = candidates.find(c => c.id === row.dataset.default);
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
  return {system, candidates, defaultChoice};
});
const nameColumns = Array.from(document.querySelectorAll("#by-handheld tbody td"));
const statusKeys = new Map(Array.from(document.querySelectorAll(".assignment-key li"), item => [item.dataset.key, item]));

function chosenState(state) {
  if (["primary", "secondary", "equivalent"].includes(state)) return "selected";
  return state === "trial_option" ? "first_try" : state;
}

function draw() {
  const single = placement.value === "single";
  const selected = new Map();
  let hasSelection = false;
  choices.hidden = !single;
  for (const {system, candidates, defaultChoice} of rows) {
    const chosen = picks.get(system) || defaultChoice?.id;
    selected.set(system, chosen);
    for (const c of candidates) {
      c.cell.textContent = !single ? c.label : c.id !== chosen ? "" :
        (picks.has(system) ? document.getElementById("key-" + chosenState(c.state)).textContent : c.label);
    }
  }
  for (const column of nameColumns) {
    for (const item of column.querySelectorAll("li")) {
      item.hidden = single && selected.get(item.dataset.system) !== column.dataset.device;
      const explicit = single && picks.get(item.dataset.system) === column.dataset.device;
      const state = explicit ? chosenState(item.dataset.state) : item.dataset.state;
      hasSelection ||= state === "selected";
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
