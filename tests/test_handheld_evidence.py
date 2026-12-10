import unittest
from unittest.mock import patch

from tools._shared.handheld_evidence import attach_evidence, recommendation_review
from tools.mapping import mapping_review


class HandheldEvidenceTests(unittest.TestCase):
    def test_newly_owned_model_reuses_evidence_and_preserves_assignment(self):
        proposal = {"device": "computer", "proposed_state": "conditional"}
        report = {"records": [{"entity": "example", "proposals": [proposal]}]}
        findings = [
            {
                "level": "observed_run",
                "result": "limited",
                "device": "Example Pocket",
                "note": "One game boots with audio problems.",
                "source": "tester",
            }
        ]
        source = {"title": "Handheld test", "url": "https://example.org/test", "accessed": "2026-11-25"}
        research = {
            "sources": {"tester": source},
            "records": [
                {
                    "entity": "example",
                    "queries": ["example system handheld"],
                    "findings": findings,
                    "summary": "One reported run.",
                }
            ],
        }
        data = {
            "conditional-hardware-research.json": research,
            "conditional-platform-research.json": {"sources": {}, "records": []},
        }
        devices = [{"id": "similar", "name": "Example Pocket Plus", "role": "owned"}]
        with patch("tools._shared.handheld_evidence.read_json", side_effect=data.__getitem__):
            attach_evidence(report, devices)
            row = report["records"][0]
            self.assertEqual(row["handheld_research"]["findings"][0]["owned_devices"], [])
            devices.append(
                {
                    "id": "unit-2",
                    "name": "My new handheld",
                    "role": "owned",
                    "research_model": "Example Pocket",
                }
            )
            attach_evidence(report, devices)
            self.assertEqual(row["handheld_research"]["findings"][0]["owned_devices"], ["unit-2"])
            self.assertEqual(row["handheld_research"]["findings"][0]["result"], "limited")
            self.assertEqual(row["proposals"], [proposal])

    def test_original_conditional_and_candidate_scope_is_covered(self):
        original = mapping_review(apply_research=False)
        in_scope = {
            r["entity"]
            for r in original["records"]
            if any(p["proposed_state"] in {"conditional", "unranked"} for p in r["proposals"])
        }
        report = mapping_review()
        researched = {r["entity"] for r in report["records"] if "handheld_research" in r}
        self.assertLessEqual(in_scope, researched)
        self.assertEqual(report["handheld_research_coverage"]["pending_systems"], [])
        candidate_pairs = [
            (r["entity"], p["device"])
            for r in original["records"]
            for p in r["proposals"]
            if p["proposed_state"] == "unranked"
        ]
        self.assertEqual(
            set(candidate_pairs),
            {(s, d) for s in ("nintendo.nes", "nintendo.snes") for d in ("pocket-nova",)},
        )
        rows = {r["entity"]: r for r in report["records"]}
        for system, device in candidate_pairs:
            proposal = next(p for p in rows[system]["proposals"] if p["device"] == device)
            self.assertEqual(proposal["proposed_state"], "primary")
            self.assertTrue(proposal["review_sources"])

    def test_upgrade_requires_a_matching_success_with_compatible_os(self):
        device = "handheld"
        owned = {device: {"os": "stock Linux"}}
        for change in (
            {"level": "port_or_listing"},
            {"result": "failed"},
            {"os": "Batocera"},
            {"owned_devices": ["other"]},
        ):
            with self.subTest(change=change):
                finding = dict(
                    level="observed_run",
                    result="ran",
                    source="source",
                    device=device,
                    owned_devices=[device],
                    os="stock Linux",
                )
                finding.update(change)
                row = dict(
                    entity="console",
                    proposals=[dict(device=device, proposed_state="conditional")],
                    owned_checks={device: {"screen_gate": "pass"}},
                    handheld_research={"findings": [finding]},
                )
                decisions = {
                    ("console", device): dict(proposed_state="primary", sources=["source"], rationale="Test")
                }
                with self.assertRaises(ValueError):
                    recommendation_review(row, owned, decisions)

    def test_new_exact_model_can_be_tried_when_screens_permit_it(self):
        finding = dict(
            level="observed_run",
            result="ran",
            source="review",
            device="Tester Model",
            owned_devices=["new-unit"],
            os="Android",
        )
        for gate in ("pass", "unknown", "excluded"):
            row = dict(
                entity="console",
                proposals=[],
                owned_checks={"new-unit": dict(screen_gate=gate)},
                handheld_research={"findings": [finding]},
            )
            recommendation_review(row, {"new-unit": {"os": "Android"}}, {})
            if gate == "excluded":
                self.assertFalse(row["proposals"])
            else:
                self.assertEqual(row["proposals"][0]["proposed_state"], "conditional")
                self.assertEqual(row["proposals"][0]["review_sources"], ["review"])
