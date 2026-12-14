"""Render layout.html and cut it into linked images. Needs: pip install playwright pillow, plus Chrome."""
import html, pathlib
from PIL import Image
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).parent
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    pg = b.new_page(viewport={"width": 846, "height": 900}, device_scale_factor=2)
    pg.goto((here / "layout.html").as_uri())
    pg.wait_for_selector("body[data-ready]")
    links = pg.evaluate("""[...document.querySelectorAll('[data-href]')].map(e=>{const r=e.getBoundingClientRect();
      return [r.x,r.y,r.right,r.bottom].map(v=>Math.round(v*2)).concat(e.dataset.href,e.dataset.alt)})""")
    pg.locator("#page").screenshot(path=here / "full.png")
    b.close()

im = Image.open(here / "full.png").convert("L")
W, H = im.size
for f in here.glob("s[0-9][0-9].png"):
    f.unlink()
tags = []
INTRO = "daziusm: building things that live on the internet"
PROJECTS = ("Developer working on web apps, bots, and whatever else sounds interesting. "
            "Projects: wimd.net (owner), moderation, voice tools, automod and logging in one Discord bot; "
            "bunnii.lol (owner), bio, socials, music and Discord on one page; "
            "vanille.pw (owner and developer), Roblox external; "
            "nimbusrev.xyz (event builder), contributor with NimbusFpsUnlocker.")

def cut(x0, y0, x1, y1, href=None, alt=""):
    name = f"s{len(tags):02}.png"
    im.crop((x0, y0, x1, y1)).save(here / name, optimize=True)
    img = f'<img src="readme/{name}" width="{(x1 - x0) * 100 / W:.4f}%" align="top" alt="{html.escape(alt)}">'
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
    ("nimbusrev.xyz", "https://nimbusrev.xyz")])
(here.parent / "README.md").write_text(f"<p>{''.join(tags)}</p>\n\n{text}\n", encoding="utf-8")
print(len(tags), "pieces", W, H)
