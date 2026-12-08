"""Prepare independent display, performance and emulator observations for the live overview."""
from collections import defaultdict
from fractions import Fraction

from .catalog import read_json
from .controllers import controller_fit, layout_profiles, target_controls
from .performance import generation_estimate, model_performance
from .display_geometry import aspect_fit, coverage, geometry, paired_measures
from .handheld_evidence import compatible_os
from tools.mapping import REFERENCE_KINDS
from .policy import display_gate, in_placement_scope


def ratio(size):
    value = Fraction(*size)
    return f"{value.numerator}:{value.denominator}"


def display_facts(device, modes, observation, output_frames):
    measures = []
    panel = device.get("panel_px")
    if observation.get("screen_pixels"):
        return paired_measures(observation, device, output_frames)
    if not panel:
        return measures
    for mode in modes:
        views = geometry(mode, panel)
        aspect = views.get("Reference fit") or views.get("Output frame") or views["Aspect fit"]
        whole = views.get("Whole scanlines") or views.get("Integer scale")
        integer = coverage(whole["active"], panel) if whole else 0
        measures.append([mode["mode"], coverage(aspect["active"], panel), None if aspect.get("frame_only") else integer])
    if not measures and observation.get("frame_dar"):
        frame = aspect_fit(observation["frame_dar"], panel)
        measures.append([observation.get("frame_label", "Monitor reference"), coverage(frame, panel), None])
    return measures


def support_fact(row, device, proposal, observation):
    if proposal.get("trial_blocker"):
        return [0, proposal["trial_blocker"]]
    findings = [f for f in row.get("handheld_research", {}).get("findings", [])
                if device["id"] in f.get("model_ids", f["owned_devices"]) and compatible_os(f, device)]
    if proposal.get("proposed_state") == "test_lead" and "previous_state" in proposal and proposal.get("review_sources"):
        if not any(f.get("result") == "ran" or f["level"] == "documented_support" for f in findings):
            return [0, proposal.get("review_reason", proposal["rationale"])]
    evidence = []
    if observation.get("support_os") == device["os"] and observation.get("support_note"):
        evidence.append((3, observation["support_note"]))
    for f in findings:
        if f["level"] == "observed_run":
            score = {"ran": 4, "limited": 2}.get(f.get("result"), 0)
        else:
            score = 3 if f["level"] == "documented_support" else 1
        if score:
            note = f["note"]
            if f["level"] == "observed_run" and f.get("game"):
                note = f["game"] + ". " + note
            evidence.append((score, note))
    if observation.get("route_os") == device["os"] and observation["rating"] != "poor":
        grade = 4 if observation["rating"] == "comfortable" else 2
        evidence.append((grade, "Published model and OS test. " + observation["note"]))
    if evidence:
        return max(evidence, key=lambda pair: pair[0])
    if proposal.get("reviewed_state", proposal.get("proposed_state")) == "test_lead" and proposal.get("review_sources"):
        return [0, proposal.get("review_reason") or proposal["rationale"]]
    if device["os"] == "Android":
        launchers = row["esde_profiles"].get("esde-android", {})
        example = next((name for folder in launchers.values() for name in folder["listed"]), None)
        if example:
            return [1, f"Android launcher list includes {example}. Installation and gameplay on this model are unverified."]
    if observation.get("pending_route"):
        return [0, observation["pending_route"]]
    return [0, "No matching emulator evidence for this model and OS."]


# Baseline controls for system-wide assignments. Individual titles can use fewer controls.
STICKS = {"sony.psp": 1, "sony.ps2": 2, "sony.vita": 2, "nintendo.n64": 1,
          "nintendo.gamecube": 2, "microsoft.xbox": 2, "microsoft.xbox-360": 2,
          "sony.ps3": 2, "sony.ps4": 2, "microsoft.xbox-one": 2, "nintendo.switch": 2}


def hardware_limit(entity, device, check, proposal):
    if check["screen_gate"] == "excluded":
        return "Too few independent physical screens."
    if proposal.get("proposed_state") == "excluded":
        return proposal["rationale"]
    required = STICKS.get(entity["id"], 0)
    sticks = device.get("controls", {}).get("sticks")
    if sticks is not None and sticks < required:
        return f"The standard system layout calls for {required} analog stick(s). A title-specific remap needs review."
    if entity["id"] in ("nintendo.ds", "nintendo.dsi", "nintendo.3ds", "nintendo.wii-u") and device.get("panels", {}).get("lower", {}).get("touch") is False:
        return "The lower panel lacks touch input."
    return ""


def criteria_data(report, devices=None, performance=None):
    if devices is None:
        devices = [d for d in read_json("devices.json") if d["role"] == "owned"]
    layouts = layout_profiles()
    controls = target_controls(devices)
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
    context = {
        "computer": "Handheld play depends on the title’s keyboard, pointer or joystick bindings.",
        "computer_family": "Verify the original machine model and the title’s keyboard or pointer controls.",
        "arcade_layout": "Single-screen CRT reference. Cabinet geometry, controls and emulator speed depend on the game.",
        "arcade_board": "The cabinet release determines orientation, controls and monitor layout.",
    }
    for row in report["records"]:
        if row["kind"] in REFERENCE_KINDS:
            continue
        key = row["entity"]
        layout = layouts[key]
        entity, obs = entities[key], observations.get(key, {})
        historical = history.get(key, {})
        source_modes = modes[key]
        output_only = bool(source_modes) and all(m.get("basis") == "output" for m in source_modes)
        frame_shapes = list(dict.fromkeys(tuple(m["display_dar"]) for m in source_modes))
        mode_choices = []
        if len(source_modes) > 1:
            for index, mode in enumerate(source_modes):
                measures = [index]
                if obs.get("tv_output_panel"):
                    # paired_measures lists distinct TV shapes first, followed by the GamePad.
                    measures = [frame_shapes.index(tuple(mode["display_dar"])), len(frame_shapes)]
                elif obs.get("screen_pixels"):
                    measures = list(range(len(obs["screen_pixels"])))
                mode_choices.append(dict(name=mode["mode"], measures=measures))
        shapes = [ratio(shape) for shape in frame_shapes]
        if entity.get("required_physical_screens") == 2:
            shapes = ["Dual screen"]
        elif not shapes and obs.get("frame_dar"):
            shapes = [ratio(obs["frame_dar"])]
        proposals = {p["device"]: p for p in row["proposals"]}
        data = {}
        for d in devices:
            ident = d["id"]
            check = row["owned_checks"].get(ident)
            if check is None:
                check = dict(screen_gate=display_gate(entity.get("required_physical_screens"), d["physical_screens"],
                                                       per_title=entity.get("screen_rule") == "per-title"))
            if not in_placement_scope(d, entity.get("required_physical_screens")) or check.get("placement_scope") == "outside":
                continue
            p = proposals.get(ident, {})
            model = performance["devices"].get(ident, {})
            observed = model.get("systems", {}).get(key, {})
            proxy = None if observed else generation_estimate(entity["kind"], historical.get("generation"), demand[key]["tier"], model)
            needs_text_entry = entity.get("input_requirement") == "typed_commands" and not d.get("controls", {}).get("text_entry")
            data[ident] = dict(input_pending=needs_text_entry, limit=hardware_limit(entity, d, check, p),
                               display=display_facts(d, source_modes, obs, frame_shapes),
                               support=support_fact(row, d, p, observed), rating=observed.get("rating"),
                               note=observed.get("note", ""), tier=model.get("comfortable_tier"),
                               catalog_score=observed.get("catalog_score"), catalog_upcoming=model.get("catalog_upcoming", False),
                               proxy=proxy, headroom=model.get("headroom_scores"))
            data[ident]["controller"] = controller_fit(layout, controls[ident])
        rows[key] = dict(controller_source=layout["source"], controller_per_title="per_title" in layout,
                         binding_source=layout.get("binding_source"),
                         devices=data, display_modes=mode_choices, output_only=output_only and not obs.get("screen_pixels"), shapes=shapes or ["Unknown / title-specific"], demand=demand[key],
                         history=historical, kind=row["kind"], fallback=row["outcome"],
                         per_title_layout=entity.get("screen_rule") == "per-title",
                         context=obs["note"] if obs.get("tv_output_panel") or key == "nintendo.virtual-boy" else context.get(row["kind"], ""))
    return rows
