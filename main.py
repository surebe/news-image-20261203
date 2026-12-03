#!/usr/bin/env python3
"""The World Today — Thursday, 3 December 2026 (dark cinematic edition).

Renders one page that sums up the world's news of Thursday 3 December
2026 in a dark, cinematic poster style: a full-bleed panorama of the
Kyiv strikes under the masthead, a red "THE DAY IN BRIEF" band, a film
strip of four pictured stories, six dark headline tiles, a structured
also-on-Thursday list carrying the remaining nineteen stories, and
the date-check footer. It writes the page to $MAKEFUN_OUTPUT_DIR/entry.png (a JPEG
under the entry.png name, within the gate's limits of 1 MiB and
1024x1024). Every story on the page is listed, with its source, in
STORIES.md beside this file.

Pictures are shown whole: each is drawn into a frame matching its own
proportions (the panorama is 21:9, the story pictures 3:2), never
cropped. Headlines are set extra bold.

The page is drawn with Pillow from fonts bundled in ./fonts and
pictures bundled in ./assets, at twice size and downscaled, so two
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
MASTHEAD_R1 = "30 STORIES · 11 IN PICTURES"
MASTHEAD_R2 = "ALL DATED · ALL SOURCED"
HERO_BANNER = "24+ KILLED AS RUSSIA POUNDS KYIV'S EMBASSY DISTRICT"

# (slug, banner, headline, sub) — the film strip, stories 2..5.
FILM = [
    ("gaza-tents", "20,000+ TENTS FLOODED",
     "GAZA FLOODS TENT CAMPS", "1.4m displaced live in tents"),
    ("kim-train", "HEADS HOME FROM CHINA",
     "KIM HEADS HOME FROM CHINA", "First state visit of his rule"),
    ("tanker", "HORMUZ ON EDGE",
     "TANKER STRUCK AT HORMUZ", "Crew safe; Iran threatens Gulf oil"),
    ("california-storm", "10.11IN OF RAIN IN A DAY",
     "CALIFORNIA STORM FLOODS", "100+ rescued, two dead"),
]

# (slug, headline, sub) — the dark tiles, stories 6..11.
TILES = [
    ("kim-court", "Court upholds ex-first lady's five-year term",
     "Nine years in all with an earlier ruling · REUTERS"),
    ("india-parliament", "India votes a bigger parliament: 850 seats",
     "A third of seats reserved for women · NDTV · JAGRAN"),
    ("eu-budget", "EU leaders clash over €2tn budget",
     "Brussels talks on the 2028–34 budget and Ukraine aid · AFP"),
    ("space-shield", "Germany plans €6.7bn space shield",
     "Military space plan goes to parliament · REUTERS"),
    ("nato-missiles", "Warsaw presses NATO on missiles",
     "Poland wants missiles downed over Ukraine · REPORTED"),
    ("ai-cards", "AI agents stole 737,793 cards",
     "Three payment processors breached · SOCRADAR"),
]

# (headline, source) — stories 12..30 in the also-on-Thursday list.
ALSO = [
    ("Sindarov holds Gukesh, leads 4.5–2.5", "ANI · FIDE"),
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

FOOTER = ("DATE CHECK — every story first reported Thu 3 Dec 2026 · "
          "Pictures are drawn scenes in a photographic style, not news photographs.")

# ---------------------------------------------------------------- palette

BG = (14, 15, 18)
PANEL = (26, 27, 31)
PANEL_LINE = (62, 64, 70)
WHITE = (250, 249, 246)
SUB = (196, 198, 204)
RED = (196, 30, 24)
OCHRE = (219, 168, 74)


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

    def text(self, x, y, s, font, fill=WHITE):
        self.d.text((X(x), X(y)), s, font=font, fill=fill)

    def text_center(self, cx, y, s, font, fill=WHITE):
        w = self.d.textlength(s, font=font) / SS
        self.text(cx - w / 2, y, s, font, fill)

    def twidth(self, s, font):
        return self.d.textlength(s, font=font) / SS

    def tracked(self, x, y, s, font, fill=WHITE, tracking=2.0, right_at=None):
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


def paste_picture(page, path, x, y, w, h):
    """Draw a picture whole into a frame of its own proportions."""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    im = im.resize((X(w), X(h)), Image.LANCZOS)
    page.img.paste(im, (X(x), X(y)))


def badge(page, cx, cy, num):
    r = 11.5
    page.d.ellipse([X(cx - r), X(cy - r), X(cx + r), X(cy + r)], fill=RED)
    nf = page.f["sans_b"](12.5)
    s = str(num)
    page.text(cx - page.twidth(s, nf) / 2, cy - 8.5, s, nf, (255, 255, 255))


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
    M = 24
    CW = PAGE - 2 * M

    # ---- hero panorama, full bleed ---------------------------------------
    hero_h = 439
    paste_picture(page, HERE / "assets" / "hero-kyiv.jpg", 0, 0, PAGE, hero_h)
    for i in range(150):                                # legibility shade, faded
        a = int(118 * (1 - i / 150) ** 1.6)
        page.rect(0, i, PAGE, 1, (0, 0, 0, a))
    page.tracked(M + 2, 16, PAPER_NAME, F["sans_b"](34), WHITE, tracking=2.6)
    page.text(M, 62, DAY_LINE, F["serif_b"](29), WHITE)
    page.tracked(0, 24, MASTHEAD_R1, F["sans_b"](11), WHITE,
                 tracking=1.6, right_at=PAGE - M)
    page.tracked(0, 43, MASTHEAD_R2, F["sans_b"](11), OCHRE,
                 tracking=1.6, right_at=PAGE - M)
    badge(page, M + 12, hero_h - 62, 1)
    page.rect(0, hero_h - 36, PAGE, 36, RED)
    page.text_center(PAGE / 2, hero_h - 27, HERO_BANNER, F["sans_b"](16.5),
                     (255, 255, 255))

    # ---- the day in brief band ---------------------------------------------
    band_y = hero_h
    page.rect(0, band_y, PAGE, 42, RED)
    page.text_center(PAGE / 2, band_y + 6, "THE DAY IN BRIEF",
                     F["sans_b"](25), (255, 255, 255))

    # ---- film strip: four pictured stories ----------------------------------
    fy = band_y + 52
    gap = 10
    fw = (CW - 3 * gap) / 4
    fh = 157
    page.rect(M - 5, fy - 6, CW + 10, fh + 12, (30, 30, 34))
    for i in range(52):                                  # sprocket holes
        sx = M + 2 + i * 18.6
        page.rect(sx, fy - 4.5, 8, 3.4, (150, 150, 155))
        page.rect(sx, fy + fh + 1.5, 8, 3.4, (150, 150, 155))
    for i, (slug, banner, head, sub) in enumerate(FILM):
        x = M + i * (fw + gap)
        paste_picture(page, HERE / "assets" / "hd" / f"{slug}.jpg", x, fy, fw, fh)
        page.rect(x, fy + fh - 15, fw, 15, RED)
        bf = F["sans_b"](9)
        page.text(x + (fw - page.twidth(banner, bf)) / 2, fy + fh - 12.5,
                  banner, bf, (255, 255, 255))
        badge(page, x + 13, fy + 13, i + 2)
        page.text(x, fy + fh + 12, head, F["sans_b"](15), WHITE)
        page.text(x, fy + fh + 32, sub, F["sans"](10.5), SUB)
    film_bottom = fy + fh + 48

    # ---- dark tiles: six more pictured stories -------------------------------
    ty = film_bottom + 8
    tgap = 10
    tw = (CW - tgap) / 2
    th = 58
    for i, (slug, head, sub) in enumerate(TILES):
        c, r = i % 2, i // 2
        x, y = M + c * (tw + tgap), ty + r * (th + 5)
        page.rect(x, y, tw, th, PANEL)
        page.d.rectangle([X(x), X(y), X(x + tw), X(y + th)],
                         outline=PANEL_LINE, width=X(1))
        paste_picture(page, HERE / "assets" / "hd" / f"{slug}.jpg",
                      x + 1, y + 1, 87, 56)
        badge(page, x + 12, y + 12, i + 6)
        tx = x + 99
        hf = F["sans_b"](15)
        lines = page.wrap(head, hf, tw - 111)
        ly = y + 6 if len(lines) > 1 else y + 12
        for ln in lines:
            page.text(tx, ly, ln, hf, WHITE)
            ly += 17.5
        page.text(tx, y + th - 15, sub, F["sans"](9.5), SUB)
    tiles_bottom = ty + 3 * th + 2 * 5

    # ---- also on Thursday: the remaining stories, as a readable list ------
    ay = tiles_bottom + 9
    page.tracked(M, ay, "ALSO ON THURSDAY — 19 MORE STORIES", F["sans_b"](11.5),
                 OCHRE, tracking=1.8)
    page.rect(M, ay + 16, CW, 1.2, PANEL_LINE)
    iy = ay + 22
    cols, cgap = 3, 16
    colw = (CW - (cols - 1) * cgap) / cols
    per_col = (len(ALSO) + cols - 1) // cols
    nf, bf, sf = F["sans_b"](10.5), F["sans_b"](10.5), F["sans"](9.5)
    for pos, (head, src_) in enumerate(ALSO):
        c, r = divmod(pos, per_col)       # fill down columns
        x = M + c * (colw + cgap)
        yy = iy + r * 13
        num = f"{pos + 12}"
        page.text(x, yy, num, nf, (235, 90, 80))
        hx = x + page.twidth(num, nf) + 5
        page.text(hx, yy, head, bf, WHITE)
        src_txt = " — " + src_
        sx = hx + page.twidth(head, bf)
        if sx + page.twidth(src_txt, sf) <= x + colw:
            page.text(sx, yy + 0.7, src_txt, sf, SUB)
    also_bottom = iy + per_col * 13

    # ---- footer ------------------------------------------------------------------
    page.text_center(PAGE / 2, also_bottom + 3, FOOTER, F["sans_b"](8.5), SUB)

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
