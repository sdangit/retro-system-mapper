"""Read-only directory and disc-reference inventory of a Mac ES-DE staging library."""

import argparse
import json
import os
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PureWindowsPath

from ._shared.catalog import CACHE, es_records, read_json, verified

SKIP_DIRS = {"media", "downloaded_media", "images", "videos", "manuals", "screenshots", "saves", "savestates"}
METADATA = {"systeminfo.txt", "gamelist.xml", "gamelist.zip"}
MAX_TEXT = 1024 * 1024


def read_descriptor(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_TEXT + 1)
    if len(data) > MAX_TEXT:
        raise ValueError("descriptor exceeds 1 MiB")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252")


def section(text, label):
    lines = text.splitlines()
    return next((lines[i + 1].strip() for i, line in enumerate(lines[:-1]) if line.strip() == label), None)


def dependency_names(path):
    refs = []
    for line in read_descriptor(path).splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if path.suffix.lower() == ".m3u":
            refs.append(line)
        elif re.match(r"^FILE\s", line, re.I):
            match = re.fullmatch(r'FILE\s+(?:"([^"]+)"|(.+?))\s+\S+', line, re.I)
            if not match:
                raise ValueError("unrecognized CUE FILE line")
            refs.append(match.group(1) or match.group(2))
    if not refs:
        raise ValueError("no file references")
    return refs


def inspect_folder(folder, lane, profiles, aliases):
    key = folder.name
    errors = []
    info = folder / "systeminfo.txt"
    text = ""
    if not info.is_symlink() and info.is_file():
        try:
            text = read_descriptor(info)
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    declared = section(text, "System name:")
    source_key = declared or key
    profile = profiles.get(source_key, {})
    local = section(text, "Supported file extensions:")
    extensions = {ext.lower() for ext in (local.split() if local else profile.get("extensions", []))}
    if declared and declared != key and key in profiles:
        errors.append(f"Folder matches {key} but local systeminfo declares {declared}")
    candidates = aliases.get(source_key, [])
    files = set()
    matched = set()
    suffixes = Counter()
    other_extensions = Counter()
    skipped = Counter()
    metadata_dirs = Counter()
    pending = [folder]
    while pending:
        parent = pending.pop()
        try:
            with os.scandir(parent) as entries:
                for entry in entries:
                    name = entry.name
                    if name.startswith(".") or entry.is_symlink():
                        skipped["hidden_or_link"] += 1
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        if name.lower() in SKIP_DIRS:
                            metadata_dirs[name.lower()] += 1
                        else:
                            pending.append(Path(entry.path))
                        continue
                    if name.lower() in METADATA or not entry.is_file(follow_symlinks=False):
                        skipped["metadata_or_special"] += 1
                        continue
                    rel = Path(entry.path).relative_to(folder)
                    files.add(rel)
                    ext = rel.suffix.lower()
                    if ext in extensions:
                        matched.add(rel)
                        suffixes[ext] += 1
                    else:
                        other_extensions[ext or "(no extension)"] += 1
        except OSError as exc:
            errors.append(str(exc))

    external = []
    missing = []
    linked = set()
    descriptor_count = 0
    for rel in sorted(matched):
        if rel.suffix.lower() not in {".cue", ".m3u"}:
            continue
        descriptor_count += 1
        try:
            for ref in dependency_names(folder / rel):
                # Resolve lexically against already enumerated files. Never follow a reference.
                clean = ref.replace("\\", "/")
                target = Path(os.path.normpath(str(rel.parent / clean)))
                if PureWindowsPath(ref).drive or target.is_absolute() or ".." in target.parts or "://" in ref:
                    external.append(dict(descriptor=str(rel), reference=ref))
                elif target not in files:
                    missing.append(dict(descriptor=str(rel), reference=ref))
                else:
                    linked.add(target)
        except (ValueError, OSError) as exc:
            errors.append(f"{rel}: {exc}")
    return dict(
        folder=key,
        lane=lane,
        source_key=source_key,
        candidates=candidates,
        _relative_names={p.as_posix().casefold() for p in matched},
        extension_source="local systeminfo" if local else ("pinned macOS ES-DE" if profile else "unknown"),
        matched_files=len(matched),
        by_extension=dict(sorted(suffixes.items())),
        descriptors=descriptor_count,
        referenced_files=len(linked),
        unreferenced_matching_files=len(matched - linked),
        other_files=len(files - matched),
        other_extensions=dict(sorted(other_extensions.items())),
        skipped=dict(skipped),
        metadata_dirs=dict(metadata_dirs),
        missing_references=missing,
        external_references=external,
        errors=errors,
    )


def scan(root, profiles, aliases):
    folders = []
    for child in sorted(root.iterdir()):
        if child.name.startswith(".") or child.is_symlink() or not child.is_dir():
            continue
        if child.name.casefold() == "__unused":
            folders.extend(
                (d, "untested")
                for d in sorted(child.iterdir())
                if not d.name.startswith(".") and not d.is_symlink() and d.is_dir()
            )
        else:
            folders.append((child, "active"))

    def inspect(task):
        return inspect_folder(*task, profiles, aliases)

    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(inspect, folders))
    overlap = []
    for idx, row in enumerate(rows):
        if row["lane"] != "active" or not row["_relative_names"]:
            continue
        for other in rows[idx + 1 :]:
            if other["lane"] != "active" or other["source_key"] != row["source_key"]:
                continue
            shared = row["_relative_names"] & other["_relative_names"]
            overlap.append(dict(folders=[row["folder"], other["folder"]], shared_relative_names=len(shared)))
    for row in rows:
        del row["_relative_names"]
    totals = {}
    for lane in ("active", "untested"):
        selected = [r for r in rows if r["lane"] == lane]
        totals[lane] = dict(
            folders=len(selected),
            populated=sum(bool(r["matched_files"]) for r in selected),
            matched_files=sum(r["matched_files"] for r in selected),
            descriptors=sum(r["descriptors"] for r in selected),
            missing_references=sum(len(r["missing_references"]) for r in selected),
            external_references=sum(len(r["external_references"]) for r in selected),
            errors=sum(len(r["errors"]) for r in selected),
        )
    return dict(profile="esde-macos", root=str(root), totals=totals, filename_overlap=overlap, folders=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="parent of the system folders")
    args = parser.parse_args()
    source = next(r for r in read_json("sources.lock.json") if r["id"] == "esde-macos")
    profiles = {r["key"]: r for r in es_records(verified(source, CACHE), source["id"], {})}
    print(
        json.dumps(scan(args.root, profiles, read_json("aliases.json")["esde"]), ensure_ascii=False, indent=2)
    )


if __name__ == "__main__":
    main()
