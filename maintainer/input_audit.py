"""Generate the physical and touch input inventory without changing mapper policy."""

from collections import Counter
from html import escape

from tools._shared.catalog import read_json
from tools._shared.controllers import controller_fit, layout_profiles, target_controls
from tools.mapping import REFERENCE_KINDS


def input_kind(needs):
    if not needs:
        return "unspecified"
    keys = set(needs)
    if "touch" in keys:
        return "mixed" if len(keys) > 1 else "touch"
    if keys & {"text_entry", "mouse_buttons"}:
        return "keyboard/mouse"
    if keys - {"face_buttons", "dpads", "sticks", "stick_clicks", "shoulders", "triggers", "analog_triggers"}:
        return "specialized"
    return "pad"


def inventory():
    layouts = layout_profiles()
    systems = [s for s in read_json("catalog.json") if s["kind"] not in REFERENCE_KINDS]
    if {s["id"] for s in systems} != layouts.keys():
        raise ValueError("Catalog and controller profile IDs differ")
    models = read_json("handheld-models.json")["models"]
    controls = {m["id"]: m["controls"] for m in models}
    controls.update(target_controls(read_json("devices.json")))
    for system in sorted(systems, key=lambda s: s["name"].casefold()):
        key = system["id"]
        profile = layouts[key]
        routes = [r for c in profile["core_inputs"] for r in c["routes"]]
        kinds = {input_kind(r["needs"]) for r in routes if r.get("scope") != "per_title"}
        baseline = input_kind(profile.get("needs"))
        if "per_title" in profile:
            baseline = "title-specific"
        if profile.get("alternative"):
            baseline += " or " + input_kind(profile["alternative"]["needs"])
        kinds.update(baseline.split(" or "))
        mixed = "mixed" in kinds
        # Withhold touch only where this cannot suppress a separate touch-only route.
        if mixed and "touch" in kinds:
            raise ValueError(f"Separate mixed from touch-only routes for {key}")
        impact = Counter()
        for model in models:
            inputs = controls[model["id"]]
            if key in ("nintendo.ds", "nintendo.dsi", "nintendo.3ds") and model.get("panels"):
                inputs = {**inputs, "touch": model["panels"]["lower"].get("touch")}
            level = controller_fit(profile, inputs)[0] or 0
            if level < 2:
                continue
            impact["pass"] += 1
            if mixed:
                other = controller_fit(profile, {**inputs, "touch": False})[0] or 0
                if other < 2:
                    impact["lost"] += 1
                elif other < level:
                    impact["lower"] += 1
        yield system, profile, baseline, mixed, impact


def cell(text):
    return escape(text, quote=False).replace("|", "&#124;").replace("\n", " ")


def link(text, url):
    url = url.replace("\n", "").replace(" ", "%20")
    return f"[{cell(text)}]({url})"


def report():
    rows = list(inventory())
    yield "# Physical and touch input inventory"
    yield ""
    yield "Generated with `python -m maintainer.input_audit`. See [findings and limits](input-methods.md)."
    yield ""
    yield "## Effect of withholding mixed routes"
    yield ""
    yield "Counts are handheld models before screen, performance or layout checks. Lower means a surviving alternate binding replaces a higher controller score. Lost means no remaining positive controller score."
    yield ""
    yield "| System | Positive now | Lost | Lower | Unchanged positive |"
    yield "|---|---:|---:|---:|---:|"
    for system, _, _, mixed, counts in rows:
        if mixed:
            same = counts["pass"] - counts["lost"] - counts["lower"]
            yield f"| {system['name']} | {counts['pass']} | {counts['lost']} | {counts['lower']} | {same} |"
    yield ""
    yield f"## All {len(rows)} mapped systems"
    yield ""
    yield "Follow the profile and core links for evidence. Each core lists alternative input sets separated by a slash. “Title” limits a route to particular games. “Open” means a reviewed core has no established route. “No record” means no core review. Pad includes analog and remapped inputs. Specialized covers nonstandard hardware. A positive count is a controller score of at least two, independent of placement. Title-specific systems may still be eligible with an unknown score."
    yield ""
    yield "| System | Profile | Core routes | Positive |"
    yield "|---|---|---|---:|"
    for system, profile, baseline, _, counts in rows:
        evidence = []
        for core in profile["core_inputs"]:
            methods = []
            for route in core["routes"]:
                method = input_kind(route["needs"])
                if route.get("scope") == "per_title":
                    method += " (title)"
                methods.append(f"{method} — {cell(route['name'])}")
            summary = " / ".join(methods) or "open — " + cell(core["gaps"])
            evidence.append(link(core["core"], core["source"]) + " " + summary)
        name = system["name"].replace("|", "&#124;")
        original = link(baseline, profile["source"]) + " · " + cell(profile["name"])
        if profile.get("note"):
            original += "<br>" + cell(profile["note"])
        bindings = "<br>".join(evidence) or "No record"
        yield f"| {name} (`{system['id']}`) | {original} | {bindings} | {counts['pass']} |"


if __name__ == "__main__":
    print("\n".join(report()))
