"""Compare documented original controller inputs with the target's recorded controls."""

from collections import defaultdict

from .catalog import DATA, read_json

LABELS = {
    "dpads": "D-pads",
    "face_buttons": "face buttons",
    "sticks": "sticks",
    "shoulders": "shoulders",
    "triggers": "triggers",
    "analog_triggers": "analog trigger support",
    "stick_clicks": "stick clicks",
    "touch": "touch input",
    "c_cluster": "dedicated C-button cluster",
    "motion": "motion input",
    "keypad": "numeric keypad",
    "text_entry": "practical text entry",
    "disc16": "16-direction disc",
    "twist_grip": "push/pull and twist grip",
    "paddle": "rotary paddle",
    "storybook_pen": "storybook pen and page input",
    "mouse_buttons": "mouse buttons",
}


def reviewed_core_inputs():
    by_system = defaultdict(list)
    for path in sorted((DATA / "core-inputs").glob("*.json")):
        for record in read_json(path):
            for system in record["systems"]:
                by_system[system].append(record)
    return by_system


def check_input_scheme(system, scheme):
    """Only a documented system-wide exception may require both touch and buttons."""
    needs = scheme.get("needs", {})
    if "touch" in needs and len(needs) > 1 and scheme.get("scope") != "per_title":
        if not scheme.get("mixed_reason"):
            raise ValueError(f"{system}: document why mixed input is required or split the routes")


def layout_profiles():
    catalog = read_json("controller-layouts.json")
    reviewed = reviewed_core_inputs()
    layouts = {}
    for profile in catalog["profiles"]:
        if profile.get("unreviewed"):
            family = "Unreviewed controls"
        elif "per_title" in profile:
            family = "Title-specific controls"
        else:
            within_pad = all(
                count <= catalog["baseline"].get(key, 0) for key, count in profile["needs"].items()
            )
            family = "Gamepad" if within_pad else "Specialized controls"
        for key in profile["systems"]:
            check_input_scheme(key, profile)
            check_input_scheme(key, profile.get("alternative", {}))
            for core in reviewed[key]:
                for route in core["routes"]:
                    check_input_scheme(key, route)
            layouts[key] = dict(profile, family=family, core_inputs=reviewed[key])
    return layouts


def target_controls(devices):
    models = {m["id"]: m["controls"] for m in read_json("handheld-models.json")["models"]}
    return {d["id"]: {**models.get(d["id"], {}), **d.get("controls", {})} for d in devices}


def ds_stylus(device, controls):
    """DS-family lower-screen input on one panel or the physical lower panel."""
    touch = (
        device.get("panels", {}).get("lower", {}).get("touch")
        if device.get("panels")
        else controls.get("touch")
    )
    if touch:
        return "Direct touch"
    # In the reviewed melonDS DS and Citra routes, the right stick points and R3 presses.
    if (controls.get("sticks") or 0) >= 2 and (controls.get("stick_clicks") or 0) >= 2:
        return "Virtual stylus · right stick and R3"
    return "Lower-screen touch route unverified"


def differences(needs, controls):
    missing, unknown = [], []
    for key, count in needs.items():
        # The L/R bindings remain mandatory. Their travel affects fidelity and ranking.
        if key == "analog_triggers" and needs.get("triggers") == 2:
            continue
        actual = controls.get(key)
        if actual is None:
            unknown.append(LABELS[key])
        elif actual < count:
            missing.append(f"{LABELS[key]} ({int(actual)} of {count})")
    return missing, unknown


def original_fit(profile, controls):
    if profile.get("unreviewed"):
        return [None, "Original controls await review."]
    if "per_title" in profile:
        return [None, profile["name"] + ". " + profile["per_title"]]
    missing, unknown = differences(profile["needs"], controls)
    alternative = profile.get("alternative")
    alternate_gaps = differences(alternative["needs"], controls) if alternative else None
    name = profile["name"]
    if not missing and not unknown:
        if profile.get("binding_only"):
            level, note = 2, f"{name}. The handheld covers the emulator's documented bindings."
        else:
            level, note = 3, f"{name}. The handheld covers the listed gameplay controls."
    elif alternate_gaps == ([], []):
        level, note = 2, f"{name}. Alternate binding: {alternative['name']}."
    else:
        level = 1 if missing else None
        note = name + "."
        if missing:
            note += " Layout mismatch: " + ", ".join(missing) + "."
        if unknown:
            note += " Unverified: " + ", ".join(unknown) + "."
        if alternate_gaps and not alternate_gaps[0] and alternate_gaps[1]:
            level = None
            note += (
                f" Alternate binding ({alternative['name']}) still needs verification of "
                + ", ".join(alternate_gaps[1])
                + "."
            )
    geometry = profile.get("face_geometry")
    if level == 3 and geometry:
        actual = controls.get("face_geometry")
        if actual == geometry or (geometry == "row_of_three" and actual == "two_rows_of_three"):
            level = 4
            note += " Preserves the original " + (
                "A-B-C row." if geometry == "row_of_three" else "two rows of three."
            )
        else:
            note += " An original-style face-button arrangement has not been established on this handheld."
    if variant := profile.get("variant"):
        gaps, unchecked = differences(variant["needs"], controls)
        status = "needs remapping" if gaps else "unverified" if unchecked else "has enough physical controls"
        note += f" {variant['name']} {status}."
    if profile.get("note"):
        note += " " + profile["note"]
    return [level, profile["family"] + " · " + note]


def controller_assessment(profile, controls):
    level, note = original_fit(profile, controls)
    records = profile.get("core_inputs", [])
    routes = []
    trigger_note = ""
    if (
        profile.get("needs", {}).get("analog_triggers")
        and controls.get("triggers") == 2
        and not controls.get("analog_triggers")
    ):
        trigger_note = (
            "Digital triggers."
            if controls.get("analog_triggers") is False
            else "Analog travel unverified. Assuming digital triggers."
        )
        trigger_note += (
            " On/off input only. Partial presses or gradual throttle and braking may need remapping."
        )
        if level == 3:
            level = 2
            note = profile["name"] + ". Use digital L2/R2 bindings."
            if profile.get("note"):
                note += " " + profile["note"]
    if level is None or level <= 2:
        # Only a complete, documented route can qualify a target. Optional peripherals
        # and game-specific shortcuts remain evidence for the individual game.
        routes = [
            (core, route) for core in records for route in core["routes"] if route.get("scope") != "per_title"
        ]
        # Prefer a complete physical binding when several alternatives score equally.
        routes.sort(key=lambda pair: "touch" in pair[1]["needs"])
        unmet = []
        for core, route in routes:
            missing, unknown = differences(route["needs"], controls)
            if not missing and not unknown:
                level = 2
                note = f"{profile['name']} · {core['core']} alternate binding. {route['name']}."
                if route.get("limit"):
                    note += " " + route["limit"]
                break
            unmet.append((core["core"], missing, unknown))
        else:
            if unmet and level != 2:
                core_name, missing, unknown = min(unmet, key=lambda r: (bool(r[1]), len(r[1]) + len(r[2])))
                if missing:
                    note += f" {core_name} binding needs " + ", ".join(missing) + "."
                if unknown:
                    note += f" {core_name} binding still needs verification of " + ", ".join(unknown) + "."
    for core in records:
        for variant in core.get("variants", []):
            if controls.get("face_geometry") == variant.get("face_geometry") and differences(
                variant["needs"], controls
            ) == ([], []):
                note += f" The physical layout suits the optional {variant['name']} after remapping. {variant['note']}"
    result = {}
    if level is not None and level >= 2 and trigger_note:
        result["digital_trigger_binding"] = True
        result["trigger_note"] = trigger_note
        note += " " + trigger_note
    elif level in (1, None) and "needs" in profile:
        # Describe one complete input scheme, never a mix of alternative bindings.
        schemes = [profile]
        if "alternative" in profile:
            schemes.append(profile["alternative"])
        schemes.extend(route for _, route in routes)
        gaps = [differences(scheme["needs"], controls) for scheme in schemes]
        missing, unknown = min(gaps, key=lambda pair: (bool(pair[0]), len(pair[0]) + len(pair[1])))
        if missing:
            result["missing_controls"] = missing
        if unknown:
            result["unverified_controls"] = unknown
    result["controller"] = [level, note]
    return result


def controller_fit(profile, controls):
    return controller_assessment(profile, controls)["controller"]
