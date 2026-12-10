import unittest

from tools._shared.catalog import read_json
from tools._shared.controllers import controller_fit, layout_profiles
from tools._shared.review_page import core_reference


class CoreDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = read_json("imports/libretro-cores.json")
        cls.cores = cls.index["cores"]

    def test_every_core_and_guide_has_a_disposition(self):
        review = read_json("libretro-system-review.json")
        guides = {entry["doc"] for entry in self.cores.values() if "doc" in entry}
        self.assertEqual(len(guides | review["other_guides"].keys()), self.index["guide_count"])
        labels = set(read_json("libretro-databases.json"))
        for key, core in self.cores.items():
            with self.subTest(core=key):
                self.assertLessEqual(set(core["databases"]), labels | self.index["database_scopes"].keys())
                self.assertTrue(
                    core.get("scope")
                    or any(
                        "core_source" in link or "platform_name" in link for link in core["systems"].values()
                    )
                )
                if key in review["guide_cores"]:
                    self.assertIn("/docs/library/", core_reference(key, core, self.index))
        self.assertFalse(self.cores["remotejoy"]["systems"])
        self.assertEqual(self.cores["qemu"]["scope"]["kind"], "virtual_machine")

    def test_secondary_targets_keep_independent_evidence(self):
        self.assertIn("core_source", self.cores["bk"]["systems"]["terak.8510a"])
        self.assertNotIn("databases", self.cores["bk"]["systems"]["terak.8510a"])
        self.assertEqual(set(self.cores["odin"]["systems"]), {"sega.hikaru", "gaelco.powervr"})
        self.assertIn("/FBNeo/tree/", self.cores["fbneo"]["systems"]["bally.astrocade"]["core_source"])
        self.assertNotIn("bally.astrocade", self.cores["fbneo_cps12"]["systems"])
        self.assertNotIn("snk.neo-geo-cd", self.cores["fbalpha2012_neogeo"]["systems"])
        self.assertEqual(set(self.cores["emucv"]["systems"]), {"epoch.cassette-vision"})

    def test_mame_machine_index_preserves_variants_and_source_scope(self):
        index = read_json("imports/libretro-mame-machines.json")
        machines = index["machines"]
        self.assertIn("libretro/mame/blob/", index["registry"])
        self.assertIn("philips.p2000t", machines["p2000t"]["catalog_samples"])
        self.assertTrue(all(row["software_lists"] and row["driver_status"] for row in machines.values()))
        self.assertNotIn("pacman", machines)
        self.assertTrue(any(row.get("parent") in machines for row in machines.values()))
        self.assertTrue(any("catalog_samples" not in row for row in machines.values()))

    def test_a_platform_link_alone_cannot_supply_controls(self):
        layouts = layout_profiles()
        pad = dict(dpads=1, face_buttons=4, shoulders=2, triggers=2, sticks=1)
        self.assertIsNone(controller_fit(layouts["terak.8510a"], pad)[0])
        self.assertEqual(controller_fit(layouts["vm-labs.nuon"], pad)[0], 2)
        self.assertEqual(controller_fit(layouts["philips.p2000t"], pad)[0], 2)
