import json
import subprocess
import unittest
from pathlib import Path

from tools._shared.catalog import read_json
from tools._shared.criteria import criteria_data
from tools.mapping import mapping_review


class CriteriaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = criteria_data(mapping_review())

    def rank(self, key, mode=0, *, devices=None, pick="", **options):
        row = self.rows[key]
        if devices is not None:
            row = dict(row, devices=devices)
        result = subprocess.run(
            [
                "node",
                "-e",
                """const {rankPlacements} = require('./web/placement-ranking.js');
                console.log(JSON.stringify(rankPlacements(...JSON.parse(require('node:fs').readFileSync(0,'utf8')))));""",
            ],
            cwd=Path(__file__).resolve().parents[1],
            input=json.dumps([row, mode, options, pick]),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_orientations_are_independent_with_or_without_overlap(self):
        for key in ("atari.lynx", "bandai.wonderswan", "bandai.wonderswan-color"):
            self.assertEqual([m["label"] for m in self.rows[key]["display_modes"]], ["Landscape", "Portrait"])
            self.assertFalse(self.rank(key, 1)["states"])
            self.assertEqual(self.rank(key, allowDifferent=True)["first"], "rg-sp")
            self.assertEqual(self.rank(key, 1, allowDifferent=True)["states"], {"cube-xx": "primary"})
            self.assertEqual(
                self.rank(key, 1, allowDifferent=True, scaling="integer")["states"], {"cube-xx": "primary"}
            )
        key = "atari.lynx"
        self.assertFalse(self.rank(key, 1, allowDifferent=True, minimum=65)["first"])
        self.assertIn("35.9%", self.rank(key, 1, allowDifferent=True)["reasons"]["odin-3"])
        self.assertNotIn("odin-3", self.rank(key, 1, allowDifferent=True, pick="odin-3")["states"])
        self.assertNotIn("pocket-classic", self.rank(key, 1, allowDifferent=True)["available"])
        manual = self.rank(key, 1, allowDifferent=True, minimum=50, pick="pocket-classic")
        self.assertIn("cube-xx", manual["available"])
        self.assertEqual(manual["states"], {"pocket-classic": "primary"})
        self.assertEqual(len(self.rows["nokia.n-gage"]["display_modes"]), 1)

    def test_overlap_follows_the_chosen_primary_group(self):
        devices = {d["id"]: d for d in read_json("devices.json")}
        ids = ["rg-sp", "pocket-nova", "rg477v", "g350"]
        key = "nintendo.game-boy-advance"
        facts = criteria_data(mapping_review(), devices=[devices[i] for i in ids])[key]["devices"]
        auto = self.rank(key, devices=facts, allowDifferent=True)
        self.assertEqual(auto["available"], ids)
        self.assertEqual(auto["states"], {"rg-sp": "primary"})
        manual = self.rank(key, devices=facts, allowDifferent=True, pick="rg477v")
        self.assertEqual(manual["automatic"], "rg-sp")
        self.assertEqual(
            manual["states"], {"pocket-nova": "secondary", "rg477v": "primary", "g350": "secondary"}
        )

    def test_display_coverage_then_resolution_and_integer_scaling(self):
        from tools._shared.criteria import display_facts

        key = "nintendo.game-boy-advance"
        modes = [m for m in read_json("display-modes.json") if m["entity"] == key]
        base = self.rows[key]["devices"]["rg-sp"]

        def panel(w, h):
            return dict(base, display=display_facts({"panel_px": [w, h]}, modes, {}))

        pair = {"a": panel(840, 560), "b": panel(720, 500)}
        self.assertEqual(self.rank(key, devices=pair, allowDifferent=True)["first"], "a")
        self.assertEqual(self.rank(key, devices=pair, allowDifferent=True, scaling="integer")["first"], "b")
        pair = {"three": panel(720, 480), "four": panel(960, 640)}
        for scaling in ("aspect", "integer"):
            self.assertEqual(self.rank(key, devices=pair, scaling=scaling)["first"], "four")
        small = {"small": panel(120, 80)}
        self.assertIn("exceeds panel", self.rank(key, devices=small, scaling="integer")["outside"])
        self.assertTrue(self.rank(key, devices=small)["first"])
        self.assertEqual(
            self.rank(
                "gce.vectrex",
                scaling="integer",
                allowDifferent=True,
                devices={"cube-xx": self.rows["gce.vectrex"]["devices"]["cube-xx"]},
            )["first"],
            "cube-xx",
        )

    def test_psp_aspect_coverage_ties_across_4_3_panels_before_resolution(self):
        from tools._shared.display_geometry import device_results

        key = "sony.psp"
        order = ["pocket-nova", "rg477v", "g350"]
        inventory = {d["id"]: d for d in read_json("devices.json")}
        devices = [inventory[k] for k in order]
        row = criteria_data(mapping_review(), devices=devices)[key]
        mode = next(m for m in read_json("display-modes.json") if m["entity"] == key)
        explorer = device_results(dict(screens=1, per_title=False), mode, devices)
        for ident in order:
            measure = row["devices"][ident]["display"][0]
            self.assertEqual(measure["aspect_coverage"], 680 / 9)
            self.assertEqual(explorer[ident]["aspect_coverage"], measure["aspect_coverage"])
            self.assertEqual(measure["integer_coverage"], 42.5)
        self.assertGreater(
            row["devices"]["pocket-nova"]["display"][0]["pixels"],
            row["devices"]["g350"]["display"][0]["pixels"],
        )
        for minimum, expected in [(75, "pocket-nova"), (75.56, "")]:
            result = self.rank(
                key, devices=row["devices"], allowDifferent=True, minimum=minimum, priority="controls"
            )
            self.assertEqual(result["first"], expected)
        tate = "arcade.mame-vertical"
        cube = {"cube-xx": self.rows[tate]["devices"]["cube-xx"]}
        self.assertEqual(self.rank(tate, devices=cube, allowDifferent=True, minimum=75)["first"], "cube-xx")
        self.assertFalse(self.rank(tate, devices=cube, allowDifferent=True, minimum=76)["first"])

    def test_default_output_wins_over_a_better_filling_reduced_output(self):
        from tools._shared.criteria import display_facts

        key = "sega.model3"
        mode = next(m for m in read_json("display-modes.json") if m["entity"] == key)
        device = self.rows[key]["devices"]["rg-sp"]
        pair = {
            name: dict(device, display=display_facts({"panel_px": panel}, [mode], {}))
            for name, panel in [("half", [256, 192]), ("native", [640, 480])]
        }
        ranked = self.rank(key, devices=pair, scaling="integer")
        self.assertEqual(ranked["first"], "native")
        self.assertIn("Supermodel Half", ranked["reasons"]["half"])
        self.assertEqual(self.rank(key, devices={"half": pair["half"]}, scaling="integer")["first"], "half")

    def test_reference_crt_coverage_excludes_in_frame_borders(self):
        from tools._shared.display_geometry import aspect_coverage

        mode = next(m for m in read_json("display-modes.json") if m["entity"] == "nintendo.nes")
        for panel in ([640, 480], [1280, 960]):
            self.assertAlmostEqual(
                aspect_coverage(mode["display_dar"], panel, mode), 100 * 256 * (8 / 7) / 320
            )

    def test_paired_panels_and_required_controls(self):
        self.assertEqual(self.rank("nintendo.ds", scaling="integer")["first"], "rg-ds")
        self.assertIn("Too few", self.rank("nintendo.ds")["reasons"]["odin-3"])
        self.assertFalse(self.rank("nintendo.wii-u", 0, scaling="integer", allowDifferent=True)["first"])
        result = self.rank("nintendo.wii-u", allowDifferent=True, scaling="integer")
        self.assertIn("upper framebuffer 1280 × 720", result["outside"])
        self.assertIn("exceeds panel", result["reasons"]["rg-ds"])
        self.assertIn("Command entry", self.rank("runtime.z-machine")["outside"])
        for key, row in self.rows.items():
            if "rg-ds" in row["devices"] and not row["devices"]["rg-ds"].get("fallback_only"):
                self.assertIn("Dual screen", row["shapes"], key)
        key = "sega.saturn"
        for i in range(len(self.rows[key]["display_modes"])):
            for scaling in ("integer", "aspect"):
                with self.subTest(mode=i, scaling=scaling):
                    self.assertEqual(
                        self.rank(key, i, allowDifferent=True, scaling=scaling, priority="controls")["first"],
                        "pocket-classic",
                    )
                    self.assertEqual(
                        self.rank(key, i, allowDifferent=True, scaling=scaling, priority="display")["first"],
                        "pocket-nova",
                    )
        base = self.rows[key]["devices"]["pocket-nova"]
        for level in (1, None):
            self.assertFalse(
                self.rank(key, devices={"bad": dict(base, controller=[level, "Missing input"])})["first"]
            )

    def test_lcd_layouts_require_matching_physical_panels_and_have_no_integer_scale(self):
        key = "nintendo.game-and-watch"
        modes = self.rows[key]["display_modes"]
        self.assertEqual([m["layout"] for m in modes], ["single"] * 4 + ["stacked", "side_by_side"])
        for i, mode in enumerate(modes):
            result = self.rank(key, i, allowDifferent=True)
            if mode["layout"] == "single":
                self.assertNotIn("rg-ds", result["available"])
            elif mode["layout"] == "stacked":
                self.assertEqual(result["available"], ["rg-ds"])
            else:
                self.assertFalse(result["available"])
                self.assertIn("side-by-side", result["reasons"]["rg-ds"])
            integer = self.rank(key, i, allowDifferent=True, scaling="integer")
            self.assertFalse(integer["available"])
            self.assertIn("no native pixel grid", integer["outside"])
        self.assertEqual(self.rank(key)["first"], "rg-sp")
        self.assertEqual(self.rank(key, 1)["first"], "odin-3")
        self.assertFalse(self.rank(key, 4, allowDifferent=True, minimum=90)["available"])

    def test_screen_fallbacks_compete_on_fit_and_respect_cutoffs(self):
        ids = {
            "rc-anbernic-rg-dds",
            "rc-zero-40",
            "odin-3",
            "rc-retroid-pocket-6",
            "g350",
            "rg-ds",
            "cube-xx",
        }
        devices = [
            dict(m, dual_screen_only=m["physical_screens"] == 2)
            for m in read_json("handheld-models.json")["models"]
            if m["id"] in ids
        ]
        rows = criteria_data(mapping_review(), devices)
        dds = "rc-anbernic-rg-dds"
        magic = "rc-zero-40"

        def check(key, ids, mode=0, **options):
            return self.rank(
                key, mode, devices={k: rows[key]["devices"][k] for k in ids}, allowDifferent=True, **options
            )

        wide = "fantasy.vircon32"
        collection = [dds, "g350"]
        for minimum, expected in ((60, dds), (75, dds), (80, dds), (95, "")):
            r = check(wide, collection, minimum=minimum, useOnePanel=True)
            self.assertEqual(r["first"], expected, r)
            self.assertEqual(set(r["states"]), {expected} if expected else set())
        self.assertEqual(check(wide, collection)["states"], {"g350": "primary"})
        self.assertEqual(check(wide, collection, pick="g350", useOnePanel=True)["first"], "g350")
        shared = check("sony.ps2", collection, useOnePanel=True)
        self.assertEqual(shared["states"], {dds: "primary", "g350": "secondary"})
        manual = check("sony.ps2", collection, useOnePanel=True, pick="g350")
        self.assertEqual(manual["states"], {dds: "secondary", "g350": "primary"})
        picked = check(wide, collection, pick=dds, useOnePanel=True)
        self.assertEqual(picked["states"], {dds: "primary"})
        self.assertEqual(picked["layouts"][dds], "upper")
        self.assertEqual(check("sony.ps2", [dds], useOnePanel=True)["layouts"][dds], "lower")
        self.assertFalse(check("sony.ps2", [dds], combineScreens=True)["first"])
        ds = "nintendo.ds"
        self.assertFalse(check(ds, [magic], useOnePanel=True)["first"])
        self.assertEqual(check(ds, [magic], combineScreens=True)["layouts"], {magic: "stacked"})
        self.assertEqual(check(ds, ["odin-3"], combineScreens=True)["layouts"], {"odin-3": "side_by_side"})
        self.assertEqual(check(ds, [magic, "rg-ds"], combineScreens=True)["states"], {"rg-ds": "primary"})
        self.assertIn(
            "1× integer", check(ds, [magic], combineScreens=True, scaling="integer")["reasons"][magic]
        )
        self.assertIn(
            "3× integer", check(ds, ["odin-3"], combineScreens=True, scaling="integer")["reasons"]["odin-3"]
        )
        self.assertEqual(
            check(ds, ["rg-ds", magic], pick=magic, combineScreens=True)["states"], {magic: "primary"}
        )
        self.assertEqual(rows[ds]["devices"][dds]["controller"][0], 3)
        # Lower touch is informational for standard button play.
        device = next(d for d in devices if d["id"] == dds)
        lower = dict(device["panels"]["lower"], touch=False)
        trial = dict(device, panels={**device["panels"], "lower": lower})
        self.assertEqual(criteria_data(mapping_review(), [trial])[ds]["devices"][dds]["controller"][0], 3)
        rp6 = "rc-retroid-pocket-6"
        for key in (ds, "nintendo.dsi", "nintendo.3ds"):
            for side in ("upper", "lower"):
                for scaling in ("aspect", "integer"):
                    for id_ in ("odin-3", rp6):
                        r = check(key, [id_], combineScreens=True, screenEmphasis=side, scaling=scaling)
                        self.assertEqual(r["layouts"][id_], "side_by_side")
                        self.assertEqual(r["emphases"][id_], side)
                        self.assertEqual(rows[key]["devices"][id_]["controller"][0], 3)
        self.assertEqual(rows[ds]["devices"]["cube-xx"]["controller"][0], 3)
        self.assertEqual(
            check(ds, [magic], combineScreens=True, screenEmphasis="upper", scaling="integer")["emphases"][
                magic
            ],
            "equal",
        )
        self.assertEqual(
            check(
                ds,
                [magic, "cube-xx"],
                combineScreens=True,
                screenEmphasis="upper",
                scaling="integer",
                priority="controls",
            )["first"],
            "cube-xx",  # Same standard buttons, so screen fit breaks the tie.
        )
        self.assertEqual(
            check(
                ds,
                [magic, "cube-xx"],
                combineScreens=True,
                screenEmphasis="upper",
                scaling="integer",
                priority="display",
            )["first"],
            "cube-xx",
        )
        self.assertEqual(
            check(ds, ["odin-3", "rg-ds"], combineScreens=True, screenEmphasis="upper")["first"], "rg-ds"
        )
        gw = "nintendo.game-and-watch"
        for mode in (4, 5):
            self.assertEqual(check(gw, [magic], mode, combineScreens=True)["layouts"][magic], "stacked")
            self.assertFalse(check(gw, ["odin-3"], mode, combineScreens=True)["first"])
            self.assertEqual(
                check(gw, ["odin-3"], mode, combineScreens=True, minimum=59)["layouts"]["odin-3"],
                "side_by_side",
            )
            self.assertFalse(check(gw, [magic], mode, combineScreens=True, scaling="integer")["first"])
        self.assertFalse(check("nintendo.wii-u", [magic], combineScreens=True)["first"])

    def test_performance_breaks_only_comparable_ties(self):
        pair = [d for d in read_json("devices.json") if d["id"] in ("rg477v", "pocket-nova")]
        rows = criteria_data(mapping_review(), devices=pair)
        for key, mode, winner in [("sony.ps2", 0, "pocket-nova"), ("sony.playstation", 0, "rg477v")]:
            devices = rows[key]["devices"]
            result = self.rank(key, mode, devices=devices)
            self.assertEqual(result["first"], winner)
            self.assertEqual(len(result["states"]), 2)
        key = "atari.lynx"
        base = dict(rows[key]["devices"]["rg477v"], catalog_score=None)
        self.assertEqual(base["proxy"]["anchor"], "Up to SNES")
        pair = {"old": dict(base, proxy=dict(base["proxy"], score=65)), "new": base}
        self.assertEqual(self.rank(key, devices=pair, allowDifferent=True)["first"], "new")
        pair["old"]["proxy"] = None
        self.assertEqual(self.rank(key, devices=pair, allowDifferent=True)["first"], "old")
        first = self.rank(key, devices={"only": dict(base, catalog_score=0)}, allowDifferent=True)
        self.assertEqual(first["first"], "only")
        self.assertIsNone(rows["arcade.mame-vertical"]["devices"]["rg477v"]["proxy"])

    def test_original_system_chronology(self):
        history = read_json("system-history.json")
        upstream = {s["key"]: s for s in read_json("imports/batocera.json")}
        self.assertLessEqual(history["systems"].keys(), self.rows.keys())
        for key, row in self.rows.items():
            h = row["history"]
            if row["kind"] in {"handheld", "console"}:
                self.assertIsInstance(h["year"], int, key)
            if "year" in h:
                self.assertTrue(1950 <= h["year"] <= 2026)
                src, _, item = h["year_source"].partition("#")
                self.assertIn(src, history["sources"])
                if src == "batocera":
                    self.assertEqual(h["year"], upstream[item]["release_year"])
            if "generation" in h:
                self.assertIn(h["generation_source"], history["sources"])
                self.assertIn(h["generation_family"], {"handheld", "home console", "hybrid"})
        for key, year, gen, family in [
            ("nintendo.game-boy", 1989, 4, "handheld"),
            ("nintendo.ds", 2004, 7, "handheld"),
            ("sony.ps3", 2006, 7, "home console"),
            ("microsoft.xbox-360", 2005, 7, "home console"),
            ("nintendo.switch", 2017, 8, "hybrid"),
        ]:
            h = self.rows[key]["history"]
            self.assertEqual((h["year"], h["generation"], h["generation_family"]), (year, gen, family))

    def test_performance_provenance_and_catalog_coverage(self):
        data = read_json("performance.json")
        self.assertEqual(set(read_json("system-demand.json")["systems"]), set(self.rows))
        for profile in data["devices"].values():
            self.assertTrue(profile["sources"])
            for key, rating in profile["systems"].items():
                self.assertIn(key, self.rows)
                self.assertIn(rating["rating"], ("comfortable", "mixed", "poor"))
                self.assertTrue(rating["note"] and rating["sources"])
                self.assertLessEqual(set(rating["sources"]), data["sources"].keys())
        self.assertNotIn("route_os", data["devices"]["pocket-nova"]["systems"]["sony.ps3"])
