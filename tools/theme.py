"""Embed the same color scheme and manual control in each offline HTML export."""
from pathlib import Path


WEB = Path(__file__).resolve().parents[1] / "web"


def with_theme(markup):
    dark = (WEB / "dark-palette.css").read_text(encoding="utf-8")
    styles = (WEB / "theme.css").read_text(encoding="utf-8").replace("/* DARK_PALETTE */", dark)
    script = (WEB / "theme.js").read_text(encoding="utf-8")
    head = f'<meta name="color-scheme" content="light dark">\n<style>{styles}</style>\n<script>{script}</script>'
    control = ('<label class="theme-control" hidden>Theme '
               '<select id="color-theme" aria-label="Color theme">'
               '<option value="system">System</option><option value="light">Light</option>'
               '<option value="dark">Dark</option></select></label>')
    return markup.replace("<!-- THEME_HEAD -->", head).replace("<!-- THEME_CONTROL -->", control)


def page_template(name):
    return with_theme((WEB / name).read_text(encoding="utf-8"))
