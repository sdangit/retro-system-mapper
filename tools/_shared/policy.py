"""Physical-screen eligibility. Passing this gate leaves other gates to evaluate."""


def display_gate(system_screens, device_screens, *, title_screens=None, per_title=False):
    for n in (system_screens, device_screens, title_screens):
        if n is not None and (type(n) is not int or n < 1):
            raise ValueError("Screen counts must be positive integers or None")
    known = [n for n in (system_screens, title_screens) if n is not None]
    if device_screens is not None and known and max(known) > device_screens:
        return "excluded"
    if device_screens is None or not known or (per_title and title_screens is None):
        return "unknown"
    return "pass"


def screen_requirement(entity):
    """Describe the minimum simultaneous gameplay displays in the catalog's reference setup."""
    rule = entity.get("screen_rule")
    variable = {
        "per-title": "Varies by model or title",
        "host-defined": "Depends on host software",
        "cabinet-dependent": "Depends on the cabinet",
    }
    if rule in variable:
        return variable[rule]
    count = entity.get("required_physical_screens")
    if count is None:
        return "Original screen count unverified"
    screens = f"{count} screen" + ("" if count == 1 else "s")
    if rule == "reference-cabinet":
        return screens + " in reference cabinet"
    if rule == "desktop-reference":
        return screens + " in desktop mode"
    if rule == "collection-policy":
        return screens + " required by collection policy"
    return screens + " required"


def in_placement_scope(device, required_screens):
    """A dedicated dual-screen device needs a confirmed two-screen original."""
    return not device.get("dual_screen_only") or required_screens == 2
