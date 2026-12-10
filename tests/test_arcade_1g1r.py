import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from tools.arcade_1g1r import select, write_dats


def game(name, title, parent=None, status="good"):
    node = ET.Element("game", name=name)
    if parent:
        node.attrib.update(cloneof=parent, romof=parent)
    ET.SubElement(node, "description").text = title
    ET.SubElement(node, "driver", status=status)
    ET.SubElement(node, "video", type="raster", orientation="vertical", aspectx="3", aspecty="4")
    return node


class ArcadeSelectionTests(unittest.TestCase):
    def test_region_then_build_date_and_natural_revision(self):
        variants = [
            game("parent", "Test (Europe 980101)"),
            game("world", "Test (World 970101)", "parent"),
            game("old", "Test (US 950101, Rev 20)", "parent"),
            game("rev2", "Test (USA 960101, Rev 2)", "parent"),
            game("rev10", "Test (USA 960101, Rev 10)", "parent"),
            game("boot", "Test (USA 990101 Phoenix Edition) (bootleg)", "parent"),
            game("bad", "Test (USA 000101)", "parent", status="preliminary"),
        ]
        _, selected, excluded = select({g.get("name"): g for g in reversed(variants)})
        self.assertEqual(selected, {"parent": "rev10"})
        self.assertEqual(excluded, {"boot": "bootleg", "bad": "preliminary driver"})

    def test_aliases_set_numbers_override_and_shared_bios(self):
        variants = [
            game("repulse", "Repulse"),
            game("set1", "'99: The Last War (set 1)", "repulse"),
            game("set2", "'99: The Last War (set 2)", "set1"),
            game("kyugo", "'99: The Last War (Kyugo)", "repulse"),
            game("other", "Other"),
            ET.Element("game", name="bios", isbios="yes"),
        ]
        variants[0].set("romof", "bios")
        variants[4].set("romof", "bios")
        games = {g.get("name"): g for g in variants}
        self.assertEqual(select(games)[1], {"repulse": "repulse", "other": "other"})
        self.assertEqual(select(games, ["set1"])[1]["repulse"], "set1")
        with self.assertRaises(ValueError):
            select(games, ["kyugo", "set2"])

    def test_export_preserves_clone_rom_disk_and_sample_metadata(self):
        clone = game("clone", "Other title (US)", "parent")
        clone.set("sampleof", "parent")
        ET.SubElement(clone, "rom", name="shared", merge="parent-name", size="10", crc="12345678")
        ET.SubElement(clone, "disk", name="disk", sha1="abc")
        games = {"parent": game("parent", "Parent (World)"), "clone": clone}
        with TemporaryDirectory() as temp:
            dest = Path(temp)
            write_dats(dest, ET.Element("header"), games, select(games)[1])
            out = ET.parse(dest / "VARCADE.dat").findall("game")
            self.assertEqual([g.attrib for g in out], [{"name": "clone", "sampleof": "parent"}])
            self.assertEqual(out[0].find("rom").attrib, {"name": "shared", "size": "10", "crc": "12345678"})
            self.assertEqual(out[0].find("disk").get("sha1"), "abc")
            self.assertEqual(ET.parse(dest / "FBNEO.dat").findall("game"), [])
            self.assertEqual(clone.get("cloneof"), "parent")
