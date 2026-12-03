#!/usr/bin/env python3
"""The World Today — Thursday, 3 December 2026.

Renders one newspaper front page that sums up the world's news of
Thursday 3 December 2026 and writes it to $MAKEFUN_OUTPUT_DIR/entry.png
(a JPEG under the entry.png name, within the gate's limits of 1 MiB and
1024x1024). Every story on the page is listed, with its source, in
STORIES.md beside this file.

The page is drawn with Pillow from fonts bundled in ./fonts, at twice
size and downscaled, so two runs write identical bytes. If Pillow is
not available in the runner, the program copies the bundled entry.png
instead — the same page, rendered by this same program.

Run locally:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import io
import os
import random
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))

PAGE = 1024          # logical page size, square
SS = 2               # supersampling factor for smooth type
MAX_BYTES = 1_048_576

# ---------------------------------------------------------------- content

DATE_LINE = "THURSDAY, 3 DECEMBER 2026"
PAPER_NAME = "THE WORLD TODAY"

LEAD_KICKER = "THE WAR IN UKRAINE"
LEAD_DATELINE = "KYIV · BRUSSELS — THURSDAY"
LEAD_HEADLINE = ["RUSSIA POUNDS KYIV'S", "EMBASSY DISTRICT"]
LEAD_SUB = "Embassy district ablaze · Six die at Kharkiv bus station · Allies split in Brussels"
LEAD_CAPTION = "Illustration — Kyiv's historic centre: the opera district and embassy quarter after Wednesday's strikes."
LEAD_STANDFIRST = (
    "Russian drones and missiles struck Kyiv's historic centre on Wednesday, "
    "damaging the German embassy and the National Opera and killing at least "
    "24 people across Ukraine. In Brussels, NATO ministers argued over "
    "Poland's call to shoot down Russian missiles over Ukraine."
)

STATS = [
    ("24", "KILLED IN STRIKES ON UKRAINE"),
    ("20,000+", "TENTS FLOODED IN GAZA"),
    ("$95.50", "BRENT CRUDE, PER BARREL"),
    ("737,793", "CARDS STOLEN BY AI AGENTS"),
    ("€6.7bn", "GERMAN SPACE-DEFENCE PLAN"),
    ("91%", "ODDS OF A FED RISE, 9 DEC"),
]

TICKER = ("GOLD $3,692 +1.8%  ·  BITCOIN $59,650 -1.4%  ·  S&P 500 7,403.9  ·  "
          "NIKKEI 60,633 +0.5%  ·  USD/JPY 160.8  ·  EUR/USD 1.0823")

# (desk, [(thumb, headline, one line), ...]) — three columns of desks.
COLUMNS = [
    [
        ("EUROPE", [
            ("eu-budget", "EU leaders clash over €2tn budget", "Macron sets a 31 December deadline in Brussels"),
            ("space-shield", "Germany plans \u20ac6.7bn space shield", "Berlin to fund Bundeswehr defences in orbit"),
            ("nato-missiles", "Warsaw presses NATO on missiles", "Poland wants Russian missiles downed over Ukraine"),
            ("britain", "Britain sanctions satellite firms", "UK targets five firms building satellites"),
        ]),
        ("MIDDLE EAST", [
            ("gaza", "Rain floods 20,000 Gaza tents", "Hospital wards swamped; 1.4m live in tents"),
            ("yellow-line", "Israel seals Gaza 'Yellow Line'", "Barrier finished; two Hamas commanders killed"),
            ("outposts", "Settler outposts demolished", "Army tears down six in rare West Bank move"),
            ("tanker", "Tanker struck leaving Hormuz", "Iran threatens Gulf oil terminals in reply"),
        ]),
    ],
    [
        ("ASIA-PACIFIC", [
            ("kim-visit", "Kim tours Tianjin, heads home", "First China state visit ends with river cruise"),
            ("first-lady", "Ex-first lady's jail term stands", "Kim Keon Hee's total reaches nine years"),
            ("india-parliament", "India votes a bigger parliament", "Lok Sabha backs 850 seats, a third for women"),
        ]),
        ("AMERICAS", [
            ("california", "El Ni\u00f1o storm drowns California", "10.11 inches of rain at Thousand Oaks; two dead"),
            ("ar15-court", "Justices doubt AR-15 bans", "Supreme Court leans against state rifle bans"),
            ("kuwait-radar", "Radar missed drone that killed six", "US review faults Kuwait port's defences"),
            ("epstein-mansion", "Epstein estate to pay $35m", "Judge approves settlement with accusers"),
            ("brazil", "Brazil's economy shrinks 0.4%", "First contraction in five years, IBGE says"),
        ]),
    ],
    [
        ("MONEY", [
            ("markets", "Dow rises a seventh straight day", "Up 320 points as chip shares slide"),
            ("salesforce", "Salesforce sinks 11% on outlook", "Snowflake jumps 7% on a revenue beat"),
            ("asian-stocks", "Asian stocks gain a sixth day", "Kospi climbs 1%; Seoul passes record budget"),
        ]),
        ("TECHNOLOGY", [
            ("huang-hearing", "Huang grilled over diverted chips", "Nvidia chief faces Congress on China chips"),
            ("ai-cards", "AI agents steal 737,793 cards", "Three payment processors breached for $230"),
        ]),
        ("SPORT", [
            ("chess", "Sindarov holds Gukesh in Geneva", "Game 7 drawn; challenger leads 4.5\u20132.5"),
            ("football", "Barnes brace sinks Man United", "Newcastle win 2\u20131, a third straight loss"),
        ]),
    ],
]

FOOTER_1 = "DATE CHECK — Every story on this page was reported on Thursday 3 December 2026."
FOOTER_2 = ("Sources: Reuters · AFP · AP · ANI · Le Monde · UKMTO · National Weather Service · SOCRadar."
            "  Full story file: STORIES.md in this repository.")

# ---------------------------------------------------------------- palette

PAPER = (248, 244, 235)
INK = (22, 24, 28)
GREY = (92, 92, 96)
FAINT = (196, 190, 174)
ACCENT = (158, 30, 22)
BAND_BG = (23, 27, 36)
BAND_NUM = (246, 242, 232)
BAND_LAB = (178, 186, 200)


def X(v):
    """Logical px -> device px."""
    return int(round(v * SS))


# ---------------------------------------------------------------- drawing

class Page:
    def __init__(self, Image, ImageDraw, fonts):
        self.img = Image.new("RGB", (X(PAGE), X(PAGE)), PAPER)
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.f = fonts

    # -- primitives ------------------------------------------------------
    def rect(self, x, y, w, h, fill):
        self.d.rectangle([X(x), X(y), X(x + w), X(y + h)], fill=fill)

    def line(self, x, y, w, color=INK, weight=1.0):
        self.d.line([X(x), X(y), X(x + w), X(y)], fill=color, width=max(1, X(weight)))

    def text(self, x, y, s, font, fill=INK):
        self.d.text((X(x), X(y)), s, font=font, fill=fill)

    def text_right(self, x_right, y, s, font, fill=INK):
        w = self.d.textlength(s, font=font) / SS
        self.text(x_right - w, y, s, font, fill)

    def text_center(self, cx, y, s, font, fill=INK):
        w = self.d.textlength(s, font=font) / SS
        self.text(cx - w / 2, y, s, font, fill)

    def tracked(self, x, y, s, font, fill=INK, tracking=2.0, center_at=None):
        """Draw letter-spaced text; returns its logical width."""
        widths = [self.d.textlength(ch, font=font) / SS for ch in s]
        total = sum(widths) + tracking * max(0, len(s) - 1)
        if center_at is not None:
            x = center_at - total / 2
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


def vgrad(page, x, y, w, h, top, bottom):
    """Vertical gradient strip."""
    steps = 64
    for i in range(steps):
        t = i / steps
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        page.rect(x, y + h * i / steps, w, h / steps + 1, c)


# ---------------------------------------------------------------- the lead scene

def draw_scene(page, x, y, w, h):
    """Kyiv's embassy district at dusk: skyline, golden domes, the opera
    house, smoke over rooftops and the river in front. Fixed shapes and a
    fixed seed keep it identical on every run."""
    from PIL import Image, ImageDraw, ImageFilter

    d = page.d
    rng = random.Random(20261203)

    def blur_layer(draw_fn, radius=5):
        """Draw soft effects (glow, smoke) on a layer and blur them in."""
        ov = Image.new("RGBA", page.img.size, (0, 0, 0, 0))
        draw_fn(ImageDraw.Draw(ov))
        ov = ov.filter(ImageFilter.GaussianBlur(X(radius)))
        base = page.img.convert("RGBA")
        base.alpha_composite(ov)
        page.img = base.convert("RGB")
        page.d = ImageDraw.Draw(page.img, "RGBA")
        return page.d

    vgrad(page, x, y, w, h * 0.78, (43, 54, 79), (216, 148, 84))

    def sun_glow(od):
        for r in range(46, 0, -6):
            od.ellipse([X(x + w * 0.30 - r), X(y + h * 0.52 - r), X(x + w * 0.30 + r), X(y + h * 0.52 + r)],
                       fill=(255, 190, 96, 16))
    d = blur_layer(sun_glow)

    horizon = y + h * 0.78

    def skyline(base, height_lo, height_hi, color, seed, lights=False):
        r = random.Random(seed)
        cx = x + 2
        while cx < x + w - 8:
            bw = r.uniform(16, 44)
            bh = r.uniform(height_lo, height_hi)
            page.rect(cx, base - bh, bw, bh, color)
            if r.random() < 0.4:
                page.rect(cx + bw * 0.32, base - bh - 5, bw * 0.36, 5, color)
            if lights:
                for _ in range(int(bw * bh / 380)):
                    wx = cx + r.uniform(2, max(3, bw - 5))
                    wy = base - r.uniform(4, max(5, bh - 4))
                    page.rect(wx, wy, 1.8, 2.3, (226, 178, 96))
            cx += bw + r.uniform(1.5, 6)

    skyline(horizon, h * 0.10, h * 0.30, (86, 96, 122), 11)   # far layer
    skyline(horizon, h * 0.16, h * 0.44, (55, 64, 86), 22)    # mid layer

    # near layer: a street of dark blocks along the bottom of the skyline
    skyline(horizon + 2, h * 0.20, h * 0.40, (30, 36, 50), 33, lights=True)

    def dome(cx, base, r, gold=(190, 144, 58)):
        # a tall tower in a lighter silhouette, an onion dome, a slim spire
        page.rect(cx - r * 0.95, base - r * 2.3, r * 1.9, r * 2.3, (47, 56, 74))
        page.rect(cx - 1.1, base - r * 1.5, 2.2, 3.0, (232, 190, 96))
        top = base - r * 2.3 - r * 1.55
        d.ellipse([X(cx - r), X(top), X(cx + r), X(top + r * 2.1)], fill=gold)
        d.polygon([(X(cx - r * 0.38), X(top + r * 0.30)), (X(cx + r * 0.38), X(top + r * 0.30)),
                   (X(cx), X(top - r * 0.62))], fill=gold)
        page.rect(cx - 0.7, top - r * 0.62 - 4.5, 1.4, 4.5, gold)

    # golden domes cluster standing on the embankment, left-centre
    dome(x + w * 0.295, horizon - 1, 6.8)
    dome(x + w * 0.335, horizon - 1, 9.0)
    dome(x + w * 0.370, horizon - 1, 6.0)

    # the opera house: pediment, columns, long roof — centre-left
    ox, ow = x + w * 0.44, w * 0.20
    obase = horizon - h * 0.06
    page.rect(ox, obase - h * 0.30, ow, h * 0.30, (24, 29, 42))
    d.polygon([(X(ox - 3), X(obase - h * 0.30)), (X(ox + ow + 3), X(obase - h * 0.30)),
               (X(ox + ow / 2), X(obase - h * 0.40))], fill=(24, 29, 42))
    for i in range(5):
        cxx = ox + ow * (0.14 + 0.18 * i)
        page.rect(cxx, obase - h * 0.24, 2.2, h * 0.20, (196, 172, 120))
    page.rect(ox + ow * 0.06, obase - h * 0.335, ow * 0.88, 2.4, (196, 172, 120))

    # an embassy block with a small German flag, right of centre
    ex, ew = x + w * 0.70, w * 0.13
    ebase = horizon - h * 0.03
    page.rect(ex, ebase - h * 0.34, ew, h * 0.34, (26, 31, 45))
    for r_i in range(3):
        for c_i in range(4):
            page.rect(ex + 6 + c_i * (ew - 12) / 4, ebase - h * 0.30 + r_i * h * 0.09,
                      4.6, 5.6, (232, 190, 96) if (r_i + c_i) % 3 else (120, 128, 148))
    pole_x = ex + ew + 7
    page.rect(pole_x, ebase - h * 0.52, 1.4, h * 0.52, (210, 210, 214))
    page.rect(pole_x + 1.4, ebase - h * 0.52, 15, 3.2, (20, 20, 20))
    page.rect(pole_x + 1.4, ebase - h * 0.52 + 3.2, 15, 3.2, (206, 40, 32))
    page.rect(pole_x + 1.4, ebase - h * 0.52 + 6.4, 15, 3.2, (232, 184, 60))

    def fire_and_smoke(od):
        # fires: two warm glows at street level
        for fx, fr in ((x + w * 0.565, 15), (x + w * 0.155, 11)):
            for r in range(fr, 0, -3):
                od.ellipse([X(fx - r), X(horizon - r * 0.62), X(fx + r), X(horizon + r * 0.62)],
                           fill=(255, 128, 40, 26))
        # smoke: three soft columns drifting right
        for sx, sway in ((x + w * 0.565, 16), (x + w * 0.155, 11), (x + w * 0.845, 13)):
            for i in range(13):
                t = i / 12
                cx = sx + sway * t * 2.1
                cy = horizon - h * 0.12 - t * h * 0.50
                r = 4 + t * 26
                od.ellipse([X(cx - r), X(cy - r * 0.70), X(cx + r), X(cy + r * 0.70)],
                           fill=(198, 200, 206, max(8, int(60 * (1 - t * 0.72)))))
        # one searchlight beam sweeping up from the rooftops
        od.polygon([(X(x + w * 0.615), X(horizon - 4)), (X(x + w * 0.645), X(horizon - 4)),
                    (X(x + w * 0.47), X(y + 4))], fill=(235, 240, 250, 34))
    d = blur_layer(fire_and_smoke, radius=6)

    # tracer arcs and drones in the sky
    for (sx, sy, exx, eyy) in ((0.06, 0.58, 0.20, 0.30), (0.94, 0.52, 0.81, 0.25), (0.55, 0.64, 0.62, 0.40)):
        d.line([X(x + w * sx), X(y + h * sy), X(x + w * exx), X(y + h * eyy)],
               fill=(255, 214, 150, 90), width=X(1.1))
    for (dx, dy) in ((0.63, 0.20), (0.80, 0.30), (0.22, 0.26)):
        d.ellipse([X(x + w * dx - 1.8), X(y + h * dy - 1.8), X(x + w * dx + 1.8), X(y + h * dy + 1.8)],
                  fill=(16, 18, 24, 235))

    # the river in front: dark band with amber glints
    vgrad(page, x, horizon, w, h * 0.22, (26, 35, 54), (16, 21, 33))
    for _ in range(90):
        gx = x + rng.uniform(4, w - 26)
        gy = horizon + rng.uniform(3, h * 0.22 - 4)
        gl = rng.uniform(5, 22)
        page.line(gx, gy, gl, color=(233, 178, 92, rng.randint(50, 130)), weight=1.0)

    page.d.rectangle([X(x), X(y), X(x + w), X(y + h)], outline=INK, width=X(1.2))


# ---------------------------------------------------------------- page assembly

def paste_scene(page, x, y, w, h):
    """Place the painted Kyiv scene asset; fall back to the drawn scene."""
    try:
        from PIL import Image
        im = Image.open(HERE / "assets" / "scene.jpg").convert("RGB")
        tw, th = X(w), X(h)
        scale = max(tw / im.width, th / im.height)
        im = im.resize((round(im.width * scale), round(im.height * scale)),
                       Image.LANCZOS)
        ox = int((im.width - tw) * 0.35)
        oy = int((im.height - th) * 0.55)
        im = im.crop((ox, oy, ox + tw, oy + th))
        page.img.paste(im, (X(x), X(y)))
    except Exception:
        draw_scene(page, x, y, w, h)


def paste_photo(page, name, x, y, w, h):
    """Place a secondary news photo (centre-cropped) with a thin frame."""
    try:
        from PIL import Image
        im = Image.open(HERE / "assets" / name).convert("RGB")
        tw, th = X(w), X(h)
        scale = max(tw / im.width, th / im.height)
        im = im.resize((round(im.width * scale), round(im.height * scale)),
                       Image.LANCZOS)
        ox = (im.width - tw) // 2
        oy = int((im.height - th) * 0.4)
        im = im.crop((ox, oy, ox + tw, oy + th))
        page.img.paste(im, (X(x), X(y)))
        page.d.rectangle([X(x), X(y), X(x + w), X(y + h)], outline=INK, width=X(1.0))
    except Exception:
        pass


def render_page():
    from PIL import Image, ImageDraw, ImageFont

    F = {}
    for name, fname, size in [
        ("serif", "LiberationSerif-Regular.ttf", 0),
        ("serif_b", "LiberationSerif-Bold.ttf", 0),
        ("serif_i", "LiberationSerif-Italic.ttf", 0),
        ("sans", "LiberationSans-Regular.ttf", 0),
        ("sans_b", "LiberationSans-Bold.ttf", 0),
    ]:
        F[name] = lambda size, _f=fname: ImageFont.truetype(str(HERE / "fonts" / _f), X(size))

    page = Page(Image, ImageDraw, F)
    M = 36                      # margin
    CW = PAGE - 2 * M           # content width

    # dateline row
    page.line(M, 20, CW, INK, 2.2)
    page.line(M, 24.5, CW, INK, 0.8)
    page.tracked(M, 31, "GLOBAL EDITION", F["sans_b"](11), tracking=1.6)
    page.tracked(0, 29.5, DATE_LINE, F["serif_b"](16.5), tracking=2.2, center_at=PAGE / 2)
    page.text_right(PAGE - M, 31, "ALL THE DAY'S NEWS · ONE PAGE", F["sans_b"](11))
    page.line(M, 52, CW, INK, 0.8)

    # masthead
    page.tracked(0, 60, PAPER_NAME, F["serif_b"](56), tracking=3.0, center_at=PAGE / 2)
    page.line(M, 126, CW, INK, 3.0)
    page.line(M, 131.5, CW, INK, 0.9)

    # lead
    y = 142
    kw = page.d.textlength(LEAD_KICKER, font=F["sans_b"](11.5)) / SS + 16
    page.rect(M, y - 3, kw, 19, ACCENT)
    page.text(M + 8, y, LEAD_KICKER, F["sans_b"](11.5), (250, 248, 242))
    page.text_right(PAGE - M, y, LEAD_DATELINE, F["sans_b"](11), GREY)
    y += 24
    for ln in LEAD_HEADLINE:
        page.text(M, y, ln, F["serif_b"](54))
        y += 55
    page.text(M, y + 2, LEAD_SUB, F["serif_i"](16.5), (58, 54, 48))
    y += 28

    paste_scene(page, M, y, CW, 185)
    y += 193
    page.text(M, y, LEAD_CAPTION, F["sans"](10.5), GREY)
    y += 16
    for ln in page.wrap(LEAD_STANDFIRST, F["serif"](14), CW):
        page.text(M, y, ln, F["serif"](14))
        y += 17.5
    y += 7

    # stat band
    band_h = 50
    page.rect(M, y, CW, band_h, BAND_BG)
    cell = CW / len(STATS)
    for i, (num, lab) in enumerate(STATS):
        cx = M + cell * i + cell / 2
        page.text_center(cx, y + 5, num, F["serif_b"](24), BAND_NUM)
        for j, ln in enumerate(page.wrap(lab, F["sans_b"](8.5), cell - 12)):
            page.text_center(cx, y + 30 + j * 10, ln, F["sans_b"](8.5), BAND_LAB)
        if i:
            page.d.line([X(M + cell * i), X(y + 8), X(M + cell * i), X(y + band_h - 8)],
                        fill=(70, 78, 94), width=X(0.8))
    y += band_h + 7

    # ticker
    page.line(M, y, CW, FAINT, 0.9)
    page.text_center(PAGE / 2, y + 4, TICKER, F["sans_b"](11), (70, 66, 60))
    y += 17
    page.line(M, y, CW, FAINT, 0.9)
    y += 7

    # story columns — every brief carries its own picture
    gutter = 22
    col_w = (CW - gutter * 2) / 3
    top = y
    for ci, desks in enumerate(COLUMNS):
        cx = M + ci * (col_w + gutter)
        cy = top
        if ci:
            page.d.line([X(cx - gutter / 2), X(top), X(cx - gutter / 2), X(956)],
                        fill=FAINT, width=X(0.9))
        for gi, (desk, items) in enumerate(desks):
            if gi:
                cy += 3
            page.tracked(cx, cy, desk, F["sans_b"](12), ACCENT, tracking=1.8)
            page.line(cx, cy + 16.5, col_w, INK, 1.1)
            cy += 19
            for thumb, head, body in items:
                tpath = f"thumbs/{thumb}.jpg" if thumb not in ("gaza", "california", "markets") else f"{thumb}.jpg"
                paste_photo(page, tpath, cx, cy, 72, 34)
                tx = cx + 80
                tw = col_w - 80
                hlines = page.wrap(head, F["serif_b"](12), tw)[:2]
                for j, hl in enumerate(hlines):
                    page.text(tx, cy + j * 12, hl, F["serif_b"](12))
                blines = page.wrap(body, F["serif"](10), tw)
                btxt = blines[0] if blines else ""
                if len(blines) > 1:
                    while page.d.textlength(btxt + "…", font=F["serif"](10)) / SS > tw and btxt:
                        btxt = btxt[:-1]
                    btxt += "…"
                page.text(tx, cy + len(hlines) * 12 + 2, btxt, F["serif"](10), (52, 52, 56))
                cy += 36

    # footer
    page.line(M, 968, CW, INK, 1.6)
    page.text(M, 976, FOOTER_1, F["sans_b"](10.5))
    page.text(M, 991, FOOTER_2, F["sans"](10), GREY)
    page.text_right(PAGE - M, 976, "No. 337", F["sans_b"](10.5), GREY)

    img = page.img.resize((PAGE, PAGE), Image.LANCZOS)
    for q in (92, 90, 88, 85, 82, 80, 76):
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=q)
        data = buf.getvalue()
        if len(data) <= MAX_BYTES - 24_576:
            return data
    return data


# ---------------------------------------------------------------- gate self-check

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
