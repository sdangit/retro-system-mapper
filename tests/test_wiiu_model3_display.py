import unittest
from fractions import Fraction

from tools._shared.catalog import read_json
from tools.compare import compare
from tools._shared.criteria import display_facts, hardware_limit
from tools.explorer import build_data
from tools._shared.recommendations import display_shortlist


class DisplayReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.systems = {row["id"]: row for row in build_data()["systems"]}
        cls.rg_ds = next(d for d in read_json("devices.json") if d["id"] == "rg-ds")

    def test_model_3_uses_board_raster_and_core_presentation(self):
        board = self.systems["sega.model3"]
        mode = board["mode"]
        groups = [g for g in read_json("imports/arcade-displays.json")["mame"]["groups"]
                  if g["driver"] == "sega/model3.cpp"]
        self.assertTrue(groups)
        for g in groups:
            self.assertEqual(len(g["displays"]), 1)
            self.assertEqual(g["displays"][0]["grid"], [496, 384])
            self.assertEqual(g["displays"][0]["orientation"], "horizontal")
        self.assertEqual(mode["raster_px"], [496, 384])
        self.assertEqual(Fraction(*mode["raster_px"]) * Fraction(*mode["par"]), Fraction(4, 3))
        result = board["results"]["pocket-nova"]
        self.assertEqual(result["gate"], "pass")
        self.assertEqual(result["views"], {"Aspect fit": {"active": [1280, 960]}})

    def test_wii_u_tv_mode_changes_only_the_upper_picture(self):
        wiiu = self.systems["nintendo.wii-u"]
        modes = [wiiu] + wiiu["alternate_modes"]
        self.assertEqual(len(modes), 7)
        for entry in modes:
            dar = entry["mode"]["display_dar"]
            self.assertNotIn("active_px", entry["mode"])
            self.assertEqual(entry["results"]["odin-3"]["gate"], "excluded")
            screens = entry["results"]["rg-ds"]["screen_fits"]
            tv = screens["upper"]
            self.assertIsNone(tv["integer"])
            self.assertIsNone(tv["source"])
            self.assertEqual(tv["aspect"], [640, 360] if dar == [16, 9] else [640, 480])
            self.assertEqual(screens["lower"]["source"], [854, 480])
            self.assertEqual(screens["lower"]["aspect"], [640, 360])
            self.assertIsNone(screens["lower"]["integer"])
        summary = compare("nintendo.wii-u")
        self.assertIn("TV · 16:9 output", summary)
        self.assertIn("GamePad · no integer fit", summary)
        self.assertNotIn("None×", summary)

    def test_wii_u_compares_both_output_shapes_and_touch_panel(self):
        obs = self.systems["nintendo.wii-u"]
        modes = [obs["mode"]] + [entry["mode"] for entry in obs["alternate_modes"]]
        shapes = {(16, 9): "output frame", (4, 3): "output frame"}
        facts = display_facts(self.rg_ds, [], obs, shapes)
        self.assertEqual(facts, [["TV output 16:9", 75.0, None], ["TV output 4:3", 100.0, None],
                                 ["GamePad panel", 75.0, 0.0]])
        trial = dict(self.rg_ds, id="asymmetric", panels={"upper": {"px": [1920, 1080]},
                                                           "lower": {"px": [854, 480], "touch": True}})
        devices = [self.rg_ds, trial]
        leaders, comparisons = display_shortlist(obs, modes, devices)
        self.assertCountEqual(leaders, [d["id"] for d in devices])
        self.assertEqual([v["mode"] for v in comparisons], [v[0] for v in facts])
        self.assertEqual(comparisons[0]["coverage"]["asymmetric"], [100.0, None])
        self.assertEqual(comparisons[-1]["coverage"]["asymmetric"], [100.0, 100.0])
        trial["panels"]["upper"]["px"] = None
        self.assertFalse(display_facts(trial, [], obs, shapes))
        self.assertEqual(display_shortlist(obs, modes, devices)[1], [])
        trial["panels"]["lower"]["touch"] = False
        self.assertIn("touch", hardware_limit(obs, trial, {"screen_gate": "pass"}, {}))
