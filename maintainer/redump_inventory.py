"""Rebuild the Redump metadata census from a saved downloads index and DAT ZIPs."""

import argparse
import hashlib
import html
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

# Reviewed associations between Redump system codes and mapper catalog IDs.
SYSTEMS = {
    "3DO": "platform.3do",
    "ACD": "commodore.amiga-family",
    "AJCD": "atari.jaguar-cd",
    "ARCH": "acorn.archimedes",
    "ATARIST": "atari.st",
    "CD32": "commodore.cd32",
    "CDI": "philips.cd-i",
    "CDTV": "commodore.cdtv",
    "CHIHIRO": "sega.chihiro",
    "CPS3": "capcom.cps3",
    "DC": "sega.dreamcast",
    "FMT": "fujitsu.fm-towns",
    "GC": "nintendo.gamecube",
    "HS": "mattel.hyperscan",
    "LINDBERGH": "sega.lindbergh",
    "MAC": "apple.macintosh-family",
    "MCD": "sega.mega-cd",
    "NAOMI": "sega.naomi-gd",
    "NAOMI2": "sega.naomi2",
    "NGCD": "snk.neo-geo-cd",
    "NUON": "vm-labs.nuon",
    "PALM": "runtime.palm-os",
    "PC": "computer.ibm-pc",
    "PC-88": "nec.pc-8800",
    "PC-98": "nec.pc-9800",
    "PC-FX": "nec.pc-fx",
    "PCE": "nec.pc-engine-cd",
    "PS2": "sony.ps2",
    "PS3": "sony.ps3",
    "PS4": "sony.ps4",
    "PSP": "sony.psp",
    "PSX": "sony.playstation",
    "QIS": "bandai.playdia",
    "SS": "sega.saturn",
    "SYMBIAN": "runtime.symbian",
    "TRF": "arcade.triforce",
    "WII": "nintendo.wii",
    "WIIU": "nintendo.wii-u",
    "X68K": "sharp.x68000",
    "XBOX": "microsoft.xbox",
    "XBOX360": "microsoft.xbox-360",
    "XBOXONE": "microsoft.xbox-one",
}


def inventory(folder, checked):
    index = (folder / "index.html").read_text(encoding="utf-8")
    record_fields = defaultdict(set)
    downloads = []
    for row in re.findall(r"<tr>(.*?)</tr>", index, re.S):
        for kind, system in re.findall(r'href="/(datfile|extras)/([a-zA-Z0-9_-]+)"', row):
            filename = system if kind == "datfile" else "extras-" + system
            with ZipFile(folder / (filename + ".zip")) as archive:
                (member,) = archive.namelist()
                if not member.lower().endswith(".dat"):
                    raise ValueError(f"Expected one DAT in {filename}.zip")
                raw = archive.read(member)
            root = ET.fromstring(raw)
            games = root.findall("game")
            categories = Counter(game.findtext("category") or "(unspecified)" for game in games)
            for game in games:
                for element in game.iter():
                    record_fields[element.tag].update(element.attrib)
            record = dict(
                system=system,
                label=html.unescape(re.search(r"<td>(.*?)</td>", row)[1]),
                kind=kind,
                url=f"https://redump.info/{kind}/{system}",
                version=root.findtext("header/version"),
                dat_sha256=hashlib.sha256(raw).hexdigest(),
                records=len(games),
                categories=dict(sorted(categories.items())),
                file_records=sum(len(game.findall("rom")) for game in games),
            )
            if kind == "datfile" and system in SYSTEMS:
                record["related_catalog_id"] = SYSTEMS[system]
            downloads.append(record)
    if not downloads or len(downloads) != len(re.findall(r'href="/(?:datfile|extras)/', index)):
        raise ValueError("Could not account for the DAT links in the saved Redump downloads index.")
    return dict(
        source="https://redump.info/downloads",
        checked=checked,
        record_elements_and_attributes={k: sorted(v) for k, v in sorted(record_fields.items())},
        downloads=downloads,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--date", required=True, help="Observation date of the saved downloads index")
    args = parser.parse_args()
    result = inventory(args.directory, args.date)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
