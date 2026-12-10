import unittest
from fractions import Fraction

from tools._shared.catalog import read_json
from tools._shared.criteria import display_facts, hardware_limit
from tools._shared.recommendations import display_shortlist
from tools.compare import compare
from tools.explorer import build_data


class DisplayReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.systems = {row["id"]: row for row in build_data()["systems"]}
        cls.rg_ds = next(d for d in read_json("devices.json") if d["id"] == "rg-ds")

    def test_model_3_uses_board_raster_and_core_presentation(self):
        board = self.systems["sega.model3"]
        mode = board["mode"]
        groups = [
            g
            for g in read_json("imports/arcade-displays.json")["mame"]["groups"]
            if g["driver"] == "sega/model3.cpp"
        ]
        self.assertTrue(groups)
        for g in groups:
            self.assertEqual(len(g["displays"]), 1)
            self.assertEqual(g["displays"][0]["grid"], [496, 384])
            self.assertEqual(g["displays"][0]["orientation"], "horizontal")
        self.assertEqual(mode["raster_px"], [496, 384])
        self.assertEqual(Fraction(*mode["raster_px"]) * Fraction(*mode["par"]), Fraction(4, 3))
        result = board["results"]["pocket-nova"]
        self.assertEqual(result["gate"], "pass")
        self.assertEqual(
            result["views"]["Whole scanlines"], {"active": (1024, 768), "frame": [1024, 768], "scale": 2}
        )

    def test_model_3_prefers_native_and_identifies_half_when_needed(self):
        from tools._shared.criteria import display_facts
        from tools._shared.display_geometry import geometry

        mode = self.systems["sega.model3"]["mode"]
        atlas = next(
            m for m in read_json("handheld-models.json")["models"] if m["id"] == "rc-acer-predator-atlas-8"
        )
        for panel, scale, active in [(atlas["panel_px"], 3, (1536, 1152)), ([640, 480], 1, (512, 384))]:
            fit = geometry(mode, panel)["Whole scanlines"]
            self.assertEqual((fit["scale"], fit["active"]), (scale, active))
            self.assertNotIn("output_setting", fit)
        small = display_facts({"panel_px": [320, 240]}, [mode], {})[0]
        self.assertEqual((small["scale"], small["integer_coverage"]), (1, 64))
        self.assertIn("Half", small["output_setting"])
        self.assertNotIn("Whole scanlines", geometry(mode, [255, 192]))

    def test_wii_u_tv_mode_changes_only_the_upper_picture(self):
        wiiu = self.systems["nintendo.wii-u"]
        modes = [wiiu] + wiiu["alternate_modes"]
        self.assertEqual(len(modes), 7)
        for entry in modes:
            dar = entry["mode"]["display_dar"]
            self.assertEqual(entry["results"]["odin-3"]["gate"], "excluded")
            screens = entry["results"]["rg-ds"]["screen_fits"]
            tv = screens["upper"]
            self.assertEqual(tv["source"], entry["mode"]["active_px"])
            self.assertEqual(tv["integer"], [640, 480] if dar == [4, 3] else None)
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
        facts = display_facts(self.rg_ds, modes, obs)
        for fit, mode in zip(facts, modes):
            expected = (100, 1) if mode["display_dar"] == [4, 3] else (75, 0)
            self.assertEqual((round(fit["aspect_coverage"]), fit["scale"]), expected)
        self.assertEqual((facts[-1]["label"], facts[-1]["scale"]), ("GamePad panel", 0))
        models = read_json("handheld-models.json")["models"]
        for model in [m for m in models if m["id"] in {"rc-anbernic-rg-ds-plus", "rc-anbernic-rg-dds"}]:
            fits = display_facts(model, modes, obs)
            self.assertEqual(
                [f["scale"] for f in fits], [1 if m["output_lines"] == 480 else 0 for m in modes] + [1]
            )
        trial = dict(
            self.rg_ds,
            id="asymmetric",
            panels={"upper": {"px": [1920, 1080]}, "lower": {"px": [854, 480], "touch": True}},
        )
        devices = [self.rg_ds, trial]
        leaders, comparisons = display_shortlist(obs, modes, devices)
        self.assertCountEqual(leaders, [d["id"] for d in devices])
        self.assertEqual([v["mode"] for v in comparisons], [v["label"] for v in facts])
        self.assertEqual(comparisons[0]["coverage"]["asymmetric"], [100.0, 44.4])
        self.assertEqual(comparisons[-1]["coverage"]["asymmetric"], [100.0, 100.0])
        trial["panels"]["upper"]["px"] = None
        self.assertFalse(display_facts(trial, modes, obs))
        self.assertEqual(display_shortlist(obs, modes, devices)[1], [])
        trial["panels"]["lower"]["touch"] = False
        self.assertIn("touch", hardware_limit(obs, trial))
