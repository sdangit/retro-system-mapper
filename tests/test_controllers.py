import unittest

from tools._shared.catalog import read_json
from tools._shared.controllers import (
    LABELS,
    check_input_scheme,
    controller_assessment,
    controller_fit,
    layout_profiles,
    reviewed_core_inputs,
    target_controls,
)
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
                self.assertEqual(sum(field in profile for field in ("per_title", "needs", "unreviewed")), 1)
                self.assertIsNone(controller_fit(profile, {})[0])
                for shape in [profile, profile.get("alternative", {}), profile.get("variant", {})]:
                    if "needs" in shape:
                        self.assertTrue(shape["needs"])
                        self.assertLessEqual(shape["needs"].keys(), LABELS.keys())
                        self.assertTrue(all(type(n) is int and n > 0 for n in shape["needs"].values()))

    def test_host_expansions_and_matching_pocket_models(self):
        profiles = layout_profiles()
        for host, expansion in (
            ("nintendo.nes", "nintendo.fds"),
            ("nintendo.n64", "nintendo.64dd"),
            ("sega.mega-drive", "sega.32x"),
            ("nintendo.snes", "bandai.sufami-turbo"),
            ("nec.pc-engine", "nec.pc-engine-cd"),
            ("atari.jaguar", "atari.jaguar-cd"),
            ("snk.pocket", "snk.pocket-color"),
        ):
            # Hardware is shared; firmware/media commands and supported cores can differ.
            self.assertEqual(
                {k: v for k, v in profiles[host].items() if k != "core_inputs"},
                {k: v for k, v in profiles[expansion].items() if k != "core_inputs"},
            )

    def test_core_inputs_resolve_to_catalog_and_document_their_scope(self):
        cores = read_json("imports/libretro-cores.json")["cores"]
        systems = {e["id"] for e in read_json("catalog.json")}
        for entry in cores.values():
            self.assertLessEqual(entry["systems"].keys(), systems)
        for system, records in reviewed_core_inputs().items():
            self.assertIn(system, systems)
            self.assertEqual(len(records), len({r["core_id"] for r in records}))
            for r in records:
                with self.subTest(system=system, core=r["core"]):
                    if r["core_id"] not in cores:
                        self.assertTrue(
                            any(
                                url.endswith("/" + r["core_id"] + "_libretro.info")
                                for url in r.get("sources", [])
                            )
                        )
                    self.assertTrue(r["note"] and r["source"].startswith("https://") and r["revision"])
                    self.assertTrue(r["routes"] or r["gaps"])
                    for route in r["routes"]:
                        self.assertTrue(route["needs"] and route["name"])
                        self.assertLessEqual(route["needs"].keys(), LABELS.keys())
                        self.assertTrue(all(type(v) is int and v > 0 for v in route["needs"].values()))
                        self.assertIn(route.get("scope"), (None, "per_title"))

    def test_optional_controller_preserves_standard_fit_and_reports_remap(self):
        profile = layout_profiles()["atari.jaguar"]
        models = target_controls([{"id": k} for k in ("pocket-classic", "pocket-classic-4", "rg477v")])
        level, detail = controller_fit(profile, models["pocket-classic"])
        self.assertEqual(level, 2)
        self.assertIn("standard play", detail)
        self.assertIn("RetroPad X, L2 and R2", detail)
        self.assertNotIn(
            "optional Jaguar Pro Controller after remapping",
            controller_fit(profile, models["pocket-classic-4"])[1],
        )
        self.assertEqual(controller_fit(profile, dict(models["pocket-classic"], touch=False))[0], 2)
        self.assertEqual(controller_fit(profile, models["rg477v"])[0], 2)
        self.assertEqual(controller_fit(profile, profile["needs"])[0], 3)

    def test_title_only_and_unreviewed_cores_cannot_qualify_a_fit(self):
        profile = layout_profiles()["sega.pico"]
        controls = {"dpads": 1, "face_buttons": 4, "shoulders": 2, "storybook_pen": False}
        self.assertEqual(controller_fit(profile, controls)[0], 2)
        self.assertEqual(controller_fit(profile, dict(controls, shoulders=0))[0], 1)
        partial = dict(
            profile,
            core_inputs=[
                {
                    "core": "Title-specific",
                    "routes": [{"name": "Custom binding", "needs": {"dpads": 1}, "scope": "per_title"}],
                }
            ],
        )
        self.assertEqual(controller_fit(partial, controls)[0], 1)
        self.assertEqual(controller_fit(dict(profile, core_inputs=[]), controls)[0], 1)

    def test_keypads_and_special_bindings_are_distinct_from_direct_fit(self):
        profiles = layout_profiles()
        pad = dict(dpads=1, face_buttons=2)
        for key in (
            "epoch.super-cassette-vision",
            "bandai.wonderswan",
            "atari.5200",
            "nintendo.pokemon-mini",
        ):
            with self.subTest(system=key):
                profile = profiles[key]
                self.assertEqual(controller_fit(profile, profile["needs"])[0], 3)
                self.assertEqual(controller_fit(profile, profile["alternative"]["needs"])[0], 2)
        self.assertEqual(controller_fit(profiles["atari.jaguar"], dict(pad, face_buttons=3))[0], 2)
        self.assertEqual(controller_fit(profiles["snk.pocket"], pad)[0], 3)
        self.assertEqual(controller_fit(profiles["bandai.playdia"], pad)[0], 2)
        self.assertIsNone(controller_fit(profiles["sega.pico"], dict(pad, touch=True))[0])
        self.assertEqual(controller_fit(profiles["gamepark.gp32"], dict(pad, shoulders=0))[0], 1)
        self.assertEqual(
            controller_fit(
                profiles["sony.vita"], dict(pad, face_buttons=4, sticks=2, shoulders=2, touch=False)
            )[0],
            3,
        )

    def test_standard_gameplay_is_independent_of_touch_and_game_notes(self):
        profiles = layout_profiles()
        controls = target_controls([{"id": "g350"}])["g350"]
        for system in (
            "nintendo.ds",
            "nintendo.dsi",
            "nintendo.3ds",
            "nintendo.wii-u",
            "sony.vita",
            "tiger.game-com",
            "atari.jaguar",
            "atari.jaguar-cd",
            "bally.astrocade",
            "runtime.coolbar",
            "runtime.nicai",
        ):
            with self.subTest(system=system):
                profile = profiles[system]
                self.assertTrue(profile["game_note"])
                score, reason = controller_fit(profile, controls)
                self.assertGreaterEqual(score, 2)
                for touch in (False, True):
                    self.assertEqual(controller_fit(profile, dict(controls, touch=touch)), [score, reason])
                self.assertEqual(controller_fit(dict(profile, game_note="Other"), controls)[0], score)
        for system in ("runtime.coolbar", "runtime.nicai"):
            self.assertEqual(controller_fit(profiles[system], {"touch": True})[0], 2)
            self.assertNotIn(controller_fit(profiles[system], dict(controls, triggers=0))[0], (2, 3))
        astro = profiles["bally.astrocade"]
        classic = target_controls([{"id": "pocket-classic"}])["pocket-classic"]
        score, reason = controller_fit(astro, dict(classic, touch=False))
        self.assertEqual(score, 2)
        self.assertIn("Paddle Analog Dec", reason)
        self.assertNotIn(controller_fit(astro, dict(controls, sticks=0, shoulders=0, touch=True))[0], (2, 3))
        self.assertEqual(controller_fit(profiles["nintendo.3ds"], dict(controls, sticks=0))[0], 1)

    def test_mixed_input_requires_a_documented_exception(self):
        mixed = {"needs": {"touch": 1, "face_buttons": 1}}
        with self.assertRaisesRegex(ValueError, "mixed input"):
            check_input_scheme("example", mixed)
        check_input_scheme("example", dict(mixed, scope="per_title"))
        check_input_scheme("example", dict(mixed, mixed_reason="Both inputs needed at launch"))

    def test_analog_travel_is_preferred_but_trigger_buttons_are_required(self):
        profiles = layout_profiles()
        pad = read_json("controller-layouts.json")["baseline"]
        for key in (
            "sega.dreamcast",
            "nintendo.gamecube",
            "sony.ps3",
            "sony.ps4",
            "microsoft.xbox",
            "microsoft.xbox-360",
            "microsoft.xbox-one",
        ):
            with self.subTest(key=key):
                profile = profiles[key]
                full = controller_assessment(profile, pad)
                self.assertNotIn("trigger_note", full)
                self.assertGreaterEqual(full["controller"][0], 2)
                for travel in [False, None]:
                    controls = dict(pad, analog_triggers=travel)
                    fallback = controller_assessment(profile, controls)
                    self.assertEqual(fallback["controller"][0], 2)
                    self.assertTrue(fallback["digital_trigger_binding"])
                    self.assertIn(
                        "unverified" if travel is None else "Digital triggers", fallback["trigger_note"]
                    )
                    self.assertEqual(controller_fit(profile, dict(controls, triggers=1))[0], 1)
                self.assertEqual(controller_fit(profile, dict(pad, triggers=0))[0], 1)
        self.assertNotIn(
            "trigger_note", controller_assessment(profiles["sony.ps2"], dict(pad, analog_triggers=False))
        )

    def test_ds_plus_and_dds_ps4_differ_on_sticks(self):
        profile = layout_profiles()["sony.ps4"]
        plus, dds = "rc-anbernic-rg-ds-plus", "rc-anbernic-rg-dds"
        controls = target_controls([{"id": plus}, {"id": dds}])
        self.assertEqual(
            controller_assessment(profile, controls[plus])["missing_controls"],
            ["sticks (1 of 2)", "stick clicks (1 of 2)"],
        )
        self.assertIn("Digital triggers", controller_assessment(profile, controls[dds])["trigger_note"])

    def test_calculator_overlay_and_my_vision_key_chords(self):
        profiles = layout_profiles()
        self.assertEqual(controller_fit(profiles["ti.ti83"], {"touch": True})[0], 2)
        self.assertEqual(controller_fit(profiles["ti.ti83"], {"dpads": 1, "face_buttons": 1})[0], 2)
        profile = profiles["nichibutsu.my-vision"]
        controls = dict(dpads=1, face_buttons=4, shoulders=1, triggers=2)
        self.assertEqual(controller_fit(profile, controls)[0], 2)
        self.assertEqual(controller_fit(profile, dict(controls, triggers=1))[0], 1)
        self.assertEqual(controller_fit(profiles["bandai.tamagotchi-p1"], {"face_buttons": 3})[0], 3)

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
