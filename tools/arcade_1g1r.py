"""Select one FBNeo arcade release per DAT family and write CubeXX DATs for Igir."""

import argparse
import re
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET

from ._shared.arcade_sets import screen
from .arcade_organize import orientation

REGIONS = (
    ("USA", re.compile(r"(?<!\w)(?:USA|US|U\.S\.(?:A\.?)?|North America)(?!\w)", re.I)),
    ("World", re.compile(r"\bWorld\b", re.I)),
    ("Europe", re.compile(r"\b(?:Europe|Euro|European)\b", re.I)),
)
NONRETAIL = re.compile(r"\b(?:bootleg|hack|prototype|proto|demo)\b", re.I)
REVISION = re.compile(
    r"\b(?:rev(?:ision)?\.?\s*|ver(?:sion)?\.?\s*|v\s*(?=\d))"
    r"([a-z]?\d+(?:\.\d+)*[a-z]?|[a-z])\b",
    re.I,
)
DATE = re.compile(r"\b(?:(\d{4}|\d{2})(\d{2})(\d{2})|(\d{1,2})/(\d{1,2})/(\d{4}|\d{2}))\b")
FOLDERS = {"horizontal": "FBNEO", "vertical": "VARCADE"}


def latest_date(qualifiers):
    dates = []
    qualifiers = re.sub(r"\b(\d{4})[-/](\d{2})[-/](\d{2})\b", r"\1\2\3", qualifiers)
    for y, m, d, month, day, year in DATE.findall(qualifiers):
        yy, mm, dd = map(int, (y or year, m or month, d or day))
        if yy < 100:
            yy += 1900 if yy >= 70 else 2000
        try:
            dates.append(date(yy, mm, dd))
        except ValueError:
            continue
    return max(dates, default=date.min)


def title_qualifiers(game):
    return " ".join(re.findall(r"\(([^()]*)\)", game.findtext("description") or ""))


def release(game):
    qualifiers = title_qualifiers(game)
    region = next((i for i, (_, pattern) in enumerate(REGIONS) if pattern.search(qualifiers)), len(REGIONS))
    revision = REVISION.search(qualifiers)
    parts = re.findall(r"\d+|[a-z]+", revision[1].lower()) if revision else []
    natural = tuple((1, int(p)) if p.isdigit() else (0, p) for p in parts)
    return region, latest_date(qualifiers), natural


def exclusion(game, *, check_display=True):
    driver = game.find("driver")
    if driver is not None and driver.get("status") == "preliminary":
        return "preliminary driver"
    flag = NONRETAIL.search(
        " ".join(
            (title_qualifiers(game), game.findtext("manufacturer") or "", game.findtext("comment") or "")
        )
    )
    if flag:
        return flag[0].lower()
    if check_display and not orientation([screen(v, True) for v in game.findall("video")]):
        return "display needs review"
    return ""


def select(games, preferred=(), *, available=None, check_display=True):
    families = defaultdict(list)
    for name, game in games.items():
        if available is not None and name not in available:
            continue
        if game.get("isbios") == "yes" or game.get("isdevice") == "yes" or game.get("runnable") == "no":
            continue
        family = name
        seen = set()
        while games[family].get("cloneof"):
            seen.add(family)
            family = games[family].get("cloneof")
            if family in seen or family not in games:
                raise ValueError(f"Invalid cloneof chain for {name}: {family}")
        families[family].append(name)

    choices = {}
    excluded = {}
    overrides = set(preferred)
    for family, names in families.items():
        candidates = []
        for name in sorted(names):
            reason = exclusion(games[name], check_display=check_display)
            if reason:
                excluded[name] = reason
            else:
                candidates.append(name)
        forced = overrides.intersection(names)
        if forced:
            if len(forced) != 1 or not forced.issubset(candidates):
                raise ValueError(f"Choose one eligible shortname in family {family}: {sorted(forced)}")
            choices[family] = forced.pop()
        elif candidates:

            def rank(name):
                region, build_date, revision = release(games[name])
                return -region, build_date, revision, name == family

            choices[family] = max(candidates, key=rank)
    unknown = overrides.difference(choices.values())
    if unknown:
        raise ValueError(f"Unknown or ineligible preferred sets: {sorted(unknown)}")
    return families, choices, excluded


def write_dats(dest, header, games, choices):
    dest.mkdir(parents=True, exist_ok=True)
    for layout, folder in FOLDERS.items():
        doc = ET.Element("datafile")
        hdr = deepcopy(header)
        for key in ("name", "description"):
            if hdr.find(key) is None:
                ET.SubElement(hdr, key)
            hdr.find(key).text = folder
        doc.append(hdr)
        for name in sorted(choices.values()):
            game = games[name]
            if orientation([screen(v, True) for v in game.findall("video")]) != layout:
                continue
            # Emulator DATs enumerate the clone's complete ROMs, including shared BIOS ROMs.
            # Keep their names and checksums so Igir can source them from any input archive.
            entry = deepcopy(game)
            for key in ("cloneof", "romof"):
                entry.attrib.pop(key, None)
            for rom in entry.findall("rom"):
                rom.attrib.pop("merge", None)
            doc.append(entry)
        ET.indent(doc)
        ET.ElementTree(doc).write(dest / (folder + ".dat"), encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dat", required=True, type=Path, help="FBNeo arcade emulator XML DAT")
    parser.add_argument("--output", type=Path, help="Write FBNEO.dat and VARCADE.dat here; omit for preview")
    parser.add_argument(
        "--explain", metavar="SHORTNAME", action="append", default=[], help="Show a family's choices"
    )
    parser.add_argument(
        "--prefer-set", metavar="SHORTNAME", action="append", default=[], help="Override one family"
    )
    args = parser.parse_args()
    try:
        root = ET.parse(args.dat).getroot()
        header = root.find("header")
        entries = root.findall("game")
        if header is None or not entries or not any(g.find("video") is not None for g in entries):
            raise ValueError("Expected an FBNeo emulator DAT with game and video records")
        games = {g.attrib["name"]: g for g in entries}
        if len(games) != len(entries):
            raise ValueError("Duplicate DAT shortname")
        families, choices, excluded = select(games, args.prefer_set)
        counts = Counter(
            orientation([screen(v, True) for v in games[n].findall("video")]) for n in choices.values()
        )
        print(
            f"{len(choices)} of {len(families)} families selected: "
            f"{counts['horizontal']} FBNEO, {counts['vertical']} VARCADE"
        )
        for query in args.explain:
            family = next((f for f, names in families.items() if query in names), None)
            if family is None:
                raise ValueError(f"Unknown game shortname: {query}")
            print(f"Family {family}:")
            for n in sorted(families[family]):
                status = "selected" if n == choices.get(family) else excluded.get(n, "alternate")
                print(f"  {n:<15} {status:<20} {games[n].findtext('description')}")
        if args.output:
            if args.dat.resolve() in [(args.output / (f + ".dat")).resolve() for f in FOLDERS.values()]:
                raise ValueError("Choose an output directory separate from the input DAT")
            write_dats(args.output, header, games, choices)
    except (KeyError, OSError, ValueError, ET.ParseError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
