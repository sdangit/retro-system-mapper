import unittest

from tools.catalog import read_json
from tools.controllers import controller_fit, layout_profiles, target_controls


class ControllerProfiles(unittest.TestCase):
    def test_layouts_reference_catalog_and_preserve_unknowns(self):
        profiles = layout_profiles()
        ids = [key for p in read_json("controller-layouts.json")["profiles"] for key in p["systems"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertLessEqual(set(profiles), {e["id"] for e in read_json("catalog.json")})
        for profile in profiles.values():
            self.assertTrue(profile["source"].startswith("https://"))
            self.assertIsNone(controller_fit(profile, {})[0])

    def test_variants_cover_controls_and_only_verified_geometry_earns_preference(self):
        models = target_controls([{"id": k} for k in ("pocket-classic", "pocket-classic-4", "pocket-nova")])
        profiles = layout_profiles()
        for key in ("sega.saturn", "sega.mega-drive"):
            self.assertEqual(controller_fit(profiles[key], models["pocket-classic"])[0], 4)
        four = models["pocket-classic-4"]
        level, detail = controller_fit(profiles["sega.mega-drive"], four)
        self.assertEqual(level, 3)
        self.assertIn("Optional six-button pad needs remapping", detail)
        self.assertEqual(controller_fit(profiles["sega.saturn"], four)[0], 2)
        self.assertEqual(controller_fit(profiles["nintendo.n64"], four)[0], 1)
        self.assertEqual(controller_fit(profiles["nintendo.n64"], models["pocket-nova"])[0], 2)

    def test_standard_gamepad_subsets_and_special_inputs(self):
        pad = read_json("controller-layouts.json")["baseline"]
        profiles = layout_profiles()
        for key in ("microsoft.xbox-one", "nintendo.switch", "sony.ps4", "nintendo.game-boy"):
            self.assertEqual(controller_fit(profiles[key], pad)[0], 3)
        self.assertEqual(controller_fit(profiles["nintendo.game-boy"], {"dpads": 1, "face_buttons": 2})[0], 3)
        self.assertEqual(controller_fit(profiles["nintendo.virtual-boy"], pad)[0], 2)
        self.assertEqual(controller_fit(profiles["nintendo.virtual-boy"], dict(pad, dpads=2))[0], 3)
        self.assertIsNone(controller_fit(profiles["nintendo.wii"], pad)[0])
