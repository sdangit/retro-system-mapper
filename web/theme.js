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
    const trigger = document.getElementById("appearance-button");
    if (trigger) {
      for (const choice of document.querySelectorAll("#appearance-menu button")) {
        choice.setAttribute("aria-checked", String(choice.value === mode));
        if (choice.value === mode)
          trigger.setAttribute("aria-label", "Appearance, currently " + choice.textContent);
      }
    }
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
    const trigger = document.getElementById("appearance-button");
    const menu = document.getElementById("appearance-menu");
    if (!trigger || !menu) return;
    const control = trigger.parentElement;
    const choices = Array.from(menu.querySelectorAll("button"));
    apply(mode);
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
      apply(choice.value);
      save();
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
    if (event.key === key || event.key === null) apply(event.newValue);
  });
})();
