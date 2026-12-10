const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const test = require("node:test");

test("handheld picker leaves text composition to the browser and handles ordinary shortcuts", () => {
  const filename = require.resolve("../web/collection.js");
  const context = vm.createContext({
    location: { pathname: "/index.html" },
    MapperState: { keys: { collection: "collection" } },
  });
  vm.runInContext(fs.readFileSync(filename, "utf8"), context, { filename });
  const collection = vm.runInContext("HandheldCollection", context);
  const search = new EventTarget();
  const results = new EventTarget();
  let adds = 0,
    focuses = 0;
  results.focus = () => focuses++;
  results.length = 1;
  collection.bindPickerKeys(search, results, { click: () => adds++ });
  function key(target, keyName, props = {}) {
    return target.dispatchEvent(
      Object.assign(new Event("keydown", { cancelable: true }), { key: keyName }, props),
    );
  }
  for (const props of [{ isComposing: true }, { keyCode: 229 }]) {
    assert.ok(key(search, "Enter", props));
    assert.ok(key(results, "Enter", props));
    assert.ok(key(search, "ArrowDown", props));
  }
  assert.equal(adds, 0);
  assert.equal(focuses, 0);
  assert.equal(key(search, "Enter"), false);
  results.length = 2;
  assert.ok(key(search, "Enter"));
  assert.equal(key(search, "ArrowDown"), false);
  assert.equal(focuses, 1);
  assert.equal(key(results, "Enter"), false);
  assert.equal(adds, 2);
});
