"""Compare original systems and selected arcade games across the owner's handhelds using committed evidence."""

from argparse import ArgumentParser

from ._shared.catalog import read_json
from ._shared.display_geometry import integer_geometry, paired_fit
from ._shared.policy import display_gate, screen_requirement
from ._shared.presentation import compare_arcade, compare_crt


def integer_fit(active_px, par, panel_px):
    scale, w, h = integer_geometry(active_px, par, panel_px)
    if scale < 1:
        return "No integer fit"
    panel_width, panel_height = panel_px
    factor = f"{scale}×" if par[0] == par[1] else f"{scale * par[0]} × {scale * par[1]} px per source pixel"
    return f"{factor} · {w} × {h} · {w * h / (panel_width * panel_height):.1%}"


def compare(entity_id):
    devices = [d for d in read_json("devices.json") if d["role"] == "owned"]
    if entity_id.startswith("mame:"):
        machines = read_json("imports/baseline.json")["mame-machines"]["machines"]
        return compare_arcade(entity_id.split(":", 1)[1], devices, machines)
    entity = next(row for row in read_json("catalog.json") if row["id"] == entity_id)
    observation = read_json("display-observations.json")["systems"].get(entity_id, {})
    source_screens = observation.get("screen_pixels")
    mode = next((m for m in read_json("display-modes.json") if m["entity"] == entity_id), None)
    if mode and "reference_height_lines" in mode:
        return compare_crt(entity, mode, devices)
    observations = [r for r in read_json("compatibility.json") if r["entity"] == entity_id]
    lines = [
        f"## {entity['name']} on owned handhelds",
        "",
        "| Handheld | Physical screens | Integer fit · image · panel area | Upstream routes |",
        "| --- | --- | --- | --- |",
    ]
    listed = {}
    for d in devices:
        required = entity.get("required_physical_screens")
        count = d["physical_screens"]
        gate = display_gate(required, count)
        fit = "—"
        routes = "—"
        if gate == "excluded":
            screens = f"Excluded ({count} of {required})"
        elif gate == "unknown":
            screens = screen_requirement(entity) if required is None else "Handheld screen count unverified"
        else:
            screens = f"Pass ({count} of {required})"
            if entity.get("screen_rule") == "reference-cabinet":
                screens += " · reference cabinet"
            fit = (
                integer_fit(mode["active_px"], mode["par"], d["panel_px"])
                if mode and mode.get("active_px") and d["panel_px"]
                else "Unknown"
            )
            if source_screens:
                fits = paired_fit(source_screens, d, observation.get("tv_output_panel"), mode)
                rows = []
                for side in ("upper", "lower"):
                    measure = fits.get(side)
                    if measure is None:
                        rows.append(side.title() + " unknown")
                        continue
                    w, h = measure["aspect"]
                    if measure.get("output_dar"):
                        dar = ":".join(map(str, measure["output_dar"]))
                        scale = f"{measure['scale']}× integer" if measure["scale"] else "no integer fit"
                        rows.append(f"TV · {dar} output · {w} × {h} aspect fit · {scale}")
                    else:
                        label = "GamePad" if observation.get("tv_output_panel") else side.title()
                        scale = f"{measure['scale']}× integer" if measure["scale"] else "no integer fit"
                        rows.append(f"{label} · {scale} · {w} × {h} aspect fit")
                fit = "<br>".join(rows)
            # Only this specific upstream profile has been audited for the owned devices.
            if d["frontend"] == "ES-DE" and d["os"] == "Android":
                candidates = [
                    r
                    for r in observations
                    if r["frontend_profile"] == "esde-android"
                    and r["device"] is None
                    and r["frontend_route"] == "listed"
                ]
                listed = {r["launcher_label"]: r["form"] for r in candidates}
                routes = f"Android ES-DE ({len(listed)} listed)" if listed else "Unaudited"
            else:
                routes = f"{d['os']}, unaudited"
        lines.append(f"| {d['name']} | {screens} | {fit} | {routes} |")
    if listed:
        for form, name in [("libretro_core", "RetroArch cores"), ("standalone", "Standalone apps")]:
            labels = [label.removesuffix(" (Standalone)") for label, kind in listed.items() if kind == form]
            lines.extend(["", f"{name} in the pinned Android ES-DE profile: {', '.join(labels)}."])
    if entity_id == "nintendo.game-boy-advance":
        lines.extend(
            [
                "",
                "Integer fit assumes the full panel is available with no overlay or crop.",
                "Installed emulator, button bindings and on-device gameplay are unverified on all six.",
            ]
        )
    return "\n".join(lines)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    systems = {
        "gba": "nintendo.game-boy-advance",
        "ds": "nintendo.ds",
        "dsi": "nintendo.dsi",
        "3ds": "nintendo.3ds",
        "wiiu": "nintendo.wii-u",
        "model3": "sega.model3",
        "nes": "nintendo.nes",
        "snes": "nintendo.snes",
    }
    for machine in read_json("imports/baseline.json")["mame-machines"]["machines"]:
        systems[machine["key"]] = "mame:" + machine["key"]
    parser.add_argument("system", choices=systems)
    system = parser.parse_args().system
    print(compare(systems[system]))
