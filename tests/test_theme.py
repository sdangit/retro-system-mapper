import unittest
from html.parser import HTMLParser

from tools._shared.review_page import discovery_page, review_page
from tools._shared.site import overview
from tools.explorer import render as display_page
from tools.staging_report import render as staging_page


class ThemeControls(HTMLParser):
    def __init__(self):
        super().__init__()
        self.controls = 0
        self.options = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "button" and attributes.get("id") == "appearance-button":
            self.controls += 1
        if tag == "button" and attributes.get("role") == "menuitemradio":
            self.options.append(attributes.get("value"))


class ThemeTests(unittest.TestCase):
    def test_exports_include_one_offline_theme_control_and_system_default(self):
        pages = {
            "overview": overview(),
            "standalone display": display_page(),
            "review": review_page({"records": [], "sources": {}}),
            "discovery": discovery_page({"records": []}),
            "staging report": staging_page({"root": "/example", "totals": {}, "folders": []}),
        }
        for name, markup in pages.items():
            with self.subTest(name=name):
                parser = ThemeControls()
                parser.feed(markup)
                self.assertEqual(parser.controls, 1)
                self.assertEqual(
                    parser.options, ["system", "light", "dark", "forest", "ocean", "plum", "ember"]
                )
                self.assertIn("@media (prefers-color-scheme: dark)", markup)
                self.assertIn('<meta name="color-scheme" content="light dark">', markup)
                self.assertIn('rel="icon" type="image/svg+xml" href="data:image/svg+xml,', markup)
                self.assertNotIn("<!-- THEME_", markup)
                self.assertNotIn("/* DARK_PALETTE */", markup)
