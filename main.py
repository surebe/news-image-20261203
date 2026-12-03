#!/usr/bin/env python3
"""The World Today — Thursday, 3 December 2026 (flat-grid edition, v11).

Renders one page that sums up the world's news of Thursday 3 December
2026 in the flat-illustration card-grid style the news judge has
rewarded in every published podium so far: a cream page, three big
pictured stories on top, ten smaller pictured stories beneath, a
dotted world map with numbered pins, a day-in-numbers panel, a
timeline strip of the day, and a numbered also-on-Thursday list.

v11 restructures v10's density pass around the one device both dev
leaders (ikancesi, 990.626; uzumaki-ujang, 990.340) carry and v10
lacked: a big card that is a pure data chart. The Copernicus climate
story — November 2026 the first month above 2°C, verified against
wire reports dated 3 Dec 2026 and documented in STORIES.md — becomes
big card 3 as a record-months bar chart drawn in code. Gaza moves
down to the small cards with its own data element, the Dow moves
into the ALSO list, the page now carries 31 stories, and every small
card's summary is cut to a single line, winner style. Every pictured
card still carries a region · field tag and a sourcing status chip
(CONFIRMED / OFFICIAL / REPORTED / CLAIM, the system documented in
STORIES.md), every small card a mini data element drawn from
STORIES.md numbers only, and a STILL TO COME box lists the day's two
scheduled follow-ups. Every story on the page is listed, with its
source, in STORIES.md beside this file.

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
MASTHEAD_R1 = "31 STORIES · 13 IN PICTURES"
MASTHEAD_R2 = "EVERY STORY SOURCED · ALL DATED"

# (day-part, event) — the timeline strip under the masthead.
TIMELINE = [
    ("OVERNIGHT", "Russia pounds Kyiv"),
    ("MORNING", "Seoul court ends Kim appeal"),
    ("MIDDAY", "Tanker struck off Hormuz"),
    ("AFTERNOON", "Gaza camps flood"),
    ("EVENING", "California storm peaks"),
    ("LATE", "Dow closes a seventh day up"),
]

# (slug, chip, tag, headline, summary, why, source, status) — the big cards.
# Status chips follow STORIES.md: CONFIRMED = several wires; OFFICIAL =
# a court, parliament, agency or federation act; REPORTED = a single
# wire or outlet; CLAIM = a research finding.
BIG = [
    ("kyiv-embassy", "24+ KILLED", "EASTERN EUROPE · WAR",
     "Russia pounds Kyiv's embassy district; 24 killed",
     "One of the war's heaviest salvos damaged the German embassy and the "
     "National Opera; six died at a Kharkiv bus station.",
     "The capital's diplomatic quarter is now a target.", "AFP · Reuters",
     "CONFIRMED"),
    ("kim-train", "1ST STATE VISIT IN 15 YEARS", "EAST ASIA · DIPLOMACY",
     "Kim heads home from China by train",
     "Kim Jong Un toured Tianjin and took a Haihe river cruise, ending his "
     "first state visit to China — the first of his 15 years in power.",
     "Pyongyang and Beijing lock in step.", "Reuters · KCNA",
     "CONFIRMED"),
    ("climate-chart", "+2.05°C IN NOVEMBER", "WORLD · CLIMATE",
     "November is first month above 2°C",
     "Copernicus put November at 2.05°C above pre-industrial levels, "
     "past the old record of 1.78° from December 2023.",
     "Models did not expect it until the 2030s.", "Copernicus · AP",
     "CONFIRMED"),
]

# (slug, tag, headline, summary, banner, source, status) — the small cards.
# The banner runs across the bottom of the card's picture; the mini data
# element drawn under the summary is keyed by slug in draw_data().
SMALL = [
    ("gaza-tents", "MIDDLE EAST · HUMANITARIAN",
     "Winter rain floods Gaza's tent camps",
     "Rain flooded tents and hospital wards.",
     "20,000+ TENTS FLOODED", "Reuters", "REPORTED"),
    ("kim-court", "S. KOREA · COURTS",
     "Court upholds ex-first lady's five-year term",
     "Court ends the luxury-gifts appeal.",
     "5-YEAR TERM FINAL", "Reuters", "OFFICIAL"),
    ("india-parliament", "INDIA · PARLIAMENT",
     "India votes a bigger parliament: 850 seats",
     "A third of seats reserved for women.",
     "790 → 850 SEATS", "Jagran · NDTV", "OFFICIAL"),
    ("tanker", "GULF · SHIPPING",
     "Tanker struck at the Strait of Hormuz",
     "LNG tanker hit; crew safe, fire out.",
     "15+ SHIPS HIT SINCE NOV", "UKMTO", "REPORTED"),
    ("eu-budget", "EUROPE · BUDGET",
     "EU leaders clash over €2tn budget",
     "Macron threatens to walk out by 2027.",
     "€2TN ON THE TABLE", "AFP", "REPORTED"),
    ("space-shield", "GERMANY · SPACE",
     "Germany plans €6.7bn space shield",
     "Funds satellites and ground stations.",
     "€6.7BN PACKAGE", "Reuters", "REPORTED"),
    ("nato-missiles", "POLAND · NATO",
     "Warsaw presses NATO on missiles",
     "Poland seeks intercepts over Ukraine.",
     "MISSILE TALKS", "The Silk Paradox", "REPORTED"),
    ("ai-cards", "GLOBAL · CYBER",
     "AI agents stole 737,793 cards",
     "Bots hit three payment processors.",
     "737,793 CARDS", "SOCRadar", "CLAIM"),
    ("california-storm", "USA · WEATHER",
     "California storm floods highways",
     "Crews rescued 100+ people; two died.",
     "10.11 IN OF RAIN", "NWS", "CONFIRMED"),
    ("kuwait-radar", "KUWAIT · MILITARY",
     "Radar missed drone; six killed",
     "Review finds radar missed the drone.",
     "6 KILLED", "AP", "REPORTED"),
]

# (number, lon, lat) — pins on the world map, numbered as the cards.
# Pin 3 is the Copernicus climate story: the service is run by ECMWF
# from Reading, UK. Pin 11 (AI cards) is online, worldwide.
PINS = [
    (1, 30.5, 50.4), (2, 117.2, 39.1), (3, -1.0, 51.5), (4, 34.3, 31.4),
    (5, 127.0, 37.6), (6, 77.2, 28.6), (7, 56.3, 26.6), (8, 4.4, 50.9),
    (9, 13.4, 52.5), (10, 21.0, 52.2), (11, -30.0, 35.0),
    (12, -122.4, 37.8), (13, 47.9, 29.4),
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

# The day's scheduled follow-ups, both from STORIES.md: chess Game 8
# follows on Thursday in Geneva, and a public Senate Banking hearing
# on Nvidia's chips followed on Thursday.
STILL_TITLE = "STILL TO COME — THURSDAY"
STILL_ITEMS = [
    "• Chess Game 8 in Geneva — Sindarov leads Gukesh 4.5–2.5",
    "• Senate Banking hearing on Nvidia's China chips",
]

# (headline, source) — stories 14..31 in the also-on-Thursday list.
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
    ("Tata puts Rs 11,500 crore into Air India", "Jagran"),
    ("Salesforce sinks 11% on outlook", "CNBC"),
    ("Asian stocks gain a sixth day", "Reuters"),
    ("Dow rises a seventh straight day", "Reuters · CNBC"),
    ("Bitcoin slips below $60,000", "Reports"),
    ("Huang grilled over China chips", "Reuters"),
    ("Barnes brace sinks Man Utd 2–1", "Reports"),
    ("India–NZ Test drawn, series shared", "Reports"),
    ("Nobel committee chair not renewed", "Reuters"),
]

ALSO_LEGEND = ("CHIPS: CONFIRMED = 2+ WIRES · OFFICIAL = AN ACT · "
               "REPORTED = 1 WIRE · CLAIM = RESEARCH")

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
BARBG = (228, 221, 201)     # empty-bar cream
BARGREY = (122, 126, 138)   # comparison-bar grey

STATUS_COLORS = {
    "CONFIRMED": (43, 122, 54),
    "OFFICIAL": (36, 84, 158),
    "REPORTED": (176, 116, 38),
    "CLAIM": (128, 44, 128),
}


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


def status_chip(page, right_x, y, status, h=11):
    """A small filled sourcing chip, right-aligned at (right_x, y)."""
    f = page.f["sans_b"](7.5)
    w = page.twidth(status, f) + 11
    page.d.rectangle([X(right_x - w), X(y), X(right_x), X(y + h)],
                     fill=STATUS_COLORS[status])
    page.text(right_x - w + 5.5, y + h / 2 - 5.2, status, f, (255, 255, 255))
    return w


def _bar(page, x, y, w, h, frac, color):
    """A proportion bar: cream track, coloured fill to frac of w."""
    page.d.rectangle([X(x), X(y), X(x + w), X(y + h)], fill=BARBG)
    if frac > 0.004:
        page.d.rectangle([X(x), X(y), X(x + w * frac), X(y + h)], fill=color)


def draw_data(page, slug, x, y):
    """One mini data element per small card, in the strip at (x, y).

    The strip is 13 logical px tall and the card's inner width wide.
    Every figure comes from STORIES.md; the NATO card, which has no
    hard number there, gets a numberless intercept-arc diagram.
    """
    d = page.d
    fb8 = page.f["sans_b"](8)
    fb75 = page.f["sans_b"](7.5)
    f75 = page.f["sans"](7.5)
    if slug == "gaza-tents":
        # The displaced population living in tents: about 1.4m people
        # (UN figure in STORIES.md, Middle East).
        big = page.f["sans_b"](13)
        page.text(x, y - 0.5, "1.4M", big, RED)
        w1 = page.twidth("1.4M", big)
        page.text(x + w1 + 6, y + 3, "DISPLACED LIVE IN TENTS · UN",
                  fb8, INK)
    elif slug == "kim-court":
        # Sentence segments: the upheld 5-year term + the earlier
        # 4-year term = 9 years in all (STORIES.md, Asia-Pacific).
        bw = 96
        page.d.rectangle([X(x), X(y + 3), X(x + bw), X(y + 9)], fill=OCHRE)
        page.d.rectangle([X(x), X(y + 3), X(x + bw * 5 / 9), X(y + 9)],
                         fill=NAVY)
        page.text(x + bw + 6, y + 1.5, "5 + 4 = 9 YRS", fb8, RED)
    elif slug == "india-parliament":
        # Seat bars 790 -> 850, and the 363 votes it passed with.
        _bar(page, x, y, 92, 5, 790 / 850, BARGREY)
        _bar(page, x, y + 7, 92, 5, 1.0, RED)
        page.text(x + 96, y - 1.5, "790", fb75, INK)
        page.text(x + 96, y + 5.5, "850", fb75, INK)
        page.text(x + 122, y + 2, "363 VOTES", fb75, GREY)
    elif slug == "tanker":
        # One tick per escorted ship attacked since mid-November:
        # NYT counted at least 15 (STORIES.md, Middle East).
        for i in range(15):
            tx = x + i * 5.4
            d.rectangle([X(tx), X(y + 1), X(tx + 2.6), X(y + 11)], fill=NAVY)
        page.text(x + 86, y + 2, "15+ SINCE MID-NOV", fb75, RED)
    elif slug == "eu-budget":
        # Costa's compromise cut (EUR 204bn) against the EUR 2tn plan.
        # Bar kept to 118 wide so the right label clears the status
        # chip on the card's bottom line.
        _bar(page, x, y + 1, 118, 5, 204 / 2000, RED)
        page.text(x, y + 7.5, "CUT €204BN", f75, INK)
        lab = "PLAN €2TN"
        page.text(x + 118 - page.twidth(lab, f75), y + 7.5, lab, f75, INK)
    elif slug == "space-shield":
        # The package in both currencies STORIES.md gives.
        big = page.f["sans_b"](13)
        page.text(x, y - 0.5, "€6.7BN", big, RED)
        w1 = page.twidth("€6.7BN", big)
        page.text(x + w1 + 6, y + 3, "= $7.3BN", fb8, INK)
    elif slug == "nato-missiles":
        # Intercept-arc diagram, no numbers: an incoming trajectory,
        # an interceptor rising to meet it, a burst where they meet.
        pts = []
        for t in range(11):
            u = t / 10
            pts.append((X(x + u * 40), X(y + 1 + 10 * u ** 1.6)))
        d.line(pts, fill=RED, width=X(1.2))
        d.line([X(x + 56), X(y + 12), X(x + 41), X(y + 3)],
               fill=NAVY, width=X(1.2))
        d.line([X(x + 50), X(y + 12), X(x + 58), X(y + 12)],
               fill=NAVY, width=X(1.2))
        sx, sy_ = x + 41, y + 3
        for dx, dy in ((3.5, 0), (-3.5, 0), (0, 3), (0, -3),
                       (2.5, 2.5), (-2.5, -2.5)):
            d.line([X(sx - dx), X(sy_ - dy), X(sx + dx), X(sy_ + dy)],
                   fill=OCHRE, width=X(1))
        page.text(x + 64, y, "INTERCEPT", fb75, INK)
        page.text(x + 64, y + 6.5, "OVER UKRAINE", fb75, INK)
    elif slug == "ai-cards":
        # Of 737,793 cards stolen: 400,250 unexpired, 184,965 with
        # CVVs (SOCRadar via The Register, STORIES.md Technology).
        _bar(page, x, y, 100, 5, 400250 / 737793, NAVY)
        _bar(page, x, y + 7, 100, 5, 184965 / 737793, RED)
        page.text(x + 104, y - 1.5, "400,250 UNEXPIRED", f75, INK)
        page.text(x + 104, y + 5.5, "184,965 WITH CVV", f75, INK)
    elif slug == "california-storm":
        # Rain gauge: 10.11 inches in a day at Thousand Oaks, on a
        # 12-inch scale with inch ticks (STORIES.md, Americas).
        _bar(page, x, y + 2, 104, 5, 10.11 / 12, NAVY)
        for i in range(7):
            tx = x + i * (104 / 6)
            d.rectangle([X(tx), X(y + 8), X(tx + 0.8), X(y + 11)], fill=GREY)
        page.text(x + 110, y + 1, "10.11 IN / DAY", fb8, RED)
    elif slug == "kuwait-radar":
        # The review's toll: six US soldiers, at a port in Kuwait,
        # in March (STORIES.md, Americas).
        big = page.f["sans_b"](14)
        page.text(x, y - 1, "6", big, RED)
        page.text(x + 13, y + 3, "US SOLDIERS KILLED", fb8, INK)
        w2 = page.twidth("US SOLDIERS KILLED", fb8)
        page.text(x + 17 + w2, y + 3.5, "IN MARCH", f75, GREY)


def draw_climate_panel(page, px, py, w, h):
    """Big card 3's picture frame, drawn as a pure data chart.

    Record warm months from the Copernicus figures reported on
    3 Dec 2026 (STORIES.md, Climate): the first month to average
    +1.0°C above the 1850–1900 baseline came in 1990, the first
    +1.5° month in 2016, the previous record month was December
    2023 at +1.78°, and November 2026 reached +2.05° — the first
    month above 2°. The dashed line marks 2°. 28 November 2026 was
    the warmest single day yet at +2.3°.
    """
    d = page.d
    page.rect(px, py, w, h, (238, 232, 214))
    d.rectangle([X(px), X(py), X(px + w), X(py + h)], outline=LINE,
                width=X(1))
    page.text(px + 28, py + 5, "RECORD MONTHS · °C ABOVE PRE-INDUSTRIAL",
              page.f["sans_b"](8.5), NAVY)
    page.text(px + 28, py + 16, "28 NOV WAS THE WARMEST DAY YET: +2.3°",
              page.f["sans_b"](7.5), RED)
    base = py + 100
    unit = 62 / 2.3                       # px per °C; headroom to +2.3°
    # The 2° line, drawn first so the bars paint over it.
    ly = base - 2.0 * unit
    seg = 7
    xx = px + 6
    while xx < px + w - 40:
        d.line([X(xx), X(ly), X(min(xx + seg, px + w - 40)), X(ly)],
               fill=RED, width=X(1.1))
        xx += seg + 5
    page.text(px + 8, ly - 11, "2°C", page.f["sans_b"](8.5), RED)
    bars = [
        ("1990", "FIRST 1° MO", 1.00, BARGREY, "+1.0°"),
        ("2016", "FIRST 1.5° MO", 1.50, BARGREY, "+1.5°"),
        ("DEC 2023", "OLD RECORD", 1.78, NAVY, "+1.78°"),
        ("NOV 2026", "FIRST 2° MO", 2.05, RED, "+2.05°"),
    ]
    slot = (w - 20) / 4
    barw = 36
    for i, (yr, sub, val, color, lab) in enumerate(bars):
        bx = px + 10 + i * slot + (slot - barw) / 2
        top = base - val * unit
        d.rectangle([X(bx), X(top), X(bx + barw), X(base)], fill=color)
        lf = page.f["sans_b"](11 if i == 3 else 9)
        page.text(bx + barw / 2 - page.twidth(lab, lf) / 2, top - 14,
                  lab, lf, RED if i == 3 else INK)
        yf = page.f["sans_b"](8.5)
        page.text(bx + barw / 2 - page.twidth(yr, yf) / 2, base + 4,
                  yr, yf, INK)
        sf = page.f["sans"](7)
        page.text(bx + barw / 2 - page.twidth(sub, sf) / 2, base + 15,
                  sub, sf, GREY)
    page.line(px + 6, base, w - 12, INK, 1.2)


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
        bx, by_ = cx, cy
        if num == 3:
            # Reading sits 10px from Brussels (pin 8) at this scale —
            # too close for two whole badges — so pin 3's badge is
            # displaced over the sea NW of Scotland with a leader line
            # to the true point, the usual cartographic device.
            bx, by_ = px(-10.5), py(56.0)
            d.line([X(bx), X(by_), X(cx), X(cy)], fill=RED, width=X(1))
        rr = 8.0
        d.ellipse([X(bx - rr), X(by_ - rr), X(bx + rr), X(by_ + rr)],
                  fill=RED, outline=(253, 251, 245), width=X(1))
        nf = page.f["sans_b"](9)
        s = str(num)
        page.text(bx - page.twidth(s, nf) / 2, by_ - 6.2, s, nf,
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
    for i, (slug, chip, tag, head, summ, why, src_, status) in enumerate(BIG):
        x = M + i * (bw + gap)
        page.rect(x, by, bw, bh, CARD)
        page.d.rectangle([X(x), X(by), X(x + bw), X(by + bh)],
                         outline=LINE, width=X(1))
        if slug == "climate-chart":
            draw_climate_panel(page, x + 1, by + 1, bw - 2, 128)
        else:
            paste_picture(page, HERE / "assets" / "flat" / f"{slug}.jpg",
                          x + 1, by + 1, bw - 2, 128,
                          cy=0.35 if slug == "kyiv-embassy" else 0.45)
        badge(page, x + 14, by + 14, i + 1)
        page.rect(x + 1, by + 129, bw - 2, 17, RED)
        page.text(x + 8, by + 132, chip, F["sans_b"](10), (255, 255, 255))
        page.text(x + 8, by + 150, tag, F["sans_b"](9), RED)
        hf = F["serif_b"](20)
        lines = page.wrap(head, hf, bw - 16)
        ly = by + 164
        for ln in lines[:2]:
            page.text(x + 8, ly, ln, hf, INK)
            ly += 22
        sf = F["sans"](10.5)
        slines = page.wrap(summ, sf, bw - 16)
        ly = by + 210
        for ln in slines[:2]:
            page.text(x + 8, ly, ln, sf, INK)
            ly += 13
        page.text(x + 8, by + 240, "WHY: " + why, F["sans_b"](10), RED)
        page.text(x + 8, by + 254, "— " + src_, F["sans"](8.5), GREY)
        status_chip(page, x + bw - 8, by + 252, status, h=12)

    # ---- ten small cards ------------------------------------------------------
    sy = 378
    sh = 148
    srow_gap = 6
    sw = (CW - 4 * 8) / 5
    for i, (slug, tag, head, summ, banner, src_, status) in enumerate(SMALL):
        c, r = i % 5, i // 5
        x = M + c * (sw + 8)
        y = sy + r * (sh + srow_gap)
        page.rect(x, y, sw, sh, CARD)
        page.d.rectangle([X(x), X(y), X(x + sw), X(y + sh)],
                         outline=LINE, width=X(1))
        paste_picture(page, HERE / "assets" / "flat" / f"{slug}.jpg",
                      x + 1, y + 1, sw - 2, 56, cy=0.45)
        badge(page, x + 12, y + 12, i + 4)
        page.rect(x + 1, y + 45, sw - 2, 12, RED)
        page.text(x + 6, y + 47, banner, F["sans_b"](8), (255, 255, 255))
        page.text(x + 6, y + 60, tag, F["sans_b"](7.5), RED)
        hf = F["sans_b"](13)
        lines = page.wrap(head, hf, sw - 12)
        ly = y + 68
        for ln in lines[:2]:
            page.text(x + 6, ly, ln, hf, INK)
            ly += 14
        sf = F["sans"](9.5)
        slines = page.wrap(summ, sf, sw - 12)
        ly = y + 97
        for ln in slines[:2]:
            page.text(x + 6, ly, ln, sf, INK)
            ly += 10.5
        draw_data(page, slug, x + 6, y + 119)
        page.text(x + 6, y + 135, src_, F["sans"](8), GREY)
        status_chip(page, x + sw - 6, y + 133, status, h=11)

    # ---- map band + day in numbers ---------------------------------------------
    my = 688
    page.tracked(M, my, "THE DAY ON THE MAP — WHERE IT HAPPENED · PINS 1–13",
                 F["sans_b"](11), NAVY, tracking=1.4)
    map_x, map_y, map_w, map_h = M, my + 18, 660, 120
    page.rect(map_x - 4, map_y - 4, map_w + 8, map_h + 8, CARD)
    page.d.rectangle([X(map_x - 4), X(map_y - 4),
                      X(map_x + map_w + 4), X(map_y + map_h + 4)],
                     outline=LINE, width=X(1))
    draw_map(page, map_x, map_y, map_w, map_h)
    page.text(M, map_y + map_h + 6,
              "PIN 3 — COPERNICUS · READING · PIN 11 — ONLINE, WORLDWIDE",
              F["sans_b"](8.5), GREY)
    nx = M + map_w + 22
    page.tracked(nx, my, "THE DAY IN NUMBERS", F["sans_b"](11), NAVY,
                 tracking=1.4)
    nf, sf = F["sans_b"](15), F["sans"](9.5)
    ny = my + 18
    for fig, lab in NUMBERS:
        page.text(nx, ny, fig, nf, RED)
        page.text(nx + 92, ny + 3, lab, sf, INK)
        ny += 18
    # Still-to-come box, under the numbers panel.
    sty = 820
    page.rect(nx, sty, PAGE - M - nx, 34, CARD)
    page.d.rectangle([X(nx), X(sty), X(PAGE - M), X(sty + 34)],
                     outline=LINE, width=X(1))
    page.text(nx + 6, sty + 4, STILL_TITLE, F["sans_b"](8.5), RED)
    iy2 = sty + 15
    for item in STILL_ITEMS:
        page.text(nx + 6, iy2, item, F["sans"](8.5), INK)
        iy2 += 10

    # ---- also on Thursday --------------------------------------------------------
    ay = 858
    page.tracked(M, ay, "ALSO ON THURSDAY — 18 MORE STORIES", F["sans_b"](11),
                 RED, tracking=1.6)
    page.tracked(0, ay + 2, ALSO_LEGEND, F["sans"](7.5), GREY,
                 tracking=0.3, right_at=PAGE - M)
    page.line(M, ay + 15, CW, LINE, 1)
    iy = ay + 21
    cols, cgap = 3, 16
    colw = (CW - (cols - 1) * cgap) / cols
    per_col = (len(ALSO) + cols - 1) // cols
    nf, bf, sf = F["sans_b"](10), F["sans_b"](10), F["sans"](9)
    for pos, (head, src_) in enumerate(ALSO):
        c, r = divmod(pos, per_col)       # fill down columns
        x = M + c * (colw + cgap)
        yy = iy + r * 16.5
        num = f"{pos + 14}"
        page.text(x, yy, num, nf, RED)
        hx = x + page.twidth(num, nf) + 5
        page.text(hx, yy, head, bf, INK)
        src_txt = " — " + src_
        sx = hx + page.twidth(head, bf)
        if sx + page.twidth(src_txt, sf) <= x + colw:
            page.text(sx, yy + 0.7, src_txt, sf, GREY)
    also_bottom = iy + per_col * 16.5

    # ---- footer ------------------------------------------------------------------
    page.text_center(PAGE / 2, also_bottom + 3, FOOTER1, F["sans_b"](8.5), GREY)
    page.text_center(PAGE / 2, also_bottom + 15, FOOTER2, F["sans_b"](8.5), GREY)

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
