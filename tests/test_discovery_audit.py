import unittest

from tools._shared.catalog import ROOT, read_json
from tools._shared.discovery_audit import build_audit


class DiscoveryReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = build_audit()
        cls.records = {r["id"]: r for r in cls.audit["records"]}

    def test_backlog_and_all_unresolved_frontend_keys_are_represented(self):
        origins = [o for r in self.records.values() for o in r["origins"]]
        discussion = [o for o in origins if o["source"] == "discussion"]
        doc = (ROOT / "data/discovery-backlog.md").read_text().splitlines()
        expected = {
            (i, token)
            for i, line in enumerate(doc, 1)
            if line.startswith("- ")
            for token in line[2:].split(" — ")[-1].split(", ")
        }
        self.assertEqual({(o["line"], o["label"]) for o in discussion}, expected)
        self.assertEqual(len(discussion), len({(o["line"], o["item"]) for o in discussion}))
        self.assertIn("arcade/Sega Model 2", self.records)
        self.assertIn("arcade/Sega System 2", self.records)
        self.assertIn("arcade/Namco System 246", self.records)
        self.assertIn("computer/Spectravideo SVI-318", self.records)
        self.assertIn("computer/Spectravideo SVI-328", self.records)
        unlocked = [r for r in read_json("imports/batocera.json") if not r["targets"]]
        self.assertCountEqual(
            [o["key"] for o in origins if o["source"] == "batocera"], [r["key"] for r in unlocked]
        )
        baseline = read_json("imports/baseline.json")
        profile_keys = [(p, k) for k, profiles in baseline["review_queue"].items() for p in profiles]
        profile_keys += [(p, k) for p, rows in baseline["ambiguous"].items() for k in rows]
        self.assertCountEqual(
            [(o["source"], o["key"]) for o in origins if o["source"].startswith("esde-")], profile_keys
        )

    def test_scope_ambiguity_constraints_and_machine_evidence(self):
        self.assertEqual(
            self.records["console/Nintendo NES / Famicom"]["assessment"]["entity"], "nintendo.nes"
        )
        self.assertEqual(self.records["esde/nds"]["assessment"]["test_destinations"], ["rg-ds"])
        self.assertEqual(self.records["esde/nds"]["identity"]["status"], "related_only")
        self.assertEqual(self.records["batocera/xegs"]["identity"]["status"], "related_only")
        self.assertEqual(self.records["handheld/Atari Lynx"]["identity"]["canonical_ids"], ["atari.lynx"])
        self.assertNotIn("atari.lynx", self.records["computer/Camputers Lynx"]["identity"]["canonical_ids"])
        machines = self.audit["mame_evidence"]["machines"]
        devices = {r["id"] for r in read_json("devices.json")}
        for row in self.records.values():
            attempt = row["assessment"]
            self.assertTrue(attempt.get("entity") or attempt.get("next_check"))
            self.assertLessEqual(set(attempt.get("test_destinations", [])), devices)
            if attempt.get("mame_example"):
                self.assertIn(attempt["mame_example"], machines)
            if attempt["outcome"] == "alternative_runtime_required":
                self.assertEqual(machines[attempt["mame_example"]]["driver_status"], "preliminary")
                self.assertFalse(attempt["test_destinations"])
