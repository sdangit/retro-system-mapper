import json
import tempfile
import unittest
from pathlib import Path

from tools._shared.arcade_page import arcade_page
from tools._shared.arcade_sets import fbneo_layout, inventory, mame_layout, mame_machine_layout
from tools._shared.catalog import read_json


class ArcadeInventoryTests(unittest.TestCase):
    def test_mame_rotation_multiscreen_and_coin_subset(self):
        xml = """<mame build="test">
          <machine name="v" sourcefile="board.cpp"><input coins="1"/>
            <display type="raster" rotate="270" width="320" height="240"/></machine>
          <machine name="v2" sourcefile="board.cpp" cloneof="v"><input coins="1"/>
            <display type="raster" rotate="270" width="320" height="240"/></machine>
          <machine name="two" sourcefile="board.cpp"><input coins="2"/>
            <display type="raster" rotate="0" width="256" height="224"/>
            <display type="raster" rotate="180" width="256" height="224"/></machine>
          <machine name="console"><input players="1"/></machine>
          <machine name="device" isdevice="yes"><input coins="1"/></machine>
        </mame>"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mame.xml"
            path.write_text(xml)
            data = inventory(path, False)
            full = inventory(path, False, full_mame=True)
        self.assertIn("console", full["parent_sets"])
        self.assertIn("device", full["device_sets"])
        self.assertEqual(full["sets"], 4)
        self.assertEqual((data["sets"], data["clones"]), (3, 1))
        self.assertEqual(data["orientations"], {"vertical": 2, "multiple displays": 1})
        self.assertEqual(data["aspects"], {"unspecified": 3})
        self.assertEqual(data["skipped"], {"no_coin_inputs": 1, "bios_device_mechanical_or_nonrunnable": 1})
        group = next(g for g in data["groups"] if g["sets"] == ["v", "v2"])
        self.assertEqual(
            group["displays"],
            [dict(type="raster", orientation="vertical", grid=[320, 240], rotate=270, dar=None)],
        )

    def test_fbneo_oriented_grid_and_explicit_aspect(self):
        xml = """<datafile><header><version>example</version></header>
          <game name="one" sourcefile="first.cpp"><video type="raster" orientation="vertical"
            width="224" height="288" aspectx="3" aspecty="4"/></game>
          <game name="stacked" sourcefile="other.cpp"><video type="raster" orientation="horizontal"
            width="256" height="448" aspectx="4" aspecty="6"/></game>
          <game name="bios" isbios="yes"/>
        </datafile>"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fbneo.dat"
            path.write_text(xml)
            data = inventory(path, True)
        self.assertEqual(data["version"], "example")
        self.assertEqual(data["aspects"], {"3:4": 1, "2:3": 1})
        self.assertEqual(data["orientations"], {"vertical": 1, "horizontal": 1})
        self.assertEqual(data["groups"][0]["displays"][0]["grid"], [224, 288])

    def test_split_archive_dependencies_through_devices_and_bios(self):
        xml = """<mame build="test">
          <machine name="clone" cloneof="game" romof="game"><input coins="1"/></machine>
          <machine name="game" romof="bios"><input coins="2"/>
            <device_ref name="board"/><device_ref name="cpu"/></machine>
          <machine name="bios" isbios="yes"><rom name="bios.bin"/></machine>
          <machine name="cpu" isdevice="yes"><rom name="unused.bin" optional="yes"/></machine>
          <machine name="board" isdevice="yes"><device_ref name="soundcard"/></machine>
          <machine name="soundcard" isdevice="yes"><rom name="firmware.bin"/>
            <sample name="bell"/></machine>
          <machine name="missingdev"><input coins="1"/><device_ref name="missing"/></machine>
        </mame>"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mame.xml"
            path.write_text(xml)
            data = inventory(path, False)
        self.assertEqual(
            data["dependencies"], {"clone": ["bios", "game", "soundcard"], "game": ["bios", "soundcard"]}
        )
        self.assertEqual(data["device_sets"], ["soundcard"])
        self.assertEqual(data["bios_sets"], ["bios"])
        self.assertEqual(data["unresolved_dependencies"], ["clone", "game", "missingdev"])

    def test_layout_presets_require_source_appropriate_evidence(self):
        vertical = dict(type="raster", orientation="vertical", dar="3:4")
        self.assertEqual(fbneo_layout([vertical]), "vertical")
        self.assertEqual(mame_layout([{**vertical, "dar": None}]), "vertical")
        self.assertIsNone(fbneo_layout([{**vertical, "dar": None}]))
        self.assertIsNone(fbneo_layout([{**vertical, "dar": "4:7"}]))
        self.assertIsNone(fbneo_layout([{**vertical, "orientation": "horizontal"}]))
        for decide in (mame_layout, fbneo_layout):
            self.assertIsNone(decide([]))
            self.assertIsNone(decide([vertical, vertical]))
            self.assertIsNone(decide([{**vertical, "type": "vector"}]))

    def test_snapshot_totals_and_composite_layout(self):
        catalogs = read_json("imports/arcade-displays.json")
        for source, data in catalogs.items():
            names = [name for group in data["groups"] for name in group["sets"]]
            self.assertEqual(len(names), data["sets"])
            self.assertEqual(len(set(names)), data["sets"])
            self.assertEqual(sum(data["aspects"].values()), data["sets"])
            self.assertEqual(sum(data["orientations"].values()), data["sets"])
            x = next(g["displays"] for g in data["groups"] if "punchout" in g["sets"])
            if source == "mame":
                self.assertEqual(len(x), 2)
                self.assertTrue(all(s["dar"] is None for s in x))
            else:
                self.assertEqual(len(x), 1)
                self.assertEqual(x[0]["dar"], "2:3")
                self.assertIn("neogeo", data["bios_sets"])
                self.assertEqual(data["dependencies"]["mslug3h"], ["mslug3", "neogeo"])
                self.assertIn("kinst2uk", data["unresolved_dependencies"])
                self.assertIn("005", data["unresolved_dependencies"])
                source_pin = next(s for s in read_json("sources.lock.json") if s["id"] == "fbneo-arcade-dat")
                self.assertEqual(data["sha256"], source_pin["sha256"])

    def test_full_mame_index_and_presented_orientation(self):
        full = read_json("imports/mame-machines.json")
        arcade = read_json("imports/arcade-displays.json")["mame"]
        self.assertEqual((full["version"], full["sha256"]), (arcade["version"], arcade["sha256"]))
        by_name = {name: g["displays"] for g in full["groups"] for name in g["sets"]}
        support = set(full["bios_sets"]) | set(full["device_sets"])
        self.assertEqual(len(by_name.keys() | support), 50368)
        self.assertTrue(by_name.keys().isdisjoint(support))
        for name, layout in {
            "conquest": "vertical",
            "vectrex": "vertical",
            "gnw_ssparky": "vertical",
            "gp32": "horizontal",
            "iphone2g": None,
            "punchout": None,
            "m4andycp": None,
        }.items():
            with self.subTest(name=name):
                self.assertEqual(mame_machine_layout(by_name[name]), layout)
        self.assertIn("a2mockbd", support)

    def test_offline_page_contains_search_data_and_presets(self):
        page = arcade_page()
        data = json.loads(
            page.split('<script id="arcade-data" type="application/json">', 1)[1].split("</script>", 1)[0]
        )
        for catalog in ("mame", "fbneo"):
            self.assertTrue(any("pacman" in g["sets"] for g in data[catalog]))
            for orientation in ("horizontal", "vertical"):
                self.assertIn(f"display.html?system=arcade.{catalog}-{orientation}", page)
        self.assertIn("19,224", page)
        self.assertIn("8,815", page)
        self.assertIn("6,028 (68.4%)", page)


if __name__ == "__main__":
    unittest.main()
