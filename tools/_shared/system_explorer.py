"""Generate the browsable, offline system selection table."""

import json
from html import escape

from .collection import default_devices
from .system_sets import POPULARITY_LABELS, POPULARITY_PRESETS, popularity_scores, system_selection_script
from .theme import WEB, page_template

# Keep the broad browsing categories and the catalog's more precise types together.
CATEGORIES = {
    "Consoles": {"console": "Consoles"},
    "Handhelds": {"handheld": "Handhelds"},
    "Computers": {"computer": "Individual computers", "computer_family": "Computer families"},
    "Arcade": {"arcade_board": "Arcade boards", "arcade_layout": "Arcade layouts"},
    "Dedicated systems": {"dedicated_family": "Dedicated families"},
    "Add-ons": {"expansion": "Expansions", "adapter": "Adapters"},
    "Software platforms": {
        "engine": "Engines",
        "runtime": "Runtimes",
        "interpreter": "Interpreters",
        "fantasy_console": "Fantasy consoles",
    },
}


def category_options():
    return "".join(
        f'<option value="{category}" data-kinds="{" ".join(kinds)}">{category}</option>'
        for category, kinds in CATEGORIES.items()
    )


def systems_page(facts, search_terms, groups):
    payload = dict(
        devices={d["id"]: d["name"] for d in default_devices()},
        handheld_groups=groups,
        rows=facts,
        popularityLabels=POPULARITY_LABELS,
        popularityPresets=POPULARITY_PRESETS,
    )
    categories = {
        kind: (category, label) for category, kinds in CATEGORIES.items() for kind, label in kinds.items()
    }
    scores = popularity_scores()
    rows = {kind: [] for kind in categories}
    for key, row in sorted(facts.items(), key=lambda item: item[1]["name"].casefold()):
        category, kind = categories[row["kind"]]
        score = scores[key]
        history = row["history"]
        gen = history.get("generation")
        generation = f"Gen {gen} · {history['generation_family']}" if gen else ""
        gen_cell = f"Gen {gen}<span> · {history['generation_family']}</span>" if gen else "—"
        year = history.get("year", "")
        name = escape(row["name"])
        rows[row["kind"]].append(
            f'<tr data-system="{escape(key)}" data-category="{category}" data-kind="{kind}" '
            f'data-popularity="{score}" data-generation="{generation}" data-year="{year}" data-search="{escape(chr(10).join(search_terms[key]))}">'
            f'<td class="include-cell"><label class="include-target">'
            f'<input type="checkbox" checked disabled aria-label="Include {name}"></label></td>'
            f'<th scope="row"><a href="review.html#{escape(key)}">{name}</a></th>'
            '<td class="primary-cell" hidden></td>'
            f'<td class="popularity-cell"><span class="score" style="--score:{score}">{score}/5</span></td>'
            f'<td class="category-cell">{category}</td><td class="generation-cell">{gen_cell}</td>'
            f'<td class="year-cell">{year or "—"}</td></tr>'
        )
    # Match the initial category view before the interactive controls load.
    table = []
    for category, kinds in CATEGORIES.items():
        if not any(rows[kind] for kind in kinds):
            continue
        table.append(f'<tr class="group-row"><th colspan="5">{escape(category)}</th></tr>')
        for kind, label in sorted(kinds.items(), key=lambda item: item[1]):
            if len(kinds) > 1 and rows[kind]:
                table.append(f'<tr class="group-row subgroup"><th colspan="5">{escape(label)}</th></tr>')
            table.extend(rows[kind])
    return (
        page_template("systems.html")
        .replace("/* BASE_CSS */", (WEB / "explorer.css").read_text())
        .replace("/* SYSTEMS_CSS */", (WEB / "systems.css").read_text())
        .replace("/* SELECTION_JS */", system_selection_script())
        .replace("/* COLLECTION_JS */", (WEB / "collection.js").read_text())
        .replace("/* RANKING_JS */", (WEB / "placement-ranking.js").read_text())
        .replace(
            "CRITERIA_DATA",
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
        )
        .replace("/* SYSTEMS_JS */", (WEB / "systems.js").read_text())
        .replace("<!-- CATEGORY_OPTIONS -->", category_options())
        .replace(
            "<!-- POPULARITY_OPTIONS -->",
            "".join(
                f'<option value="{n}">{n}/5{"" if n == 5 else " and up"}</option>'
                for n in POPULARITY_LABELS
                if n > 1
            ),
        )
        .replace("SYSTEM_COUNT", str(len(facts)))
        .replace("<!-- SYSTEM_ROWS -->", "".join(table))
    )
