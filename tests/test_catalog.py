import hashlib
import json
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from maintainer.catalog import core_record, machines
from tools._shared.catalog import ROOT, es_records, read_json, verified
from tools._shared.policy import display_gate
from tools.compare import compare, integer_fit


class CatalogTests(unittest.TestCase):
    def test_data_contracts(self):
        for schema_path in sorted((ROOT / "schemas").glob("*.schema.json")):
            with self.subTest(schema=schema_path.name):
                schema = json.loads(schema_path.read_text())
                Draft202012Validator.check_schema(schema)
                data = read_json(schema_path.name.replace(".schema", ""))
                Draft202012Validator(schema, format_checker=FormatChecker()).validate(data)

    def test_joins(self):
        def ids(filename):
            rows = read_json(filename)
            keys = {r["id"] for r in rows}
            self.assertEqual(len(rows), len(keys), filename)
            return keys

        catalog = ids("catalog.json")
        devices = ids("devices.json")
        sources = ids("sources.lock.json") | ids("references.json")
        for name in ("catalog.json", "devices.json", "display-modes.json"):
            for row in read_json(name):
                self.assertTrue(all(s.split("#")[0] in sources for s in row["evidence"]))
                if "requires_base" in row:
                    self.assertIn(row["requires_base"], catalog)
        for row in read_json("assignment-candidates.json"):
            self.assertIn(row["entity"], catalog)
            self.assertIn(row["device"], devices)
        for row in read_json("source-links.json"):
            self.assertIn(row["source"], sources)
            self.assertLessEqual(set(row["targets"]), catalog)
        aliases = read_json("aliases.json")["esde"]
        self.assertLessEqual({i for v in aliases.values() for i in v}, catalog)
        self.assertEqual(aliases["famicom"], aliases["nes"])
        self.assertNotEqual(aliases["fds"], aliases["nes"])
        self.assertCountEqual(aliases["nds"], ["nintendo.ds", "nintendo.dsi"])

    def test_esde_scope_and_ambiguity(self):
        xml = b'<systemList><system><name>nds</name><path>%ROMPATH%/nds</path><extension>.nds .zip</extension><command label="Demo">example</command></system><system><name>new</name><path>new</path></system></systemList>'
        aliases = read_json("aliases.json")["esde"]
        rows = list(es_records(xml, "esde-android", aliases))
        self.assertEqual(rows[0]["candidates"], aliases["nds"])
        self.assertEqual(rows[0]["launchers"][0]["label"], "Demo")
        self.assertEqual(rows[1]["candidates"], [])
        self.assertEqual(list(es_records(xml, "esde-linux", aliases))[0]["source"], "esde-linux")
        with self.assertRaises(ValueError):
            list(es_records(xml.replace(b"<name>new", b"<name>nds"), "esde-linux", aliases))

    def test_nonstandard_firmware_and_unknown(self):
        core = core_record(
            b'display_name="Example"\nfirmware_count=2\nfirmware0="bios.bin"\nfirmware0_opt="false"'
        )
        self.assertEqual(
            core["firmware"], [dict(path="bios.bin", optional=False), dict(path=None, optional=None)]
        )

    def test_integrity_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder)
            (cache / "sample").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Digest mismatch"):
                verified(dict(id="sample", sha256=hashlib.sha256(b"original").hexdigest()), cache)

    def test_display_geometry(self):
        catalog = {r["id"] for r in read_json("catalog.json")}
        rows = read_json("display-modes.json")
        self.assertEqual(len(rows), len({(r["entity"], r["mode"]) for r in rows}))
        for row in rows:
            self.assertIn(row["entity"], catalog)
            if row.get("mode_type") == "output_frame":
                self.assertGreater(row["output_lines"], 0)
                self.assertNotIn("active_px", row)
                continue
            self.assertEqual(
                Fraction(*row["active_px"]) * Fraction(*row["par"]), Fraction(*row["active_dar"])
            )
            previous = row["active_px"]
            for output in row.get("lower_outputs", []):
                self.assertTrue(all(0 < x <= limit for x, limit in zip(output["px"], previous)))
                self.assertNotEqual(output["px"], previous)
                previous = output["px"]
        nes = next(r for r in read_json("display-modes.json") if r["entity"] == "nintendo.nes")
        self.assertNotEqual(Fraction(*nes["active_dar"]), Fraction(*nes["display_dar"]))

    def test_physical_screen_gate(self):
        owned = [d for d in read_json("devices.json") if d["role"] == "owned"]
        self.assertEqual(len(owned), 6)
        required = {s["id"] for s in read_json("catalog.json") if s.get("required_physical_screens") == 2}
        self.assertEqual(required, {"nintendo.ds", "nintendo.dsi", "nintendo.3ds", "nintendo.wii-u"})
        for device in owned:
            self.assertEqual(
                display_gate(2, device["physical_screens"], title_screens=1),
                "pass" if device["physical_screens"] >= 2 else "excluded",
            )
        self.assertEqual(display_gate(2, 2), "pass")
        self.assertEqual(display_gate(2, None), "unknown")
        self.assertEqual(display_gate(1, 1, per_title=True), "unknown")
        self.assertEqual(display_gate(None, 1, title_screens=2, per_title=True), "excluded")

    def test_arcade_and_software_namespaces(self):
        report = read_json("imports/baseline.json")
        games = {g["key"]: g for g in report["mame-machines"]["machines"]}
        self.assertEqual(set(games), {"pacman", "sf2", "punchout"})
        self.assertEqual(games["pacman"]["parent"], "puckman")
        self.assertEqual(games["pacman"]["displays"][0]["rotate"], "90")
        self.assertEqual(len(games["punchout"]["displays"]), 2)
        self.assertEqual(games["sf2"]["controls"][0]["buttons"], "6")
        self.assertEqual(report["software-pokemini"]["list"], "pokemini")
        xml = b'<mame build="test"><machine name="cpu" isdevice="yes"/><machine name="bios" isbios="yes"/></mame>'
        self.assertEqual(machines(xml)["machines"], [])

    def test_import_accounting(self):
        report = read_json("imports/baseline.json")
        for profile, counts in report["profiles"].items():
            pending = sum(profile in profiles for profiles in report["review_queue"].values())
            self.assertEqual(pending, counts["pending"])
            self.assertEqual(counts["total"], counts["resolved"] + counts["ambiguous"] + pending)

    def test_scoped_compatibility(self):
        rows = read_json("compatibility.json")
        routes = {(row["frontend_profile"], row["form"]): row for row in rows if row["emulator"] == "mGBA"}
        self.assertEqual(len(routes), 10)
        identities = {(r["frontend_profile"], r["source_key"], r["lookup_label"]) for r in rows}
        self.assertEqual(len(identities), len(rows))
        self.assertEqual(routes["esde-android", "standalone"]["frontend_route"], "unlisted")
        self.assertEqual(routes["esde-linux", "standalone"]["frontend_route"], "listed")
        self.assertEqual(routes["esde-linuxarm", "libretro_core"]["architecture"], "aarch64")
        self.assertTrue(all(row["performance"] == "untested" for row in rows))
        cores = read_json("imports/baseline.json")["cores"]
        self.assertIs(cores["core-parallel-xbox"]["experimental"], True)
        self.assertIsNone(cores["core-piece"]["experimental"])
        self.assertIs(cores["core-mgba"]["experimental"], False)

    def test_owned_comparisons(self):
        gba = compare("nintendo.game-boy-advance")
        self.assertIn("3× · 720 × 480 · 100.0%", gba)
        self.assertIn("2× · 480 × 320 · 50.0%", gba)
        self.assertEqual(gba.count("Android ES-DE (13 listed)"), 2)
        self.assertEqual(gba.count("Linux, unaudited"), 2)
        self.assertEqual(compare("nintendo.ds").count("Excluded (1 of 2) | — | —"), 5)

    def test_small_panel(self):
        self.assertEqual(integer_fit([240, 160], [1, 1], [160, 144]), "No integer fit")
