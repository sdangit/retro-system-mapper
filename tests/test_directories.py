import unittest
from collections import Counter
from xml.etree import ElementTree as XML

from maintainer.mapping_routes import directory_index, mapped_routes
from tools._shared.catalog import CACHE, ES_PLATFORMS, read_json
from tools._shared.directories import directories_page


class DirectoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = read_json("imports/esde-directories.json")
        cls.folders = cls.index["folders"]

    def test_snapshot_reconciles_with_pinned_baseline_and_routes(self):
        baseline = read_json("imports/baseline.json")["profiles"]
        self.assertEqual(set(self.index["profiles"]), set(baseline))
        for profile, expected in baseline.items():
            with self.subTest(profile=profile):
                names = Counter(
                    min(2, len(row["candidates"]))
                    for row in self.folders.values()
                    if profile in row["profiles"]
                )
                self.assertEqual(
                    [sum(names.values()), names[1], names[2], names[0]],
                    [expected[k] for k in ("total", "resolved", "ambiguous", "pending")],
                )
        self.assertEqual(mapped_routes(self.index), read_json("imports/mapping-routes.json"))

    @unittest.skipUnless(all((CACHE / key).is_file() for key in ES_PLATFORMS), "requires pinned source cache")
    def test_reimport(self):
        self.assertEqual(directory_index(), self.index)

    def test_all_folders_remain_readable_without_javascript(self):
        body = directories_page().split("<tbody>", 1)[1].split("</tbody>", 1)[0]
        rows = {row.attrib["id"]: row for row in XML.fromstring("<tbody>" + body + "</tbody>")}
        self.assertEqual(set(rows), {"folder-" + key for key in self.folders})
        self.assertEqual(len(rows["folder-fbneo"].findall("td")), len(self.index["profiles"]))
        self.assertIn("set.fbneo", rows["folder-fbneo"].find("th/details/a").attrib["href"])
        self.assertEqual(len(rows["folder-nds"].findall("th/details/a")), 2)
        self.assertIn("CPS generations", "".join(rows["folder-cps"].itertext()))
        self.assertEqual(rows["folder-vircon32"].findtext("td[@data-profile='esde-haiku']"), "Absent")
        cells = rows["folder-mame-advmame"]
        self.assertEqual(cells.findtext("td[@data-profile='esde-android']/details/summary"), "Placeholder")
        self.assertEqual(cells.findtext("td[@data-profile='esde-unix']/details/summary"), "1 listed")
        self.assertEqual(
            cells.findtext("td[@data-profile='esde-windows']/details/code"), r"%ROMPATH%\mame-advmame"
        )
