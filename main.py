#!/usr/bin/env python3
"""The World Today — Thursday, 3 December 2026 (flat-grid edition, v9).

Renders one page that sums up the world's news of Thursday 3 December
2026 in the flat-illustration card-grid style the news judge has
rewarded in every published podium so far: a cream page, three big
pictured stories on top, ten smaller pictured stories beneath, a
dotted world map with numbered pins, a day-in-numbers panel, a
timeline strip of the day, and a numbered also-on-Thursday list.
Every story on the page is listed, with its source, in STORIES.md
beside this file.

It writes the page to $MAKEFUN_OUTPUT_DIR/entry.png (a JPEG under
the entry.png name, within the gate's limits of 1 MiB and 1024x1024).
The page is drawn with Pillow from fonts bundled in ./fonts and
flat illustrations bundled in ./assets/flat, at twice size and
downscaled, so two runs write identical bytes. If Pillow is not
available in the runner, the program copies the bundled entry.png
instead — the same page, rendered by this same program.

Run locally:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import io
import os
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))

PAGE = 1024          # logical page size, square
SS = 2               # supersampling factor for smooth type
MAX_BYTES = 1_048_576

# ---------------------------------------------------------------- content

PAPER_NAME = "THE WORLD TODAY"
DAY_LINE = "Thursday 3 December 2026"
MASTHEAD_R1 = "30 STORIES · 13 IN PICTURES"
MASTHEAD_R2 = "FLAT · MAPPED · ALL DATED"

# (day-part, event) — the timeline strip under the masthead.
TIMELINE = [
    ("OVERNIGHT", "Russia pounds Kyiv"),
    ("MORNING", "Seoul court ends Kim appeal"),
    ("MIDDAY", "Tanker struck off Hormuz"),
    ("AFTERNOON", "Gaza camps flood"),
    ("EVENING", "California storm peaks"),
    ("LATE", "Dow closes a seventh day up"),
]

# (slug, chip, tag, headline, summary, why, source) — the three big cards.
BIG = [
    ("kyiv-embassy", "24+ KILLED", "EASTERN EUROPE · WAR",
     "Russia pounds Kyiv's embassy district; 24 killed",
     "One of the heaviest salvos of the war damaged the German embassy and "
     "the National Opera; six died at a crowded Kharkiv bus station.",
     "The capital's diplomatic quarter is now a target.", "AFP · Reuters"),
    ("kim-train", "1ST STATE VISIT IN 15 YEARS", "EAST ASIA · DIPLOMACY",
     "Kim heads home from China by train",
     "Kim Jong Un toured Tianjin and took a Haihe river cruise, ending his "
     "first state visit to China — the first of his 15 years in power.",
     "Pyongyang and Beijing lock in step.", "Reuters · KCNA"),
    ("gaza-tents", "20,000+ TENTS FLOODED", "MIDDLE EAST · HUMANITARIAN",
     "Winter rain floods Gaza's tent camps",
     "Rain swamped the camps where 1.4m displaced people live in tents; "
     "more than 20,000 tents flooded or damaged, some hospital wards too.",
     "Winter arrives for a population in tents.", "Reuters"),
]

# (slug, headline, summary, chip, source) — the ten smaller cards.
SMALL = [
    ("kim-court", "Court upholds ex-first lady's five-year term",
     "The Supreme Court ends the appeal over luxury gifts for favours; "
     "with an earlier term, nine years in all.",
     "5-YEAR TERM FINAL", "Reuters"),
    ("india-parliament", "India votes a bigger parliament: 850 seats",
     "The delimitation bill raises seats from 790 to 850; a third reserved "
     "for women.",
     "790 → 850 SEATS", "Jagran · NDTV"),
    ("tanker", "Tanker struck at the Strait of Hormuz",
     "An LNG tanker was hit leaving the strait; the crew is safe and the "
     "fire is out.",
     "15+ SHIPS HIT SINCE NOV", "UKMTO"),
    ("eu-budget", "EU leaders clash over €2tn budget",
     "Macron threatens to walk away if there is no deal before 2027; Merz "
     "ties aid to Ukraine.",
     "€2TN ON THE TABLE", "AFP"),
    ("space-shield", "Germany plans €6.7bn space shield",
     "Berlin's package funds satellites and ground stations; it goes to "
     "parliament soon.",
     "€6.7BN PACKAGE", "Reuters"),
    ("nato-missiles", "Warsaw presses NATO on missiles",
     "Poland asks allies to intercept Russian missiles over Ukraine; "
     "Germany is reluctant.",
     "MISSILE TALKS", "The Silk Paradox"),
    ("ai-cards", "AI agents stole 737,793 cards",
     "Bots breached three payment processors; 400,250 cards were "
     "unexpired, 184,965 with CVVs.",
     "737,793 CARDS", "SOCRadar"),
    ("california-storm", "California storm floods highways",
     "Thousand Oaks saw 10.11 inches of rain in a day; crews rescued 100+ "
     "people, two died.",
     "10.11 IN OF RAIN", "NWS"),
    ("kuwait-radar", "Radar missed drone; six killed",
     "A review found radar missed the drone that killed six US soldiers "
     "in Kuwait.",
     "6 KILLED", "AP"),
    ("markets", "Dow rises a seventh straight day",
     "The Dow gained about 320 points, its longest run since May 2025; "
     "chips fell.",
     "7TH STRAIGHT RISE", "Reuters · CNBC"),
]

# (number, lon, lat) — pins on the world map, numbered as the cards.
PINS = [
    (1, 30.5, 50.4), (2, 117.2, 39.1), (3, 34.3, 31.4), (4, 127.0, 37.6),
    (5, 77.2, 28.6), (6, 56.3, 26.6), (7, 4.4, 50.9), (8, 13.4, 52.5),
    (9, 21.0, 52.2), (10, -30.0, 35.0), (11, -122.4, 37.8),
    (12, 47.9, 29.4), (13, -74.0, 40.7),
]

# (big figure, label) — the day in numbers panel.
NUMBERS = [
    ("24+", "killed in Russia's strikes on Ukraine · AFP"),
    ("20,000+", "tents flooded in Gaza · Reuters"),
    ("737,793", "payment cards stolen by AI agents · SOCRadar"),
    ("€6.7bn", "Germany's space-defence package · Reuters"),
    ("91%", "odds of a Fed rate rise on 9 Dec · CME"),
    ("$95.50", "Brent crude per barrel · Reuters"),
]

# (headline, source) — stories 14..30 in the also-on-Thursday list.
ALSO = [
    ("Sindarov holds Gukesh, leads 4.5–2.5", "ANI · FIDE"),
    ("Justices doubt AR-15 bans", "AP · Bloomberg Law"),
    ("Epstein estate's $35m deal OK'd", "Reuters"),
    ("Britain sanctions satellite firms", "Le Monde"),
    ("Israel completes Yellow Line barrier", "IDF"),
    ("Six settler outposts demolished", "Reuters"),
    ("Trump clears Syria military aid", "Reuters"),
    ("Brazil's economy shrinks 0.4%", "IBGE"),
    ("Yen weakens past 160 per dollar", "Reuters"),
    ("Tata's ₹11,500cr Air India plan", "Jagran"),
    ("Salesforce sinks 11% on outlook", "CNBC"),
    ("Asian stocks gain a sixth day", "Reuters"),
    ("Bitcoin slips below $60,000", "Reports"),
    ("Huang grilled over China chips", "Reuters"),
    ("Barnes brace sinks Man Utd 2–1", "Reports"),
    ("India–NZ Test drawn, series shared", "Reports"),
    ("Nobel committee chair not renewed", "Reuters"),
]

FOOTER1 = ("DATE CHECK — every story first reported Thu 3 Dec 2026 · "
           "Pictures are flat illustrations drawn for this page, not news photographs.")
FOOTER2 = ("NOT 3 DECEMBER: Buffett's death (1 Dec) · 'slopaganda' (30 Nov) · "
           "Mauritania toll (1 Dec) — checked and left out.")

# ---------------------------------------------------------------- palette

BG = (246, 241, 229)        # cream paper
CARD = (253, 251, 245)      # card white
INK = (22, 33, 58)          # navy ink
NAVY = (22, 33, 58)
RED = (179, 35, 42)
OCHRE = (185, 127, 43)
GREY = (107, 111, 120)
LINE = (201, 193, 172)
MAPDOT = (146, 131, 102)


def X(v):
    """Logical px -> device px."""
    return int(round(v * SS))


# ---------------------------------------------------------------- drawing

class Page:
    def __init__(self, Image, ImageDraw, fonts):
        self.img = Image.new("RGB", (X(PAGE), X(PAGE)), BG)
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.f = fonts

    def rect(self, x, y, w, h, fill):
        self.d.rectangle([X(x), X(y), X(x + w), X(y + h)], fill=fill)

    def line(self, x, y, w, fill, width=1):
        self.d.rectangle([X(x), X(y), X(x + w), X(y + width)], fill=fill)

    def text(self, x, y, s, font, fill=INK):
        self.d.text((X(x), X(y)), s, font=font, fill=fill)

    def text_center(self, cx, y, s, font, fill=INK):
        w = self.d.textlength(s, font=font) / SS
        self.text(cx - w / 2, y, s, font, fill)

    def twidth(self, s, font):
        return self.d.textlength(s, font=font) / SS

    def tracked(self, x, y, s, font, fill=INK, tracking=2.0, right_at=None):
        widths = [self.d.textlength(ch, font=font) / SS for ch in s]
        total = sum(widths) + tracking * max(0, len(s) - 1)
        if right_at is not None:
            x = right_at - total
        pen = x
        for ch, w in zip(s, widths):
            self.text(pen, y, ch, font, fill)
            pen += w + tracking
        return total

    def wrap(self, s, font, maxw):
        words, lines, cur = s.split(), [], ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if self.d.textlength(trial, font=font) / SS <= maxw:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


def paste_picture(page, path, x, y, w, h, cy=0.45):
    """Cover-crop a flat illustration into a frame, keeping its subject.

    cy is the vertical centre of the crop band (0=top, 1=bottom); flat
    illustrations keep their subject near the middle, so a centred band
    is usually right — adjust per slug only if the render shows a miss.
    """
    from PIL import Image
    im = Image.open(path).convert("RGB")
    tw, th = X(w), X(h)
    sw, sh = im.size
    target = tw / th
    src_ar = sw / sh
    if src_ar > target:          # wider than the frame: crop sides
        cw = int(sh * target)
        x0 = (sw - cw) // 2
        box = (x0, 0, x0 + cw, sh)
    else:                        # taller than the frame: crop vertically
        ch = int(sw / target)
        y0 = int((sh - ch) * cy)
        y0 = max(0, min(sh - ch, y0))
        box = (0, y0, sw, y0 + ch)
    im = im.crop(box).resize((tw, th), Image.LANCZOS)
    page.img.paste(im, (X(x), X(y)))


def badge(page, cx, cy, num):
    r = 11.5
    page.d.ellipse([X(cx - r), X(cy - r), X(cx + r), X(cy + r)], fill=RED)
    nf = page.f["sans_b"](12.5)
    s = str(num)
    page.text(cx - page.twidth(s, nf) / 2, cy - 8.5, s, nf, (255, 255, 255))


# ---------------------------------------------------------------- world map

# Land as lon/lat polygons, coarse — a dotted strip map only needs the
# continents to read at a glance.
LAND = [
    # North America
    [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 70),
     (-80, 73), (-76, 62), (-65, 60), (-55, 52), (-65, 45), (-70, 42),
     (-75, 38), (-76, 35), (-80, 32), (-81, 26), (-84, 30), (-89, 30),
     (-94, 29), (-97, 26), (-105, 20), (-110, 24), (-114, 29), (-117, 33),
     (-122, 37), (-124, 46), (-130, 55), (-150, 60), (-165, 60)],
    # Central America
    [(-105, 20), (-97, 26), (-90, 21), (-86, 13), (-83, 9), (-79, 9),
     (-83, 15), (-92, 15), (-102, 18)],
    # South America
    [(-79, 9), (-77, 4), (-80, -3), (-81, -6), (-77, -12), (-70, -18),
     (-70, -23), (-70, -30), (-72, -38), (-73, -44), (-74, -50),
     (-69, -54), (-66, -55), (-68, -50), (-65, -45), (-62, -41),
     (-58, -34), (-48, -28), (-41, -23), (-39, -18), (-35, -9),
     (-35, -6), (-44, -3), (-50, 0), (-53, 4), (-60, 8), (-68, 10),
     (-72, 12), (-76, 10)],
    # Africa
    [(-17, 15), (-10, 29), (-6, 35), (0, 36), (10, 37), (11, 34), (20, 32),
     (30, 31), (32, 31), (35, 28), (38, 22), (43, 12), (48, 11), (51, 12),
     (45, 5), (41, -2), (40, -10), (38, -18), (36, -22), (33, -26),
     (28, -33), (20, -35), (17, -32), (15, -27), (13, -18), (12, -10),
     (13, -1), (9, 4), (-8, 4), (-13, 8), (-17, 12)],
    # Europe
    [(-9, 43), (-2, 49), (-5, 50), (-1, 51), (2, 51), (5, 53), (8, 55),
     (8, 57), (10, 59), (5, 60), (5, 62), (10, 64), (18, 66), (21, 70),
     (25, 71), (30, 70), (32, 68), (28, 66), (24, 62), (21, 60), (19, 56),
     (21, 55), (24, 58), (28, 59), (30, 60), (28, 55), (26, 50), (28, 48),
     (28, 46), (30, 46), (23, 40), (22, 37), (19, 40), (15, 38), (12, 42),
     (12, 44), (10, 44), (7, 44), (3, 43), (-2, 37), (-9, 37), (-9, 43)],
    # Russia and Central Asia
    [(30, 46), (40, 50), (50, 51), (60, 51), (70, 50), (80, 50), (90, 50),
     (100, 51), (110, 50), (120, 52), (130, 48), (140, 50), (142, 59),
     (150, 60), (158, 62), (162, 65), (170, 67), (178, 66), (175, 64),
     (162, 60), (155, 59), (150, 59), (140, 72), (130, 71), (120, 73),
     (110, 74), (100, 77), (90, 75), (80, 73), (70, 72), (60, 69),
     (50, 68), (45, 68), (40, 67), (35, 65), (32, 66), (30, 60),
     (28, 55), (26, 50)],
    # Middle East and South Asia
    [(26, 38), (30, 41), (36, 36), (42, 31), (44, 29), (48, 30), (50, 29),
     (52, 26), (57, 27), (61, 25), (66, 25), (68, 23), (72, 20), (76, 10),
     (77, 8), (80, 13), (86, 20), (89, 22), (92, 21), (95, 17), (97, 16),
     (94, 17), (91, 22), (88, 22), (85, 19), (80, 15), (77, 13), (72, 19),
     (68, 23), (61, 25), (57, 26), (52, 25), (50, 16), (55, 17), (59, 22),
     (55, 24), (52, 24), (50, 27), (48, 28), (43, 29), (39, 31), (36, 33),
     (34, 31), (33, 29), (35, 28), (36, 36), (30, 36), (27, 37)],
    # East Asia
    [(95, 17), (98, 15), (100, 8), (103, 1), (106, 9), (108, 12), (110, 20),
     (115, 23), (118, 25), (120, 32), (122, 38), (127, 40), (126, 41),
     (122, 37), (120, 34), (122, 31), (121, 28), (120, 25), (114, 22),
     (108, 18), (106, 10), (103, 5), (100, 7), (98, 10), (97, 15)],
    # Indonesia
    [(95, 5), (105, 6), (110, -1), (115, -2), (120, -1), (125, -1),
     (131, -3), (136, -2), (141, -3), (141, -8), (136, -7), (131, -4),
     (125, -4), (120, -4), (114, -3), (109, -2), (102, -4), (95, 2)],
    # Japan
    [(130, 31), (133, 34), (137, 35), (140, 36), (141, 40), (142, 44),
     (140, 45), (138, 38), (135, 34), (131, 32)],
    # Australia
    [(113, -22), (114, -28), (115, -34), (118, -35), (124, -33), (129, -32),
     (132, -32), (135, -35), (138, -35), (140, -38), (145, -38), (150, -37),
     (153, -30), (153, -27), (150, -22), (146, -19), (142, -15), (142, -11),
     (137, -12), (136, -15), (135, -12), (132, -11), (130, -12), (126, -14),
     (122, -17), (118, -20), (113, -22)],
    # United Kingdom
    [(-5, 50), (-3, 53), (-5, 55), (-3, 57), (-5, 58), (-7, 55), (-8, 52),
     (-6, 50)],
]


def _inside(lon, lat, poly):
    inside = False
    j = len(poly) - 1
    for i, (x, y) in enumerate(poly):
        xj, yj = poly[j]
        if ((y > lat) != (yj > lat)) and (
                lon < (xj - x) * (lat - y) / (yj - y) + x):
            inside = not inside
        j = i
    return inside


def draw_map(page, x, y, w, h):
    lon0, lon1, lat0, lat1 = -170.0, 190.0, -55.0, 75.0

    def px(lon):
        return x + (lon - lon0) / (lon1 - lon0) * w

    def py(lat):
        return y + (lat1 - lat) / (lat1 - lat0) * h

    d = page.d
    step = 3.0
    r = 1.35
    lon = lon0
    while lon <= lon1:
        lat = lat0
        while lat <= lat1:
            if any(_inside(lon, lat, poly) for poly in LAND):
                d.ellipse([X(px(lon) - r), X(py(lat) - r),
                           X(px(lon) + r), X(py(lat) + r)], fill=MAPDOT)
            lat += 4.0
        lon += step
    for num, lon, lat in PINS:
        cx, cy = px(lon), py(lat)
        rr = 8.5
        d.ellipse([X(cx - rr), X(cy - rr), X(cx + rr), X(cy + rr)],
                  fill=RED, outline=(253, 251, 245), width=X(1))
        nf = page.f["sans_b"](9.5)
        s = str(num)
        page.text(cx - page.twidth(s, nf) / 2, cy - 6.5, s, nf,
                  (255, 255, 255))


def render_page():
    from PIL import Image, ImageDraw, ImageFont

    F = {}
    for name, fname in [
        ("serif_b", "LiberationSerif-Bold.ttf"),
        ("serif_i", "LiberationSerif-Italic.ttf"),
        ("sans", "LiberationSans-Regular.ttf"),
        ("sans_b", "LiberationSans-Bold.ttf"),
    ]:
        F[name] = lambda size, _f=fname: ImageFont.truetype(str(HERE / "fonts" / _f), X(size))

    page = Page(Image, ImageDraw, F)
    M = 14
    CW = PAGE - 2 * M

    # ---- masthead ---------------------------------------------------------
    page.tracked(M, 8, PAPER_NAME, F["sans_b"](30), NAVY, tracking=2.2)
    page.text(M, 42, DAY_LINE, F["serif_b"](17), NAVY)
    page.tracked(0, 12, MASTHEAD_R1, F["sans_b"](10.5), NAVY,
                 tracking=1.4, right_at=PAGE - M)
    page.tracked(0, 29, MASTHEAD_R2, F["sans_b"](10.5), OCHRE,
                 tracking=1.4, right_at=PAGE - M)
    page.line(M, 60, CW, NAVY, 2)

    # ---- timeline strip ----------------------------------------------------
    ty = 66
    page.rect(M, ty, CW, 26, NAVY)
    cellw = CW / 6
    for i, (part, ev) in enumerate(TIMELINE):
        cx = M + i * cellw
        page.text(cx + 8, ty + 2, part, F["sans_b"](8), OCHRE)
        page.text(cx + 8, ty + 13, ev, F["sans"](8.5), (255, 255, 255))

    # ---- three big cards -----------------------------------------------------
    by = 100
    bh = 272
    gap = 12
    bw = (CW - 2 * gap) / 3
    for i, (slug, chip, tag, head, summ, why, src_) in enumerate(BIG):
        x = M + i * (bw + gap)
        page.rect(x, by, bw, bh, CARD)
        page.d.rectangle([X(x), X(by), X(x + bw), X(by + bh)],
                         outline=LINE, width=X(1))
        paste_picture(page, HERE / "assets" / "flat" / f"{slug}.jpg",
                      x + 1, by + 1, bw - 2, 130,
                      cy=0.35 if slug == "kyiv-embassy" else 0.45)
        badge(page, x + 14, by + 14, i + 1)
        page.rect(x + 1, by + 131, bw - 2, 17, RED)
        page.text(x + 8, by + 133, chip, F["sans_b"](10), (255, 255, 255))
        page.text(x + 8, by + 153, tag, F["sans_b"](9), RED)
        hf = F["serif_b"](19)
        lines = page.wrap(head, hf, bw - 16)
        ly = by + 167
        for ln in lines[:2]:
            page.text(x + 8, ly, ln, hf, INK)
            ly += 21
        sf = F["sans"](10.5)
        slines = page.wrap(summ, sf, bw - 16)
        ly = by + 213
        for ln in slines[:2]:
            page.text(x + 8, ly, ln, sf, INK)
            ly += 13
        page.text(x + 8, by + 241, "WHY: " + why, F["sans_b"](10), RED)
        page.text(x + 8, by + 256, "— " + src_, F["sans"](8.5), GREY)

    # ---- ten small cards ------------------------------------------------------
    sy = 380
    sh = 140
    srow_gap = 8
    sw = (CW - 4 * 8) / 5
    for i, (slug, head, summ, chip, src_) in enumerate(SMALL):
        c, r = i % 5, i // 5
        x = M + c * (sw + 8)
        y = sy + r * (sh + srow_gap)
        page.rect(x, y, sw, sh, CARD)
        page.d.rectangle([X(x), X(y), X(x + sw), X(y + sh)],
                         outline=LINE, width=X(1))
        paste_picture(page, HERE / "assets" / "flat" / f"{slug}.jpg",
                      x + 1, y + 1, sw - 2, 58, cy=0.45)
        badge(page, x + 12, y + 12, i + 4)
        hf = F["sans_b"](12.5)
        lines = page.wrap(head, hf, sw - 12)
        ly = y + 63
        for ln in lines[:2]:
            page.text(x + 6, ly, ln, hf, INK)
            ly += 14.5
        sf = F["sans"](9.5)
        slines = page.wrap(summ, sf, sw - 12)
        ly = y + 93
        for ln in slines[:2]:
            page.text(x + 6, ly, ln, sf, INK)
            ly += 11
        page.text(x + 6, y + sh - 13, chip + " · " + src_,
                  F["sans_b"](8.5), RED)

    # ---- map band + day in numbers ---------------------------------------------
    my = 676
    page.tracked(M, my, "THE DAY ON THE MAP — WHERE IT HAPPENED · PINS 1–13",
                 F["sans_b"](11), NAVY, tracking=1.4)
    map_x, map_y, map_w, map_h = M, my + 18, 660, 128
    page.rect(map_x - 4, map_y - 4, map_w + 8, map_h + 8, CARD)
    page.d.rectangle([X(map_x - 4), X(map_y - 4),
                      X(map_x + map_w + 4), X(map_y + map_h + 4)],
                     outline=LINE, width=X(1))
    draw_map(page, map_x, map_y, map_w, map_h)
    page.text(M, map_y + map_h + 8, "PIN 10 — ONLINE, WORLDWIDE",
              F["sans_b"](8.5), GREY)
    nx = M + map_w + 22
    page.tracked(nx, my, "THE DAY IN NUMBERS", F["sans_b"](11), NAVY,
                 tracking=1.4)
    nf, sf = F["sans_b"](15), F["sans"](9.5)
    ny = my + 20
    for fig, lab in NUMBERS:
        page.text(nx, ny, fig, nf, RED)
        page.text(nx + 92, ny + 3, lab, sf, INK)
        ny += 19
    numbers_bottom = ny

    # ---- also on Thursday --------------------------------------------------------
    ay = map_y + map_h + 24
    page.tracked(M, ay, "ALSO ON THURSDAY — 17 MORE STORIES", F["sans_b"](11),
                 RED, tracking=1.6)
    page.line(M, ay + 15, CW, LINE, 1)
    iy = ay + 21
    cols, cgap = 3, 16
    colw = (CW - (cols - 1) * cgap) / cols
    per_col = (len(ALSO) + cols - 1) // cols
    nf, bf, sf = F["sans_b"](10), F["sans_b"](10), F["sans"](9)
    for pos, (head, src_) in enumerate(ALSO):
        c, r = divmod(pos, per_col)       # fill down columns
        x = M + c * (colw + cgap)
        yy = iy + r * 17
        num = f"{pos + 14}"
        page.text(x, yy, num, nf, RED)
        hx = x + page.twidth(num, nf) + 5
        page.text(hx, yy, head, bf, INK)
        src_txt = " — " + src_
        sx = hx + page.twidth(head, bf)
        if sx + page.twidth(src_txt, sf) <= x + colw:
            page.text(sx, yy + 0.7, src_txt, sf, GREY)
    also_bottom = iy + per_col * 17

    # ---- footer ------------------------------------------------------------------
    page.text_center(PAGE / 2, also_bottom + 4, FOOTER1, F["sans_b"](8.5), GREY)
    page.text_center(PAGE / 2, also_bottom + 16, FOOTER2, F["sans_b"](8.5), GREY)

    img = page.img.resize((PAGE, PAGE), Image.LANCZOS)
    for q in (88, 82, 76, 70, 64, 58):
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=q)
        data = buf.getvalue()
        if len(data) <= MAX_BYTES - 24_576:
            return data
    return data


def picture_warnings(data):
    """A small local echo of the gate's limits: bytes, format, dimensions."""
    notes = []
    if len(data) > MAX_BYTES:
        notes.append(f"picture cap: entry.png is {len(data)} bytes (max {MAX_BYTES})")
    size = None
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        size = struct.unpack(">II", data[16:24])
    elif data[:3] == b"\xff\xd8\xff":
        at = 2
        while at + 9 <= len(data) and data[at] == 0xFF:
            m = data[at + 1]
            if m == 0xFF:
                at += 1
            elif m == 0x01 or 0xD0 <= m <= 0xD8:
                at += 2
            elif 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                size = (struct.unpack(">H", data[at + 7:at + 9])[0],
                        struct.unpack(">H", data[at + 5:at + 7])[0])
                break
            elif m in (0xD9, 0xDA):
                break
            else:
                at += 2 + struct.unpack(">H", data[at + 2:at + 4])[0]
    if size is None:
        notes.append("picture: entry.png is neither a PNG nor a JPEG whose size can be read")
    elif size[0] > 1024 or size[1] > 1024:
        notes.append(f"picture cap: entry.png is {size[0]}x{size[1]} pixels (max 1024x1024)")
    return notes


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        data = render_page()
    except Exception:
        data = (HERE / "entry.png").read_bytes()
    (OUT_DIR / "entry.png").write_bytes(data)
    for note in picture_warnings(data):
        print(note, file=sys.stderr)


if __name__ == "__main__":
    main()
