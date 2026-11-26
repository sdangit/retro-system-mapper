"""Export the handheld display explorer as a self-contained, offline HTML file."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

from .catalog import ROOT, crt_route_observations, read_json
from .compare import integer_geometry
from .policy import display_gate
from .presentation import crt_view

WEB = ROOT / "web"
SYSTEMS = [
    ("nintendo.game-boy-advance", "Game Boy Advance", "Nintendo"),
    ("nintendo.nes", "NES / Famicom", "Nintendo"),
    ("nintendo.snes", "SNES / Super Famicom", "Nintendo"),
    ("nintendo.ds", "Nintendo DS", "Nintendo"),
]
ARCADE = {"pacman": "Pac-Man", "sf2": "Street Fighter II", "punchout": "Punch-Out!!"}


def geometry(mode, panel):
    if not mode or not panel:
        return {}
    if "reference_height_lines" in mode:
        view = crt_view(mode, panel)
        k = view["integer_height"]
        height = mode["reference_height_lines"] * k
        frame = [round(height * Fraction(*mode["display_dar"])), height]
        return {
            "Reference fit": dict(active=view["active"], frame=view["frame"]),
            "Whole scanlines": dict(active=view["integer_active"], frame=frame, scale=k),
        }
    k, w, h = integer_geometry(mode["active_px"], mode["par"], panel)
    dw, dh = mode["active_dar"]
    height = min(Fraction(panel[1]), Fraction(panel[0] * dh, dw))
    return {
        "Integer scale": dict(active=[w, h], scale=k),
        "Aspect fit": dict(active=[round(height * dw / dh), round(height)]),
    }


def build_data():
    entities = {e["id"]: e for e in read_json("catalog.json")}
    modes = {m["entity"]: m for m in read_json("display-modes.json")}
    devices = [d for d in read_json("devices.json") if d["role"] == "owned"]
    systems = []
    for key, name, maker in SYSTEMS:
        entity = entities[key]
        systems.append(dict(id=key, name=name, maker=maker, kind=entity["kind"],
                            screens=entity["required_physical_screens"], mode=modes.get(key),
                            evidence=list(dict.fromkeys(entity["evidence"] + modes.get(key, {}).get("evidence", [])))))
    for machine in read_json("imports/baseline.json")["mame-machines"]["machines"]:
        key = machine["key"]
        if key in ARCADE:
            systems.append(dict(id="mame:" + key, name=ARCADE[key], maker="Arcade", kind="arcade",
                                screens=len(machine["displays"]), mode=None, machine=machine,
                                evidence=["mame-machines"]))
    for s in systems:
        s["results"] = {}
        for d in devices:
            gate = display_gate(s["screens"], d["physical_screens"])
            views = geometry(s["mode"], d["panel_px"]) if gate == "pass" else {}
            s["results"][d["id"]] = dict(gate=gate, views=views)
    refs = {s["id"]: s for s in read_json("references.json") + read_json("sources.lock.json")}
    evidence = {e.split("#")[0] for row in systems + devices for e in row["evidence"]}
    routes = read_json("compatibility.json") + crt_route_observations(read_json("imports/baseline.json"))
    evidence.update(r["frontend_profile"] for r in routes)
    return dict(devices=devices, systems=systems, routes=routes,
                assignments=read_json("assignment-candidates.json"),
                sources={i: refs[i] for i in sorted(evidence)})


def render():
    template = (WEB / "explorer.html").read_text(encoding="utf-8")
    data = json.dumps(build_data(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace("/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8")).replace(
        "/* EXPLORER_JS */", (WEB / "explorer.js").read_text(encoding="utf-8")).replace("EXPLORER_DATA", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write a standalone HTML file; default is stdout")
    output = parser.parse_args().output
    if output:
        output.write_text(render(), encoding="utf-8")
    else:
        print(render())
