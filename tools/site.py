"""Build the offline handheld overview and its display explorer."""
from html import escape
import json
from urllib.parse import urlencode

from .catalog import ROOT, read_json
from .theme import page_template
from .explorer import WEB, SYSTEMS, render
from .mapping import REFERENCE_KINDS, mapping_review
from .review_page import OUTCOMES, discovery_page, review_page


STATE_LABELS = {"primary": "Primary", "secondary": "Overlap", "conditional": "Conditional",
                "unranked": "Candidate", "reserved": "Reserved", "excluded": "Excluded",
                "selected": "Selected", "equivalent": "Equal fit", "test_lead": "To test"}
MARKS = {"primary": "★", "secondary": "◎", "conditional": "△", "equivalent": "=", "unranked": "◇", "selected": "✓"}
GROUP_LABELS = {"console": "Consoles", "handheld": "Handhelds", "computer": "Computers",
                "computer_family": "Computer families", "fantasy_console": "Fantasy consoles",
                "arcade_board": "Arcade boards"}


def overview(report=None):
    devices = [d for d in read_json("devices.json") if d["role"] == "owned"]
    columns = {d["id"]: [] for d in devices}
    comparisons = {key: name for key, name, _ in SYSTEMS}
    report = report if report is not None else mapping_review()
    reviews = {r["entity"]: r for r in report["records"] if r["kind"] not in REFERENCE_KINDS}
    systems = {key: {a["device"]: a for a in r["proposals"] if a["device"] in columns}
               for key, r in reviews.items()}

    def system_name(key):
        return comparisons.get(key, reviews[key]["name"])

    headers = "".join(f'<th scope="col" data-device="{escape(d["id"])}">{escape(d["name"])}</th>'
                      for d in devices)
    rows = []
    groups = set()
    shown_states = set()
    for key in sorted(systems, key=lambda k: system_name(k).casefold()):
        name = escape(system_name(key))
        kind = reviews[key]["kind"]
        groups.add(kind)
        cell_data = f'data-system="{escape(key)}" data-kind="{escape(kind)}"'
        cells = []
        for device in columns:
            assignment = systems[key].get(device)
            if reviews[key]["owned_checks"][device]["screen_gate"] == "excluded":
                cells.append('<td data-state="excluded" title="Too few physical screens">Excluded</td>')
                continue
            if not assignment:
                cells.append("<td></td>")
                continue
            state = assignment["proposed_state"]
            reason = assignment.get("review_reason", assignment["rationale"])
            cells.append(f'<td data-state="{escape(state)}" title="{escape(reason)}">'
                         f'{STATE_LABELS[state]}</td>')
            if state not in MARKS:
                continue
            shown_states.add(state)
            href = f'review.html#{escape(key)}'
            if key in comparisons and state != "conditional":
                query = urlencode({"device": device, "system": key})
                href = f'display.html?{escape(query)}#system-{escape(key)}'
            columns[device].append(
                f'<li {cell_data} data-state="{state}"><span class="assignment-mark" aria-hidden="true" '
                f'title="{STATE_LABELS[state]}">{MARKS[state]}</span>'
                f'<a href="{href}" aria-describedby="key-{state}">{name}</a></li>')
        row_label = f'<a href="review.html#{escape(key)}">{name}</a>'
        outcome = reviews[key]["outcome"]
        if outcome != "owned_candidate":
            row_label += f'<small>{OUTCOMES[outcome]}</small>'
        rows.append(f'<tr {cell_data}><th scope="row">{row_label}</th>{"".join(cells)}</tr>')

    names = "".join(f'<td data-device="{escape(device)}"><ul>{"".join(items)}</ul></td>'
                    for device, items in columns.items())
    legend = []
    for state, mark in MARKS.items():
        if state not in shown_states and state != "selected":
            continue
        hidden = ' hidden="hidden"' if state == "selected" else ""
        legend.append(f'<li data-key="{state}"{hidden}><span class="assignment-mark" aria-hidden="true">{mark}</span>'
                      f'<span id="key-{state}">{STATE_LABELS[state]}</span></li>')
    options = "".join(f'<option value="{escape(group)}">{escape(GROUP_LABELS.get(group, group.replace("_", " ").title()))}</option>'
                      for group in sorted(groups))
    group_styles = "\n".join(
        f'body:has(#group option[value="{kind}"]:checked) :is(.table-views,#choices) [data-kind]:not([data-kind="{kind}"]){{display:none}}'
        for kind in sorted(groups)
    )
    return (page_template("overview.html")
            .replace("/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8"))
            .replace("/* OVERVIEW_JS */", (WEB / "overview.js").read_text(encoding="utf-8"))
            .replace("/* GROUP_FILTERS */", group_styles)
            .replace("<!-- DEVICES -->", headers)
            .replace("<!-- NAMES -->", names)
            .replace("<!-- ASSIGNMENT_KEY -->", "".join(legend))
            .replace("<!-- MATRIX -->", "".join(rows))
            .replace("<!-- GROUPS -->", options))


if __name__ == "__main__":
    from .discovery_audit import build_audit

    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    report = mapping_review()
    discovery = build_audit()
    (dist / "index.html").write_text(overview(report), encoding="utf-8")
    (dist / "display.html").write_text(render(include_overview=True), encoding="utf-8")
    (dist / "review.html").write_text(review_page(report), encoding="utf-8")
    (dist / "discovery.html").write_text(discovery_page(discovery), encoding="utf-8")
    for name, data in [("mapping-review", report), ("discovery-review", discovery),
                       ("extra-platform-leads", read_json("imports/extra-platform-leads.json"))]:
        (dist / (name + ".json")).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
