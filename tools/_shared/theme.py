"""Embed the same color scheme and manual control in each offline HTML export."""

import re
from pathlib import Path

WEB = Path(__file__).resolve().parents[2] / "web"


def with_theme(markup):
    dark = (WEB / "dark-palette.css").read_text(encoding="utf-8")
    styles = (WEB / "theme.css").read_text(encoding="utf-8").replace("/* DARK_PALETTE */", dark)
    script = "\n".join(
        (WEB / filename).read_text(encoding="utf-8") for filename in ("settings-state.js", "theme.js")
    )
    head = (
        f'<meta name="color-scheme" content="light dark">\n<style>{styles}</style>\n<script>{script}</script>'
    )
    control = (
        '<label class="theme-control" hidden>Theme '
        '<select id="color-theme" aria-label="Color theme">'
        '<option value="system">System</option><option value="light">Light</option>'
        '<option value="dark">Dark</option></select></label>'
    )
    return markup.replace("<!-- THEME_HEAD -->", head).replace("<!-- THEME_CONTROL -->", control)


def site_navigation(name):
    def link(page, path, label):
        current = ' aria-current="page"' if name == page else ""
        return f'<a href="{path}"{current}>{label}</a>'

    research = "".join(
        link(page, page, label)
        for page, label in (
            ("arcade.html", "Arcade displays"),
            ("directories.html", "ES-DE folders"),
            ("review.html", "Mapping review"),
            ("discovery.html", "Discovery review"),
        )
    )
    return (
        '<nav aria-label="Site navigation">'
        + link("overview.html", "index.html", "My handhelds")
        + link("systems.html", "systems.html", "System explorer")
        + link("explorer.html", "display.html", "Display explorer")
        + '<details class="research-nav"><summary>Research</summary><div>'
        + research
        + "</div></details><!-- THEME_CONTROL --></nav>"
    )


def page_template(name, *, standalone=False):
    version = (WEB.parent / "VERSION").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version):
        raise ValueError("VERSION must contain a major.minor.patch release number.")
    template = (WEB / name).read_text(encoding="utf-8")
    nav = "<!-- THEME_CONTROL -->" if standalone else site_navigation(name)
    template = template.replace("<!-- SITE_NAV -->", nav)
    return with_theme(template.replace("<!-- SITE_VERSION -->", version))
