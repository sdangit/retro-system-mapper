"""Embed the same color scheme and manual control in each offline HTML export."""

import re
from pathlib import Path
from urllib.parse import quote

WEB = Path(__file__).resolve().parents[2] / "web"


def with_theme(markup):
    dark = (WEB / "dark-palette.css").read_text(encoding="utf-8")
    styles = (WEB / "theme.css").read_text(encoding="utf-8").replace("/* DARK_PALETTE */", dark)
    script = "\n".join(
        (WEB / filename).read_text(encoding="utf-8") for filename in ("settings-state.js", "theme.js")
    )
    # Keep the masthead mark available offline and on project subpaths.
    icon = quote(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        '<rect width="32" height="32" rx="8" fill="#bfed9e"/>'
        '<path fill="#193c35" d="M13 5h6v8h8v6h-8v8h-6v-8H5v-6h8z"/></svg>'
    )
    head = (
        f'<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,{icon}">\n'
        f'<meta name="color-scheme" content="light dark">\n<style>{styles}</style>\n<script>{script}</script>'
    )
    choices = "".join(
        f'<button type="button" role="menuitemradio" aria-checked="{str(mode == "system").lower()}" '
        f'tabindex="-1" value="{mode}">{mode.title()}</button>'
        for mode in ("system", "light", "dark")
    )
    palettes = "".join(
        f'<button type="button" role="menuitemradio" aria-checked="{str(name == "forest").lower()}" '
        f'tabindex="-1" value="{name}">{name.title()}<span aria-hidden="true" class="swatch" '
        f'data-palette="{name}"></span></button>'
        for name in ("forest", "ocean", "plum", "ember")
    )
    control = (
        '<div class="theme-control" hidden><button type="button" id="appearance-button" '
        'aria-label="Appearance, currently System" title="Appearance" aria-haspopup="menu" '
        'aria-expanded="false" aria-controls="appearance-menu">'
        '<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true" focusable="false">'
        '<circle cx="10" cy="10" r="8" fill="none" stroke="currentColor" stroke-width="1.6"/>'
        '<path d="M10 2a8 8 0 0 1 0 16Z" fill="currentColor"/></svg></button>'
        '<div id="appearance-menu" role="menu" aria-labelledby="appearance-title" hidden>'
        '<span id="appearance-title" role="presentation">Appearance</span>'
        '<div role="group" aria-label="Mode">' + choices + "</div>"
        '<span id="palette-title" role="presentation">Color palette</span>'
        '<div role="group" aria-labelledby="palette-title">' + palettes + "</div></div></div>"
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
        + "</div></details></nav><!-- THEME_CONTROL -->"
    )


def page_template(name, *, standalone=False):
    version = (WEB.parent / "VERSION").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version):
        raise ValueError("VERSION must contain a major.minor.patch release number.")
    template = (WEB / name).read_text(encoding="utf-8")
    nav = "<!-- THEME_CONTROL -->" if standalone else site_navigation(name)
    template = template.replace("<!-- SITE_NAV -->", nav)
    return with_theme(template.replace("<!-- SITE_VERSION -->", version))
