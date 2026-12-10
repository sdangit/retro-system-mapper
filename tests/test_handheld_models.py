import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools._shared.catalog import read_json
from tools._shared.collection import DEFAULT_COLLECTION, build_profiles, index
from tools._shared.performance import SCORE_SYSTEMS
from tools._shared.site import overview
from tools.explorer import build_data
from tools.mapping import mapping_review


class ModelCollectionTests(unittest.TestCase):
    def test_index_uniqueness_and_source_coverage(self):
        data = read_json("handheld-models.json")
        models = data["models"]
        self.assertGreaterEqual(len(models), 282)
        self.assertEqual(len(index()), len({m["id"] for m in models}))
        self.assertEqual(
            len(models), len({(m["source_id"], m["controls"].get("face_buttons")) for m in models})
        )
        self.assertTrue(all(len(s["sha256"]) == 64 for s in data["sources"].values()))
        self.assertTrue(set(SCORE_SYSTEMS.values()) <= read_json("system-demand.json")["systems"].keys())
        for device in read_json("devices.json"):
            if device["role"] in ("reference", "owned"):
                self.assertIn(device["id"], {m["id"] for m in models})

    def test_pocket_classic_layouts_are_separately_selectable(self):
        models = {m["id"]: m for m in read_json("handheld-models.json")["models"]}
        picker = {m["id"]: m for m in index()}
        owned = {d["id"] for d in read_json("devices.json") if d["role"] == "owned"}
        self.assertIn("pocket-classic", owned)
        self.assertNotIn("pocket-classic-4", owned)
        for key, count, layout in [("pocket-classic", 6, "six"), ("pocket-classic-4", 4, "four")]:
            self.assertEqual(models[key]["controls"]["face_buttons"], count)
            self.assertEqual(models[key]["controls"]["sticks"], 0)
            self.assertEqual(models[key]["panel_px"], [1240, 1080])
            self.assertIn(layout + "-button", picker[key]["name"])
            self.assertIn(f"RPC {count}-button", picker[key]["aliases"])
        self.assertEqual(picker["pocket-classic"]["source"], picker["pocket-classic-4"]["source"])

    def test_variants_and_two_physical_panels(self):
        models = {m["id"]: m for m in read_json("handheld-models.json")["models"]}
        self.assertEqual(models["rc-thor"]["panels"]["lower"]["px"], [1240, 1080])
        self.assertEqual(models["rc-ayaneo-flip-ds"]["panels"]["lower"]["px"], [960, 640])
        self.assertEqual(models["rc-anbernic-rg-ds-plus"]["panels"]["lower"]["px"], [1024, 768])
        self.assertIsNone(models["rc-ayaneo-pocket-s"]["panel_px"])
        self.assertTrue(models["rc-ayaneo-flip-ds"]["sheet"]["row"] > 1)
        self.assertNotEqual(models["rg-sp"]["source_id"], models["rc-rg-35xx-sp"]["source_id"])
        self.assertEqual(models["rc-2ds"]["physical_screens"], 1)
        self.assertNotIn("panel_arrangement", models["rc-2ds"])
        for key in ("rg-ds", "rc-thor", "rc-anbernic-rg-ds-plus", "rc-anbernic-rg-dds"):
            self.assertEqual(models[key]["panel_arrangement"], "stacked")
            self.assertTrue(models[key]["hardware_source"].startswith("https://"))

    def test_built_assets_cover_picker_and_systems(self):
        report = mapping_review()
        systems = build_data()["systems"]
        with TemporaryDirectory() as folder:
            build_profiles(Path(folder), report, systems)
            (Path(folder) / "index.html").write_text(overview(report))
            audit = Path(__file__).with_name("audit-performance.cjs")
            subprocess.run(
                ["node", str(audit), folder], input=json.dumps(SCORE_SYSTEMS), text=True, check=True
            )
            assets = {p.stem: p for p in (Path(folder) / "models").glob("*.js")}
            self.assertEqual(assets.keys(), {m["id"] for m in index()} - set(DEFAULT_COLLECTION))
            for key in ("rc-thor", "rg-ds", "odin-3", "rc-digi-dock-2", "pocket-classic-4"):
                payload = json.loads(assets[key].read_text().split("]=", 1)[1].rstrip(";\n"))
                self.assertEqual(payload["device"]["id"], key)
                self.assertEqual(payload["views"].keys(), {s["id"] for s in systems})
                for s in systems:
                    self.assertEqual(len(payload["views"][s["id"]]), 1 + len(s["alternate_modes"]))
                if key == "pocket-classic-4":
                    self.assertEqual(payload["device"]["controls"]["face_buttons"], 4)
                    self.assertNotIn(
                        "classic-te", payload["performance"]["systems"]["sega.saturn"]["sources"]
                    )
                if key == "rc-thor":
                    self.assertEqual(payload["device"]["panel_arrangement"], "stacked")
                    self.assertTrue(payload["facts"]["nintendo.snes"]["fallback_only"])
                    self.assertEqual(len(payload["facts"]["nintendo.ds"]["display"]), 2)
