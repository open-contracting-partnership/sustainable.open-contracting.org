"""
List the static files in the built sites' /assets/ that nothing uses, and exit with 1 if any.

    uv run scripts/check_files.py

Build the sites with scripts/build.sh first. A file is used if any site's built pages or stylesheets link to it, or if
a template refers to it (like analytics.js, which only production builds link to).
"""

import re
import sys
import urllib.parse
from pathlib import Path

from check_links import DOMAINS, SITE

ROOT = Path(__file__).resolve().parent.parent
# A path in /assets/, or a URL on one of the sites' domains, like a social media image.
ASSET = re.compile(
    r"""(?:src|href|content)=["'](?:https://(?:sustainable|sostenibilidad|achatdurable)\.open-contracting\.org)?(/assets/[^"'#?]+)"""
)


def stylesheet_references(site):
    """Yield the paths of the files that a built site's stylesheets refer to, including their sourcemaps."""
    for css in (site / "assets").rglob("*.css"):
        stylesheet = "/" + str(css.relative_to(site))
        text = css.read_text()
        for match in [*re.findall(r"url\(([^)]+)\)", text), *re.findall(r"sourceMappingURL=(\S+)", text)]:
            url = match.strip("\"'")
            if not url.startswith(("data:", "http", "#")):
                yield urllib.parse.urljoin(stylesheet, url)


def main():
    # Templates' references count, like analytics.js, which only production builds use.
    used = {ref for path in ROOT.glob("_[il]*/*.html") for ref in ASSET.findall(path.read_text())}
    files = set()
    for lang in DOMAINS.values():
        site = SITE / lang
        used.update(
            urllib.parse.unquote(ref) for page in site.rglob("*.html") for ref in ASSET.findall(page.read_text())
        )
        used.update(stylesheet_references(site))
        files.update("/" + str(path.relative_to(site)) for path in (site / "assets").rglob("*") if path.is_file())

    problems = [f"_site: {path} isn't used by any site" for path in sorted(files - used)]
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
