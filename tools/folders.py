"""Create mapped staging folders or explicitly relocate selected whole directories."""

import argparse
import json
import sys
from pathlib import Path

from ._shared.catalog import DATA, digest, read_json
from .arcade_plan import directory_name


def folder_layout(profile):
    if not isinstance(profile, dict) or profile.get("format") != "retro-system-mapper/folders-v1":
        raise ValueError("Expected a v1 folder mapping exported from Mapping settings.")
    devices = profile.get("devices")
    known_models = {model["id"] for model in read_json("handheld-models.json")["models"]}
    inventory = {d["id"]: d for d in read_json("devices.json")}
    if (
        not isinstance(devices, list)
        or not all(isinstance(d, str) and d in known_models for d in devices)
        or len(devices) != len(set(devices))
    ):
        raise ValueError("The profile has unknown or duplicate device IDs.")
    catalog = {e["id"] for e in read_json("catalog.json")}
    aliases = {}
    for folder, row in read_json("imports/esde-directories.json")["folders"].items():
        route = row["profiles"].get("esde-android", {})
        if len(row["candidates"]) == 1 and route.get("listed") and route["path"] == "%ROMPATH%/" + folder:
            aliases.setdefault(row["candidates"][0], []).append(folder)

    systems = profile.get("systems")
    if not isinstance(systems, dict) or systems.keys() - catalog:
        raise ValueError("The mapping contains missing or unrecognized system data.")
    layout = {}
    used = set()
    roles = {
        "primary",
        "secondary",
        "selected",
        "equivalent",
        "mode",
        "remap",
        "limited",
        "inferred",
        "lead",
        "control_gap",
    }
    for system, row in systems.items():
        targets = row.get("targets") if isinstance(row, dict) else None
        if not isinstance(targets, dict) or targets.keys() - set(devices):
            raise ValueError(f"Invalid targets for {system}.")
        for device, role in targets.items():
            if not isinstance(role, str) or role not in roles:
                raise ValueError(f"Invalid placement for {system} on {device}.")
            entry = inventory.get(device, {})
            name = entry.get("rom_folders", {}).get(system)
            basis = "device folder"
            if not name:
                options = aliases.get(system, [])
                if entry.get("frontend") == "ES-DE" and entry.get("os") == "Android" and len(options) == 1:
                    name, basis = options[0], "ES-DE folder"
                else:
                    name, basis = system, "canonical staging name"
            destination = Path(directory_name(device), directory_name(name))
            identity = str(destination).casefold()
            if identity in used:
                raise ValueError(f"Multiple assignments resolve to {destination}.")
            used.add(identity)
            layout[system, device] = destination, basis
    return layout


def check_directory(path):
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        raise ValueError(f"Expected an ordinary directory at {path}.")


def prepare_moves(bindings, device, layout, output):
    moves = []
    for system, folder in bindings:
        matches = [d for s, d in layout if s == system and (device is None or d == device)]
        if len(matches) != 1:
            raise ValueError(f"{system} has {len(matches)} matching targets. Choose one mapped --device.")
        source = Path(folder).expanduser()
        check_directory(source)
        source = source.resolve(strict=True)
        target = output / layout[system, matches[0]][0]
        for prior, dest in moves:
            if prior == source or prior in source.parents or source in prior.parents or dest == target:
                raise ValueError(f"Overlapping source or repeated destination for {source}.")
        check_directory(target.parent)
        check_directory(target)
        if target.exists() and any(target.iterdir()):
            raise ValueError(f"Destination already contains entries: {target}")
        ancestor = next(p for p in (target, *target.parents) if p.exists())
        if source.stat().st_dev != ancestor.stat().st_dev:
            raise ValueError(f"Whole-folder moves require the same filesystem: {source} and {target}")
        moves.append((source, target))
    for source, _ in moves:
        for _, target in moves:
            if source == target or source in target.parents or target in source.parents:
                raise ValueError(f"Source and destination trees overlap: {source} and {target}")
    return moves


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--create-folders", action="store_true", help="Build an empty device/system tree")
    modes.add_argument(
        "--move-folders",
        "--reorganize-folders",
        action="store_true",
        help="Move explicitly named complete source directories",
    )
    parser.add_argument("--profile", type=Path, required=True, help="Web UI mapping export")
    parser.add_argument("--output", type=Path, required=True, help="Device-specific staging root")
    parser.add_argument("--from-folder", nargs=2, action="append", default=[], metavar=("SYSTEM_ID", "PATH"))
    parser.add_argument("--device", help="Select one mapped device for a whole-folder move")
    parser.add_argument("--apply", action="store_true", help="Perform the previewed type of operation")
    args = parser.parse_args(argv)
    if args.create_folders and (args.from_folder or args.device):
        parser.error("--from-folder and --device belong to --move-folders")
    if args.move_folders and not args.from_folder:
        parser.error("--move-folders needs --from-folder SYSTEM_ID PATH")
    try:
        profile = json.loads(args.profile.read_text(encoding="utf-8"))
        layout = folder_layout(profile)
        if profile.get("catalog_sha256") != digest((DATA / "catalog.json").read_bytes()):
            print(
                "Catalog revision differs from the export. Using its saved assignments and current folder names.",
                file=sys.stderr,
            )
        root = args.output.expanduser()
        check_directory(root)
        root = root.resolve()
        if args.move_folders:
            moves = prepare_moves(args.from_folder, args.device, layout, root)
            for source, target in moves:
                print(f"{'Move' if args.apply else 'Would move'} {source} -> {target}", flush=True)
                if args.apply:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    # Rename whole directories. A rename cannot merge into a populated directory.
                    source.rename(target)
        else:
            paths = {Path(d): "device" for d in profile["devices"]}
            paths.update({path: basis for path, basis in layout.values()})
            for path in sorted(paths):
                check_directory(root / path)
            for path, basis in sorted(paths.items()):
                dest = root / path
                action = "Exists" if dest.is_dir() else "Create" if args.apply else "Would create"
                print(f"{action} {dest} ({basis})")
                if args.apply:
                    dest.mkdir(parents=True, exist_ok=True)
            unplaced = sum(not row["targets"] for row in profile["systems"].values())
            print(f"{len(layout)} system/device placements, {unplaced} systems without a destination.")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Folder operation stopped: {error}\n")


if __name__ == "__main__":
    main()
