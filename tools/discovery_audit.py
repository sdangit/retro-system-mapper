"""Reconcile the named discovery backlog and unresolved frontend metadata offline."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import subprocess
from xml.etree import ElementTree
import json
import unicodedata

from .policy import in_placement_scope
from .catalog import ROOT, read_json


SECTIONS = {
    "Home console families and expansions": "console",
    "Handhelds and dedicated games": "handheld",
    "Microcomputers": "computer",
    "Mobile and unusual platforms": "mobile",
    "Arcade boards and ecosystems": "arcade",
    "Fantasy consoles and virtual machines": "virtual",
    "Engines and interpreters": "engine",
}
# Separate distinct models. Keep regional aliases and slash-separated synonyms together.
SPLITS = {
    "Atari 400/800": ["400", "800"], "Atari XL/XE": ["XL", "XE"],
    "Enterprise Enterprise 64/128": ["Enterprise 64", "Enterprise 128"],
    "Spectravideo SVI-318/328": ["SVI-318", "SVI-328"],
    "Tandy TRS-80 Model I/III/4": ["TRS-80 Model I", "TRS-80 Model III", "TRS-80 Model 4"],
    "Commodore Amiga OCS/ECS": ["Amiga OCS", "Amiga ECS"],
    "Toaplan Toaplan first- and second-generation boards": ["first-generation boards", "second-generation boards"],
}
# Owner-policy triage: these are places to test, never deployment assignments.
PLANS = {
    "console": ("try_device", [], "Compare current Android handhelds after establishing the controller layout, source presentation and a working emulator build."),
    "handheld": ("try_device", ["pocket-classic", "cube-xx"], "Measure the original panel, orientation, screen count and controls before choosing between the Pocket Classic and CubeXX."),
    "computer": ("try_computer", ["computer"], "Start with a keyboard-equipped computer. Test a handheld only after identifying a joystick-driven title and verifying its keyboard or pointer requirements."),
    "arcade": ("release_required", [], "Identify a cabinet release and check its rotation, monitor count, controls and emulator set. Board membership alone cannot choose a handheld."),
    "mobile": ("environment_required", [], "Check the software format, runtime version, touchscreen or keypad and supported host before choosing a device."),
    "virtual": ("try_computer", ["computer"], "Identify the cartridge or program format and a compatible runtime on the computer, then check for an owned-device runtime and suitable inputs."),
    "engine": ("build_required", [], "Identify the engine version and game-data format, then verify a local build and controls on the target OS."),
    "module": ("base_required", [], "Resolve the base machine and its media or peripheral interface before testing an emulator and assigning a device."),
    "dual": ("reserve_dual_screen", ["dual-screen"], "Resolve DS versus DSi mode and verify the emulator, touch routing and gameplay on an eligible two-screen device."),
    "recent": ("build_required", [], "Check a maintained emulator for this generation, its supported OS and an actual performance result before proposing a home."),
    "dedicated": ("release_required", [], "Identify the unit or title and record the number of physical displays, artwork and input layout before considering a handheld."),
    "collection": ("contents_required", [], "Inspect member software and resolve its actual platform before assigning any games."),
    "utility": ("outside_system_mapping", [], "This is a tool, launcher or content view. It supplies no standalone original-system assignment."),
}


def discussion_leads():
    section = category = None
    for line_no, line in enumerate((ROOT / "docs/discovery-backlog.md").read_text().splitlines(), 1):
        if line.startswith("## "):
            section = line[3:]
            category = SECTIONS[section]
        elif line.startswith("- "):
            text = line[2:]
            maker, sep, listing = text.partition(" — ")
            if not sep:
                maker, listing = "", text
            ordinal = 0
            series = ""
            for token in listing.split(", "):
                full = (maker + " " + token).strip()
                for part in SPLITS.get(full, [token]):
                    label = part
                    if category == "arcade" and maker in ("Namco", "Sega"):
                        if part.startswith("System "):
                            series = "System"
                        elif part.startswith("Model "):
                            series = "Model"
                        elif series and (part.isdigit() or part == "E"):
                            label = f"{series} {part}"
                    ordinal += 1
                    name = (maker + " " + label).strip()
                    yield category, name, {"source": "discussion", "section": section, "line": line_no,
                                           "item": ordinal, "group": maker, "label": token}


def normalized(label):
    text = unicodedata.normalize("NFKD", label.casefold()).replace("+", "plus").replace("&", "and")
    return "".join(c for c in text if c.isalnum())


def read_machine_evidence():
    """Reproduce the selected listxml projection using only MAME metadata."""
    keys = sorted(set(read_json("discovery-review.json")["machines"].values()))
    command = ["mame", "-noreadconfig", "-listxml", *keys]
    raw = subprocess.run(command, check=True, stdout=subprocess.PIPE).stdout
    root = ElementTree.fromstring(raw)
    machines = {}
    for node in root.findall("machine"):
        key = node.get("name")
        if key not in keys:
            continue
        driver = node.find("driver")
        machines[key] = {
            "description": node.findtext("description"), "manufacturer": node.findtext("manufacturer"),
            "driver_status": driver.get("status"), "emulation": driver.get("emulation"),
            "displays": [{field: display.get(field) for field in ("type", "rotate", "width", "height") if display.get(field)}
                         for display in node.findall("display")],
            "controls": sorted({control.get("type") for control in node.findall("input/control")}),
        }
    if set(keys) != machines.keys():
        raise ValueError(f"Missing requested machines: {set(keys) - machines.keys()}")
    return {"command": command, "build": root.get("build"), "raw_sha256": sha256(raw).hexdigest(),
            "machines": machines}


def build_audit():
    review = read_json("discovery-review.json")
    entities = {e["id"]: e for e in read_json("catalog.json")}
    owned = [d for d in read_json("devices.json") if d["role"] == "owned"]
    origin_groups = {}
    discussion_keys = set()
    for category, name, origin in discussion_leads():
        key = f"{category}/{name}"
        discussion_keys.add(key)
        origin_groups.setdefault(key, dict(name=name, category=category, origins=[]))["origins"].append(origin)

    def add_source(source_key, label, category, origins):
        key = review["source_equivalents"].get(source_key, source_key)
        if key != source_key and key not in discussion_keys:
            raise ValueError(f"Unknown discussion lead {key}")
        lead = origin_groups.setdefault(key, dict(name=label, category=category, origins=[]))
        lead["origins"].extend(origins)

    bat = read_json("imports/batocera.json")
    unresolved = [r for r in bat if not r["targets"]]
    kind_map = {"portable": "handheld", "port": "engine", "system": "utility", "pinball": "engine",
                "library": "engine", None: "utility"}
    for row in unresolved:
        key = row["key"]
        add_source("batocera/" + key, row["name"], kind_map.get(row["upstream_kind"], row["upstream_kind"]),
                   [dict(source="batocera", key=key, label=row["name"], upstream_kind=row["upstream_kind"])])
    baseline = read_json("imports/baseline.json")
    for key, profiles in baseline["review_queue"].items():
        label, category = review["esde_labels"][key]
        add_source("esde/" + key, label, category, [dict(source=p, key=key, label=label) for p in profiles])
    for profile, ambiguous in baseline["ambiguous"].items():
        for key, ids in ambiguous.items():
            add_source("esde/" + key, key, "handheld", [dict(source=profile, key=key, candidates=ids)])

    # Match whole normalized canonical names or IDs in the relevant hardware domain.
    # Prefixes, substrings, launch commands and cross-project folder names are insufficient.
    allowed = {"console": {"console","expansion","fantasy_console","adapter"}, "handheld": {"console","handheld","dedicated_family","adapter"},
               "computer": {"computer","computer_family","runtime"}, "arcade": {"arcade_board"}, "virtual": {"fantasy_console","engine","console"},
               "mobile": {"runtime","handheld","dedicated_family"}, "engine": {"interpreter","engine","runtime","emulator_set"}}
    machines = read_json("imports/discovery-machines.json")
    entries = []
    for key, lead in origin_groups.items():
        name, category = lead["name"], lead["category"]
        known = review["canonical"].get(key)
        note = review["decisions"].get(key)
        if known is None and not note:
            matches = [e["id"] for e in entities.values() if e["kind"] in allowed.get(category, ())
                       and normalized(name) in {normalized(e["name"]), normalized(e["id"])}]
            if len(matches) == 1:
                known = matches[0]
        if known:
            if known not in entities:
                raise ValueError(known)
            identity = {"status": "canonical", "canonical_ids": [known]}
            attempt = {"outcome": "canonical_assessment", "entity": known}
        else:
            domain, reason, related = note if note else (category, None, [])
            if not set(related) <= entities.keys():
                raise ValueError(related)
            outcome, devices, check = PLANS[domain]
            if domain == "dual":
                eligible = [d["id"] for d in owned if (d["physical_screens"] or 0) >= 2]
                if eligible:
                    outcome, devices = "try_device", eligible
            elif domain == "console":
                devices = [d["id"] for d in owned if d["os"] == "Android" and d["controls"].get("sticks", 0) >= 2]
            outside = {d["id"] for d in owned if not in_placement_scope(d, 2 if domain == "dual" else None)}
            devices = [key for key in devices if key not in outside]
            identity = {"status": "related_only" if related else "discovery_lead", "canonical_ids": related}
            attempt = {"outcome": outcome, "test_destinations": devices, "next_check": check}
            if reason:
                identity["note"] = reason
        sample = review["machines"].get(key)
        if sample:
            machine = machines["machines"][sample]
            attempt["mame_example"] = sample
            if machine["driver_status"] == "preliminary" and attempt["outcome"] in ("try_device", "try_computer"):
                attempt.update(outcome="alternative_runtime_required", test_destinations=[],
                               next_check=f"MAME classifies its {sample} driver as preliminary. Find a working route or test specific functions before assigning this platform.")
        entries.append(dict(id=key, name=name, category=category, origins=lead["origins"], identity=identity, assessment=attempt))
    for table in ("decisions", "canonical", "machines"):
        stale = review[table].keys() - origin_groups.keys()
        if stale:
            raise ValueError(f"Unused {table} entries: {sorted(stale)}")
    entries.sort(key=lambda r: r["id"].casefold())
    counts = Counter(o["source"] for r in entries for o in r["origins"])
    for profile, metrics in baseline["profiles"].items():
        if counts[profile] != metrics["pending"] + metrics["ambiguous"]:
            raise ValueError(f"Missing or duplicated unresolved keys for {profile}")
    return {"scope": "Named discovery-backlog items plus unreviewed Batocera definitions and unresolved ES-DE profile keys in the committed import baselines.",
            "sources": {s["id"]: {k: s[k] for k in ("revision","sha256","path")} for s in read_json("sources.lock.json") if s["id"] in counts},
            "mame_evidence": machines,
            "counts": {"records": len(entries), "origins": dict(sorted(counts.items())),
                       "identity": dict(Counter(r["identity"]["status"] for r in entries)),
                       "outcomes": dict(Counter(r["assessment"]["outcome"] for r in entries))},
            "records": entries}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--machine-evidence", action="store_true", help="reproduce the pinned MAME listxml projection")
    args = parser.parse_args()
    print(json.dumps(read_machine_evidence() if args.machine_evidence else build_audit(), ensure_ascii=False, indent=2))
