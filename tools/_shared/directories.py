"""Render all ES-DE directories, including unresolved aliases and OS-specific placeholders."""

import re
from html import escape

from .catalog import read_json
from .theme import WEB, page_template


def profile_cell(profile, route):
    attr = f'data-profile="{escape(profile)}"'
    if route is None:
        return f"<td {attr}>Absent</td>"
    listed, placeholders = route["listed"], route["placeholders"]
    label = f"{len(listed)} listed" if listed else "Placeholder" if placeholders else "No command"
    if listed and placeholders:
        label += " + placeholder"
    body = [f'<code class="path">{escape(route["path"])}</code>']
    if route.get("name"):
        body.append(escape(route["name"]))
    for title, labels in (("Launchers", listed), ("Placeholders", placeholders)):
        if labels:
            items = "".join(f"<li>{escape(item)}</li>" for item in labels)
            body.append(f"<strong>{title}</strong><ul>{items}</ul>")
    return f"<td {attr}><details><summary>{label}</summary>{''.join(body)}</details></td>"


def directories_page():
    snapshot = read_json("imports/esde-directories.json")
    canonical = {e["id"]: e["name"] for e in read_json("catalog.json")}
    reviews = read_json("discovery-review.json")["decisions"]
    profiles = sorted(snapshot["profiles"].items(), key=lambda item: item[1]["label"].casefold())
    options, headings, sources, rows = [], [], [], []
    for profile, meta in profiles:
        name = escape(meta["label"])
        options.append(f'<option value="{escape(profile)}">{name}</option>')
        headings.append(f'<th scope="col" data-profile="{escape(profile)}">{name}</th>')
        sources.append(f'<a href="{escape(meta["url"])}" title="{escape(meta["revision"])}">{name}</a>')

    for key, folder in sorted(snapshot["folders"].items()):
        ids = folder["candidates"]
        search = [key, folder["name"], *ids, *(canonical[c] for c in ids)]
        identity = ", ".join(f'<a href="review.html#{escape(c)}">{escape(canonical[c])}</a>' for c in ids)
        if len(ids) > 1:
            identity = "Shared folder · " + identity
        elif not ids:
            decision = reviews.get(f"esde/{key}")
            identity = escape(decision[1]) if decision else "Catalog identity pending review."
        caption = f"<code>{escape(key)}</code><small>{escape(folder['name'])}</small>"
        identity_label = "Catalog identity" if ids else "Identity review"
        heading = (
            f'<th scope="row">{caption}<details><summary>{identity_label}</summary>{identity}</details></th>'
        )
        search.extend(r["name"] for r in folder["profiles"].values() if r.get("name"))
        terms = re.sub(r"[^a-z0-9]+", " ", " ".join(search).lower()).strip()
        cells = "".join(profile_cell(p, folder["profiles"].get(p)) for p, _ in profiles)
        rows.append(f'<tr id="folder-{escape(key)}" data-search="{escape(terms)}">{heading}{cells}</tr>')
    return (
        page_template("directories.html")
        .replace("/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8"))
        .replace("<!-- COUNT -->", str(len(rows)))
        .replace("<!-- OPTIONS -->", "".join(options))
        .replace("<!-- LABELS -->", "".join(headings))
        .replace("<!-- ROWS -->", "\n".join(rows))
        .replace("<!-- SOURCES -->", "Pinned ES-DE configurations · " + " · ".join(sources))
    )
