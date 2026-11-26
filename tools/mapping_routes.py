"""Index unambiguous ES-DE launch listings for the mapping review."""
import argparse
import json

from .catalog import CACHE, ES_PLATFORMS, es_records, read_json, verified


def build_index(cache=CACHE):
    aliases = read_json("aliases.json")["esde"]
    sources = {s["id"]: s for s in read_json("sources.lock.json")}
    result = {}
    for profile in ES_PLATFORMS:
        for record in es_records(verified(sources[profile], cache), profile, aliases):
            if len(record["candidates"]) != 1:
                continue
            entity = record["candidates"][0]
            row = result.setdefault(entity, {}).setdefault(profile, {})
            listed, placeholders = [], []
            for route in record["launchers"]:
                if route["command"] and route["command"].strip():
                    labels = placeholders if route["placeholder"] else listed
                    labels.append(route["label"] or "(unlabelled command)")
            row[record["key"]] = {"listed": listed, "placeholders": placeholders}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        if build_index() != read_json("imports/mapping-routes.json"):
            parser.exit(1, "Mapping route index differs from the pinned profiles.\n")
    else:
        print(json.dumps(build_index(), indent=2, ensure_ascii=False, sort_keys=True))
