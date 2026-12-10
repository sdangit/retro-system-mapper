const SystemSelection = (() => {
  const key = "retro-system-mapper:excluded-systems:v1:" + location.pathname.replace(/[^/]*$/, "");
  function read() {
    try {
      const ids = JSON.parse(localStorage.getItem(key));
      if (Array.isArray(ids)) return new Set(ids.filter(id => typeof id === "string"));
    } catch { /* Keep the catalog available when storage is disabled. */ }
    return new Set();
  }
  function apply(changes) {
    const excluded = read();
    for (const [id,include] of changes) {
      if (include) excluded.delete(id);
      else excluded.add(id);
    }
    localStorage.setItem(key, JSON.stringify([...excluded].sort()));
    return excluded;
  }
  function onChange(update) {
    window.addEventListener("storage", event => {
      if (event.key === key || event.key === null) update(read());
    });
    window.addEventListener("pageshow", event => { if (event.persisted) update(read()); });
  }
  return {read,apply,onChange};
})();
