"""Join system reviews, destination proposals and pinned platform evidence."""

import json
from collections import Counter, defaultdict

from ._shared.catalog import read_json
from ._shared.handheld_evidence import attach_evidence, recommendation_review
from ._shared.policy import display_gate, in_placement_scope
from ._shared.recommendations import choose_default

REFERENCE_KINDS = {"collection", "emulator_set", "distribution"}
STATES = {"primary", "secondary", "conditional", "unranked", "reserved", "excluded"}


def mapping_review(*, apply_research=True):
    catalog = read_json("catalog.json")
    devices = {d["id"]: d for d in read_json("devices.json")}
    owned = [d for d in devices.values() if d["role"] == "owned"]
    sources = {s["id"]: s for s in read_json("sources.lock.json") + read_json("references.json")}
    routes = read_json("imports/mapping-routes.json")
    records = read_json("mapping-hardware.json") + read_json("mapping-platforms.json")
    reviews = {r["entity"]: r for r in records}
    catalog_ids = {e["id"] for e in catalog}
    emulator_sets = {e["id"] for e in catalog if e["kind"] == "emulator_set"}
    if len(reviews) != len(records) or set(reviews) != catalog_ids:
        raise ValueError(
            f"Mapping reviews must cover each canonical ID exactly once: {set(reviews) ^ catalog_ids}"
        )
    seeds = defaultdict(list)
    for record in read_json("assignment-candidates.json"):
        if record["entity"] not in catalog_ids:
            raise ValueError(f"Unknown assignment entity {record['entity']}")
        seeds[record["entity"]].append(record)

    reference = {key for key, d in devices.items() if d["role"] == "reference"}
    removed_leaders = set()
    results = []
    for entity in catalog:
        key = entity["id"]
        if entity["kind"] == "arcade_layout" and entity.get("presentation_of") not in emulator_sets:
            raise ValueError(f"Arcade layout {key} requires an emulator set")
        review = reviews[key]
        evidence = list(dict.fromkeys(entity["evidence"] + review["evidence"]))
        if (
            not review["assessment"].strip()
            or not review["evidence"]
            or any(ref.split("#")[0] not in sources for ref in evidence)
        ):
            raise ValueError(f"Missing assessment or unrecognized evidence for {key}: {evidence}")
        proposals = seeds[key] + [dict(p, entity=key, status="unvalidated") for p in review["proposals"]]
        by_device = {}
        for p in proposals:
            target, state = p["device"], p["proposed_state"]
            if (
                target in by_device
                or target not in devices
                or state not in STATES
                or not p["rationale"].strip()
            ):
                raise ValueError(f"Invalid or duplicate proposal: {key}, {target}, {state}")
            by_device[target] = state

        if any(by_device.get(key) in {"primary", "equivalent"} for key in reference):
            removed_leaders.add(entity["id"])
        proposals = [p for p in proposals if p["device"] not in reference]
        checks = {}
        for d in owned:
            gate = display_gate(
                entity.get("required_physical_screens"),
                d["physical_screens"],
                per_title=entity.get("screen_rule") == "per-title",
            )
            if gate == "excluded" and by_device.get(d["id"], "excluded") != "excluded":
                raise ValueError(f"Screen rule conflicts with proposal: {key}, {d['id']}")
            checks[d["id"]] = dict(
                screen_gate=gate,
                decision=by_device.get(d["id"], "excluded" if gate == "excluded" else "no_proposal"),
            )
            if not in_placement_scope(d, entity.get("required_physical_screens")):
                checks[d["id"]]["placement_scope"] = "outside"
        if entity["kind"] in REFERENCE_KINDS and proposals:
            raise ValueError(f"Aggregate assigned directly: {key}")
        results.append(
            dict(
                entity=key,
                name=entity["name"],
                kind=entity["kind"],
                assessment=review["assessment"],
                evidence=evidence,
                proposals=proposals,
                owned_checks=checks,
                esde_profiles=routes.get(entity.get("presentation_of", key), {}),
            )
        )

    report = dict(records=results, sources=sources)
    if apply_research:
        attach_evidence(report, devices.values())
    choices = read_json("assignment-decisions.json") if apply_research else []
    decisions = {(d["entity"], d["device"]): d for d in choices}
    if len(decisions) != len(choices):
        raise ValueError("Duplicate evidence-based assignment decisions")
    for (entity_id, device_id), choice in list(decisions.items()):
        if device_id in reference:
            if choice["proposed_state"] in {"primary", "equivalent"}:
                removed_leaders.add(entity_id)
            del decisions[entity_id, device_id]
    owned_by_id = {d["id"]: d for d in owned}
    for row in results:
        recommendation_review(row, owned_by_id, decisions)
        outside = {
            key for key, check in row["owned_checks"].items() if check.get("placement_scope") == "outside"
        }
        proposals = []
        for p in row["proposals"]:
            if p["device"] in outside:
                if p["proposed_state"] in {"primary", "equivalent"}:
                    removed_leaders.add(row["entity"])
            else:
                proposals.append(p)
        row["proposals"] = proposals
        for key in outside:
            row["owned_checks"][key]["decision"] = "outside_scope"
        if sum(p["proposed_state"] == "primary" for p in proposals) > 1:
            raise ValueError(f"Multiple primary placements for {row['entity']}")
        current = [p for p in proposals if p["device"] in owned_by_id]
        peers = [p for p in current if p["proposed_state"] == "equivalent"]
        if (
            not peers
            and row["entity"] in removed_leaders
            and not any(p["proposed_state"] == "primary" for p in current)
        ):
            peers = [p for p in current if p["proposed_state"] == "secondary"]
        for p in peers:
            state = "primary" if len(peers) == 1 else "equivalent"
            if p["proposed_state"] != state:
                p.update(
                    proposed_state=state,
                    review_reason="This is a remaining reviewed placement in the current inventory. "
                    + p.get("review_reason", p["rationale"]),
                )
                row["owned_checks"][p["device"]]["decision"] = state
        handheld_roles = Counter(c["decision"] for c in row["owned_checks"].values())
        if handheld_roles["secondary"] and not (
            handheld_roles["primary"] or handheld_roles["equivalent"] >= 2
        ):
            raise ValueError(f"Handheld overlap needs a primary or a pair of equal fits for {row['entity']}")
        if row["kind"] in REFERENCE_KINDS:
            outcome = "resolve_member_system"
        elif any(
            c["decision"] in {"primary", "secondary", "equivalent", "conditional", "unranked"}
            for c in row["owned_checks"].values()
        ):
            outcome = "owned_candidate"
        elif any(p["proposed_state"] == "reserved" for p in proposals):
            outcome = "reserved"
        elif any(
            devices[p["device"]]["role"] == "fallback" and p["proposed_state"] != "excluded"
            for p in proposals
        ):
            outcome = "computer_candidate"
        else:
            outcome = "open"
        row["outcome"] = outcome
    if apply_research:
        modes = defaultdict(list)
        for mode in read_json("display-modes.json"):
            modes[mode["entity"]].append(mode)
        observations = read_json("display-observations.json")["systems"]
        for row, entity in zip(results, catalog):
            geometry = {**entity, **observations.get(entity["id"], {})}
            choose_default(row, geometry, modes[entity["id"]], owned_by_id)
    if decisions:
        raise ValueError(f"Assignment reviews without a matching proposal: {sorted(decisions)}")
    report["outcomes"] = dict(Counter(row["outcome"] for row in results))
    return report


if __name__ == "__main__":
    print(json.dumps(mapping_review(), ensure_ascii=False, indent=2))
