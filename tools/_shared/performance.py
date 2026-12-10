"""Join model-specific reviews with comparable editorial scores from one source."""

from .catalog import read_json

SCORE_SYSTEMS = {
    "gb": "nintendo.game-boy",
    "nes": "nintendo.nes",
    "genesis": "sega.mega-drive",
    "gba": "nintendo.game-boy-advance",
    "snes": "nintendo.snes",
    "ps": "sony.playstation",
    "ds": "nintendo.ds",
    "n64": "nintendo.n64",
    "dreamcast": "sega.dreamcast",
    "psp": "sony.psp",
    "saturn": "sega.saturn",
    "gamecube": "nintendo.gamecube",
    "3ds": "nintendo.3ds",
    "wii": "nintendo.wii",
    "ps2": "sony.ps2",
    "switch": "nintendo.switch",
    "wiiu": "nintendo.wii-u",
    "ps3": "sony.ps3",
}


# Fallbacks for home consoles with comparable workload and generation.
# "Modern" is RetroCatalog's broad category. Its use here is a mapper estimate.
GENERATION_ANCHORS = {
    (6, 4): ("ps2", "PlayStation 2"),
    (7, 5): ("ps3", "PlayStation 3"),
    (8, 6): ("currentGen", "Modern"),
    (9, 6): ("currentGen", "Modern"),
}


def generation_estimate(kind, generation, tier, profile):
    early_band = (generation in (1, 2, 3, 4) and tier in (1, 2)) or (generation == 5 and tier == 1)
    if kind in ("console", "handheld") and early_band:
        anchor = ("snes", "Up to SNES")
    elif kind == "console":
        anchor = GENERATION_ANCHORS.get((generation, tier))
    else:
        anchor = None
    if anchor:
        code, label = anchor
        score = profile.get("anchor_scores", {}).get(code)
        if score is not None:
            return dict(anchor=label, score=score, generation=generation)
    return None


def model_performance(ids):
    reviewed = read_json("performance.json")
    demand = read_json("system-demand.json")["systems"]
    snapshot = read_json("handheld-models.json")
    arcade = read_json("arcade-performance.json")
    for key, (title, url) in arcade["sources"].items():
        reviewed["sources"][key] = dict(title=title, url=url, accessed=arcade["checked"])
    layouts = [
        (d["id"], d["presentation_of"]) for d in read_json("catalog.json") if d["kind"] == "arcade_layout"
    ]
    for model in snapshot["models"]:
        ident = model["id"]
        if ident not in ids:
            continue
        scores = model["performance_scores"]
        source = "score-" + model["source_id"]
        reviewed["sources"][source] = dict(
            title="RetroCatalog · " + model.get("source_name", model["name"]),
            url=snapshot["sources"]["retrocatalog"]["url"] + "/" + model["source_id"],
            accessed=snapshot["checked"],
        )
        # Only a fully scored anchor can establish a generic comfortable range.
        # Advanced workloads use system-specific results or an explicit generation estimate.
        anchors = [
            demand[system]["tier"]
            for code, system in SCORE_SYSTEMS.items()
            if scores.get(code) == 100 and demand[system]["tier"] is not None and demand[system]["tier"] < 5
        ]
        profile = reviewed["devices"].setdefault(
            ident, dict(comfortable_tier=max(anchors, default=None), systems={}, sources=[source])
        )
        profile["catalog_upcoming"] = model["upcoming"]
        profile["score_source"] = source
        profile["anchor_scores"] = {
            code: scores[code] for code in ("snes", "ps2", "ps3", "currentGen") if code in scores
        }
        for layout, family in layouts:
            assessment = arcade["devices"].get(ident, {}).get(family)
            if not assessment:
                continue
            catalog = arcade["catalogs"][family]
            refs = [*catalog["sources"], *assessment["sources"]]
            support_os = assessment.get("target_os")
            if support_os == "Android":
                refs = [*refs, *catalog["android_sources"]]
                support_note = catalog["android_route"]
            else:
                support_note = assessment.get(
                    "pending_route",
                    "A source lists this emulator for a stock unit. The current device’s installed version is unknown.",
                )
            profile["systems"][layout] = dict(
                rating="mixed",
                note=assessment["note"],
                sources=refs,
                support_os=support_os,
                support_note=support_note,
                pending_route=assessment.get("pending_route"),
            )
        for code, system in SCORE_SYSTEMS.items():
            score = scores.get(code)
            if score is None:
                continue
            entry = profile["systems"].get(system)
            if entry is None:
                rating = "comfortable" if score == 100 else "poor" if score == 0 else "mixed"
                entry = dict(rating=rating, sources=[], note="Catalog estimate for this model and system.")
                profile["systems"][system] = entry
            entry["catalog_score"] = score
            if source not in entry["sources"]:
                entry["sources"].append(source)
    return reviewed
