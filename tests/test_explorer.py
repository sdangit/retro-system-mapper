import json
import unittest
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree

from tools._shared.catalog import read_json
from tools._shared.site import overview
from tools.explorer import build_data, panel_diagonals, render
from tools.mapping import REFERENCE_KINDS


class EmbeddedData(HTMLParser):
    def __init__(self):
        super().__init__()
        self.reading = False
        self.data = ""
        self.dependencies = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "script":
            self.reading = attributes.get("id") == "catalog-data"
        if tag in ("script", "img", "iframe", "link"):
            asset = attributes.get("src") or attributes.get("href")
            if asset and urlsplit(asset).scheme != "data":
                self.dependencies.append(asset)

    def handle_endtag(self, tag):
        if tag == "script":
            self.reading = False

    def handle_data(self, data):
        if self.reading:
            self.data += data


class ExplorerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = build_data()
        cls.systems = {s["id"]: s for s in cls.snapshot["systems"]}

    def test_panel_size_formats(self):
        for raw, expected in (
            ("4.0 x2", [4.0, 4.0]),
            ("3.53, 3.02", [3.53, 3.02]),
            ("Main:\r\n7.0 Secondary: 3.5", [7.0, 3.5]),
            ("4.2", None),
        ):
            self.assertEqual(panel_diagonals(dict(size=raw, physical_screens=2)), expected)
        for raw in ("", "0", "5.5 es", "3.53, 3.02"):
            self.assertIsNone(panel_diagonals(dict(size=raw, physical_screens=1)))

    def test_geometry_and_physical_display_limits(self):
        self.assertEqual(len(self.snapshot["devices"]), 6)
        catalog_ids = {e["id"] for e in read_json("catalog.json") if e["kind"] not in REFERENCE_KINDS}
        self.assertEqual(set(self.systems), catalog_ids)
        self.assertEqual(len(self.systems), len(self.snapshot["systems"]))
        self.assertTrue(self.systems["nintendo.game-and-watch"]["per_title"])
        self.assertIsNone(self.systems["runtime.windows"]["screens"])
        for result in self.systems["runtime.windows"]["results"].values():
            self.assertEqual(result, {"gate": "unknown", "views": {}})
        gba = self.systems["nintendo.game-boy-advance"]["results"]
        self.assertEqual(gba["rg-sp"]["views"]["Integer scale"]["active"], [720, 480])
        self.assertEqual(gba["rg-ds"]["views"]["Integer scale"]["active"], [480, 320])
        self.assertEqual(gba["rg-ds"]["views"]["Aspect fit"]["active"], [640, 427])
        snes = self.systems["nintendo.snes"]["results"]["pocket-nova"]["views"]
        self.assertEqual(snes["Reference fit"]["frame"], (1280, 960))
        self.assertEqual(snes["Reference fit"]["active"], (1170, 896))
        results = self.systems["nintendo.snes"]["results"]
        self.assertEqual(results["pocket-nova"]["same_geometry_as"], [])
        self.assertEqual(
            {
                a["device"]
                for a in self.snapshot["assignments"]
                if a["entity"] == "nintendo.snes" and a["proposed_state"] == "primary"
            },
            {"pocket-nova"},
        )
        for key in ("nintendo.ds", "nintendo.dsi", "nintendo.3ds", "nintendo.wii-u"):
            for device, r in self.systems[key]["results"].items():
                if device == "rg-ds":
                    self.assertEqual(r["gate"], "pass")
                else:
                    self.assertEqual(r["gate"], "excluded")
                    self.assertEqual(r["views"], {})
                    self.assertEqual(
                        set(r.get("fallbacks", {})),
                        set() if key == "nintendo.wii-u" else {"stacked", "side_by_side"},
                    )
        self.assertTrue(self.systems["nintendo.wii-u"]["screen_count_is_policy"])

    def test_one_panel_composition_counts_visible_pixels_and_uses_one_scale(self):
        layout = self.systems["nintendo.3ds"]["results"]["odin-3"]["fallbacks"]["stacked"]
        aspect = layout["views"]["Aspect fit"]
        self.assertEqual(aspect["parts"], [[900, 540], [720, 540]])
        self.assertAlmostEqual(layout["aspect_coverage"], 42.1875)
        integer = layout["views"]["Integer scale"]
        self.assertEqual(integer["scale"], 2)
        self.assertEqual(integer["parts"], [[800, 480], [640, 480]])
        self.assertEqual(integer["pixels"], (800 + 640) * 480)

    def test_larger_screen_geometry_preserves_original_order_in_both_orientations(self):
        ds = self.systems["nintendo.ds"]["results"]
        for device, orientation, sizes, coverage in (
            ("cube-xx", "stacked", [[704, 528], [256, 192]], 81.185185),
            ("odin-3", "side_by_side", [[1440, 1080], [480, 360]], 83.333333),
        ):
            emphases = ds[device]["fallbacks"][orientation]["emphases"]
            for side, expected in (("upper", sizes), ("lower", sizes[::-1])):
                result = emphases[side]
                self.assertEqual(result["views"]["Aspect fit"]["parts"], expected)
                self.assertAlmostEqual(result["aspect_coverage"], coverage, places=4)
        tiled = self.systems["nintendo.3ds"]["results"]["odin-3"]["fallbacks"]["side_by_side"]
        self.assertEqual(
            tiled["emphases"]["upper"]["views"]["Integer scale"]["parts"], [[1600, 960], [320, 240]]
        )
        self.assertEqual(
            tiled["emphases"]["lower"]["views"]["Integer scale"]["parts"], [[400, 240], [1280, 960]]
        )

    def test_small_panel_preserves_equal_aspect_fit_below_one_times(self):
        from tools._shared.display_geometry import fallback_layouts

        layouts = fallback_layouts(
            2,
            {"upper": [256, 192], "lower": [256, 192]},
            None,
            None,
            {"physical_screens": 1, "panel_px": [240, 320]},
        )
        stack = layouts["stacked"]
        self.assertEqual(stack["emphases"], {})
        self.assertEqual(stack["views"]["Aspect fit"]["parts"], [[213, 160], [213, 160]])
        self.assertNotIn("Integer scale", stack["views"])

    def test_all_originals_have_a_count_or_a_contextual_screen_rule(self):
        from tools._shared.policy import screen_requirement

        for entity in read_json("catalog.json"):
            key = entity["id"]
            if key not in self.systems:
                continue
            with self.subTest(system=key):
                system = self.systems[key]
                if system["screens"] is None:
                    self.assertIn(
                        entity.get("screen_rule"), ("per-title", "host-defined", "cabinet-dependent")
                    )
                self.assertEqual(system["screen_requirement"], screen_requirement(entity))
        for key in (
            "commodore.c128",
            "philips.cd-i",
            "sega.master-system",
            "nintendo.64dd",
            "nec.pc-engine-cd",
            "sony.ps2",
            "runtime.z-machine",
        ):
            self.assertEqual(self.systems[key]["screens"], 1)
        self.assertEqual(self.systems["sega.model1"]["screen_requirement"], "1 screen in reference cabinet")
        self.assertEqual(self.systems["taito.type-x"]["screen_requirement"], "Depends on the cabinet")
        self.assertEqual(self.systems["runtime.windows"]["screen_requirement"], "Depends on host software")

    def test_handheld_emulator_evidence_across_hosts(self):
        gw = self.systems["nintendo.game-and-watch"]["launchers"]
        self.assertIn("MAME4droid Current (Standalone)", gw["esde-android"])
        for host in ("esde-linuxarm", "esde-linux", "esde-windows"):
            self.assertIn("MAME (Standalone)", gw[host])
            self.assertIn("Handheld Electronic (GW)", gw[host])
        vb = self.systems["nintendo.virtual-boy"]
        self.assertIn("Beetle VB", vb["launchers"]["esde-android"])
        self.assertIn("Mednafen (Standalone)", vb["launchers"]["esde-windows"])
        self.assertEqual(vb["mode"]["raster_px"], [384, 224])
        self.assertEqual(vb["results"]["odin-3"]["gate"], "pass")

    def test_system_names_match_the_catalog_and_matrix(self):
        page = overview()
        main = ElementTree.fromstring(
            "<main>" + page.split("<main>", 1)[1].split("</main>", 1)[0] + "</main>"
        )
        rows = main.findall('.//section[@id="matrix"]//tbody/tr')
        catalog = {e["id"]: e["name"] for e in read_json("catalog.json") if e["kind"] not in REFERENCE_KINDS}
        self.assertEqual({row.get("data-system") for row in rows}, set(catalog))
        for row in rows:
            key = row.get("data-system")
            name = row.findtext("th/a")
            self.assertTrue(name == catalog[key] or name.startswith(catalog[key] + " ("))
        self.assertEqual({key: s["name"] for key, s in self.systems.items()}, catalog)
        self.assertEqual(catalog["sega.32x"], "Sega 32X")
        self.assertEqual(catalog["sony.ps2"], "Sony PlayStation 2")
        self.assertIn("Sega Super 32X", self.systems["sega.32x"]["name_aliases"])

    def test_picker_indexes_names_and_reviewed_folder_aliases(self):
        systems = self.systems
        self.assertEqual(
            systems["nintendo.nes"]["canonical_name"], "Nintendo Entertainment System / Family Computer"
        )
        for alias, expected in {
            "gba": {"nintendo.game-boy-advance"},
            "ags": {"engine.ags"},
            "nds": {"nintendo.ds", "nintendo.dsi"},
            "cave3rd": {"cave.cv1000"},
            "mgba": set(),  # An emulator core, not a frontend folder.
        }.items():
            with self.subTest(alias=alias):
                self.assertEqual(
                    {key for key, row in systems.items() if alias in row["folder_aliases"]}, expected
                )

    def test_arcade_routes_use_the_matching_set_and_frontend(self):
        for layout in ("horizontal", "vertical"):
            mame = self.systems["arcade.mame-" + layout]["arcade_launchers"]
            self.assertIn("MAME4droid Current (Standalone)", mame["esde-android"])
            self.assertIn("MAME 2003-Plus", mame["esde-android"])
            self.assertNotIn("FinalBurn Neo", mame["esde-android"])
            final = self.systems["arcade.fbneo-" + layout]["arcade_launchers"]
            self.assertEqual(final["esde-android"], ["FinalBurn Neo"])
            self.assertIn("FinalBurn Neo (Standalone)", final["esde-linux"])

    def test_arcade_examples_use_the_oriented_grid_of_the_named_set(self):
        inventory = read_json("imports/arcade-displays.json")
        for catalog in ("mame", "fbneo"):
            for side, game in [("vertical", "mushisam"), ("horizontal", "deathsml")]:
                system = self.systems[f"arcade.{catalog}-{side}"]
                (group,) = [g for g in inventory[catalog]["groups"] if game in g["sets"]]
                (screen,) = group["displays"]
                grid = screen["grid"][::-1] if screen["rotate"] in (90, 270) else screen["grid"]
                self.assertIn(game, system["mode"]["mode"])
                self.assertEqual(system["mode"]["raster_px"], grid)
                self.assertEqual(system["results"]["cube-xx"]["views"]["Integer scale"]["scale"], 2)

    def test_expanded_system_display_modes(self):
        for key in ("nintendo.game-boy", "nintendo.game-boy-color"):
            views = self.systems[key]["results"]["pocket-nova"]["views"]
            self.assertEqual(views["Integer scale"]["active"], [960, 864])
        pico = self.systems["fantasy.pico-8"]["results"]["cube-xx"]["views"]
        self.assertEqual(pico["Aspect fit"]["active"], [720, 720])
        self.assertEqual(pico["Integer scale"]["active"], [640, 640])
        psp = self.systems["sony.psp"]["results"]["pocket-nova"]["views"]
        self.assertEqual(psp["Integer scale"]["active"], [960, 544])
        genesis = self.systems["sega.mega-drive"]["results"]["pocket-nova"]["views"]["Reference fit"]
        self.assertEqual(genesis, dict(active=(1170, 896), frame=(1280, 960)))
        gg = self.systems["sega.game-gear"]
        self.assertEqual(gg["mode"]["par"], [6, 5])
        self.assertEqual(gg["results"]["rg-ds"]["views"], {"Aspect fit": {"active": [640, 480]}})
        for key in ("snk.pocket", "snk.pocket-color"):
            system = self.systems[key]
            self.assertEqual(system["mode"]["raster_px"], [160, 152])
            self.assertEqual(system["results"]["cube-xx"]["views"]["Integer scale"]["active"], [640, 608])
        c64 = self.systems["commodore.c64"]
        self.assertEqual(c64["mode"]["raster_px"], [384, 272])
        self.assertEqual(c64["results"]["pocket-nova"]["views"]["Whole scanlines"]["scale"], 3)
        self.assertEqual(c64["alternate_modes"][0]["mode"]["raster_px"], [384, 247])
        self.assertIn("403 × 284", c64["raster_example"])

    def test_segmented_lcd_presets_respect_panel_arrangement(self):
        from tools._shared.display_geometry import device_results

        system = self.systems["nintendo.game-and-watch"]
        variants = [system, *system["alternate_modes"]]
        self.assertEqual(len(variants), 6)
        self.assertEqual(variants[0]["results"]["cube-xx"]["views"], {"Aspect fit": {"active": [720, 480]}})
        self.assertEqual(variants[0]["results"]["rg-ds"]["gate"], "excluded")
        for variant in variants[-2:]:
            self.assertEqual(variant["results"]["cube-xx"]["gate"], "excluded")
        left_right = dict(
            id="pair",
            panel_arrangement="side_by_side",
            physical_screens=2,
            panel_px=[720, 480],
            panels={"left": {"px": [720, 480]}, "right": {"px": [640, 480]}},
        )
        mode = variants[-1]["mode"]
        fit = device_results(system, mode, [left_right])["pair"]["screen_fits"]
        self.assertEqual(fit["left"]["aspect"], [720, 480])
        self.assertEqual(fit["right"]["aspect"], [640, 427])
        self.assertIsNone(fit["right"]["integer"])
        for change in (dict(panel_arrangement=None), dict(panels={"left": left_right["panels"]["left"]})):
            device = dict(left_right, **change)
            self.assertEqual(device_results(system, mode, [device])["pair"]["gate"], "unknown")

    def test_saturn_screen_requirement_and_crt_modes(self):
        saturn = self.systems["sega.saturn"]
        self.assertEqual(saturn["screens"], 1)
        self.assertEqual(saturn["mode"]["active_px"], [320, 224])
        for variant in [saturn, *saturn["alternate_modes"]]:
            for result in variant["results"].values():
                self.assertEqual(result["gate"], "pass")
                self.assertIn("Reference fit", result["views"])
        nova = saturn["results"]["pocket-nova"]["views"]
        self.assertEqual(nova["Reference fit"], {"frame": (1280, 960), "active": (1280, 896)})
        self.assertEqual(nova["Whole scanlines"]["scale"], 4)
        from tools._shared.display_geometry import geometry

        high = next(v["mode"] for v in saturn["alternate_modes"] if v["mode"]["active_px"] == [640, 480])
        self.assertEqual(list(geometry(high, [320, 240])), ["Reference fit"])

    def test_switch_modes_preserve_their_distinct_output_grids(self):
        switch = self.systems["nintendo.switch"]
        variants = [switch, *switch["alternate_modes"]]
        self.assertEqual([v["mode"]["raster_px"] for v in variants], [[1280, 720], [1920, 1080]])
        for v in variants:
            self.assertEqual(v["mode"]["basis"], "output")
            self.assertEqual(v["results"]["odin-3"]["views"]["Aspect fit"]["active"], [1920, 1080])

    def test_regions_and_scan_modes_do_not_imply_game_pixel_dimensions(self):
        xbox = self.systems["microsoft.xbox"]
        variants = {v["mode"]["mode"]: v for v in [xbox, *xbox["alternate_modes"]]}
        pal = variants["PAL · 576i · 4:3"]
        self.assertEqual(pal["mode"]["rate_class_hz"], 50)
        self.assertEqual(pal["mode"]["output_lines"], 576)
        self.assertEqual(pal["mode"]["active_px"], [640, 480])
        self.assertEqual(pal["results"]["pocket-nova"]["views"]["Integer scale"]["scale"], 2)
        for label, w, h in [("NTSC · 480i · 16:9", 1707, 960), ("PAL · 576i · 16:9", 1707, 960)]:
            fit = variants[label]["results"]["odin-3"]["views"]["Whole scanlines"]
            self.assertEqual((fit["scale"], fit["active"]), (2, (w, h)))
        for label in ("NTSC · 720p · 16:9", "NTSC · 1080i · 16:9"):
            views = variants[label]["results"]["pocket-nova"]["views"]
            self.assertEqual(views["Aspect fit"]["active"], [1280, 720])
            self.assertEqual("Integer scale" in views, label.startswith("NTSC · 720p"))
            self.assertEqual(views["Aspect fit"]["basis"], "output")
        self.assertNotIn("basis", self.systems["snk.pocket"]["results"]["pocket-nova"]["views"]["Aspect fit"])
        self.assertEqual(
            self.systems["bandai.wonderswan"]["alternate_modes"][0]["mode"]["raster_px"], [144, 224]
        )
        self.assertIn("256 × 192", self.systems["nintendo.ds"]["display_note"])

    def test_overview_tables_agree_without_scripts(self):
        main = ElementTree.fromstring(
            "<main>" + overview().split("<main>", 1)[1].split("</main>", 1)[0] + "</main>"
        )
        handheld = main.find('.//section[@id="by-handheld"]//table')
        matrix = main.find('.//section[@id="matrix"]//table')
        devices = [
            "rc-anbernic-rg-rotate",
            "rc-anbernic-rg-476h",
            "pocket-nova",
            "rc-retroid-pocket-6",
            "rc-thor",
        ]
        expected_groups = [("1:1", 1), ("4:3", 2), ("16:9", 2)]
        for table in (handheld, matrix):
            groups = table.findall(".//thead/tr/th[@scope='colgroup']")
            self.assertEqual([(g.text, int(g.get("colspan"))) for g in groups], expected_groups)
            self.assertEqual(
                [th.get("data-device") for th in table.findall(".//thead/tr/th[@data-device]")], devices
            )
        rows = matrix.findall("tbody/tr")
        keys = list(dict.fromkeys(r.get("data-system") for r in rows))
        self.assertEqual(keys, sorted(self.systems, key=lambda k: self.systems[k]["name"].casefold()))
        for idx, column in enumerate(handheld.findall("tbody/tr/td")):
            expected = {
                (r.get("data-system"), int(r.get("data-mode"))): r.findall("td")[idx].get("data-state")
                for r in rows
                if r.findall("td")[idx].get("data-state")
            }
            actual = {}
            for item in column.findall("ul/li"):
                key, state = item.get("data-system"), item.get("data-state")
                self.assertIn(state, {"primary", "secondary"})
                for link in item.findall(".//a"):
                    self.assertEqual(link.get("aria-describedby"), "key-" + state)
                    params = parse_qs(urlsplit(link.get("href")).query)
                    self.assertEqual(params["device"], [devices[idx]])
                    self.assertEqual(params["system"], [key])
                    pair = key, int(params["mode"][0])
                    self.assertNotIn(pair, actual)
                    actual[pair] = state
            self.assertEqual(actual, expected)

    def test_only_inline_icons_are_self_contained(self):
        parser = EmbeddedData()
        parser.feed(
            '<link rel="icon" href="data:image/svg+xml,%3Csvg/%3E">'
            '<link rel="icon" href="favicon.ico">'
            '<link rel="icon" href="https://example.org/favicon.ico">'
        )
        self.assertEqual(parser.dependencies, ["favicon.ico", "https://example.org/favicon.ico"])

    def test_scoped_evidence_and_portable_export(self):
        parser = EmbeddedData()
        parser.feed(render())
        self.assertFalse(parser.dependencies)
        payload = json.loads(parser.data)
        self.assertEqual(len(payload["devices"]), 6)
        for row in payload["systems"] + payload["devices"]:
            for source in row["evidence"]:
                self.assertIn(source.split("#")[0], payload["sources"])
        routes = [
            r
            for r in payload["routes"]
            if r["entity"] == "nintendo.snes" and r["frontend_profile"] == "esde-android"
        ]
        self.assertEqual(len(routes), 11)
        self.assertTrue(all(r["performance"] == "untested" for r in routes))

    def test_comparisons_are_readable_before_scripts_run(self):
        # Parse only the initial main element, excluding scripts and inert template content.
        markup = render().split('<main id="explorer">', 1)[1].split("</main>", 1)[0]
        report = ElementTree.fromstring(markup.replace("<br>", "<br/>"))
        for system in self.systems.values():
            section = report.find(f'section[@id="system-{system["id"]}"]')
            self.assertEqual(section.findtext("h2"), system["name"])
            rows = section.findall("table/tbody/tr")
            self.assertEqual(len(rows), len(self.snapshot["devices"]))
            for device, row in zip(self.snapshot["devices"], rows):
                self.assertEqual(row.findtext("th"), device["name"])
                result = system["results"][device["id"]]
                content = "".join(row.findall("td")[1].itertext())
                if result["gate"] == "excluded":
                    self.assertIn("Excluded", content)
                elif result.get("screen_fits"):
                    for fit in result["screen_fits"].values():
                        self.assertIn(" × ".join(map(str, fit["aspect"])) + " px aspect fit", content)
                elif not result["views"]:
                    self.assertIn("unaudited", content)
                for label, view in result["views"].items():
                    self.assertIn(label, content)
                    self.assertIn(
                        " × ".join(map(str, view["active"]))
                        + (
                            " px frame"
                            if view.get("frame_only") or view.get("basis") == "output"
                            else " px active"
                        ),
                        content,
                    )
