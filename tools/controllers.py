"""Compare documented original controller inputs with the target's recorded controls."""
from .catalog import read_json

LABELS = {"dpads": "D-pads", "face_buttons": "face buttons", "sticks": "sticks",
          "shoulders": "shoulders", "triggers": "triggers", "analog_triggers": "analog trigger support",
          "stick_clicks": "stick clicks", "touch": "touch input", "c_cluster": "dedicated C-button cluster"}


def layout_profiles():
    catalog = read_json("controller-layouts.json")
    layouts = {}
    for profile in catalog["profiles"]:
        needs = profile.get("needs", {})
        within_pad = all(count <= catalog["baseline"].get(key, 0) for key, count in needs.items())
        family = "Gamepad" if within_pad else "Specialized controls"
        for key in profile["systems"]:
            layouts[key] = dict(profile, family=family)
    return layouts


def target_controls(devices):
    models = {m["id"]: m["controls"] for m in read_json("handheld-models.json")["models"]}
    return {d["id"]: {**models.get(d["id"], {}), **d.get("controls", {})} for d in devices}


def differences(needs, controls):
    missing, unknown = [], []
    for key, count in needs.items():
        actual = controls.get(key)
        if actual is None:
            unknown.append(LABELS[key])
        elif actual < count:
            missing.append(f"{LABELS[key]} ({int(actual)} of {count})")
    return missing, unknown


def controller_fit(profile, controls):
    if "per_title" in profile:
        return [None, profile["name"] + ". " + profile["per_title"]]
    missing, unknown = differences(profile["needs"], controls)
    name = profile["name"]
    if not missing and not unknown:
        level, note = 3, f"{name}. The handheld covers the original input types and counts."
    elif profile.get("alternative") and differences(profile["alternative"]["needs"], controls) == ([], []):
        level, note = 2, f"{name}. Alternate binding: {profile['alternative']['name']}."
    else:
        level = 1 if missing else None
        note = name + "."
        if missing:
            note += " Layout mismatch: " + ", ".join(missing) + "."
        if unknown:
            note += " Unverified: " + ", ".join(unknown) + "."
    geometry = profile.get("face_geometry")
    if level == 3 and geometry:
        actual = controls.get("face_geometry")
        if actual == geometry or (geometry == "row_of_three" and actual == "two_rows_of_three"):
            level = 4
            note += " Preserves the original " + ("A-B-C row." if geometry == "row_of_three" else "two rows of three.")
        else:
            note += " An original-style face-button arrangement has not been established on this handheld."
    if variant := profile.get("variant"):
        gaps, unchecked = differences(variant["needs"], controls)
        status = "needs remapping" if gaps else "unverified" if unchecked else "fits directly"
        note += f" {variant['name']} {status}."
    if profile.get("note"):
        note += " " + profile["note"]
    return [level, profile["family"] + " · " + note]
