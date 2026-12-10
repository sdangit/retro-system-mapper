"""Refresh the arcade display inventory from FBNeo and MAME metadata."""

import argparse
import json
from pathlib import Path

from tools._shared.arcade_sets import inventory
from tools._shared.catalog import CACHE, DATA, read_json


def write_catalog(out, catalog):
    # Keep geometry groups and dependency records on separate lines for review.
    metadata = {k: v for k, v in catalog.items() if k not in ("dependencies", "groups")}
    out.write(json.dumps(metadata)[:-1] + ',"dependencies":{\n')
    out.write(
        ",\n".join(
            json.dumps(key) + ":" + json.dumps(deps, separators=(",", ":"))
            for key, deps in catalog["dependencies"].items()
        )
    )
    out.write('},"groups":[\n')
    out.write(",\n".join(json.dumps(g, separators=(",", ":")) for g in catalog["groups"]))
    out.write("]}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--fbneo", type=Path, default=CACHE / "fbneo-arcade-dat")
    cli.add_argument("--mame", type=Path, required=True)
    args = cli.parse_args()
    catalogs = dict(fbneo=inventory(args.fbneo, True), mame=inventory(args.mame, False))
    pin = next(s for s in read_json("sources.lock.json") if s["id"] == "fbneo-arcade-dat")
    if catalogs["fbneo"]["sha256"] != pin["sha256"]:
        cli.error("FBNeo DAT differs from the source lock.")
    machines = inventory(args.mame, False, full_mame=True)
    with (DATA / "imports/mame-machines.json").open("w", encoding="utf-8") as out:
        write_catalog(out, machines)
        out.write("\n")
    with (DATA / "imports/arcade-displays.json").open("w", encoding="utf-8") as out:
        out.write("{\n")
        for index, (name, catalog) in enumerate(catalogs.items()):
            if index:
                out.write(",\n")
            out.write(json.dumps(name) + ":")
            write_catalog(out, catalog)
        out.write("\n}\n")


if __name__ == "__main__":
    main()
