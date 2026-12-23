"""Build the local model index and per-model comparison data with the shared rules."""

import json

from .catalog import read_json
from .controllers import ds_stylus
from .criteria import criteria_data
from .display_geometry import device_results
from .performance import model_performance

DEFAULT_COLLECTION = (
    "rc-anbernic-rg-rotate",
    "rc-anbernic-rg-476h",
    "pocket-nova",
    "rc-retroid-pocket-6",
    "rc-thor",
)


def starter_profiles():
    """Build the starter collection in tie-break order from the same profiles as the picker."""
    profiles = {device["id"]: (device, refs) for device, refs, _ in catalog_devices(DEFAULT_COLLECTION)}
    sources = {key: ref for _, refs in profiles.values() for key, ref in refs.items()}
    return [profiles[key][0] for key in DEFAULT_COLLECTION], sources


def default_devices():
    return starter_profiles()[0]


def index():
    catalog = read_json("handheld-models.json")
    sources = catalog["sources"]
    return [
        dict(
            id=m["id"],
            name=m["name"],
            aliases=[m.get("sheet", {}).get("name", ""), *m.get("aliases", [])],
            chip=m["chip"],
            resolution=" × ".join(map(str, m["panel_px"]))
            if m.get("display_source") and m["panel_px"]
            else m["resolution"] or m.get("sheet", {}).get("resolution", ""),
            os=m["os_options"],
            sheet=sources["handhelds_sheet"]["url"] + "#gid=0&range=B" + str(m["sheet"]["row"])
            if m.get("sheet")
            else None,
            hardware=m.get("hardware_source"),
            source=sources["retrocatalog"]["url"] + "/" + m["source_id"],
        )
        for m in catalog["models"]
    ]


def catalog_devices(ids):
    source = read_json("handheld-models.json")
    sources_meta = source["sources"]
    inventory = {d["id"]: d for d in read_json("devices.json")}
    references = read_json("references.json")
    for m in source["models"]:
        key = m["id"]
        if key not in ids:
            continue
        device = dict(
            id=key,
            name=m["name"],
            os=" / ".join(m["os_options"]),
            frontend=None,
            physical_screens=m["physical_screens"],
            panel_px=m["panel_px"],
            controls=m["controls"],
            dual_screen_only=m["physical_screens"] == 2,
            chip=m["chip"],
        )
        if "panels" in m:
            device["panels"] = m["panels"]
        if "panel_arrangement" in m:
            device["panel_arrangement"] = m["panel_arrangement"]
        device.update(inventory.get(key, {}))
        device["controls"] = {**m["controls"], **device["controls"]}
        device["ds_stylus"] = ds_stylus(device, device["controls"])
        url = sources_meta["retrocatalog"]["url"] + "/" + m["source_id"]
        sources = {
            m["source_id"]: dict(url=url, description="RetroCatalog · " + m.get("source_name", m["name"]))
        }
        if m.get("hardware_source"):
            sources["hardware-" + key] = dict(url=m["hardware_source"], description="Hardware construction")
        for field, label in (
            ("display_source", "Playback display geometry"),
            ("face_buttons_source", "Face-button layout"),
            ("controls_source", "Controller inputs"),
        ):
            if m.get(field):
                sources[field + "-" + key] = dict(url=m[field], description=label)
        if m.get("lower_touch_source") and m["lower_touch_source"] != m.get("hardware_source"):
            sources["lower-touch-" + key] = dict(url=m["lower_touch_source"], description="Lower touchscreen")
        if m.get("sheet"):
            sources["sheet-" + m["source_id"]] = dict(
                url=sources_meta["handhelds_sheet"]["url"] + "#gid=0&range=B" + str(m["sheet"]["row"]),
                description="Handhelds spreadsheet",
            )
        refs = {v["id"]: v for v in references if v["id"] in device.get("evidence", [])}
        device["evidence"] = list(sources) + list(refs)
        yield device, {**refs, **sources}, m["performance_ceiling"]


def build_profiles(dist, report, systems):
    ids = {model["id"] for model in read_json("handheld-models.json")["models"]} - set(DEFAULT_COLLECTION)
    performance = model_performance(ids)
    devices, extras = [], {}
    for device, sources, ceiling in catalog_devices(ids):
        key = device["id"]
        profile = performance["devices"].get(key)
        if profile:
            refs_used = set(profile["sources"]) | {
                r for entry in profile["systems"].values() for r in entry["sources"]
            }
            sources.update({r: performance["sources"][r] for r in sorted(refs_used)})
        extras[key] = dict(device=device, sources=sources, performance=profile, ceiling=ceiling)
        devices.append(device)
    rows = criteria_data(report, devices, performance)
    folder = dist / "models"
    folder.mkdir(exist_ok=True)
    for d in devices:
        key = d["id"]
        payload = extras[key]
        payload["facts"] = {k: r["devices"][key] for k, r in rows.items() if key in r["devices"]}
        payload["views"] = {
            s["id"]: [device_results(s, v["mode"], [d])[key] for v in [s, *s["alternate_modes"]]]
            for s in systems
        }
        (folder / (key + ".js")).write_text(
            "HandheldCollection.profiles["
            + json.dumps(key)
            + "]="
            + json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
            + ";\n",
            encoding="utf-8",
        )
