"""Count TOSEC source labels, sets, and display clues from a complete official DAT pack."""

import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

VIDEO = re.compile(r"\((CGA|EGA|HGC|MCGA|MDA|NTSC|NTSC-PAL|PAL|PAL-60|PAL-NTSC|SVGA|VGA|XGA)\)", re.I)
DIMENSIONS = re.compile(r"(?<![\w])\d{2,4}\s*[x×]\s*\d{2,4}(?![\w])", re.I)


def inventory(path):
    platforms = defaultdict(Counter)
    branches = defaultdict(Counter)
    tags = defaultdict(set)
    flags = Counter()
    free_text = Counter()
    samples = []
    with ZipFile(path) as archive:
        for member in sorted(archive.namelist()):
            if not member.lower().endswith(".dat"):
                continue
            source = PurePosixPath(member)
            branch = source.parts[0]
            parts = source.name.rsplit(" (TOSEC", 1)[0].split(" - ")
            game_dat = branch != "TOSEC-PIX" and "Games" in parts[1:]
            with archive.open(member) as stream:
                root = ET.parse(stream).getroot()
            if root.tag != "datafile":
                raise ValueError(f"Unexpected root in {member}: {root.tag}")
            row = Counter(dats=1)
            for element in root.iter():
                tags[element.tag].update(element.attrib)
            for item in root:
                if item.tag == "header":
                    continue
                if item.tag not in {"game", "machine"}:
                    raise ValueError(f"Unexpected set type in {member}: {item.tag}")
                row["sets"] += 1
                row["files"] += len(item.findall("rom"))
                if game_dat:
                    row["game_category_sets"] += 1
                name = item.get("name", "")
                for field, values in (
                    ("description", item.findall("description")),
                    ("comment", item.findall("comment")),
                ):
                    for value in values:
                        if value.text and value.text != name and DIMENSIONS.search(value.text):
                            free_text[field + "_with_additional_dimension_text"] += 1
                if any(DIMENSIONS.search(f.get("name", "")) for f in item.findall("rom")):
                    free_text["sets_with_dimension_text_in_file_names"] += 1
                    if game_dat:
                        free_text["game_category_sets_with_dimension_text_in_file_names"] += 1
                video = {v.upper() for v in VIDEO.findall(name)}
                if video:
                    row["video_flag_sets"] += 1
                    flags.update(video)
                if DIMENSIONS.search(name):
                    row["dimension_text_sets"] += 1
                    if game_dat:
                        row["game_category_dimension_text_sets"] += 1
                        samples.append([member, name])
            branches[branch].update(row)
            platforms[(parts[0], branch)].update(row)
    return dict(
        archive=path.name,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        branches=dict(sorted(branches.items())),
        xml_elements_and_attributes={k: sorted(v) for k, v in sorted(tags.items())},
        parenthesized_video_flags=dict(flags.most_common()),
        text_scan=dict(sorted(free_text.items())),
        columns=[
            "source_label",
            "branch",
            "dats",
            "sets",
            "files",
            "game_category_sets",
            "video_flag_sets",
            "dimension_text_sets",
            "game_category_dimension_text_sets",
        ],
        rows=[
            [
                label,
                branch,
                *(
                    row[key]
                    for key in (
                        "dats",
                        "sets",
                        "files",
                        "game_category_sets",
                        "video_flag_sets",
                        "dimension_text_sets",
                        "game_category_dimension_text_sets",
                    )
                ),
            ]
            for (label, branch), row in sorted(platforms.items())
        ],
    ), samples


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--dimension-examples", type=Path, help="Save exact source names for manual review.")
    args = parser.parse_args()
    result, matches = inventory(args.archive)
    # One row per line keeps the full source inventory readable in a text diff.
    rows = result.pop("rows")
    body = json.dumps(result, indent=2, ensure_ascii=False)[:-2]
    args.output.write_text(
        body
        + ',\n  "rows": [\n'
        + ",\n".join("    " + json.dumps(row, ensure_ascii=False) for row in rows)
        + "\n  ]\n}\n"
    )
    if args.dimension_examples:
        args.dimension_examples.write_text(json.dumps(matches, ensure_ascii=False, indent=2) + "\n")
