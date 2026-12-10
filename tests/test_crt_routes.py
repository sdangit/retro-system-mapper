import unittest
from collections import Counter

from maintainer.catalog import launch_option
from tools._shared.catalog import crt_route_observations, read_json


class CrtRouteTests(unittest.TestCase):
    def test_platform_counts_and_provenance(self):
        rows = crt_route_observations(read_json("imports/baseline.json"))
        counts = Counter((r["frontend_profile"], r["source_key"]) for r in rows)
        expected = {
            "esde-haiku": (4, 3),
            "esde-unix": (12, 15),
            "esde-android": (9, 11),
            "esde-linux": (17, 17),
            "esde-linuxarm": (11, 14),
            "esde-macos": (10, 13),
            "esde-windows": (13, 17),
        }
        self.assertEqual(set(counts), {(p, key) for p in expected for key in ("nes", "snes")})
        for profile, pair in expected.items():
            self.assertEqual(tuple(counts[profile, key] for key in ("nes", "snes")), pair)
        self.assertEqual(
            len({(r["frontend_profile"], r["source_key"], r["launcher_label"]) for r in rows}), len(rows)
        )
        for r in rows:
            self.assertEqual(r["entity"], "nintendo." + r["source_key"])
            self.assertEqual(r["evidence"], [r["frontend_profile"] + "#" + r["source_key"]])
            self.assertEqual(r["performance"], "untested")
            self.assertEqual(r["port_maturity"], "unknown")
            self.assertEqual(r["binary_availability"], "unknown")
            self.assertIsNone(r["device"])
        android_nes = [
            r for r in rows if r["frontend_profile"] == "esde-android" and r["source_key"] == "nes"
        ]
        self.assertEqual(Counter(r["form"] for r in android_nes), {"libretro_core": 6, "standalone": 3})
        desktop = [r for r in rows if r["frontend_profile"] == "esde-linux" and r["emulator"] == "3dSen"]
        self.assertCountEqual([r["host"] for r in desktop], [None, "Wine", "Proton"])
        self.assertTrue(all(r["form"] == "standalone" for r in desktop))
        self.assertTrue(
            all(r["architecture"] == "aarch64" for r in rows if r["frontend_profile"] == "esde-linuxarm")
        )

    def test_unknown_form_and_placeholder_do_not_create_a_supported_route(self):
        self.assertEqual(
            launch_option(dict(label="New route", command="other %ROM%", placeholder=False)),
            dict(label="New route", form="unknown"),
        )
        option = launch_option(dict(label=None, command="PLACEHOLDER %ROM%", placeholder=True))
        self.assertTrue(option["placeholder"])
        self.assertEqual(option["form"], "unknown")
