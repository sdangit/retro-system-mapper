"""Verify the reviewed system links against the pinned preservation inventories."""

import unittest

from tools._shared.catalog import read_json
from tools.mapping import REFERENCE_KINDS


class SystemSetTests(unittest.TestCase):
    def test_system_sets(self):
        sets = read_json("system-sets.json")
        selectable = {row["id"] for row in read_json("catalog.json") if row["kind"] not in REFERENCE_KINDS}
        for name, members in sets.items():
            self.assertFalse(set(members) - selectable, name)
            self.assertEqual(len(members), len(set(members)), name)
        classics = sets.pop("Popular classics")
        self.assertEqual(len(classics), 42)
        self.assertTrue(
            set(
                "atari.5200 atari.jaguar atari.jaguar-cd platform.3do philips.cd-i nintendo.virtual-boy nintendo.dsi nintendo.wii-u microsoft.xbox microsoft.xbox-360 sony.ps3".split()
            )
            <= set(classics)
        )
        self.assertEqual(len(set().union(*sets.values())), 151)
        no_intro = {
            r["label"]
            for r in read_json("imports/nointro-dat-inventory.json")["dats"]
            if r["path"].startswith("No-Intro/") and r["records"]
        }
        self.assertFalse(set(sets["No-Intro"].values()) - no_intro)
        redump = {
            r["related_catalog_id"]: r["label"]
            for r in read_json("imports/redump-dat-inventory.json")["downloads"]
            if r["kind"] == "datfile" and r.get("related_catalog_id")
        }
        self.assertEqual(sets["Redump"], redump)
        tosec = read_json("imports/tosec-census.json")["rows"]
        for branch in ("TOSEC", "TOSEC-ISO"):
            labels = {row[0] for row in tosec if row[1] == branch and row[3]}
            self.assertFalse(set(sets[branch].values()) - labels, branch)
