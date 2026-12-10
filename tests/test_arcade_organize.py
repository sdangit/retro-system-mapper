import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as XML
from zipfile import ZipFile
from zlib import crc32

from tools.arcade_organize import apply, export_parents, matches_machine, plan, rename_exclusive, reservation


class ArcadeOrganizerTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.snapshot = dict(
            version="test",
            sha256="test",
            bios_sets=["bios"],
            device_sets=[],
            dependencies={"clone": ["parent", "bios"], "parent": ["bios"]},
            unresolved_dependencies=[],
            groups=[],
        )
        for key, orientation, dar in [
            ("parent", "horizontal", "16:9"),
            ("clone", "vertical", "3:4"),
            ("ambiguous", "horizontal", "2:3"),
        ]:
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
                self.assertEqual((self.root / layout / (name + ".zip")).read_bytes(), name.encode())
        self.assertEqual((self.root / "vertical/clone.zip").read_bytes(), b"clone")
        self.assertFalse((self.root / "clone.zip").exists())
        rerun = self.manifest()
        self.assertEqual((rerun["moves"], rerun["copies"]), ([], []))
        apply(self.root, rerun)

    def test_partial_run_can_resume_and_never_overwrites(self):
        first = self.manifest()
        apply(self.root, dict(first, moves=[]))
        retry = self.manifest()
        self.assertEqual(retry["copies"], [])
        (self.root / "vertical/bios.zip").write_bytes(b"conflict")
        with self.assertRaisesRegex(ValueError, "Conflicting copies"):
            apply(self.root, retry)
        self.assertTrue((self.root / "clone.zip").exists())
        with self.assertRaises(FileExistsError):
            rename_exclusive(self.root / "clone.zip", self.root / "vertical/bios.zip")
        self.assertEqual((self.root / "vertical/bios.zip").read_bytes(), b"conflict")

    def test_media_stays_together_and_missing_dependencies_are_reported(self):
        self.snapshot["unresolved_dependencies"] = ["clone"]
        self.snapshot["dependencies"]["clone"].append("absent")
        self.assertIn("clone", self.manifest()["warnings"])
        (self.root / "clone").mkdir()
        result = self.manifest()
        self.assertIn("clone", result["review"])
        self.assertIn("clone", result["vertical_sets"])
        apply(self.root, result)
        self.assertTrue((self.root / "parent.zip").is_file())
        self.assertTrue((self.root / "horizontal/parent.zip").is_file())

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
        for contents, expected in [
            ([b"child"], True),
            ([b"child", b"parent"], True),
            ([b"parent"], False),
            ([b"child", b"other"], False),
        ]:
            with ZipFile(archive, "w") as z:
                for i, entry in enumerate(contents):
                    z.writestr(str(i), entry)
            self.assertEqual(matches_machine(archive, machine), expected)

    def test_mame_rotation_and_legacy_dat_precedence(self):
        self.snapshot["groups"][0]["displays"] = [dict(orientation="vertical", dar=None)]
        record = dict(
            source="historical",
            displays=[dict(orientation="horizontal", dar="4:3")],
            dependencies=["bios"],
            external=False,
        )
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
            dest = Path(output) / "selected"
            command = [
                sys.executable,
                "-m",
                "tools.arcade_organize",
                str(self.root),
                "--catalog",
                "fbneo",
                "--dat",
                str(dat),
                "--copy-parents-to",
                str(dest),
            ]
            subprocess.run(command, check=True, capture_output=True)
            self.assertFalse(dest.exists())
            subprocess.run(command + ["--apply"], check=True, capture_output=True)
            self.assertEqual(sorted(p.name for p in dest.rglob("*.zip")), ["bios.zip", "parent.zip"])
            (self.root / "parent.zip").unlink()
            result = subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertIn("0 archive placements", result.stdout)

    def test_full_mame_cli_stock_paths_dependencies_and_resume(self):
        # These real 0.289 records exercise the offline index and both kinds
        # of portrait display. Start with one archive in the older layout.
        (self.root / "horizontal").mkdir()
        (self.root / "horizontal/conquest.zip").write_bytes(b"conquest")
        for name in ("gnw_ssparky", "babypac", "vectrex", "gp32", "punchout", "galaga", "namco51", "namco54"):
            (self.root / (name + ".zip")).write_bytes(name.encode())
        cmd = [sys.executable, "-m", "tools.arcade_organize", str(self.root), "--catalog", "mame", "--cubexx"]
        vertical = subprocess.check_output(cmd + ["--list-vertical"], text=True).splitlines()
        self.assertEqual(vertical, ["babypac", "conquest", "galaga", "gnw_ssparky", "vectrex"])
        self.assertFalse((self.root / "VARCADE").exists())
        subprocess.run(cmd + ["--apply"], check=True, capture_output=True)
        for name in (*vertical, "namco51", "namco54"):
            self.assertEqual((self.root / "VARCADE" / (name + ".zip")).read_bytes(), name.encode())
        for name in ("gp32", "punchout"):
            self.assertTrue((self.root / "MAME" / (name + ".zip")).is_file())
        self.assertTrue((self.root / "unknown.zip").is_file())
        self.assertIn("0 moves, 0 dependency copies", subprocess.check_output(cmd, text=True))

    def test_mame_packaging_changes_rom_dependencies_and_keeps_media_notes(self):
        from tools._shared.catalog import read_json

        snapshot = read_json("imports/mame-machines.json")
        # tharrierb adds an MCU dependency to its merged parent archive.
        for name in ("tharrier", "m68705r3", "galagao", "galaga", "namco51", "namco54", "kinst"):
            (self.root / (name + ".zip")).touch()
        result = plan(self.root, snapshot, "mame", cubexx=True, packaging="merged")
        self.assertIn(["m68705r3.zip", "VARCADE/m68705r3.zip"], result["copies"])
        nonmerged = plan(self.root, snapshot, "mame", cubexx=True, packaging="non-merged")
        self.assertIn(["namco51.zip", "VARCADE/namco51.zip"], nonmerged["copies"])
        (self.root / "galaga.zip").unlink()
        split = plan(self.root, snapshot, "mame", cubexx=True, packaging="split")
        self.assertIn("galaga", str(split["warnings"]["galagao"]))
        full = plan(self.root, snapshot, "mame", cubexx=True, packaging="fully-non-merged")
        self.assertNotIn("galagao", full["warnings"])
        self.assertIn("kinst", full["warnings"])
        self.assertEqual(full["copies"], [])
