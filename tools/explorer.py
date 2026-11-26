"""Export the handheld display explorer as a self-contained, offline HTML file."""
import argparse
from collections import defaultdict
from fractions import Fraction
from html import escape
import json
from pathlib import Path

from .catalog import ROOT, crt_route_observations, read_json
from .compare import integer_geometry
from .policy import display_gate
from .theme import page_template
from .mapping import REFERENCE_KINDS, mapping_review
from .presentation import crt_view

WEB = ROOT / "web"
# Presentation labels used by existing exports. Catalog kind determines inclusion.
DISPLAY_LABELS = {
    "nintendo.game-boy-advance": ("Game Boy Advance", "Nintendo"),
    "nintendo.nes": ("NES / Famicom", "Nintendo"),
    "nintendo.snes": ("SNES / Super Famicom", "Nintendo"),
    "nintendo.ds": ("Nintendo DS", "Nintendo"),
    "nintendo.3ds": ("Nintendo 3DS", "Nintendo"),
    "nintendo.dsi": ("Nintendo DSi", "Nintendo"),
    "nintendo.wii-u": ("Wii U", "Nintendo"),
    "nintendo.game-boy": ("Game Boy", "Nintendo"),
    "nintendo.game-boy-color": ("Game Boy Color", "Nintendo"),
    "sega.game-gear": ("Game Gear", "Sega"),
    "sega.mega-drive": ("Mega Drive / Genesis", "Sega"),
    "commodore.c64": ("Commodore 64", "Commodore"),
    "sony.psp": ("PlayStation Portable", "Sony"),
    "sony.vita": ("PlayStation Vita", "Sony"),
    "fantasy.pico-8": ("PICO-8", "Lexaloffle"),
}


def display_name(key, canonical_name):
    return DISPLAY_LABELS.get(key, (canonical_name, None))[0]


def aspect_fit(aspect, panel):
    w, h = aspect
    height = min(Fraction(panel[1]), Fraction(panel[0] * h, w))
    return [round(height * w / h), round(height)]


def geometry(mode, panel):
    if not mode or not panel:
        return {}
    if "reference_height_lines" in mode:
        view = crt_view(mode, panel)
        k = view["integer_height"]
        height = mode["reference_height_lines"] * k
        frame = [round(height * Fraction(*mode["display_dar"])), height]
        return {
            "Reference fit": dict(active=view["active"], frame=view["frame"]),
            "Whole scanlines": dict(active=view["integer_active"], frame=frame, scale=k),
        }
    k, w, h = integer_geometry(mode["active_px"], mode["par"], panel)
    views = {}
    if k:
        views["Integer scale"] = dict(active=[w, h], scale=k)
        if mode["par"] != [1, 1]:
            views["Integer scale"]["pixel_block"] = [n * k for n in mode["par"]]
    views["Aspect fit"] = dict(active=aspect_fit(mode["active_dar"], panel))
    return views


def device_results(system, mode, devices):
    results = {}
    for d in devices:
        gate = display_gate(system["screens"], d["physical_screens"], per_title=system["per_title"])
        views = {}
        if gate != "excluded" and d["panel_px"]:
            if mode and mode.get("mode_type") == "output_frame":
                views["Output frame"] = dict(active=aspect_fit(mode["display_dar"], d["panel_px"]), frame_only=True)
            elif mode and gate == "pass":
                views = geometry(mode, d["panel_px"])
            elif system["frame_dar"]:
                views["Monitor fit"] = dict(active=aspect_fit(system["frame_dar"], d["panel_px"]), frame_only=True)
        if mode and mode.get("basis") == "output":
            for view in views.values():
                view["basis"] = "output"
        results[d["id"]] = dict(gate=gate, views=views)
    for d in devices:
        result = results[d["id"]]
        if result["views"]:
            result["same_geometry_as"] = [other["id"] for other in devices if other["id"] != d["id"]
                                          and other["panel_px"] == d["panel_px"]
                                          and results[other["id"]]["views"] == result["views"]]
    return results


def observation_text(row):
    sample = row.get("sample")
    if not sample:
        return ""
    dimensions = []
    for d in sample["displays"]:
        if d["type"] == "vector":
            dimensions.append("vector display")
        elif "width" in d and "height" in d:
            size = f'{d["width"]} × {d["height"]}'
            if d["rotate"] != "0":
                size += f' (rotated {d["rotate"]}°)'
            dimensions.append(size)
    return f'{sample["name"]} · {", ".join(dimensions)} · {sample["status"]} driver'


def system_folder_aliases(devices, baseline):
    aliases = defaultdict(set)
    for folders in read_json("aliases.json").values():
        for folder, targets in folders.items():
            for target in targets:
                aliases[target].add(folder)
    for link in read_json("source-links.json"):
        if link["relation"] == "frontend_folder" or (
                link["source"] == "batocera" and link["relation"] == "platform_definition"):
            folder = link["key"]
        elif link["relation"] == "frontend_profile" and "folder" in baseline.get(link["source"], {}):
            folder = Path(baseline[link["source"]]["folder"]).name
        else:
            continue
        for target in link["targets"]:
            aliases[target].add(folder)
    for device in devices:
        for target, folder in device.get("rom_folders", {}).items():
            aliases[target].add(folder)
    return aliases


def build_data():
    entities = {e["id"]: e for e in read_json("catalog.json")}
    modes = defaultdict(list)
    for mode in read_json("display-modes.json"):
        modes[mode["entity"]].append(mode)
    observations = read_json("display-observations.json")["systems"]
    unknown = (observations.keys() | modes.keys()) - entities.keys()
    if unknown:
        raise ValueError(f"Unrecognized display system IDs: {sorted(unknown)}")
    devices = [d for d in read_json("devices.json") if d["role"] == "owned"]
    baseline = read_json("imports/baseline.json")
    aliases = system_folder_aliases(devices, baseline)
    systems = []
    for key, entity in entities.items():
        if entity["kind"] in REFERENCE_KINDS:
            continue
        name, maker = DISPLAY_LABELS.get(key, (entity["name"], None))
        row = observations.get(key, {})
        available = modes[key]
        evidence = entity["evidence"] + row.get("evidence", [])
        for mode in available:
            evidence += mode["evidence"]
        if "sample" in row:
            evidence.append("mame-display-0289")
        note = row.get("note", "")
        if not note and not available and not row.get("sample"):
            if entity["kind"] in ("engine", "interpreter", "runtime"):
                note = "The game, software configuration or host determines its display size."
            elif entity["kind"] == "dedicated_family":
                note = "Select a specific hardware model to identify its display."
        system = dict(id=key, name=name, canonical_name=entity["name"], maker=maker, kind=entity["kind"],
                      folder_aliases=sorted(aliases[key]), screens=entity.get("required_physical_screens"),
                      per_title=entity.get("screen_rule") == "per-title", mode=available[0] if available else None,
                      screen_count_is_policy=entity.get("screen_rule") == "collection-policy",
                      frame_dar=row.get("frame_dar"), display_note=note, raster_example=observation_text(row),
                      driver_url=("https://github.com/mamedev/mame/blob/mame0289/src/mame/" + row["sample"]["driver"]
                                  if row.get("sample") else None),
                      evidence=list(dict.fromkeys(evidence)))
        system["results"] = device_results(system, system["mode"], devices)
        system["alternate_modes"] = [dict(mode=m, results=device_results(system, m, devices)) for m in available[1:]]
        systems.append(system)
    refs = {s["id"]: s for s in read_json("references.json") + read_json("sources.lock.json")}
    evidence = {e.split("#")[0] for row in systems + devices for e in row["evidence"]}
    routes = read_json("compatibility.json") + crt_route_observations(baseline)
    evidence.update(r["frontend_profile"] for r in routes)
    included = {s["id"] for s in systems}
    assignments = [a for r in mapping_review()["records"] if r["entity"] in included for a in r["proposals"]]
    return dict(devices=devices, systems=systems, routes=routes,
                assignments=assignments,
                sources={i: refs[i] for i in sorted(evidence)})


def pixels(size):
    return " × ".join(str(v) for v in size) + " px"


def comparison_row(device, result, names):
    panel = device["panel_px"]
    measurements = []
    for label, view in result["views"].items():
        active = pixels(view["active"])
        frame = f' · {pixels(view["frame"])} CRT frame' if view.get("frame") else ""
        scale = f' ({view["scale"]}×)' if "scale" in view else ""
        if "pixel_block" in view:
            scale = " (" + " × ".join(map(str, view["pixel_block"])) + " px per source pixel)"
        extent = "frame" if view.get("frame_only") or view.get("basis") == "output" else "active"
        measurements.append(f'<strong>{escape(label)}{scale}</strong> · {active} {extent}{frame}')
    if measurements:
        view = next(iter(result["views"].values()))
        w, h = view["active"]
        miniature = (f'<span class="report-panel" aria-hidden="true" '
                     f'style="aspect-ratio:{panel[0]}/{panel[1]}">'
                     f'<i style="width:{100*w/panel[0]:.3f}%;height:{100*h/panel[1]:.3f}%"></i></span>')
        outcome = "<br>".join(measurements)
        if "Aspect fit" in result["views"] and "Integer scale" not in result["views"]:
            outcome += "<br>No exact integer fit"
        peers = result.get("same_geometry_as")
        if peers:
            outcome += "<br>Same pixel geometry as " + ", ".join(escape(names[key]) for key in peers)
    else:
        miniature = ""
        outcome = {"excluded": "Excluded · too few physical screens",
                   "pass": "Screen count passes · display geometry unaudited"}.get(
                       result["gate"], "Screen count unknown · display geometry unaudited")
    return (f'<tr><th scope="row">{escape(device["name"])}</th>'
            f'<td>{miniature}{pixels(panel) if panel else "Unknown"}</td><td>{outcome}</td></tr>')


def comparison_report(data):
    systems, devices = data["systems"], data["devices"]
    names = {d["id"]: d["name"] for d in devices}
    links = " · ".join(f'<a href="#system-{escape(s["id"])}">{escape(s["name"])}</a>' for s in systems)
    parts = ['<div id="comparison-report"><div class="page-head"><div><h1>Display explorer</h1>',
             f'<p>{len(systems)} original systems · {len(devices)} owned handhelds</p>',
             '</div></div>', f'<p class="report-index">{links}</p>']
    for s in systems:
        mode = s["mode"]
        if mode and "raster_px" not in mode:
            description = escape(mode["mode"])
        elif mode:
            description = f'{escape(mode["mode"])} · {pixels(mode["raster_px"])} {escape(mode.get("raster_kind", "source raster"))}'
            if mode.get("reference_height_lines"):
                description += " · " + ":".join(map(str, mode["display_dar"])) + " CRT reference frame"
        else:
            count = s["screens"]
            if s["per_title"]:
                description = "Screen requirements vary by title."
            elif count is None:
                description = "Screen requirement unknown."
            else:
                description = f'{count} physical screen{"s" if count != 1 else ""} required'
            if s["screen_count_is_policy"]:
                description += " by collection policy"
        if s["frame_dar"] and not mode:
            description += " · Monitor reference " + ":".join(map(str, s["frame_dar"])) + " (active crop and PAR unverified)"
        if s["raster_example"]:
            description += f' · <a href="{escape(s["driver_url"])}">MAME driver example</a> · ' + escape(s["raster_example"])
        if s["display_note"] or (mode and mode.get("note")):
            description += " · " + escape((mode or {}).get("note") or s["display_note"])
        if mode and mode.get("basis") == "output":
            description += " · Output-frame fit. Game rendering resolution and baked-in borders depend on the title."
        parts.extend([f'<section class="report-section" id="system-{escape(s["id"])}">',
                      f'<h2>{escape(s["name"])}</h2><p>{description}</p>',
                      '<table><thead><tr><th scope="col">Handheld</th><th scope="col">Panel</th>'
                      '<th scope="col">Display result</th></tr></thead><tbody>'])
        parts.extend(comparison_row(d, s["results"][d["id"]], names) for d in devices)
        parts.append('</tbody></table>')
        for alt in s["alternate_modes"]:
            m = alt["mode"]
            parts.append(f'<details><summary>{escape(m["mode"])}</summary><p>{escape(m.get("note", ""))}</p>'
                         '<table><thead><tr><th>Handheld</th><th>Panel</th><th>Display result</th></tr></thead><tbody>')
            parts.extend(comparison_row(d, alt["results"][d["id"]], names) for d in devices)
            parts.append('</tbody></table></details>')
        parts.append('</section>')
    parts.append('<section id="comparison-sources" class="report-section"><h2>Evidence</h2>'
                 '<p>ES-DE profiles record launcher configuration. Gameplay performance on the owned devices is untested.</p><ul>')
    for key, source in data["sources"].items():
        label = escape(source.get("description") or source.get("path") or key)
        url = source.get("url") or ""
        if url.startswith(("https://", "http://")):
            label = f'<a href="{escape(url)}">{label}</a>'
        parts.append(f'<li>{label}</li>')
    parts.append('</ul></section></div>')
    return "\n".join(parts)


def render(*, include_overview=False):
    template = page_template("explorer.html")
    template = template.replace("<!-- SYSTEM_RESEARCH -->", '<a id="system-research" href="review.html">View system research</a>' if include_overview else "")
    template = template.replace("<!-- OVERVIEW_LINK -->", '<a href="index.html">My handhelds</a>' if include_overview else "")
    snapshot = build_data()
    data = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace("<!-- COMPARISON_REPORT -->", comparison_report(snapshot)).replace(
        "/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8")).replace(
        "/* EXPLORER_JS */", (WEB / "explorer.js").read_text(encoding="utf-8")).replace("EXPLORER_DATA", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write a standalone HTML file; default is stdout")
    output = parser.parse_args().output
    if output:
        output.write_text(render(), encoding="utf-8")
    else:
        print(render())
