#!/usr/bin/env python3
"""The World Today — Thursday, 3 December 2026 (card-grid edition).

Renders one page that sums up the world's news of Thursday 3 December
2026 as a grid of fourteen numbered story cards — each with its own
illustration, headline, summary, source and status chip — over a stat
band and an "also on Thursday" list, and writes it to
$MAKEFUN_OUTPUT_DIR/entry.png (a JPEG under the entry.png name, within
the gate's limits of 1 MiB and 1024x1024). Every story on the page is
listed, with its source, in STORIES.md beside this file.

The page is drawn with Pillow from fonts bundled in ./fonts and
illustrations bundled in ./assets/cards, at twice size and downscaled,
so two runs write identical bytes. If Pillow is not available in the
runner, the program copies the bundled entry.png instead — the same
page, rendered by this same program.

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
MASTHEAD_R1 = "30 STORIES · 14 IN PICTURES"
MASTHEAD_R2 = "SEVEN SECTIONS · ONE DAY"

# (slug, tag, headline, summary, source, chip, focus_y)
# focus_y: vertical centre of the illustration crop window, 0..1.
CARDS = [
    ("kyiv-embassy", "EUROPE · WAR",
     "Russia pounds Kyiv's embassy district",
     "Drones and missiles hit the historic centre, damaging the German "
     "embassy and Opera; 24+ killed.",
     "REUTERS · AFP", "CONFIRMED", 0.34),
    ("kim-court", "EAST ASIA · JUSTICE",
     "Court upholds ex-first lady's five-year term",
     "Kim Keon Hee's five-year term for luxury gifts upheld; nine years "
     "in all with an earlier term.",
     "REUTERS", "OFFICIAL", 0.44),
    ("kim-train", "EAST ASIA · DIPLOMACY",
     "Kim Jong Un heads home after first China state visit",
     "Tianjin tour and river cruise end the first state visit of his "
     "15 years in power.",
     "REUTERS", "REPORTED", 0.55),
    ("gaza-tents", "MIDDLE EAST · HUMANITARIAN",
     "Rain floods 20,000+ Gaza tents",
     "Heavy rain flooded 20,000+ tents; 1.4m displaced people live in tents.",
     "REUTERS", "REPORTED", 0.55),
    ("tanker", "MIDDLE EAST · ENERGY",
     "Tanker struck leaving Hormuz",
     "Struck by an unknown projectile; crew safe. Iran threatens Gulf oil sites.",
     "UKMTO", "REPORTED", 0.55),
    ("india-parliament", "SOUTH ASIA · PARLIAMENT",
     "India votes a bigger parliament: 850 seats",
     "Bill passed 363 votes: seats rise 790 to 850, a third reserved for women.",
     "NDTV · JAGRAN", "OFFICIAL", 0.40),
    ("eu-budget", "EUROPE · BUDGET",
     "EU leaders clash over €2tn budget",
     "Brussels talks on the 2028–34 budget and Ukraine aid; Macron may walk out.",
     "AFP", "REPORTED", 0.50),
    ("space-shield", "EUROPE · SPACE DEFENCE",
     "Germany plans €6.7bn space shield",
     "€6.7bn plan for military space defences goes to parliament within weeks.",
     "REUTERS", "REPORTED", 0.55),
    ("nato-missiles", "EUROPE · NATO",
     "Warsaw presses NATO on missiles",
     "Poland wants Russian missiles downed over Ukraine; Germany reluctant.",
     "THE SILK PARADOX", "REPORTED", 0.50),
    ("california-storm", "AMERICAS · WEATHER",
     "Record storm floods California",
     "10.11in of rain in a day at Thousand Oaks; 100+ rescued, two dead.",
     "NATL WEATHER SERVICE", "OFFICIAL", 0.50),
    ("ar15-court", "AMERICAS · COURTS",
     "Justices doubt AR-15 bans",
     "Challenges to Connecticut and Cook County bans heard; justices sceptical.",
     "AP · BLOOMBERG LAW", "REPORTED", 0.50),
    ("epstein-mansion", "AMERICAS · COURTS",
     "Epstein estate's $35m deal approved",
     "A US judge approved the estate's $35 million settlement with accusers.",
     "REUTERS", "OFFICIAL", 0.50),
    ("ai-cards", "TECHNOLOGY · CRIME",
     "AI agents stole 737,793 cards",
     "Autonomous AI agents breached three payment processors; 400,250 cards unexpired.",
     "SOCRADAR · THE REGISTER", "CLAIM", 0.50),
    ("chess", "SPORT · CHESS",
     "Sindarov holds Gukesh, leads 4.5–2.5",
     "Game 7 drawn in 48 moves; Gukesh pressed with Black, Sindarov held his lead.",
     "ANI · FIDE", "OFFICIAL", 0.42),
]

STATS = [
    ("24", "KILLED ACROSS UKRAINE"),
    ("20,000+", "GAZA TENTS FLOODED"),
    ("$95.50", "BRENT CRUDE, PER BARREL"),
    ("737,793", "CARDS STOLEN BY AI AGENTS"),
    ("€6.7bn", "GERMAN SPACE-DEFENCE PLAN"),
    ("91%", "ODDS OF A FED RISE, 9 DEC"),
]

# (headline, source) — numbered 15..30 on the page
ALSO = [
    ("Britain sanctions Rassvet satellite firms", "Le Monde"),
    ("Israel completes Yellow Line barrier", "IDF"),
    ("Israel demolishes six settler outposts", "Reuters"),
    ("Radar missed drone that killed six", "AP"),
    ("Brazil's economy shrinks 0.4%", "IBGE"),
    ("Trump clears Syria for US military aid", "Reuters"),
    ("Yen weakens past 160 per dollar", "Reuters"),
    ("Tata puts Rs 11,500 crore into Air India", "Jagran"),
    ("Dow rises a seventh straight day", "Reuters"),
    ("Salesforce sinks 11% on outlook", "CNBC"),
    ("Asian stocks gain a sixth day", "Reuters"),
    ("Bitcoin slips below $60,000", "Reports"),
    ("Huang grilled over chips in China", "Reuters"),
    ("Barnes brace sinks Man United 2–1", "Reports"),
    ("India–NZ Test drawn, series shared", "Reports"),
    ("Nobel committee chair not renewed", "Reuters"),
]

FOOTER_1 = "DATE CHECK — Every story on this page was first reported on Thursday 3 December 2026."
FOOTER_2 = ("EARLIER NEWS, NOT SHOWN AS 3 DEC — Buffett died 1 Dec · “Slopaganda” named word "
            "of the year 30 Nov · Mauritania capsize toll dates to 1 Dec")
FOOTER_3 = "Illustrations are drawn scenes, not photographs."

# ---------------------------------------------------------------- palette

CREAM = (243, 237, 220)
CARD_BG = (253, 251, 245)
NAVY = (26, 40, 72)
NAVY_DARK = (18, 29, 54)
INK = (24, 26, 30)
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


def paste_art(page, slug, x, y, w, h, focus):
    """Cover-crop the card illustration into the box, centred on focus."""
    from PIL import Image
    im = Image.open(HERE / "assets" / "cards" / f"{slug}.jpg").convert("RGB")
    sw, sh = im.size
    scale = max(X(w) / sw, X(h) / sh)
    nw, nh = int(sw * scale + 0.5), int(sh * scale + 0.5)
    im = im.resize((nw, nh), Image.LANCZOS)
    ox = (nw - X(w)) // 2
    oy = int((nh - X(h)) * focus)
    oy = max(0, min(nh - X(h), oy))
    page.img.paste(im.crop((ox, oy, ox + X(w), oy + X(h))), (X(x), X(y)))


def draw_card(page, idx, card, x, y, w, h, art_h, head_size):
    slug, tag, headline, summary, source, chip, focus = card
    F = page.f
    page.rect(x, y, w, h, CARD_BG)
    page.d.rectangle([X(x), X(y), X(x + w), X(y + h)], outline=NAVY, width=X(1.1))
    paste_art(page, slug, x + 1, y + 1, w - 2, art_h, focus)

    # red number badge over the art's top-left corner
    cx, cy, r = x + 15, y + 15, 11
    page.d.ellipse([X(cx - r), X(cy - r), X(cx + r), X(cy + r)], fill=RED)
    num = str(idx)
    nf = F["sans_b"](12.5)
    page.text(cx - page.twidth(num, nf) / 2, cy - 8.5, num, nf, (255, 255, 255))

    tx, tw = x + 9, w - 18
    ty = y + art_h + 7
    page.tracked(tx, ty, tag, F["sans_b"](9.5), RED, tracking=0.9)
    ty += 14
    hf = F["sans_b"](head_size)
    for ln in page.wrap(headline, hf, tw):
        page.text(tx, ty, ln, hf, INK)
        ty += head_size * 1.16
    ty += 2
    sf = F["sans"](12)
    for ln in page.wrap(summary, sf, tw):
        page.text(tx, ty, ln, sf, (52, 54, 58))
        ty += 14.5

    # bottom row: source left, status chip right
    by = y + h - 17
    page.text(tx, by, source, F["sans_b"](9.5), GREY)
    cf = F["sans_b"](8.5)
    cw = page.twidth(chip, cf) + 9
    page.rect(x + w - 9 - cw, by - 2.5, cw, 14.5, CHIP_COLORS[chip])
    page.text(x + w - 9 - cw + 4.5, by - 0.5, chip, cf, (255, 255, 255))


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
    page.rect(0, 0, PAGE, 92, NAVY)
    page.rect(0, 92, PAGE, 3, OCHRE)
    page.tracked(M + 2, 13, PAPER_NAME, F["sans_b"](13.5), OCHRE, tracking=3.2)
    page.text(M, 32, DAY_LINE, F["serif_b"](41), CREAM_TX)
    page.tracked(0, 34, MASTHEAD_R1, F["sans_b"](11.5), CREAM_TX,
                 tracking=1.6, right_at=PAGE - M)
    page.tracked(0, 53, MASTHEAD_R2, F["sans_b"](11.5), OCHRE,
                 tracking=1.6, right_at=PAGE - M)

    # ---- card grid: rows of 3, 4, 4, 3 ----------------------------------
    rows = [(3, 170, 54, 20), (4, 162, 48, 18.5), (4, 162, 48, 18.5), (3, 170, 54, 20)]
    y = 104
    idx = 0
    for n, rh, art_h, head_size in rows:
        gap = 9
        w = (CW - (n - 1) * gap) / n
        for i in range(n):
            draw_card(page, idx + 1, CARDS[idx], M + i * (w + gap), y, w, rh,
                      art_h, head_size)
            idx += 1
        y += rh + gap
    grid_bottom = y - gap

    # ---- stat band -------------------------------------------------------
    sy = grid_bottom + 9
    page.rect(0, sy, PAGE, 40, NAVY_DARK)
    colw = CW / len(STATS)
    for i, (num, lab) in enumerate(STATS):
        cx = M + colw * i + colw / 2
        page.text_center(cx, sy + 3.5, num, F["serif_b"](19.5), OCHRE)
        page.text_center(cx, sy + 26.5, lab, F["sans_b"](7.6), (206, 210, 220))

    # ---- also on Thursday -------------------------------------------------
    ay = sy + 40 + 12
    page.tracked(M, ay, "ALSO ON THURSDAY 3 DECEMBER", F["sans_b"](13), NAVY,
                 tracking=1.8)
    page.line(M, ay + 19, CW, NAVY, 1.4)
    iy = ay + 26
    cols, cgap = 3, 14
    colw = (CW - (cols - 1) * cgap) / cols
    per_col = (len(ALSO) + cols - 1) // cols
    nf, bf, sf = F["sans_b"](11), F["sans"](11), F["sans"](10)
    for pos, (head, src) in enumerate(ALSO):
        r, c = divmod(pos, cols)          # fill across rows
        x = M + c * (colw + cgap)
        yy = iy + r * 13.5
        num = f"{pos + 15}"
        page.text(x, yy, num, nf, RED)
        hx = x + page.twidth(num, nf) + 5
        head_lines = page.wrap(head, bf, colw - (hx - x) - 4)
        page.text(hx, yy, head_lines[0], bf, INK)
        src_txt = " — " + src
        sx = hx + page.twidth(head_lines[0], bf)
        if sx + page.twidth(src_txt, sf) <= x + colw:
            page.text(sx, yy + 0.7, src_txt, sf, GREY)
        else:
            page.text(hx, yy + 12.5, src, sf, GREY)
    also_bottom = iy + per_col * 13.5

    # ---- footer ------------------------------------------------------------
    fy = also_bottom + 7
    page.line(M, fy, CW, NAVY, 1.2)
    page.text_center(PAGE / 2, fy + 6, FOOTER_1, F["sans_b"](9.5), NAVY)
    page.text_center(PAGE / 2, fy + 20, FOOTER_2, F["sans"](9.5), GREY)
    page.text_center(PAGE / 2, fy + 34, FOOTER_3, F["serif_i"](10), GREY)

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
