"""Original display geometry and arcade control comparisons from committed metadata."""

from .display_geometry import crt_view as crt_view
from .display_geometry import geometry
from .policy import display_gate


def dimensions(pair):
    return " × ".join(map(str, pair))


def compare_crt(entity, mode, devices):
    dar = ":".join(map(str, mode["display_dar"]))
    lines = [
        f"## {entity['name']} · {mode['mode']}",
        "",
        f"Active raster {dimensions(mode['active_px'])}, pixel aspect {mode['par'][0]}:{mode['par'][1]}, "
        f"active image {mode['active_dar'][0]}:{mode['active_dar'][1]}.",
        f"The {dar} reference frame uses {mode['reference_height_lines']} scanlines.",
        "",
        "| Handheld | Reference frame | Corrected active image | Whole scanline fit · active image |",
        "| --- | --- | --- | --- |",
    ]
    for d in devices:
        gate = display_gate(entity.get("required_physical_screens"), d["physical_screens"])
        if gate != "pass" or not d["panel_px"]:
            lines.append(f"| {d['name']} | {gate if gate != 'pass' else 'Unknown panel'} | — | — |")
            continue
        views = geometry(mode, d["panel_px"])
        fit, whole = views["Reference fit"], views.get("Whole scanlines")
        integer = f"{whole['scale']}× · {dimensions(whole['active'])}" if whole else "No integer fit"
        if whole and "output_setting" in whole:
            integer += " · " + whole["output_setting"]
        lines.append(
            f"| {d['name']} | {dimensions(fit['frame'])} | {dimensions(fit['active'])} | {integer} |"
        )
    lines.extend(
        [
            "",
            "Image dimensions are rounded to panel pixels. The reference frame includes border.",
            "An on-device test is needed for actual overscan, controls and gameplay.",
        ]
    )
    return "\n".join(lines)


def compare_arcade(key, devices, machines):
    game = next(m for m in machines if m["key"] == key)
    displays = game["displays"]
    controls = game["controls"]
    buttons = max((int(c.get("buttons", 0)) for c in controls), default=0)
    desc = sorted({f"{c['ways']}-way {c['type']}" if c.get("ways") else c["type"] for c in controls})
    monitors = [f"{s['width']} × {s['height']} raster, {s['rotate']}° rotation" for s in displays]
    lines = [
        f"## {game['title']}",
        "",
        f"MAME machine `{key}` · " + " / ".join(monitors) + ".",
        f"Controls per player include {', '.join(desc)}"
        + (f" and {buttons} action buttons." if buttons else "."),
        "",
        "| Handheld | Screen gate | Controls to verify |",
        "| --- | --- | --- |",
    ]
    for d in devices:
        gate = display_gate(len(displays) or None, d["physical_screens"])
        note = "—"
        if gate == "pass":
            face = d["controls"].get("face_buttons")
            if buttons and face is not None:
                note = (
                    f"{face} face buttons for {buttons} actions. Verify layout."
                    if face >= buttons
                    else f"{face} face buttons for {buttons} actions. Test shoulder remapping."
                )
            elif buttons:
                note = f"Verify {buttons} usable action buttons."
            else:
                note = "Verify directional restriction and diagonal handling."
        lines.append(
            f"| {d['name']} | {gate.capitalize()} ({d['physical_screens']} available, {len(displays)} required) | {note} |"
        )
    lines.extend(
        ["", "Monitor DAR and on-device performance are unaudited. Button counts describe original controls."]
    )
    return "\n".join(lines)
