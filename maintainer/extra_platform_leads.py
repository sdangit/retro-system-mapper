"""Review platform-level leads in pinned MiSTer, EmuDeck, Recalbox and index metadata."""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from configparser import ConfigParser
from io import StringIO
from xml.etree import ElementTree

from tools._shared.catalog import CACHE, read_json, verified

# A tag points at the canonical assessment. It is not a new device proposal.
REFERRALS = """
platform.3do 3do
acorn.atom acornatom
acorn.electron acornelectron
coleco.adam adam colecoadam
commodore.amiga-family amiga
apple.ii apple-ii
apple.iigs apple-iigs
sega.st-v arcade-st-v
acorn.archimedes archie
arduboy.arduboy arduboy
bally.astrocade astrocade
atari.2600 atari2600
atari.5200 atari5200
atari.7800 atari7800
atari.800 atari800
atari.lynx atarilynx
atari.st atarist
acorn.bbc-micro bbcmicro
commodore.c128 c128
commodore.c64 c64
casio.pv1000 casio_pv-1000
philips.cd-i cd-i cdi
fairchild.channel-f channelf
coleco.colecovision colecovision
vtech.creativision creativision
nintendo.nes famicom nes
fujitsu.fm7 fm-7
bitcorp.gamate gamate
nintendo.game-and-watch gameandwatch gamenwatch gnw
nintendo.game-boy gameboy gb
nintendo.game-boy-advance gameboyadvance gba
nintendo.game-boy-color gameboycolor gbc
tiger.game-com gamecom
sega.game-gear gamegear
sega.mega-drive genesis megadrive
mattel.intellivision intellivision
atari.jaguar jaguar
casio.loopy loopy
sega.master-system mastersystem sms
sega.mega-cd megacd segacd
creatronic.mega-duck megaduck
msx.msx1 msx1
nintendo.n64 n64
snk.neo-geo-cd neogeo-cd
snk.pocket-color ngpc
magnavox.odyssey2 odyssey2
nec.pc-8800 pc88
nec.pc-engine pcengine tgfx16 turbografx16
nec.pc-engine-cd pcenginecd tgfx16-cd tgfx16cd turbografx16cd turbografxcd
sony.pocketstation pocketstation
nintendo.pokemon-mini pokemonmini
sony.playstation psx
sega.32x s32x
mgt.sam-coupe samcoupe
sega.saturn saturn
epoch.super-cassette-vision scv
nintendo.super-game-boy sgb supergameboy
sharp.x1 sharpx1
nintendo.snes snes superfamicom supernes supernintendo
bandai.sufami-turbo sufami
funtech.super-acan superacan
watara.supervision supervision
gce.vectrex vectrex
commodore.vic20 vic20
nintendo.virtual-boy virtualboy
bandai.wonderswan wonderswan
bandai.wonderswan-color wonderswancolor
sharp.x68000 x68000
sinclair.zx-spectrum spectrum zx-spectrum zxspectrum
sinclair.zx-spectrum-next zxnext
sinclair.zx81 zx81
"""
# More than one model, a linked-machine configuration, or a narrower variant.
RELATED = """
atari.lynx atarilynx2p
sega.game-gear gamegear2p
nintendo.game-boy gameboy2p
nintendo.game-boy-advance gba2p
commodore.amiga-family minimig
apple.macintosh-family maciici maciicx maclc macplus macquadra800 macse30
tandy.color-computer coco2 coco3
sega.master-system segamark3
commodore.pet pet2001
nec.pc-8800 pc8801
sega.mega-drive megadrive-core
msx.msx1,msx.msx2,msx.msx2-plus,msx.turbo-r msx
amstrad.cpc amstrad
nec.pc-engine turbografx
oric.atmos oric
emerson.arcadia-2001 arcadia
coleco.colecovision coleco
fujitsu.fm-towns marty
"""
COMPUTERS = set(
    """
3b1 alicemc10 altair8800 amstrad-pcw amstradpcw ao486 apogee apple-i apple-iii apple-lisa aquarius
basicmasterjr basicmasterl3 bk0011m c16 casio_pv-2000 cbm-ii cray-xmp edsac eg2000 enterprise
galaksija homelab interact iq151 jr100 jupiter laser310 laser500 lynx48 mtx512 multicomp
ondra_spo186 orao pasopia7 pc6001 pc8001 pcjr pcxt pcxt-ega pdp1 pmd85 ql rx78 sgiindy
sharpmz sharpmz2500 sonysmc777 sordm5 specialist sun-2 sun-3 sunsparcstation sunsparcstation2055mhz
sunsparcstation2060mhz sunsparcstation20_55mhz sunsparcstation20_60mhz svi328 tandy1000
tatungeinstein ti-99_4a ti994a tk2000 tomytutor trs-80 uk101 uknc vector-06c vector06 vector06c
vg5000 videobrain
""".split()
)
CONSOLES = set("ay-3-8500 myvision studio-ii super_vision_8000 supervision8000 vc4000".split())
PORTABLES = set("adventurevision avision gameking pocketchallengev2".split())
DEDICATED = set("bbcbridgecompanion epochgalaxyii tamagotchi tomyscramble".split())
ARCADE_BOARDS = set(
    """
aleck64 atarisys1 atarisys2 cave cavebanpresto deco156simple deco16 decocassette exidy2 fuuki
igspgm iremm107 iremm62 iremm72 iremm90 iremm92 kyugo leland mcr1 mcr2 mcr3 mcr3mono
mcr3scroll megasys1_amd psikyo psikyosh2 s32 segag80v segasys1 segaxboard snk6502 snk_triplez80
taitoasuka taitof2 taitosj
""".split()
)
METADATA = set(
    """
adctest all_filters alternatives arcade arcade-cores arcade-rbfs-only arcade-laserdiscgames arcadelpf
bios cacert cheats complexmultichromatic computer computer-cores console console-cd console-cores
contrast_boost cores corespecific crt-simulation displayspecific docs downloader downloader_bin
downloader_latest drv essential extra-utilities fast_usb_polling filters filters_audio filters_video font
gamecontrollerdb games gamma generalhardware generallpf handheld2p hbmame ini_settings inputtest
lcd-general lcd-integeronly linux mame menu mgl misterfirmware misterlaggy mra nintendo no-mad-entry-mra
no-setname-mra old other other-cores overlays palettes poly_gamma presets pure_gamma readme rtc
samba_on scanlines-adaptive scanlines-brighter scanlines-standard scripts service-cores shadow_masks
simplemonochrome timezone unlicensed_games utility wifi
""".split()
)
CONTENT = set("chess donut flappy flappybird gameoflife slugcross".split())


def tag_targets(table):
    targets = {}
    for line in table.strip().splitlines():
        ids, *tags = line.split()
        for tag in tags:
            if tag in targets:
                raise ValueError(f"Duplicate tag mapping {tag}")
            targets[tag] = ids.split(",")
    return targets


def mister_report(raw, catalog):
    text = raw.decode()
    section = text.split("##### List:", 1)[1].split("##### Some relevant tag descriptions:", 1)[0]
    tags = re.findall(r"`([^`]+)`", section)
    if not tags or len(tags) != len(set(tags)):
        raise ValueError("Missing or duplicate MiSTer tags")
    known = tag_targets(REFERRALS)
    related = tag_targets(RELATED)
    explicit = set(known) | set(related) | COMPUTERS | CONSOLES | PORTABLES | DEDICATED | METADATA | CONTENT
    explicit.update("arcade-" + tag for tag in ARCADE_BOARDS)
    if explicit - set(tags):
        raise ValueError(f"Unknown reviewed tags {sorted(explicit - set(tags))}")
    if any(key not in catalog for ids in [*known.values(), *related.values()] for key in ids):
        raise ValueError("Missing canonical platform")
    leads = []
    omitted = defaultdict(list)
    for ordinal, tag in enumerate(tags, 1):
        row = {"ordinal": ordinal, "tag": tag}
        if tag in known:
            row.update(outcome="canonical_referral", canonical_ids=known[tag])
        elif tag in related:
            row.update(
                outcome="related_only",
                canonical_ids=related[tag],
                next_check="Check the tagged core, model or configuration against these related canonical systems before assigning it.",
            )
        elif tag == "neogeo":
            row.update(
                outcome="identity_required",
                next_check="Resolve the cartridge arcade or home environment and its control requirements. The distribution separately lists a Neo Geo CD filter.",
            )
        elif tag == "chip8":
            row.update(
                outcome="runtime_trial",
                test_destinations=["computer"],
                next_check="Identify the program's CHIP-8 dialect, keypad layout and quirks before testing a runtime.",
            )
        elif tag in METADATA or tag.startswith(("controls_", "screen_", "memtest", "upscaling-")):
            omitted["metadata_or_utility"].append(ordinal)
            continue
        elif tag in CONTENT or (tag.startswith("arcade-") and tag[7:] not in ARCADE_BOARDS):
            # The distribution mixes individual cabinet/core selectors and hardware tags.
            # Retain every selector's ordinal without exporting a playable-title list.
            omitted["content_or_unresolved_machine_selector"].append(ordinal)
            continue
        elif tag in COMPUTERS:
            row.update(
                outcome="computer_trial",
                test_destinations=["computer"],
                next_check="Identify the machine model and a host emulator. Verify keyboard, media and video before any joystick-only handheld trial.",
            )
        elif tag in CONSOLES:
            row.update(
                outcome="console_trial",
                test_destinations=[],
                next_check="Check the canonical mapping against the current inventory after identifying the original video, controls and a compatible Android emulator.",
            )
        elif tag in PORTABLES | DEDICATED:
            row.update(
                outcome="display_and_controls_required",
                next_check="Identify the exact unit, physical screen count, display technology and required inputs before choosing a handheld.",
            )
        elif tag.startswith("arcade-"):
            row.update(
                outcome="board_release_required",
                next_check="Identify the supported cabinet and emulator set, then check monitors, rotation and controls before assigning a target.",
            )
        else:
            row.update(
                outcome="identity_required",
                next_check="Inspect the tagged files and upstream core. The filter name alone does not resolve hardware, peripheral, software or utility identity.",
            )
        leads.append(row)
    outcomes = Counter(r["outcome"] for r in leads)
    outcomes.update({kind: len(numbers) for kind, numbers in omitted.items()})
    return {
        "tag_count": len(tags),
        "outcomes": dict(sorted(outcomes.items())),
        "platform_leads": leads,
        "omitted_tag_ordinals": dict(omitted),
        "omitted_tag_review": {
            "metadata_or_utility": "These controls, filters, grouped downloads and system utilities describe the distribution and do not create a platform assignment.",
            "content_or_unresolved_machine_selector": "Resolve the selector to its board and cabinet, or original platform for individual software. Check displays and inputs on that machine before identifying a handheld.",
        },
        "ordinal_scope": "One-based positions in the pinned README's download-filter List. Content selectors and non-platform metadata are counted without listing titles.",
    }


EMUNAMES = {
    "Nintendo 3DS": "nintendo.3ds",
    "Nintendo 64": "nintendo.n64",
    "Nintendo 64DD": "nintendo.64dd",
    "Nintendo DS": "nintendo.ds",
    "Nintendo DSiWare": "nintendo.dsi",
    "Nintendo Game Boy": "nintendo.game-boy",
    "Nintendo Game Boy Advance": "nintendo.game-boy-advance",
    "Nintendo Game Boy Color": "nintendo.game-boy-color",
    "Nintendo GameCube": "nintendo.gamecube",
    "Nintendo NES / Famicom": "nintendo.nes",
    "Super Nintendo": "nintendo.snes",
    "Super Nintendo Widescreen": "nintendo.snes",
    "Nintendo Switch": "nintendo.switch",
    "Nintendo Virtual Boy": "nintendo.virtual-boy",
    "Nintendo Wii": "nintendo.wii",
    "Nintendo Wii U": "nintendo.wii-u",
}


def emudeck_rows(raw):
    result = []
    for ordinal, row in enumerate(csv.DictReader(StringIO(raw.decode())), 1):
        system = row["System"].replace("**", "")
        base = system.split(" (", 1)[0]
        name = re.search(r"\[([^\]]+)\]", row["Emulator (Click for Link)"])
        if not name:
            raise ValueError(f"Unrecognized emulator field on row {ordinal}")
        folder = row["ROM Folder Name"]
        folders = re.findall(r"`([^`]+)`", folder) or [folder]
        item = dict(data_row=ordinal, label=system, folders=folders, launcher=name[1])
        if base == "Nintendo PrimeHack":
            item.update(
                outcome="specialized_emulator",
                related_ids=["nintendo.gamecube", "nintendo.wii"],
                next_check="Identify the original release and supported controls. The specialized launcher is not a separate console.",
            )
        elif base in {"Super Nintendo Widescreen", "Nintendo DSiWare"}:
            item.update(
                outcome="related_configuration",
                canonical_ids=[EMUNAMES[base]],
                next_check="Use this configuration for its software or presentation variant and retain the canonical device's requirements.",
            )
        else:
            item.update(outcome="canonical_referral", canonical_ids=[EMUNAMES[base]])
        result.append(item)
    return result


def build_report(cache=CACHE):
    sources = {s["id"]: s for s in read_json("sources.lock.json")}
    ids = ["mister", "emudeck-nintendo", "recalbox-gba", "database-arduboy", "software-pokemini"]
    raw = {k: verified(sources[k], cache) for k in ids}
    catalog = {r["id"] for r in read_json("catalog.json")}
    ini = ConfigParser(interpolation=None)
    ini.read_string(raw["recalbox-gba"].decode())
    platform = ini["system"]["name"].strip('"')
    info = raw["database-arduboy"].decode().split("game (", 1)[0]
    index = re.search(r'\bname\s+"([^"]+)"', info)[1]
    software = ElementTree.fromstring(raw["software-pokemini"])
    links = {(r["source"], r["key"]): r["targets"] for r in read_json("source-links.json")}
    records = [
        {
            "source": "recalbox-gba",
            "system": platform,
            "canonical_ids": links["recalbox-gba", "system/" + platform],
            "cores": [ini[s]["core"].strip('"') for s in ini.sections() if s.startswith("core.")],
            "scope": "Recalbox default system profile. Distribution or board settings may override it.",
        },
        {
            "source": "database-arduboy",
            "index": index,
            "canonical_ids": links["database-arduboy", index],
            "scope": "Software index for an Arduboy family. Verify cartridge model and FX requirements individually.",
        },
        {
            "source": "software-pokemini",
            "software_list": software.attrib["name"],
            "interfaces": sorted({p.get("interface") for p in software.findall("./software/part")}),
            "canonical_ids": links["software-pokemini", software.attrib["name"]],
            "scope": "MAME software-list host referral. Driver coverage and target builds require separate evidence.",
        },
    ]
    emu = emudeck_rows(raw["emudeck-nintendo"])
    if any(
        k not in catalog for r in [*records, *emu] for k in r.get("canonical_ids", r.get("related_ids", []))
    ):
        raise ValueError("Unregistered platform referral")
    return {
        "scope": "Review of the five locked platform metadata sources. Test destinations are provisional. Emulator installation and performance on the owner's devices remain unverified.",
        "sources": {k: {field: sources[k][field] for field in ("revision", "sha256", "path")} for k in ids},
        "mister": mister_report(raw["mister"], catalog),
        "emudeck_nintendo": emu,
        "other_platform_records": records,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = build_report()
    if args.check:
        if result != read_json("imports/extra-platform-leads.json"):
            parser.exit(1, "Platform metadata review differs from the pinned inputs.\n")
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))
