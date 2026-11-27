import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as XML
from zipfile import ZipFile
from zlib import crc32
from pathlib import Path

from tools.arcade_organize import apply, export_parents, matches_machine, plan, rename_exclusive, reservation


class ArcadeOrganizerTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.snapshot = dict(version="test", sha256="test", bios_sets=["bios"], device_sets=[],
                             dependencies={"clone": ["parent", "bios"], "parent": ["bios"]},
                             unresolved_dependencies=[], groups=[])
        for key, orientation, dar in [("parent", "horizontal", "16:9"), ("clone", "vertical", "3:4"),
                                      ("ambiguous", "horizontal", "2:3")]:
            screen = dict(orientation=orientation, dar=dar)
            self.snapshot["groups"].append(dict(displays=[screen], sets=[key]))
        for key in ("bios", "parent", "clone", "unknown", "ambiguous"):
            (self.root / (key + ".zip")).write_bytes(key.encode())

    def manifest(self):
        return plan(self.root, self.snapshot, "fbneo")

    def test_family_with_two_orientations_and_shared_bios(self):
        first = self.manifest()
        self.assertFalse((self.root / "vertical").exists())
        self.assertEqual(set(first["review"]), {"unknown", "ambiguous"})
        apply(self.root, first)
        for name in ("bios", "parent"):
            for layout in ("horizontal", "vertical"):
                self.assertEqual((self.root/layout/(name+".zip")).read_bytes(), name.encode())
        self.assertEqual((self.root/"vertical/clone.zip").read_bytes(), b"clone")
        self.assertFalse((self.root/"clone.zip").exists())
        rerun = self.manifest()
        self.assertEqual((rerun["moves"], rerun["copies"]), ([], []))
        apply(self.root, rerun)

    def test_partial_run_can_resume_and_never_overwrites(self):
        first = self.manifest()
        apply(self.root, dict(first, moves=[]))
        retry = self.manifest()
        self.assertEqual(retry["copies"], [])
        (self.root/"vertical/bios.zip").write_bytes(b"conflict")
        with self.assertRaisesRegex(ValueError, "Conflicting copies"):
            apply(self.root, retry)
        self.assertTrue((self.root/"clone.zip").exists())
        with self.assertRaises(FileExistsError):
            rename_exclusive(self.root/"clone.zip", self.root/"vertical/bios.zip")
        self.assertEqual((self.root/"vertical/bios.zip").read_bytes(), b"conflict")

    def test_media_stays_together_and_missing_dependencies_are_reported(self):
        self.snapshot["unresolved_dependencies"] = ["clone"]
        self.snapshot["dependencies"]["clone"].append("absent")
        self.assertIn("clone", self.manifest()["warnings"])
        (self.root/"clone").mkdir()
        result = self.manifest()
        self.assertIn("clone", result["review"])
        apply(self.root, result)
        self.assertTrue((self.root/"parent.zip").is_file())
        self.assertTrue((self.root/"horizontal/parent.zip").is_file())

    def test_interrupted_destination_reservation(self):
        folder = self.root / "vertical"
        folder.mkdir()
        target = folder / "clone.zip"
        target.symlink_to(reservation(target))
        manifest = self.manifest()
        self.assertIn(["clone.zip", "vertical/clone.zip"], manifest["moves"])
        apply(self.root, manifest)
        self.assertFalse(target.is_symlink())
        self.assertEqual(target.read_bytes(), b"clone")

    def test_mame_fingerprint_requires_distinctive_roms_and_no_extras(self):
        archive = self.root / "unknown.zip"
        machine = XML.Element("machine")
        for label, content in [("own", b"child"), ("shared", b"parent")]:
            attributes = dict(crc=f"{crc32(content):08x}", size=str(len(content)))
            if label == "shared":
                attributes["merge"] = "parent.bin"
            XML.SubElement(machine, "rom", attributes)
        for contents, expected in [([b"child"], True), ([b"child", b"parent"], True),
                                   ([b"parent"], False), ([b"child", b"other"], False)]:
            with ZipFile(archive, "w") as z:
                for i, entry in enumerate(contents):
                    z.writestr(str(i), entry)
            self.assertEqual(matches_machine(archive, machine), expected)

    def test_mame_rotation_and_legacy_dat_precedence(self):
        self.snapshot["groups"][0]["displays"] = [dict(orientation="vertical", dar=None)]
        record = dict(source="historical", displays=[dict(orientation="horizontal", dar="4:3")],
                      dependencies=["bios"], external=False)
        legacy = dict(sets={"parent": record, "unknown": record})
        manifest = plan(self.root, self.snapshot, "fbneo", legacy=legacy)
        self.assertIn(["parent.zip", "vertical/parent.zip"], manifest["moves"])
        self.assertIn(["unknown.zip", "horizontal/unknown.zip"], manifest["moves"])
        self.assertEqual(manifest["historical_matches"], {"unknown": "historical"})

    def test_parent_export_from_sorted_collection_preserves_source_and_resumes(self):
        apply(self.root, self.manifest())
        self.snapshot["parent_sets"] = ["parent", "ambiguous"]
        with tempfile.TemporaryDirectory() as output:
            dest = Path(output)
            manifest = plan(self.root, self.snapshot, "fbneo", parents_only=True)
            self.assertEqual(manifest["selected"], {"parent": "horizontal"})
            self.assertEqual(manifest["skipped_clones"], ["clone"])
            self.assertEqual(export_parents(self.root, dest, manifest), 2)
            self.assertEqual(export_parents(self.root, dest, manifest), 0)
            self.assertEqual({p.name for p in dest.rglob("*.zip")}, {"parent.zip", "bios.zip"})
            self.assertEqual((self.root / "vertical/clone.zip").read_bytes(), b"clone")
            (dest / "horizontal/bios.zip").write_bytes(b"other")
            with self.assertRaisesRegex(ValueError, "different archive"):
                export_parents(self.root, dest, manifest)

    def test_cli_parent_export_uses_cloneof_and_handles_missing_parent(self):
        dat = self.root / "test.dat"
        dat.write_text("""<datafile><header><version>test</version></header>
            <game name="bios" isbios="yes"/>
            <game name="parent" romof="bios"><video type="raster" orientation="horizontal"/></game>
            <game name="clone" cloneof="parent"><video type="raster" orientation="vertical"/></game>
            </datafile>""")
        with tempfile.TemporaryDirectory() as output:
            dest = Path(output)/"selected"
            command = [sys.executable, "-m", "tools.arcade_organize", str(self.root), "--catalog", "fbneo",
                       "--dat", str(dat), "--copy-parents-to", str(dest)]
            subprocess.run(command, check=True, capture_output=True)
            self.assertFalse(dest.exists())
            subprocess.run(command + ["--apply"], check=True, capture_output=True)
            self.assertEqual(sorted(p.name for p in dest.rglob("*.zip")), ["bios.zip", "parent.zip"])
            (self.root/"parent.zip").unlink()
            result = subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertIn("0 archive placements", result.stdout)
