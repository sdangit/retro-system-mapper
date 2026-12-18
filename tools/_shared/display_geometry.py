"""Shared pixel geometry for the display explorer and placement defaults."""

from fractions import Fraction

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


def aspect_coverage(shape, panel, mode=None):
    """Continuous active-picture area as a percentage of the target panel."""
    picture = Fraction(*shape)
    active_fraction = 1
    if mode and "reference_height_lines" in mode:
        # The CRT reference aperture fits the panel. Only its active raster counts.
        w, h = mode["active_px"]
        aperture_area = picture * mode["reference_height_lines"] ** 2
        active_fraction = w * h * Fraction(*mode["par"]) / aperture_area
    elif mode and mode.get("active_dar"):
        picture = Fraction(*mode["active_dar"])
    target = Fraction(*panel)
    return float(100 * active_fraction * min(picture, target) / max(picture, target))


def _base_geometry(mode, panel):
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


def geometry(mode, panel):
    views = _base_geometry(mode, panel)
    if not panel or not mode or "Whole scanlines" in views or "Integer scale" in views:
        return views
    # Only documented smaller frontend outputs qualify. Keep the default for aspect fit.
    for option in mode.get("lower_outputs", []):
        w, h = option["px"]
        par = Fraction(*mode["display_dar"]) / Fraction(w, h)
        output = dict(
            mode, active_px=[w, h], active_dar=mode["display_dar"], par=[par.numerator, par.denominator]
        )
        if "reference_height_lines" in mode:
            output["reference_height_lines"] = h
        alternate = _base_geometry(output, panel)
        for name in ("Whole scanlines", "Integer scale"):
            if name in alternate:
                views[name] = dict(alternate[name], output_setting=option["setting"], output_px=[w, h])
                return views
    return views


def paired_fit(source, device, output_panel=None, output_mode=None):
    """Map each original display and the selected TV framebuffer to its physical target."""
    fits = {}
    for side, native in source.items():
        panel = device.get("panels", {}).get(side, {}).get("px")
        if panel:
            k, w, h = integer_geometry(native, [1, 1], panel)
            fits[side] = dict(
                source=native,
                panel=panel,
                aspect=aspect_fit(native, panel),
                integer=[w, h] if k else None,
                scale=k,
            )
    if output_panel and output_mode:
        panel = device.get("panels", {}).get(output_panel, {}).get("px")
        if panel:
            dar = output_mode["display_dar"]
            views = geometry(output_mode, panel)
            whole = views.get("Integer scale") or views.get("Whole scanlines") or {}
            source_px = output_mode.get("active_px")
            fits[output_panel] = dict(
                panel=panel,
                source=source_px,
                output_dar=dar,
                aspect=aspect_fit(dar, panel),
                integer=whole.get("active"),
                scale=whole.get("scale", 0 if source_px else None),
            )
    return fits


def coverage(size, panel):
    return round(100 * size[0] * size[1] / (panel[0] * panel[1]), 1)


def paired_displays(observation, device, modes):
    """Collect one TV fit per source mode, then the fixed physical screens."""
    source = observation["screen_pixels"]
    tv_side = observation.get("tv_output_panel")
    measures = []
    if tv_side:
        if not modes:
            return []
        for mode in modes:
            fit = paired_fit({}, device, tv_side, mode).get(tv_side)
            if not fit:
                return []
            label = mode["mode"].removesuffix(" + GamePad")
            if fit["source"]:
                w, h = fit["source"]
                label += f" · upper framebuffer {w} × {h}"
            measures.append((label, mode["display_dar"], fit))
    fits = paired_fit(source, device)
    if fits.keys() != source.keys():
        return []
    for side, fit in fits.items():
        label = "GamePad panel" if tv_side else side.title()
        measures.append((label, fit["source"], fit))
    return measures


LCD_PANELS = {"single": ("single",), "stacked": ("upper", "lower"), "side_by_side": ("left", "right")}


def lcd_layout_result(mode, device):
    """Fit a representative segmented LCD to each corresponding physical panel."""
    layout, shape = mode["layout"], mode["display_dar"]
    sides = LCD_PANELS[layout]
    required = len(sides)
    requirement = {
        "single": "Requires one physical screen.",
        "stacked": "Requires two stacked physical screens.",
        "side_by_side": "Requires two side-by-side physical screens.",
    }[layout]
    count = device.get("physical_screens")
    if count is None:
        return dict(gate="unknown", reason="Target screen count unverified.", views={})
    if count != required:
        return dict(gate="excluded", reason=requirement, views={})
    if required == 1:
        panel = device.get("panel_px")
        if panel:
            return dict(
                gate="pass",
                lcd=True,
                aspect_coverage=aspect_coverage(shape, panel),
                views={"Aspect fit": dict(active=aspect_fit(shape, panel))},
            )
    else:
        arrangement = device.get("panel_arrangement")
        if arrangement != layout:
            reason = requirement if arrangement else requirement + " Target panel arrangement unverified."
            return dict(gate="excluded" if arrangement else "unknown", reason=reason, views={})
        fits = {}
        for side in sides:
            panel = device.get("panels", {}).get(side, {}).get("px")
            if panel:
                fits[side] = dict(
                    source_dar=shape, panel=panel, aspect=aspect_fit(shape, panel), integer=None, scale=None
                )
        if len(fits) == required:
            return dict(gate="pass", lcd=True, views={}, screen_fits=fits)
    return dict(gate="unknown", reason="Target panel dimensions unverified.", views={})


def composition_bounds(parts, axis):
    bounds = [max(dim) for dim in zip(*parts)]
    bounds[axis] = sum(part[axis] for part in parts)
    return bounds


def composition_view(pictures, scales, axis, first=0):
    exact = [[n * scale for n in size] for size, scale in zip(pictures, scales)]
    bounds = composition_bounds(exact, axis)
    active = [round(n) for n in bounds]
    parts = [[round(n) for n in size] for size in exact]
    parts[1 - first][axis] = active[axis] - parts[first][axis]
    return dict(active=active, parts=parts, pixels=sum(w * h for w, h in parts))


def composed_layout(pictures, panel, layout, segmented):
    """Fit both pictures at the same scale and count their occupied area."""
    axis = 1 if layout == "stacked" else 0
    bounds = composition_bounds(pictures, axis)
    scale = min(Fraction(n, b) for n, b in zip(panel, bounds))
    area = sum(w * h for w, h in pictures)
    views = {"Aspect fit": composition_view(pictures, [scale, scale], axis)}
    if not segmented and int(scale):
        views["Integer scale"] = dict(composition_view(pictures, [int(scale)] * 2, axis), scale=int(scale))
    return dict(
        panel=panel,
        shape=bounds,
        views=views,
        lcd=segmented,
        aspect_coverage=float(100 * area * scale**2 / (panel[0] * panel[1])),
    )


def maximized_layout(pictures, panel, layout, first):
    """Reserve the other screen at 1×, maximize the favored one, then fill the remainder."""
    axis = 1 if layout == "stacked" else 0
    cross = 1 - axis

    def max_scale(index, occupied):
        return min(
            Fraction(panel[cross], pictures[index][cross]),
            Fraction(panel[axis] - occupied, pictures[index][axis]),
        )

    other = 1 - first
    maximum = max_scale(first, pictures[other][axis])
    if maximum < 1 or pictures[other][cross] > panel[cross]:
        return None
    aspect = [maximum, maximum]
    aspect[other] = max_scale(other, pictures[first][axis] * maximum)
    whole = [int(maximum), int(maximum)]
    whole[other] = int(max_scale(other, pictures[first][axis] * whole[first]))

    # The composed aspect ratio is based on the exact rectangles, before pixel rounding.
    bounds = composition_bounds([[n * k for n in size] for size, k in zip(pictures, aspect)], axis)
    shape = bounds[0] / bounds[1]
    area = sum(w * h * k**2 for (w, h), k in zip(pictures, aspect))
    return dict(
        panel=panel,
        shape=[shape.numerator, shape.denominator],
        lcd=False,
        aspect_coverage=float(100 * area / (panel[0] * panel[1])),
        views={
            "Aspect fit": dict(
                composition_view(pictures, aspect, axis, first),
                scales=[float(k) for k in aspect],
                equal_scale=aspect[0] == aspect[1],
            ),
            "Integer scale": dict(
                composition_view(pictures, whole, axis, first), scale=whole[first], scales=whole
            ),
        },
    )


def fallback_layouts(screens, screen_pixels, frame_dar, mode, device):
    """Additional presentations for a known source mode and a known physical display."""
    layout = (mode or {}).get("layout")
    if layout:
        screens = len(LCD_PANELS[layout])
    count = device.get("physical_screens")
    if screens == 2 and count == 1 and device.get("panel_px") and not device.get("panels"):
        if layout:
            pictures = [mode["display_dar"]] * 2
        elif screen_pixels and set(screen_pixels) == {"upper", "lower"}:
            pictures = [screen_pixels[side] for side in ("upper", "lower")]
        else:
            return {}  # A separately required TV and GamePad have no shared source layout.
        order = ("side_by_side", "stacked") if layout == "side_by_side" else ("stacked", "side_by_side")
        options = {name: composed_layout(pictures, device["panel_px"], name, bool(layout)) for name in order}
        if not layout:  # Independent upper/lower rasters. LCD artwork has no pixel grid.
            for name, result in options.items():
                result["emphases"] = {
                    side: variant
                    for first, side in enumerate(("upper", "lower"))
                    if (variant := maximized_layout(pictures, device["panel_px"], name, first)) is not None
                }
        return options
    if screens != 1 or count != 2:
        return {}
    shape = mode["display_dar"] if mode else frame_dar
    if not shape:
        return {}
    options = {}
    for side in LCD_PANELS.get(device.get("panel_arrangement"), ()):
        panel = device.get("panels", {}).get(side, {}).get("px")
        if not panel:
            continue
        if mode and not layout:
            views = geometry(mode, panel)
        else:
            views = {"Aspect fit": dict(active=aspect_fit(shape, panel))}
            if not layout:
                views["Aspect fit"]["frame_only"] = True
        options[side] = dict(
            panel=panel,
            shape=shape,
            views=views,
            lcd=bool(layout),
            aspect_coverage=aspect_coverage(shape, panel, mode),
        )
    return options


def device_results(system, mode, devices):
    results = {}
    for d in devices:
        if mode and "layout" in mode:
            results[d["id"]] = lcd_layout_result(mode, d)
            continue
        gate = display_gate(system["screens"], d["physical_screens"], per_title=system["per_title"])
        views = {}
        result = dict(gate=gate, views=views)
        if gate != "excluded" and d["panel_px"] and not system.get("screen_pixels"):
            if mode and (gate == "pass" or mode.get("mode_type") == "output_frame"):
                views.update(geometry(mode, d["panel_px"]))
                result["aspect_coverage"] = aspect_coverage(
                    mode.get("display_dar") or mode["active_dar"], d["panel_px"], mode
                )
            elif system["frame_dar"]:
                views["Monitor fit"] = dict(
                    active=aspect_fit(system["frame_dar"], d["panel_px"]), frame_only=True
                )
                result["aspect_coverage"] = aspect_coverage(system["frame_dar"], d["panel_px"])
        if mode and mode.get("basis") == "output":
            for view in views.values():
                view["basis"] = "output"
        results[d["id"]] = result
        if system.get("screen_pixels") and gate == "pass":
            results[d["id"]]["screen_fits"] = paired_fit(
                system["screen_pixels"], d, system.get("tv_output_panel"), mode
            )
    for d in devices:
        result = results[d["id"]]
        alternatives = fallback_layouts(
            system["screens"], system.get("screen_pixels"), system.get("frame_dar"), mode, d
        )
        if alternatives:
            result["fallbacks"] = alternatives
        if result["views"]:
            result["same_geometry_as"] = [
                other["id"]
                for other in devices
                if other["id"] != d["id"]
                and other["panel_px"] == d["panel_px"]
                and results[other["id"]]["views"] == result["views"]
            ]
    return results
