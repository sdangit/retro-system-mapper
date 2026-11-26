import json
from itertools import combinations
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

    def test_every_selected_criterion_has_evidence_on_the_placed_device(self):
        # One Node process exercises the browser ranker for the complete catalog.
        criteria = ["display", "performance", "support"]
        selections = [list(c) for count in (1, 2, 3) for c in combinations(criteria, count)]
        script = """const {rankPlacements} = require('./web/placement-ranking.js');
                    const [rows, selections] = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
                    const out = [];
                    for (const c of selections) for (const s of ['aspect','integer']) {
                      const results = Object.entries(rows).map(([key,row]) => {
                        const r = rankPlacements(row,c,s);
                        return [key, r.first, r.states, r.outside];
                      });
                      out.push([c,s,results]);
                    }
                    console.log(JSON.stringify(out));"""
        result = subprocess.run(["node", "-e", script], cwd=Path(__file__).resolve().parents[1],
                                input=json.dumps([self.rows, selections]), capture_output=True, text=True, check=True)
        for selected, scaling, results in json.loads(result.stdout):
            for key, first, states, outside in results:
                with self.subTest(system=key, criteria=selected, scaling=scaling):
                    row = self.rows[key]
                    placed = {k:v for k,v in states.items() if v != "excluded"}
                    self.assertEqual(bool(first), bool(placed))
                    self.assertEqual(bool(outside), not placed)
                    if first:
                        self.assertIn(first, placed)
                    if key == "runtime.z-machine":
                        self.assertIn("Command entry unverified", outside)
                        self.assertIn("computer fallback", outside)
                    for device, role in placed.items():
                        fact = row["devices"][device]
                        self.assertFalse(fact["limit"] or fact["input_pending"])
                        if "display" in selected:
                            self.assertTrue(fact["display"])
                        else:
                            self.assertNotEqual(role, "secondary")
                        if "support" in selected:
                            self.assertGreater(fact["support"][0], 0)
                            if fact["support"][0] == 1:
                                self.assertEqual(role, "lead")
                        if "performance" in selected:
                            if fact["rating"]:
                                self.assertIn(fact["rating"], ("comfortable","mixed"))
                            else:
                                self.assertIsNotNone(row["demand"]["tier"])
                                self.assertGreaterEqual(fact["tier"], row["demand"]["tier"])

    def test_adding_performance_preserves_best_viable_display_and_requires_joint_evidence(self):
        def device(display, tier):
            return dict(display=display, tier=tier, rating=None, support=[2, "Documented route."], limit="")
        row = dict(demand=dict(tier=2, note="Test"), devices={
            "best_screen": device([["16:9", 100, 100]], 4),
            "closest_tier": device([["16:9", 75, 75]], 2)})
        self.assertEqual(self.rank("", ["display","performance"], row=row)["first"], "best_screen")
        self.assertEqual(self.rank("", ["performance"], row=row)["states"], {"closest_tier": "primary"})
        row["devices"]["best_screen"]["rating"] = "poor"
        self.assertEqual(self.rank("", ["display","performance"], row=row)["first"], "closest_tier")
        row["devices"]["closest_tier"]["display"] = []
        self.assertFalse(self.rank("", ["display","performance"], row=row)["first"])
        self.assertEqual(self.rank("", ["performance"], row=row)["first"], "closest_tier")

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
