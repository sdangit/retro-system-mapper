"""Model-specific evidence where the community sheet lacks a single face-button count."""

# Count the primary right-hand action cluster in handheld play. System, menu,
# directional and shoulder buttons are separate controls.
FOUR_FACE_BUTTON_SOURCES = {
    **dict.fromkeys(
        ("ds", "ds-lite", "dsi", "dsi-xl"),
        "https://en-americas-support.nintendo.com/app/answers/detail/a_id/16905/~/nintendo-ds-manuals",
    ),
    **dict.fromkeys(
        ("2ds", "3ds", "3ds-xl", "new-2ds-xl", "new-3ds", "new-3ds-xl"),
        "https://www.nintendo.com/en-gb/Corporate/Consumer-Information/Manuals-and-additional-documents/Manuals-and-additional-documents-622121.html",
    ),
    **dict.fromkeys(
        ("switch", "switch-lite", "switch-oled"),
        "https://www.nintendo.com/us/gaming-systems/switch/tech-specs/",
    ),
    "switch-2": "https://www.nintendo.com/us/gaming-systems/switch-2/tech-specs/",
    "psp-1000": "https://sonyinteractive.com/en/press-releases/2004/sony-computer-entertainment-inc-announces-product-specifications-of-handheld-video-game-system-playstationportable-psp/",
    "psp-2000": "https://www.sony.com/en/SonyInfo/IR/news/qfhh7c00000d2yu7-att/psp.pdf#page=3",
    "psp-3000": "https://sonyinteractive.com/en/press-releases/new-psp-playstationportable-comes-with-advanced-high-contrast-lcd-screen-and--built-in-microphone/",
    "psp-go": "https://www.sony.com/en/SonyInfo/IR/news/8ido18000001tb03-att/PSPgo.pdf#page=4",
    "psp-street": "https://www.playstation.com/content/dam/global_pdc/en/corporate/support/manuals/psp-docs/ENEU_PSP%20E-1000_Web.pdf#page=11",
    "playstation-vita": "https://www.sony.com/en/SonyInfo/IR/news/sce1_G.pdf#page=3",
    "xperia-play": "https://www.rogers.com/cms/support/pdfs/Wireless/English/Sony_XperiaPlayR800a_EN.pdf#page=28",
    # The standard AYANEO 3 ships with the ABXY module. Its six-button module is optional.
    "ayaneo-3": "https://www.ayaneo.com/product/AYANEO-3.html",
    "gamemt-e5-ultra": "https://manuals.plus/ae/1005009632177316",
    "thor-lite": "https://device.report/m/ab3ccfc85bf6e464c4179c8a202edeba921a5961085c195cf0e22f3b39e4c371",
    "trimui-brick-hammer": "https://manuals.plus/asin/B0FQ2VQ142.pdf#page=3",
}


def reviewed_face_buttons(source_id):
    """Return (count, evidence URL) for a reviewed RetroCatalog model ID."""
    source = FOUR_FACE_BUTTON_SOURCES.get(source_id)
    return (4, source) if source else None
