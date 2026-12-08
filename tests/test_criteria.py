import json
from itertools import combinations
from pathlib import Path
import subprocess
import unittest

from tools._shared.catalog import read_json
from tools._shared.criteria import criteria_data
from tools.mapping import mapping_review


class CriteriaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = criteria_data(mapping_review())

    def rank(self, key, criteria, scaling="aspect", row=None, mode=None):
        code = """const {rankPlacements} = require('./web/placement-ranking.js');
                  const args = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
                  console.log(JSON.stringify(rankPlacements(...args)));"""
        result = subprocess.run(["node", "-e", code], cwd=Path(__file__).resolve().parents[1],
                                input=json.dumps([row or self.rows[key], criteria, scaling, mode]), text=True,
                                capture_output=True, check=True)
        return json.loads(result.stdout)

    def test_arcade_models_have_title_dependent_performance_in_both_orientations(self):
        for catalog in ("mame", "fbneo"):
            for orientation, current in (("horizontal", "pocket-nova"), ("vertical", "cube-xx")):
                group = "arcade." + catalog + "-" + orientation
                got = self.rank(group, ["display", "performance"])
                self.assertEqual(got["first"], current)
                self.assertEqual(got["states"][current], "limited")
                self.assertFalse(got["outside"])
                self.assertNotIn("rg-ds", self.rows[group]["devices"])
                for entry in self.rows[group]["devices"].values():
                    self.assertIsNone(entry["catalog_score"])
        fb = self.rows["arcade.fbneo-vertical"]["devices"]
        self.assertEqual(fb["cube-xx"]["support"][0], 0)
        self.assertIn("ROCKNIX", fb["cube-xx"]["note"])
        self.assertIn("MAME", self.rows["arcade.mame-horizontal"]["devices"]["rg-sp"]["note"])
        self.assertGreater(fb["pocket-classic"]["support"][0], 0)

    def test_scaling_and_screen_gates_are_independent_of_model_evidence(self):
        for key in ("snk.pocket", "snk.pocket-color"):
            self.assertEqual(self.rank(key, ["display"])["first"], "cube-xx")
            self.assertEqual(self.rank(key, ["display"], "integer")["first"], "pocket-classic")
        ds = self.rank("nintendo.ds", ["display"])
        self.assertEqual(ds["first"], "rg-ds")
        self.assertEqual(ds["states"]["odin-3"], "excluded")

    def test_game_and_watch_needs_a_model_and_virtual_boy_has_a_flat_fit(self):
        for criteria in (["display"], ["support"], ["display", "performance", "support"]):
            family = self.rank("nintendo.game-and-watch", criteria)
            self.assertEqual(family["outside"], "Screen layout varies by model")
            self.assertEqual(family["states"], {})
        for scaling in ("aspect", "integer"):
            vb = self.rank("nintendo.virtual-boy", ["display"], scaling)
            self.assertEqual(vb["first"], "odin-3")
            self.assertIn("single-eye", vb["reasons"]["odin-3"])
            self.assertNotIn("rg-ds", vb["states"])

    def test_readding_rg477v_preserves_saturn_test_without_changing_default_collection(self):
        ids = {"rg477v", "pocket-nova", "cube-xx"}
        devices = [d for d in read_json("devices.json") if d["id"] in ids]
        row = criteria_data(mapping_review(), devices)["sega.saturn"]
        self.assertNotIn("rg477v", self.rows["sega.saturn"]["devices"])
        self.assertIn("Sega Rally", row["devices"]["rg477v"]["support"][1])
        for ordered in (devices, list(reversed(devices))):
            facts = dict(row, devices={d["id"]: row["devices"][d["id"]] for d in ordered})
            self.assertEqual(self.rank("", ["display"], row=facts)["states"],
                             {"rg477v": "equivalent", "pocket-nova": "equivalent"})
            for criteria in (["support"], ["display", "support"], ["display", "performance", "support"]):
                result = self.rank("", criteria, row=facts)
                self.assertEqual(result["first"], "rg477v")

    def test_user_priorities_resolve_conflicting_criteria(self):
        for key in ("sega.saturn", "sega.mega-drive", "sega.32x"):
            self.assertEqual(self.rank(key, ["controller", "display"])["first"], "pocket-classic")
            self.assertEqual(self.rank(key, ["display", "controller"])["first"], "pocket-nova")
        self.assertFalse(self.rank("nintendo.wii", ["controller"])["first"])
        self.assertEqual(self.rank("nintendo.ds", ["controller"])["first"], "rg-ds")
        def facts(coverage, score, support):
            return dict(limit="", display=[["test", coverage, coverage]], tier=4,
                        rating="comfortable", catalog_score=score, support=[support, "route"])
        row = dict(devices={"screen": facts(100, 85, 2), "speed": facts(80, 100, 2),
                            "route": facts(70, 85, 4)}, demand=dict(tier=4, note=""))
        for order, expected in ((["display", "performance", "support"], "screen"),
                                (["performance", "support", "display"], "speed"),
                                (["support", "performance", "display"], "route")):
            self.assertEqual(self.rank("", order, row=row)["first"], expected)

    def test_controller_only_arcade_and_ordinary_handheld(self):
        arcade = self.rank("arcade.fbneo-horizontal", ["controller"])
        self.assertIn("depend on the game", arcade["outside"])
        self.assertFalse(arcade["first"])
        self.assertTrue(self.rank("arcade.fbneo-horizontal", ["display", "controller"])["first"])
        for key in ("snk.pocket", "snk.pocket-color"):
            result = self.rank(key, ["controller"])
            self.assertEqual(result["states"]["pocket-classic"], "equivalent")
            self.assertEqual(result["states"]["pocket-nova"], "equivalent")

    def test_output_frames_choose_devices_by_distinct_aspect(self):
        for key in ("microsoft.xbox", "microsoft.xbox-360", "sony.ps3"):
            with self.subTest(system=key):
                self.assertEqual(set(self.rows[key]["shapes"]), {"4:3", "16:9"})
                ranked = self.rank(key, ["display"])
                self.assertEqual({k for k, v in ranked["states"].items() if v == "mode"},
                                 {"pocket-nova", "odin-3"})
                self.assertEqual(ranked["states"], self.rank(key, ["display"], "integer")["states"])

    def test_ngage_uses_the_same_full_panel_geometry_as_the_explorer(self):
        key = "nokia.n-gage"
        row = self.rows[key]
        self.assertEqual(row["shapes"], ["11:13"])
        for device, aspect, integer in (("cube-xx", 84.6, 63.6), ("pocket-classic", 73.7, 68.3)):
            self.assertEqual(row["devices"][device]["display"][0][1:], [aspect, integer])
        for scaling, winner in (("aspect", "cube-xx"), ("integer", "pocket-classic")):
            for criteria in (["display"], ["controller", "display"]):
                self.assertEqual(self.rank(key, criteria, scaling)["first"], winner)
        controls = self.rank(key, ["controller"])["states"]
        self.assertEqual(controls["cube-xx"], "equivalent")
        self.assertEqual(controls["pocket-classic"], "equivalent")

    def test_single_lynx_placement_compares_only_the_chosen_orientation(self):
        key = "atari.lynx"
        for scaling, landscape in (("integer", "pocket-nova"), ("aspect", "rg-sp")):
            for criteria in (["controller", "display"], ["controller", "display", "performance"]):
                result = self.rank(key, criteria, scaling, mode=0)
                self.assertEqual(result["first"], landscape)
                self.assertNotIn("Portrait", result["reasons"][landscape])
                result = self.rank(key, criteria, scaling, mode=1)
                self.assertEqual(result["first"], "cube-xx")
                self.assertEqual(result["sourceModes"]["cube-xx"], 1)
                self.assertNotIn("Landscape", result["reasons"]["cube-xx"])

    def test_single_display_mode_retains_paired_screen_and_integer_fallback(self):
        result = self.rank("nintendo.wii-u", ["display"], "integer", mode=5)
        reason = result["reasons"]["rg-ds"]
        self.assertIn("TV output 4:3", reason)
        self.assertIn("GamePad panel", reason)
        self.assertNotIn("TV output 16:9 ·", reason)
        key = "nintendo.switch"
        row = self.rows[key]
        small = dict(row, devices={k:row["devices"][k] for k in ("cube-xx", "pocket-classic")})
        result = self.rank(key, ["display"], "integer", small, mode=1)
        self.assertEqual(result["first"], self.rank(key, ["display"], "aspect", small, mode=1)["first"])
        self.assertIn("Compared Aspect fit", result["reasons"]["cube-xx"])

    def test_output_modes_use_their_own_grid_and_explain_aspect_fallback(self):
        for key in ("microsoft.xbox-one", "sony.ps4"):
            self.assertEqual(self.rows[key]["devices"]["odin-3"]["display"][0][1:], [100.0, 100.0])
        key = "nintendo.switch"
        row = self.rows[key]
        ranked = self.rank(key, ["display"], "integer")
        self.assertEqual(ranked["sourceModes"], {"pocket-nova": 0, "odin-3": 1})
        small = dict(row, devices={k: row["devices"][k] for k in ("cube-xx", "pocket-classic")})
        fallback = self.rank(key, ["display"], "integer", small)
        self.assertEqual(fallback["first"], self.rank(key, ["display"], "aspect", small)["first"])
        self.assertIn("Compared Aspect fit", fallback["reasons"]["cube-xx"])
        key = "gce.vectrex"
        self.assertIsNone(self.rows[key]["devices"]["cube-xx"]["display"][0][2])
        self.assertIn("Only the frame shape is known", self.rank(key, ["display"], "integer")["reasons"]["cube-xx"])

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
        criteria = ["display", "performance", "support", "controller"]
        selections = [list(c) for count in range(1, len(criteria) + 1) for c in combinations(criteria, count)]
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
                            elif fact.get("proxy"):
                                self.assertGreater(fact["proxy"]["score"], 0)
                                self.assertIn(role, ("inferred", "lead"))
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

    def test_rg477v_and_nova_with_and_without_performance(self):
        pair = [d for d in read_json("devices.json") if d["id"] in {"rg477v", "pocket-nova"}]
        rows = criteria_data(mapping_review(), devices=pair)
        cases = [
            ("sony.playstation", "rg477v", "primary", 100, 100),
            ("sony.ps2", "pocket-nova", "primary", 90, 98),
            ("nintendo.switch", "pocket-nova", "limited", 60, 88),
            ("sony.ps3", "pocket-nova", "limited", 10, 40),
            ("microsoft.xbox-360", "pocket-nova", "inferred", None, None),
            ("microsoft.xbox-one", "pocket-nova", "inferred", None, None),
        ]
        for key, winner, role, rg, nova in cases:
            row = rows[key]
            with self.subTest(system=key):
                self.assertEqual([row["devices"][d]["catalog_score"] for d in ("rg477v", "pocket-nova")], [rg, nova])
                for order in [pair, list(reversed(pair))]:
                    ordered = dict(row, devices={d["id"]: row["devices"][d["id"]] for d in order})
                    geometric = self.rank("", ["display"], row=ordered)
                    self.assertEqual(set(geometric["states"].values()), {"equivalent"})
                    self.assertEqual(geometric["first"], order[0]["id"])
                    ranked = self.rank("", ["display", "performance"], row=ordered)
                    self.assertEqual((ranked["first"], ranked["states"][winner]), (winner, role))
        fact = rows["microsoft.xbox-360"]["devices"]["pocket-nova"]
        self.assertEqual(fact["proxy"], dict(anchor="PlayStation 3", score=40, generation=7))
        self.assertIsNone(fact["rating"])
        self.assertIsNone(rows["nintendo.switch"]["devices"]["pocket-nova"]["proxy"])
        self.assertIsNone(rows["sony.vita"]["devices"]["rg477v"]["proxy"])

    def test_generation_estimate_preserves_unknown_scores_and_support(self):
        for score, expected in [(None, ""), (0, ""), (40, "model")]:
            proxy = None if score is None else dict(score=score, anchor="PlayStation 3", generation=7)
            fact = dict(limit="", display=[], rating=None, tier=4, support=[0, "No route"], proxy=proxy)
            row = dict(devices=dict(model=fact), demand=dict(tier=5, note="Advanced workload"))
            self.assertEqual(self.rank("", ["performance"], row=row)["first"], expected)
            self.assertFalse(self.rank("", ["performance", "support"], row=row)["first"])

    def test_third_model_cannot_erase_known_score_comparisons(self):
        devices = {k: dict(limit="", display=[["4:3", 100, 100]], rating="mixed", support=[0, ""],
                           note="Test", tier=4, catalog_score=v)
                   for k, v in [("lower", 20), ("higher", 88), ("ungraded", None)]}
        row = dict(devices=devices, demand=dict(tier=3, note=""))
        result = self.rank("", ["display", "performance"], row=row)
        self.assertNotIn("lower", result["states"])
        self.assertEqual(result["states"]["ungraded"], "limited")
        for k, scores in [("lower", [90, 30, 60, 10]), ("higher", [98, 60, 88, 40]),
                          ("ungraded", [100, 60, 80, None])]:
            devices[k].update(rating="comfortable", catalog_score=100, headroom=scores)
        self.assertEqual(self.rank("", ["performance"], row=row)["states"],
                         {"lower": "equivalent", "ungraded": "equivalent"})

    def test_original_system_chronology(self):
        history = read_json("system-history.json")
        upstream = {s["key"]: s for s in read_json("imports/batocera.json")}
        self.assertLessEqual(history["systems"].keys(), self.rows.keys())
        for key, row in self.rows.items():
            h = row["history"]
            if row["kind"] in {"handheld", "console"}:
                self.assertIsInstance(h["year"], int, key)
            if "year" in h:
                self.assertTrue(1950 <= h["year"] <= 2026)
                src, _, item = h["year_source"].partition("#")
                self.assertIn(src, history["sources"])
                if src == "batocera":
                    self.assertEqual(h["year"], upstream[item]["release_year"])
            if "generation" in h:
                self.assertIn(h["generation_source"], history["sources"])
                self.assertIn(h["generation_family"], {"handheld", "home console", "hybrid"})
        for key, year, gen, family in [
                ("nintendo.game-boy", 1989, 4, "handheld"), ("nintendo.ds", 2004, 7, "handheld"),
                ("sony.ps3", 2006, 7, "home console"), ("microsoft.xbox-360", 2005, 7, "home console"),
                ("nintendo.switch", 2017, 8, "hybrid")]:
            h = self.rows[key]["history"]
            self.assertEqual((h["year"], h["generation"], h["generation_family"]), (year, gen, family))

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
