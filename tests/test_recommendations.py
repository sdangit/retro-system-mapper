import unittest
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree

from tools._shared.catalog import read_json
from tools._shared.collection import default_devices
from tools._shared.policy import display_gate
from tools._shared.recommendations import display_shortlist
from tools._shared.site import overview
from tools.mapping import REFERENCE_KINDS, mapping_review


class RecommendationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = mapping_review()
        cls.rows = {row["entity"]: row for row in cls.report["records"] if row["kind"] not in REFERENCE_KINDS}

    def test_every_system_has_a_visible_disposition(self):
        html = overview(self.report)
        root = ElementTree.fromstring("<main>" + html.split("<main>")[1].split("</main>")[0] + "</main>")
        handhelds = root.find(".//section[@id='by-handheld']")
        self.assertEqual(
            {i.get("data-system") for i in handhelds.findall(".//li[@data-system]")}, set(self.rows)
        )
        xbox = handhelds.find(".//td[@data-device='pocket-nova']//li[@data-system='microsoft.xbox']//a")
        self.assertEqual(
            parse_qs(urlsplit(xbox.attrib["href"]).query),
            {"system": ["microsoft.xbox"], "device": ["pocket-nova"], "scaling": ["aspect"], "mode": ["0"]},
        )
        screens = {d["id"]: d["physical_screens"] for d in default_devices()}
        systems = {s["id"]: s for s in read_json("catalog.json")}
        for tr in root.findall(".//section[@id='matrix']//tbody/tr"):
            system = systems[tr.get("data-system")]
            picked = tr.get("data-default")
            if picked:
                self.assertIn(picked, screens)
                self.assertNotEqual(
                    display_gate(system.get("required_physical_screens"), screens[picked]), "excluded"
                )
            else:
                self.assertIsNotNone(tr.find("th/small"))

    def test_shared_geometry_decides_between_documented_ngpc_trials(self):
        default = self.rows["snk.pocket-color"]["default_destination"]
        self.assertEqual((default["state"], default["devices"]), ("first_try", ["cube-xx"]))
        coverage = default["display_comparison"][0]["coverage"]
        self.assertEqual(coverage, {"rg-sp": [70.2, 63.3], "cube-xx": [95.0, 75.1]})
        mono = self.rows["snk.pocket"]["default_destination"]
        self.assertEqual((mono["state"], mono["first"]), ("first_try", "pocket-classic"))
        self.assertIn("unverified", mono["reason"])

    def test_routes_and_hard_gates_outrank_panel_fit(self):
        for system, state, devices in (
            ("microsoft.xbox", "computer_candidate", ["computer"]),
            ("nintendo.ds", "primary", ["rg-ds"]),
            ("runtime.palm-os", "open", []),
            ("nintendo.game-and-watch", "open", []),
            ("nintendo.snes", "primary", ["pocket-nova"]),
            ("sega.mega-drive", "primary", ["pocket-classic"]),
        ):
            default = self.rows[system]["default_destination"]
            self.assertEqual((default["state"], default["devices"]), (state, devices))

    def test_conflicting_modes_keep_both_devices_and_output_timing_cannot_decide(self):
        devices = [
            dict(id=key, panel_px=panel, physical_screens=1)
            for key, panel in (("wide", [800, 480]), ("square", [720, 720]))
        ]

        def lcd(width, height):
            return dict(
                mode=f"{width}x{height}", active_px=[width, height], active_dar=[width, height], par=[1, 1]
            )

        square, wide = lcd(120, 120), lcd(160, 96)
        entity = {"required_physical_screens": 1}
        self.assertEqual(display_shortlist(entity, [square], devices)[0], ["square"])
        self.assertEqual(display_shortlist(entity, [wide], devices)[0], ["wide"])
        self.assertEqual(display_shortlist(entity, [wide, square], devices)[0], ["wide", "square"])
        self.assertEqual(
            display_shortlist(entity, [dict(wide, basis="output")], devices), (["wide", "square"], [])
        )

    def test_independent_target_panels_and_conflicting_screen_preferences(self):
        from tools._shared.display_geometry import paired_fit

        def target(name, upper, lower):
            return dict(
                id=name,
                physical_screens=2,
                panel_px=upper,
                panels={"upper": {"px": upper}, "lower": {"px": lower}},
            )

        equal = target("equal", [640, 480], [640, 480])
        asymmetric = target("asymmetric", [1280, 720], [640, 480])
        source = {"upper": [400, 240], "lower": [320, 240]}
        entity = dict(required_physical_screens=2, screen_pixels=source)
        self.assertEqual(paired_fit(source, equal)["upper"]["aspect"], [640, 384])
        fits = paired_fit(source, asymmetric)
        self.assertEqual(fits["upper"]["integer"], [1200, 720])
        self.assertEqual(fits["upper"]["aspect"], [1200, 720])
        self.assertEqual(fits["lower"]["integer"], [640, 480])
        self.assertEqual(display_shortlist(entity, [], [equal, asymmetric])[0], ["asymmetric"])
        tradeoff = target("tradeoff", [1280, 720], [640, 360])
        self.assertEqual(display_shortlist(entity, [], [equal, tradeoff])[0], ["equal", "tradeoff"])
        unknown = target("unknown", [1280, 720], None)
        self.assertEqual(display_shortlist(entity, [], [unknown, equal]), (["unknown", "equal"], []))
        ds = paired_fit({"upper": [256, 192], "lower": [256, 192]}, equal)
        for side in ds.values():
            self.assertEqual((side["aspect"], side["integer"], side["scale"]), ([640, 480], [512, 384], 2))
