"""Print a read-only handheld placement plan for an FBNeo or MAME set directory."""

import argparse
import json
import os
import subprocess
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from tools.mapping import mapping_review

from ._shared import arcade_sets
from ._shared.catalog import ROOT, read_json
from ._shared.criteria import criteria_data
from .inventory import METADATA, SKIP_DIRS

LAYOUTS = ("horizontal", "vertical")
EXTRAS = SKIP_DIRS | {"samples", "artwork", "cheat", "cheats", "snap", "snapshots", "hash"}


def directory_name(name):
    """Accept one literal portable directory name inside the target's ROM root."""
    if (
        not name
        or name.endswith((" ", "."))
        or name.startswith(".")
        or any(c in '/\\:*?"<>|' or ord(c) < 32 for c in name)
    ):
        raise ValueError(f"Expected one ROM folder name, got {name!r}")
    return name


def device_arcade_folder(device, catalog, layout):
    if layout == "vertical" and device.get("vertical_arcade_folder"):
        return directory_name(device["vertical_arcade_folder"])
    return device.get("rom_folders", {}).get("set." + catalog)


def recommend(catalog, device_choices, folder_choices):
    devices = {d["id"]: d for d in read_json("devices.json") if d["role"] == "owned"}
    keys = {layout: f"arcade.{catalog}-{layout}" for layout in LAYOUTS}
    rows = [r for r in mapping_review()["records"] if r["entity"] in keys.values()]
    facts = criteria_data({"records": rows}, list(devices.values()))
    result = subprocess.run(
        ["node", str(ROOT / "web" / "placement-ranking.js"), "--allow-different"],
        input=json.dumps(facts),
        capture_output=True,
        check=True,
        text=True,
    )
    ranked = json.loads(result.stdout)
    targets = {}
    for layout, key in keys.items():
        row = ranked[key][0]
        winners = sorted(row["leaders"])
        ident = device_choices.get(layout)
        if ident:
            if ident not in facts[key]["devices"] or facts[key]["devices"][ident]["limit"]:
                raise ValueError(f"{ident!r} is outside the eligible owned handhelds for {key}")
        elif len(winners) == 1:
            ident = winners[0]
        folder = folder_choices.get(layout)
        device = devices.get(ident, {})
        if folder is not None:
            folder, status = directory_name(folder), "user_folder"
        elif known := device_arcade_folder(device, catalog, layout):
            folder, status = directory_name(known), "recorded_device_folder"
        elif device.get("frontend") == "ES-DE":
            folder, status = catalog, "suggested_esde_folder"
        else:
            status = "needs_device_folder"
        targets[layout] = dict(
            device=ident,
            display_leaders=winners,
            folder=folder,
            folder_status=status,
            reason=row["reasons"].get(ident, row["outside"] or "Choose a display leader."),
        )
    return targets


def archive_paths(root):
    """Index archive names without opening archives or following links."""

    def onerror(error):
        raise error

    if not root.is_dir():
        raise ValueError(f"Archive directory does not exist: {root}")
    paths = defaultdict(list)
    skipped = Counter()
    for directory, dirs, names in os.walk(root, onerror=onerror, followlinks=False):
        current = Path(directory)
        allowed = []
        for name in sorted(dirs):
            if name.startswith(".") or name.casefold() in EXTRAS or (current / name).is_symlink():
                skipped["hidden_metadata_or_link_directories"] += 1
            else:
                allowed.append(name)
        dirs[:] = allowed
        for name in sorted(names):
            path = current / name
            if (
                name.startswith(".")
                or name.casefold() in METADATA
                or path.suffix.casefold() not in (".zip", ".7z")
            ):
                skipped["other_files"] += 1
                continue
            if path.is_symlink() or not path.is_file():
                skipped["linked_or_special_archives"] += 1
                continue
            paths[path.stem.casefold()].append(path.relative_to(root).as_posix())
    return paths, dict(skipped)


def closure(root, dependencies):
    """Follow both direct and pre-expanded edges, rejecting cycles."""
    complete, visiting = set(), set()

    def walk(key):
        if key in visiting:
            raise ValueError(f"Dependency cycle through {key}")
        if key in complete:
            return
        visiting.add(key)
        for dep in dependencies.get(key, []):
            walk(dep)
        visiting.remove(key)
        complete.add(key)

    walk(root)
    return complete - {root}


def plan(root, catalog, snapshot, targets, packaging=None):
    paths, skipped = archive_paths(root)
    classify = arcade_sets.fbneo_layout if catalog == "fbneo" else arcade_sets.mame_machine_layout
    layouts = {name: classify(group["displays"]) for group in snapshot["groups"] for name in group["sets"]}
    packaging = arcade_sets.archive_packaging(root, catalog, packaging)
    dependencies, external, _ = arcade_sets.packaged_dependencies(snapshot, packaging, paths)
    support = set(snapshot["bios_sets"]) | set(snapshot["device_sets"])
    for deps in dependencies.values():
        support.update(dep for dep in deps if dep not in layouts)
    games = {layout: [] for layout in LAYOUTS}
    required_sets = {layout: set() for layout in LAYOUTS}
    reviews = []
    for key, matches in sorted(paths.items()):
        if len(matches) != 1:
            reviews.append(dict(set=key, issue="ambiguous_archive", paths=matches))
            continue
        if key in support:
            continue
        if key not in layouts:
            reviews.append(dict(set=key, issue="unknown_shortname", paths=matches))
            continue
        layout = layouts[key]
        if layout is None:
            reviews.append(dict(set=key, issue="special_or_unknown_display", paths=matches))
            continue
        try:
            deps = closure(key, dependencies)
        except ValueError as err:
            reviews.append(dict(set=key, issue="dependency_cycle", paths=matches, detail=str(err)))
            continue
        missing = sorted(dep for dep in deps if dep not in paths)
        ambiguous = sorted(dep for dep in deps if len(paths.get(dep, [])) > 1)
        other_media = sorted((deps | {key}) & external)
        if missing or ambiguous or other_media:
            reviews.append(
                dict(
                    set=key,
                    layout=layout,
                    issue="dependency_review",
                    missing=missing,
                    ambiguous=ambiguous,
                    other_media=other_media,
                    paths=matches,
                )
            )
            continue
        games[layout].append(dict(set=key, requires=sorted(deps)))
        required_sets[layout].update(deps | {key})

    destinations = {}
    groups = {}
    for layout in LAYOUTS:
        target = targets[layout]
        archives = {key: paths[key][0] for key in sorted(required_sets[layout])}
        groups[layout] = dict(target=target, games=games[layout], archives=archives)
        device, folder = target["device"], target["folder"]
        if not device or not folder:
            continue
        folder = directory_name(folder)
        dest_key = device, unicodedata.normalize("NFC", folder.casefold())
        dest = destinations.setdefault(dest_key, dict(device=device, folder=folder, archives={}))
        if dest["folder"] != folder:
            raise ValueError(
                f"Conflicting names for the same device folder: {dest['folder']!r} and {folder!r}"
            )
        for key, source in archives.items():
            dest["archives"][key + Path(source).suffix.lower()] = source
    return dict(
        source_root=str(root.absolute()),
        catalog=catalog,
        packaging=packaging,
        version=snapshot["version"],
        sha256=snapshot["sha256"],
        criteria="Display fit, upright handheld, default owned collection",
        geometry_basis=(
            "FBNeo DAT screen type, orientation and declared display aspect."
            if catalog == "fbneo"
            else "MAME screen-type assumptions: CRT rotation or LCD/SVG dimensions after rotation."
        ),
        verification="Archive filenames only. Merged or renamed sets, internal files, checksums and emulator compatibility require separate verification.",
        scanned_archives=sum(map(len, paths.values())),
        skipped=skipped,
        groups=groups,
        support_archives={k: paths[k] for k in sorted(support & paths.keys())},
        destinations=list(destinations.values()),
        review=reviews,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Local directory of arcade archives")
    parser.add_argument("--catalog", choices=["fbneo", "mame"], default="fbneo")
    parser.add_argument(
        "--packaging", choices=arcade_sets.MAME_PACKAGING, help="Override the MAME archive packaging"
    )
    for layout in LAYOUTS:
        parser.add_argument(
            f"--{layout}-device", metavar="ID", help=f"Override the owned handheld for {layout} games"
        )
        parser.add_argument(
            f"--{layout}-folder", metavar="NAME", help="Folder name relative to that handheld's ROM root"
        )
    args = parser.parse_args()
    devices = {k: getattr(args, k + "_device") for k in LAYOUTS}
    folders = {k: getattr(args, k + "_folder") for k in LAYOUTS}
    try:
        snapshot = (
            read_json("imports/mame-machines.json")
            if args.catalog == "mame"
            else read_json("imports/arcade-displays.json")["fbneo"]
        )
        targets = recommend(args.catalog, devices, folders)
        result = plan(args.path.expanduser(), args.catalog, snapshot, targets, args.packaging)
    except (ValueError, OSError, subprocess.CalledProcessError) as err:
        parser.exit(1, f"Could not build plan: {err}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
