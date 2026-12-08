import unittest

from tools._shared.catalog import read_json
from tools._shared.controllers import LABELS, controller_fit, layout_profiles, target_controls
from tools.mapping import REFERENCE_KINDS


class ControllerProfiles(unittest.TestCase):
    def test_layouts_reference_catalog_and_preserve_unknowns(self):
        profiles = layout_profiles()
        ids = [key for p in read_json("controller-layouts.json")["profiles"] for key in p["systems"]]
        self.assertEqual(len(ids), len(set(ids)))
        expected = {e["id"] for e in read_json("catalog.json") if e["kind"] not in REFERENCE_KINDS}
        self.assertEqual(set(profiles), expected)
        for key, profile in profiles.items():
            with self.subTest(system=key):
                self.assertTrue(profile["source"].startswith("https://"))
                self.assertNotEqual("per_title" in profile, "needs" in profile)
                self.assertIsNone(controller_fit(profile, {})[0])
                for shape in [profile, profile.get("alternative", {}), profile.get("variant", {})]:
                    if "needs" in shape:
                        self.assertTrue(shape["needs"])
                        self.assertLessEqual(shape["needs"].keys(), LABELS.keys())
                        self.assertTrue(all(type(n) is int and n > 0 for n in shape["needs"].values()))

    def test_host_expansions_and_matching_pocket_models(self):
        profiles = layout_profiles()
        for host, expansion in (("nintendo.nes", "nintendo.fds"), ("nintendo.n64", "nintendo.64dd"),
                                ("sega.mega-drive", "sega.32x"), ("nintendo.snes", "bandai.sufami-turbo"),
                                ("nec.pc-engine", "nec.pc-engine-cd"), ("atari.jaguar", "atari.jaguar-cd"),
                                ("snk.pocket", "snk.pocket-color")):
            self.assertEqual(profiles[host], profiles[expansion])

    def test_keypads_and_special_bindings_are_distinct_from_direct_fit(self):
        profiles = layout_profiles()
        pad = dict(dpads=1, face_buttons=2)
        for key in ("epoch.super-cassette-vision", "bandai.wonderswan", "atari.5200", "nintendo.pokemon-mini"):
            with self.subTest(system=key):
                profile = profiles[key]
                self.assertEqual(controller_fit(profile, profile["needs"])[0], 3)
                self.assertEqual(controller_fit(profile, profile["alternative"]["needs"])[0], 2)
        self.assertIsNone(controller_fit(profiles["atari.jaguar"], dict(pad, face_buttons=3))[0])
        self.assertEqual(controller_fit(profiles["snk.pocket"], pad)[0], 3)
        self.assertEqual(controller_fit(profiles["bandai.playdia"], pad)[0], 2)
        self.assertIsNone(controller_fit(profiles["sega.pico"], dict(pad, touch=True))[0])
        self.assertEqual(controller_fit(profiles["gamepark.gp32"], dict(pad, shoulders=0))[0], 1)
        self.assertEqual(controller_fit(profiles["sony.vita"], dict(pad, face_buttons=4, sticks=2, shoulders=2, touch=False))[0], 1)

    def test_unknown_travel_leaves_original_xbox_bumper_binding_open(self):
        profile = layout_profiles()["microsoft.xbox"]
        modern = read_json("controller-layouts.json")["baseline"]
        self.assertEqual(controller_fit(profile, modern)[0], 2)
        self.assertEqual(controller_fit(profile, dict(modern, analog_triggers=False))[0], 1)
        del modern["analog_triggers"]
        score, reason = controller_fit(profile, modern)
        self.assertIsNone(score)
        self.assertIn("needs verification of analog trigger support", reason)

    def test_n_gage_uses_two_primary_game_keys(self):
        profile = layout_profiles()["nokia.n-gage"]
        for buttons in (2, 4, 6):
            self.assertEqual(controller_fit(profile, dict(dpads=1, face_buttons=buttons))[0], 3)
        self.assertEqual(controller_fit(profile, dict(dpads=1, face_buttons=1))[0], 1)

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
