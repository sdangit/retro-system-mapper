"""Embed only the reviewed catalog IDs in each offline selection client."""

import json

from .catalog import read_json
from .theme import WEB


def system_selection_script():
    presets = read_json("system-sets.json")
    pairs = [[name, list(members)] for name, members in presets.items()]
    encoded = json.dumps(pairs, separators=(",", ":")).replace("<", "\\u003c")
    return (
        (WEB / "system-selection.js")
        .read_text(encoding="utf-8")
        .replace("/* SYSTEM_PRESETS */", encoded[1:-1])
    )
