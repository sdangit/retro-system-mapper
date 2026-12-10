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
  const context = vm.createContext({ location: { pathname }, window, localStorage, sessionStorage });
  for (const script of ["settings-state", "system-selection"]) {
    const filename = require.resolve("../web/" + script + ".js");
    vm.runInContext(fs.readFileSync(filename, "utf8"), context, { filename });
  }
  return { window, ...vm.runInContext("({ state: MapperState, selection: SystemSelection })", context) };
}

test("stable and beta remember independent collections of excluded systems and table filters", () => {
  const local = storage(),
    session = storage();
  const stable = openView("/mapper/systems.html", local, session);
  const beta = openView("/mapper/beta/systems.html", local, session);
  stable.selection.apply([["sega.saturn", false]]);
  stable.state.remember("table", { hideModes: true });
  const table = openView("/mapper/index.html", local, session);
  assert.deepEqual([...table.selection.read()], ["sega.saturn"]);
  assert.equal(table.state.view("table").hideModes, true);
  assert.deepEqual([...beta.selection.read()], []);
  assert.equal(beta.state.view("table").hideModes, false);
});

test("applying a pending selection preserves exclusions saved in another tab", () => {
  const local = storage();
  const first = openView("/mapper/systems.html", local, storage());
  const second = openView("/mapper/systems.html", local, storage());
  const pending = [["sega.saturn", false]];
  second.selection.apply([["microsoft.xbox", false]]);
  first.selection.apply(pending);
  assert.deepEqual([...second.selection.read()], ["microsoft.xbox", "sega.saturn"]);
  second.selection.apply([["sega.saturn", true]]);
  let notifications = [];
  first.selection.onChange((ids) => notifications.push([...ids]));
  first.window.dispatchEvent(Object.assign(new Event("storage"), { key: first.state.keys.excluded }));
  first.window.dispatchEvent(Object.assign(new Event("pageshow"), { persisted: true }));
  assert.deepEqual(notifications, [["microsoft.xbox"], ["microsoft.xbox"]]);
});
