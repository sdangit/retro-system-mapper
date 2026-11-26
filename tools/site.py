"""Build the offline handheld overview and its display explorer."""
from html import escape
from urllib.parse import urlencode

from .catalog import ROOT, read_json
from .explorer import WEB, SYSTEMS, render
from .policy import display_gate


STATE_LABELS = {"primary": "Primary", "secondary": "Overlap", "conditional": "Conditional",
                "unranked": "Open", "reserved": "Reserved", "excluded": "Excluded"}
GROUP_LABELS = {"console": "Consoles", "handheld": "Handhelds", "computer": "Computers",
                "computer_family": "Computer families", "fantasy_console": "Fantasy consoles",
                "arcade_board": "Arcade boards"}


def overview():
    devices = [d for d in read_json("devices.json") if d["role"] == "owned"]
    columns = {d["id"]: [] for d in devices}
    entities = {s["id"]: s for s in read_json("catalog.json")}
    comparisons = {key: name for key, name, _ in SYSTEMS}
    systems = {key: {} for key in comparisons}
    screen_counts = {d["id"]: d["physical_screens"] for d in devices}
    for assignment in read_json("assignment-candidates.json"):
        if assignment["device"] in columns:
            systems.setdefault(assignment["entity"], {})[assignment["device"]] = assignment

    def system_name(key):
        return comparisons.get(key, entities[key]["name"])

    headers = "".join(f'<th scope="col" data-device="{escape(d["id"])}">{escape(d["name"])}</th>'
                      for d in devices)
    rows = []
    groups = set()
    for key in sorted(systems, key=lambda k: system_name(k).casefold()):
        name = escape(system_name(key))
        kind = entities[key]["kind"]
        groups.add(kind)
        cell_data = f'data-system="{escape(key)}" data-kind="{escape(kind)}"'
        cells = []
        for device in columns:
            assignment = systems[key].get(device)
            if display_gate(entities[key].get("required_physical_screens"), screen_counts[device]) == "excluded":
                cells.append('<td data-state="excluded" title="Too few physical screens">Excluded</td>')
                continue
            if not assignment:
                cells.append("<td></td>")
                continue
            state = assignment["proposed_state"]
            cells.append(f'<td data-state="{escape(state)}" title="{escape(assignment["rationale"])}">'
                         f'{STATE_LABELS[state]}</td>')
            if state in ("excluded", "reserved"):
                continue
            label = name
            if key in comparisons:
                query = urlencode({"device": device, "system": key})
                label = f'<a href="display.html?{escape(query)}#system-{escape(key)}">{name}</a>'
            columns[device].append(f'<li {cell_data}>{label}</li>')
        row_label = name
        if key in comparisons:
            row_label = f'<a href="display.html?system={escape(key)}#system-{escape(key)}">{name}</a>'
        rows.append(f'<tr {cell_data}><th scope="row">{row_label}</th>{"".join(cells)}</tr>')

    names = "".join(f'<td data-device="{escape(device)}"><ul>{"".join(items)}</ul></td>'
                    for device, items in columns.items())
    options = "".join(f'<option value="{escape(group)}">{escape(GROUP_LABELS.get(group, group.replace("_", " ").title()))}</option>'
                      for group in sorted(groups))
    group_styles = "\n".join(
        f'body:has(#group option[value="{kind}"]:checked) .table-views [data-kind]:not([data-kind="{kind}"]){{display:none}}'
        for kind in sorted(groups)
    )
    return ((WEB / "overview.html").read_text(encoding="utf-8")
            .replace("/* EXPLORER_CSS */", (WEB / "explorer.css").read_text(encoding="utf-8"))
            .replace("/* OVERVIEW_JS */", (WEB / "overview.js").read_text(encoding="utf-8"))
            .replace("/* GROUP_FILTERS */", group_styles)
            .replace("<!-- DEVICES -->", headers)
            .replace("<!-- NAMES -->", names)
            .replace("<!-- MATRIX -->", "".join(rows))
            .replace("<!-- GROUPS -->", options))


if __name__ == "__main__":
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    (dist / "index.html").write_text(overview(), encoding="utf-8")
    (dist / "display.html").write_text(render(include_overview=True), encoding="utf-8")
