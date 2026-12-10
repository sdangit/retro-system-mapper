"""Copy one release per MAME family from an already sorted fully non-merged CubeXX collection."""

import argparse
import re
import subprocess
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

from .arcade_1g1r import select
from .arcade_organize import export_parents, scan, writer_lock

FOLDERS = ("MAME", "VARCADE")


def read_machines(stream):
    # Full listxml is large. Retain only the fields used for family selection.
    events = ET.iterparse(stream, events=("start", "end"))
    _, root = next(events)
    if root.tag != "mame" or not root.get("build"):
        raise ValueError("Expected MAME -listxml output with a build version")
    games = {}
    for event, machine in events:
        if event == "end" and machine.tag == "machine":
            entry = ET.Element("machine", machine.attrib.copy())
            for key in ("description", "manufacturer", "driver"):
                child = machine.find(key)
                if child is not None:
                    entry.append(child)
            games[entry.attrib["name"]] = entry
            root.remove(machine)
    return root.attrib["build"].split()[0], games


def plan(source, games, preferred=()):
    if not any((source / folder).is_dir() for folder in FOLDERS):
        raise ValueError("Expected a CubeXX-sorted collection containing MAME/ or VARCADE/")
    archives, _ = scan(source, FOLDERS)
    paths = {}
    for name, locations in archives.items():
        for folder in FOLDERS:
            if folder in locations:
                if name in paths:
                    raise ValueError(f"Archive is in both CubeXX folders: {name}")
                paths[name] = f"{folder}/{locations[folder]}"
    families, choices, _ = select(games, preferred, available=paths, check_display=False)
    copies = [(paths[name], paths[name]) for name in sorted(choices.values())]
    return dict(copies=copies, folders={f: f for f in FOLDERS}), families, choices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Pleasuredome non-merged machine ROM folder")
    parser.add_argument("--output", type=Path, required=True, help="Separate curated collection")
    parser.add_argument("--prefer-set", action="append", default=[], metavar="SHORTNAME")
    parser.add_argument("--explain", action="append", default=[], metavar="SHORTNAME")
    parser.add_argument("--apply", action="store_true", help="Copy and verify; default is a preview")
    args = parser.parse_args()
    source, dest = args.source.resolve(), args.output.resolve()
    try:
        if source == dest or source in dest.parents or dest in source.parents:
            raise ValueError("Choose a destination separate from the source collection")
        with subprocess.Popen(["mame", "-noreadconfig", "-listxml"], stdout=subprocess.PIPE) as proc:
            with proc.stdout as stream:
                version, games = read_machines(stream)
            if proc.wait():
                raise ValueError("MAME could not generate its machine list")
        match = re.fullmatch(r"MAME ([\d.]+) ROMs \(([^)]+)\)", source.name)
        if match and (match[1] != version or match[2] not in ("non-merged", "fully non-merged")):
            raise ValueError(f"Expected a fully non-merged source matching installed MAME {version}")
        manifest, families, choices = plan(source, games, args.prefer_set)
        counts = Counter(Path(path).parent.name for path, _ in manifest["copies"])
        print(
            f"MAME {version}: {len(choices)} families selected, "
            f"{counts['MAME']} in MAME/ and {counts['VARCADE']} in VARCADE/.",
            flush=True,
        )
        for name in args.explain:
            family = next((f for f, names in families.items() if name in names), None)
            if family is None:
                raise ValueError(f"Unknown or unavailable shortname: {name}")
            chosen = choices.get(family)
            title = (
                f"{chosen}.zip — {games[chosen].findtext('description')}" if chosen else "no eligible release"
            )
            print(f"{family}: {len(families[family])} available variants → {title}")
        if args.apply:
            dest.mkdir(parents=True, exist_ok=True)
            with writer_lock(dest):
                copied = export_parents(source, dest, manifest)
            print(f"Copied {copied} archives; verified {len(choices) - copied} existing copies.")
    except (KeyError, OSError, ValueError, ET.ParseError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
