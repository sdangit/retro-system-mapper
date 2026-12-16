"""Prepare comparable display modes, controls and performance tie-breaks."""

from collections import defaultdict
from fractions import Fraction
from math import prod

from tools.mapping import REFERENCE_KINDS

from .catalog import read_json
from .controllers import controller_fit, layout_profiles, target_controls
from .display_geometry import (
    LCD_PANELS,
    aspect_coverage,
    aspect_fit,
    fallback_layouts,
    geometry,
    lcd_layout_result,
    paired_displays,
)
from .performance import generation_estimate, model_performance
from .policy import display_gate, in_placement_scope


def ratio(size):
    value = Fraction(*size)
    return f"{value.numerator}:{value.denominator}"


def measure(label, shape, panel, aspect, integer=None, scale=None, mode=None):
    return dict(
        label=label,
        source=ratio(shape),
        target=ratio(panel),
        aspect_coverage=aspect_coverage(shape, panel, mode),
        pixels=prod(aspect),
        scale=scale,
        integer_coverage=100 * prod(integer) / prod(panel) if integer else None,
    )


def display_facts(device, modes, observation):
    if observation.get("lcd_layouts"):
        measures = []
        for mode in modes:
            result = lcd_layout_result(mode, device)
            sides = LCD_PANELS[mode["layout"]]
            if result["gate"] != "pass":
                measures.extend([dict(issue=result["reason"])] * len(sides))
            elif len(sides) == 1:
                measures.append(
                    measure(
                        mode["mode"],
                        mode["display_dar"],
                        device["panel_px"],
                        result["views"]["Aspect fit"]["active"],
                    )
                )
            else:
                measures.extend(
                    measure(side.title(), mode["display_dar"], fit["panel"], fit["aspect"])
                    for side, fit in result["screen_fits"].items()
                )
        return measures
    if observation.get("screen_pixels"):
        return [
            measure(label, shape, fit["panel"], fit["aspect"], fit["integer"], fit["scale"])
            for label, shape, fit in paired_displays(observation, device, modes)
        ]

    panel = device.get("panel_px")
    if not panel:
        return []
    measures = []
    for mode in modes:
        views = geometry(mode, panel)
        aspect = views.get("Reference fit") or views.get("Output frame") or views["Aspect fit"]
        whole = views.get("Whole scanlines") or views.get("Integer scale") or {}
        fact = measure(
            mode["mode"],
            mode["display_dar"],
            panel,
            aspect["active"],
            whole.get("active"),
            whole.get("scale", None if aspect.get("frame_only") else 0),
            mode,
        )
        if "Whole scanlines" in views:
            fact["whole_lines"] = True
        if "output_setting" in whole:
            fact["output_setting"] = whole["output_setting"]
        measures.append(fact)
    if not modes and observation.get("frame_dar"):
        shape = observation["frame_dar"]
        measures.append(
            measure(
                observation.get("frame_label", "Monitor reference"), shape, panel, aspect_fit(shape, panel)
            )
        )
    return measures


def fallback_measure(result):
    views = result["views"]
    aspect = next(v for v in views.values() if v.get("scale") is None)
    whole = views.get("Whole scanlines") or views.get("Integer scale") or {}
    panel = result["panel"]
    fact = dict(
        source=ratio(result["shape"]),
        target=ratio(panel),
        aspect_coverage=result["aspect_coverage"],
        pixels=aspect.get("pixels", prod(aspect["active"])),
        scale=whole.get("scale"),
        integer_coverage=None,
    )
    if whole:
        fact["integer_coverage"] = 100 * whole.get("pixels", prod(whole["active"])) / prod(panel)
        if "output_setting" in whole:
            fact["output_setting"] = whole["output_setting"]
        if "Whole scanlines" in views:
            fact["whole_lines"] = True
    elif not result["lcd"] and not aspect.get("frame_only"):
        fact["scale"] = 0
    if aspect.get("parts") and not result["lcd"]:
        fact["aspect_parts"] = [prod(part) for part in aspect["parts"]]
        if whole:
            fact["integer_parts"] = [prod(part) for part in whole["parts"]]
    if whole.get("scales"):
        fact["scales"] = whole["scales"]
        fact["equal_aspect_scale"] = aspect["equal_scale"]
    return fact


def fallback_measures(entity, device, modes, observation):
    options = {}
    for i, mode in enumerate(modes or [None]):
        alternatives = fallback_layouts(
            entity.get("required_physical_screens"),
            observation.get("screen_pixels"),
            observation.get("frame_dar"),
            mode,
            device,
        )
        for name, result in alternatives.items():
            fact = fallback_measure(result)
            if "emphases" in result:
                fact["emphases"] = {side: fallback_measure(r) for side, r in result["emphases"].items()}
            options.setdefault(i, {})[name] = fact
    return options


def hardware_limit(entity, device, *, check_count=True):
    if (
        check_count
        and display_gate(entity.get("required_physical_screens"), device.get("physical_screens"))
        == "excluded"
    ):
        return "Too few independent physical screens."
    if entity.get("input_requirement") == "typed_commands" and not device.get("controls", {}).get(
        "text_entry"
    ):
        return "Command entry unverified."
    if entity["id"] == "nintendo.wii-u" and device.get("panels", {}).get("lower", {}).get("touch") is False:
        return "The lower panel lacks touch input."
    return ""


def placement_modes(modes, observation):
    screens = observation.get("screen_pixels", {})
    choices = []
    if observation.get("lcd_layouts"):
        offset = 0
        for mode in modes:
            layout = mode["layout"]
            count = len(LCD_PANELS[layout])
            choices.append(
                dict(
                    name=mode["mode"],
                    label=mode["mode"],
                    layout=layout,
                    shape=ratio(mode["display_dar"]) if count == 1 else "Dual screen",
                    measures=list(range(offset, offset + count)),
                )
            )
            offset += count
        return choices
    for i, mode in enumerate(modes or [{}]):
        shape = mode.get("display_dar", observation.get("frame_dar"))
        indices = [i]
        if observation.get("tv_output_panel"):
            indices = [i, *range(len(modes), len(modes) + len(screens))]
        elif screens:
            indices = list(range(len(screens)))
        name = mode.get("mode", "")
        label = ""
        if len(modes) > 1 or mode.get("entity", "").startswith(("arcade.mame-", "arcade.fbneo-")):
            label = name
            if name.startswith(("Landscape LCD", "Portrait LCD")):
                label = name.split()[0]
        picture_shape = ratio(shape) if shape else ""
        choices.append(
            dict(name=name, label=label, shape="Dual screen" if screens else picture_shape, measures=indices)
        )
    return choices


def criteria_data(report, devices=None, performance=None):
    if devices is None:
        devices = [d for d in read_json("devices.json") if d["role"] == "owned"]
    layouts = layout_profiles()
    controls = target_controls(devices)
    devices = [dict(d, controls=controls[d["id"]]) for d in devices]
    entities = {e["id"]: e for e in read_json("catalog.json")}
    observations = read_json("display-observations.json")["systems"]
    if performance is None:
        performance = model_performance({d["id"] for d in devices})
    demand = read_json("system-demand.json")["systems"]
    history = read_json("system-history.json")["systems"]
    modes = defaultdict(list)
    for mode in read_json("display-modes.json"):
        modes[mode["entity"]].append(mode)
    rows = {}
    for row in report["records"]:
        if row["kind"] in REFERENCE_KINDS:
            continue
        key = row["entity"]
        entity, obs = entities[key], observations.get(key, {})
        layout, historical = layouts[key], history.get(key, {})
        available = obs.get("lcd_layouts") or modes[key]
        choices = placement_modes(available, obs)
        data = {}
        for d in devices:
            alternatives = fallback_measures(entity, d, available, obs)
            outside = not obs.get("lcd_layouts") and not in_placement_scope(
                d, entity.get("required_physical_screens")
            )
            if outside and not alternatives:
                continue
            model = performance["devices"].get(d["id"], {})
            score = model.get("systems", {}).get(key, {}).get("catalog_score")
            proxy = generation_estimate(
                entity["kind"], historical.get("generation"), demand[key]["tier"], model
            )
            inputs = controls[d["id"]]
            if key in ("nintendo.ds", "nintendo.dsi", "nintendo.3ds") and d.get("panels"):
                inputs = {**inputs, "touch": d["panels"].get("lower", {}).get("touch")}
            data[d["id"]] = dict(
                limit=hardware_limit(entity, d),
                display=display_facts(d, available, obs),
                controller=controller_fit(layout, inputs),
                catalog_score=score,
                proxy=proxy,
                catalog_upcoming=model.get("catalog_upcoming", False),
            )
            if alternatives:
                fact = data[d["id"]]
                fact["fallbacks"] = alternatives
                fact["fallback_limit"] = hardware_limit(entity, d, check_count=False)
                if outside:
                    fact.update(fallback_only=True, display=[], limit="Reserved for two-screen originals.")
        rows[key] = dict(
            name=row["name"],
            devices=data,
            display_modes=choices,
            shapes=list(dict.fromkeys(m["shape"] or "Unknown / title-specific" for m in choices)),
            history=historical,
            kind=row["kind"],
            controller_source=layout["source"],
            binding_source=layout.get("binding_source"),
            controller_per_title="per_title" in layout,
            per_title_layout=entity.get("screen_rule") == "per-title" and not obs.get("lcd_layouts"),
        )
    return rows
