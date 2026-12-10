"""Extract display metadata from an FBNeo arcade DAT and a MAME -listxml export."""

import json
import re
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from xml.etree import ElementTree as XML

MAME_PACKAGING = ("split", "merged", "non-merged", "fully-non-merged")


def archive_packaging(root, catalog, requested):
    if catalog != "mame":
        if requested:
            raise ValueError("--packaging applies to MAME machine ROMs")
        return None
    if requested:
        return requested
    match = re.fullmatch(r"MAME [0-9.]+ ROMs \((merged|split|non-merged)\)", root.name, re.I)
    return match.group(1).lower() if match else "split"


def packaged_dependencies(snapshot, packaging, archives):
    """Translate the machine XML's expanded dependencies into archive dependencies."""
    dependencies = snapshot["dependencies"]
    external = set(snapshot["unresolved_dependencies"])
    owners = {}
    if packaging == "fully-non-merged":
        return {}, external, owners
    if packaging == "non-merged":
        support = set(snapshot["bios_sets"]) | set(snapshot["device_sets"])
        return {k: support.intersection(v) for k, v in dependencies.items()}, external, owners
    if packaging != "merged":
        return dict(dependencies), external, owners

    parents = snapshot["clone_parents"]
    for clone in parents.keys() - archives.keys():
        parent = parents[clone]
        seen = {clone}
        while parent in parents and parent not in archives:
            if parent in seen:
                raise ValueError(f"Clone family cycle through {parent}")
            seen.add(parent)
            parent = parents[parent]
        if parent in archives:
            owners[clone] = parent

    merged = defaultdict(set)
    for machine, deps in dependencies.items():
        owner = owners.get(machine, machine)
        for dep in deps:
            required = owners.get(dep, dep)
            if required != owner:
                merged[owner].add(required)
    external.update(owners[k] for k in owners.keys() & external)
    return merged, external, owners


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


def mame_machine_layout(displays):
    """Estimate a single screen's presented shape using MAME's screen-type defaults."""
    if len(displays) != 1:
        return None
    display = displays[0]
    rotation = display["rotate"]
    if rotation not in (0, 90, 180, 270):
        return None
    if display["type"] == "raster" and display["grid"] and rotation in (0, 180):
        width, height = display["grid"]
        if height > width:
            # listxml omits physical aspect. A tall grid can drive either a TV
            # with non-square pixels or a native portrait panel.
            return None
    if display["type"] in ("raster", "vector"):
        return display["orientation"]
    if display["type"] in ("lcd", "svg") and display["grid"]:
        width, height = display["grid"]
        if rotation in (90, 270):
            width, height = height, width
        if width != height:
            return "vertical" if height > width else "horizontal"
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
    return dict(
        dependencies=dependencies,
        unresolved_dependencies=unresolved,
        bios_sets=sorted(bios),
        device_sets=sorted(device_roms),
    )


def inventory(path, fbneo, *, full_mame=False):
    groups = defaultdict(list)
    shapes, orientations, skipped = Counter(), Counter(), Counter()
    links = {}
    clone_parents = {}
    bios, device_roms, extra_media = set(), set(), set()
    support_only = set()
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
        if full_mame and node.get("cloneof"):
            clone_parents[name] = node.get("cloneof")
        parents = {node.get(key) for key in ("cloneof", "romof") if node.get(key)}
        devices = {ref.attrib["name"] for ref in node.findall("device_ref")}
        if name in links:
            raise ValueError(f"Duplicate shortname {name} in {path}")
        links[name] = parents, devices
        if node.get("isbios") == "yes":
            bios.add(name)
        if node.get("isdevice") == "yes" and any(
            rom.get("status") != "nodump" and rom.get("optional") != "yes" for rom in node.findall("rom")
        ):
            device_roms.add(name)
        if node.get("sampleof") or node.find("sample") is not None or node.find("disk") is not None:
            extra_media.add(name)
        support = node.get("isdevice") == "yes" or node.get("runnable") == "no"
        if support and full_mame and name not in bios:
            support_only.add(name)
        if name in bios or support or (not full_mame and node.get("ismechanical") == "yes"):
            skipped["bios_device_mechanical_or_nonrunnable"] += 1
        elif (
            not fbneo and not full_mame and not any(int(i.get("coins", 0)) > 0 for i in node.findall("input"))
        ):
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
    index = dependency_index(playable, links, bios, device_roms, extra_media)
    if full_mame:
        index["clone_parents"] = clone_parents
        # Recognize even ROM-less device records without requiring ZIPs for them.
        index["device_sets"] = sorted(device_roms | support_only)
    return dict(
        **index,
        version=version,
        sha256=digest.hexdigest(),
        sets=count,
        clones=clones,
        parent_sets=sorted(parent_sets),
        skipped=dict(skipped),
        orientations=dict(orientations),
        aspects=dict(shapes),
        groups=[
            dict(driver=driver, displays=json.loads(displays), sets=sorted(sets))
            for (driver, displays), sets in sorted(groups.items())
        ],
    )
