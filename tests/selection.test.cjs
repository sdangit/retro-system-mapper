const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const test = require("node:test");

function storage() {
  const values = new Map();
  return {
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value),
  };
}

function openView(pathname, localStorage, sessionStorage) {
  const window = new EventTarget();
  const context = vm.createContext({
    location: { pathname },
    window,
    localStorage,
    sessionStorage,
    structuredClone,
  });
  for (const script of ["settings-state", "system-selection"]) {
    const filename = require.resolve("../web/" + script + ".js");
    const code = fs
      .readFileSync(filename, "utf8")
      .replace("/* SYSTEM_PRESETS */", '["Popular classics",["sega.saturn","microsoft.xbox"]]');
    vm.runInContext(code, context, { filename });
  }
  return { window, ...vm.runInContext("({ state: MapperState, selection: SystemSelection })", context) };
}

test("stable and beta remember independent collections of excluded systems and table filters", () => {
  const local = storage(),
    session = storage();
  const stable = openView("/mapper/systems.html", local, session);
  const beta = openView("/mapper/beta/systems.html", local, session);
  const catalog = { "sega.saturn": {}, "microsoft.xbox": {} };
  local.setItem(stable.state.keys.excluded, JSON.stringify(["sega.saturn"]));
  stable.state.remember("table", { hideModes: true });
  const table = openView("/mapper/index.html", local, session);
  assert.deepEqual([...table.selection.read(catalog)], ["sega.saturn"]);
  assert.equal(table.state.view("table").modeVisibility, "collapse");
  assert.deepEqual([...beta.selection.read(catalog)], []);
  assert.equal(beta.state.view("table").modeVisibility, "show");
  assert.deepEqual([...table.selection.read({ ...catalog, newSystem: {} })], ["sega.saturn", "newSystem"]);
});

test("saved sets track explicit members and notify other tabs", () => {
  const local = storage();
  const first = openView("/mapper/systems.html", local, storage());
  const second = openView("/mapper/systems.html", local, storage());
  const catalog = { "microsoft.xbox": {}, "sega.saturn": {} };
  const saved = { active: "Travel", custom: [{ name: "Travel", ids: ["sega.saturn"] }] };
  second.selection.save(saved);
  let notifications = [];
  first.selection.onChange(() => notifications.push([...first.selection.read(catalog)]));
  first.window.dispatchEvent(Object.assign(new Event("storage"), { key: first.state.keys.sets }));
  first.window.dispatchEvent(Object.assign(new Event("pageshow"), { persisted: true }));
  assert.deepEqual(notifications, [["microsoft.xbox"], ["microsoft.xbox"]]);
  assert.throws(
    () => first.selection.validate({ ...saved, custom: [...saved.custom, ...saved.custom] }, () => true),
    /duplicate/,
  );
  assert.throws(() => first.selection.validate({ ...saved, active: "missing" }, () => true), /Unknown/);
});

test("the starter selection survives first settings changes and preserves legacy collections", () => {
  const local = storage();
  const { state, selection } = openView("/systems.html", local, storage());
  const ids = ["sega.saturn", "microsoft.xbox", "bally.astrocade"];
  assert.equal(selection.load(ids).active, "Popular classics");
  local.setItem(state.keys.mapping, "{}");
  assert.equal(selection.load(ids).active, "Popular classics");
  const existing = storage();
  existing.setItem(state.keys.collection, JSON.stringify({ ids: ["g350"] }));
  assert.equal(openView("/systems.html", existing, storage()).selection.load(ids).active, "All systems");
});
