"""Extract display metadata from an FBNeo arcade DAT and a MAME -listxml export."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as XML

from .catalog import CACHE, DATA, read_json


def screen(node, fbneo):
    a = node.attrib
    grid = [int(a["width"]), int(a["height"])] if a.get("width") and a.get("height") else None
    turn = int(a["rotate"]) if "rotate" in a else None
    dar = None
    if fbneo:
        orientation = a.get("orientation", "unknown")
        if int(a.get("aspectx", 0)) and int(a.get("aspecty", 0)):
            ratio = Fraction(int(a["aspectx"]), int(a["aspecty"]))
            dar = f"{ratio.numerator}:{ratio.denominator}"
    else:
        orientation = "unknown" if turn is None else "vertical" if turn in (90, 270) else "horizontal"
    return dict(type=a.get("type"), orientation=orientation, grid=grid, rotate=turn, dar=dar)


def mame_layout(displays):
    """Planning orientation of one MAME raster. The monitor DAR is unreported."""
    if len(displays) == 1 and displays[0]["type"] == "raster":
        orientation = displays[0]["orientation"]
        if orientation in ("horizontal", "vertical"):
            return orientation
    return None


def fbneo_layout(displays):
    """Use an FBNeo preset only when the DAT's orientation and DAR agree."""
    orientation = mame_layout(displays)
    ratios = {"horizontal": "4:3", "vertical": "3:4"}
    if orientation and displays[0]["dar"] == ratios[orientation]:
        return orientation
    return None


def dependency_index(playable, links, bios, device_roms, extra_media):
    """Resolve the split-archive graph, traversing ROM-less devices for child media."""
    dependencies, unresolved = {}, []
    for name in sorted(playable):
        pending = [name]
        visited, archives = set(), set()
        review = False
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            if current in extra_media or current not in links:
                review = True
            parents, devices = links.get(current, ((), ()))
            archives.update(parents)
            archives.update(device for device in devices if device in device_roms)
            pending.extend(parents)
            pending.extend(devices)
        archives.discard(name)
        if archives:
            dependencies[name] = sorted(archives)
        if review:
            unresolved.append(name)
    return dict(dependencies=dependencies, unresolved_dependencies=unresolved,
                bios_sets=sorted(bios), device_sets=sorted(device_roms))


def inventory(path, fbneo):
    groups = defaultdict(list)
    shapes, orientations, skipped = Counter(), Counter(), Counter()
    links = {}
    bios, device_roms, extra_media = set(), set(), set()
    parent_sets = []
    count = clones = 0
    version = None
    entry = "game" if fbneo else "machine"
    root = None
    for event, node in XML.iterparse(path, events=("start", "end")):
        if root is None:
            root = node
            if root.tag != ("datafile" if fbneo else "mame"):
                raise ValueError(f"Unexpected root in {path}")
            version = root.get("build")
        if event != "end":
            continue
        if fbneo and node.tag == "header":
            version = node.findtext("version")
        if node.tag != entry:
            continue
        name = node.attrib["name"]
        parents = {node.get(key) for key in ("cloneof", "romof") if node.get(key)}
        devices = {ref.attrib["name"] for ref in node.findall("device_ref")}
        if name in links:
            raise ValueError(f"Duplicate shortname {name} in {path}")
        links[name] = parents, devices
        if node.get("isbios") == "yes":
            bios.add(name)
        if node.get("isdevice") == "yes" and any(
                rom.get("status") != "nodump" and rom.get("optional") != "yes" for rom in node.findall("rom")):
            device_roms.add(name)
        if node.get("sampleof") or node.find("sample") is not None or node.find("disk") is not None:
            extra_media.add(name)
        flags = ("isbios", "isdevice", "ismechanical")
        if any(node.get(key) == "yes" for key in flags) or node.get("runnable") == "no":
            skipped["bios_device_mechanical_or_nonrunnable"] += 1
        elif not fbneo and not any(int(i.get("coins", 0)) > 0 for i in node.findall("input")):
            skipped["no_coin_inputs"] += 1
        else:
            displays = [screen(s, fbneo) for s in node.findall("video" if fbneo else "display")]
            if len(displays) != 1:
                orient = "multiple displays" if displays else "no display"
            elif displays[0]["type"] != "raster":
                orient = displays[0]["type"] or "unknown"
            else:
                orient = displays[0]["orientation"]
            orientations[orient] += 1
            ratio = displays[0]["dar"] if len(displays) == 1 else None
            shapes[ratio or "unspecified"] += 1
            key = (node.get("sourcefile", "unknown"), json.dumps(displays, separators=(",", ":")))
            groups[key].append(name)
            count += 1
            if node.get("cloneof"):
                clones += 1
            else:
                parent_sets.append(name)
        root.remove(node)
    if not count or not version:
        raise ValueError(f"No version or usable sets in {path}")
    with path.open("rb") as source:
        digest = sha256()
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    playable = (name for sets in groups.values() for name in sets)
    return dict(**dependency_index(playable, links, bios, device_roms, extra_media),
                version=version, sha256=digest.hexdigest(), sets=count, clones=clones, parent_sets=sorted(parent_sets),
                skipped=dict(skipped), orientations=dict(orientations), aspects=dict(shapes),
                groups=[dict(driver=driver, displays=json.loads(displays), sets=sorted(sets))
                        for (driver, displays), sets in sorted(groups.items())])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--fbneo", type=Path, default=CACHE / "fbneo-arcade-dat")
    cli.add_argument("--mame", type=Path, required=True)
    args = cli.parse_args()
    catalogs = dict(fbneo=inventory(args.fbneo, True), mame=inventory(args.mame, False))
    pin = next(s for s in read_json("sources.lock.json") if s["id"] == "fbneo-arcade-dat")
    if catalogs["fbneo"]["sha256"] != pin["sha256"]:
        cli.error("FBNeo DAT differs from the source lock.")
    # Keep individual geometry groups and dependency records on separate lines for review.
    with (DATA / "imports/arcade-displays.json").open("w", encoding="utf-8") as out:
        out.write("{\n")
        for index, (name, catalog) in enumerate(catalogs.items()):
            groups = catalog.pop("groups")
            dependencies = catalog.pop("dependencies")
            if index:
                out.write(",\n")
            out.write(json.dumps(name) + ":" + json.dumps(catalog)[:-1] + ',"dependencies":{\n')
            out.write(",\n".join(json.dumps(key) + ":" + json.dumps(deps, separators=(",", ":"))
                                 for key, deps in dependencies.items()))
            out.write('},"groups":[\n')
            out.write(",\n".join(json.dumps(g, separators=(",", ":")) for g in groups))
            out.write("]}")
        out.write("\n}\n")


if __name__ == "__main__":
    main()
