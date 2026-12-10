import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from maintainer.crosswalk import crosswalk
from tools._shared.catalog import read_json
from tools._shared.presentation import crt_view
from tools.compare import compare
from tools.gba_preview import preview
from tools.inventory import scan
from tools.staging_report import render


class StagingTests(unittest.TestCase):
    def test_crt_picture_inside_reference_frame(self):
        modes = {x["entity"]: x for x in read_json("display-modes.json")}
        fit = crt_view(modes["nintendo.snes"], (1280, 960))
        self.assertEqual(fit["frame"], (1280, 960))
        self.assertEqual(fit["active"], (1170, 896))
        self.assertEqual(fit["integer_height"], 4)
        self.assertEqual(crt_view(modes["nintendo.nes"], (720, 720))["frame"], (720, 540))

    def test_game_specific_arcade(self):
        self.assertEqual(compare("mame:punchout").count("Excluded ("), 5)
        self.assertIn("90° rotation", compare("mame:pacman"))
        self.assertIn("6 face buttons for 6 actions", compare("mame:sf2"))

    def test_cross_source_collisions_are_suggestions(self):
        rows = crosswalk(
            b"example:\n  name: New Name\n  hardware: computer",
            [{"id": "name", "name": "New Name"}],
            {"example": ["key"]},
            [],
        )
        self.assertEqual(rows[0]["targets"], [])
        self.assertEqual(rows[0]["suggestions"], ["key", "name"])

    def test_staging_layout_and_descriptors(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            game = root / "custom-folder"
            game.mkdir()
            (game / "systeminfo.txt").write_text(
                "System name:\npsx\n\nSupported file extensions:\n.m3u .cue .bin"
            )
            (game / "Game.m3u").write_text("Game.cue\nMissing.cue\n../outside\n")
            (game / "Game.cue").write_text('FILE "Game track.bin" BINARY\n')
            (game / "Game track.bin").touch()
            (game / "external.bin").symlink_to(root / "absent")
            (game / "media").mkdir()
            (game / "media" / "cover.bin").touch()
            (root / "__UNUSED" / "nds").mkdir(parents=True)
            r = scan(root, {}, {"psx": ["sony.playstation"]})
            s = next(row for row in r["folders"] if row["lane"] == "active")
            self.assertEqual(s["source_key"], "psx")
            self.assertEqual(s["matched_files"], 3)
            self.assertEqual(s["unreferenced_matching_files"], 1)
            self.assertEqual(s["missing_references"][0]["reference"], "Missing.cue")
            self.assertEqual(s["external_references"][0]["reference"], "../outside")
            self.assertEqual(r["totals"]["untested"]["folders"], 1)
            self.assertIn("Missing.cue", render(r))

    def test_preview_never_writes_and_hashes_existing_files(self):
        with TemporaryDirectory() as tmp:
            src, dst = Path(tmp, "src"), Path(tmp, "dst")
            src.mkdir()
            dst.mkdir()
            for name in ("same", "diff", "new"):
                (src / (name + ".gba")).write_bytes(b"src")
            (dst / "same.gba").write_bytes(b"src")
            (dst / "diff.gba").write_bytes(b"dst")
            self.assertEqual(preview(src)["counts"], {"target_unknown": 3})
            self.assertEqual(
                preview(src, dst)["counts"], {"already_present": 1, "conflict": 1, "would_copy": 1}
            )
            self.assertFalse((dst / "new.gba").exists())
            self.assertEqual((dst / "diff.gba").read_bytes(), b"dst")
            with self.assertRaises(ValueError):
                preview(src, src)

    def test_preview_never_traverses_destination_links(self):
        with TemporaryDirectory() as tmp:
            src, dst = Path(tmp, "src"), Path(tmp, "dst")
            (src / "games").mkdir(parents=True)
            dst.mkdir()
            (src / "games" / "game.gba").touch()
            (dst / "games").symlink_to(src, target_is_directory=True)
            self.assertEqual(preview(src, dst)["counts"], {"parent_conflict": 1})
