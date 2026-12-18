"""Render layout.html and cut it into linked images. Needs: pip install playwright pillow, plus Chrome."""
import hashlib, html, pathlib
from PIL import Image
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).parent
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    pg = b.new_page(viewport={"width": 846, "height": 900}, device_scale_factor=2)
    for theme in ("dark", "light"):
        pg.goto("about:blank")  # a hash-only change would not reload the page
        pg.goto((here / "layout.html").as_uri() + f"#{theme}")
        pg.wait_for_selector("body[data-ready]")
        pg.locator("#page").screenshot(path=here / f"full-{theme}.png")
    links = pg.evaluate("""[...document.querySelectorAll('[data-href]')].map(e=>{const r=e.getBoundingClientRect();
      return [r.x,r.y,r.right,r.bottom].map(v=>Math.round(v*2)).concat(e.dataset.href,e.dataset.alt)})""")
    b.close()

ims = {"s": Image.open(here / "full-light.png").convert("L"), "d": Image.open(here / "full-dark.png").convert("L")}
W, H = ims["s"].size
assert ims["d"].size == (W, H)
for f in here.glob("[sd][0-9][0-9]*.png"):
    f.unlink()
# The dark version is light ink on transparency, so it takes on whichever dark background GitHub shows.
BLACK, WHITE, INK = 24, 235, (240, 246, 252)  # layout background, layout white, GitHub's light text
alpha = ims["d"].point(lambda v: max(0, min(255, round((v - BLACK) * 255 / (WHITE - BLACK)))))
ims["d"] = Image.new("RGBA", (W, H), INK + (0,))
ims["d"].putalpha(alpha)
tags = []
INTRO = "daziusm: building things that live on the internet"
PROJECTS = ("Developer working on web apps, bots, and whatever else sounds interesting. "
            "Projects: wimd.net (owner), moderation, voice tools, automod and logging in one Discord bot; "
            "bunnii.lol (owner), bio, socials, music and Discord on one page; "
            "vanille.pw (owner and developer), Roblox external; "
            "chronorev.com (event builder), contributor with ChronoFPSUnlocker.")

def cut(x0, y0, x1, y1, href=None, alt=""):
    name = {}
    for prefix, im in ims.items():
        piece = im.crop((x0, y0, x1, y1))
        # GitHub caches images by URL, so changed pictures need new names or old and new pieces mix
        digest = hashlib.sha1(repr(piece.size).encode() + piece.tobytes()).hexdigest()[:8]
        name[prefix] = f"{prefix}{len(tags):02}-{digest}.png"
        piece.save(here / name[prefix], optimize=True)
    img = f'<picture><source media="(prefers-color-scheme: dark)" srcset="readme/{name["d"]}"><img src="readme/{name["s"]}" width="{(x1 - x0) * 100 / W:.4f}%" align="top" alt="{html.escape(alt)}"></picture>'
    # every piece is linked: GitHub would otherwise link it to the raw image file
    tags.append(f'<a href="{href or "https://github.com/Daziusm"}">{img}</a>')

# Cut on 8-image-pixel (4 CSS px) steps so seams stay sharp at 125% and 150% display scaling.
snap = lambda v: round(v / 8) * 8
rows = {}
for l in links:
    rows.setdefault((snap(l[1]), snap(l[3])), []).append(l)
y = 0
for (y0, y1), row in sorted(rows.items()):
    assert y0 >= y, "linked rows overlap"
    if y0 > y:
        cut(0, y, W, y0, alt=INTRO if y == 0 else PROJECTS)
    # each link also takes its share of the page margin: fewer pieces, fewer seams
    row.sort()
    xs = [0] + [snap(l[0]) for l in row[1:]] + [W]
    for l, x0, x1 in zip(row, xs, xs[1:]):
        cut(x0, y0, x1, y1, l[4], l[5])
    y = y1
cut(0, y, W, H)

# no whitespace between pieces, or gaps appear
text = " · ".join(f"[{t}]({u})" for t, u in [
    ("website", "https://daziusm.com"), ("wimd.net", "https://wimd.net"),
    ("bunnii.lol", "https://bunnii.lol"), ("vanille.pw", "https://vanille.pw"),
    ("chronorev.com", "https://www.chronorev.com")])
(here.parent / "README.md").write_text(f"<p>{''.join(tags)}</p>\n\n{text}\n", encoding="utf-8")
print(len(tags), "pieces", W, H)
