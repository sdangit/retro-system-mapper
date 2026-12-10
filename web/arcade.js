(() => {
  const inventory = JSON.parse(document.getElementById("arcade-data").textContent);
  const query = document.getElementById("arcade-lookup");
  const source = document.getElementById("arcade-source");
  const table = document.getElementById("arcade-results");
  const status = document.getElementById("arcade-status");
  const limit = 40;
  const last = MapperState.view("arcade");
  query.value = last.search;
  source.value = last.source;

  function screenLabel(screen) {
    const facts = [screen.type || "unspecified display", screen.orientation];
    if (screen.grid) facts.push(screen.grid.join(" × ") + " px");
    if (screen.rotate !== null) facts.push(screen.rotate + "° rotation");
    if (screen.dar) facts.push(screen.dar + " DAR");
    return facts.join(" · ");
  }

  function lookup() {
    MapperState.remember("arcade", { search: query.value, source: source.value });
    const term = query.value.trim().toLowerCase();
    const rows = table.tBodies[0];
    rows.replaceChildren();
    table.hidden = true;
    if (!term) {
      status.textContent = "Enter a short name or part of a driver filename.";
      return;
    }
    const matches = [];
    for (const [catalog, groups] of Object.entries(inventory)) {
      if (source.value && source.value !== catalog) continue;
      for (const group of groups) {
        const driverMatch = group.driver.toLowerCase().includes(term);
        const sets = driverMatch ? group.sets : group.sets.filter((name) => name.includes(term));
        if (sets.length) matches.push({ catalog, group, sets, exact: sets.includes(term) });
      }
    }
    matches.sort((a, b) => Number(b.exact) - Number(a.exact));
    for (const { catalog, group, sets, exact } of matches.slice(0, limit)) {
      const row = rows.insertRow();
      const driver = row.insertCell();
      driver.textContent = group.driver;
      const label = document.createElement("small");
      label.textContent = catalog === "fbneo" ? "FBNeo" : "MAME";
      driver.append(label);
      const geometry = row.insertCell();
      if (!group.displays.length) geometry.textContent = "No display entry";
      for (const screen of group.displays) {
        const line = document.createElement("div");
        line.textContent = screenLabel(screen);
        geometry.append(line);
      }
      const names = row.insertCell();
      names.className = "sets";
      if (sets.length === 1) {
        names.textContent = sets[0];
      } else {
        const details = document.createElement("details");
        const summary = document.createElement("summary");
        summary.textContent = exact ? term + " and " + (sets.length - 1) + " others" : sets.length + " sets";
        details.append(summary, document.createTextNode(sets.join(", ")));
        names.append(details);
      }
    }
    const count = matches.length;
    table.hidden = count === 0;
    status.textContent =
      count === 0
        ? "No matching sets or drivers."
        : count +
          " matching driver / display group" +
          (count === 1 ? "." : "s.") +
          (count > limit ? " Showing the first " + limit + ". Refine your search to see more." : "");
  }
  query.addEventListener("input", lookup);
  source.addEventListener("change", lookup);
  lookup();
})();
