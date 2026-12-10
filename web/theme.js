(() => {
  const key = MapperState.keys.theme;
  const valid = (value) => ["system", "light", "dark"].includes(value);
  const page = new URL(location.href);
  const offline = page.protocol === "file:";
  let mode = "system";

  function apply(value) {
    mode = valid(value) ? value : "system";
    if (mode === "system") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = mode;
    const select = document.getElementById("color-theme");
    if (select) select.value = mode;
  }

  function save() {
    let stored = false;
    try {
      localStorage.setItem(key, mode);
      stored = true;
    } catch {
      /* Storage can be disabled for files. */
    }
    if (!offline) return;
    const current = new URL(location.href);
    if (stored) current.searchParams.delete("rsm-theme");
    else current.searchParams.set("rsm-theme", mode);
    if (current.href !== location.href) {
      try {
        history.replaceState(history.state, "", current);
      } catch {
        /* Restricted preview. */
      }
    }
  }

  const incoming = offline ? page.searchParams.get("rsm-theme") : null;
  if (valid(incoming)) {
    apply(incoming);
    save();
  } else {
    try {
      apply(localStorage.getItem(key));
    } catch {
      apply("system");
    }
  }

  // Browsers can isolate storage per file. Carry this preference on local
  // page-to-page navigation, leaving hash navigation and external links alone.
  function prepareLink(event) {
    const link = event.target.closest?.("a[href]");
    if (!link || !/\.html(?:[?#]|$)/i.test(link.getAttribute("href"))) return;
    const dest = new URL(link.href);
    if (dest.protocol !== "file:" || new URL(".", dest).href !== new URL(".", page).href) return;
    dest.searchParams.set("rsm-theme", mode);
    link.href = dest.href;
  }
  if (offline) {
    for (const type of ["click", "auxclick", "contextmenu"]) {
      document.addEventListener(type, prepareLink, true);
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const research = document.querySelector(".research-nav");
    if (research) {
      document.addEventListener("click", (event) => {
        if (!research.contains(event.target)) research.open = false;
      });
      research.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && research.open) {
          research.open = false;
          research.querySelector("summary").focus();
        }
      });
    }
    const select = document.getElementById("color-theme");
    if (!select) return;
    select.value = mode;
    select.parentElement.hidden = false;
    select.addEventListener("change", () => {
      apply(select.value);
      save();
    });
  });
  window.addEventListener("storage", (event) => {
    if (event.key === key || event.key === null) apply(event.newValue);
  });
})();
