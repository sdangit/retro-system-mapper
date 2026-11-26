import json
from pathlib import Path
import subprocess
import unittest

from tools.catalog import read_json
from tools.criteria import criteria_data
from tools.mapping import mapping_review


class CriteriaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = criteria_data(mapping_review())

    def rank(self, key, criteria, scaling="aspect", row=None):
        code = """const {rankPlacements} = require('./web/placement-ranking.js');
                  const args = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
                  console.log(JSON.stringify(rankPlacements(...args)));"""
        result = subprocess.run(["node", "-e", code], cwd=Path(__file__).resolve().parents[1],
                                input=json.dumps([row or self.rows[key], criteria, scaling]), text=True,
                                capture_output=True, check=True)
        return json.loads(result.stdout)

    def test_scaling_and_screen_gates_are_independent_of_model_evidence(self):
        for key in ("snk.pocket", "snk.pocket-color"):
            self.assertEqual(self.rank(key, ["display"])["first"], "cube-xx")
            self.assertEqual(self.rank(key, ["display"], "integer")["first"], "pocket-classic")
        ds = self.rank("nintendo.ds", ["display"])
        self.assertEqual(ds["first"], "rg-ds")
        self.assertEqual(ds["states"]["odin-3"], "excluded")

    def test_output_frames_choose_devices_by_distinct_aspect(self):
        for key in ("microsoft.xbox", "microsoft.xbox-360", "sony.ps3"):
            with self.subTest(system=key):
                self.assertEqual(set(self.rows[key]["shapes"]), {"4:3", "16:9"})
                ranked = self.rank(key, ["display"])
                self.assertEqual({k for k, v in ranked["states"].items() if v == "mode"},
                                 {"pocket-nova", "odin-3"})
                self.assertEqual(ranked["states"], self.rank(key, ["display"], "integer")["states"])

    def test_panel_output_and_vector_references_do_not_invent_a_game_grid(self):
        for key, shape, winner in (
                ("nintendo.switch", "16:9", "odin-3"), ("sony.vita", "30:17", "odin-3"),
                ("microsoft.xbox-one", "16:9", "odin-3"), ("sony.ps4", "16:9", "odin-3"),
                ("nokia.n-gage", "11:13", "cube-xx"), ("gce.vectrex", "33:41", "cube-xx")):
            with self.subTest(system=key):
                self.assertEqual(self.rows[key]["shapes"], [shape])
                self.assertEqual(self.rank(key, ["display"], "integer")["first"], winner)
                measures = self.rows[key]["devices"][winner]["display"]
                self.assertEqual(len(measures), 1)
                self.assertIsNone(measures[0][2])

    def test_dual_screen_reservation_applies_before_ranking(self):
        eligible = {e["id"] for e in read_json("catalog.json") if e.get("required_physical_screens") == 2}
        self.assertEqual({key for key, row in self.rows.items() if "rg-ds" in row["devices"]}, eligible)
        self.assertTrue(all("Dual screen" in self.rows[key]["shapes"] for key in eligible))
        for row in mapping_review()["records"]:
            if row["entity"] not in eligible:
                self.assertFalse(any(p["device"] == "rg-ds" for p in row["proposals"]))
        self.assertEqual(self.rank("nintendo.ds", ["display","performance","support"])["first"], "rg-ds")

    def test_lighter_workload_uses_the_less_powerful_equally_good_screen(self):
        def device(tier):
            return dict(limit="", display=[["4:3", 100, 100]], tier=tier, support=[4,"Run on device."], rating=None)
        row = dict(devices={"older": device(2), "newer": device(4)}, demand=dict(tier=2, note="Test"))
        self.assertEqual(self.rank("", ["display"], row=row)["states"], {"older":"equivalent","newer":"equivalent"})
        self.assertEqual(self.rank("", ["display","performance"], row=row)["first"], "older")
        row["demand"]["tier"] = 4
        self.assertEqual(self.rank("", ["display","performance"], row=row)["first"], "newer")
        row["demand"]["tier"] = 6
        self.assertFalse(self.rank("", ["performance"], row=row)["first"])

    def test_performance_provenance_and_catalog_coverage(self):
        data = read_json("performance.json")
        self.assertEqual(set(read_json("system-demand.json")["systems"]), set(self.rows))
        for profile in data["devices"].values():
            self.assertTrue(profile["sources"])
            for key, rating in profile["systems"].items():
                self.assertIn(key,self.rows)
                self.assertIn(rating["rating"], ("comfortable", "mixed", "poor"))
                self.assertTrue(rating["note"] and rating["sources"])
                self.assertLessEqual(set(rating["sources"]),data["sources"].keys())
        self.assertGreaterEqual(self.rows["sony.ps3"]["devices"]["odin-3"]["support"][0], 2)
        self.assertNotIn("route_os",data["devices"]["pocket-nova"]["systems"]["sony.ps3"])
        self.assertEqual(self.rank("sony.ps3",["performance"])["states"]["odin-3"],"limited")
