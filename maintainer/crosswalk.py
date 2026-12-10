"""Review Batocera system identifiers against canonical catalog entries."""

import json
from argparse import ArgumentParser
from pathlib import Path

import yaml

from tools._shared.catalog import CACHE, read_json, verified


def crosswalk(raw, entities, es_aliases, links):
    definitions = yaml.safe_load(raw)
    reviewed = {
        r["key"]: r["targets"]
        for r in links
        if r["source"] == "batocera" and r["relation"] == "platform_definition"
    }
    stale = reviewed.keys() - definitions.keys()
    if stale:
        raise ValueError(f"Missing upstream Batocera keys: {', '.join(sorted(stale))}")
    names = {}
    for e in entities:
        names.setdefault(e["name"].casefold(), set()).add(e["id"])
    rows = []
    for key, definition in sorted(definitions.items()):
        name = definition["name"]
        hints = sorted(names.get(name.casefold(), set()) | set(es_aliases.get(key, [])))
        rows.append(
            dict(
                key=key,
                name=name,
                upstream_kind=definition.get("hardware"),
                release_year=definition.get("release"),
                targets=reviewed.get(key, []),
                suggestions=[] if key in reviewed else hints,
            )
        )
    return rows


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source = next(r for r in read_json("sources.lock.json") if r["id"] == "batocera")
    rows = crosswalk(
        verified(source, args.cache),
        read_json("catalog.json"),
        read_json("aliases.json")["esde"],
        read_json("source-links.json"),
    )
    if args.check:
        if rows != read_json("imports/batocera.json"):
            parser.exit(1, "Batocera review index differs from its baseline.\n")
        print(f"Verified {len(rows)} Batocera definitions.")
    else:
        print(json.dumps(rows, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
