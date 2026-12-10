import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from tools._shared.catalog import DATA, digest
from tools.folders import folder_layout, main


class FolderWorkflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.output = self.root / "handhelds"
        self.profile = self.root / "export.json"
        self.data = {
            "format": "retro-system-mapper/folders-v1",
            "devices": ["rg-sp", "pocket-nova"],
            "catalog_sha256": digest((DATA / "catalog.json").read_bytes()),
            "placement": "overlap",
            "systems": {
                "nintendo.game-boy-advance": {"targets": {"rg-sp": "primary", "pocket-nova": "secondary"}},
                "sega.32x": {"targets": {"pocket-nova": "selected"}},
                "nintendo.3ds": {"targets": {}},
            },
        }
        self.profile.write_text(json.dumps(self.data))

    def cli(self, *args):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            main(["--profile", str(self.profile), "--output", str(self.output), *map(str, args)])
        return output.getvalue()

    def test_scaffold_uses_export_only_and_preserves_existing_contents(self):
        self.assertIn("Would create", self.cli("--create-folders"))
        self.assertFalse(self.output.exists())
        self.cli("--create-folders", "--apply")
        self.assertTrue((self.output / "pocket-nova/gba").is_dir())
        self.assertTrue((self.output / "pocket-nova/sega.32x").is_dir())
        self.assertFalse((self.output / "rg-sp/nintendo.3ds").exists())
        marker = self.output / "rg-sp/GBA/manual.txt"
        marker.write_text("keep")
        self.assertIn("Exists", self.cli("--create-folders", "--apply"))
        self.assertEqual(marker.read_text(), "keep")

    def test_move_requires_explicit_source_and_unique_mapped_target(self):
        src = self.root / "unrelated name"
        src.mkdir()
        (src / "disc 1").mkdir()
        (src / "disc 1" / "track.txt").write_text("fixture")
        args = ["--from-folder", "nintendo.game-boy-advance", src]
        for switches in (["--create-folders", *args], ["--move-folders"], ["--move-folders", *args]):
            with self.assertRaises(SystemExit):
                self.cli(*switches, "--apply")
        self.assertIn("Would move", self.cli("--move-folders", *args, "--device", "rg-sp"))
        self.assertFalse(self.output.exists())
        self.cli("--create-folders", "--apply")
        self.cli("--move-folders", *args, "--device", "rg-sp", "--apply")
        self.assertFalse(src.exists())
        self.assertEqual((self.output / "rg-sp/GBA/disc 1/track.txt").read_text(), "fixture")

    def test_preflight_rejects_conflicts_and_symlink_escape(self):
        source = self.root / "source"
        source.mkdir()
        self.output.mkdir()
        (self.output / "rg-sp").symlink_to(source, target_is_directory=True)
        with self.assertRaises(SystemExit):
            self.cli("--create-folders", "--apply")
        self.assertEqual(list(source.iterdir()), [])
        (self.output / "rg-sp").unlink()
        self.cli("--create-folders", "--apply")
        (self.output / "pocket-nova/sega.32x/file").touch()
        first = self.root / "first"
        first.mkdir()
        with self.assertRaises(SystemExit):
            self.cli(
                "--move-folders",
                "--device",
                "pocket-nova",
                "--apply",
                "--from-folder",
                "nintendo.game-boy-advance",
                first,
                "--from-folder",
                "sega.32x",
                source,
            )
        self.assertTrue(first.is_dir())
        self.data["systems"]["../outside"] = {"targets": {"pocket-nova": "primary"}}
        with self.assertRaises(ValueError):
            folder_layout(self.data)
