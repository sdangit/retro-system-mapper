"""Assemble the optional beta from an already tested, same-repository PR build."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def gh_json(*args):
    return json.loads(subprocess.check_output(["gh", *args], text=True))


def select_beta():
    pulls = gh_json(
        "pr",
        "list",
        "--base",
        "main",
        "--label",
        "beta",
        "--limit",
        "100",
        "--json",
        "number,headRefOid,headRefName,isCrossRepository",
    )
    eligible = [pr for pr in pulls if not pr["isCrossRepository"]]
    if len(eligible) != 1:
        print(f"Found {len(eligible)} eligible beta PRs. Publishing stable only.", file=sys.stderr)
        return {}
    pr = eligible[0]
    sha = pr["headRefOid"]
    name = f"beta-{pr['number']}-{sha}"
    runs = gh_json(
        "run",
        "list",
        "--workflow",
        "check.yml",
        "--branch",
        pr["headRefName"],
        "--commit",
        sha,
        "--event",
        "pull_request",
        "--status",
        "success",
        "--json",
        "databaseId",
        "--limit",
        "100",
    )
    successful = {run["databaseId"] for run in runs}
    files = gh_json("api", f"repos/{{owner}}/{{repo}}/actions/artifacts?name={name}")
    for artifact in files["artifacts"]:
        run = artifact["workflow_run"]
        if (
            artifact["name"] == name
            and not artifact["expired"]
            and run["id"] in successful
            and run["head_repository_id"] == run["repository_id"]
            and run["head_sha"] == sha
        ):
            return dict(run_id=run["id"], artifact=name, pr=pr["number"], sha=sha)
    print(f"No passing beta artifact for PR #{pr['number']} at {sha[:7]}.", file=sys.stderr)
    return {}


def stamp(directory, pr, sha):
    if pr < 1 or not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Expected a PR number and full commit SHA.")
    if not (directory / "index.html").is_file():
        raise ValueError("Missing beta index.html.")
    label = f"Beta · PR #{pr} · {sha[:7]}"
    for page in directory.glob("*.html"):
        html = page.read_text(encoding="utf-8")
        page.write_text(
            html.replace("<title>", f"<title>{label} · ", 1).replace(
                "<small>Retro System Mapper v", f"<small>{label} · Retro System Mapper v", 1
            ),
            encoding="utf-8",
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("select")
    marker = commands.add_parser("stamp")
    marker.add_argument("directory", type=Path)
    marker.add_argument("pr", type=int)
    marker.add_argument("sha")
    args = parser.parse_args()
    if args.command == "select":
        for key, value in select_beta().items():
            print(f"{key}={value}")
    else:
        stamp(args.directory, args.pr, args.sha)
