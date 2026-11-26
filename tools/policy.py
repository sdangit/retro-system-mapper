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


def in_placement_scope(device, required_screens):
    """A dedicated dual-screen device needs a confirmed two-screen original."""
    return not device.get("dual_screen_only") or required_screens == 2
