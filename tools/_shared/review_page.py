"""Render the evidence and disposition behind each matrix row."""

from collections import defaultdict
from html import escape

from tools.explorer import WEB
from tools.mapping import REFERENCE_KINDS

from .catalog import read_json
from .controllers import LABELS, layout_profiles
from .handheld_evidence import LEVEL_LABELS, RESULT_LABELS
from .theme import page_template

OUTCOMES = {
    "owned_candidate": "Owned handheld placement",
    "computer_candidate": "Computer fallback candidate",
    "reserved": "Future device",
    "open": "No destination established",
    "resolve_member_system": "Resolve the underlying system",
}
PROFILES = {
    "esde-android": "Android",
    "esde-linux": "Linux desktop",
    "esde-linuxarm": "Linux AArch64",
    "esde-haiku": "Haiku",
    "esde-unix": "FreeBSD",
    "esde-macos": "macOS",
    "esde-windows": "Windows",
}


def finding_label(finding):
    if finding["level"] == "observed_run":
        return RESULT_LABELS[finding["result"]]
    return LEVEL_LABELS[finding["level"]]


def handheld_section(research, sources):
    content = ["<h3>Handheld evidence</h3>", f"<p>{escape(research['summary'])}</p>"]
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
            f"<li><strong>{escape(finding['model_label'])}</strong> · {tag}{context}"
            f"<p>{escape(finding['note'])} {' · '.join(citations)}</p></li>"
        )
    for group in ("Owned models", "Other handhelds"):
        if group in by_ownership:
            content.append(
                f"<details><summary>{group} ({len(by_ownership[group])})</summary>"
                f"<ul>{''.join(by_ownership[group])}</ul></details>"
            )
    if research["background_sources"]:
        links = [
            f'<a href="{escape(sources[key]["url"])}">{escape(sources[key]["title"])}</a>'
            for key in research["background_sources"]
        ]
        content.append("<p>Background sources · " + " · ".join(links) + "</p>")
    if not research["findings"]:
        terms = "".join(f"<li>{escape(q)}</li>" for q in research["queries"])
        content.append(f"<details><summary>Searches checked</summary><ul>{terms}</ul></details>")
    return "".join(content)


def input_tables(tables):
    parts = []
    for table in tables:
        headers = "".join(f'<th scope="col">{escape(c)}</th>' for c in table["columns"])
        rows = []
        for row in table["rows"]:
            cells = "".join(f"<td>{escape(c)}</td>" for c in row)
            rows.append(f"<tr>{cells}</tr>")
        parts.append(
            f"<table><caption>{escape(table['section'])}</caption><thead><tr>{headers}</tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>"
        )
    return "<details><summary>Documented input tables</summary>" + "".join(parts) + "</details>"


def core_reference(core_id, entry, library):
    return entry.get("source") or (
        f"https://github.com/libretro/libretro-core-info/blob/{library['info_revision']}/{core_id}_libretro.info"
    )


def input_section(system, records, candidates, library):
    items = []
    for record in records:
        parts = [f"<strong>{escape(record['core'])}</strong> · {escape(record['note'])}"]
        for route in record["routes"]:
            needs = ", ".join(f"{count} × {LABELS[key]}" for key, count in route["needs"].items())
            label = "Title-specific" if route.get("scope") == "per_title" else "Controls"
            parts.append(
                f"<p>{label} · {escape(route['name'])} ({escape(needs)}). {escape(route.get('limit', ''))}</p>"
            )
        for v in record.get("variants", []):
            parts.append(
                f"<p>Optional controller · {escape(v['name'])}. {escape(v['note'])} "
                f'<a href="{escape(v["source"])}">Controller bindings</a></p>'
            )
        if record.get("gaps"):
            parts.append(f"<p>{escape(record['gaps'])}</p>")
        parts.append(f'<a href="{escape(record["source"])}">Core input evidence</a>')
        for i, url in enumerate(record.get("sources", []), 1):
            parts.append(f' · <a href="{escape(url)}">Binding reference {i}</a>')
        items.append("<li>" + "".join(parts) + "</li>")
    content = "<h3>Core input bindings</h3>"
    if items:
        content += "<ul>" + "".join(items) + "</ul>"
    elif candidates:
        content += "<p>The core index lists a candidate. Its system-specific bindings are unverified.</p>"
    else:
        content += "<p>The catalog has no Libretro core indexed for this system.</p>"
    if candidates:
        links = []
        for key, entry in sorted(candidates):
            url = core_reference(key, entry, library)
            item = f'<a href="{escape(url)}">{escape(entry["name"])} ({escape(key)})</a>'
            link = entry["systems"][system]
            if link.get("core_source"):
                item += f' · <a href="{escape(link["core_source"])}">Platform evidence</a>'
            if link.get("platform_name"):
                item += " · Declared platform: " + escape(link["platform_name"])
            if link.get("databases"):
                item += " · Database: " + escape(", ".join(link["databases"]))
            if link.get("esde_folders"):
                item += " · ES-DE: " + escape(", ".join(link["esde_folders"]))
            if "doc" in entry and not entry.get("source"):
                doc = f"https://github.com/libretro/docs/blob/{library['docs_revision']}/docs/library/{entry['doc']}.md"
                item += f' · <a href="{escape(doc)}">Core guide</a>'
            if entry.get("tables"):
                item += input_tables(entry["tables"])
            links.append("<li>" + item + "</li>")
        content += (
            f"<details><summary>Indexed core candidates ({len(links)})</summary>"
            "<p>Each link identifies the source of the association.</p>"
            "<ul>" + "".join(links) + "</ul></details>"
        )
    return content


def review_page(report):
    devices = {d["id"]: d["name"] for d in read_json("devices.json")}
    history = read_json("system-history.json")
    layouts = layout_profiles()
    library = read_json("imports/libretro-cores.json")
    candidates = defaultdict(list)
    for core_id, entry in library["cores"].items():
        for system in entry["systems"]:
            candidates[system].append((core_id, entry))
    sources = report["sources"]
    sections, groups = [], defaultdict(list)
    model_index = defaultdict(lambda: defaultdict(set))
    without_tests = []
    for r in sorted(report["records"], key=lambda r: r["name"].casefold()):
        key = escape(r["entity"])
        name = escape(r["name"])
        groups[r["kind"]].append(f'<a href="#{key}">{name}</a>')
        proposals = []
        for p in r["proposals"]:
            target = escape(devices[p["device"]])
            labels = {
                "secondary": "Overlap",
                "unranked": "Candidate",
                "equivalent": "Equal fit",
                "test_lead": "To test",
                "first_try": "Try first",
                "trial_option": "Alternate trial",
            }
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
            proposals.append(
                f"<li><strong>{target}</strong> · {state}<p>{escape(reason)} {' · '.join(citations)}</p></li>"
            )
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
                rows.append(f"<li>{escape(folder)} · {', '.join(labels) or 'No commands'}</li>")
            profiles.append(
                f"<details><summary>{PROFILES[profile]}</summary><ul>{''.join(rows)}</ul></details>"
            )
        section = [
            f'<section class="review-detail" id="{key}"><h2>{name}</h2>',
            f"<p>{OUTCOMES[r['outcome']]}</p>",
        ]
        if r["kind"] not in REFERENCE_KINDS:
            layout = layouts[key]
            description = layout.get("per_title") or layout.get("note", "")
            section.append(
                f"<h3>Controller layout</h3><p>{escape(layout['name'])}. {escape(description)} "
                f'<a href="{escape(layout["source"])}">Layout source</a></p>'
            )
            if layout.get("needs", {}).get("analog_triggers"):
                section.append(
                    "<p>Analog triggers are preferred. Digital triggers can provide released and fully pressed "
                    "inputs. Games that need partial presses may require extra bindings.</p>"
                )
            if note := layout.get("game_note"):
                section.append(f"<p><strong>Game notes</strong> · {escape(note)}</p>")
            section.append(input_section(key, layout["core_inputs"], candidates[key], library))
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
            section.append(f"<p>{escape(dates['generation_note'])}</p>")
        default = r.get("default_destination", {})
        if default.get("first"):
            name_first = escape(devices[default["first"]])
            section.append(
                f"<p><strong>Reviewed gameplay placement · {name_first}</strong><br/>{escape(default['reason'])}</p>"
            )
        comparisons = default.get("display_comparison", [])
        if comparisons:
            fits = []
            for mode in comparisons:
                cells = ", ".join(
                    f"{escape(devices[d])} {aspect:g}%"
                    + (f" / {whole:g}%" if whole is not None else " frame fit")
                    for d, (aspect, whole) in mode["coverage"].items()
                )
                fits.append(f"<li>{escape(mode['mode'])} · {cells}</li>")
            section.append(
                "<details><summary>Picture fit used for placement</summary>"
                "<p>Each pair shows the percentage of the panel used by the active picture "
                "with proportional scaling and with whole pixels or whole scanlines.</p><ul>"
                + "".join(fits)
                + "</ul></details>"
            )
        if proposals:
            section.append("<h3>Destination review</h3><ul>" + "".join(proposals) + "</ul>")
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
        section.append(
            f"<details><summary>Initial assessment</summary><p>{escape(r['assessment'])}</p></details>"
        )
        if profiles:
            section.append("<h3>Upstream ES-DE launchers</h3>" + "".join(profiles))
        section.append("<p>Evidence · " + " · ".join(evidence) + "</p></section>")
        sections.append("".join(section))
    index = []
    names = {r["entity"]: r["name"] for r in report["records"]}
    core_rows = []
    for core_id, core in library["cores"].items():
        url = core_reference(core_id, core, library)
        systems = []
        for key, evidence in core["systems"].items():
            if key not in names:
                continue
            label = f'<a href="#{escape(key)}">{escape(names[key])}</a>'
            if not ("core_source" in evidence or "platform_name" in evidence):
                label += " (database)" if "databases" in evidence else " (launcher)"
            systems.append(label)
        note = " ".join(filter(None, [core.get("scope", {}).get("note"), core.get("platform_note")]))
        core_rows.append(
            f'<li><a href="{escape(url)}">{escape(core_id)}</a> · {escape(core["platform"])}'
            + (" · " + ", ".join(systems) if systems else "")
            + (" · " + escape(note) if note else "")
            + "</li>"
        )
    index.append(
        f'<details id="libretro"><summary>Browse by Libretro core ({len(core_rows)})</summary>'
        "<p>System links include declared targets, database associations and ES-DE launcher candidates. "
        "Each system assessment shows its evidence.</p>"
        '<p><a href="discovery.html#mame-machines">Browse MAME machine families</a></p>'
        "<ul>" + "".join(core_rows) + "</ul></details>"
    )
    if model_index:
        models = []
        for model, evidence in sorted(model_index.items(), key=lambda pair: pair[0].casefold()):
            items = []
            for label, entries in evidence.items():
                links = [f'<a href="#{key}">{name}</a>' for name, key in sorted(entries)]
                items.append(f"<p><strong>{label}</strong> · {' · '.join(links)}</p>")
            models.append(f"<details><summary>{escape(model)}</summary>{''.join(items)}</details>")
        index.append(
            '<details class="model-index"><summary>Browse evidence by handheld model</summary>'
            + "".join(models)
            + "</details>"
        )
    if without_tests:
        index.append(
            f"<details><summary>No handheld test located ({len(without_tests)})</summary>"
            f"<p>{' · '.join(without_tests)}</p></details>"
        )
    open_entries = sorted(
        (r for r in report["records"] if r["outcome"] == "open"), key=lambda r: r["name"].casefold()
    )
    if open_entries:
        links = [f'<a href="#{escape(r["entity"])}">{escape(r["name"])}</a>' for r in open_entries]
        index.append(
            f"<details><summary>Awaiting a destination ({len(links)})</summary>"
            f"<p>{' · '.join(links)}</p></details>"
        )
    for kind, links in sorted(groups.items()):
        index.append(
            f"<details><summary>{escape(kind.replace('_', ' ').title())} ({len(links)})</summary>"
            f"<p>{' · '.join(links)}</p></details>"
        )
    return (
        page_template("review.html")
        .replace("/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8"))
        .replace("<!-- INDEX -->", "".join(index))
        .replace("<!-- REVIEWS -->", "".join(sections))
        .replace("<!-- TOTAL -->", str(len(sections)))
    )


def discovery_page(audit):
    devices = {d["id"]: d["name"] for d in read_json("devices.json")}
    entities = {e["id"]: e["name"] for e in read_json("catalog.json")}
    groups = defaultdict(list)
    for record in sorted(audit["records"], key=lambda r: r["name"].casefold()):
        assessment, identity = record["assessment"], record["identity"]
        name = escape(record["name"])
        links = [
            f'<a href="review.html#{escape(k)}">{escape(entities[k])}</a>' for k in identity["canonical_ids"]
        ]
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
            content += (
                f" MAME driver · {escape(machine['description'])} "
                f"({escape(example)}, {escape(machine['driver_status'])})."
            )
        groups[record["category"]].append(f"<li><strong>{name}</strong><p>{content}</p></li>")
    sections = []
    for category, items in sorted(groups.items()):
        sections.append(
            f"<details><summary>{escape(category.capitalize())} ({len(items)})</summary>"
            f"<ul>{''.join(items)}</ul></details>"
        )
    inventory = read_json("imports/libretro-mame-machines.json")
    drivers = defaultdict(list)
    for key, machine in inventory["machines"].items():
        matches = [
            f'<a href="review.html#{escape(k)}">{escape(entities[k])}</a>'
            for k in machine.get("catalog_samples", [])
        ]
        details = ", ".join(matches) if matches else "Machine discovery lead"
        if machine.get("parent"):
            details += " · variant of " + escape(machine["parent"])
        drivers[machine["driver"]].append(
            f"<li>{escape(machine['name'])} (<code>{escape(key)}</code>)"
            f" · {details} · {escape(', '.join(machine['software_lists']))}</li>"
        )
    machine_groups = [
        f"<details><summary>{escape(driver)} ({len(items)})</summary><ul>{''.join(items)}</ul></details>"
        for driver, items in sorted(drivers.items())
    ]
    sections.append(
        f'<details id="mame-machines"><summary>MAME machines with software lists '
        f"({len(inventory['machines'])})</summary><p>{escape(inventory['scope'])} "
        '<a href="libretro-mame-machines.json">Download machine evidence</a></p>'
        + "".join(machine_groups)
        + "</details>"
    )
    return (
        page_template("discovery.html")
        .replace("/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8"))
        .replace("<!-- RECORDS -->", "".join(sections))
        .replace("<!-- TOTAL -->", str(len(audit["records"])))
    )
