import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools._shared.catalog import read_json
from tools.arcade_plan import directory_name, plan, recommend


def targets(horizontal="mame", vertical=None, same=False):
    return {
        "horizontal": {"device": "nova", "folder": horizontal},
        "vertical": {"device": "nova" if same else "cube", "folder": vertical},
    }


class ArcadePlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogs = read_json("imports/arcade-displays.json")

    def fixture(self, *names):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for name in names:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        return root

    def test_split_sets_and_support(self):
        root = self.fixture(
            "MSLUG3H.ZIP",
            "mslug3.7z",
            "neogeo.zip",
            "nested/PACMAN.7Z",
            "PuckMan.zip",
            "not-a-set.zip",
            "gamelist.zip",
            "artwork/mslug3.zip",
            "punchoUT.zip",
            "kinst2.zip",
        )
        before = {p.relative_to(root): p.stat().st_mtime_ns for p in root.rglob("*")}
        result = plan(root, "fbneo", self.catalogs["fbneo"], targets("fbneo"))
        horizontal = result["groups"]["horizontal"]
        self.assertEqual(
            horizontal["games"],
            [dict(set="mslug3", requires=["neogeo"]), dict(set="mslug3h", requires=["mslug3", "neogeo"])],
        )
        self.assertEqual(
            result["groups"]["vertical"]["archives"], {"pacman": "nested/PACMAN.7Z", "puckman": "PuckMan.zip"}
        )
        self.assertEqual(result["support_archives"], {"neogeo": ["neogeo.zip"]})
        self.assertEqual(len(result["destinations"]), 1)  # Stock folder awaiting user input.
        self.assertEqual(result["destinations"][0]["archives"]["mslug3h.zip"], "MSLUG3H.ZIP")
        reasons = {r["set"]: r["issue"] for r in result["review"]}
        self.assertEqual(
            reasons,
            {
                "not-a-set": "unknown_shortname",
                "punchout": "special_or_unknown_display",
                "kinst2": "dependency_review",
            },
        )
        self.assertEqual(before, {p.relative_to(root): p.stat().st_mtime_ns for p in root.rglob("*")})

    def test_mame_and_missing_dependencies(self):
        root = self.fixture("galaga.zip", "namco51.zip", "namco54.7z", "scud.zip", "punCHout.zip")
        result = plan(root, "mame", self.catalogs["mame"], targets(vertical="MAME"))
        self.assertEqual(
            result["groups"]["vertical"]["games"], [dict(set="galaga", requires=["namco51", "namco54"])]
        )
        issues = {r["set"]: r for r in result["review"]}
        self.assertEqual(issues["punchout"]["issue"], "special_or_unknown_display")
        self.assertIn("segabill", issues["scud"]["missing"])
        self.assertIn("assumptions", result["geometry_basis"])

    def test_detect_duplicates_propagate_to_dependencies_and_reject_cycles(self):
        root = self.fixture("pacman.zip", "PUCKMAN.zip", "other/puckman.7z", "sf2.zip", "sf2ce.zip")
        snapshot = dict(self.catalogs["fbneo"])
        snapshot["dependencies"] = dict(snapshot["dependencies"], sf2=["sf2ce"], sf2ce=["sf2"])
        result = plan(root, "fbneo", snapshot, targets())
        issues = {r["set"]: r for r in result["review"]}
        self.assertEqual(issues["pacman"]["ambiguous"], ["puckman"])
        self.assertEqual(issues["puckman"]["issue"], "ambiguous_archive")
        self.assertEqual(issues["sf2"]["issue"], "dependency_cycle")
        self.assertEqual(issues["sf2ce"]["issue"], "dependency_cycle")
        self.assertFalse(any(g["archives"] for g in result["groups"].values()))

    def test_folder_safety_and_shared_destinations(self):
        for name in ["", "../FBNeo", "/dest", r"C:\foo", ".", "fbneo."]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                directory_name(name)
        root = self.fixture("pacman.zip", "puckman.zip", "sf2.zip")
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            plan(root, "fbneo", self.catalogs["fbneo"], targets("ARCADE", "Arcade", True))
        merged = plan(root, "fbneo", self.catalogs["fbneo"], targets("ARCADE", "ARCADE", True))
        self.assertEqual(len(merged["destinations"]), 1)
        self.assertEqual(set(merged["destinations"][0]["archives"]), {"pacman.zip", "puckman.zip", "sf2.zip"})

    def test_default_ranker_and_overrides(self):
        for catalog in ("fbneo", "mame"):
            default = recommend(catalog, {}, {})
            self.assertEqual(default["horizontal"]["device"], "pocket-nova")
            self.assertEqual(default["horizontal"]["folder"], catalog)
            self.assertEqual(default["vertical"]["device"], "cube-xx")
            self.assertEqual(default["vertical"]["folder"], "VARCADE")
            override = recommend(catalog, {"vertical": "pocket-classic"}, {"vertical": "Arcade"})
            self.assertEqual(override["vertical"]["folder_status"], "user_folder")
            self.assertEqual(override["vertical"]["device"], "pocket-classic")
        with self.assertRaisesRegex(ValueError, "eligible"):
            recommend("fbneo", {"horizontal": "rg-ds"}, {})
