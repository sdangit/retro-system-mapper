"""Read mapper data and interpret pinned frontend records."""

import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as XML

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
CACHE = ROOT / ".cache" / "sources"


def read_json(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verified(source, cache):
    data = (cache / source["id"]).read_bytes()
    if digest(data) != source["sha256"]:
        raise ValueError(f"Digest mismatch for {source['id']}")
    return data


def es_records(raw, source, aliases):
    root = XML.fromstring(raw)
    if root.tag != "systemList" or not root.findall("system"):
        raise ValueError(f"Expected ES-DE systemList in {source}")
    seen = set()
    for item in root.findall("system"):
        key = item.findtext("name")
        if not key or key in seen or not item.findtext("path"):
            raise ValueError(f"Invalid or duplicate key {key!r} in {source}")
        seen.add(key)
        yield dict(
            source=source,
            key=key,
            name=item.findtext("fullname"),
            path=item.findtext("path"),
            extensions=item.findtext("extension", "").split(),
            launchers=[
                dict(
                    label=c.get("label"),
                    command=c.text,
                    placeholder=(c.text or "").lstrip().startswith("PLACEHOLDER "),
                )
                for c in item.findall("command")
            ],
            candidates=aliases.get(key, []),
        )


# ES-DE's linuxarm configuration explicitly targets AArch64. Other profile
# names specify an OS without guaranteeing an installed binary or architecture.
ES_PLATFORMS = {
    "esde-android": ("Android", None),
    "esde-linux": ("Linux", None),
    "esde-haiku": ("Haiku", None),
    "esde-unix": ("FreeBSD", None),
    "esde-linuxarm": ("Linux", "aarch64"),
    "esde-macos": ("macOS", None),
    "esde-windows": ("Windows", None),
}


def crt_route_observations(report):
    """Expand the compact, profile-scoped NES/SNES index into compatibility observations."""
    observations = []
    for profile, systems in report["crt_frontend_routes"].items():
        os_name, architecture = ES_PLATFORMS[profile]
        for entity, system in systems.items():
            key = system["source_key"]
            for option in system["options"]:
                label = option["label"]
                emulator = (label or "").removesuffix(" (Standalone)")
                if option.get("host") in ("Wine", "Proton"):
                    emulator = emulator.removesuffix(f" ({option['host']})")
                observations.append(
                    dict(
                        entity=entity,
                        emulator=emulator,
                        form=option["form"],
                        host=option.get("host"),
                        frontend="ES-DE",
                        frontend_profile=profile,
                        os=os_name,
                        architecture=architecture,
                        device=None,
                        os_build=None,
                        emulator_build=None,
                        title=None,
                        renderer=None,
                        launcher_label=label,
                        lookup_label=label,
                        source_key=key,
                        frontend_route="placeholder" if option.get("placeholder") else "listed",
                        binary_availability="unknown",
                        port_maturity="unknown",
                        performance="untested",
                        evidence=[f"{profile}#{key}"],
                    )
                )
    return observations
