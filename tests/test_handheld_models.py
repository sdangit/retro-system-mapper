import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from maintainer.handheld_models import imported_controls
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

    def test_rg_47g1_display_and_controls(self):
        key = "rc-anbernic-rg-47g1"
        model = next(m for m in read_json("handheld-models.json")["models"] if m["id"] == key)
        self.assertEqual(model["panel_px"], [1280, 960])
        self.assertEqual(model["size"], "4.7")
        self.assertEqual(model["physical_screens"], 1)
        self.assertEqual(model["ram_options"], ["4 GB", "8 GB"])
        self.assertIn("RG47G1", next(m for m in index() if m["id"] == key)["aliases"])
        controls = model["controls"]
        self.assertTrue(controls["touch"])
        self.assertEqual(controls["dpads"], 1)
        self.assertEqual(controls["face_buttons"], 4)
        for pair in ("sticks", "stick_clicks", "shoulders", "triggers"):
            self.assertEqual(controls[pair], 2)
        self.assertNotIn("analog_triggers", controls)

    def test_variants_and_two_physical_panels(self):
        models = {m["id"]: m for m in read_json("handheld-models.json")["models"]}
        self.assertEqual(models["rc-thor"]["panels"]["lower"]["px"], [1240, 1080])
        self.assertEqual(models["rc-ayaneo-flip-ds"]["panels"]["lower"], {"px": [960, 640], "touch": True})
        self.assertEqual(models["rc-anbernic-rg-ds-plus"]["panels"]["lower"]["px"], [1024, 768])
        self.assertIsNone(models["rc-ayaneo-pocket-s"]["panel_px"])
        self.assertTrue(models["rc-ayaneo-flip-ds"]["sheet"]["row"] > 1)
        self.assertNotEqual(models["rg-sp"]["source_id"], models["rc-rg-35xx-sp"]["source_id"])
        self.assertEqual(models["rc-2ds"]["physical_screens"], 1)
        self.assertNotIn("panel_arrangement", models["rc-2ds"])
        for key in ("rg-ds", "rc-thor", "rc-anbernic-rg-ds-plus", "rc-anbernic-rg-dds"):
            self.assertEqual(models[key]["panel_arrangement"], "stacked")
            self.assertTrue(models[key]["hardware_source"].startswith("https://"))

    def test_input_descriptions_distinguish_optional_uncertain_and_absent_controls(self):
        record = {"id": "sample", "thumbstickLayout": "Double", "analogs": True}
        row = [""] * 57
        for description, expected in (
            ("Dual thumbsticks (No L3/R3)", 0),
            ("Dual thumbsticks (L3/R3?)", None),
            ("Dual thumbsticks (L3/R3, Hall?)", 2),
            ("Single thumbstick (L3?)", None),
            ("Single thumbstick (L3, Hall)", 1),
            ("With optional mini dock:\nDual thumbsticks (L3/R3)", 0),
        ):
            row[45] = description
            self.assertEqual(imported_controls(record, row).get("stick_clicks"), expected, description)
        row[48] = "Onscreen Keyboard button"
        self.assertNotIn("text_entry", imported_controls(record, row))
        row[48] = "Full QWERTY keyboard (backlit)"
        self.assertTrue(imported_controls(record, row)["text_entry"])

    def test_imported_hardware_matches_the_reviewed_model_and_revision(self):
        models = {m["id"]: m for m in read_json("handheld-models.json")["models"]}
        self.assertEqual(models["rc-rg-35xx"]["sheet"]["name"], "RG35XX 2024")
        self.assertEqual(models["rc-retroid-pocket-6"]["controls"]["sticks"], 2)
        self.assertEqual(models["rc-r36s"]["controls"]["stick_clicks"], 2)
        self.assertEqual(models["rc-trimui-smart-pro"]["controls"]["stick_clicks"], 0)
        self.assertEqual(models["rc-gkd-mini-plus"]["controls"]["sticks"], 0)
        self.assertEqual(models["rc-psp-go"]["controls"]["face_buttons"], 4)
        self.assertEqual(models["rc-rg-351p"]["panel_px"], [480, 320])
        self.assertEqual(models["rc-rg-280v"]["panel_px"], [320, 240])
        self.assertIsNone(models["rc-ayaneo-geek-1s"]["panel_px"])
        self.assertNotIn("ps3", models["rc-ds"]["performance_scores"])
        self.assertEqual(models["cube-xx"]["performance_scores"]["ps3"], 0)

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
            for key in (
                "rc-anbernic-rg-dds",
                "rg-ds",
                "cube-xx",
                "g350",
                "rg-sp",
                "rg477v",
                "pocket-classic",
                "odin-3",
                "rc-digi-dock-2",
                "pocket-classic-4",
            ):
                payload = json.loads(assets[key].read_text().split("]=", 1)[1].rstrip(";\n"))
                self.assertEqual(payload["device"]["id"], key)
                self.assertEqual(payload["views"].keys(), {s["id"] for s in systems})
                for s in systems:
                    self.assertEqual(len(payload["views"][s["id"]]), 1 + len(s["alternate_modes"]))
                if key == "odin-3":
                    self.assertEqual(payload["device"]["controls"]["face_buttons"], 4)
                    self.assertEqual(payload["device"]["controls"]["sticks"], 2)
                if key == "pocket-classic-4":
                    self.assertEqual(payload["device"]["controls"]["face_buttons"], 4)
                    self.assertNotIn(
                        "classic-te", payload["performance"]["systems"]["sega.saturn"]["sources"]
                    )
                if key == "rc-anbernic-rg-dds":
                    self.assertEqual(payload["device"]["panel_arrangement"], "stacked")
                    self.assertTrue(payload["facts"]["nintendo.snes"]["fallback_only"])
                    self.assertEqual(len(payload["facts"]["nintendo.ds"]["display"]), 2)
