"""Package a fresh offline site under its release version."""

import os
from filecmp import cmp
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from tools._shared.catalog import ROOT
from tools._shared.site import build


def package(releases):
    releases.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=releases) as temporary:
        site = Path(temporary) / "dist"
        build(site)
        version = (site / "VERSION").read_text(encoding="utf-8").strip()
        archive = Path(temporary) / f"retro-system-mapper-{version}.zip"
        with ZipFile(archive, "w") as bundle:
            for path in sorted(site.rglob("*")):
                if path.is_file():
                    # Stable entry order and timestamps keep repeated releases comparable.
                    entry = ZipInfo(path.relative_to(site).as_posix())
                    entry.create_system = 3
                    entry.external_attr = 0o100644 << 16
                    bundle.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)
        destination = releases / archive.name
        try:
            os.link(archive, destination)
        except FileExistsError:
            if not cmp(archive, destination, shallow=False):
                raise SystemExit(
                    f"{destination.name} already contains a different build. Bump VERSION for this release."
                )
        return destination


if __name__ == "__main__":
    print(package(ROOT / "releases"))
