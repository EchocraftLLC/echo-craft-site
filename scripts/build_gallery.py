#!/usr/bin/env python3
"""Prepare portfolio photos, rebuild images/gallery.json and the category pages.

Run automatically by .github/workflows/gallery.yml whenever photos are pushed.
For each category folder in images/:
  - resizes any JPEG/PNG/WebP wider/taller than MAX_EDGE (EXIF kept)
  - lists every photo EXCEPT the six featured slots (<category>-01 .. -06),
    which are edited from the admin page.
The home page has its own photos in images/home/.
It also writes portrait.html, fashion.html, event.html, maternity.html and sports.html,
each showing every photo in its folder, uncropped (see FIRST and LAST for the order).
family.html and branding.html use the same layout with hand-picked portrait photos.
Photo descriptions live in scripts/alt_text.json, and page words in scripts/service_text.json.

Teams and events live in scripts/groups.json. Sports and Event are split into those groups, and a
group with a "page" also gets its own page (lafayette-leopards.html, artsquest.html). To add one:
  1. put the photos in images/sports/ or images/event/ with the next free numbers
  2. add an entry to groups.json, listing photo numbers such as "76-90"
  3. for a group with a "page", add that page to sitemap.xml
A part with no photos is left out until it has some. Photos in no group show under the category's
"other" heading, so nothing is ever hidden.
"""
import json
import os
import re
from html import escape
from PIL import Image, ImageOps

CATEGORIES = ["portrait", "fashion", "event", "maternity", "sports"]
MAX_EDGE = 1800
EXTS = (".jpg", ".jpeg", ".png", ".webp")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "images")
SITE = os.path.join(HERE, "..")

PAGES = {
    "portrait": ("Portrait", "Branding & personal sessions",
                 "Portraits that give you room to look like yourself: personal sessions, family and couples, and business and branding photos."),
    "fashion": ("Fashion", "Runway & editorial",
                "Runway coverage, editorial work, and styled shoots, photographed on the move."),
    "event": ("Event", "Festivals & live coverage",
              "Festivals, concerts, and live events covered on a press badge across Pennsylvania."),
    "maternity": ("Maternity", "Expecting & bump sessions",
                  "Maternity and bump sessions that celebrate this stretch of your family's story."),
    "sports": ("Sports", "Athlete portraits & game day",
               "Athlete portraits, team media days, and game-day coverage for football, soccer, basketball, and more."),
}

CTAS = {
    "portrait": "Book a portrait session",
    "fashion": "Book a fashion session",
    "event": "Book event coverage",
    "maternity": "Book a maternity session",
    "sports": "Book a sports session",
}

# Order of a page: FIRST, then everything else (new uploads land here), then LAST.
# Portrait keeps its holiday sessions at the end so the page works all year.
FIRST = {"portrait": ["portrait-02", "portrait-15", "portrait-07", "portrait-13"]}
LAST = {"portrait": ["portrait-03", "portrait-01", "portrait-10", "portrait-08", "portrait-04",
                     "portrait-12", "portrait-05", "portrait-06", "portrait-09", "portrait-11"]}


def page_order(cat, files):
    first, last = FIRST.get(cat, []), LAST.get(cat, [])
    stem = lambda f: os.path.splitext(f)[0]

    def key(f):
        s = stem(f)
        if s in first:
            return (0, first.index(s))
        if s in last:
            return (2, last.index(s))
        return (1, 0)
    return sorted(files, key=key)


def shape(cat, filename):
    """Width and height as displayed, so the page can lay photos out without cropping them."""
    with Image.open(os.path.join(ROOT, cat, filename)) as im:
        w, h = im.size
        if im.getexif().get(0x0112, 1) in (5, 6, 7, 8):
            w, h = h, w
    return w, h


PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title}</title>
  <meta name="description" content="{description}" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="{title}" />
  <meta property="og:description" content="{description}" />
  <meta property="og:url" content="https://echocraftllc.com/{cat}.html" />
  <meta property="og:image" content="https://echocraftllc.com/images/og-image.jpg" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{title}" />
  <meta name="twitter:description" content="{description}" />
  <meta name="twitter:image" content="https://echocraftllc.com/images/og-image.jpg" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Instrument+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <link rel="canonical" href="https://echocraftllc.com/{cat}.html" />
  <link rel="stylesheet" href="css/style.css?v=20270101" />
  <script src="js/mood.js?v=20270101"></script>
  <script src="js/look.js?v=20261231" defer></script>
  <link rel="icon" type="image/png" href="images/logo-icon.png" />
  <link rel="apple-touch-icon" href="images/logo.png" />
</head>
<body class="gallery-dark">

  <!-- GENERATED by scripts/build_gallery.py - do not edit by hand; changes are overwritten. -->
  <header class="site-header">
    <a href="index.html" class="site-header__mark">
      <img src="images/logo-icon.png" alt="Echocraft" class="site-header__logo" />
      <span class="site-header__wordmark">Echocraft</span>
    </a>
    <nav class="site-nav" id="site-nav">
      <a href="index.html">Home</a>
      <div class="nav-drop">
        <a href="portfolio.html" class="nav-drop__toggle" aria-haspopup="true" aria-expanded="false" aria-current="page">Portfolio</a>
        <div class="nav-drop__menu">
          <a href="portrait.html"{cur_portrait}>Portrait</a>
          <a href="fashion.html"{cur_fashion}>Fashion</a>
          <a href="event.html"{cur_event}>Event</a>
          <a href="maternity.html"{cur_maternity}>Maternity</a>
          <a href="sports.html"{cur_sports}>Sports</a>
          <a href="portfolio.html" class="nav-drop__all">See all portfolios</a>
        </div>
      </div>
      <a href="about.html">About</a>
      <a href="pricing.html">Pricing</a>
      <a href="book.html" class="nav-book">Book a session</a>
    </nav>
    <button class="nav-toggle" aria-label="Toggle menu" aria-expanded="false"><span></span></button>
  </header>

  <section class="section section--tight" style="padding-bottom: 2rem;">
    <div class="gallery-page-head">
      <h1>{heading}</h1>
      <p class="section-intro">{blurb}</p>
      <ul class="category-chips">
{chips}
      </ul>
    </div>
  </section>

  <section class="section" style="padding-top: 0;">
{gallery}
{details}
    <p class="gallery-page-cta"><a href="book.html#{book}" class="btn">{cta}</a></p>
  </section>

  <footer class="site-footer">
    <a href="index.html"><img src="images/logo.png" alt="Echocraft — Photography" class="site-footer__logo" /></a>
    <span>&copy; <span id="year"></span> Echocraft. Traveling across Pennsylvania.</span>
    <span class="footer-contact"><a href="mailto:hello@echocraftllc.com">hello@echocraftllc.com</a></span>
    <div class="footer-links">
      <a href="index.html">Home</a>
      <a href="book.html">Book a session</a>
      <a href="https://www.instagram.com/echocraftphotography/" target="_blank" rel="noopener">Instagram</a>
      <a href="https://www.facebook.com/profile.php?id=61579281398765" target="_blank" rel="noopener">Facebook</a>
      <a href="https://maps.app.goo.gl/FPP3pvTbY5tR8j519" target="_blank" rel="noopener">Google</a>
      <a href="https://g.page/r/CVJPwIiCPM7RECE/review" target="_blank" rel="noopener">Leave a review</a>
      <a href="areas.html">Service areas</a>
      <a href="prep-guide.html">Prep guide</a>
      <a href="mini-sessions.html">Mini sessions</a>
      <a href="press.html">Press kit</a>
      <a href="privacy.html">Privacy &amp; terms</a>
      <a href="cue/" class="nav-cta">For Photographers</a>
    </div>
  </footer>

  <script>document.getElementById("year").textContent = new Date().getFullYear();</script>
  <script src="js/cue-switch.js"></script>
  <script src="js/main.js?v=20261217"></script>
</body>
</html>
"""


def details(text):
    """The words under the photos: what a session includes, links, a client quote and questions."""
    q = lambda s: escape(s, quote=False)
    out = ['    <div class="service-details">']
    for heading, body in text["sections"]:
        out.append(f"      <div>\n        <h2>{q(heading)}</h2>\n        <p>{q(body)}</p>\n      </div>")
    for question, answer in text["questions"]:
        out.append(f"      <div>\n        <h3>{q(question)}</h3>\n        <p>{q(answer)}</p>\n      </div>")
    if "quote" in text:
        words, name = text["quote"]
        out.append(f'      <blockquote class="testimonial">\n        <p class="testimonial__quote">{q(words)}</p>\n'
                   f'        <p class="testimonial__name">— {q(name)}</p>\n      </blockquote>')
    links = [("pricing.html", "Full pricing"), ("areas.html", "Service areas")] + [tuple(l) for l in text["links"]]
    out.append('      <p class="service-details__links">' + " ".join(
        f'<a href="{href}">{q(name)}</a>' for href, name in links) + "</p>")
    out.append("    </div>")
    return "\n".join(out)


def figure(cat, f, alts, n):
    stem = os.path.splitext(f)[0]
    alt = alts.get(stem) or f"{PAGES[cat][0]} photography by Echocraft, photo {n}"
    w, h = shape(cat, f)
    return (
        '      <figure class="gallery-item" style="--ratio: {r}"><img width="{w}" height="{h}" src="images/{c}/{f}" srcset="images/thumbs/{c}/{t}.jpg 800w, images/{c}/{f} 1600w" sizes="{s}" alt="{a}" loading="lazy" decoding="async" /></figure>'.format(
            c=cat, f=f, t=stem, w=w, h=h, r=round(w / h, 4),
            s="(max-width: 720px) 100vw, 50vw" if w > h else "(max-width: 720px) 50vw, 33vw", a=escape(alt, quote=True)))


def grid(cat, files, alts):
    figures = "\n".join(figure(cat, f, alts, i) for i, f in enumerate(files, 1))
    return f'    <div class="gallery">\n{figures}\n    </div>'


def pick(cat, spec, files):
    """Turn "1-3, 7" into that category's file names, in that order. Missing photos are skipped."""
    by_num = {int(m.group(1)): f for f in files if (m := re.match(rf"{cat}-(\d+)\.", f, re.I))}
    nums = []
    for part in filter(None, (p.strip() for p in spec.split(","))):
        a, _, b = part.partition("-")
        nums += range(int(a), int(b or a) + 1)
    return [by_num[n] for n in nums if n in by_num]


def load_groups(cat, groups, files):
    """The category's groups with their photos filled in, leaving out any without photos."""
    out = []
    for g in groups[cat]["groups"]:
        parts = [dict(p, files=pick(cat, p["photos"], files)) for p in g["parts"]]
        parts = [p for p in parts if p["files"]]
        if parts:
            out.append(dict(g, parts=parts, files=[f for p in parts for f in p["files"]]))
    return out


def group_head(tag, name, where, text, story=None):
    q = lambda s: escape(s, quote=False)
    place = f'\n      <p class="group-head__where">{q(where)}</p>' if where else ""
    words = f"\n      <p>{q(text)}</p>" if text else ""
    more = f'\n      <p class="story-link"><a href="{story[0]}">{q(story[1])} &rarr;</a></p>' if story else ""
    return f'    <div class="group-head">\n      <{tag}>{q(name)}</{tag}>{place}{words}{more}\n    </div>'


def jump_links(items):
    links = "\n".join(f'      <li><a href="#{i}">{escape(n, quote=False)}</a></li>' for i, n in items)
    return f'    <ul class="group-jump">\n{links}\n    </ul>'


def category_sections(cat, groups, conf, files, alts):
    """Sports and Event: one section per team or place, then every photo that is in no group."""
    used = {f for g in groups for f in g["files"]}
    rest = [f for f in files if f not in used]
    blocks, jumps = [], []
    for g in groups:
        shown = pick(cat, g["highlights"], files) if g.get("page") else g["files"]
        block = [f'    <section class="group" id="{g["id"]}">',
                 group_head("h2", g["name"], g.get("where"), g["text"]), grid(cat, shown, alts)]
        if g.get("page"):
            links = "".join(f'<a href="{g["page"]}.html#{p["id"]}">{escape(p["name"], quote=False)}</a>' for p in g["parts"])
            block.append(f'    <p class="group-parts">{links}</p>')
            block.append(f'    <p class="group-more"><a href="{g["page"]}.html" class="btn btn--ghost">'
                         f'See all {len(g["files"])} photos</a></p>')
        blocks.append("\n".join(block + ["    </section>"]))
        jumps.append((g["id"], g["name"]))
    if rest:
        other = conf["other"]
        blocks.append("\n".join([f'    <section class="group" id="{other["id"]}">',
                                 group_head("h2", other["name"], None, other["text"]), grid(cat, rest, alts), "    </section>"]))
        jumps.append((other["id"], other["name"]))
    return "\n".join([jump_links(jumps)] + blocks)


def group_sections(cat, group, alts):
    """A team's or place's own page: one section per part, such as Musikfest."""
    blocks = [jump_links([(p["id"], p["name"]) for p in group["parts"]])]
    for p in group["parts"]:
        blocks.append("\n".join([f'    <section class="group" id="{p["id"]}">',
                                 group_head("h2", p["name"], p.get("where"), p["text"], p.get("story")), grid(cat, p["files"], alts), "    </section>"]))
    blocks.append(f'    <p class="group-note">{escape(group["note"], quote=False)}</p>')
    return "\n".join(blocks)


def update_portfolio(groups):
    """Cards on portfolio.html for every group that has its own page."""
    path = os.path.join(SITE, "portfolio.html")
    with open(path) as fh:
        html = fh.read()
    cards = []
    for cat, g in groups:
        if not g.get("page"):
            continue
        cover = os.path.splitext(pick(cat, g["cover"], g["files"])[0])[0]
        cards.append(f'      <a class="portfolio-card" href="{g["page"]}.html">\n'
                     f'        <img src="images/thumbs/{cat}/{cover}.jpg" alt="" loading="lazy" />\n'
                     f'        <div class="portfolio-card__text"><h3>{escape(g["name"], quote=False)}</h3>'
                     f'<span>{escape(", ".join(p["name"] for p in g["parts"]), quote=False)}</span></div>\n      </a>')
    start, end = "<!-- GROUPS:START -->", "<!-- GROUPS:END -->"
    a, b = html.index(start) + len(start), html.index(end)
    with open(path, "w") as fh:
        fh.write(html[:a] + "\n" + "\n".join(cards) + "\n      " + html[b:])


def build_page(page, files, alts, text, cat=None, gallery=None):
    """page is the file to write; cat is the photo folder, when it differs (family, branding, teams)."""
    cat = cat or page
    blurb = text.get("intro") or PAGES[page][2]
    chips = "\n".join(
        '        <li><a href="{c}.html"{cur}>{l}</a></li>'.format(
            c=c, l=PAGES[c][0], cur=' aria-current="page"' if c == page else ' aria-current="true"' if c == text.get("book") else "")
        for c in PAGES
    )
    cur = {f"cur_{c}": (' aria-current="page"' if c == page else "") for c in PAGES}
    html = PAGE.format(cat=page, book=text.get("book") or page, blurb=escape(blurb, quote=True),
                       title=escape(text["title"], quote=True),
                       description=escape(text["description"], quote=True), heading=escape(text["heading"]),
                       details=details(text) if "sections" in text else "",
                       cta=text.get("cta") or CTAS[page], chips=chips, gallery=gallery or grid(cat, files, alts), **cur)
    with open(os.path.join(SITE, f"{page}.html"), "w") as fh:
        fh.write(html)


THUMB_W = 800


def make_thumb(cat, filename):
    """Write images/thumbs/<cat>/<name>.jpg (800px wide) used for fast grids."""
    src = os.path.join(ROOT, cat, filename)
    out_dir = os.path.join(ROOT, "thumbs", cat)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, os.path.splitext(filename)[0] + ".jpg")
    im = Image.open(src)
    im = ImageOps.exif_transpose(im).convert("RGB")
    if im.width > THUMB_W:
        im = im.resize((THUMB_W, round(im.height * THUMB_W / im.width)), Image.LANCZOS)
    im.save(out, "JPEG", quality=76, optimize=True, progressive=True)


def optimize(path):
    im = Image.open(path)
    if max(im.size) <= MAX_EDGE:
        return
    exif, icc = im.info.get("exif"), im.info.get("icc_profile")
    im = ImageOps.exif_transpose(im)
    im.thumbnail((MAX_EDGE, MAX_EDGE), Image.LANCZOS)
    kw = {}
    if path.lower().endswith((".jpg", ".jpeg")):
        kw = dict(quality=80, optimize=True, progressive=True)
        if exif:
            kw["exif"] = exif
        im = im.convert("RGB")
    if icc:
        kw["icc_profile"] = icc
    im.save(path, **kw)
    print("resized", path)


def main():
    manifest = {}
    with open(os.path.join(HERE, "alt_text.json")) as fh:
        alts = json.load(fh)
    with open(os.path.join(HERE, "service_text.json")) as fh:
        texts = json.load(fh)
    with open(os.path.join(HERE, "groups.json")) as fh:
        groups = json.load(fh)
    built = []
    for cat in CATEGORIES:
        folder = os.path.join(ROOT, cat)
        files = sorted(f for f in os.listdir(folder) if f.lower().endswith(EXTS)) if os.path.isdir(folder) else []
        extras = []
        for f in files:
            optimize(os.path.join(folder, f))
            make_thumb(cat, f)
            if re.fullmatch(rf"{cat}-0[1-6]\.\w+", f, re.I):
                continue  # featured slot, already on the page
            extras.append(f)
        manifest[cat] = extras
        files = page_order(cat, files)
        if cat in groups:
            found = load_groups(cat, groups, files)
            build_page(cat, files, alts, texts[cat],
                       gallery=category_sections(cat, found, groups[cat], files, alts))
            for g in found:
                built.append((cat, g))
                if g.get("page"):
                    build_page(g["page"], g["files"], alts, dict(g["page_text"], intro=g["text"], book=cat),
                               cat=cat, gallery=group_sections(cat, g, alts))
        else:
            build_page(cat, files, alts, texts[cat])
        if cat == "portrait":
            by_stem = {os.path.splitext(f)[0]: f for f in files}
            for page in ("family", "branding"):
                picks = [by_stem[s] for s in texts[page]["photos"] if s in by_stem]
                build_page(page, picks, alts, texts[page], cat="portrait")
    update_portfolio(sorted(built, key=lambda b: b[0] != "sports"))  # sports leads the site
    out = os.path.join(ROOT, "gallery.json")
    with open(out, "w") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")
    print({k: len(v) for k, v in manifest.items()})


if __name__ == "__main__":
    main()
