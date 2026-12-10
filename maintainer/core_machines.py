"""Index software-bearing machines in the pinned full Libretro MAME driver list."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from xml.etree import ElementTree

from tools._shared.catalog import DATA, read_json

REVISION = "cbcc82810e126c0fdb6fbae4ecef66bf71ff3dde"
REGISTRY = f"https://github.com/libretro/mame/blob/{REVISION}/src/mame/mame.lst"
REGISTRY_SHA256 = "7b8608b5d88f2a381158f7f94beb8e39ee2f4b3bcb52239092f1b619ea1cb983"


def build(registry, machine_xml):
    raw = registry.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REGISTRY_SHA256:
        raise ValueError("Unexpected Libretro MAME driver registry revision")
    registered = set()
    for line in raw.decode().splitlines():
        name = line.partition("//")[0].strip()
        if re.fullmatch(r"[a-z0-9_]+", name):
            registered.add(name)
    review = read_json("discovery-review.json")
    catalog_by_machine = {}
    for key, system in review["canonical"].items():
        if key in review["machines"]:
            catalog_by_machine.setdefault(review["machines"][key], set()).add(system)
    for system, obs in read_json("display-observations.json")["systems"].items():
        if obs.get("sample"):
            catalog_by_machine.setdefault(obs["sample"]["machine"], set()).add(system)
    machines = {}
    events = ElementTree.iterparse(machine_xml, events=("start", "end"))
    _, root = next(events)
    version = root.get("build", "")
    if not version.startswith("0.289 "):
        raise ValueError(f"Expected MAME 0.289 listxml, found {version}")
    for event, node in events:
        if event != "end" or node.tag != "machine":
            continue
        key = node.get("name")
        if key in registered and node.get("isdevice") != "yes" and node.get("isbios") != "yes":
            lists = sorted(
                {row.get("name") for row in node.findall("softwarelist") if row.get("status") == "original"}
            )
            if lists:
                machine = dict(
                    name=node.findtext("description"),
                    driver=node.get("sourcefile"),
                    driver_status=node.find("driver").get("status"),
                    software_lists=lists,
                )
                if node.get("cloneof"):
                    machine["parent"] = node.get("cloneof")
                if key in catalog_by_machine:
                    machine["catalog_samples"] = sorted(catalog_by_machine[key])
                machines[key] = machine
        root.clear()
    return dict(
        registry=REGISTRY,
        registry_sha256=REGISTRY_SHA256,
        metadata_build=version,
        scope="Full Libretro MAME driver names with original software lists in MAME 0.289. "
        "Machine variants retain their parent. Software lists and driver status describe the reference MAME build.",
        machines=dict(sorted(machines.items())),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", type=Path)
    parser.add_argument("machine_xml", type=Path)
    args = parser.parse_args()
    result = build(args.registry, args.machine_xml)
    (DATA / "imports/libretro-mame-machines.json").write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
