import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.catalog import read_json
from tools.collection import build_profiles, index
from tools.performance import SCORE_SYSTEMS
from tools.explorer import build_data
from tools.mapping import mapping_review


class ModelCollectionTests(unittest.TestCase):
    def test_index_uniqueness_and_source_coverage(self):
        data = read_json("handheld-models.json")
        models = data["models"]
        self.assertGreaterEqual(len(models),282)
        self.assertEqual(len(index()), len({m["id"] for m in models}))
        self.assertEqual(len(models), len({m["source_id"] for m in models}))
        self.assertTrue(all(len(s["sha256"]) == 64 for s in data["sources"].values()))
        self.assertTrue(set(SCORE_SYSTEMS.values()) <= read_json("system-demand.json")["systems"].keys())
        for device in read_json("devices.json"):
            if device["role"] in ("reference","owned"):
                self.assertIn(device["id"], {m["id"] for m in models})

    def test_variants_and_two_physical_panels(self):
        models = {m["id"]:m for m in read_json("handheld-models.json")["models"]}
        self.assertEqual(models["rc-thor"]["panels"]["lower"]["px"],[1240,1080])
        self.assertEqual(models["rc-ayaneo-flip-ds"]["panels"]["lower"]["px"],[960,640])
        self.assertEqual(models["rc-anbernic-rg-ds-plus"]["panels"]["lower"]["px"],[1024,768])
        self.assertIsNone(models["rc-ayaneo-pocket-s"]["panel_px"])
        self.assertTrue(models["rc-ayaneo-flip-ds"]["sheet"]["row"] > 1)
        self.assertNotEqual(models["rg-sp"]["source_id"], models["rc-rg-35xx-sp"]["source_id"])
        self.assertEqual(models["rc-2ds"]["physical_screens"],1)

    def test_built_assets_cover_picker_and_systems(self):
        report = mapping_review()
        systems = build_data()["systems"]
        owned = {d["id"] for d in read_json("devices.json") if d["role"] == "owned"}
        with TemporaryDirectory() as folder:
            build_profiles(Path(folder),report,systems)
            assets = {p.stem:p for p in (Path(folder)/"models").glob("*.js")}
            self.assertEqual(assets.keys(),{m["id"] for m in index()} - owned)
            for key in ("rc-thor","rg477v","rc-digi-dock-2"):
                payload = json.loads(assets[key].read_text().split("]=",1)[1].rstrip(";\n"))
                self.assertEqual(payload["device"]["id"],key)
                self.assertEqual(payload["views"].keys(),{s["id"] for s in systems})
                for s in systems:
                    self.assertEqual(len(payload["views"][s["id"]]),1+len(s["alternate_modes"]))
                if key=="rc-thor":
                    self.assertNotIn("nintendo.snes", payload["facts"])
                    self.assertEqual(len(payload["facts"]["nintendo.ds"]["display"]),2)
