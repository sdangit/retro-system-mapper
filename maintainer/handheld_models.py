"""Normalize the public listing and cross-reference named entries in the Handhelds sheet."""

import argparse
import csv
import hashlib
import io
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

from maintainer.handheld_controls import reviewed_face_buttons
from tools._shared.catalog import DATA

LIST = "https://retrocatalog.com/retro-handhelds"
SHEET = "https://docs.google.com/spreadsheets/d/1irg60f9qsZOkhp0cwOU7Cy4rJQeyusEUzTNQzhoTYTU/edit?gid=0"
# Local identifiers retain saved assignments and the owner's more specific setup.
LOCAL = {
    "anbernic-rg-sp": "rg-sp",
    "rg-477v": "rg477v",
    "retroid-pocket-classic": "pocket-classic",
    "retroid-pocket-nova": "pocket-nova",
    "rg-cube-xx": "cube-xx",
    "batlexp-g350": "g350",
    "ayn-odin-3": "odin-3",
    "anbernic-rg-ds": "rg-ds",
}
SCORES = "gb nes genesis gba snes ps ds n64 dreamcast psp saturn gamecube 3ds wii ps2 switch wiiu ps3 currentGen".split()

# Names reviewed against the model's chip, revision and screen. Shared family
# rows supply controls only where both listed editions use the same layout.
SHEET_NAMES = {
    "rg-35xx": "RG35XX 2024",
    "anbernic-rg-rotate-metal": "RG Rotate",
    "abxylute-cloud": "Abxylute Cloud Gaming Handheld",
    "konkr-pocket-fit": "KONKR Pocket Fit G3 Gen 3",
    "konkr-pocket-fit-elite": "KONKR Pocket Fit 8 Elite",
    "kt-r2-32": "KT-R2",
    "kt-r2-43": "KT-R2",
    "msi-claw-8-ex-ai": "MSI Claw 8 EX AI+",
    "retroid-pocket-flip-2-d1100": "Retroid Pocket Flip 2",
    "retroid-pocket-flip-2-sd865": "Retroid Pocket Flip 2",
    "trimui-brick": "TRIMUI Smart Brick",
}

# Pixel grids used by emulators in playing orientation. Keep the quoted raw
# panel dimensions separately for provenance (RG280V has rectangular pixels).
PLAYBACK_GRIDS = {
    "rg-351m": ([480, 320], "https://github.com/berickphilip/es-theme-epic-optimizedportable-RG351PM"),
    "rg-351p": ([480, 320], "https://github.com/berickphilip/es-theme-epic-optimizedportable-RG351PM"),
    "rg-280v": ([320, 240], "https://github.com/anthonycaccese/sm-theme-art-book"),
}

# Physical panel positions verified from the manufacturer's hardware illustrations.
# A newly listed dual-screen model still needs its arrangement reviewed.
NINTENDO_MANUALS = "https://www.nintendo.com/en-gb/Corporate/Consumer-Information/Manuals-and-additional-documents/Manuals-and-additional-documents-622121.html"
STACKED_PANEL_SOURCES = {
    **dict.fromkeys(
        ("ds", "ds-lite", "dsi", "dsi-xl", "3ds", "3ds-xl", "new-3ds", "new-3ds-xl", "new-2ds-xl"),
        NINTENDO_MANUALS,
    ),
    "anbernic-rg-ds": "https://win.anbernic.com/product/637.html",
    "anbernic-rg-ds-plus": "https://anbernic.com/blogs/news/anbernic-rg-ds-plus-first-look",
    "anbernic-rg-dds": "https://anbernic.com/a/shop/content/articles/news/anbernic-rg-dds-first-look",
    "ayaneo-flip-ds": "https://store.ayaneo.com/article/810",
    "pocket-ds": "https://store.ayaneo.com/article/892",
    "onexsugar-sugar-1": "https://onexplayerstore.com/pages/onexsugar-sugar-console-fusion-function-guide",
    "retroid-pocket-duo": "https://www.goretroid.com/products/retroid-pocket-duo-handheld",
    **dict.fromkeys(
        ("retroid-pocket-duo-lite", "retroid-pocket-duo-lite-plus"),
        "https://www.goretroid.com/products/retroid-pocket-duo-lite-handheld",
    ),
    **dict.fromkeys(("thor", "thor-lite"), "https://www.ayntec.com/products/ayn-thor"),
}


# Panel-specific evidence for stylus placement. A device-wide touchscreen flag
# does not establish which physical panel accepts taps.
LOWER_TOUCH_SOURCES = {
    **{slug: source for slug, source in STACKED_PANEL_SOURCES.items() if source == NINTENDO_MANUALS},
    **{
        slug: STACKED_PANEL_SOURCES[slug]
        for slug in (
            "anbernic-rg-ds",
            "anbernic-rg-ds-plus",
            "thor",
            "thor-lite",
            "ayaneo-flip-ds",
            "pocket-ds",
        )
    },
    "anbernic-rg-dds": "https://www.geeky-gadgets.com/anbernic-rg-dds-console-review/",
    "onexsugar-sugar-1": "https://onexplayerstore.com/collections/all-products/products/onexsugar-sugar-1-the-world-s-first-transformable-dual-screen-handheld-console",
    "retroid-pocket-duo": "https://arkivo.dev/handhelds/retroid-pocket-duo",
    "retroid-pocket-duo-lite": "https://wiki.gammaos.net/duo-lite",
    "retroid-pocket-duo-lite-plus": "https://www.handheldsarena.com/devices/retroid/pocket-duo-lite-plus/",
}


# A missing analog flag alone does not establish digital-only hardware.
DIGITAL_TRIGGERS = {
    "switch": "https://stevivor.com/reviews/nintendo-switch-review/",
    "switch-2": "https://www.digitec.ch/en/page/nintendo-switch-2-tested-in-detail-useful-innovations-and-annoying-weaknesses-38410",
    "anbernic-rg-ds-plus": "https://www.joeysretrohandhelds.com/reviews/anbernic-rg-ds-plus-quick-look/",
    "anbernic-rg-ds": "https://techxreviews.com/anbernic-rg-ds-review/",
    "rg-477v": "https://www.androidauthority.com/anbernic-rg-477v-review-3634194/",
    "rg-477m": "https://www.zelpio.com/blog/anbernic-rg477m-review-2026/",
    "trimui-brick-pro": "https://techtactician.com/trimui-brick-pro-hands-on-review/",
    "batlexp-g350": "https://pocket-gaming.org/device/batlexp-batlexp-g350/",
    "anbernic-rg-dds": LOWER_TOUCH_SOURCES["anbernic-rg-dds"],
    "onexsugar-sugar-1": "https://pocket-gaming.org/device/onexsugar-onexsugar-sugar-1/",
    **dict.fromkeys(
        ("retroid-pocket-duo-lite", "retroid-pocket-duo-lite-plus"),
        "https://www.androidauthority.com/retroid-pocket-duo-lite-plus-3713310/",
    ),
}


def key(text):
    return re.sub(r"[^a-z0-9]", "", text.lower().replace("+", "plus"))


def listing(raw):
    chunks = re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', raw.decode())
    stream = "".join(json.loads(c) for c in chunks)
    for line in stream.splitlines():
        if '"defJson":' in line:
            records = json.loads(line.split(":", 1)[1])[3]["defJson"]
            if records and len({r["id"] for r in records}) == len(records):
                return records
    raise ValueError("Missing or duplicate model inventory in listing")


def imported_controls(record, row):
    controls = {}
    layout = record.get("thumbstickLayout") or ""
    analogs = row[45].strip() if row else ""
    first = analogs.partition("\n")[0].strip()
    if first.startswith("With optional mini dock:") or first == "❌":
        controls["sticks"] = 0
    elif first.startswith(("Dual thumbsticks", "Dual slidepads")):
        controls["sticks"] = 2
    elif first.startswith("Single thumbstick"):
        controls["sticks"] = 1
    elif layout.startswith(("Double", "Single", "No Thumbsticks")):
        controls["sticks"] = 2 if layout.startswith("Double") else int(layout.startswith("Single"))
    elif record.get("analogs") is False:
        controls["sticks"] = 0

    if record["id"] == "xperia-play":
        controls["sticks"] = 0  # Capacitive touchpads replace the physical thumbsticks.
    negatives = {item["text"] for item in record.get("cons", [])}
    no_clicks = {
        "No support for L3/R3 inputs (button clicks on analog sticks)",
        "No L3/R3 (button presses on analog sticks aren't mapped to anything)",
    }
    if isinstance(record.get("touchScreen"), bool):
        controls["touch"] = record["touchScreen"]
    elif negatives & {
        "No touchscreen makes Android navigation difficult",
        "Android without a touchscreen can be frustrating at times",
    }:
        controls["touch"] = False
    pad = (record.get("dpad") or "").splitlines()
    if pad and pad[0].startswith(("Cross", "Disc", "Separated")):
        controls["dpads"] = 2 if pad[0] == "Cross x2" else 1
    if row and (face := re.fullmatch(r"(\d+) Buttons", row[46].strip())):
        controls["face_buttons"] = int(face[1])
    sticks = controls.get("sticks")
    if record["id"] == "r36s":
        # The standard R36S exposes BTN_THUMBL/R; the sheet says “No L3/R3”.
        controls["stick_clicks"] = 2
    elif sticks == 0 or "No L3/R3" in first or negatives & no_clicks or record.get("l3r3") is False:
        controls["stick_clicks"] = 0
    elif sticks and (record.get("l3r3") is True or re.search(r"\bL3(?:/R3)?\b(?![?/])", first)):
        controls["stick_clicks"] = sticks

    rear = row[47].splitlines() if row else []
    keys = {part.strip() for part in rear[0].split(",")} if rear else set()
    for field, flag, buttons in (("shoulders", "l1r1", {"L1", "R1"}), ("triggers", "l2r2", {"L2", "R2"})):
        if record.get(flag) is True or keys >= buttons:
            controls[field] = 2
        elif record.get(flag) is False or keys == {"❌"} or keys >= {"L1", "R1"}:
            controls[field] = 0
    if record.get("analogTriggers") is True or "Analog Triggers" in rear:
        controls["analog_triggers"] = True
    # Shake input uses an accelerometer. A gyroscope alone measures rotation.
    if row and "accelerometer" in row[56].lower():
        controls["motion"] = True
    if row and re.search(r"\bfull QWERTY keyboard\b|QWERTY keyboard \(physical keys\)", row[48], re.I):
        controls["text_entry"] = True
    if row and "L/R Mouse Buttons" in row[48]:
        controls["mouse_buttons"] = 2
    return controls


def normalize(raw, sheet, checked):
    sheets = list(csv.reader(io.StringIO(sheet.decode("utf-8-sig"))))
    columns = {
        1: "Handheld",
        2: "Brand",
        38: "Resolution",
        45: "Analogs",
        46: "Face Buttons",
        47: "Shoulder Buttons",
        56: "Sensors",
    }
    if (
        not sheets
        or len(sheets[0]) <= max(columns)
        or any(sheets[0][i].partition("\n")[0] != name for i, name in columns.items())
    ):
        raise ValueError("Unexpected spreadsheet layout")
    rows = defaultdict(list)
    for i, r in enumerate(sheets[1:], 2):
        if r[1] and r[2] and r[1].splitlines()[0] != "Handheld":
            names = {r[1], *re.split(r"\s+/\s+", r[1])}
            for term in {key(prefix + name) for name in names for prefix in ("", r[2].split("/")[0])}:
                rows[term].append((i, r))
    models = []
    for x in listing(raw):
        slug = x["id"]
        if any(
            type(x[k]) not in (int, float) or not 0 <= x[k] <= 100 for k in SCORES if x.get(k) is not None
        ):
            raise ValueError(f"Invalid performance score for {slug}")
        if not isinstance(x.get("isDualScreen"), bool) or not isinstance(x.get("isUpcoming"), bool):
            raise ValueError(f"Missing screen count or release status for {slug}")
        if not re.fullmatch(r"[a-z0-9-]+", slug):
            raise ValueError(f"Unexpected model slug {slug}")
        model = dict(
            id=LOCAL.get(slug, "rc-" + slug),
            name=x["fullName"],
            brand=x["company"],
            source_id=slug,
            os_options=x["operatingSystem"],
            chip=x.get("chip"),
            ram=x.get("ram"),
            resolution=x.get("resolution"),
            aspect=x.get("aspectRatio"),
            size=x.get("screenSize"),
            form=x.get("formFactor"),
            released=x.get("releaseDate"),
            upcoming=bool(x.get("isUpcoming")),
            controls={},
            physical_screens=2 if x.get("isDualScreen") else 1,
            performance_ceiling=x.get("mostPowerFullSystem"),
            performance_scores={k: x[k] for k in SCORES if isinstance(x.get(k), (float, int))},
        )
        res = (model["resolution"] or "").strip()
        grids = re.findall(r"(\d+)\s*[x×]\s*(\d+)", res)
        sizes = [list(map(int, pair)) for pair in grids]
        # Alternative SKUs and undecoded displays have no default raster.
        model["panel_px"] = sizes[0] if sizes and "or" not in res.lower() else None
        if model["physical_screens"] == 2:
            lower = sizes[1] if len(sizes) == 2 else None
            if slug in {"ds", "ds-lite", "dsi", "dsi-xl", "anbernic-rg-ds"}:
                lower = model["panel_px"]
            if slug in {"new-2ds-xl", "new-3ds", "new-3ds-xl", "3ds", "3ds-xl"} and model["panel_px"] == [
                800,
                240,
            ]:
                model["panel_px"] = [400, 240]  # one eye of the stereoscopic panel
            model["panels"] = dict(upper=dict(px=model["panel_px"]), lower=dict(px=lower))
            if slug in LOWER_TOUCH_SOURCES:
                model["panels"]["lower"]["touch"] = True
                model["lower_touch_source"] = LOWER_TOUCH_SOURCES[slug]
            if slug in STACKED_PANEL_SOURCES:
                model.update(panel_arrangement="stacked", hardware_source=STACKED_PANEL_SOURCES[slug])
        names = [SHEET_NAMES[slug]] if slug in SHEET_NAMES else (x["fullName"], x["name"])
        matches = {
            i: r
            for term in names
            for i, r in rows[key(term)]
            if key(x["company"]) in key(r[2]) or key(x["company"]) in key(r[1])
        }
        if not matches and slug not in SHEET_NAMES and x["name"].startswith(x["company"] + " "):
            # Some listings repeat the manufacturer in both name fields (e.g. AYN Odin 3).
            short = x["name"][len(x["company"]) + 1 :]
            matches = {i: r for i, r in rows[key(short)] if key(x["company"]) in key(r[2])}
        if len(matches) == 1:
            i, r = next(iter(matches.items()))
            if model["physical_screens"] == 2:
                resolved = re.findall(r"(\d+)\s*[x×]\s*(\d+)", r[38])
                if not model["panel_px"] and len(resolved) == 2 and "Secondary:" in r[38]:
                    upper, lower = [list(map(int, pair)) for pair in resolved]
                    model["panel_px"] = model["panels"]["upper"]["px"] = upper
                    model["panels"]["lower"]["px"] = lower
                elif (
                    model["panel_px"]
                    and "(x2)" in r[38]
                    and len(resolved) == 1
                    and list(map(int, resolved[0])) == model["panel_px"]
                ):
                    model["panels"]["lower"]["px"] = model["panel_px"]
            model["sheet"] = dict(row=i, name=r[1], resolution=r[38], analogs=r[45], face_buttons=r[46])
        controls = imported_controls(x, next(iter(matches.values())) if len(matches) == 1 else None)
        model["controls"] = controls
        if slug in DIGITAL_TRIGGERS and controls.get("triggers") == 2 and "analog_triggers" not in controls:
            controls["analog_triggers"] = False
            model["controls_source"] = DIGITAL_TRIGGERS[slug]
        if "face_buttons" not in controls and (reviewed := reviewed_face_buttons(slug)):
            controls["face_buttons"], model["face_buttons_source"] = reviewed
        if slug == "xperia-play":
            model["controls_source"] = "https://www.gsmarena.com/sony_ericsson_xperia_play-review-582p2.php"
        if slug == "r36s":
            model["controls_source"] = "https://genretrogames.com/pages/r36s-user-manual"
        if slug in PLAYBACK_GRIDS:
            model["panel_px"], model["display_source"] = PLAYBACK_GRIDS[slug]
        if slug == "anbernic-rg-47g1":
            model.update(
                hardware_source="https://anbernic.com/products/rg-47g1",
                ram=None,
                ram_options=["4 GB", "8 GB"],
                aliases=["RG47G1"],
            )
            # The listing shares this placeholder with other upcoming models.
            if model["upcoming"] and model["released"] == "2027 / 11":
                model["released"] = None
        if slug == "ayaneo-geek-1s":
            model["panel_px"] = None
            model["resolution"] = "1920 x 1200 or 1280 x 800"
            model["display_source"] = "https://www.ayaneo.com/product/AYANEOGEEK1S.html"
        if slug == "2ds":
            # The original slab has two viewing areas on one LCD. Preserve both viewport dimensions.
            model["physical_screens"] = 1
            model["panels"]["lower"]["touch"] = True
            model["lower_touch_source"] = NINTENDO_MANUALS
            model["hardware_source"] = "https://www.ifixit.com/Guide/Nintendo+2DS+Screen+Replacement/35845"
        if slug == "retroid-pocket-classic":
            # One source listing covers two physical layouts. Keep the existing owned ID.
            for ident, layout, count in (("pocket-classic", "six", 6), ("pocket-classic-4", "four", 4)):
                models.append(
                    dict(
                        model,
                        id=ident,
                        name=f"{model['name']} ({layout}-button)",
                        source_name=model["name"],
                        aliases=[f"RPC {count}-button", f"Pocket Classic {count}"],
                        controls={
                            **model["controls"],
                            "face_buttons": count,
                            "face_geometry": "two_rows_of_three" if count == 6 else "diamond",
                        },
                        hardware_source="https://www.goretroid.com/products/retroid-pocket-classic",
                        ram=None,
                        ram_options=["4 GB", "6 GB"],
                    )
                )
        else:
            models.append(model)
    return dict(
        sources=dict(
            retrocatalog=dict(url=LIST, sha256=hashlib.sha256(raw).hexdigest()),
            handhelds_sheet=dict(url=SHEET, sha256=hashlib.sha256(sheet).hexdigest()),
        ),
        checked=checked,
        models=sorted(models, key=lambda m: m["id"]),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("listing", type=Path)
    cli.add_argument("sheet", type=Path)
    cli.add_argument("--date", default=date.today().isoformat())
    args = cli.parse_args()
    result = normalize(args.listing.read_bytes(), args.sheet.read_bytes(), args.date)
    (DATA / "handheld-models.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
