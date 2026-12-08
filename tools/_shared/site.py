"""Build the offline handheld overview and its display explorer."""
from fractions import Fraction
from html import escape
from itertools import groupby
import json
import re
from shutil import copyfile
import subprocess
from urllib.parse import urlencode

from .catalog import DATA, ROOT, digest, read_json
from .performance import model_performance
from .criteria import criteria_data
from .collection import index, build_profiles
from .theme import page_template
from tools.explorer import WEB, render, system_folder_aliases, system_search_names
from tools.mapping import REFERENCE_KINDS, mapping_review
from .review_page import discovery_page, review_page


STATE_LABELS = {"remap": "Alternate binding", "control_gap": "Layout mismatch", "primary": "Best fit", "secondary": "Other fit", "equivalent": "Equal fit",
                "mode": "Varies by mode", "limited": "Title-dependent", "inferred": "Generation estimate", "lead": "Emulator lead", "selected": "Selected", "excluded": "Excluded"}
MARKS = {"remap": "↔", "control_gap": "!", "primary": "★", "secondary": "◎", "equivalent": "=", "mode": "≈", "limited": "△", "inferred": "~", "lead": "?", "selected": "✓"}
GROUP_LABELS = {"console": "Consoles", "handheld": "Handhelds", "computer": "Computers",
                "computer_family": "Computer families", "fantasy_console": "Fantasy consoles",
                "arcade_layout": "Arcade layouts", "arcade_board": "Arcade boards"}


def handheld_groups(models, inventory):
    profiles = {m["id"]: m for m in models}
    for device in inventory:
        profiles[device["id"]] = {**profiles.get(device["id"], {}), **device}

    def aspect(profile):
        pixels = profile.get("panel_px")
        if pixels:
            return Fraction(*pixels)
        # Some variants have different resolutions but share a screen shape.
        sizes = re.findall(r"(\d+)\s*[×x]\s*(\d+)", profile.get("resolution") or "")
        shapes = {Fraction(int(w), int(h)) for w, h in sizes if int(h) and int(w)}
        return shapes.pop() if len(shapes) == 1 else None

    entries = [(aspect(p), p["name"].casefold(), p["id"]) for p in profiles.values()]
    entries.sort(key=lambda item: (item[0] is None, *item))
    return [dict(label=f"{shape.numerator}:{shape.denominator}" if shape else "Varies / unknown",
                 devices=[entry[2] for entry in members])
            for shape, members in groupby(entries, key=lambda item: item[0])]


def overview(report=None):
    devices = [d for d in read_json("devices.json") if d["role"] == "owned"]
    inventory = {d["id"]: d for d in devices}
    all_groups = handheld_groups(read_json("handheld-models.json")["models"],
                                 [d for d in read_json("devices.json") if d["role"] in ("owned", "reference")])
    visible_groups = [(g["label"], [key for key in g["devices"] if key in inventory]) for g in all_groups]
    columns = {key: [] for _, members in visible_groups for key in members}
    aspect_headers = "".join(f'<th scope="colgroup" colspan="{len(members)}">{escape(label)}</th>'
                             for label, members in visible_groups if members)
    colgroups = "".join(f'<colgroup span="{len(members)}"></colgroup>' for _, members in visible_groups if members)
    report = report if report is not None else mapping_review()
    reviews = {r["entity"]: r for r in report["records"] if r["kind"] not in REFERENCE_KINDS}
    performance = model_performance(inventory.keys())
    facts = criteria_data(report, [inventory[key] for key in columns], performance=performance)
    ranked = json.loads(subprocess.run(["node", str(WEB / "placement-ranking.js")], input=json.dumps(facts),
                                      capture_output=True, check=True, text=True).stdout)

    def device_header(device):
        scope = '<br/><small>Dual-screen only</small>' if device.get("dual_screen_only") else ""
        return f'<th scope="col" data-device="{escape(device["id"])}">{escape(device["name"])}{scope}</th>'

    headers = "".join(device_header(inventory[key]) for key in columns)
    rows = []
    other_destinations = {}
    groups = set()
    shown_states = set()
    for key in sorted(facts, key=lambda k: reviews[k]["name"].casefold()):
        name = escape(reviews[key]["name"])
        kind = reviews[key]["kind"]
        groups.add(kind)
        cell_data = f'data-system="{escape(key)}" data-kind="{escape(kind)}"'
        default = ranked[key]
        cells = []
        for device in columns:
            state = default["states"].get(device)
            if not state:
                cells.append("<td></td>")
                continue
            reason = default["reasons"][device]
            cells.append(f'<td data-state="{state}" title="{escape(reason)}">{STATE_LABELS[state]}</td>')
            if state not in MARKS:
                continue
            shown_states.add(state)
            query = {"device": device, "system": key, "scaling": "aspect"}
            mode = default["sourceModes"].get(device)
            if mode:
                query["mode"] = mode
            href = f'display.html?{escape(urlencode(query))}#system-{escape(key)}'
            columns[device].append(
                f'<li {cell_data} data-state="{state}"><span class="assignment-mark" aria-hidden="true" '
                f'title="{STATE_LABELS[state]}">{MARKS[state]}</span>'
                f'<a href="{href}" aria-describedby="key-{state}" title="{escape(reason)}">{name}</a></li>')
        row_label = f'<a href="review.html#{escape(key)}">{name}</a>'
        outcome = default["outside"]
        if outcome:
            other_destinations.setdefault(outcome, []).append(
                f'<li {cell_data} data-state="unplaced"><a href="review.html#{escape(key)}">{name}</a></li>')
            row_label += f'<small>{escape(outcome)}</small>'
        first = escape(default.get("first", ""))
        rows.append(f'<tr {cell_data} data-default="{first}"><th scope="row">{row_label}</th>{"".join(cells)}</tr>')

    names = "".join(f'<td data-device="{escape(device)}"><ul>{"".join(items)}</ul></td>'
                    for device, items in columns.items())
    legend = []
    for state, mark in MARKS.items():
        hidden = ' hidden="hidden"' if state not in shown_states else ""
        legend.append(f'<li data-key="{state}"{hidden}><span class="assignment-mark" aria-hidden="true">{mark}</span>'
                      f'<span id="key-{state}">{STATE_LABELS[state]}</span></li>')
    options = "".join(f'<option value="{escape(group)}">{escape(GROUP_LABELS.get(group, group.replace("_", " ").title()))}</option>'
                      for group in sorted(groups))
    group_styles = "\n".join(
        f'body:has(#group option[value="{kind}"]:checked) :is(.table-views,#choices) [data-kind]:not([data-kind="{kind}"]){{display:none}}'
        f'body:has(#group option[value="{kind}"]:checked) .outside:not(:has(li[data-kind="{kind}"])){{display:none}}'
        for kind in sorted(groups)
    )
    other = "".join(f'<details class="outside"><summary>{escape(outcome)} '
                    f'<span class="total">({len(items)})</span></summary><ul>{"".join(items)}</ul></details>'
                    for outcome, items in sorted(other_destinations.items()))
    aliases = system_folder_aliases(devices, read_json("imports/baseline.json"))
    search_names = system_search_names()
    search_terms = {key: sorted({key, reviews[key]["name"], *search_names[key], *aliases[key]}) for key in facts}
    shapes = sorted({shape for row in facts.values() for shape in row["shapes"]})
    payload = dict(catalog_sha256=digest((DATA / "catalog.json").read_bytes()),
                   handheld_groups=all_groups, models=index(), rows=facts, labels=STATE_LABELS, marks=MARKS,
                   devices={d["id"]: d["name"] for d in devices},
                   history_sources=read_json("system-history.json")["sources"], performance=performance)
    return (page_template("overview.html")
            .replace("/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8"))
            .replace("SYSTEM_SEARCH_DATA", json.dumps(search_terms, ensure_ascii=False).replace("<", "\\u003c"))
            .replace("CRITERIA_DATA", json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
            .replace("<!-- SHAPES -->", "".join(f'<option>{escape(shape)}</option>' for shape in shapes))
            .replace("/* COLLECTION_JS */", (WEB / "collection.js").read_text())
            .replace("/* RANKING_JS */", (WEB / "placement-ranking.js").read_text())
            .replace("/* OVERVIEW_FILTER_JS */", (WEB / "overview-filters.js").read_text())
            .replace("/* OVERVIEW_FILTER_CSS */", (WEB / "overview-filters.css").read_text())
            .replace("/* OVERVIEW_JS */", (WEB / "overview.js").read_text(encoding="utf-8"))
            .replace("/* GROUP_FILTERS */", group_styles)
            .replace("<!-- COLGROUPS -->", colgroups)
            .replace("<!-- RATIO_HEADERS -->", aspect_headers)
            .replace("<!-- DEVICES -->", headers)
            .replace("<!-- NAMES -->", names)
            .replace("<!-- OUTSIDE -->", other)
            .replace("<!-- ASSIGNMENT_KEY -->", "".join(legend))
            .replace("<!-- MATRIX -->", "".join(rows))
            .replace("<!-- GROUPS -->", options))


def build(dist):
    from .arcade_page import arcade_page
    from .directories import directories_page
    from .discovery_audit import build_audit

    dist.mkdir(exist_ok=True)
    copyfile(ROOT / "VERSION", dist / "VERSION")
    copyfile(ROOT / "DATA-SOURCES.txt", dist / "DATA-SOURCES.txt")
    from tools.explorer import build_data
    report = mapping_review()
    build_profiles(dist, report, build_data()["systems"])
    discovery = build_audit()
    (dist / "index.html").write_text(overview(report), encoding="utf-8")
    (dist / "display.html").write_text(render(include_overview=True), encoding="utf-8")
    (dist / "review.html").write_text(review_page(report), encoding="utf-8")
    (dist / "discovery.html").write_text(discovery_page(discovery), encoding="utf-8")
    (dist / "arcade.html").write_text(arcade_page(), encoding="utf-8")
    (dist / "directories.html").write_text(directories_page(), encoding="utf-8")
    for filename in ("arcade-displays.json", "esde-directories.json"):
        copyfile(ROOT / "data" / "imports" / filename, dist / filename)
    for name, data in [("mapping-review", report), ("discovery-review", discovery),
                       ("extra-platform-leads", read_json("imports/extra-platform-leads.json"))]:
        (dist / (name + ".json")).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build(ROOT / "dist")
