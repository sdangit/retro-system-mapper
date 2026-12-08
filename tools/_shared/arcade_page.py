"""Build the offline arcade display inventory and driver lookup."""
from html import escape
import json

from .catalog import read_json
from .theme import WEB, page_template


def count_share(count, total):
    return f"{count:,} ({count / total:.1%})"


def arcade_page():
    inventory = read_json("imports/arcade-displays.json")
    mame, fbneo = inventory["mame"], inventory["fbneo"]
    orientations = [
        ("horizontal", "Horizontal raster"), ("vertical", "Vertical raster (TATE)"),
        ("multiple displays", "Multiple displays"), ("vector", "Vector"), ("lcd", "LCD"),
        ("no display", "No display entry"),
    ]
    known = {key for key, label in orientations}
    for key in sorted((mame["orientations"].keys() | fbneo["orientations"].keys()) - known):
        orientations.append((key, key.capitalize()))
    rows = []
    for key, label in orientations:
        cells = "".join(f"<td>{count_share(source['orientations'].get(key, 0), source['sets'])}</td>"
                        for source in (mame, fbneo))
        rows.append(f'<tr><th scope="row">{escape(label)}</th>{cells}</tr>')

    aspects = "".join(f'<tr><th scope="row">{escape(dar)}</th><td>{count_share(count, fbneo["sets"])}</td></tr>'
                      for dar, count in sorted(fbneo["aspects"].items(), key=lambda item: -item[1]))
    links = []
    for source, label in (("mame", "MAME"), ("fbneo", "FBNeo")):
        for orientation, shape in (("horizontal", "4:3"), ("vertical", "3:4")):
            links.append(f'<a href="display.html?system=arcade.{source}-{orientation}">'
                         f'{label} {shape}</a>')
    pin = next(s for s in read_json("sources.lock.json") if s["id"] == "fbneo-arcade-dat")
    data = json.dumps({key: value["groups"] for key, value in inventory.items()},
                      ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return (page_template("arcade.html")
            .replace("/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8"))
            .replace("<!-- ORIENTATION_ROWS -->", "".join(rows))
            .replace("<!-- MAME_TOTAL -->", f'{mame["sets"]:,}')
            .replace("<!-- FBNEO_TOTAL -->", f'{fbneo["sets"]:,}')
            .replace("<!-- MAME_CLONES -->", f'{mame["clones"]:,}')
            .replace("<!-- FBNEO_CLONES -->", f'{fbneo["clones"]:,}')
            .replace("<!-- MAME_VERSION -->", escape(mame["version"].split()[0]))
            .replace("<!-- FBNEO_VERSION -->", escape(fbneo["version"]))
            .replace("FBNEO_SOURCE_URL", escape(pin["url"], quote=True))
            .replace("<!-- ASPECT_ROWS -->", aspects)
            .replace("<!-- LAYOUT_LINKS -->", " · ".join(links))
            .replace("ARCADE_DATA", data)
            .replace("/* ARCADE_JS */", (WEB / "arcade.js").read_text(encoding="utf-8")))
