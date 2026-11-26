"""Render the evidence and disposition behind each matrix row."""
from collections import defaultdict
from html import escape

from .catalog import read_json
from .explorer import SYSTEMS, WEB

OUTCOMES = {
    "owned_candidate": "Owned handheld candidate",
    "computer_candidate": "Computer fallback candidate",
    "reserved": "Future device",
    "open": "No destination established",
    "resolve_member_system": "Resolve the underlying system",
}
PROFILES = {"esde-android": "Android", "esde-linux": "Linux desktop", "esde-linuxarm": "Linux AArch64",
            "esde-macos": "macOS", "esde-windows": "Windows"}


def review_page(report):
    devices = {d["id"]: d["name"] for d in read_json("devices.json")}
    sources = report["sources"]
    comparisons = {key: name for key, name, _ in SYSTEMS}
    sections, groups = [], defaultdict(list)
    for r in sorted(report["records"], key=lambda r: comparisons.get(r["entity"], r["name"]).casefold()):
        key = escape(r["entity"])
        name = escape(comparisons.get(r["entity"], r["name"]))
        groups[r["kind"]].append(f'<a href="#{key}">{name}</a>')
        proposals = []
        for p in r["proposals"]:
            target = escape(devices[p["device"]])
            state = escape(p["proposed_state"].capitalize())
            proposals.append(f'<li><strong>{target}</strong> · {state}<p>{escape(p["rationale"])}</p></li>')
        evidence = []
        for ref in r["evidence"]:
            source = sources[ref.split("#")[0]]
            label = escape(ref)
            if source.get("url", "") and source["url"].startswith(("http://", "https://")):
                label = f'<a href="{escape(source["url"])}">{label}</a>'
            evidence.append(label)
        profiles = []
        for profile, folders in sorted(r["esde_profiles"].items()):
            rows = []
            for folder, info in folders.items():
                labels = list(map(escape, info["listed"]))
                labels.extend(escape(label) + " (placeholder)" for label in info["placeholders"])
                rows.append(f'<li>{escape(folder)} · {", ".join(labels) or "No commands"}</li>')
            profiles.append(f'<details><summary>{PROFILES[profile]}</summary><ul>{"".join(rows)}</ul></details>')
        section = [f'<section class="review-detail" id="{key}"><h2>{name}</h2>',
                   f'<p>{OUTCOMES[r["outcome"]]}</p><p>{escape(r["assessment"])}</p>']
        if proposals:
            section.append('<h3>Proposed destinations</h3><ul>' + "".join(proposals) + '</ul>')
        if key in comparisons:
            section.append(f'<p><a href="display.html?system={key}#system-{key}">Compare displays</a></p>')
        if profiles:
            section.append('<h3>Upstream ES-DE launchers</h3>' + "".join(profiles))
        section.append('<p>Evidence · ' + " · ".join(evidence) + '</p></section>')
        sections.append("".join(section))
    index = []
    open_entries = sorted((r for r in report["records"] if r["outcome"] == "open"),
                          key=lambda r: r["name"].casefold())
    if open_entries:
        links = [f'<a href="#{escape(r["entity"])}">{escape(r["name"])}</a>' for r in open_entries]
        index.append(f'<details><summary>Awaiting a destination ({len(links)})</summary>'
                     f'<p>{" · ".join(links)}</p></details>')
    for kind, links in sorted(groups.items()):
        index.append(f'<details><summary>{escape(kind.replace("_", " ").title())} ({len(links)})</summary>'
                     f'<p>{" · ".join(links)}</p></details>')
    return ((WEB / "review.html").read_text(encoding="utf-8")
            .replace("/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8"))
            .replace("<!-- INDEX -->", "".join(index)).replace("<!-- REVIEWS -->", "".join(sections))
            .replace("<!-- TOTAL -->", str(len(sections))))


def discovery_page(audit):
    devices = {d["id"]: d["name"] for d in read_json("devices.json")}
    entities = {e["id"]: e["name"] for e in read_json("catalog.json")}
    groups = defaultdict(list)
    for record in sorted(audit["records"], key=lambda r: r["name"].casefold()):
        assessment, identity = record["assessment"], record["identity"]
        name = escape(record["name"])
        links = [f'<a href="review.html#{escape(k)}">{escape(entities[k])}</a>'
                 for k in identity["canonical_ids"]]
        if identity["status"] == "canonical":
            content = "Catalog assessment · " + ", ".join(links)
        else:
            targets = [escape(devices[k]) for k in assessment.get("test_destinations", [])]
            content = ("First test · " + ", ".join(targets) + ". ") if targets else ""
            content += escape(assessment["next_check"])
            if identity.get("note"):
                content += " " + escape(identity["note"])
            if links:
                content += " Related · " + ", ".join(links)
        example = assessment.get("mame_example")
        if example:
            machine = audit["mame_evidence"]["machines"][example]
            content += (f' MAME driver · {escape(machine["description"])} '
                        f'({escape(example)}, {escape(machine["driver_status"])}).')
        groups[record["category"]].append(f'<li><strong>{name}</strong><p>{content}</p></li>')
    sections = []
    for category, items in sorted(groups.items()):
        sections.append(f'<details><summary>{escape(category.capitalize())} ({len(items)})</summary>'
                        f'<ul>{"".join(items)}</ul></details>')
    return ((WEB / "discovery.html").read_text(encoding="utf-8")
            .replace("/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8"))
            .replace("<!-- RECORDS -->", "".join(sections))
            .replace("<!-- TOTAL -->", str(len(audit["records"]))))
