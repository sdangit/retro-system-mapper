"""Build the local model index and per-model comparison data with the shared rules."""
import json
from .catalog import read_json
from .criteria import criteria_data
from .display_geometry import device_results
from .handheld_models import LIST, SHEET

# Translate only named original systems into the existing project tier scale.
DEMAND_IDS = {"ps":"sony.playstation","psp":"sony.psp","ps2":"sony.ps2","ds":"nintendo.ds",
              "3ds":"nintendo.3ds","wii":"nintendo.wii","gamecube":"nintendo.gamecube",
              "saturn":"sega.saturn","dreamcast":"sega.dreamcast","switch":"nintendo.switch",
              "gba":"nintendo.game-boy-advance","gb":"nintendo.game-boy","snes":"nintendo.snes",
              "nes":"nintendo.nes","n64":"nintendo.n64"}

def index():
    return [dict(id=m["id"], name=m["name"], alias=m.get("sheet", {}).get("name",""),
                 chip=m["chip"], resolution=m["resolution"] or m.get("sheet",{}).get("resolution",""),
                 os=m["os_options"], sheet=SHEET+"#gid=0&range=B"+str(m["sheet"]["row"]) if m.get("sheet") else None,
                 source=LIST+"/"+m["source_id"])
            for m in read_json("handheld-models.json")["models"]]

def build_profiles(dist, report, systems):
    source = read_json("handheld-models.json")
    inventory = {d["id"]:d for d in read_json("devices.json")}
    demand = read_json("system-demand.json")["systems"]
    performance = read_json("performance.json")
    references = read_json("references.json")
    devices, extras = [], {}
    for m in source["models"]:
        key = m["id"]
        if key in inventory and inventory[key]["role"] == "owned":
            continue
        device = dict(id=key,name=m["name"],os=" / ".join(m["os_options"]), frontend=None,
                      physical_screens=m["physical_screens"],panel_px=m["panel_px"], controls=m["controls"],
                      dual_screen_only=m["physical_screens"]==2, chip=m["chip"])
        if "panels" in m:
            device["panels"] = m["panels"]
        device.update(inventory.get(key, {}))
        url = LIST + "/" + m["source_id"]
        sources = {m["source_id"]:dict(url=url,description="RetroCatalog · "+m["name"])}
        if m.get("hardware_source"):
            sources["hardware-"+key] = dict(url=m["hardware_source"],description="Hardware construction")
        if m.get("sheet"):
            sources["sheet-"+m["source_id"]] = dict(url=SHEET+"#gid=0&range=B"+str(m["sheet"]["row"]),description="Handhelds spreadsheet")
        refs = {v["id"]:v for v in references if v["id"] in device.get("evidence", [])}
        device["evidence"] = list(sources) + list(refs)
        tier = demand.get(DEMAND_IDS.get(m["performance_ceiling"]),{}).get("tier")
        profile = performance["devices"].get(key)
        if profile is None and tier is not None and not m["upcoming"]:
            profile = dict(comfortable_tier=tier,sources=[m["source_id"]],systems={})
            performance["devices"][key] = profile
        extras[key] = dict(device=device,sources={**refs,**sources},performance=profile,
                           ceiling=m["performance_ceiling"])
        devices.append(device)
    rows = criteria_data(report,devices,performance)
    folder = dist / "models"
    folder.mkdir(exist_ok=True)
    for d in devices:
        key = d["id"]
        payload = extras[key]
        payload["facts"] = {k:r["devices"][key] for k,r in rows.items() if key in r["devices"]}
        payload["views"] = {s["id"]:[device_results(s,v["mode"],[d])[key] for v in [s,*s["alternate_modes"]]]
                            for s in systems}
        (folder/(key+".js")).write_text("HandheldCollection.profiles["+json.dumps(key)+"]="+
                    json.dumps(payload,separators=(",",":"),ensure_ascii=False)+";\n")
