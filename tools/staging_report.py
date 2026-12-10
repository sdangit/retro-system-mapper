"""Render a private inventory snapshot as a portable HTML report on stdout."""

import argparse
import json
from html import escape
from pathlib import Path

if __package__:
    from ._shared.theme import with_theme
else:
    from _shared.theme import with_theme


def table(headings, rows):
    headers = "".join(f'<th scope="col">{escape(h)}</th>' for h in headings)
    body = []
    for row in rows:
        cells = "".join(f"<td>{escape(str(c))}</td>" for c in row)
        body.append("<tr>" + cells + "</tr>")
    return f"<div class='scroll'><table><thead><tr>{headers}</tr></thead><tbody>{''.join(body)}</tbody></table></div>"


def render(report):
    parts = [
        """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ROM staging inventory</title><style>
:root{font-family:system-ui,sans-serif}body{max-width:1040px;margin:0 auto;padding:32px 16px 80px}
h1{font-size:clamp(2rem,5vw,3.6rem);letter-spacing:-.05em;margin-bottom:8px}h2{margin-top:2rem}
p{max-width:78ch;line-height:1.6}td,th{padding:9px 13px;text-align:left;border-bottom:1px solid #8886}thead{background:#58796322}
table{width:100%;border-collapse:collapse;font-size:.9rem;font-variant-numeric:tabular-nums}
.scroll{overflow:auto}details{margin-top:1.6rem}summary{cursor:pointer;font-size:1.25rem;font-weight:600}
code{overflow-wrap:anywhere}body{border-top:6px solid #598d73}</style><!-- THEME_HEAD --></head><body><!-- THEME_CONTROL --><main><h1>ROM staging inventory</h1>""",
        f"<p><code>{escape(report['root'])}</code></p>",
        "<p>File counts use each folder’s declared extensions, falling back to the pinned macOS ES-DE profile. "
        "Archives, individual tracks and playlists can each count as one file. Gameplay requires separate testing.</p>",
    ]
    counts = []
    for lane, s in report["totals"].items():
        counts.append(
            [lane, s["folders"], s["populated"], f"{s['matched_files']:,}", s["descriptors"], s["errors"]]
        )
    parts.append(
        table(
            ["Area", "Folders", "With matching files", "Matching files", "CUE or M3U", "Read errors"], counts
        )
    )
    issues = []
    for r in report["folders"]:
        for k in ("missing_references", "external_references"):
            for item in r[k]:
                issues.append([r["folder"], item["descriptor"], item["reference"], k.replace("_", " ")])
        for error in r["errors"]:
            issues.append([r["folder"], "", error, "Read error"])
    if issues:
        parts.extend(
            ["<h2>References to review</h2>", table(["Folder", "Descriptor", "Reference", "Finding"], issues)]
        )
    for overlap in report.get("filename_overlap", []):
        a, b = map(escape, overlap["folders"])
        parts.append(
            f"<p><strong>{a}</strong> and <strong>{b}</strong> share {overlap['shared_relative_names']:,} "
            "case-insensitive relative filenames. File contents and set versions need separate verification.</p>"
        )
    for lane in report["totals"]:
        rows = []
        for r in report["folders"]:
            if r["lane"] != lane:
                continue
            other = ", ".join(
                f"{k} ({v})" for k, v in sorted(r["other_extensions"].items(), key=lambda x: -x[1])
            )
            rows.append(
                [
                    r["folder"],
                    ", ".join(r["candidates"]) or "Unresolved",
                    f"{r['matched_files']:,}",
                    r["descriptors"],
                    other or "—",
                ]
            )
        label = "Active system folders" if lane == "active" else "Untested folders"
        parts.extend(
            [
                f"<details{' open' if lane == 'active' else ''}><summary>{label}</summary>",
                table(
                    [
                        "Folder",
                        "Catalog identity",
                        "Matching files",
                        "CUE or M3U",
                        "Other extensions (files)",
                    ],
                    rows,
                ),
                "</details>",
            ]
        )
    parts.append("</main></body></html>")
    return with_theme("\n".join(parts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory_json", type=Path)
    args = parser.parse_args()
    print(render(json.loads(args.inventory_json.read_text(encoding="utf-8"))))
