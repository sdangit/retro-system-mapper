import unittest
from unittest.mock import patch

from maintainer.mapping_routes import build_index
from tools._shared.catalog import CACHE, ES_PLATFORMS, read_json
from tools.mapping import REFERENCE_KINDS, mapping_review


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

    def test_recommendations_follow_the_active_collection(self):
        nes = self.rows["nintendo.nes"]
        self.assertEqual(nes["owned_checks"]["pocket-nova"]["decision"], "primary")
        self.assertIn("Mesen", nes["esde_profiles"]["esde-android"]["nes"]["listed"])
        for row in self.rows.values():
            self.assertTrue({"rg477v", "g350"}.isdisjoint(p["device"] for p in row["proposals"]))
        for key in ("nintendo.ds", "nintendo.dsi", "nintendo.3ds", "nintendo.wii-u"):
            checks = self.rows[key]["owned_checks"]
            self.assertEqual(checks["rg-ds"]["screen_gate"], "pass")
            self.assertTrue(all(v["decision"] == "excluded" for k, v in checks.items() if k != "rg-ds"))
        self.assertEqual(self.rows["nintendo.ds"]["default_destination"]["first"], "rg-ds")
        self.assertEqual(self.rows["engine.ags"]["outcome"], "computer_candidate")
        for key in ("nintendo.dsi", "nintendo.3ds", "nintendo.wii-u"):
            self.assertEqual(self.rows[key]["outcome"], "reserved")

    def test_restoring_previous_collection_recovers_reviewed_placements(self):
        def previous_collection(name):
            data = read_json(name)
            if name == "devices.json":
                for device in data:
                    if device["id"] in {"rg477v", "g350"}:
                        device["role"] = "owned"
                    elif device["id"] in {"rg-ds", "odin-3"}:
                        device["role"] = "reference"
            return data

        with patch("tools.mapping.read_json", side_effect=previous_collection):
            rows = {r["entity"]: r for r in mapping_review()["records"]}
        self.assertEqual(rows["nintendo.ds"]["outcome"], "reserved")
        self.assertEqual(rows["sony.psp"]["default_destination"]["first"], "pocket-nova")
        self.assertEqual(rows["engine.ags"]["default_destination"]["first"], "rg477v")
        self.assertEqual(rows["nintendo.nes"]["default_destination"]["devices"], ["rg477v", "pocket-nova"])

    def test_orphan_overlap_guard(self):
        def orphaned(name):
            data = read_json(name)
            if name == "assignment-decisions.json":
                for p in data:
                    if p["entity"] == "nintendo.ds" and p["device"] == "rg-ds":
                        p["proposed_state"] = "secondary"
            return data

        with patch("tools.mapping.read_json", side_effect=orphaned):
            with self.assertRaisesRegex(ValueError, "Handheld overlap.*nintendo[.]ds"):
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
