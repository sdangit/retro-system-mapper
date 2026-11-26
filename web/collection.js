// Both pages use the same IDs and local build assets. No search or add needs a network request.
const HandheldCollection = (() => {
  const profiles = Object.create(null);
  const pending = new Map();
  const storageKey = "retro-system-mapper:collection:v1:" + location.pathname.replace(/[^/]*$/, "");
  function selection(defaults) {
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey));
      if (Array.isArray(saved)) return [...new Set(saved.filter(id => typeof id === "string"))];
    } catch { /* The current session can still use the picker. */ }
    return [...defaults];
  }
  function save(ids) {
    try { localStorage.setItem(storageKey,JSON.stringify(ids)); return true; }
    catch { return false; }
  }
  function load(id) {
    if (profiles[id]) return Promise.resolve(profiles[id]);
    if (!/^[a-z0-9-]+$/.test(id)) return Promise.reject(new Error("Unknown model"));
    if (!pending.has(id)) {
      pending.set(id,new Promise((resolve,reject) => {
        const tag = document.createElement("script");
        tag.src = "models/" + id + ".js";
        tag.onload = () => profiles[id] ? resolve(profiles[id]) : reject(new Error("Missing profile"));
        tag.onerror = () => { pending.delete(id); reject(new Error("Missing profile")); };
        document.head.append(tag);
      }));
    }
    return pending.get(id);
  }
  return {profiles,selection,save,load};
})();
