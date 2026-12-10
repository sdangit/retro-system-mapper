"""Reproduce the discovery review and its pinned MAME machine evidence."""

import json
import subprocess
from argparse import ArgumentParser
from hashlib import sha256
from xml.etree import ElementTree

from tools._shared.catalog import read_json
from tools._shared.discovery_audit import build_audit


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
            "description": node.findtext("description"),
            "manufacturer": node.findtext("manufacturer"),
            "driver_status": driver.get("status"),
            "emulation": driver.get("emulation"),
            "displays": [
                {
                    field: display.get(field)
                    for field in ("type", "rotate", "width", "height")
                    if display.get(field)
                }
                for display in node.findall("display")
            ],
            "controls": sorted({control.get("type") for control in node.findall("input/control")}),
        }
    if set(keys) != machines.keys():
        raise ValueError(f"Missing requested machines: {set(keys) - machines.keys()}")
    return {
        "command": command,
        "build": root.get("build"),
        "raw_sha256": sha256(raw).hexdigest(),
        "machines": machines,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--machine-evidence", action="store_true", help="reproduce the pinned MAME listxml projection"
    )
    args = parser.parse_args()
    print(
        json.dumps(
            read_machine_evidence() if args.machine_evidence else build_audit(), ensure_ascii=False, indent=2
        )
    )
