import json
from html.parser import HTMLParser
import unittest
from xml.etree import ElementTree

from tools.explorer import build_data, render


class EmbeddedData(HTMLParser):
    def __init__(self):
        super().__init__()
        self.reading = False
        self.data = ""
        self.dependencies = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "script":
            self.reading = attributes.get("id") == "catalog-data"
        if tag in ("script", "img", "iframe", "link"):
            asset = attributes.get("src") or attributes.get("href")
            if asset:
                self.dependencies.append(asset)

    def handle_endtag(self, tag):
        if tag == "script":
            self.reading = False

    def handle_data(self, data):
        if self.reading:
            self.data += data


class ExplorerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = build_data()
        cls.systems = {s["id"]: s for s in cls.snapshot["systems"]}

    def test_geometry_and_physical_display_limits(self):
        self.assertEqual(len(self.snapshot["devices"]), 6)
        self.assertEqual(len(self.systems), 7)
        gba = self.systems["nintendo.game-boy-advance"]["results"]
        self.assertEqual(gba["rg-sp"]["views"]["Integer scale"]["active"], [720, 480])
        self.assertEqual(gba["g350"]["views"]["Integer scale"]["active"], [480, 320])
        self.assertEqual(gba["g350"]["views"]["Aspect fit"]["active"], [640, 427])
        snes = self.systems["nintendo.snes"]["results"]["rg477v"]["views"]
        self.assertEqual(snes["Reference fit"]["frame"], (1280, 960))
        self.assertEqual(snes["Reference fit"]["active"], (1170, 896))
        for key in ("nintendo.ds", "mame:punchout"):
            for r in self.systems[key]["results"].values():
                self.assertEqual(r, {"gate": "excluded", "views": {}})
        self.assertTrue(all(not r["views"] for r in self.systems["mame:pacman"]["results"].values()))

    def test_scoped_evidence_and_portable_export(self):
        parser = EmbeddedData()
        parser.feed(render())
        self.assertFalse(parser.dependencies)
        payload = json.loads(parser.data)
        self.assertEqual(len(payload["devices"]), 6)
        for row in payload["systems"] + payload["devices"]:
            for source in row["evidence"]:
                self.assertIn(source.split("#")[0], payload["sources"])
        routes = [r for r in payload["routes"] if r["entity"] == "nintendo.snes" and r["frontend_profile"] == "esde-android"]
        self.assertEqual(len(routes), 11)
        self.assertTrue(all(r["performance"] == "untested" for r in routes))

    def test_comparisons_are_readable_before_scripts_run(self):
        # Parse only the initial main element, excluding scripts and inert template content.
        markup = render().split('<main id="explorer">', 1)[1].split('</main>', 1)[0]
        report = ElementTree.fromstring(markup.replace('<br>', '<br/>'))
        for system in self.systems.values():
            section = report.find(f'section[@id="system-{system["id"]}"]')
            self.assertEqual(section.findtext("h2"), system["name"])
            rows = section.findall("table/tbody/tr")
            self.assertEqual(len(rows), len(self.snapshot["devices"]))
            for device, row in zip(self.snapshot["devices"], rows):
                self.assertEqual(row.findtext("th"), device["name"])
                result = system["results"][device["id"]]
                content = "".join(row.findall("td")[1].itertext())
                if result["gate"] == "excluded":
                    self.assertIn("Excluded", content)
                elif not result["views"]:
                    self.assertIn("unaudited", content)
                for label, view in result["views"].items():
                    self.assertIn(label, content)
                    self.assertIn(" × ".join(map(str, view["active"])) + " px active", content)
