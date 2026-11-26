import unittest
from unittest.mock import patch

from tools.catalog import CACHE, ES_PLATFORMS, read_json
from tools.mapping import REFERENCE_KINDS, mapping_review
from tools.mapping_routes import build_index


class MappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = mapping_review()
        cls.rows = {r["entity"]: r for r in cls.report["records"]}

    def test_inventory_is_accounted_for_once(self):
        entities = read_json("catalog.json")
        self.assertEqual({e["id"] for e in entities}, set(self.rows))
        self.assertEqual(len(self.rows), sum(self.report["outcomes"].values()))
        devices = {d["id"] for d in read_json("devices.json") if d["role"] == "owned"}
        for row in self.rows.values():
            self.assertEqual(set(row["owned_checks"]), devices)
            self.assertTrue(row["assessment"].strip())
            self.assertTrue(row["evidence"])
            self.assertTrue(all(p["status"] == "unvalidated" for p in row["proposals"]))
            if row["kind"] in REFERENCE_KINDS:
                self.assertEqual(row["outcome"], "resolve_member_system")
                self.assertFalse(row["proposals"])

    def test_nes_has_equal_candidates_and_dual_screen_systems_are_reserved(self):
        nes = self.rows["nintendo.nes"]
        for device in ("rg477v", "pocket-nova"):
            self.assertEqual(nes["owned_checks"][device], {"screen_gate": "pass", "decision": "equivalent"})
        self.assertIn("Mesen", nes["esde_profiles"]["esde-android"]["nes"]["listed"])
        for key in ("nintendo.ds", "nintendo.dsi", "nintendo.3ds", "nintendo.wii-u"):
            row = self.rows[key]
            self.assertEqual(row["outcome"], "reserved")
            self.assertTrue(all(c["decision"] == "excluded" for c in row["owned_checks"].values()))

    def test_ags_primary_and_orphan_overlap_guard(self):
        self.assertEqual(self.rows["engine.ags"]["owned_checks"]["rg477v"]["decision"], "primary")

        def orphaned_ags(name):
            data = read_json(name)
            if name == "assignment-decisions.json":
                for proposal in data:
                    if proposal["entity"] == "engine.ags" and proposal["device"] == "rg477v":
                        proposal["proposed_state"] = "secondary"
            return data

        with patch("tools.mapping.read_json", side_effect=orphaned_ags):
            with self.assertRaisesRegex(ValueError, "Handheld overlap.*engine[.]ags"):
                mapping_review()

    def test_esde_route_index_tracks_only_unambiguous_system_keys(self):
        data = read_json("imports/mapping-routes.json")
        aliases = read_json("aliases.json")["esde"]
        for entity, profiles in data.items():
            for folders in profiles.values():
                for folder in folders:
                    self.assertEqual(aliases[folder], [entity])
        if all((CACHE / profile).is_file() for profile in ES_PLATFORMS):
            self.assertEqual(build_index(), data)
