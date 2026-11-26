"""Original display geometry and arcade control comparisons from committed metadata."""
from fractions import Fraction

from .catalog import read_json
from .policy import display_gate


def crt_view(mode, panel):
    """Fit the reference CRT aperture, then place its active picture at the same scale."""
    width, height = panel
    aspect = Fraction(*mode["display_dar"])
    frame_h = min(Fraction(height), width / aspect)
    scale = frame_h / mode["reference_height_lines"]
    active_w, active_h = mode["active_px"]
    par = Fraction(*mode["par"])
    return {
        "frame": (round(frame_h * aspect), round(frame_h)),
        "active": (round(active_w * par * scale), round(active_h * scale)),
        "integer_height": int(scale),
        "integer_active": (round(active_w * par * int(scale)), active_h * int(scale)),
    }


def dimensions(pair):
    return " × ".join(map(str, pair))


def compare_crt(entity, mode, devices):
    lines = [f"## {entity['name']} · {mode['mode']}", "",
             f"Active raster {dimensions(mode['active_px'])}, pixel aspect {mode['par'][0]}:{mode['par'][1]}, "
             f"active image {mode['active_dar'][0]}:{mode['active_dar'][1]}.",
             f"The 4:3 reference frame uses {mode['reference_height_lines']} scanlines before TV-specific overscan.",
             "", "| Handheld | Reference frame | Corrected active image | Whole scanline fit · active image |",
             "| --- | --- | --- | --- |"]
    for d in devices:
        gate = display_gate(entity.get("required_physical_screens"), d["physical_screens"])
        if gate != "pass" or not d["panel_px"]:
            lines.append(f"| {d['name']} | {gate if gate != 'pass' else 'Unknown panel'} | — | — |")
            continue
        fit = crt_view(mode, d["panel_px"])
        integer = f"{fit['integer_height']}× · {dimensions(fit['integer_active'])}" if fit['integer_height'] else "No integer fit"
        lines.append(f"| {d['name']} | {dimensions(fit['frame'])} | {dimensions(fit['active'])} | {integer} |")
    lines.extend(["", "Image dimensions are rounded to panel pixels. The reference frame includes border.",
                  "An on-device test is needed for actual overscan, controls and gameplay."])
    return "\n".join(lines)


def compare_arcade(key, devices, machines):
    game = next(m for m in machines if m["key"] == key)
    displays = game["displays"]
    controls = game["controls"]
    buttons = max((int(c.get("buttons", 0)) for c in controls), default=0)
    desc = sorted({f"{c['ways']}-way {c['type']}" if c.get("ways") else c["type"] for c in controls})
    monitors = [f"{s['width']} × {s['height']} raster, {s['rotate']}° rotation" for s in displays]
    lines = [f"## {game['title']}", "", f"MAME machine `{key}` · " + " / ".join(monitors) + ".",
             f"Controls per player include {', '.join(desc)}" + (f" and {buttons} action buttons." if buttons else "."),
             "", "| Handheld | Screen gate | Controls to verify |", "| --- | --- | --- |"]
    for d in devices:
        gate = display_gate(len(displays) or None, d["physical_screens"])
        note = "—"
        if gate == "pass":
            face = d["controls"].get("face_buttons")
            if buttons and face is not None:
                note = (f"{face} face buttons for {buttons} actions. Verify layout."
                        if face >= buttons else f"{face} face buttons for {buttons} actions. Test shoulder remapping.")
            elif buttons:
                note = f"Verify {buttons} usable action buttons."
            else:
                note = "Verify directional restriction and diagonal handling."
        lines.append(f"| {d['name']} | {gate.capitalize()} ({d['physical_screens']} available, {len(displays)} required) | {note} |")
    lines.extend(["", "Monitor DAR and on-device performance are unaudited. Button counts describe original controls."])
    return "\n".join(lines)
