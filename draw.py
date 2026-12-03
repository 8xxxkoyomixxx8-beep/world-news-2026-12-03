#!/usr/bin/env python3
"""Draw the front page for Thursday 3 December 2026 as entry.png.

Renders a one-page newspaper, "THE WORLD IN ONE PAGE", with PIL:
a masthead, a large red date line, one lead story card, a 2x2 grid
of four more stories, a split bottom card and a footer ticker.
Every story is fitted to its card: headline and body shrink until
their wrapped lines fit the card's height, so nothing overflows.
The drawing is fully deterministic: same code, same PNG bytes.
"""

from PIL import Image, ImageDraw, ImageFont

W = H = 1024
OUT = "entry.png"

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

PAPER = (248, 244, 232)
CARD = (255, 254, 247)
INK = (24, 22, 18)
MUTED = (96, 90, 78)
RED = (176, 0, 27)
RULE = (24, 22, 18)
BODY_INK = (52, 48, 40)


def font(path, size):
    return ImageFont.truetype(path, size)


def text_w(draw, s, fnt):
    return draw.textlength(s, font=fnt)


def fit_single(draw, s, path, start, min_size, max_w):
    """Largest size <= start whose single line fits max_w."""
    size = start
    while size > min_size and text_w(draw, s, font(path, size)) > max_w:
        size -= 1
    return font(path, size)


def wrap(draw, s, fnt, max_w):
    """Greedy word wrap; returns the list of lines."""
    lines, cur = [], ""
    for word in s.split():
        trial = word if not cur else cur + " " + word
        if text_w(draw, trial, fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_story(draw, w, headline, body, head_start, body_start, avail_h):
    """Shrink headline/body sizes until the wrapped text fits avail_h.

    Returns (head_size, body_size). Body shrinks first, then the
    headline, so the headline stays as large as the card allows.
    """
    hs, bs = head_start, body_start
    while True:
        hl = wrap(draw, headline, font(SERIF_B, hs), w)
        bl = wrap(draw, body, font(SERIF, bs), w)
        total = int(hs * 1.12) * len(hl) + 6 + int(bs * 1.22) * len(bl)
        if total <= avail_h:
            return hs, bs
        if bs > 14:
            bs -= 1
        elif hs > 16:
            hs -= 1
        else:
            return hs, bs


def draw_lines(draw, x, y, lines, fnt, lh, fill):
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += lh
    return y


def card(draw, box, accent=None):
    draw.rounded_rectangle(box, radius=10, fill=CARD, outline=INK, width=2)
    if accent:
        x0, y0, x1, y1 = box
        draw.rounded_rectangle([x0, y0, x0 + 12, y1], radius=6, fill=accent)
        draw.rectangle([x0 + 6, y0, x0 + 12, y1], fill=accent)


def kicker(draw, x, y, s, colour):
    fnt = font(SANS_B, 17)
    draw.rectangle([x, y + 2, x + 12, y + 16], fill=colour)
    draw.text((x + 20, y), s, font=fnt, fill=colour)
    return y + 26


def story(draw, box, kick, kick_colour, headline, body, head_start,
          body_start=20, accent=None):
    card(draw, box, accent=accent)
    x0, y0, x1, y1 = box
    x = x0 + (34 if accent else 22)
    w = (x1 - x0) - (56 if accent else 40)
    avail = (y1 - y0) - 14 - 26 - 10
    hs, bs = fit_story(draw, w, headline, body, head_start, body_start,
                       avail)
    y = kicker(draw, x, y0 + 14, kick, kick_colour)
    y = draw_lines(draw, x, y, wrap(draw, headline, font(SERIF_B, hs), w),
                   font(SERIF_B, hs), int(hs * 1.12), INK)
    draw_lines(draw, x, y + 6, wrap(draw, body, font(SERIF, bs), w),
               font(SERIF, bs), int(bs * 1.22), BODY_INK)


def main():
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)

    # Outer frame: double rule.
    draw.rectangle([14, 14, W - 14, H - 14], outline=INK, width=3)
    draw.rectangle([22, 22, W - 22, H - 22], outline=INK, width=1)

    # Masthead.
    mast = "THE WORLD IN ONE PAGE"
    fnt = fit_single(draw, mast, SERIF_B, 68, 30, 940)
    tw = text_w(draw, mast, fnt)
    draw.text(((W - tw) / 2, 36), mast, font=fnt, fill=INK)
    draw.rectangle([44, 116, W - 44, 121], fill=RULE)
    draw.rectangle([44, 126, W - 44, 128], fill=RULE)

    # Date line: the day, big and red, impossible to miss.
    date = "THURSDAY 3 DECEMBER 2026"
    fnt = fit_single(draw, date, SANS_B, 54, 24, 940)
    tw = text_w(draw, date, fnt)
    draw.text(((W - tw) / 2, 138), date, font=fnt, fill=RED)
    sub = "THE WORLD'S NEWS OF ONE DAY, SUMMED UP ON ONE PAGE"
    fnt = fit_single(draw, sub, SANS, 17, 10, 900)
    tw = text_w(draw, sub, fnt)
    draw.text(((W - tw) / 2, 202), sub, font=fnt, fill=MUTED)
    draw.rectangle([44, 226, W - 44, 228], fill=RULE)

    # Lead story.
    story(draw, [44, 238, W - 44, 410], "FINANCE — OBITUARY", RED,
          "Warren Buffett dies at 96",
          "The legendary Berkshire Hathaway investor's death draws "
          "tributes from financial leaders worldwide.",
          56, body_start=25, accent=RED)

    # 2x2 grid.
    gx0, gx1 = 44, W - 44
    gap = 14
    cw = (gx1 - gx0 - gap) // 2
    rows = [(422, 590), (602, 770)]
    cells = [
        ("ASIA", (20, 90, 160),
         "Kim Jong Un in Beijing for first state visit in 15 years",
         "Xi Jinping rolls out the red carpet; the two agree to deepen "
         "China–North Korea ties."),
        ("UNITED STATES", (150, 40, 40),
         "Senate passes Epstein files bill, sends it to Trump",
         "The bill lets states and victims sue over the files."),
        ("INDIA", (200, 110, 0),
         "India expands parliament to 850 seats",
         "The Lok Sabha passes the delimitation and women's reservation "
         "bills, with a 33% women's quota."),
        ("DEFENCE", (60, 60, 130),
         "Pentagon: China tested a space weapon",
         "US officials say the recent test could target satellites."),
    ]
    for i, (kick, colour, head, body) in enumerate(cells):
        r, c = divmod(i, 2)
        x0 = gx0 + c * (cw + gap)
        story(draw, [x0, rows[r][0], x0 + cw, rows[r][1]], kick, colour,
              head, body, 29)

    # Split bottom card.
    by0, by1 = 782, 920
    half = (gx1 - gx0 - gap) // 2
    story(draw, [gx0, by0, gx0 + half, by1], "UNITED STATES — WEATHER",
          (30, 110, 150), "California floods",
          "Extreme rainfall slams Southern California with floods and "
          "mudslides; flash-flood warnings in Los Angeles.",
          30, body_start=19)
    story(draw, [gx0 + half + gap, by0, gx1, by1], "LANGUAGE", (120, 60, 140),
          "Oxford word of the year: 'slopaganda'",
          "Named amid the spread of AI-generated propaganda.",
          27, body_start=19)

    # Footer ticker.
    draw.rectangle([44, 930, W - 44, 1000], fill=INK)
    ticker = ("INDIA–NEW ZEALAND TEST ENDS IN DRAW, SERIES 0-0  •  "
              "TATA SONS PUTS ₹11,500 CRORE INTO AIR INDIA  •  "
              "HAITI OPENS NEW PUBLIC HOSPITAL IN GANGS' SHADOW")
    size = 21
    while size > 12:
        fnt = font(SANS_B, size)
        lines = wrap(draw, ticker, fnt, 920)
        if len(lines) <= 2:
            break
        size -= 1
    fnt = font(SANS_B, size)
    lines = wrap(draw, ticker, fnt, 920)
    lh = int(size * 1.3)
    ty = 965 - (lh * len(lines)) // 2 - size // 2
    for line in lines:
        tw = text_w(draw, line, fnt)
        draw.text(((W - tw) / 2, ty), line, font=fnt, fill=(250, 246, 230))
        ty += lh

    img.save(OUT, format="PNG")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
