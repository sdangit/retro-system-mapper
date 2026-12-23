"""Embed only the reviewed catalog IDs in each offline selection client."""

import json

from .catalog import read_json
from .theme import WEB

POPULARITY_PRESETS = {"Essentials": 4, "Popular classics": 3, "Extended classics": 2}
POPULARITY_LABELS = {5: "Core", 4: "Very popular", 3: "Popular", 2: "Enthusiast", 1: "Specialist"}


def popularity_scores():
    tiers = read_json("system-popularity.json")
    return {key: int(level) for level, keys in tiers.items() for key in keys}


def popularity_presets():
    scores = popularity_scores()
    return {
        name: sorted(key for key, score in scores.items() if score >= minimum)
        for name, minimum in POPULARITY_PRESETS.items()
    }


def system_selection_script():
    presets = popularity_presets() | read_json("system-sets.json")
    pairs = [[name, list(members)] for name, members in presets.items()]
    encoded = json.dumps(pairs, separators=(",", ":")).replace("<", "\\u003c")
    return (
        (WEB / "system-selection.js")
        .read_text(encoding="utf-8")
        .replace("/* SYSTEM_PRESETS */", encoded[1:-1])
    )
