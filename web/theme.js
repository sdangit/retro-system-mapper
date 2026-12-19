(() => {
  // Reserve space only while the interactive pages start. If initialization
  // fails, restore the static report and its controls when parsing finishes.
  document.documentElement.classList.add("starting");
  document.addEventListener("DOMContentLoaded", () => document.documentElement.classList.remove("starting"));
  const { keys, palettes } = MapperState;
  const page = new URL(location.href);
  const offline = page.protocol === "file:";
  const modes = ["system", "light", "dark"];
  let mode = "system";
  let palette = "forest";

  function apply() {
    const root = document.documentElement;
    if (mode === "system") delete root.dataset.theme;
    else root.dataset.theme = mode;
    root.dataset.palette = palette;
    const trigger = document.getElementById("appearance-button");
    if (!trigger) return;
    const labels = [];
    for (const choice of document.querySelectorAll("#appearance-menu button")) {
      const checked = choice.value === mode || choice.value === palette;
      choice.setAttribute("aria-checked", String(checked));
      if (checked) labels.push(choice.textContent);
    }
    trigger.setAttribute("aria-label", "Appearance, currently " + labels.join(", "));
  }

  function save(name, value) {
    let stored = false;
    try {
      localStorage.setItem(keys[name], value);
      stored = true;
    } catch {
      /* Storage can be disabled for files. */
    }
    if (!offline) return;
    const current = new URL(location.href);
    if (stored) current.searchParams.delete("rsm-" + name);
    else current.searchParams.set("rsm-" + name, value);
    if (current.href !== location.href) {
      try {
        history.replaceState(history.state, "", current);
      } catch {
        /* Restricted preview. */
      }
    }
  }

  function initial(name, options) {
    const incoming = offline && page.searchParams.get("rsm-" + name);
    if (options.includes(incoming)) {
      save(name, incoming);
      return incoming;
    }
    try {
      const value = localStorage.getItem(keys[name]);
      if (options.includes(value)) return value;
    } catch {
      /* Use the default when storage is unavailable. */
    }
    return options[0];
  }
  mode = initial("theme", modes);
  palette = initial("palette", palettes);
  apply();

  // Browsers can isolate storage per file. Carry this preference on local
  // page-to-page navigation, leaving hash navigation and external links alone.
  function prepareLink(event) {
    const link = event.target.closest?.("a[href]");
    if (!link || !/\.html(?:[?#]|$)/i.test(link.getAttribute("href"))) return;
    const dest = new URL(link.href);
    if (dest.protocol !== "file:" || new URL(".", dest).href !== new URL(".", page).href) return;
    dest.searchParams.set("rsm-theme", mode);
    dest.searchParams.set("rsm-palette", palette);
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
    const trigger = document.getElementById("appearance-button");
    const menu = document.getElementById("appearance-menu");
    if (!trigger || !menu) return;
    const control = trigger.parentElement;
    const choices = Array.from(menu.querySelectorAll("button"));
    apply();
    control.hidden = false;

    function openMenu(choice) {
      if (research) research.open = false;
      menu.hidden = false;
      trigger.setAttribute("aria-expanded", "true");
      choice.focus();
    }
    function closeMenu(returnFocus = false) {
      menu.hidden = true;
      trigger.setAttribute("aria-expanded", "false");
      if (returnFocus) trigger.focus();
    }
    trigger.addEventListener("click", () => {
      if (menu.hidden) openMenu(choices.find((choice) => choice.value === mode));
      else closeMenu(true);
    });
    trigger.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
      event.preventDefault();
      openMenu(event.key === "ArrowDown" ? choices[0] : choices.at(-1));
    });
    menu.addEventListener("click", (event) => {
      const choice = event.target.closest("button");
      if (!choice) return;
      if (palettes.includes(choice.value)) {
        palette = choice.value;
        save("palette", palette);
      } else {
        mode = choice.value;
        save("theme", mode);
      }
      apply();
      closeMenu(true);
    });
    menu.addEventListener("keydown", (event) => {
      const index = choices.indexOf(document.activeElement);
      switch (event.key) {
        case "Escape":
          closeMenu(true);
          break;
        case "Home":
          choices[0].focus();
          break;
        case "End":
          choices.at(-1).focus();
          break;
        case "ArrowDown":
          choices[(index + 1) % choices.length].focus();
          break;
        case "ArrowUp":
          choices[(index + choices.length - 1) % choices.length].focus();
          break;
        case "Tab":
          closeMenu(true);
          return;
        default:
          return;
      }
      event.preventDefault();
    });
    document.addEventListener("click", (event) => {
      if (!menu.hidden && !control.contains(event.target)) closeMenu();
    });
    control.addEventListener("focusout", (event) => {
      if (!menu.hidden && event.relatedTarget && !control.contains(event.relatedTarget)) closeMenu();
    });
  });
  window.addEventListener("storage", (event) => {
    if (event.storageArea !== localStorage) return;
    if (event.key === keys.theme || event.key === null)
      mode = modes.includes(event.newValue) ? event.newValue : modes[0];
    else if (event.key !== keys.palette) return;
    if (event.key === keys.palette || event.key === null)
      palette = palettes.includes(event.newValue) ? event.newValue : palettes[0];
    apply();
  });
})();
