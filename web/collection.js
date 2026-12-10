// Both pages use the same IDs and local build assets. No search or add needs a network request.
const HandheldCollection = (() => {
  const profiles = Object.create(null);
  const pending = new Map();
  const storageKey = "retro-system-mapper:collection:v1:" + location.pathname.replace(/[^/]*$/, "");
  const orderKey = storageKey.replace(":v1:", ":v2:");
  function settings(defaults) {
    try {
      const saved = JSON.parse(localStorage.getItem(orderKey));
      const ids = Array.isArray(saved?.ids) ? saved.ids : JSON.parse(localStorage.getItem(storageKey));
      if (Array.isArray(ids)) return {
        ids:[...new Set(ids.filter(id => typeof id === "string"))],
        order:["grouped","individual"].includes(saved?.order) ? saved.order : "aspect"
      };
    } catch { /* The current session can still use the picker. */ }
    return {ids:[...defaults], order:"grouped"};
  }
  function save(ids, order) {
    try { localStorage.setItem(orderKey,JSON.stringify({ids,order})); return true; }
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
  return {profiles,settings,save,load};
})();
