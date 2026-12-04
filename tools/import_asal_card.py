"""Copy Asal's digital business card into the site at team/asal-matin/card/ (noindex).

The card is built in Asal's repo (asalsold/ai-infrastructure-company, foundation/visionzlab/site/asal-card/,
first imported from cb6e9bc, issue #121). Run this after she rebuilds it:

    python3 tools/import_asal_card.py <path-to>/foundation/visionzlab/site/asal-card
    python3 tools/build.py

Only the files the page uses are copied; her print and lock-screen QR images stay in her repo. The card lives under
/team/ because that is the only place personal contact details may appear (CLAUDE.md). /asal/ redirects here
(REDIRECTS in build.py), so the printed QR (https://visionzlab.com/asal?src=qr) keeps working. The page is noindex
and is not in the sitemap or llms files; build.py fails if the noindex is missing.
"""
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEST = ROOT / "team" / "asal-matin" / "card"
CARD_URL = "https://visionzlab.com/team/asal-matin/card/"
FILES = ["index.html", "assets/css/card.css", "assets/img/asal-480.jpg", "assets/img/asal-880.jpg",
         "assets/card/asal-matin.vcf"]
# Her page points canonical and og tags at /asal, which is now a redirect stub: point them at the real page.
PATCHES = [
    ('<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
     '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
     '<meta name="robots" content="noindex, follow">'),
    ('<link rel="canonical" href="https://visionzlab.com/asal">', f'<link rel="canonical" href="{CARD_URL}">'),
    ('<meta property="og:url" content="https://visionzlab.com/asal">', f'<meta property="og:url" content="{CARD_URL}">'),
    ('content="https://visionzlab.com/asal/assets/img/asal-880.jpg"', f'content="{CARD_URL}assets/img/asal-880.jpg"'),
]


def main(src):
    src = pathlib.Path(src)
    html = (src / "index.html").read_text()
    for old, new in PATCHES:
        if html.count(old) != 1:
            raise SystemExit(f"expected exactly one {old!r} in {src / 'index.html'}")
        html = html.replace(old, new)
    if DEST.exists():
        shutil.rmtree(DEST)
    for f in FILES[1:]:
        (DEST / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / f, DEST / f)
    (DEST / "index.html").write_text(html)
    print(f"imported {len(FILES)} files to {DEST.relative_to(ROOT)}/")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
