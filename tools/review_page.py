"""Render the evidence and disposition behind each matrix row."""
from collections import defaultdict
from html import escape

from .catalog import read_json
from .handheld_evidence import LEVEL_LABELS, RESULT_LABELS
from .explorer import WEB, display_name
from .mapping import REFERENCE_KINDS
from .theme import page_template

OUTCOMES = {
    "owned_candidate": "Owned handheld placement",
    "computer_candidate": "Computer fallback candidate",
    "reserved": "Future device",
    "open": "No destination established",
    "resolve_member_system": "Resolve the underlying system",
}
PROFILES = {"esde-android": "Android", "esde-linux": "Linux desktop", "esde-linuxarm": "Linux AArch64",
            "esde-haiku":"Haiku", "esde-unix":"FreeBSD", "esde-macos": "macOS", "esde-windows": "Windows"}


def finding_label(finding):
    if finding["level"] == "observed_run":
        return RESULT_LABELS[finding["result"]]
    return LEVEL_LABELS[finding["level"]]


def handheld_section(research, sources):
    content = ["<h3>Handheld evidence</h3>", f'<p>{escape(research["summary"])}</p>']
    by_ownership = defaultdict(list)
    for finding in research["findings"]:
        tag = finding_label(finding)
        citations = []
        for key in [finding["source"], *finding["additional_sources"]]:
            source = sources[key]
            citations.append(f'<a href="{escape(source["url"])}">{escape(source["title"])}</a>')
        group = "Owned models" if finding["owned_devices"] else "Other handhelds"
        metadata = [str(finding[k]) for k in ("os", "emulator", "build", "game") if finding.get(k)]
        context = " · " + escape(" · ".join(metadata)) if metadata else ""
        by_ownership[group].append(
            f'<li><strong>{escape(finding["model_label"])}</strong> · {tag}{context}'
            f'<p>{escape(finding["note"])} {" · ".join(citations)}</p></li>')
    for group in ("Owned models", "Other handhelds"):
        if group in by_ownership:
            content.append(f'<details><summary>{group} ({len(by_ownership[group])})</summary>'
                           f'<ul>{"".join(by_ownership[group])}</ul></details>')
    if research["background_sources"]:
        links = [f'<a href="{escape(sources[key]["url"])}">{escape(sources[key]["title"])}</a>'
                 for key in research["background_sources"]]
        content.append('<p>Background sources · ' + " · ".join(links) + '</p>')
    if not research["findings"]:
        terms = "".join(f"<li>{escape(q)}</li>" for q in research["queries"])
        content.append(f"<details><summary>Searches checked</summary><ul>{terms}</ul></details>")
    return "".join(content)


def review_page(report):
    devices = {d["id"]: d["name"] for d in read_json("devices.json")}
    history = read_json("system-history.json")
    sources = report["sources"]
    sections, groups = [], defaultdict(list)
    model_index = defaultdict(lambda: defaultdict(set))
    without_tests = []
    for r in sorted(report["records"], key=lambda r: display_name(r["entity"], r["name"]).casefold()):
        key = escape(r["entity"])
        name = escape(display_name(r["entity"], r["name"]))
        groups[r["kind"]].append(f'<a href="#{key}">{name}</a>')
        proposals = []
        for p in r["proposals"]:
            target = escape(devices[p["device"]])
            labels = {"secondary": "Overlap", "unranked": "Candidate", "equivalent": "Equal fit", "test_lead": "To test",
                      "first_try": "Try first", "trial_option": "Alternate trial"}
            state = labels.get(p["proposed_state"], p["proposed_state"].capitalize())
            reason = p.get("review_reason", p["rationale"])
            if p.get("reviewed_state") == "test_lead" and p["rationale"] != reason:
                reason += " " + p["rationale"]
            if p.get("trial_blocker"):
                reason += " " + p["trial_blocker"]
            citations = []
            for ref in p.get("review_sources", []):
                source = report["handheld_sources"][ref]
                citations.append(f'<a href="{escape(source["url"])}">{escape(source["title"])}</a>')
            proposals.append(f'<li><strong>{target}</strong> · {state}<p>{escape(reason)} {" · ".join(citations)}</p></li>')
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
                   f'<p>{OUTCOMES[r["outcome"]]}</p>']
        dates = history["systems"].get(key, {})
        details = []
        for field, label in (("year", "Source-listed release"), ("generation", "Generation")):
            if field in dates:
                url = history["sources"][dates[field + "_source"].split("#")[0]]
                family = " · " + dates["generation_family"] if field == "generation" else ""
                details.append(f'<a href="{escape(url)}">{label} {dates[field]}{escape(family)}</a>')
        if details:
            section.append("<p>" + " · ".join(details) + "</p>")
        if dates.get("generation_note"):
            section.append(f'<p>{escape(dates["generation_note"])}</p>')
        default = r.get("default_destination", {})
        if default.get("first"):
            name_first = escape(devices[default["first"]])
            section.append(f'<p><strong>Reviewed gameplay placement · {name_first}</strong><br/>{escape(default["reason"])}</p>')
        comparisons = default.get("display_comparison", [])
        if comparisons:
            fits = []
            for mode in comparisons:
                cells = ", ".join(f'{escape(devices[d])} {aspect:g}%' + (f' / {whole:g}%' if whole is not None else " frame fit")
                                  for d, (aspect, whole) in mode["coverage"].items())
                fits.append(f'<li>{escape(mode["mode"])} · {cells}</li>')
            section.append('<details><summary>Picture fit used for placement</summary>'
                           '<p>Each pair shows the percentage of the panel used by the active picture '
                           'with proportional scaling and with whole pixels or whole scanlines.</p><ul>'
                           + "".join(fits) + '</ul></details>')
        if proposals:
            section.append('<h3>Destination review</h3><ul>' + "".join(proposals) + '</ul>')
        if "handheld_research" in r:
            research = r["handheld_research"]
            section.append(handheld_section(research, report["handheld_sources"]))
            if not any(f["level"] == "observed_run" for f in research["findings"]):
                without_tests.append(f'<a href="#{key}">{name}</a>')
            for finding in research["findings"]:
                label = finding_label(finding)
                model_index[finding["model_label"]][label].add((name, key))
        if r["kind"] == "arcade_layout" or key in {"set.mame", "set.fbneo", "collection.arcade"}:
            section.append('<p><a href="arcade.html">Look up arcade sets and cabinet displays</a></p>')
        if r["kind"] not in REFERENCE_KINDS:
            section.append(f'<p><a href="display.html?system={key}#system-{key}">Compare displays</a></p>')
        section.append(f'<details><summary>Initial assessment</summary><p>{escape(r["assessment"])}</p></details>')
        if profiles:
            section.append('<h3>Upstream ES-DE launchers</h3>' + "".join(profiles))
        section.append('<p>Evidence · ' + " · ".join(evidence) + '</p></section>')
        sections.append("".join(section))
    index = []
    if model_index:
        models = []
        for model, evidence in sorted(model_index.items(), key=lambda pair: pair[0].casefold()):
            items = []
            for label, entries in evidence.items():
                links = [f'<a href="#{key}">{name}</a>' for name, key in sorted(entries)]
                items.append(f'<p><strong>{label}</strong> · {" · ".join(links)}</p>')
            models.append(f'<details><summary>{escape(model)}</summary>{"".join(items)}</details>')
        index.append('<details class="model-index"><summary>Browse evidence by handheld model</summary>' +
                     "".join(models) + '</details>')
    if without_tests:
        index.append(f'<details><summary>No handheld test located ({len(without_tests)})</summary>'
                     f'<p>{" · ".join(without_tests)}</p></details>')
    open_entries = sorted((r for r in report["records"] if r["outcome"] == "open"),
                          key=lambda r: r["name"].casefold())
    if open_entries:
        links = [f'<a href="#{escape(r["entity"])}">{escape(r["name"])}</a>' for r in open_entries]
        index.append(f'<details><summary>Awaiting a destination ({len(links)})</summary>'
                     f'<p>{" · ".join(links)}</p></details>')
    for kind, links in sorted(groups.items()):
        index.append(f'<details><summary>{escape(kind.replace("_", " ").title())} ({len(links)})</summary>'
                     f'<p>{" · ".join(links)}</p></details>')
    return (page_template("review.html")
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
    return (page_template("discovery.html")
            .replace("/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8"))
            .replace("<!-- RECORDS -->", "".join(sections))
            .replace("<!-- TOTAL -->", str(len(audit["records"]))))
