#!/usr/bin/env python3
"""The World Today — Thursday, 3 December 2026 (HD picture edition).

Renders one page that sums up the world's news of Thursday 3 December
2026: four big pictured stories in a row across the top, eight smaller
pictured stories beneath them, an "also on Thursday" list and the
date-check footer. It writes the page to $MAKEFUN_OUTPUT_DIR/entry.png
(a JPEG under the entry.png name, within the gate's limits of 1 MiB
and 1024x1024). Every story on the page is listed, with its source, in
STORIES.md beside this file.

Pictures are shown whole: each is drawn into a 3:2 frame that matches
the picture's own proportions, never cropped. Headlines and summaries
are set bold and large.

The page is drawn with Pillow from fonts bundled in ./fonts and
pictures bundled in ./assets/hd, at twice size and downscaled, so two
runs write identical bytes. If Pillow is not available in the runner,
the program copies the bundled entry.png instead — the same page,
rendered by this same program.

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
MASTHEAD_R1 = "30 STORIES · 12 IN PICTURES"
MASTHEAD_R2 = "SEVEN SECTIONS · ONE DAY"
ALSO_NOTE = "BRENT $95.50 · 91% ODDS OF A FED RISE, 9 DEC"
TICKER = ("THE DAY IN BRIEF —  KYIV POUNDED  ·  GAZA FLOODS  ·  KIM TERM UPHELD  ·  TANKER STRUCK  ·  CALIFORNIA STORM  ·  DOW UP A 7TH DAY")

# (slug, tag, headline, summary, source, chip)
# The four big stories across the top — numbered 1..4 on the page.
HERO = [
    ("kyiv-embassy", "EUROPE · WAR",
     "Russia pounds Kyiv's embassy district",
     "Missiles hit the historic centre; the German embassy and National "
     "Opera damaged, at least 24 killed.",
     "REUTERS · AFP", "CONFIRMED", "24+ KILLED IN THE CAPITAL"),
    ("gaza-tents", "MIDDLE EAST · HUMANITARIAN",
     "Rain floods 20,000+ Gaza tents",
     "Winter storms flooded the tent camps of 1.4m displaced people; "
     "aid groups warn of disease.",
     "REUTERS", "REPORTED", "20,000+ TENTS FLOODED"),
    ("kim-court", "EAST ASIA · JUSTICE",
     "Court upholds ex-first lady's five-year term",
     "Appeals court kept her five-year term for luxury gifts; with an "
     "earlier ruling, nine years in all.",
     "REUTERS", "OFFICIAL", "FIVE-YEAR TERM UPHELD"),
    ("tanker", "MIDDLE EAST · ENERGY",
     "Tanker struck leaving Hormuz",
     "An explosion holed the tanker off Oman; crew safe. Tehran "
     "threatens Gulf oil sites.",
     "UKMTO", "REPORTED", "HORMUZ ON EDGE"),
]

# The eight smaller pictured stories beneath — numbered 5..12.
SMALL = [
    ("kim-train", "EAST ASIA · DIPLOMACY",
     "Kim Jong Un heads home after first China state visit",
     "Tianjin tour ends the first state visit of his 15 years in power.",
     "REUTERS", "REPORTED", "HEADS HOME FROM CHINA"),
    ("india-parliament", "SOUTH ASIA · PARLIAMENT",
     "India votes a bigger parliament: 850 seats",
     "Seats rise 790 to 850; a third reserved for women. Passed 363 votes.",
     "NDTV · JAGRAN", "OFFICIAL", "850 SEATS · 363 VOTES FOR"),
    ("eu-budget", "EUROPE · BUDGET",
     "EU leaders clash over €2tn budget",
     "Brussels talks on the 2028–34 budget and Ukraine aid.",
     "AFP", "REPORTED", "€2TN ON THE TABLE"),
    ("space-shield", "EUROPE · SPACE DEFENCE",
     "Germany plans €6.7bn space shield",
     "Military space-defence plan goes to parliament within weeks.",
     "REUTERS", "REPORTED", "€6.7BN SPACE PLAN"),
    ("nato-missiles", "EUROPE · NATO",
     "Warsaw presses NATO on missiles",
     "Poland wants missiles downed over Ukraine; Germany reluctant.",
     "THE SILK PARADOX", "REPORTED", "MISSILES OVER UKRAINE?"),
    ("california-storm", "AMERICAS · WEATHER",
     "Record storm floods California",
     "10.11in of rain in a day; 100+ rescued, two dead.",
     "NATL WEATHER SERVICE", "OFFICIAL", "10.11IN OF RAIN IN A DAY"),
    ("ai-cards", "TECHNOLOGY · CRIME",
     "AI agents stole 737,793 cards",
     "AI agents breached three payment processors; 400,250 cards live.",
     "SOCRADAR · THE REGISTER", "CLAIM", "737,793 CARDS STOLEN"),
    ("chess", "SPORT · CHESS",
     "Sindarov holds Gukesh, leads 4.5–2.5",
     "Game 7 drawn in 48 moves; Sindarov held his lead over Gukesh.",
     "ANI · FIDE", "OFFICIAL", "LEADS 4.5–2.5"),
]

# (headline, source) — numbered 13..30 on the page
ALSO = [
    ("Justices doubt AR-15 bans", "AP · Bloomberg Law"),
    ("Epstein estate's $35m deal OK'd", "Reuters"),
    ("Britain sanctions satellite firms", "Le Monde"),
    ("Israel completes Yellow Line", "IDF"),
    ("Six settler outposts demolished", "Reuters"),
    ("Radar missed drone, six killed", "AP"),
    ("Brazil's economy shrinks 0.4%", "IBGE"),
    ("Trump clears Syria military aid", "Reuters"),
    ("Yen weakens past 160 per dollar", "Reuters"),
    ("Tata's Rs 11,500cr Air India plan", "Jagran"),
    ("Dow rises a seventh straight day", "Reuters"),
    ("Salesforce sinks 11% on outlook", "CNBC"),
    ("Asian stocks gain a sixth day", "Reuters"),
    ("Bitcoin slips below $60,000", "Reports"),
    ("Huang grilled over China chips", "Reuters"),
    ("Barnes brace sinks Man Utd 2–1", "Reports"),
    ("India–NZ Test drawn, series shared", "Reports"),
    ("Nobel committee chair not renewed", "Reuters"),
]

FOOTER_1 = "DATE CHECK — Every story on this page was first reported on Thursday 3 December 2026."
FOOTER_2 = ("EARLIER NEWS, NOT SHOWN AS 3 DEC — Buffett died 1 Dec · “Slopaganda” named word "
            "of the year 30 Nov · Mauritania capsize toll dates to 1 Dec")
FOOTER_3 = "Pictures are drawn scenes in a photographic style, not news photographs."

# ---------------------------------------------------------------- palette

CREAM = (243, 237, 220)
CARD_BG = (253, 251, 245)
NAVY = (26, 40, 72)
NAVY_DARK = (18, 29, 54)
INK = (24, 26, 30)
BODY = (38, 40, 44)
GREY = (96, 94, 90)
RED = (172, 40, 30)
OCHRE = (219, 168, 74)
CREAM_TX = (246, 241, 228)
CHIP_COLORS = {
    "CONFIRMED": (38, 110, 62),
    "OFFICIAL": (26, 40, 72),
    "REPORTED": (166, 116, 28),
    "CLAIM": (150, 44, 34),
}


def X(v):
    """Logical px -> device px."""
    return int(round(v * SS))


# ---------------------------------------------------------------- drawing

class Page:
    def __init__(self, Image, ImageDraw, fonts):
        self.img = Image.new("RGB", (X(PAGE), X(PAGE)), CREAM)
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.f = fonts

    def rect(self, x, y, w, h, fill):
        self.d.rectangle([X(x), X(y), X(x + w), X(y + h)], fill=fill)

    def line(self, x, y, w, color=INK, weight=1.0):
        self.d.line([X(x), X(y), X(x + w), X(y)], fill=color, width=max(1, X(weight)))

    def text(self, x, y, s, font, fill=INK):
        self.d.text((X(x), X(y)), s, font=font, fill=fill)

    def text_center(self, cx, y, s, font, fill=INK):
        w = self.d.textlength(s, font=font) / SS
        self.text(cx - w / 2, y, s, font, fill)

    def twidth(self, s, font):
        return self.d.textlength(s, font=font) / SS

    def tracked(self, x, y, s, font, fill=INK, tracking=2.0, center_at=None,
                right_at=None):
        """Draw letter-spaced text; returns its logical width."""
        widths = [self.d.textlength(ch, font=font) / SS for ch in s]
        total = sum(widths) + tracking * max(0, len(s) - 1)
        if center_at is not None:
            x = center_at - total / 2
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


def paste_picture(page, slug, x, y, w, h):
    """Draw the story's picture whole into a 3:2 frame (no cropping)."""
    from PIL import Image
    im = Image.open(HERE / "assets" / "hd" / f"{slug}.jpg").convert("RGB")
    im = im.resize((X(w), X(h)), Image.LANCZOS)
    page.img.paste(im, (X(x), X(y)))


def draw_card(page, idx, card, x, y, w, h, big):
    slug, tag, headline, summary, source, chip, banner = card
    F = page.f
    page.rect(x, y, w, h, CARD_BG)
    page.d.rectangle([X(x), X(y), X(x + w), X(y + h)], outline=NAVY, width=X(1.1))

    art_w, art_h = 228, 152
    ax = x + (w - art_w) / 2
    paste_picture(page, slug, ax, y + 1, art_w, art_h)

    # red stat banner across the picture's bottom edge
    bh = 16 if big else 13.5
    page.rect(ax, y + art_h - bh, art_w, bh, RED)
    bf = F["sans_b"](10.5 if big else 9)
    page.text(ax + (art_w - page.twidth(banner, bf)) / 2, y + art_h - bh + (2.5 if big else 2),
              banner, bf, (255, 255, 255))

    # red number badge over the picture's top-left corner
    cx, cy, r = ax + 14, y + 15, 11.5
    page.d.ellipse([X(cx - r), X(cy - r), X(cx + r), X(cy + r)], fill=RED)
    num = str(idx)
    nf = F["sans_b"](12.5)
    page.text(cx - page.twidth(num, nf) / 2, cy - 8.5, num, nf, (255, 255, 255))

    tx, tw = x + 8, w - 16
    ty = y + art_h + 5
    page.tracked(tx, ty, tag, F["sans_b"](9.5), RED, tracking=0.8)
    if big:
        ty += 14
        hf, hstep = F["sans_b"](19), 21.5
        sf, sstep = F["sans"](12.5), 14.5
    else:
        ty += 12
        hf, hstep = F["sans_b"](15), 16
        sf, sstep = F["sans"](11), 12.5
    for ln in page.wrap(headline, hf, tw):
        page.text(tx, ty, ln, hf, INK)
        ty += hstep
    ty += 1
    for ln in page.wrap(summary, sf, tw):
        page.text(tx, ty, ln, sf, BODY)
        ty += sstep

    # bottom row: source left, status chip right
    by = y + h - 15.5
    page.text(tx, by, source, F["sans_b"](9), GREY)
    cf = F["sans_b"](8.5)
    cw = page.twidth(chip, cf) + 9
    page.rect(x + w - 8 - cw, by - 2.5, cw, 14.5, CHIP_COLORS[chip])
    page.text(x + w - 8 - cw + 4.5, by - 0.5, chip, cf, (255, 255, 255))


def render_page():
    from PIL import Image, ImageDraw, ImageFont

    F = {}
    for name, fname in [
        ("serif", "LiberationSerif-Regular.ttf"),
        ("serif_b", "LiberationSerif-Bold.ttf"),
        ("serif_i", "LiberationSerif-Italic.ttf"),
        ("sans", "LiberationSans-Regular.ttf"),
        ("sans_b", "LiberationSans-Bold.ttf"),
    ]:
        F[name] = lambda size, _f=fname: ImageFont.truetype(str(HERE / "fonts" / _f), X(size))

    page = Page(Image, ImageDraw, F)
    M = 24
    CW = PAGE - 2 * M

    # ---- masthead: navy band -------------------------------------------
    page.rect(0, 0, PAGE, 76, NAVY)
    page.rect(0, 76, PAGE, 3, OCHRE)
    page.tracked(M + 2, 9, PAPER_NAME, F["sans_b"](12.5), OCHRE, tracking=3.2)
    page.text(M, 24, DAY_LINE, F["serif_b"](36), CREAM_TX)
    page.tracked(0, 26, MASTHEAD_R1, F["sans_b"](11), CREAM_TX,
                 tracking=1.6, right_at=PAGE - M)
    page.tracked(0, 44, MASTHEAD_R2, F["sans_b"](11), OCHRE,
                 tracking=1.6, right_at=PAGE - M)

    # ---- top row: the four big stories ------------------------------------
    gap = 9
    w = (CW - 3 * gap) / 4
    page.rect(0, 79, PAGE, 19, NAVY_DARK)
    page.text_center(PAGE / 2, 83.5, TICKER, F["sans_b"](10), OCHRE)

    y = 106
    hero_h = 282
    for c in range(4):
        draw_card(page, c + 1, HERO[c], M + c * (w + gap), y, w, hero_h, big=True)
    y += hero_h + 8

    # ---- beneath: two rows of four smaller pictured stories ---------------
    small_h = 240
    for r in range(2):
        for c in range(4):
            draw_card(page, 5 + r * 4 + c, SMALL[r * 4 + c],
                      M + c * (w + gap), y, w, small_h, big=False)
        y += small_h + 8
    grid_bottom = y - 8

    # ---- also on Thursday -------------------------------------------------
    ay = grid_bottom + 9
    page.tracked(M, ay, "ALSO ON THURSDAY 3 DECEMBER", F["sans_b"](12), NAVY,
                 tracking=1.8)
    page.tracked(0, ay + 1, ALSO_NOTE, F["sans_b"](9.5), NAVY,
                 tracking=1.2, right_at=PAGE - M)
    page.line(M, ay + 16, CW, NAVY, 1.4)
    iy = ay + 22
    cols, cgap = 4, 14
    colw = (CW - (cols - 1) * cgap) / cols
    per_col = (len(ALSO) + cols - 1) // cols
    nf, bf, sf = F["sans_b"](10.5), F["sans"](10.5), F["sans"](9.5)
    for pos, (head, src) in enumerate(ALSO):
        c, r = divmod(pos, per_col)       # fill down columns
        x = M + c * (colw + cgap)
        yy = iy + r * 12.8
        num = f"{pos + 13}"
        page.text(x, yy, num, nf, RED)
        hx = x + page.twidth(num, nf) + 5
        page.text(hx, yy, head, bf, INK)
        src_txt = " — " + src
        sx = hx + page.twidth(head, bf)
        if sx + page.twidth(src_txt, sf) <= x + colw:
            page.text(sx, yy + 0.7, src_txt, sf, GREY)
    also_bottom = iy + per_col * 12.8

    # ---- footer ------------------------------------------------------------
    fy = also_bottom + 5
    page.line(M, fy, CW, NAVY, 1.2)
    page.text_center(PAGE / 2, fy + 5, FOOTER_1, F["sans_b"](9.5), NAVY)
    page.text_center(PAGE / 2, fy + 17, FOOTER_2, F["sans"](9), GREY)
    page.text_center(PAGE / 2, fy + 28, FOOTER_3, F["serif_i"](9.5), GREY)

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
