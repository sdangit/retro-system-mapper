import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.arcade_organize import export_parents
from tools.mame_1g1r import plan, read_machines


class MameSelectionTests(unittest.TestCase):
    def test_sorted_export_preserves_paths_and_uses_available_revisions(self):
        version, games = read_machines(
            BytesIO(b"""<mame build="0.289 (unknown)">
          <machine name="world"><description>Game (World)</description></machine>
          <machine name="us1" cloneof="world"><description>Game (USA Rev 1)</description></machine>
          <machine name="us2" cloneof="world"><description>Game (USA Rev 2)</description></machine>
          <machine name="boot" cloneof="world"><description>Game (USA bootleg)</description></machine>
          <machine name="bios" isbios="yes"/>
          <machine name="home" romof="bios"><description>Home machine</description></machine>
        </mame>""")
        )
        self.assertEqual(version, "0.289")
        with TemporaryDirectory() as tmp:
            source, dest = Path(tmp) / "input", Path(tmp) / "output"
            for name in ["VARCADE/us1", "VARCADE/world", "VARCADE/boot", "MAME/home", "bios"]:
                path = (source / name).with_suffix(".zip")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(name.encode())
            manifest, _, picks = plan(source, games)
            self.assertEqual(picks, {"world": "us1", "home": "home"})
            self.assertFalse(dest.exists())
            dest.mkdir()
            self.assertEqual(export_parents(source, dest, manifest), 2)
            self.assertEqual(export_parents(source, dest, manifest), 0)
            self.assertEqual((dest / "VARCADE/us1.zip").read_bytes(), b"VARCADE/us1")
            self.assertEqual((dest / "MAME/home.zip").read_bytes(), b"MAME/home")
            self.assertEqual(plan(source, games, ["world"])[2]["world"], "world")
