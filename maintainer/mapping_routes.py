"""Index ES-DE directories and launch listings from pinned operating system configs."""

import argparse
import json

from tools._shared.catalog import CACHE, ES_PLATFORMS, es_records, read_json, verified


def directory_index(cache=CACHE):
    aliases = read_json("aliases.json")["esde"]
    sources = {s["id"]: s for s in read_json("sources.lock.json")}
    folders = {}
    profiles = {}
    for profile, (os_name, arch) in ES_PLATFORMS.items():
        source = sources[profile]
        profiles[profile] = dict(
            label=f"{os_name} ({arch})" if arch else os_name,
            revision=source["revision"],
            sha256=source["sha256"],
            url=source["url"],
        )
        for rec in es_records(verified(source, cache), profile, aliases):
            folder = folders.setdefault(
                rec["key"], dict(name=rec["name"], candidates=rec["candidates"], profiles={})
            )
            routes = dict(path=rec["path"], listed=[], placeholders=[])
            if rec["name"] != folder["name"]:
                routes["name"] = rec["name"]
            for route in rec["launchers"]:
                if (route["command"] or "").strip():
                    labels = routes["placeholders"] if route["placeholder"] else routes["listed"]
                    labels.append(route["label"] or "(unlabelled command)")
            folder["profiles"][profile] = routes
    return dict(profiles=profiles, folders=folders)


def mapped_routes(index):
    result = {}
    for key, folder in index["folders"].items():
        if len(folder["candidates"]) != 1:
            continue
        system = result.setdefault(folder["candidates"][0], {})
        for profile, routes in folder["profiles"].items():
            system.setdefault(profile, {})[key] = {k: routes[k] for k in ("listed", "placeholders")}
    return result


def build_index(cache=CACHE):
    return mapped_routes(directory_index(cache))


def serialize_directories(index):
    def compact(value):
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

    folders = ",\n".join(f"{compact(key)}:{compact(row)}" for key, row in sorted(index["folders"].items()))
    return '{\n"profiles":' + compact(index["profiles"]) + ',\n"folders":{\n' + folders + "\n}}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="Check both committed indexes")
    action.add_argument(
        "--directories", action="store_true", help="Print all directories and profile coverage"
    )
    args = parser.parse_args()
    index = directory_index()
    if args.check:
        if mapped_routes(index) != read_json("imports/mapping-routes.json"):
            parser.exit(1, "Mapping route index differs from the pinned profiles.\n")
        if index != read_json("imports/esde-directories.json"):
            parser.exit(1, "Directory index differs from the pinned profiles.\n")
    elif args.directories:
        print(serialize_directories(index))
    else:
        print(json.dumps(mapped_routes(index), indent=2, ensure_ascii=False, sort_keys=True))
