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


def paired_fit(source, device):
    """Each native LCD maps to its corresponding physical panel in the standard 2D layout."""
    fits = {}
    for side, native in source.items():
        panel = device.get("panels", {}).get(side, {}).get("px")
        if panel:
            k, w, h = integer_geometry(native, [1, 1], panel)
            fits[side] = dict(source=native, panel=panel, aspect=aspect_fit(native, panel),
                              integer=[w, h] if k else None, scale=k)
    return fits


def device_results(system, mode, devices):
    results = {}
    for d in devices:
        gate = display_gate(system["screens"], d["physical_screens"], per_title=system["per_title"])
        views = {}
        if gate != "excluded" and d["panel_px"] and not system.get("screen_pixels"):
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
        if system.get("screen_pixels") and gate == "pass":
            results[d["id"]]["screen_fits"] = paired_fit(system["screen_pixels"], d)
    for d in devices:
        result = results[d["id"]]
        if result["views"]:
            result["same_geometry_as"] = [other["id"] for other in devices if other["id"] != d["id"]
                                          and other["panel_px"] == d["panel_px"]
                                          and results[other["id"]]["views"] == result["views"]]
    return results
