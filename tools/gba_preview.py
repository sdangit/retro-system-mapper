"""Preview native GBA cartridges for the RG SP. Produces a read-only planning manifest."""

import argparse
import hashlib
import json
import os
import unicodedata
from collections import Counter
from pathlib import Path

from ._shared.catalog import read_json
from .inventory import SKIP_DIRS


def path_key(path):
    return unicodedata.normalize("NFC", path.as_posix()).casefold()


def scan_paths(root, gba_only):
    paths = {}

    def fail(exc):
        raise exc

    for parent, dirs, names in os.walk(root, onerror=fail, followlinks=False):
        # Include destination directories and symlinks as occupied paths.
        if not gba_only:
            for name in dirs:
                path = Path(parent, name)
                paths.setdefault(path_key(path.relative_to(root)), []).append(path)
        dirs[:] = [
            n
            for n in dirs
            if not (Path(parent) / n).is_symlink()
            and (not gba_only or (not n.startswith(".") and n.lower() not in SKIP_DIRS))
        ]
        for name in names:
            path = Path(parent, name)
            if gba_only and (
                name.startswith(".")
                or path.suffix.lower() != ".gba"
                or path.is_symlink()
                or not path.is_file()
            ):
                continue
            paths.setdefault(path_key(path.relative_to(root)), []).append(path)
    return paths


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def preview(source, target=None):
    for root in [source] + ([target] if target is not None else []):
        if not root.is_dir() or root.is_symlink():
            raise ValueError(f"Expected a real system directory: {root}")
    if target is not None:
        s, t = source.resolve(), target.resolve()
        if s == t or s in t.parents or t in s.parents:
            raise ValueError("Source and destination directories overlap")
    inputs = scan_paths(source, True)
    existing = scan_paths(target, False) if target else {}
    entries = []
    for key, paths in sorted(inputs.items()):
        for src in sorted(paths):
            rel = src.relative_to(source)
            size = src.stat().st_size
            action = "target_unknown" if target is None else "would_copy"
            matches = existing.get(key, [])
            digest = None
            if len(paths) > 1 or len(matches) > 1:
                action = "name_collision"
            elif any(
                len(existing[k]) != 1 or existing[k][0].is_symlink() or not existing[k][0].is_dir()
                for k in (path_key(p) for p in rel.parents)
                if k in existing
            ):
                action = "parent_conflict"
            elif matches:
                dst = matches[0]
                if dst.is_symlink() or not dst.is_file() or size != dst.stat().st_size:
                    action = "conflict"
                else:
                    digest = sha256(src)
                    action = "already_present" if digest == sha256(dst) else "conflict"
            entries.append(dict(relative_path=rel.as_posix(), bytes=size, action=action, sha256=digest))
    candidate = next(
        r
        for r in read_json("assignment-candidates.json")
        if r["entity"] == "nintendo.game-boy-advance" and r["device"] == "rg-sp"
    )
    return dict(
        version=1,
        dry_run=True,
        source=str(source),
        target_gba_directory=str(target) if target else None,
        entity=candidate["entity"],
        device=candidate["device"],
        proposed_state=candidate["proposed_state"],
        assignment_status=candidate["status"],
        reason=candidate["rationale"],
        scope="Native .gba files by extension. No archive identification, save handling or game testing.",
        total_bytes=sum(e["bytes"] for e in entries),
        counts=dict(Counter(e["action"] for e in entries)),
        items=entries,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_gba_directory", type=Path)
    targets = parser.add_mutually_exclusive_group()
    targets.add_argument("--target-gba-directory", type=Path)
    targets.add_argument(
        "--target-rom-root", type=Path, help="RG SP ROM root containing the observed GBA folder"
    )
    args = parser.parse_args()
    try:
        target = args.target_gba_directory
        if args.target_rom_root is not None:
            if args.target_rom_root.is_symlink() or not args.target_rom_root.is_dir():
                raise ValueError(f"Expected a real ROM root: {args.target_rom_root}")
            device = next(d for d in read_json("devices.json") if d["id"] == "rg-sp")
            target = args.target_rom_root / device["rom_folders"]["nintendo.game-boy-advance"]
        print(json.dumps(preview(args.source_gba_directory, target), indent=2, ensure_ascii=False))
    except (OSError, ValueError) as e:
        parser.exit(1, f"{e}\n")
