"""Inspect pinned metadata and reconcile ES-DE records with reviewed catalog IDs."""

import argparse
import configparser
import csv
import json
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from xml.etree import ElementTree as XML

from tools._shared.catalog import CACHE, digest, es_records, read_json, verified


def fetch(sources, cache):
    cache.mkdir(parents=True, exist_ok=True)
    for s in sources:
        if (cache / s["id"]).exists():
            verified(s, cache)
            continue
        if "command" in s:
            raw = subprocess.run(s["command"], check=True, stdout=subprocess.PIPE).stdout
        else:
            with urlopen(s["url"], timeout=30) as response:
                raw = response.read()
        if digest(raw) != s["sha256"]:
            raise ValueError(f"Digest mismatch for {s['id']}. Check the source version/build.")
        with NamedTemporaryFile(dir=cache, delete=False) as out:
            out.write(raw)
        Path(out.name).replace(cache / s["id"])


def launch_option(launcher):
    """Interpret packaging and compatibility layer, keeping the upstream route label."""
    label = launcher["label"]
    tokens = (launcher["command"] or "").split()
    form, host = "unknown", None
    if not launcher["placeholder"]:
        if "%EMULATOR_RETROARCH%" in tokens and (
            "-L" in tokens or any(token.startswith("%EXTRA_LIBRETRO%=") for token in tokens)
        ):
            form, host = "libretro_core", "RetroArch"
        elif "%PRECOMMAND_WINE%" in tokens:
            form, host = "standalone", "Wine"
        elif "%PRECOMMAND_PROTON%" in tokens:
            form, host = "standalone", "Proton"
        elif label and label.endswith(" (Standalone)"):
            form = "standalone"
    option = dict(label=label, form=form)
    if host:
        option["host"] = host
    if launcher["placeholder"]:
        option["placeholder"] = True
    return option


def core_record(raw):
    fields = {}
    for line in raw.decode().splitlines():
        if line.lstrip().startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        fields[key.strip()] = value.strip().strip('"')
    firmware = []
    for i in range(int(fields.get("firmware_count", 0))):
        prefix = f"firmware{i}_"
        name = fields.get(prefix + "path", fields.get(f"firmware{i}"))
        flag = fields.get(prefix + "opt")
        firmware.append(dict(path=name, optional={"true": True, "false": False}.get(flag)))
    return dict(
        name=fields["display_name"],
        system=fields.get("systemname"),
        declared_version=fields.get("display_version"),
        experimental={"true": True, "false": False}.get(fields.get("is_experimental")),
        upstream_experimental={"true": True, "false": False}.get(fields.get("is_experimental")),
        databases=fields.get("database", "").split("|") if fields.get("database") else [],
        extensions=fields.get("supported_extensions", "").split("|")
        if fields.get("supported_extensions")
        else [],
        firmware=firmware,
    )


def machines(raw):
    root = XML.fromstring(raw)
    records = []
    for m in root.findall("machine"):
        if m.get("isdevice") == "yes" or m.get("isbios") == "yes" or m.get("runnable") == "no":
            continue
        inputs = m.find("input")
        records.append(
            dict(
                key=m.attrib["name"],
                title=m.findtext("description"),
                driver_file=m.get("sourcefile"),
                parent=m.get("cloneof"),
                rom_parent=m.get("romof"),
                sample_parent=m.get("sampleof"),
                device_refs=[d.attrib["name"] for d in m.findall("device_ref")],
                disks=[d.attrib for d in m.findall("disk")],
                displays=[d.attrib for d in m.findall("display")],
                input=inputs.attrib if inputs is not None else {},
                controls=[c.attrib for c in m.findall("input/control")],
                driver=m.find("driver").attrib,
            )
        )
    return dict(build=root.attrib["build"], machines=records)


def software_list(raw):
    root = XML.fromstring(raw)
    rows = []
    for s in root.findall("software"):
        rows.append(
            dict(
                key=s.attrib["name"],
                title=s.findtext("description"),
                parent=s.get("cloneof"),
                interfaces=[p.get("interface") for p in s.findall("part")],
            )
        )
    return dict(list=root.attrib["name"], titles=rows)


def summarize(sources, aliases, cache, verbose=False):
    """Rebuild the compact evidence index. Raw ES-DE records are opt-in."""
    report = dict(profiles={}, review_queue={}, ambiguous={}, cores={}, crt_frontend_routes={})
    for s in sources:
        key = s["id"]
        raw = verified(s, cache)
        if key.startswith("esde-"):
            records = list(es_records(raw, key, aliases))
            # Index the two standard folders only. Regional folder aliases would
            # duplicate the same launch options in the five current profiles.
            crt_routes = {}
            for row in records:
                if row["key"] in ("nes", "snes"):
                    if len(row["candidates"]) != 1:
                        raise ValueError(f"Unresolved CRT catalog identity for {key} / {row['key']}")
                    crt_routes[row["candidates"][0]] = dict(
                        source_key=row["key"], options=[launch_option(x) for x in row["launchers"]]
                    )
            report["crt_frontend_routes"][key] = crt_routes
            buckets = [0, 0, 0]
            for row in records:
                size = len(row["candidates"])
                buckets[min(2, size)] += 1
                if not size:
                    report["review_queue"].setdefault(row["key"], []).append(key)
                elif size > 1:
                    report["ambiguous"].setdefault(key, {})[row["key"]] = row["candidates"]
            report["profiles"][key] = dict(
                total=len(records), resolved=buckets[1], ambiguous=buckets[2], pending=buckets[0]
            )
            if verbose:
                report.setdefault("frontend_records", {})[key] = records
        elif key.startswith("core-"):
            report["cores"][key] = core_record(raw)
        elif key == "mame-machines":
            report[key] = machines(raw)
        elif key == "software-pokemini":
            report[key] = software_list(raw)
        elif key == "recalbox-gba":
            ini = configparser.ConfigParser(interpolation=None)
            ini.read_string(raw.decode())
            report[key] = dict(
                folder=ini["system"]["roms.folder"].strip('"'),
                core_candidates=[ini[g]["core"].strip('"') for g in ini if g.startswith("core.")],
            )
        elif key == "emudeck-nintendo":
            rows = csv.DictReader(raw.decode().splitlines())
            report[key] = [
                dict(
                    system=r["System"].strip("*"),
                    folder=r["ROM Folder Name"],
                    formats=r["File Format"],
                    bios=r["BIOS Files"],
                )
                for r in rows
                if r["ROM Folder Name"] == "gba"
            ]
    return report


def check_routes(rows, cache):
    profiles = {}
    for row in rows:
        profile = row["frontend_profile"]
        if profile not in profiles:
            records = es_records((cache / profile).read_bytes(), profile, {})
            profiles[profile] = {r["key"]: r["launchers"] for r in records}
        launchers = profiles[profile][row["source_key"]]
        match = next((c for c in launchers if c["label"] == row["lookup_label"]), None)
        route = "unlisted"
        label = None
        if match:
            route = "placeholder" if match["command"].startswith("PLACEHOLDER ") else "listed"
            label = match["label"]
        if (row["frontend_route"], row["launcher_label"]) != (route, label):
            raise ValueError(f"Stale route observation for {profile} / {row['lookup_label']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["fetch", "report", "records", "check"])
    parser.add_argument("--cache", type=Path, default=CACHE)
    args = parser.parse_args()
    sources = read_json("sources.lock.json")
    aliases = read_json("aliases.json")["esde"]
    if args.action == "fetch":
        fetch(sources, args.cache)
        return
    report = summarize(sources, aliases, args.cache, args.action == "records")
    if args.action == "check":
        if report != read_json("imports/baseline.json"):
            raise ValueError("Import results differ from the committed baseline")
        check_routes(read_json("compatibility.json"), args.cache)
        print("Verified all locked inputs, the baseline and the frontend route observations.")
    else:
        print(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, XML.ParseError, subprocess.CalledProcessError) as e:
        sys.exit(str(e))
