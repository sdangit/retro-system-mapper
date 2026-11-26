"""Join system reviews, destination proposals and pinned platform evidence."""
from collections import Counter, defaultdict
import json

from .catalog import read_json
from .policy import display_gate

REFERENCE_KINDS = {"collection", "emulator_set", "distribution"}
STATES = {"primary", "secondary", "conditional", "unranked", "reserved", "excluded"}


def mapping_review():
    catalog = read_json("catalog.json")
    devices = {d["id"]: d for d in read_json("devices.json")}
    owned = [d for d in devices.values() if d["role"] == "owned"]
    sources = {s["id"]: s for s in read_json("sources.lock.json") + read_json("references.json")}
    routes = read_json("imports/mapping-routes.json")
    records = read_json("mapping-hardware.json") + read_json("mapping-platforms.json")
    reviews = {r["entity"]: r for r in records}
    catalog_ids = {e["id"] for e in catalog}
    if len(reviews) != len(records) or set(reviews) != catalog_ids:
        raise ValueError(f"Mapping reviews must cover each canonical ID exactly once: {set(reviews) ^ catalog_ids}")
    seeds = defaultdict(list)
    for record in read_json("assignment-candidates.json"):
        if record["entity"] not in catalog_ids:
            raise ValueError(f"Unknown assignment entity {record['entity']}")
        seeds[record["entity"]].append(record)

    results = []
    for entity in catalog:
        key = entity["id"]
        review = reviews[key]
        evidence = list(dict.fromkeys(entity["evidence"] + review["evidence"]))
        if not review["assessment"].strip() or not review["evidence"] or any(
                ref.split("#")[0] not in sources for ref in evidence):
            raise ValueError(f"Missing assessment or unrecognized evidence for {key}: {evidence}")
        proposals = seeds[key] + [dict(p, entity=key, status="unvalidated") for p in review["proposals"]]
        by_device = {}
        for p in proposals:
            target, state = p["device"], p["proposed_state"]
            if target in by_device or target not in devices or state not in STATES or not p["rationale"].strip():
                raise ValueError(f"Invalid or duplicate proposal: {key}, {target}, {state}")
            by_device[target] = state

        checks = {}
        for d in owned:
            gate = display_gate(entity.get("required_physical_screens"), d["physical_screens"],
                                per_title=entity.get("screen_rule") == "per-title")
            if gate == "excluded" and by_device.get(d["id"], "excluded") != "excluded":
                raise ValueError(f"Screen rule conflicts with proposal: {key}, {d['id']}")
            checks[d["id"]] = dict(screen_gate=gate, decision=by_device.get(
                d["id"], "excluded" if gate == "excluded" else "no_proposal"))
        if entity["kind"] in REFERENCE_KINDS:
            if proposals:
                raise ValueError(f"Aggregate assigned directly: {key}")
            outcome = "resolve_member_system"
        elif any(c["decision"] in {"primary", "secondary", "conditional", "unranked"} for c in checks.values()):
            outcome = "owned_candidate"
        elif any(p["proposed_state"] == "reserved" for p in proposals):
            outcome = "reserved"
        elif any(devices[p["device"]]["role"] == "fallback" and p["proposed_state"] != "excluded" for p in proposals):
            outcome = "computer_candidate"
        else:
            outcome = "open"
        results.append(dict(entity=key, name=entity["name"], kind=entity["kind"], outcome=outcome,
                            assessment=review["assessment"], evidence=evidence, proposals=proposals,
                            owned_checks=checks, esde_profiles=routes.get(key, {})))
    return dict(outcomes=dict(Counter(row["outcome"] for row in results)), records=results,
                sources=sources)


if __name__ == "__main__":
    print(json.dumps(mapping_review(), ensure_ascii=False, indent=2))
