"""Join external observations to systems and exact handheld models."""

from urllib.parse import urlsplit

from .catalog import read_json

LEVEL_LABELS = {
    "observed_run": "Reported test",
    "documented_support": "Documented support",
    "port_or_listing": "Port or listing",
}
RESULT_LABELS = {"ran": "Ran", "limited": "Limited", "failed": "Failed", "unclear": "Result unclear"}


def model_inventory(devices):
    """Keep identity tied to the model. Devices may share an exact model reference."""
    inventory = {}
    for device in devices:
        if device["role"] not in {"owned", "reference"}:
            continue
        for name in {device["id"], device["name"], device.get("research_model", device["name"])}:
            ids = inventory.setdefault(name.strip().casefold(), [])
            if device["id"] not in ids:
                ids.append(device["id"])
    return inventory


def attach_evidence(report, devices):
    inventory = model_inventory(devices)
    models = {d["id"]: d["name"] for d in devices}
    owned = {d["id"] for d in devices if d["role"] == "owned"}
    systems = {r["entity"]: r for r in report["records"]}
    sources = {}
    seen = set()
    for domain in ("hardware", "platform"):
        data = read_json(f"conditional-{domain}-research.json")
        for source_id, source in data["sources"].items():
            url = urlsplit(source["url"])
            if (
                url.scheme not in ("http", "https")
                or not url.netloc
                or not source["title"].strip()
                or not source["accessed"]
            ):
                raise ValueError(f"Invalid online source {source_id}")
            sources[f"{domain}/{source_id}"] = source
        for record in data["records"]:
            entity = record["entity"]
            if entity in seen or entity not in systems:
                raise ValueError(f"Duplicate or unknown research system {entity}")
            if (
                not record["summary"].strip()
                or not record["queries"]
                or not all(q.strip() for q in record["queries"])
            ):
                raise ValueError(f"Incomplete research record for {entity}")
            seen.add(entity)
            findings = []
            for f in record["findings"]:
                model = f["device"].strip()
                source = f"{domain}/{f['source']}"
                if (
                    not model
                    or source not in sources
                    or f["level"] not in LEVEL_LABELS
                    or not f["note"].strip()
                    or (f["level"] == "observed_run" and f.get("result") not in RESULT_LABELS)
                ):
                    raise ValueError(f"Invalid handheld finding for {entity}: {f}")
                extra = [f"{domain}/{k}" for k in f.get("additional_sources", [])]
                if not all(k in sources for k in extra):
                    raise ValueError(f"Unknown corroborating source for {entity}")
                model_ids = inventory.get(model.casefold(), [])
                findings.append(
                    dict(
                        f,
                        source=source,
                        additional_sources=extra,
                        model_ids=model_ids,
                        model_label=models.get(model, model),
                        owned_devices=[i for i in model_ids if i in owned],
                    )
                )
            background = [f"{domain}/{key}" for key in record.get("background_sources", [])]
            if not all(key in sources for key in background):
                raise ValueError(f"Unknown background source for {entity}")
            systems[entity]["handheld_research"] = dict(
                record, findings=findings, background_sources=background
            )
    expected = {
        r["entity"]
        for r in systems.values()
        if any(p["proposed_state"] in ("conditional", "unranked") for p in r["proposals"])
    }
    report["handheld_research_coverage"] = dict(
        systems_in_scope=len(expected),
        researched=len(expected & seen),
        pending_systems=sorted(expected - seen),
    )
    report["handheld_sources"] = sources


def compatible_os(finding, device):
    reported = (finding.get("os") or "").casefold()
    if device["os"] == "stock Linux":
        return not any(
            os in reported
            for os in (
                "batocera",
                "knulli",
                "muos",
                "mu os",
                "rocknix",
                "arkos",
                "minui",
                "android",
                "windows",
            )
        )
    if device["os"] == "Android" and reported:
        return "android" in reported or "gammaos" in reported
    return True


def recommendation_review(record, owned, decisions):
    """Apply reviewed choices and move uncorroborated handheld suggestions to the test queue."""
    research = record.get("handheld_research")
    if not research:
        return
    by_device = {}
    for finding in research["findings"]:
        for device in finding["owned_devices"]:
            by_device.setdefault(device, []).append(finding)
    previous = {p["device"] for p in record["proposals"]}
    for device in owned:
        override = decisions.get((record["entity"], device))
        if override and device not in previous:
            if record["owned_checks"][device]["screen_gate"] == "excluded":
                raise ValueError(f"Cannot assign excluded pairing: {record['entity']}/{device}")
            record["proposals"].append(
                dict(
                    entity=record["entity"],
                    device=device,
                    proposed_state="conditional",
                    previous_state="no_proposal",
                    status="unvalidated",
                    rationale=override["rationale"],
                )
            )
    for proposal in record["proposals"]:
        device = proposal["device"]
        initial = proposal["proposed_state"]
        if device not in owned or initial not in ("conditional", "unranked"):
            continue
        findings = by_device.get(device, [])
        override = decisions.pop((record["entity"], device), None)
        if override:
            state = override["proposed_state"]
            refs = override["sources"]
            if (
                state not in {"primary", "secondary", "equivalent", "conditional", "unranked", "test_lead"}
                or not refs
            ):
                raise ValueError(f"Invalid recommendation review for {record['entity']}/{device}")
            if not set(refs) <= {f["source"] for f in findings}:
                raise ValueError(f"Decision lacks matching device evidence: {record['entity']}/{device}")
            if state in {"primary", "secondary", "equivalent"} and not any(
                f["level"] == "observed_run"
                and f["source"] in refs
                and f.get("result") == "ran"
                and compatible_os(f, owned[device])
                for f in findings
            ):
                raise ValueError(f"Promotion lacks a successful exact-model run: {record['entity']}/{device}")
            reason = override["rationale"]
        else:
            viable = [
                f
                for f in findings
                if f["level"] == "documented_support"
                or (f["level"] == "observed_run" and f.get("result") in ("ran", "limited"))
            ]
            viable = [f for f in viable if compatible_os(f, owned[device])]
            if viable:
                state = initial
                refs = list(dict.fromkeys(f["source"] for f in viable))
                reason = proposal["rationale"]
            else:
                state = "test_lead"
                refs = list(dict.fromkeys(f["source"] for f in findings))
                reason = (
                    "The available reports leave compatibility with the owner's setup unresolved."
                    if findings
                    else "The search did not locate support or a gameplay test on this exact handheld."
                )
        proposal.update(
            previous_state=proposal.get("previous_state", initial),
            proposed_state=state,
            review_reason=reason,
            review_sources=refs,
        )
        record["owned_checks"][device]["decision"] = state
    # Reuse a previously recorded external model when an owner later adds the exact model.
    # One positive external test offers a conditional trial, never an automatic primary.
    existing = {p["device"] for p in record["proposals"]}
    for device, findings in by_device.items():
        if device in existing or record["owned_checks"][device]["screen_gate"] == "excluded":
            continue
        match = next(
            (
                f
                for f in findings
                if f["device"] != device
                and f["level"] == "observed_run"
                and f.get("result") == "ran"
                and compatible_os(f, owned[device])
            ),
            None,
        )
        if match:
            record["proposals"].append(
                dict(
                    entity=record["entity"],
                    device=device,
                    proposed_state="conditional",
                    status="unvalidated",
                    review_sources=[match["source"]],
                    rationale="A published test ran on this model. Confirm the display, cited software, controls and settings on the owned unit.",
                )
            )
            record["owned_checks"][device]["decision"] = "conditional"
