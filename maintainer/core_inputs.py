"""Rebuild the offline Libretro input research index from pinned upstream archives."""

import argparse
import json
import re
import tarfile
from collections import defaultdict
from pathlib import Path

from tools._shared.catalog import CACHE, DATA, es_records, read_json, verified

INFO_REV = "eac3a2784d428444aa2bd472039b5c5540141af1"
DOCS_REV = "54c0f6dd30f01b01af6323b8ea089230bcea6895"

# Core-info IDs whose Libretro Docs page uses a different name.
DOC_PAGES = {
    "doukutsu_rs": "doukutsu-rs",
    "nestopia": "nestopia_ue",
    "nside_sfc_balanced": "nside_balanced",
    "81": "eightyone",
    "cap32": "caprice32",
    "desmume2015": "desmume_2015",
    "ep128emu_core": "ep128emu",
    "lowresnx": "lowres_nx",
    "mame2003": "mame_2003",
    "mame2010": "mame_2010",
    "mednafen_gba": "beetle_gba",
    "mednafen_lynx": "beetle_lynx",
    "mednafen_ngp": "beetle_neopop",
    "mednafen_pce_fast": "beetle_pce_fast",
    "mednafen_pcfx": "beetle_pc_fx",
    "mednafen_psx": "beetle_psx",
    "mednafen_psx_hw": "beetle_psx_hw",
    "mednafen_saturn": "beetle_saturn",
    "mednafen_supergrafx": "beetle_sgx",
    "mednafen_vb": "beetle_vb",
    "mednafen_wswan": "beetle_cygne",
    "melondsds": "melonds_ds",
    "np2kai": "neko_project_ii_kai",
    "pcsx2": "lrps2",
    "pokket": "pokketstation",
    "tgbdual": "tgb_dual",
    "vbam": "vba_m",
    "virtualjaguar": "virtual_jaguar",
    "wasm4": "wasm-4",
    **{f"snes9x{v}": f"snes9x_{v}" for v in ("2002", "2005", "2005_plus", "2010")},
}


def archive_files(path, revision, suffix):
    with tarfile.open(path) as tar:
        for entry in tar:
            root, _, name = entry.name.partition("/")
            short_hash = root.rsplit("-", 1)[-1]
            if len(short_hash) < 7 or not revision.startswith(short_hash):
                raise ValueError(f"Expected GitHub archive at {revision}")
            if entry.isfile() and name.endswith(suffix):
                yield name, tar.extractfile(entry).read().decode("utf-8-sig")


def binding_tables(markdown):
    """Keep documented input pairs and their table context. Ports and peripherals can differ."""
    heading = ""
    header = None
    tables = []
    for line in markdown.splitlines():
        if line.startswith("#"):
            heading = line.lstrip("# ").strip()
        if not line.startswith("|"):
            header = None
            continue
        cells = [s.strip() for s in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            table = None
            continue
        if len(cells) != len(header) or all(re.fullmatch(r"[: -]+", s) for s in cells):
            continue
        if (
            table is None
            and not any("retropad" in s.lower() for s in header)
            and not any("/image/retropad/" in s for s in cells)
        ):
            continue
        if table is None:
            table = dict(section=heading, columns=header, rows=[])
            tables.append(table)
        cells = [re.sub(r"!\[[^\]]*\]\(\.\./image/retropad/retro_([^)]*)\.png\)", r"\1", s) for s in cells]
        cells = [re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s) for s in cells]
        table["rows"].append(cells)
    return tables


def launcher_cores():
    found = defaultdict(lambda: defaultdict(set))
    aliases = read_json("aliases.json")["esde"]
    for source in read_json("sources.lock.json"):
        if not source["id"].startswith("esde-"):
            continue
        for r in es_records(verified(source, CACHE), source["id"], aliases):
            for option in r["launchers"]:
                if option["placeholder"]:
                    continue
                for core in re.findall(
                    r"[/\\]([\w-]+)_libretro(?:_android)?\.(?:so|dll|dylib)", option["command"] or ""
                ):
                    for system in r["candidates"]:
                        found[core][system].add(r["key"])
    return found


def build(info_archive, docs_archive):
    documents = {
        Path(path).stem: text
        for path, text in archive_files(docs_archive, DOCS_REV, ".md")
        if Path(path).parent.as_posix() == "docs/library"
    }
    databases = read_json("libretro-databases.json")
    review = read_json("libretro-system-review.json")
    catalog = {row["id"] for row in read_json("catalog.json")}
    database_names = set()
    info_links = defaultdict(set)
    for page, markdown in documents.items():
        for stem in re.findall(r"/([\w-]+)_libretro\.info\)", markdown):
            info_links[stem].add(page)
    launchers = launcher_cores()
    cores = {}
    for name, text in archive_files(info_archive, INFO_REV, "_libretro.info"):
        key = name.removesuffix("_libretro.info")
        if key == "00_example":
            continue
        info = dict(re.findall(r'^([\w]+)\s*=\s*"([^"\n]*)"', text, re.M))
        dbs = [s for s in info.get("database", "").split("|") if s and s != "null"]
        database_names.update(dbs)
        targets = defaultdict(dict)
        for db in dbs:
            for system in databases.get(db, []):
                targets[system].setdefault("databases", []).append(db)
        for system, folders in launchers[key].items():
            targets[system]["esde_folders"] = sorted(folders)
        decision = review["core_targets"].get(key, {})
        scope = review["core_scopes"].get(key)
        declared = [] if scope else review["platform_names"].get(info.get("systemname"), [])
        for system in declared:
            targets[system]["platform_name"] = info["systemname"]
        for system in decision.get("systems", []):
            targets[system]["core_source"] = decision.get("source") or (
                f"https://github.com/libretro/libretro-core-info/blob/{INFO_REV}/{name}"
            )
        if targets.keys() - catalog:
            raise ValueError(f"Unknown systems for {key}: {targets.keys() - catalog}")
        entry = dict(
            name=info.get("corename") or info.get("display_name") or key,
            databases=dbs,
            systems=dict(sorted(targets.items())),
        )
        entry["platform"] = info.get("systemname") or info.get("display_name")
        if scope:
            entry["scope"] = scope
        elif not (declared or decision.get("systems")):
            raise ValueError(f"Review the platform or collection for {key}")
        if decision.get("note"):
            entry["platform_note"] = decision["note"]
        page = "vice" if key.startswith("vice_") else DOC_PAGES.get(key, key)
        if page not in documents and len(info_links[key]) == 1:
            page = next(iter(info_links[key]))
        if page in documents:
            entry.update(doc=page, tables=binding_tables(documents[page]))
        cores[key] = entry
    for key, guide in review["guide_cores"].items():
        if key in cores:
            raise ValueError(f"{key} now has core-info metadata; reconcile its guide-only review")
        url = f"https://github.com/libretro/docs/blob/{DOCS_REV}/docs/library/{key}.md"
        targets = {system: {"core_source": url} for system in guide["systems"]}
        if targets.keys() - catalog or not (targets or key in review["core_scopes"]):
            raise ValueError(f"Invalid platform review for {key}")
        cores[key] = dict(
            name=guide["name"],
            platform=guide["platform"],
            source=url,
            doc=key,
            databases=[],
            systems=targets,
            tables=binding_tables(documents[key]),
        )
        if key in review["core_scopes"]:
            cores[key]["scope"] = review["core_scopes"][key]
    reviewed_pages = {core["doc"] for core in cores.values() if "doc" in core} | review["other_guides"].keys()
    if reviewed_pages != documents.keys():
        raise ValueError(f"Reconcile the core guides: {sorted(reviewed_pages ^ documents.keys())}")
    stale = (review["core_targets"].keys() | review["core_scopes"].keys()) - cores.keys()
    unresolved = database_names - databases.keys() - review["database_scopes"].keys()
    if stale or unresolved:
        raise ValueError(
            f"Stale core reviews: {sorted(stale)}. Unreviewed database labels: {sorted(unresolved)}"
        )
    return dict(
        info_revision=INFO_REV,
        docs_revision=DOCS_REV,
        guide_count=len(documents),
        other_guides=review["other_guides"],
        database_scopes=review["database_scopes"],
        cores=dict(sorted(cores.items())),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("info_archive", type=Path)
    parser.add_argument("docs_archive", type=Path)
    args = parser.parse_args()
    output = build(args.info_archive, args.docs_archive)
    (DATA / "imports/libretro-cores.json").write_text(
        json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
