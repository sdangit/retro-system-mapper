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


def normalize(raw, sheet, checked):
    sheets = list(csv.reader(io.StringIO(sheet.decode("utf-8-sig"))))
    if not sheets or sheets[0][1].splitlines()[0] != "Handheld" or sheets[0][2] != "Brand":
        raise ValueError("Unexpected spreadsheet layout")
    rows = defaultdict(list)
    for i, r in enumerate(sheets[1:], 2):
        if r[1] and r[2] and r[1].splitlines()[0] != "Handheld":
            for term in {key(r[1]), key(r[2].split("/")[0] + r[1])}:
                rows[term].append((i, r))
    models = []
    for x in listing(raw):
        slug = x["id"]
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
            if slug in STACKED_PANEL_SOURCES:
                model.update(panel_arrangement="stacked", hardware_source=STACKED_PANEL_SOURCES[slug])
        layout = x.get("thumbstickLayout") or ""
        if layout.startswith(("Double", "Single", "No Thumbsticks")):
            model["controls"]["sticks"] = (
                2 if layout.startswith("Double") else int(layout.startswith("Single"))
            )
        if isinstance(x.get("touchScreen"), bool):
            model["controls"]["touch"] = x["touchScreen"]
        matches = {
            i: r
            for term in (x["fullName"], x["name"])
            for i, r in rows[key(term)]
            if key(x["company"]) in key(r[2]) or key(x["company"]) in key(r[1])
        }
        if not matches and x["name"].startswith(x["company"] + " "):
            # Some listings repeat the manufacturer in both name fields (e.g. AYN Odin 3).
            short = x["name"][len(x["company"]) + 1 :]
            matches = {i: r for i, r in rows[key(short)] if key(x["company"]) in key(r[2])}
        if len(matches) == 1:
            i, r = next(iter(matches.items()))
            if model["physical_screens"] == 2:
                resolved = re.findall(r"(\d+)\s*[x×]\s*(\d+)", r[38])
                if not model["panel_px"] and len(resolved) == 2 and "Secondary:" in r[38]:
                    upper, lower = [list(map(int, pair)) for pair in resolved]
                    model.update(panel_px=upper, panels=dict(upper=dict(px=upper), lower=dict(px=lower)))
                elif (
                    model["panel_px"]
                    and "(x2)" in r[38]
                    and len(resolved) == 1
                    and list(map(int, resolved[0])) == model["panel_px"]
                ):
                    model["panels"]["lower"]["px"] = model["panel_px"]
            model["sheet"] = dict(row=i, name=r[1], resolution=r[38], analogs=r[45], face_buttons=r[46])
        controls = model["controls"]
        pad = (x.get("dpad") or "").splitlines()
        if pad and pad[0].startswith(("Cross", "Disc", "Separated")):
            controls["dpads"] = 2 if pad[0] == "Cross x2" else 1
        if len(matches) == 1:
            face = re.fullmatch(r"(\d+) Buttons", r[46].strip())
            if face:
                controls["face_buttons"] = int(face[1])
            if "L3/R3" in r[45]:
                controls["stick_clicks"] = 2
            rear = r[47].splitlines()
            if rear:
                keys = {part.strip() for part in rear[0].split(",")}
                if keys == {"❌"} or keys >= {"L1", "R1"}:
                    controls["shoulders"] = len(keys & {"L1", "R1"})
                    controls["triggers"] = len(keys & {"L2", "R2"})
                if "Analog Triggers" in rear:
                    controls["analog_triggers"] = True
        if slug == "2ds":
            # The original slab has two viewing areas on one LCD. Preserve both viewport dimensions.
            model["physical_screens"] = 1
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
