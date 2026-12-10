"""Choose an initial destination using reviewed routes, then comparable picture geometry."""

from .display_geometry import aspect_coverage, device_results, paired_displays
from .display_geometry import coverage as panel_coverage
from .handheld_evidence import compatible_os


def display_shortlist(entity, modes, devices):
    """Remove a device only when another is at least as good across every comparable fit."""
    scores = {d["id"]: [] for d in devices}
    comparisons = []
    system = dict(
        screens=entity.get("required_physical_screens"),
        per_title=entity.get("screen_rule") == "per-title",
        frame_dar=None,
    )
    for mode in modes:
        if mode.get("basis") == "output" or mode.get("mode_type") == "output_frame":
            continue
        results = device_results(system, mode, devices)
        coverage = {}
        for device in devices:
            views = results[device["id"]]["views"]
            proportional = views.get("Aspect fit") or views.get("Reference fit")
            if not proportional:
                break
            integer = views.get("Integer scale") or views.get("Whole scanlines") or {"active": [0, 0]}
            w, h = device["panel_px"]
            x, y = integer["active"]
            coverage[device["id"]] = [
                results[device["id"]]["aspect_coverage"],
                round(100 * x * y / (w * h), 1),
            ]
        if len(coverage) == len(devices):
            displayed = {key: [round(aspect, 1), integer] for key, (aspect, integer) in coverage.items()}
            comparisons.append(dict(mode=mode["mode"], coverage=displayed))
            for device, measures in coverage.items():
                scores[device].extend(measures)

    if entity.get("screen_pixels"):
        by_device = {d["id"]: paired_displays(entity, d, modes) for d in devices}
        if not all(by_device.values()):
            return list(scores), []
        by_label = {}
        for device, measures in by_device.items():
            for label, shape, fit in measures:
                aspect = aspect_coverage(shape, fit["panel"])
                integer = (
                    panel_coverage(fit["integer"] or [0, 0], fit["panel"])
                    if fit["scale"] is not None
                    else None
                )
                by_label.setdefault(label, {})[device] = [round(aspect, 1), integer]
                scores[device].append(aspect)
                if integer is not None:
                    scores[device].append(integer)
        comparisons.extend(dict(mode=label, coverage=coverage) for label, coverage in by_label.items())

    def dominates(other, target):
        return other != target and all(x >= y for x, y in zip(other, target))

    shortlist = [d for d, score in scores.items() if not any(dominates(s, score) for s in scores.values())]
    return shortlist, comparisons


def trial_strength(proposal, row, device):
    state = proposal["proposed_state"]
    if state in ("primary", "equivalent"):
        return 5
    if state in ("conditional", "unranked"):
        findings = row.get("handheld_research", {}).get("findings", [])
        if any(
            device["id"] in f["owned_devices"]
            and compatible_os(f, device)
            and f["level"] == "observed_run"
            and f["result"] == "ran"
            for f in findings
        ):
            return 4
        return 3
    if state != "test_lead" or row["outcome"] != "open" or proposal.get("trial_blocker"):
        return 0
    # A platform listing can nominate a first experiment only for a reviewed device/OS pairing.
    if device.get("os") != "Android" or device.get("frontend") != "ES-DE":
        return 0
    findings = row.get("handheld_research", {}).get("findings", [])
    if any(
        device["id"] in f["owned_devices"] and compatible_os(f, device) and f.get("result") == "failed"
        for f in findings
    ):
        return 0
    routes = row["esde_profiles"].get("esde-android", {})
    return 1 if any(info["listed"] for info in routes.values()) else 0


def choose_default(row, entity, modes, owned):
    if row["outcome"] == "resolve_member_system":
        return
    by_device = {p["device"]: p for p in row["proposals"]}
    strengths = {
        key: trial_strength(by_device[key], row, owned[key])
        for key in owned
        if key in by_device and row["owned_checks"][key]["screen_gate"] != "excluded"
    }
    strength = max(strengths.values(), default=0)
    if not strength or (strength == 1 and entity.get("screen_rule") == "per-title"):
        outcome = row["outcome"]
        targets = [
            p["device"]
            for p in row["proposals"]
            if (outcome == "reserved" and p["proposed_state"] == "reserved")
            or (outcome == "computer_candidate" and p["device"] == "computer")
        ]
        row["default_destination"] = dict(state=outcome, devices=targets)
        return
    eligible = [owned[key] for key, score in strengths.items() if score == strength]
    if len(eligible) == 1:
        leaders, comparisons = [eligible[0]["id"]], []
    else:
        leaders, comparisons = display_shortlist(entity, modes, eligible)
    first = leaders[0]  # Stable inventory order resolves a tie only when one destination is needed.
    proposal = by_device[first]
    state = proposal["proposed_state"]
    if state == "equivalent" and comparisons and len(leaders) < len(eligible):
        for device in eligible:
            key = device["id"]
            if by_device[key]["proposed_state"] != "equivalent":
                continue
            placement = "primary" if leaders == [key] else "equivalent" if key in leaders else "secondary"
            by_device[key].update(reviewed_state="equivalent", proposed_state=placement)
            row["owned_checks"][key]["decision"] = placement
        state = proposal["proposed_state"]
    if state in ("primary", "equivalent"):
        reason = proposal.get("review_reason", proposal["rationale"])
    else:
        reason = {
            4: "A published run on this model supports a first test.",
            3: "The reviewed handheld evidence supports a conditional first test.",
            1: "The Android ES-DE profile lists a launcher for this reviewed device pairing. Gameplay on this setup is unverified.",
        }[strength]
        proposal["reviewed_state"] = state
        state = proposal["proposed_state"] = "first_try"
        row["owned_checks"][first]["decision"] = state
        row["outcome"] = "owned_candidate"
        for key in leaders[1:]:
            if by_device[key]["proposed_state"] == "test_lead":
                by_device[key].update(reviewed_state="test_lead", proposed_state="trial_option")
                row["owned_checks"][key]["decision"] = "trial_option"
    if comparisons and len(leaders) < len(eligible):
        reason += " This shortlist favors active-picture coverage across the modeled modes, using both proportional and whole-step scaling."
    if len(leaders) > 1:
        tradeoff = any(len({tuple(mode["coverage"][key]) for key in leaders}) > 1 for mode in comparisons)
        if tradeoff:
            reason += " The better picture fit changes with the source mode or scaling method."
        reason += " Several devices remain viable. Inventory order supplies the single-device default."
    row["default_destination"] = dict(
        state=state, devices=leaders, first=first, reason=reason, display_comparison=comparisons
    )
