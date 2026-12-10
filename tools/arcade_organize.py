"""Sort intact arcade archives into horizontal/ and vertical/. Defaults to a dry run."""

import argparse
import ctypes
import errno
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
from collections import Counter, defaultdict
from contextlib import contextmanager, nullcontext
from pathlib import Path
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree as XML
from zipfile import BadZipFile, ZipFile

from ._shared.arcade_sets import (
    MAME_PACKAGING,
    archive_packaging,
    inventory,
    mame_machine_layout,
    packaged_dependencies,
)
from ._shared.catalog import read_json
from .arcade_plan import LAYOUTS, closure, device_arcade_folder


def orientation(displays):
    if len(displays) != 1:
        return None
    screen = displays[0]
    direction = screen["orientation"]
    if direction not in LAYOUTS:
        return None
    if screen["dar"]:
        w, h = map(int, screen["dar"].split(":"))
        if w == h or (w > h) != (direction == "horizontal"):
            return None
    return direction


def reservation(target):
    return ".retro-system-mapper-reserved-" + target.name


def is_reservation(target):
    return target.is_symlink() and os.readlink(target) == reservation(target)


@contextmanager
def writer_lock(root):
    # A persistent lock file avoids separate locks on a deleted and recreated inode.
    if os.name == "nt":
        yield
        return
    import fcntl

    fd = os.open(root / ".arcade-organize.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("Unexpected organizer lock file type")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def scan(root, folders=LAYOUTS):
    by_set = defaultdict(dict)
    companions = set()
    for folder in ("", *folders):
        directory = root / folder
        if directory.is_symlink():
            raise ValueError(f"Linked directory: {directory}")
        if folder and not directory.exists():
            continue
        for item in os.scandir(directory):
            path = Path(item.name)
            if item.name.startswith(".") or (not folder and item.name in folders):
                continue
            if item.is_symlink() and is_reservation(Path(item.path)):
                continue
            if item.is_dir(follow_symlinks=False) or item.is_symlink():
                companions.add(path.stem.casefold() if item.is_symlink() else item.name.casefold())
            if path.suffix.casefold() not in (".zip", ".7z") or not item.is_file(follow_symlinks=False):
                continue
            locations = by_set[path.stem.casefold()]
            if folder in locations or (locations and item.name not in locations.values()):
                raise ValueError(f"Ambiguous archives for {path.stem}: {locations}, {item.path}")
            locations[folder] = item.name
    return by_set, companions


def matches_machine(path, machine):
    # Compare ZIP directory CRCs and sizes. The archive payload stays compressed.
    roms = [r for r in machine.findall("rom") if r.get("crc") and r.get("status") != "nodump"]

    def fingerprint(rom):
        return int(rom.get("crc"), 16), int(rom.get("size"))

    known = {fingerprint(r) for r in roms}
    distinctive = {fingerprint(r) for r in roms if not r.get("merge")}
    try:
        with ZipFile(path) as archive:
            members = {(r.CRC, r.file_size) for r in archive.infolist() if not r.is_dir()}
    except BadZipFile:
        return False
    return bool(distinctive and distinctive <= members <= known)


def mame_matches(root, files, candidates, mame):
    groups = {key: group for group in mame["groups"] for key in group["sets"]}
    keys = sorted(
        k for k in candidates & groups.keys() if next(iter(files[k].values())).lower().endswith(".zip")
    )
    result = {}
    for i in range(0, len(keys), 100):
        batch = keys[i : i + 100]
        raw = subprocess.check_output(["mame", "-noreadconfig", "-listxml", *batch])
        xml = XML.fromstring(raw)
        if xml.get("build") != mame["version"]:
            raise ValueError(f"Fingerprint lookup requires MAME {mame['version']}")
        machines = {m.attrib["name"]: m for m in xml.findall("machine")}
        for key in batch:
            locations = files[key]
            folder = "" if "" in locations else next(iter(sorted(locations)))
            if matches_machine(root / folder / locations[folder], machines[key]):
                result[key] = groups[key]["displays"]
    return result


def plan(
    root,
    snapshot,
    catalog,
    alternate_dependencies=None,
    legacy=None,
    mame=None,
    parents_only=False,
    cubexx=False,
    packaging=None,
):
    folders = {layout: layout for layout in LAYOUTS}
    if cubexx:
        device = next(d for d in read_json("devices.json") if d["id"] == "cube-xx")
        folders = {layout: device_arcade_folder(device, catalog, layout) for layout in LAYOUTS}
    files, companions = scan(root, tuple(dict.fromkeys((*LAYOUTS, *folders.values()))))
    classify = mame_machine_layout if catalog == "mame" else orientation
    layouts = {}
    display_review = {}
    for group in snapshot["groups"]:
        screens = group["displays"]
        layout = classify(screens)
        layouts.update(dict.fromkeys(group["sets"], layout))
        if layout is None and catalog == "mame":
            if not screens:
                reason = "No declared screen"
            elif len(screens) > 1:
                reason = "Multiple screens with unknown combined layout"
            else:
                reason = "Single screen with undetermined orientation"
            display_review.update(dict.fromkeys(group["sets"], reason))
    parents = set(snapshot["parent_sets"]) if parents_only else set()
    support = set(snapshot["bios_sets"]) | set(snapshot["device_sets"])
    packaging = archive_packaging(root, catalog, packaging)
    dependencies, external, owners = packaged_dependencies(snapshot, packaging, files)
    companions.update(owners[key] for key in owners.keys() & companions)
    historical = {}
    for key, record in (legacy or {}).get("sets", {}).items():
        if key in files and key not in layouts and key not in support:
            layouts[key] = orientation(record["displays"])
            dependencies[key] = record["dependencies"]
            historical[key] = record["source"]
            if record.get("is_parent"):
                parents.add(key)
            if record["external"]:
                external.add(key)
    verified = {}
    if mame:
        verified = mame_matches(root, files, files.keys() - layouts.keys() - support, mame)
        for key, displays in verified.items():
            layouts[key] = orientation(displays)
            dependencies[key] = mame["dependencies"].get(key, [])
        if parents_only:
            parents.update(verified.keys() & set(mame["parent_sets"]))
        external.update(set(verified) & set(mame["unresolved_dependencies"]))
    needed = defaultdict(set)
    ready, review, warnings, undetermined = {}, {}, {}, {}
    skipped_clones = []
    vertical_sets = []
    for key in sorted(files.keys() - support):
        if parents_only and key in layouts and key not in parents:
            skipped_clones.append(key)
            continue
        if layouts.get(key) == "vertical":
            vertical_sets.append(key)
        deps = closure(key, dependencies) - {key}
        reason = ""
        if key not in layouts:
            reason = "Unmatched shortname"
            # A corresponding MAME record can identify archives to preserve beside
            # an unmatched FBNeo set. It cannot establish the FBNeo presentation.
            deps.update((alternate_dependencies or {}).get(key, []))
        elif not layouts[key] and not (cubexx and catalog == "mame"):
            reason = display_review.get(key, "Ambiguous or multiple displays")
        elif ({key} | deps) & companions or (
            ({key} | deps) & external and companions & {"samples", "chd", "chds", "roms"}
        ):
            reason = "Companion directory or linked path needs review"
        if parents_only and not reason and (absent := deps.difference(files)):
            reason = "Missing dependency: " + ", ".join(sorted(absent))
        if reason:
            review[key] = reason
            if parents_only:
                continue
            for folder in files[key]:
                for dep in deps & files.keys():
                    needed[dep].add(folder)
            continue
        notes = []
        missing = deps.difference(files)
        if missing:
            notes.append("Referenced archive absent: " + ", ".join(sorted(missing)))
        if ({key} | deps) & external:
            notes.append("DAT flags external media or an unresolved reference. Availability is unverified.")
        if notes:
            warnings[key] = notes
        ready[key] = layouts[key] or "undetermined"
        if not layouts[key]:
            undetermined[key] = display_review[key]
        folder = folders[layouts[key] or "horizontal"]
        for member in deps | {key}:
            needed[member].add(folder)

    if parents_only:
        copies = []
        for key, required_folders in sorted(needed.items()):
            locations = files[key]
            for folder in sorted(required_folders):
                origin = folder if folder in locations else next(iter(sorted(locations)))
                name = locations[origin]
                copies.append([(Path(origin) / name).as_posix(), f"{folder}/{name}"])
        return dict(
            root=str(root),
            catalog=catalog,
            version=snapshot["version"],
            dat_sha256=snapshot["sha256"],
            selection="DAT parents only",
            packaging=packaging,
            folders=folders,
            games=dict(Counter(ready.values())),
            selected=ready,
            undetermined=undetermined,
            vertical_sets=vertical_sets,
            skipped_clones=skipped_clones,
            review=review,
            warnings=warnings,
            copies=copies,
            historical_matches=historical,
            mame_matches=sorted(verified),
        )

    moves, copies, verify = [], [], []
    for key, locations in sorted(files.items()):
        wanted = needed[key]
        if key in support or key in review:
            wanted.update(locations)
        home = folders[layouts[key] or "horizontal"] if key in ready else None
        filename = next(iter(locations.values()))
        source_folder = "" if "" in locations else next(iter(sorted(locations)))
        source = Path(source_folder, filename).as_posix()
        move = home and source_folder not in wanted and home not in locations
        if (
            catalog == "fbneo"
            and not cubexx
            and home
            and "" in locations
            and "" not in wanted
            and home in locations
        ):
            raise ValueError(f"Both source and destination exist: {source}, {home}/{filename}")
        if catalog == "fbneo" and not cubexx and home and source_folder and not set(locations) <= wanted:
            raise ValueError(f"Archive in unexpected orientation folder: {key}, {locations}")
        for folder in sorted(wanted):
            if move and folder == home:
                moves.append([source, f"{home}/{filename}"])
            elif folder not in locations:
                copies.append([source, (Path(folder) / filename).as_posix()])
            elif folder != source_folder:
                verify.append([source, (Path(folder) / filename).as_posix()])
        for extra in sorted(set(locations) - wanted - {source_folder}):
            verify.append([source, (Path(extra) / filename).as_posix()])
    return dict(
        root=str(root),
        catalog=catalog,
        version=snapshot["version"],
        dat_sha256=snapshot["sha256"],
        mame_matches=sorted(verified),
        mame_version=mame["version"] if mame else None,
        historical_matches=historical,
        historical_sources=(legacy or {}).get("sources", {}),
        folders=folders,
        packaging=packaging,
        games=dict(Counter(ready.values())),
        selected=ready,
        undetermined=undetermined,
        vertical_sets=vertical_sets,
        review=review,
        warnings=warnings,
        support=sorted(files.keys() & support),
        scanned_archives=sum(map(len, files.values())),
        moves=moves,
        copies=copies,
        verify_identical=verify,
    )


def rename_exclusive(source, target):
    # Plain POSIX rename can silently overwrite an archive introduced after the scan.
    if os.name == "nt":
        return os.rename(source, target)
    libc = ctypes.CDLL(None, use_errno=True)
    error = errno.ENOTSUP
    if not is_reservation(target):
        if sys.platform == "darwin":
            result = libc.renamex_np(os.fsencode(source), os.fsencode(target), 4)  # RENAME_EXCL
        elif sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
            result = libc.renameat2(
                -100, os.fsencode(source), -100, os.fsencode(target), 1
            )  # RENAME_NOREPLACE
        else:
            result = None
        if result == 0:
            return
        if result is not None:
            error = ctypes.get_errno()
        if error not in (errno.ENOTSUP, errno.EOPNOTSUPP, errno.ENOSYS):
            raise OSError(error, os.strerror(error), str(target))
        # SMB may reject exclusive rename. Symlink creation reserves a previously
        # absent name atomically. Other organizers hold off under the writer lock.
        os.symlink(reservation(target), target)
    try:
        if not is_reservation(target):
            raise FileExistsError(f"Destination reservation changed: {target}")
        os.replace(source, target)
    finally:
        if is_reservation(target):
            target.unlink()


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.digest()


def check_file(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"Expected a regular archive: {path}")


def copy_verified(a, b):
    with NamedTemporaryFile(dir=b.parent, prefix=".arcade-copy-", delete=False) as f:
        tmp = Path(f.name)
    try:
        shutil.copy2(a, tmp)
        if digest(a) != digest(tmp):
            raise OSError(f"Copy verification failed: {b}")
        rename_exclusive(tmp, b)
    finally:
        tmp.unlink(missing_ok=True)


def export_parents(root, destination, manifest):
    # Review all existing archives before copying, including leftovers from a full set.
    expected = {relative for _, relative in manifest["copies"]}
    folders = manifest["folders"].values() if "folders" in manifest else LAYOUTS
    existing, _ = scan(destination, folders)
    for locations in existing.values():
        for folder, filename in locations.items():
            relative = (Path(folder) / filename).as_posix()
            if relative not in expected:
                raise ValueError(f"Unexpected archive in export destination: {relative}")
    for folder in folders:
        (destination / folder).mkdir(exist_ok=True)
    pending = []
    for source, target in manifest["copies"]:
        a, b = root / source, destination / target
        check_file(a)
        if os.path.lexists(b) and not is_reservation(b):
            check_file(b)
            if digest(a) != digest(b):
                raise ValueError(f"Export destination contains a different archive: {b}")
        else:
            pending.append((a, b))
    for a, b in pending:
        copy_verified(a, b)
    return len(pending)


def apply(root, manifest):
    def paths(pair):
        return root / pair[0], root / pair[1]

    folders = manifest["folders"].values() if "folders" in manifest else LAYOUTS
    for folder in folders:
        dest = root / folder
        if dest.is_symlink():
            raise ValueError(f"Linked destination: {dest}")
        dest.mkdir(exist_ok=True)
    for pair in manifest["verify_identical"]:
        a, b = paths(pair)
        check_file(a)
        check_file(b)
        if digest(a) != digest(b):
            raise ValueError(f"Conflicting copies: {a}, {b}")
    for pair in manifest["copies"] + manifest["moves"]:
        a, b = paths(pair)
        check_file(a)
        if os.path.lexists(b) and not is_reservation(b):
            raise FileExistsError(f"Destination already exists: {b}")
    # Complete all replicated dependencies before moving their source archives.
    for pair in manifest["copies"]:
        a, b = paths(pair)
        copy_verified(a, b)
    for count, (a, b) in enumerate(manifest["moves"], 1):
        rename_exclusive(root / a, root / b)
        if count % 1000 == 0:
            print(f"Moved {count}/{len(manifest['moves'])} archives.", flush=True)


def print_vertical(manifest):
    for name in manifest["vertical_sets"]:
        print(name)


def write_manifest(path, manifest):
    with path.open("x", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--catalog", choices=("fbneo", "mame"), required=True)
    parser.add_argument(
        "--packaging",
        choices=MAME_PACKAGING,
        help="Override MAME packaging. Fully non-merged embeds BIOS and device ROMs as well as parent ROMs.",
    )
    parser.add_argument(
        "--dat", type=Path, help="Matching FBNeo arcade DAT or MAME listxml instead of the pinned snapshot"
    )
    parser.add_argument("--manifest", type=Path, help="Write the exact planned paths to a new JSON file")
    parser.add_argument(
        "--cubexx", action="store_true", help="Use RG CubeXX stock folder names (MAME or FBNEO, and VARCADE)"
    )
    parser.add_argument(
        "--verify-mame",
        action="store_true",
        help="For FBNeo shortnames missing from its DATs, check ZIP member CRCs and sizes against the pinned MAME version installed locally",
    )
    parser.add_argument(
        "--copy-parents-to",
        type=Path,
        metavar="DIR",
        help="Export only DAT parent games and required archives to a separate directory",
    )
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--apply", action="store_true", help="Perform the plan and verify the resulting inventory"
    )
    action.add_argument(
        "--list-vertical",
        action="store_true",
        help="List known vertical shortnames, including games awaiting dependency or media review",
    )
    args = parser.parse_args()
    root = args.folder.expanduser().absolute()
    try:
        catalogs = read_json("imports/arcade-displays.json")
        if args.dat:
            snapshot = inventory(args.dat, args.catalog == "fbneo", full_mame=args.catalog == "mame")
        elif args.catalog == "mame":
            snapshot = read_json("imports/mame-machines.json")
        else:
            snapshot = catalogs["fbneo"]
        alternate = catalogs["mame"]["dependencies"] if args.catalog == "fbneo" else {}
        legacy = (
            read_json("imports/fbneo-legacy-layouts.json")
            if args.catalog == "fbneo" and not args.dat
            else None
        )
        if args.verify_mame and args.catalog != "fbneo":
            raise ValueError("--verify-mame is a fallback for FBNeo only")
        fallback = catalogs["mame"] if args.verify_mame else None
        if root.is_symlink() or not root.is_dir():
            raise ValueError(f"Expected a local directory: {root}")
        if args.copy_parents_to:
            destination = args.copy_parents_to.expanduser().resolve()
            source = root.resolve()
            if source == destination or source in destination.parents or destination in source.parents:
                raise ValueError("Parent export and source must be separate directories")
            manifest = plan(
                root,
                snapshot,
                args.catalog,
                alternate,
                legacy,
                fallback,
                parents_only=True,
                cubexx=args.cubexx,
                packaging=args.packaging,
            )
            manifest["destination"] = str(destination)
            if args.manifest:
                write_manifest(args.manifest, manifest)
            if args.list_vertical:
                print_vertical(manifest)
                return
            print(
                f"Parent games by orientation {manifest['games']}; {len(manifest['skipped_clones'])} clones skipped; "
                f"{len(manifest['copies'])} archive placements including dependencies; {len(manifest['review'])} for review."
            )
            if args.apply:
                destination.mkdir(parents=True, exist_ok=True)
                with writer_lock(destination):
                    copied = export_parents(root, destination, manifest)
                print(
                    f"Copied {copied} archives. Verified {len(manifest['copies']) - copied} existing copies."
                )
            return
        with writer_lock(root) if args.apply else nullcontext():
            manifest = plan(
                root,
                snapshot,
                args.catalog,
                alternate,
                legacy,
                fallback,
                cubexx=args.cubexx,
                packaging=args.packaging,
            )
            if args.manifest:
                write_manifest(args.manifest, manifest)
            if args.list_vertical:
                print_vertical(manifest)
                return
            print(
                f"{manifest['scanned_archives']} archives; games by orientation {manifest['games']}; "
                f"{len(manifest['moves'])} moves, {len(manifest['copies'])} dependency copies, "
                f"{len(manifest['review'])} unplaced, {len(manifest['warnings'])} placed with media notes.",
                flush=True,
            )
            if args.apply:
                apply(root, manifest)
                after = plan(
                    root,
                    snapshot,
                    args.catalog,
                    alternate,
                    legacy,
                    fallback,
                    cubexx=args.cubexx,
                    packaging=args.packaging,
                )
                if (
                    after["moves"]
                    or after["copies"]
                    or after["games"] != manifest["games"]
                    or after["review"] != manifest["review"]
                    or after["scanned_archives"] != manifest["scanned_archives"] + len(manifest["copies"])
                ):
                    raise ValueError("Post-move inventory differs from the plan")
                print("Verified the resulting inventory. No further moves or dependency copies are pending.")
    except (ValueError, OSError, subprocess.CalledProcessError) as err:
        parser.exit(1, f"Organizer stopped: {err}\n")


if __name__ == "__main__":
    main()
