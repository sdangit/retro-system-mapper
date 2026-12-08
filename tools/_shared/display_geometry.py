"""Shared pixel geometry for the display explorer and placement defaults."""
from fractions import Fraction

from .policy import display_gate
from .presentation import crt_view


def integer_geometry(active_px, par, panel_px):
    """Largest exact, aspect-correct pixel blocks on a square-pixel panel."""
    width, height = active_px
    panel_width, panel_height = panel_px
    aspect = Fraction(*par)
    block_width = width * aspect.numerator
    block_height = height * aspect.denominator
    scale = min(panel_width // block_width, panel_height // block_height)
    return scale, scale * block_width, scale * block_height


def aspect_fit(aspect, panel):
    w, h = aspect
    height = min(Fraction(panel[1]), Fraction(panel[0] * h, w))
    return [round(height * w / h), round(height)]


def geometry(mode, panel):
    if not mode or not panel:
        return {}
    if mode.get("mode_type") == "output_frame":
        return {"Output frame": dict(active=aspect_fit(mode["display_dar"], panel), frame_only=True)}
    if "reference_height_lines" in mode:
        view = crt_view(mode, panel)
        k = view["integer_height"]
        height = mode["reference_height_lines"] * k
        frame = [round(height * Fraction(*mode["display_dar"])), height]
        views = {"Reference fit": dict(active=view["active"], frame=view["frame"])}
        if k:
            views["Whole scanlines"] = dict(active=view["integer_active"], frame=frame, scale=k)
        return views
    k, w, h = integer_geometry(mode["active_px"], mode["par"], panel)
    views = {}
    if k:
        views["Integer scale"] = dict(active=[w, h], scale=k)
        if mode["par"] != [1, 1]:
            views["Integer scale"]["pixel_block"] = [n * k for n in mode["par"]]
    views["Aspect fit"] = dict(active=aspect_fit(mode["active_dar"], panel))
    return views


def paired_fit(source, device, output_panel=None, output_dar=None):
    """Map each original display to its physical target. A TV output has only a frame aspect."""
    fits = {}
    for side, native in source.items():
        panel = device.get("panels", {}).get(side, {}).get("px")
        if panel:
            k, w, h = integer_geometry(native, [1, 1], panel)
            fits[side] = dict(source=native, panel=panel, aspect=aspect_fit(native, panel),
                              integer=[w, h] if k else None, scale=k)
    if output_panel and output_dar:
        panel = device.get("panels", {}).get(output_panel, {}).get("px")
        if panel:
            fits[output_panel] = dict(panel=panel, source=None, output_dar=output_dar,
                                      aspect=aspect_fit(output_dar, panel), integer=None, scale=None)
    return fits


def coverage(size, panel):
    return round(100 * size[0] * size[1] / (panel[0] * panel[1]), 1)


def paired_measures(observation, device, output_shapes):
    """Return comparable percentages only when both target panels have known geometry."""
    source = observation["screen_pixels"]
    tv_side = observation.get("tv_output_panel")
    measures = []
    if tv_side:
        if not output_shapes:
            return []
        for dar in output_shapes:
            tv = paired_fit({}, device, tv_side, dar).get(tv_side)
            if not tv:
                return []
            label = f"TV output {dar[0]}:{dar[1]}"
            measures.append([label, coverage(tv["aspect"], tv["panel"]), None])
    fits = paired_fit(source, device)
    if fits.keys() != source.keys():
        return []
    for side, fit in fits.items():
        label = "GamePad panel" if tv_side else side.title()
        measures.append([label, coverage(fit["aspect"], fit["panel"]),
                         coverage(fit["integer"] or [0, 0], fit["panel"])])
    return measures


def device_results(system, mode, devices):
    results = {}
    for d in devices:
        gate = display_gate(system["screens"], d["physical_screens"], per_title=system["per_title"])
        views = {}
        if gate != "excluded" and d["panel_px"] and not system.get("screen_pixels"):
            if mode and (gate == "pass" or mode.get("mode_type") == "output_frame"):
                views = geometry(mode, d["panel_px"])
            elif system["frame_dar"]:
                views["Monitor fit"] = dict(active=aspect_fit(system["frame_dar"], d["panel_px"]), frame_only=True)
        if mode and mode.get("basis") == "output":
            for view in views.values():
                view["basis"] = "output"
        results[d["id"]] = dict(gate=gate, views=views)
        if system.get("screen_pixels") and gate == "pass":
            results[d["id"]]["screen_fits"] = paired_fit(system["screen_pixels"], d, system.get("tv_output_panel"), (mode or {}).get("display_dar"))
    for d in devices:
        result = results[d["id"]]
        if result["views"]:
            result["same_geometry_as"] = [other["id"] for other in devices if other["id"] != d["id"]
                                          and other["panel_px"] == d["panel_px"]
                                          and results[other["id"]]["views"] == result["views"]]
    return results
