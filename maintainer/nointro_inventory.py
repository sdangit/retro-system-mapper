"""Inventory an extracted DAT-o-MATIC Daily pack without reading any game images."""

import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

DIMENSION = re.compile(r"(?<![0-9a-f])([1-9]\d{1,3})\s*[x×]\s*([1-9]\d{1,3})(?![0-9a-f])", re.I)


MAME_LISTS = {
    "Acorn - Archimedes": ("archimedes", "archimedes_rom", "archimedes_hdd"),
    "Atari - Atari ST": ("st_cart", "st_flop", "st_flop_demos"),
    "IBM - PC and Compatibles (Flux)": ("ibm5150", "ibm5150_cass", "ibm5150_hdd"),
    "Microsoft - MSX": ("msx1_cart",),
    "Microsoft - MSX2": ("msx2_cart",),
    "NEC - PC-98": ("pc98", "pc98_flop_orig", "pc98_hdd"),
    "Sega - SG-1000 - SC-3000": ("sg1000", "sc3000_cart", "sc3000_cass"),
    "Sharp - X68000 (Flux)": ("x68k_flop",),
}


def crosscheck_software(records, list_file):
    software = ET.parse(list_file).getroot().findall("software")
    games_by_hash = defaultdict(set)
    for entry in software:
        for rom in entry.iter("rom"):
            if rom.get("sha1"):
                games_by_hash[rom.get("sha1")].add(entry.get("name"))
    matched_records = 0
    matched_software = set()
    hashes = set()
    for record in records:
        matches = {r.get("sha1") for r in record.iter("rom") if r.get("sha1") in games_by_hash}
        if matches:
            matched_records += 1
            hashes.update(matches)
            for sha1 in matches:
                matched_software.update(games_by_hash[sha1])
    return dict(
        software_entries=len(software),
        matching_dat_records=matched_records,
        matching_software_entries=len(matched_software),
        shared_sha1s=len(hashes),
    )


def inventory(root, mame_hash_dir=None):
    files = sorted(root.rglob("*.dat"))
    if not files:
        raise ValueError("No .dat files found")
    dats = []
    attributes = defaultdict(set)
    for path in files:
        data = path.read_bytes()
        xml = ET.fromstring(data)
        if xml.tag != "datafile" or xml.find("header") is None:
            raise ValueError(f"Unexpected DAT root in {path}")
        header = xml.find("header")
        records = list(xml.findall("game")) + list(xml.findall("machine"))
        if len(records) + 1 != len(xml):
            raise ValueError(f"Unexpected top-level element in {path}")
        categories = Counter()
        dimensions = Counter()
        game_dimensions = Counter()
        files_count = labelled = file_labelled = 0
        for rec in records:
            category = rec.findtext("category") or "(unspecified)"
            categories[category] += 1
            file_has_size = False
            for e in rec.iter():
                attributes[e.tag].update(e.attrib)
                if e.tag in ("rom", "disk"):
                    files_count += 1
                    file_has_size = file_has_size or bool(DIMENSION.search(e.get("name", "")))
            file_labelled += file_has_size
            sizes = {f"{int(w)}x{int(h)}" for w, h in DIMENSION.findall(rec.get("name", ""))}
            if sizes:
                labelled += 1
                dimensions.update(sizes)
                if category == "Games":
                    game_dimensions.update(sizes)
        rel = path.relative_to(root)
        if header.findtext("name") is None or header.findtext("version") is None:
            raise ValueError(f"Missing DAT name or version in {path}")
        dats.append(
            dict(
                path=rel.as_posix(),
                id=header.findtext("id"),
                label=header.findtext("name"),
                version=header.findtext("version"),
                sha256=hashlib.sha256(data).hexdigest(),
                records=len(records),
                file_records=files_count,
                categories=dict(sorted(categories.items())),
                records_with_dimension_text=labelled,
                records_with_dimension_in_file_name=file_labelled,
                dimensions_in_names=dict(sorted(dimensions.items())),
                games_category_dimensions_in_names=dict(sorted(game_dimensions.items())),
            )
        )
        if (
            mame_hash_dir
            and rel.parent.as_posix() == "No-Intro"
            and not header.findtext("version").startswith("#")
        ):
            lists = MAME_LISTS.get(header.findtext("name"), ())
            if lists:
                dats[-1]["mame_software_checks"] = {
                    name: crosscheck_software(records, mame_hash_dir / (name + ".xml")) for name in lists
                }
    return dict(
        pack=root.name,
        source="https://datomatic.no-intro.org/index.php?page=download&op=daily&s=31",
        record_elements_and_attributes={k: sorted(v) for k, v in sorted(attributes.items())},
        dats=dats,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mame-hash-dir", type=Path, help="Optional MAME software-list XML directory")
    options = parser.parse_args()
    options.output.write_text(
        json.dumps(inventory(options.pack, options.mame_hash_dir), indent=2, ensure_ascii=False) + "\n"
    )
