"""Check local guide links and the files that Pages serves under a project path."""
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from tools._shared.catalog import ROOT


class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "src") and value:
                self.links.append(value)


def check(source, links, base):
    errors = []
    for link in links:
        url = urlsplit(link)
        if url.scheme or url.netloc or not url.path:
            continue
        target = (source.parent / unquote(url.path)).resolve()
        if url.path.startswith("/") or not target.is_relative_to(base) or not target.exists():
            errors.append(f"{source.relative_to(ROOT)} links to {link}")
    return errors


def main():
    site = ROOT / "dist"
    errors = []
    if not (site / "index.html").is_file():
        raise SystemExit("Build the site before checking links.")
    for page in site.glob("*.html"):
        parser = PageLinks()
        parser.feed(page.read_text(encoding="utf-8"))
        errors.extend(check(page, parser.links, site))
    guides = [ROOT / "README.md"]
    for directory in ("docs", "maintainer", "data"):
        guides.extend((ROOT / directory).rglob("*.md"))
    for guide in guides:
        links = re.findall(r"\]\(([^()\s]+)\)", guide.read_text(encoding="utf-8"))
        errors.extend(check(guide, links, ROOT))
    if errors:
        raise SystemExit("\n".join(sorted(set(errors))))
    print(f"Checked local file links in {len(guides)} guides and {len(list(site.glob('*.html')))} pages.")


if __name__ == "__main__":
    main()
