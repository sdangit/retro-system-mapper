"""Export the handheld display explorer as a self-contained, offline HTML file."""

import argparse
import json
import re
from collections import defaultdict
from html import escape
from pathlib import Path

from tools.mapping import REFERENCE_KINDS, mapping_review

from ._shared.catalog import ROOT, crt_route_observations, read_json
from ._shared.collection import starter_profiles
from ._shared.controllers import ds_stylus, target_controls
from ._shared.display_geometry import device_results
from ._shared.policy import screen_requirement
from ._shared.system_sets import system_selection_script
from ._shared.theme import page_template

WEB = ROOT / "web"


def observation_text(row):
    sample = row.get("sample")
    if not sample:
        return ""
    dimensions = []
    for d in sample["displays"]:
        if d["type"] == "vector":
            dimensions.append("vector display")
        elif "width" in d and "height" in d:
            size = f"{d['width']} × {d['height']}"
            if d["rotate"] != "0":
                size += f" (rotated {d['rotate']}°)"
            dimensions.append(size)
    return f"{sample['name']} · {', '.join(dimensions)} · {sample['status']} driver"


def system_folder_aliases(devices, baseline):
    aliases = defaultdict(set)
    for folders in read_json("aliases.json").values():
        for folder, targets in folders.items():
            for target in targets:
                aliases[target].add(folder)
    for link in read_json("source-links.json"):
        if link["relation"] == "frontend_folder" or (
            link["source"] == "batocera" and link["relation"] == "platform_definition"
        ):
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


def system_search_names():
    names = {e["id"]: set(e.get("name_aliases", [])) for e in read_json("catalog.json")}
    for folder in read_json("imports/esde-directories.json")["folders"].values():
        for key in folder["candidates"]:
            names[key].add(folder["name"])
            names[key].update(route["name"] for route in folder["profiles"].values() if route.get("name"))
    return names


def arcade_launchers(profiles, source):
    # ES-DE also lists unrelated emulator frontends under the MAME folder.
    prefixes = ("MAME", "HBMAME", "GroovyMAME") if source == "set.mame" else ("FinalBurn Neo",)
    return {
        profile: [
            label for board in folders.values() for label in board["listed"] if label.startswith(prefixes)
        ]
        for profile, folders in profiles.items()
    }


def build_data(devices=None, device_sources=None):
    entities = {e["id"]: e for e in read_json("catalog.json")}
    modes = defaultdict(list)
    for mode in read_json("display-modes.json"):
        modes[mode["entity"]].append(mode)
    observations = read_json("display-observations.json")["systems"]
    unknown = (observations.keys() | modes.keys()) - entities.keys()
    if unknown:
        raise ValueError(f"Unrecognized display system IDs: {sorted(unknown)}")
    if devices is None:
        devices = [d for d in read_json("devices.json") if d["role"] == "owned"]
    controls = target_controls(devices)
    devices = [dict(d, ds_stylus=ds_stylus(d, controls[d["id"]])) for d in devices]
    baseline = read_json("imports/baseline.json")
    aliases = system_folder_aliases(read_json("devices.json"), baseline)
    launcher_profiles = read_json("imports/mapping-routes.json")
    search_names = system_search_names()
    systems = []
    for key, entity in entities.items():
        if entity["kind"] in REFERENCE_KINDS:
            continue
        row = observations.get(key, {})
        available = row.get("lcd_layouts") or modes[key]
        evidence = entity["evidence"] + row.get("evidence", [])
        for mode in available:
            evidence += mode.get("evidence", [])
        if "sample" in row:
            evidence.append("mame-display-0289")
        note = row.get("note", "")
        if not note and not available and not row.get("sample"):
            if entity["kind"] in ("engine", "interpreter", "runtime"):
                note = "The game, software configuration or host determines its display size."
            elif entity["kind"] == "dedicated_family":
                note = "Select a specific hardware model to identify its display."
        system = dict(
            id=key,
            name=entity["name"],
            canonical_name=entity["name"],
            maker=entity.get("maker"),
            name_aliases=sorted(search_names[key]),
            kind=entity["kind"],
            folder_aliases=sorted(aliases[key]),
            screens=entity.get("required_physical_screens"),
            screen_requirement=screen_requirement(entity),
            tv_output_panel=row.get("tv_output_panel"),
            per_title=entity.get("screen_rule") == "per-title",
            mode=available[0] if available else None,
            screen_count_is_policy=entity.get("screen_rule") == "collection-policy",
            frame_dar=row.get("frame_dar"),
            frame_label=row.get("frame_label"),
            screen_pixels=row.get("screen_pixels"),
            display_note=note,
            raster_example=observation_text(row),
            driver_url=(
                "https://github.com/mamedev/mame/blob/mame0289/src/mame/" + row["sample"]["driver"]
                if row.get("sample")
                else None
            ),
            evidence=list(dict.fromkeys(evidence)),
        )
        if entity.get("presentation_of"):
            system["arcade_launchers"] = arcade_launchers(
                launcher_profiles[entity["presentation_of"]], entity["presentation_of"]
            )
        elif key in {"nintendo.game-and-watch", "nintendo.virtual-boy"}:
            system["launchers"] = {
                profile: list(
                    dict.fromkeys(label for folder in folders.values() for label in folder["listed"])
                )
                for profile, folders in launcher_profiles[key].items()
            }
        system["results"] = device_results(system, system["mode"], devices)
        system["alternate_modes"] = [
            dict(mode=m, results=device_results(system, m, devices)) for m in available[1:]
        ]
        systems.append(system)
    refs = {s["id"]: s for s in read_json("references.json") + read_json("sources.lock.json")}
    refs.update(device_sources or {})
    evidence = {e.split("#")[0] for row in systems + devices for e in row["evidence"]}
    routes = read_json("compatibility.json") + crt_route_observations(baseline)
    evidence.update(r["frontend_profile"] for r in routes)
    for s in systems:
        evidence.update(s.get("arcade_launchers", {}))
        evidence.update(s.get("launchers", {}))
    included = {s["id"] for s in systems}
    assignments = [a for r in mapping_review()["records"] if r["entity"] in included for a in r["proposals"]]
    return dict(
        devices=devices,
        systems=systems,
        routes=routes,
        assignments=assignments,
        sources={i: refs[i] for i in sorted(evidence)},
    )


def pixels(size):
    return " × ".join(str(v) for v in size) + " px"


def comparison_row(device, result, names, requirement):
    panel = device["panel_px"]
    measurements = []
    for label, view in result["views"].items():
        active = pixels(view["active"])
        frame = f" · {pixels(view['frame'])} CRT frame" if view.get("frame") else ""
        scale = f" ({view['scale']}×)" if "scale" in view else ""
        if view.get("output_setting"):
            scale += " · " + escape(view["output_setting"])
        if "pixel_block" in view:
            scale = " (" + " × ".join(map(str, view["pixel_block"])) + " px per source pixel)"
        extent = "frame" if view.get("frame_only") or view.get("basis") == "output" else "active"
        measurements.append(f"<strong>{escape(label)}{scale}</strong> · {active} {extent}{frame}")
    if "screen_fits" in result:
        lines = []
        for side in result["screen_fits"] if result.get("lcd") else ("upper", "lower"):
            fit = result["screen_fits"].get(side)
            if not fit:
                lines.append(side.title() + " panel dimensions unknown")
                continue
            if fit.get("source_dar"):
                shape = ":".join(map(str, fit["source_dar"]))
                lines.append(f"{side.title()} · {shape} LCD · {pixels(fit['aspect'])} aspect fit")
                continue
            integral = f"{fit['scale']}× · {pixels(fit['integer'])}" if fit["scale"] else "no integer fit"
            if fit.get("output_dar"):
                dar = ":".join(map(str, fit["output_dar"]))
                lines.append(
                    f"{side.title()} TV · {dar} output · {pixels(fit['aspect'])} aspect fit · {integral} · game raster varies"
                )
                continue
            label = (
                "GamePad (lower)"
                if result["screen_fits"].get("upper", {}).get("output_dar")
                else side.title()
            )
            lines.append(
                f"{label} · {pixels(fit['source'])} source · {pixels(fit['aspect'])} aspect fit · {integral}"
            )
        miniature, outcome = "", "<br>".join(lines)
        if result.get("lcd"):
            outcome += "<br>Integer scaling undefined for segmented LCDs"
    elif measurements:
        view = next(iter(result["views"].values()))
        w, h = view["active"]
        miniature = (
            f'<span class="report-panel" aria-hidden="true" '
            f'style="aspect-ratio:{panel[0]}/{panel[1]}">'
            f'<i style="width:{100 * w / panel[0]:.3f}%;height:{100 * h / panel[1]:.3f}%"></i></span>'
        )
        outcome = "<br>".join(measurements)
        if "Aspect fit" in result["views"] and "Integer scale" not in result["views"]:
            outcome += (
                "<br>Integer scaling undefined for segmented LCDs"
                if result.get("lcd")
                else "<br>No exact integer fit"
            )
        peers = result.get("same_geometry_as")
        if peers:
            outcome += "<br>Same pixel geometry as " + ", ".join(escape(names[key]) for key in peers)
    elif result.get("reason"):
        miniature = ""
        outcome = ("Excluded · " if result["gate"] == "excluded" else "") + escape(result["reason"])
    else:
        miniature = ""
        outcome = {
            "excluded": "Excluded · too few physical screens",
            "pass": "Screen count passes · display geometry unaudited",
        }.get(
            result["gate"],
            (requirement if device["physical_screens"] is not None else "Handheld screen count unverified")
            + " · display geometry unaudited",
        )
    panel_label = pixels(panel) if panel else "Unknown"
    if device.get("panels"):
        panel_label = "<br>".join(
            side.title() + " · " + (pixels(p["px"]) if p.get("px") else "Unknown")
            for side, p in device["panels"].items()
        )
    return (
        f'<tr><th scope="row">{escape(device["name"])}</th>'
        f"<td>{miniature}{panel_label}</td><td>{outcome}</td></tr>"
    )


def comparison_report(data):
    systems, devices = data["systems"], data["devices"]
    names = {d["id"]: d["name"] for d in devices}
    links = " · ".join(f'<a href="#system-{escape(s["id"])}">{escape(s["name"])}</a>' for s in systems)
    parts = [
        '<div id="comparison-report"><div class="page-head"><div><h1>Display explorer</h1>',
        f"<p>{len(systems)} systems · {len(devices)} handhelds</p>",
        '<a href="#comparison-sources">Evidence</a></div></div>',
        f'<p class="report-index">{links}</p>',
    ]
    for s in systems:
        mode = s["mode"]
        if mode and "raster_px" not in mode:
            description = escape(mode["mode"])
        elif mode:
            description = f"{escape(mode['mode'])} · {pixels(mode['raster_px'])} {escape(mode.get('raster_kind', 'source raster'))}"
            if mode.get("reference_height_lines"):
                description += " · " + ":".join(map(str, mode["display_dar"])) + " CRT reference frame"
        else:
            description = ""
        description = " · ".join(filter(None, (description, escape(s["screen_requirement"]))))
        if s["frame_dar"] and not mode:
            label = escape(s["frame_label"] or "Monitor reference")
            description += " · " + label + " " + ":".join(map(str, s["frame_dar"]))
        if s["raster_example"]:
            description += f' · <a href="{escape(s["driver_url"])}">MAME driver example</a> · ' + escape(
                s["raster_example"]
            )
        if s["display_note"] or (mode and mode.get("note")):
            description += " · " + escape((mode or {}).get("note") or s["display_note"])
        if mode and mode.get("basis") == "output":
            description += (
                " · Output-frame fit. Game rendering resolution and baked-in borders depend on the title."
            )
        parts.extend(
            [
                f'<section class="report-section" id="system-{escape(s["id"])}">',
                f"<h2>{escape(s['name'])}</h2><p>{description}</p>",
                '<table><thead><tr><th scope="col">Handheld</th><th scope="col">Panel</th>'
                '<th scope="col">Display result</th></tr></thead><tbody>',
            ]
        )
        parts.extend(
            comparison_row(d, s["results"][d["id"]], names, s["screen_requirement"]) for d in devices
        )
        parts.append("</tbody></table>")
        for alt in s["alternate_modes"]:
            m = alt["mode"]
            parts.append(
                f"<details><summary>{escape(m['mode'])}</summary><p>{escape(m.get('note', ''))}</p>"
                "<table><thead><tr><th>Handheld</th><th>Panel</th><th>Display result</th></tr></thead><tbody>"
            )
            parts.extend(
                comparison_row(d, alt["results"][d["id"]], names, s["screen_requirement"]) for d in devices
            )
            parts.append("</tbody></table></details>")
        parts.append("</section>")
    parts.append(
        '<section id="comparison-sources" class="report-section"><h2>Evidence</h2>'
        "<p>ES-DE profiles record launcher configuration. Gameplay performance on these devices is untested.</p><ul>"
    )
    for key, source in data["sources"].items():
        label = escape(source.get("description") or source.get("path") or key)
        url = source.get("url") or ""
        if url.startswith(("https://", "http://")):
            label = f'<a href="{escape(url)}">{label}</a>'
        parts.append(f"<li>{label}</li>")
    parts.append("</ul></section></div>")
    return "\n".join(parts)


def panel_diagonals(model):
    """Parse only explicit catalog sizes, in upper/lower order for paired panels."""
    size = " ".join((model.get("size") or "").split())
    number = r"(\d+(?:\.\d+)?)"
    if model["physical_screens"] == 1:
        match = re.fullmatch(number, size)
        if not match:
            return None
        values = [float(match[1])]
    elif model["physical_screens"] == 2:
        repeated = re.fullmatch(number + r"\s*x2", size)
        pair = re.fullmatch(number + r",\s*" + number, size) or re.fullmatch(
            "Main: " + number + " Secondary: " + number, size
        )
        if repeated:
            values = [float(repeated[1])] * 2
        elif pair:
            values = list(map(float, pair.groups()))
        else:
            return None
    else:
        return None
    return values if min(values) > 0 else None


def render(*, include_overview=False, mapping_rows=None):
    template = page_template("explorer.html", standalone=not include_overview)
    template = template.replace(
        "<!-- SYSTEM_RESEARCH -->",
        '<a id="system-research" href="review.html">View system research</a>' if include_overview else "",
    )
    snapshot = build_data(*starter_profiles()) if include_overview else build_data()
    snapshot["editable_collection"] = include_overview
    snapshot["panel_inches"] = {
        model["id"]: sizes
        for model in read_json("handheld-models.json")["models"]
        if (sizes := panel_diagonals(model))
    }
    if include_overview:
        from ._shared.criteria import criteria_data

        snapshot["mapping_rows"] = (
            mapping_rows if mapping_rows is not None else criteria_data(mapping_review(), snapshot["devices"])
        )
    data = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return (
        template.replace("<!-- COMPARISON_REPORT -->", comparison_report(snapshot))
        .replace("/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8"))
        .replace(
            "/* EXPLORER_JS */",
            system_selection_script()
            + "\n"
            + "\n".join(
                (WEB / file).read_text(encoding="utf-8")
                for file in (
                    "collection.js",
                    "placement-ranking.js",
                    "screen-balance.js",
                    "explorer.js",
                )
            ),
        )
        .replace("EXPLORER_DATA", data)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write a standalone HTML file; default is stdout")
    output = parser.parse_args().output
    if output:
        output.write_text(render(), encoding="utf-8")
    else:
        print(render())
