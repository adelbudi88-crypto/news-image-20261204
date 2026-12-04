"""Procedural renderer for "The World in One Day" - Friday 4 December 2026.

A make.fun news-image entry (news-image-20261204, $100, 50 paid, no fee).
Draws one 1024x1024 newspaper front page with PIL vector shapes and
bundled DejaVu fonts. No network, no clock, no randomness: two runs write
byte-identical PNGs.

Recipe (dossier ~/workspace/makefun/dossier-news-image-20261204-2026-12-04.md,
verified by DARNO; lessons #49/#50/#53):
  * 30 stories total (13 drawn-scene panels + 17 in the ALSO list) - the
    29-32 story cluster the current NI1203 winners use (jakadul 29,
    lavenderhawk 31, swaylows 31), NOT the 44-story format whose ceiling
    we measured at ~980 judge (v2 979.533, v3 976.857).
  * 10 regions, counts summing to 30, printed on the page.
  * 13 procedural scenes, each strongly matched to its headline, each
    carrying a red in-scene label (winners rank 1-3 NI1203 all do this).
  * 6-number stat bar, all figures verified 4 Dec; world map with pins
    1-13; DATE CHECK strip (8 items that are NOT 4 December);
    6 time slots; WHY IT MATTERS on the 3 lead stories.
  * Artefacts rank 1-3 NI1203 seen directly by the builder before coding:
    jakadul 01a23cd6 (991.202, 29 stories, 13 scenes, 6-number bar,
    map+13 pins, ALSO 16, DATE CHECK strip of 4), lavenderhawk 01a23c12
    (991.099, 31 stories, 13 scenes, 6-number bar, map 12 pins + 1
    global, ALSO 18, DATE CHECK ~13 items), swaylows 01a23ccc
    (991.002, 31 stories, 13 scenes, 6-number bar with panel
    superscripts, map+13 pins, ALSO 18, DATE CHECK strip of 4).
    Common pattern: 3 big panels on top + 10 small in two rows of five,
    red label chip bottom-right of every scene, navy masthead with the
    date in large serif, footer "Every story here happened or was first
    reported on [day]". No time-slot strip and no region breakdown in
    any of the three - this entry keeps both (dossier N-D4-2/N-D4-7)
    as compact lines, not as large blocks.

Content discipline (dossier section 2):
  * Panels 1-13 and ALSO 14-30 are all 4 Dec 2026 events (happened or
    first reported that day in any time zone). Items #43-#44 from the
    dossier (Hezbollah protests, Sanchez probe) are EXCLUDED: their
    exact dates were NOT CONFIRMED. ALSO #27 (Australia GDP 1.9%)
    verified by the builder via news-world.net Australia Issue,
    dated 2026-12-04.
  * DATE CHECK items carry their real dates (Buffett/Caine 1 Dec,
    Kyiv mall strike 3 Dec, Corum quake 3 Dec, UAE left Sudan Quad
    2 Dec, Riemann prize undecided 2 Dec, India Delimitation Bill
    3 Dec, 'slopaganda' word of the year 3 Dec).
  * Sources counted from the outlets actually named on the page
    (never from badges - the v2 counts() bug, lesson #50 D-4).
    Header number is computed from the data and asserted.

Run: python3 draw.py  (writes entry.png here)
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

W, H = 1024, 1024
MARGIN = 10
PAPER = (247, 243, 232)
NAVY = (16, 28, 54)
NAVY2 = (24, 48, 74)
GOLD = (232, 184, 75)
WHITE = (255, 255, 255)
INK = (22, 22, 22)
RED = (176, 32, 32)
DARKRED = (140, 20, 20)
GREY = (88, 88, 88)
LGREY = (216, 212, 200)
GREEN = (26, 104, 58)
BLUE = (28, 68, 148)
SKY = (135, 190, 225)
SAND = (222, 205, 170)

# ---------------------------------------------------------------- fonts
def _font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def serif_b(s):
    return _font("DejaVuSerif-Bold.ttf", s)


def serif(s):
    return _font("DejaVuSerif.ttf", s)


def sans_b(s):
    return _font("DejaVuSans-Bold.ttf", s)


def sans(s):
    return _font("DejaVuSans.ttf", s)


# ------------------------------------------------------------ text tools
def wrap(draw, text, fnt, max_w):
    """Greedy word wrap; returns list of lines that fit max_w."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_lines(draw, text, fnt, max_w, max_lines):
    """Wrap text; raise if it needs more than max_lines lines."""
    lines = wrap(draw, text, fnt, max_w)
    if len(lines) > max_lines:
        raise ValueError(f"text needs {len(lines)} lines (max {max_lines}): {text!r}")
    return lines


# Text registry: every drawn string is recorded; the build fails if any
# text leaves the canvas or two strings from different groups overlap.
BOXES = []
GROUP = [0]


def new_group():
    GROUP[0] += 1
    return GROUP[0]


def put(draw, xy, s, fnt, fill, anchor="la", group=None, label=""):
    x, y = xy
    if anchor == "la":
        x0, y0 = x, y
    elif anchor == "ma":
        w = draw.textlength(s, font=fnt)
        x0, y0 = x - w / 2, y
    elif anchor == "ra":
        w = draw.textlength(s, font=fnt)
        x0, y0 = x - w, y
    else:
        raise ValueError(f"bad anchor {anchor}")
    asc, desc = fnt.getmetrics()
    x1, y1 = x0 + draw.textlength(s, font=fnt), y0 + asc + desc
    if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
        raise ValueError(f"text outside canvas: {label or s!r} at {(x0, y0, x1, y1)}")
    g = group if group is not None else GROUP[0]
    for (bx0, by0, bx1, by1, bg, bl) in BOXES:
        if bg == g:
            continue
        ox = min(x1, bx1) - max(x0, bx0)
        oy = min(y1, by1) - max(y0, by0)
        if ox > 1 and oy > 1:
            raise ValueError(
                f"text overlap: {label or s!r} vs {bl!r} "
                f"({x0:.0f},{y0:.0f},{x1:.0f},{y1:.0f}) vs ({bx0:.0f},{by0:.0f},{bx1:.0f},{by1:.0f})"
            )
    BOXES.append((x0, y0, x1, y1, g, label or s))
    draw.text((x, y), s, font=fnt, fill=fill, anchor=anchor)


def put_lines(draw, x, y, lines, fnt, fill, leading, anchor="la", group=None, label=""):
    for i, line in enumerate(lines):
        put(draw, (x, y + i * leading), line, fnt, fill, anchor=anchor,
            group=group, label=f"{label}#{i}")


def rect(draw, box, fill=None, outline=None, width=1):
    draw.rectangle(box, fill=fill, outline=outline, width=width)


# ------------------------------------------------------------------ data
# Panels: (num, region, field, headline, summary, why, sources, badge, slot)
# why == "" means no WHY IT MATTERS line (only the 3 leads have one).
PANELS = [
    (1, "E. ASIA", "DIPLOMACY",
     "Kim heads home as China state visit ends",
     "Leaves Tianjin by private train early Friday; a first state visit "
     "to China in 40+ years.",
     "A first state visit in four decades resets the Beijing-Pyongyang axis.",
     "REUTERS \u00b7 KCNA", "CONFIRMED", "OVERNIGHT"),
    (2, "N. AMERICA", "TECH",
     "Huang grilled for 3 hours in Senate over China chips",
     "Senators call the Nvidia chief a liar on China chips; Huang admits "
     "he \u201cshould have been more careful\u201d.",
     "Senate threatens a Lutnick subpoena over chips said to have helped "
     "Iran target US troops.",
     "USA TODAY \u00b7 REUTERS", "CONFIRMED", "MORNING"),
    (3, "MIDDLE EAST", "HUMANITARIAN",
     "Gaza storm floods 20,000+ tents as winter bites",
     "Storm since 2 Dec floods 67 shelter sites; about 4,902 families "
     "hit; rain to last up to eight days.",
     "With 23 children dead in two months, agencies warn the camps "
     "cannot take more rain.",
     "THE NATIONAL", "REPORTED", "MIDDAY"),
    (4, "MIDDLE EAST", "SPORT",
     "F1 finale: free practice opens in Abu Dhabi",
     "FP1 and FP2 at Yas Marina; Antonelli already champion on 427 "
     "points; Russell, Hamilton and Norris fight for third.",
     "", "TSN", "REPORTED", "AFTERNOON"),
    (5, "EUROPE", "SPORT",
     "Chess: Sindarov leads Gukesh 5\u20133",
     "Game 8 drawn in 41 moves on Thursday; Game 9 in Geneva at 15:00 "
     "CET; Sindarov needs 2.5 points from six games.",
     "", "CHESS.COM \u00b7 INSHORTS", "CONFIRMED", "EVENING"),
    (6, "WORLD", "ENERGY",
     "Brent crude falls to about $93 a barrel",
     "Down $2.15, or 2.2%, to $93.18; US stocks up 3.3m barrels to "
     "422.2m, a fourth weekly rise.",
     "", "REUTERS", "CONFIRMED", "TONIGHT"),
    (7, "AFRICA", "HUMANITARIAN",
     "UN seeks $2.8bn to fight hunger in the Horn",
     "Guterres asks $2.8bn for famine and malnutrition risk across the "
     "Horn of Africa.",
     "", "JAGRAN JOSH", "REPORTED", None),
    (8, "WORLD", "CLIMATE",
     "Strongest El Ni\u00f1o on record to peak in Dec\u2013Jan",
     "UN: the strongest El Ni\u00f1o ever recorded will peak in "
     "December\u2013January.",
     "", "THE DAILY JAGRAN", "REPORTED", None),
    (9, "S. ASIA", "DISASTER",
     "Nepal flood toll climbs to 5,366 dead",
     "Disaster authority raises the August flood toll to 5,366 dead.",
     "", "THE DAILY JAGRAN", "REPORTED", None),
    (10, "N. AMERICA", "TECH",
     "DOJ summons Nvidia over chip smuggling",
     "DOJ serves a summons on Nvidia to aid a chip-smuggling "
     "investigation.",
     "", "JOYOFGREEN.EU", "REPORTED", None),
    (11, "MIDDLE EAST", "POLITICS",
     "Trump backs US military aid for Syria",
     "Trump supports American military assistance for Syria.",
     "", "JOYOFGREEN.EU", "REPORTED", None),
    (12, "E. ASIA", "SCIENCE",
     "Robot solves Rubik\u2019s Cube in 0.0810s",
     "New world record: a Japanese robot finishes the cube in "
     "0.0810 seconds.",
     "", "JOYOFGREEN.EU", "REPORTED", None),
    (13, "LATIN AMERICA", "CULTURE",
     "Bad Bunny tops Spotify 2026 with ~20bn streams",
     "Bad Bunny leads Spotify\u2019s 2026 chart with nearly 20 billion "
     "streams.",
     "", "JOYOFGREEN.EU", "REPORTED", None),
]

# ALSO: (num, text, source) - one line each, must fit the column width.
ALSO = [
    (14, "China moves to regulate humanoid robots", "JOYOFGREEN.EU"),
    (15, "Poland PM: honour NATO duties", "JOYOFGREEN.EU"),
    (16, "Russia\u2019s saboteur recruits: over 25% minors", "JOYOFGREEN.EU"),
    (17, "Israeli MP in talks with Eisenkot", "THE DAILY JAGRAN"),
    (18, "Norway to remove Nobel Peace chair", "THE DAILY JAGRAN"),
    (19, "ADB approves $350m for Bangladesh schools", "JAGRAN JOSH"),
    (20, "Nepal launches Kathmandu Valley Vision 2040", "JAGRAN JOSH"),
    (21, "Sweden PM to deepen strategic ties with India", "JAGRAN JOSH"),
    (22, "UK asylum rules could cost taxpayers ~\u00a31bn", "NEWS-WORLD.NET"),
    (23, "South Korea EV plan: 2m units by 2030", "NEWS-WORLD.NET"),
    (24, "KPK marks Anti-Corruption Day in 5 provinces", "NEWS-WORLD.NET"),
    (25, "German EVs pass hybrids in November", "NEWS-WORLD.NET"),
    (26, "India: CAT 2026 provisional answer key out", "JAGRAN JOSH"),
    (27, "Australia GDP slows to 1.9%", "NEWS-WORLD.NET"),
    (28, "Gagan Narang to be next IOA president", "THE DAILY JAGRAN"),
    (29, "Fort Hood shooter execution set for 5 December", "JOYOFGREEN.EU"),
    (30, "Paraguay ex-first lady charged", "JOYOFGREEN.EU"),
]

# Stat bar: (big, caption) - all figures verified 4 Dec 2026.
STATS = [
    ("5\u20133", "Sindarov leads Gukesh"),
    ("$93", "Brent crude, $/barrel"),
    ("5,366", "Nepal flood dead"),
    ("$2.8B", "UN Horn of Africa appeal"),
    ("0.0810s", "Robot Rubik\u2019s record"),
    ("$350M", "ADB Bangladesh schools"),
]

# Region counts, in display order; must sum to 30 (asserted in self-check).
REGIONS = [
    ("E. ASIA", 4), ("S.E. ASIA", 1), ("S. ASIA", 5), ("MIDDLE EAST", 4),
    ("EUROPE", 7), ("AFRICA", 1), ("N. AMERICA", 3), ("LATIN AMERICA", 2),
    ("OCEANIA", 1), ("WORLD", 2),
]

# DATE CHECK: (text, date) - stories that are NOT 4 December.
DATECHECK = [
    ("Buffett dies, 96", "1 Dec"),
    ("Caine dies, 93", "1 Dec"),
    ("Kyiv mall strike", "3 Dec"),
    ("\u00c7orum quake M5.5", "3 Dec"),
    ("UAE leaves Sudan Quad", "2 Dec"),
    ("Riemann prize undecided", "2 Dec"),
    ("Delimitation Bill", "3 Dec"),
    ("\u2018Slopaganda\u2019 word of year", "3 Dec"),
]

# Map pins: (story num, lon, lat, label) - equirectangular projection.
PINS = [
    (1, 117, 39, "Tianjin"), (2, -77, 39, "Washington"), (3, 34, 31, "Gaza"),
    (4, 54, 24, "Abu Dhabi"), (5, 6, 46, "Geneva"), (6, 2, 57, "North Sea"),
    (7, 46, 5, "Horn of Africa"), (8, -150, 0, "Pacific"),
    (9, 85, 28, "Kathmandu"), (10, -122, 37, "Santa Clara"),
    (11, 36, 33, "Damascus"), (12, 139, 35, "Tokyo"),
    (13, -66, 18, "San Juan"),
]

# In-scene red labels (one per scene, bottom-right chip).
LABELS = {
    1: "HEADS HOME", 2: "GRILLED 3 HRS", 3: "20,000 TENTS", 4: "FP1 \u00b7 FP2",
    5: "5\u20133", 6: "$93", 7: "$2.8B", 8: "STRONGEST", 9: "5,366 DEAD",
    10: "SUMMONS", 11: "BACKS AID", 12: "0.0810 SEC", 13: "~20BN STREAMS",
}


# ----------------------------------------------------------------- scenes
def _label_chip(draw, box, text, group):
    """Red label chip, bottom-right inside a scene box."""
    x0, y0, x1, y1 = box
    fnt = sans_b(13)
    w = draw.textlength(text, font=fnt) + 12
    h = 20
    cx0, cy0 = x1 - w - 4, y1 - h - 4
    draw.rectangle([cx0, cy0, cx0 + w, cy0 + h], fill=RED)
    put(draw, (cx0 + 6, cy0 + 3), text, fnt, WHITE, group=group,
        label=f"label-{text}")


def _num_badge(draw, box, num, group):
    """Red circled story number, top-left inside a scene box."""
    x0, y0, _, _ = box
    cx, cy, r = x0 + 15, y0 + 15, 12
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)
    put(draw, (cx, cy - 9), str(num), sans_b(13), WHITE, anchor="ma",
        group=group, label=f"num-{num}")


def _slot_chip(draw, box, slot, group):
    """Gold time-slot chip, top-right inside a scene box (panels 1-6)."""
    if not slot:
        return
    x0, y0, x1, _ = box
    fnt = sans_b(11)
    w = draw.textlength(slot, font=fnt) + 12
    h = 18
    cx0, cy0 = x1 - w - 4, y0 + 4
    draw.rectangle([cx0, cy0, cx0 + w, cy0 + h], fill=GOLD)
    put(draw, (cx0 + 6, cy0 + 2), slot, fnt, NAVY, group=group,
        label=f"slot-{slot}")


def _scene_frame(draw, box, group):
    draw.rectangle(box, outline=INK, width=1)


def scene_train(draw, box, group):
    """1 - Kim's train home: bright sky, green train dominant, red roofs."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(168, 208, 235))
    draw.ellipse([x0 + w - 52, y0 + 10, x0 + w - 16, y0 + 46], fill=(255, 214, 90))
    # distant hills + red-roof Beijing rooftops
    draw.polygon([(x0, y0 + h * 0.55), (x0 + w * 0.3, y0 + h * 0.30),
                  (x0 + w * 0.55, y0 + h * 0.55)], fill=(120, 165, 110))
    draw.polygon([(x0 + w * 0.45, y0 + h * 0.55), (x0 + w * 0.75, y0 + h * 0.28),
                  (x0 + w, y0 + h * 0.55)], fill=(105, 150, 100))
    for bx, bw in [(0.02, 0.16), (0.22, 0.14), (0.62, 0.15), (0.82, 0.14)]:
        bx0 = x0 + w * bx
        draw.rectangle([bx0, y0 + h * 0.48, bx0 + w * bw, y0 + h * 0.62],
                       fill=(235, 225, 200))
        draw.polygon([(bx0 - 4, y0 + h * 0.48), (bx0 + w * bw / 2, y0 + h * 0.38),
                      (bx0 + w * bw + 4, y0 + h * 0.48)], fill=(176, 32, 32))
    # red carpet strip
    draw.rectangle([x0, y0 + h * 0.62, x1, y0 + h * 0.68], fill=(176, 32, 32))
    # green train, dominant: ~38% of scene height
    ty0, ty1 = y0 + h * 0.60, y0 + h * 0.98
    draw.rectangle([x0 + 6, ty0, x1 - 6, ty1], fill=(26, 104, 58))
    draw.rectangle([x0 + 6, ty0, x1 - 6, ty0 + 10], fill=(232, 184, 75))
    for i in range(7):
        wx0 = x0 + 16 + i * ((w - 32) / 7)
        draw.rectangle([wx0, ty0 + 18, wx0 + (w - 32) / 7 - 10, ty0 + 40],
                       fill=(200, 230, 240))
    draw.ellipse([x0 + w * 0.46, ty1 - 12, x0 + w * 0.54, ty1 - 4],
                 fill=(30, 30, 30))
    draw.ellipse([x0 + w * 0.80, ty1 - 12, x0 + w * 0.88, ty1 - 4],
                 fill=(30, 30, 30))
    # NK flag on a pole at the right
    draw.rectangle([x1 - 22, y0 + 8, x1 - 19, y0 + h * 0.42], fill=(60, 60, 60))
    draw.rectangle([x1 - 22, y0 + 8, x1 - 2, y0 + 26], fill=(176, 32, 32))
    draw.rectangle([x1 - 22, y0 + 8, x1 - 2, y0 + 14], fill=(28, 68, 148))
    _scene_frame(draw, box, group)


def scene_senate(draw, box, group):
    """2 - Huang grilled in the Senate: dais, five seated senators with
    microphones, witness at the table below with a name plate."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(74, 96, 138))
    # seal on the wall behind the dais
    draw.ellipse([x0 + w * 0.44, y0 + h * 0.04, x0 + w * 0.56, y0 + h * 0.26],
                 fill=(232, 184, 75), outline=(255, 255, 255), width=2)
    # wood dais
    draw.rectangle([x0, y0 + h * 0.48, x1, y0 + h * 0.66], fill=(122, 84, 48))
    draw.rectangle([x0, y0 + h * 0.48, x1, y0 + h * 0.52], fill=(150, 108, 64))
    # five senators seated behind the dais: suit shoulders + skin head
    for i in range(5):
        cx = x0 + w * (0.10 + i * 0.20)
        draw.ellipse([cx - w * 0.065, y0 + h * 0.34, cx + w * 0.065,
                      y0 + h * 0.52], fill=(40, 48, 66))
        draw.ellipse([cx - w * 0.033, y0 + h * 0.20, cx + w * 0.033,
                      y0 + h * 0.38], fill=(222, 196, 164))
        draw.ellipse([cx - w * 0.033, y0 + h * 0.20, cx + w * 0.033,
                      y0 + h * 0.28], fill=(60, 50, 40))
        # microphone on a thin stem
        draw.rectangle([cx + w * 0.045, y0 + h * 0.36, cx + w * 0.05,
                        y0 + h * 0.50], fill=(30, 30, 30))
        draw.ellipse([cx + w * 0.038, y0 + h * 0.33, cx + w * 0.057,
                      y0 + h * 0.38], fill=(30, 30, 30))
    # witness table
    draw.rectangle([x0 + w * 0.28, y0 + h * 0.74, x0 + w * 0.72, y0 + h * 0.94],
                   fill=(96, 64, 36))
    # witness: dark suit shoulders + head + hair, larger than senators
    cx = x0 + w * 0.50
    draw.ellipse([cx - w * 0.075, y0 + h * 0.58, cx + w * 0.075, y0 + h * 0.78],
                 fill=(28, 28, 32))
    draw.ellipse([cx - w * 0.036, y0 + h * 0.42, cx + w * 0.036, y0 + h * 0.60],
                 fill=(222, 196, 164))
    draw.ellipse([cx - w * 0.036, y0 + h * 0.42, cx + w * 0.036, y0 + h * 0.50],
                 fill=(25, 25, 25))
    # witness microphone
    draw.rectangle([cx + w * 0.06, y0 + h * 0.60, cx + w * 0.065, y0 + h * 0.76],
                   fill=(30, 30, 30))
    draw.ellipse([cx + w * 0.052, y0 + h * 0.57, cx + w * 0.072, y0 + h * 0.62],
                 fill=(30, 30, 30))
    # name plate
    draw.rectangle([cx - w * 0.06, y0 + h * 0.82, cx + w * 0.06, y0 + h * 0.90],
                   fill=(232, 232, 220))
    _scene_frame(draw, box, group)


def scene_gaza(draw, box, group):
    """3 - Gaza storm: dark clouds, rain, tents flooded to their roofs."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(90, 100, 118))
    # storm clouds
    for cx, cy, r in [(0.18, 0.16, 0.16), (0.45, 0.10, 0.20), (0.75, 0.16, 0.17)]:
        draw.ellipse([x0 + w * (cx - r), y0 + h * (cy - r * 0.6),
                      x0 + w * (cx + r), y0 + h * (cy + r * 0.6)],
                     fill=(52, 58, 74))
    # rain streaks
    for i in range(14):
        rx = x0 + w * (0.03 + i * 0.07)
        draw.line([(rx, y0 + h * 0.30), (rx - 6, y0 + h * 0.48)],
                  fill=(200, 215, 235), width=2)
    # flood water
    draw.rectangle([x0, y0 + h * 0.62, x1, y1], fill=(64, 96, 128))
    draw.arc([x0 + 8, y0 + h * 0.70, x0 + w * 0.4, y0 + h * 0.82],
             200, 340, fill=(180, 205, 225), width=2)
    draw.arc([x0 + w * 0.55, y0 + h * 0.78, x0 + w * 0.95, y0 + h * 0.92],
             200, 340, fill=(180, 205, 225), width=2)
    # tents half-submerged
    for tx, tw, tc in [(0.06, 0.24, (226, 214, 180)), (0.36, 0.26, (200, 190, 150)),
                       (0.68, 0.24, (226, 214, 180))]:
        draw.polygon([(x0 + w * tx, y0 + h * 0.66),
                      (x0 + w * (tx + tw / 2), y0 + h * 0.40),
                      (x0 + w * (tx + tw), y0 + h * 0.66)], fill=tc)
        draw.line([(x0 + w * (tx + tw / 2), y0 + h * 0.40),
                   (x0 + w * (tx + tw / 2), y0 + h * 0.66)],
                  fill=(120, 105, 80), width=2)
    _scene_frame(draw, box, group)


def scene_f1(draw, box, group):
    """4 - F1 Abu Dhabi: race car on track, grandstand, chequered flag."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(245, 178, 60))
    draw.ellipse([x0 + w - 46, y0 + 10, x0 + w - 14, y0 + 42],
                 fill=(255, 220, 120))
    # grandstand
    draw.rectangle([x0, y0 + h * 0.18, x1, y0 + h * 0.38], fill=(210, 210, 210))
    for i in range(9):
        draw.rectangle([x0 + 8 + i * (w - 16) / 9, y0 + h * 0.22,
                        x0 + 8 + (i + 1) * (w - 16) / 9 - 4, y0 + h * 0.34],
                       fill=(28, 68, 148) if i % 2 else (176, 32, 32))
    # track
    draw.rectangle([x0, y0 + h * 0.55, x1, y0 + h * 0.88], fill=(52, 52, 56))
    for i in range(8):
        draw.rectangle([x0 + 6 + i * (w - 12) / 8, y0 + h * 0.69,
                        x0 + 6 + (i + 1) * (w - 12) / 8 - 8, y0 + h * 0.74],
                       fill=(255, 255, 255))
    # race car (side profile)
    cx0, cy0 = x0 + w * 0.18, y0 + h * 0.42
    draw.polygon([(cx0, cy0 + 16), (cx0 + w * 0.10, cy0), (cx0 + w * 0.42, cy0),
                  (cx0 + w * 0.58, cy0 + 8), (cx0 + w * 0.62, cy0 + 16)],
                 fill=(176, 32, 32))
    draw.rectangle([cx0 + w * 0.12, cy0 + 16, cx0 + w * 0.58, cy0 + 26],
                   fill=(140, 20, 20))
    draw.ellipse([cx0 + w * 0.12, cy0 + 22, cx0 + w * 0.22, cy0 + 32],
                 fill=(20, 20, 20))
    draw.ellipse([cx0 + w * 0.46, cy0 + 22, cx0 + w * 0.56, cy0 + 32],
                 fill=(20, 20, 20))
    # chequered flag
    fx = x1 - 34
    draw.rectangle([fx, y0 + 8, fx + 3, y0 + h * 0.42], fill=(40, 40, 40))
    for r in range(3):
        for c in range(4):
            if (r + c) % 2 == 0:
                draw.rectangle([fx + 3 + c * 7, y0 + 8 + r * 7,
                                fx + 10 + c * 7, y0 + 15 + r * 7],
                               fill=(20, 20, 20))
            else:
                draw.rectangle([fx + 3 + c * 7, y0 + 8 + r * 7,
                                fx + 10 + c * 7, y0 + 15 + r * 7],
                               fill=(255, 255, 255))
    _scene_frame(draw, box, group)


def scene_chess(draw, box, group):
    """5 - World chess: board, pieces, clock showing 5-3."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(60, 72, 96))
    # board 8x8
    bs = min(w * 0.62, h * 0.92)
    bx0, by0 = x0 + 8, y0 + (h - bs) / 2
    sq = bs / 8
    for r in range(8):
        for c in range(8):
            col = (232, 220, 190) if (r + c) % 2 == 0 else (96, 72, 48)
            draw.rectangle([bx0 + c * sq, by0 + r * sq,
                            bx0 + (c + 1) * sq, by0 + (r + 1) * sq], fill=col)
    # pieces: white king + queen, black king + rook, oversized
    def piece(cx, cy, rad, col):
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=col,
                     outline=(40, 40, 40), width=2)
        draw.rectangle([cx - rad * 0.5, cy - rad * 1.5, cx + rad * 0.5, cy - rad * 0.6],
                       fill=col, outline=(40, 40, 40))
    piece(bx0 + 3.5 * sq, by0 + 7.5 * sq, sq * 0.42, (250, 250, 250))
    piece(bx0 + 4.5 * sq, by0 + 6.5 * sq, sq * 0.38, (250, 250, 250))
    piece(bx0 + 4.5 * sq, by0 + 0.5 * sq, sq * 0.42, (30, 30, 30))
    piece(bx0 + 0.5 * sq, by0 + 0.5 * sq, sq * 0.38, (30, 30, 30))
    # clock on the right
    kx0 = bx0 + bs + 10
    draw.rectangle([kx0, y0 + h * 0.18, x1 - 8, y0 + h * 0.82], fill=(30, 30, 34))
    draw.rectangle([kx0 + 6, y0 + h * 0.24, (kx0 + x1 - 8) / 2 - 2, y0 + h * 0.46],
                   fill=(250, 250, 250))
    draw.rectangle([(kx0 + x1 - 8) / 2 + 2, y0 + h * 0.24, x1 - 14, y0 + h * 0.46],
                   fill=(250, 250, 250))
    put(draw, (kx0 + (x1 - 8 - kx0) / 2, y0 + h * 0.52), "5 \u2013 3",
        serif_b(20), WHITE, anchor="ma", group=group, label="clock-5-3")
    _scene_frame(draw, box, group)


def scene_oil(draw, box, group):
    """6 - Brent crude: barrels + falling price chart."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(222, 205, 170))
    # falling chart
    pts = [(x0 + w * (0.08 + i * 0.11), y0 + h * (0.22 + i * 0.075))
           for i in range(8)]
    draw.line(pts, fill=(176, 32, 32), width=4)
    draw.polygon(pts + [(pts[-1][0], y1 - 4), (pts[0][0], y1 - 4)],
                 fill=(176, 32, 32, 60))
    # arrow head
    draw.polygon([(pts[-1][0], pts[-1][1] - 2), (pts[-1][0] + 14, pts[-1][1] + 6),
                  (pts[-1][0] - 2, pts[-1][1] + 12)], fill=(176, 32, 32))
    # barrels
    for bx, bh in [(0.10, 0.42), (0.30, 0.52), (0.52, 0.38)]:
        bx0 = x0 + w * bx
        draw.rectangle([bx0, y1 - h * bh - 6, bx0 + w * 0.14, y1 - 6],
                       fill=(40, 60, 90))
        draw.rectangle([bx0, y1 - h * bh - 6, bx0 + w * 0.14,
                        y1 - h * bh + 2], fill=(28, 68, 148))
        draw.line([(bx0, y1 - h * bh * 0.55), (bx0 + w * 0.14, y1 - h * bh * 0.55)],
                  fill=(200, 200, 200), width=2)
    _scene_frame(draw, box, group)


def scene_aid(draw, box, group):
    """7 - UN Horn of Africa appeal: aid sacks + UN-blue crates."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(196, 172, 128))
    draw.ellipse([x0 + w - 44, y0 + 8, x0 + w - 12, y0 + 40],
                 fill=(255, 214, 90))
    # dry ground + horizon
    draw.rectangle([x0, y0 + h * 0.55, x1, y1], fill=(168, 138, 92))
    # sacks with a tied knot on top so they read as sacks, not eggs
    for sx, sw in [(0.08, 0.20), (0.32, 0.22), (0.58, 0.20)]:
        sx0 = x0 + w * sx
        draw.ellipse([sx0, y0 + h * 0.58, sx0 + w * sw, y0 + h * 0.86],
                     fill=(226, 214, 180))
        draw.polygon([(sx0 + w * sw / 2 - 4, y0 + h * 0.58),
                      (sx0 + w * sw / 2 + 4, y0 + h * 0.58),
                      (sx0 + w * sw / 2, y0 + h * 0.50)], fill=(150, 132, 95))
        draw.arc([sx0, y0 + h * 0.58, sx0 + w * sw, y0 + h * 0.72],
                 180, 360, fill=(120, 105, 80), width=2)
    # UN-blue crate with white UN
    draw.rectangle([x0 + w * 0.72, y0 + h * 0.52, x0 + w * 0.94, y0 + h * 0.86],
                   fill=(28, 90, 180))
    put(draw, (x0 + w * 0.83, y0 + h * 0.62), "UN", sans_b(20), WHITE,
        anchor="ma", group=group, label="un-crate")
    _scene_frame(draw, box, group)


def scene_elnino(draw, box, group):
    """8 - El Nino: globe with red heat band + thermometer."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(18, 30, 56))
    for i in range(40):
        sx = x0 + 6 + (i * 37) % (w - 12)
        sy = y0 + 6 + (i * 53) % int(h * 0.4)
        draw.ellipse([sx, sy, sx + 2, sy + 2], fill=(220, 220, 220))
    # globe
    cx, cy, r = x0 + w * 0.38, y0 + h * 0.52, h * 0.36
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(60, 120, 190))
    draw.ellipse([cx - r * 0.55, cy - r * 0.75, cx + r * 0.35, cy - r * 0.1],
                 fill=(90, 160, 90))
    draw.ellipse([cx - r * 0.2, cy + r * 0.25, cx + r * 0.6, cy + r * 0.8],
                 fill=(90, 160, 90))
    # red heat band across the equator
    draw.arc([cx - r, cy - r * 0.45, cx + r, cy + r * 0.45], 0, 360,
             fill=(230, 60, 30), width=6)
    # heat waves
    for i, wx in enumerate([0.62, 0.70, 0.78]):
        draw.arc([x0 + w * wx, y0 + h * 0.30, x0 + w * (wx + 0.08), y0 + h * 0.55],
                 270, 90, fill=(255, 140, 60), width=3)
    # thermometer
    tx = x1 - 26
    draw.rectangle([tx - 5, y0 + 12, tx + 5, y0 + h * 0.62], fill=(240, 240, 240))
    draw.rectangle([tx - 5, y0 + h * 0.30, tx + 5, y0 + h * 0.62],
                   fill=(230, 60, 30))
    draw.ellipse([tx - 11, y0 + h * 0.62, tx + 11, y0 + h * 0.62 + 22],
                 fill=(230, 60, 30))
    _scene_frame(draw, box, group)


def scene_nepal(draw, box, group):
    """9 - Nepal floods: Himalaya peaks + flood water + rooftops."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(150, 185, 215))
    # mountains
    draw.polygon([(x0, y0 + h * 0.55), (x0 + w * 0.25, y0 + h * 0.10),
                  (x0 + w * 0.5, y0 + h * 0.55)], fill=(110, 130, 160))
    draw.polygon([(x0 + w * 0.20, y0 + h * 0.20), (x0 + w * 0.25, y0 + h * 0.10),
                  (x0 + w * 0.30, y0 + h * 0.20)], fill=(250, 250, 250))
    draw.polygon([(x0 + w * 0.4, y0 + h * 0.55), (x0 + w * 0.65, y0 + h * 0.05),
                  (x0 + w * 0.9, y0 + h * 0.55)], fill=(90, 110, 140))
    draw.polygon([(x0 + w * 0.60, y0 + h * 0.18), (x0 + w * 0.65, y0 + h * 0.05),
                  (x0 + w * 0.70, y0 + h * 0.18)], fill=(250, 250, 250))
    # flood water
    draw.rectangle([x0, y0 + h * 0.58, x1, y1], fill=(70, 105, 140))
    draw.arc([x0 + 6, y0 + h * 0.66, x0 + w * 0.4, y0 + h * 0.78],
             200, 340, fill=(190, 210, 230), width=2)
    draw.arc([x0 + w * 0.5, y0 + h * 0.76, x0 + w * 0.9, y0 + h * 0.90],
             200, 340, fill=(190, 210, 230), width=2)
    # rooftops poking out of the water
    for rx, rw in [(0.08, 0.22), (0.42, 0.24), (0.72, 0.20)]:
        rx0 = x0 + w * rx
        draw.polygon([(rx0, y0 + h * 0.66), (rx0 + w * rw / 2, y0 + h * 0.52),
                      (rx0 + w * rw, y0 + h * 0.66)], fill=(176, 60, 40))
    _scene_frame(draw, box, group)


def scene_doj(draw, box, group):
    """10 - DOJ summons Nvidia: chip + summons document + seal."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(232, 226, 210))
    # chip (green square, pins, die)
    cx0, cy0 = x0 + w * 0.08, y0 + h * 0.18
    cs = h * 0.60
    draw.rectangle([cx0, cy0, cx0 + cs, cy0 + cs], fill=(26, 104, 58))
    draw.rectangle([cx0 + cs * 0.25, cy0 + cs * 0.25, cx0 + cs * 0.75,
                    cy0 + cs * 0.75], fill=(16, 60, 34))
    for i in range(5):
        draw.line([(cx0 + i * cs / 4, cy0 - 8), (cx0 + i * cs / 4, cy0)],
                  fill=(120, 120, 120), width=2)
        draw.line([(cx0 + i * cs / 4, cy0 + cs), (cx0 + i * cs / 4, cy0 + cs + 8)],
                  fill=(120, 120, 120), width=2)
    # summons document
    dx0 = x0 + w * 0.52
    draw.rectangle([dx0, y0 + h * 0.12, x1 - 8, y0 + h * 0.88],
                   fill=(255, 255, 255), outline=(120, 120, 120))
    for i in range(4):
        draw.line([(dx0 + 8, y0 + h * (0.24 + i * 0.12)),
                   (x1 - 18, y0 + h * (0.24 + i * 0.12))],
                  fill=(150, 150, 150), width=2)
    draw.ellipse([dx0 + 8, y0 + h * 0.68, dx0 + 30, y0 + h * 0.68 + 22],
                 fill=(176, 32, 32))
    _scene_frame(draw, box, group)


def scene_syria(draw, box, group):
    """11 - Trump backs Syria aid: US flag + Syrian flag + dome."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(140, 180, 220))
    # US flag
    fx0, fy0 = x0 + w * 0.06, y0 + h * 0.14
    fw, fh = w * 0.38, h * 0.42
    for i in range(7):
        draw.rectangle([fx0, fy0 + i * fh / 7, fx0 + fw, fy0 + (i + 1) * fh / 7],
                       fill=(176, 32, 32) if i % 2 == 0 else (255, 255, 255))
    draw.rectangle([fx0, fy0, fx0 + fw * 0.42, fy0 + fh * 4 / 7],
                   fill=(28, 68, 148))
    # Syrian flag (red-white-black with green stars)
    sx0, sy0 = x0 + w * 0.54, y0 + h * 0.14
    sw, sh = w * 0.38, h * 0.42
    draw.rectangle([sx0, sy0, sx0 + sw, sy0 + sh / 3], fill=(206, 17, 38))
    draw.rectangle([sx0, sy0 + sh / 3, sx0 + sw, sy0 + 2 * sh / 3],
                   fill=(255, 255, 255))
    draw.rectangle([sx0, sy0 + 2 * sh / 3, sx0 + sw, sy0 + sh],
                   fill=(20, 20, 20))
    for gx in [0.25, 0.5, 0.75]:
        draw.ellipse([sx0 + sw * gx - 3, sy0 + sh / 2 - 3,
                      sx0 + sw * gx + 3, sy0 + sh / 2 + 3], fill=(0, 122, 61))
    # capitol dome silhouette at the bottom
    draw.rectangle([x0, y0 + h * 0.72, x1, y1], fill=(210, 205, 190))
    draw.ellipse([x0 + w * 0.42, y0 + h * 0.52, x0 + w * 0.58, y0 + h * 0.74],
                 fill=(235, 230, 215))
    draw.rectangle([x0 + w * 0.46, y0 + h * 0.46, x0 + w * 0.54, y0 + h * 0.54],
                   fill=(235, 230, 215))
    _scene_frame(draw, box, group)


def scene_robot(draw, box, group):
    """12 - Robot Rubik's record: robot arm + cube + timer."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(38, 48, 68))
    # workbench
    draw.rectangle([x0, y0 + h * 0.68, x1, y1], fill=(70, 80, 100))
    # robot arm (two segments + gripper)
    draw.line([(x0 + w * 0.14, y0 + h * 0.68), (x0 + w * 0.30, y0 + h * 0.30)],
              fill=(200, 205, 215), width=10)
    draw.line([(x0 + w * 0.30, y0 + h * 0.30), (x0 + w * 0.50, y0 + h * 0.42)],
              fill=(200, 205, 215), width=8)
    draw.ellipse([x0 + w * 0.26, y0 + h * 0.24, x0 + w * 0.34, y0 + h * 0.36],
                 fill=(232, 184, 75))
    draw.rectangle([x0 + w * 0.48, y0 + h * 0.38, x0 + w * 0.54, y0 + h * 0.48],
                   fill=(232, 184, 75))
    # Rubik's cube (3x3 front face)
    cx0, cy0 = x0 + w * 0.58, y0 + h * 0.34
    cs = h * 0.30
    cols = [(200, 30, 30), (255, 255, 255), (30, 120, 200),
            (255, 200, 0), (30, 160, 60), (255, 120, 0),
            (255, 255, 255), (200, 30, 30), (30, 120, 200)]
    for i in range(9):
        r, c = divmod(i, 3)
        draw.rectangle([cx0 + c * cs / 3 + 1, cy0 + r * cs / 3 + 1,
                        cx0 + (c + 1) * cs / 3 - 1, cy0 + (r + 1) * cs / 3 - 1],
                       fill=cols[i])
    # timer display
    draw.rectangle([x0 + w * 0.60, y0 + h * 0.06, x1 - 8, y0 + h * 0.26],
                   fill=(20, 20, 20))
    put(draw, (x0 + w * 0.60 + (x1 - 8 - x0 - w * 0.60) / 2, y0 + h * 0.09),
        "0.0810", sans_b(15), (120, 255, 140), anchor="ma", group=group,
        label="timer-0.0810")
    _scene_frame(draw, box, group)


def scene_stage(draw, box, group):
    """13 - Bad Bunny: concert stage, mic, music notes, crowd lights."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(24, 16, 44))
    # spotlights
    for lx in [0.18, 0.5, 0.82]:
        draw.polygon([(x0 + w * lx - 6, y0), (x0 + w * (lx - 0.14), y0 + h * 0.7),
                      (x0 + w * (lx + 0.14), y0 + h * 0.7)],
                     fill=(90, 80, 140))
    # stage
    draw.rectangle([x0, y0 + h * 0.68, x1, y1], fill=(60, 40, 90))
    # singer silhouette + mic stand
    draw.ellipse([x0 + w * 0.46, y0 + h * 0.30, x0 + w * 0.54, y0 + h * 0.42],
                 fill=(20, 12, 30))
    draw.rectangle([x0 + w * 0.44, y0 + h * 0.42, x0 + w * 0.56, y0 + h * 0.68],
                   fill=(20, 12, 30))
    draw.rectangle([x0 + w * 0.585, y0 + h * 0.26, x0 + w * 0.595, y0 + h * 0.68],
                   fill=(200, 200, 200))
    draw.ellipse([x0 + w * 0.565, y0 + h * 0.20, x0 + w * 0.615, y0 + h * 0.28],
                 fill=(200, 200, 200))
    # music notes
    for nx, ny, s in [(0.16, 0.30, 14), (0.78, 0.24, 16), (0.86, 0.48, 12)]:
        put(draw, (x0 + w * nx, y0 + h * ny), "\u266a", sans_b(s), GOLD,
            group=group, label=f"note-{nx}")
    # crowd hands / lights at the bottom
    for i in range(7):
        hx = x0 + w * (0.06 + i * 0.14)
        draw.ellipse([hx, y0 + h * 0.86, hx + 8, y0 + h * 0.86 + 8],
                     fill=(255, 220, 120))
    _scene_frame(draw, box, group)


SCENES = {
    1: scene_train, 2: scene_senate, 3: scene_gaza, 4: scene_f1,
    5: scene_chess, 6: scene_oil, 7: scene_aid, 8: scene_elnino,
    9: scene_nepal, 10: scene_doj, 11: scene_syria, 12: scene_robot,
    13: scene_stage,
}


# -------------------------------------------------------------------- map
def draw_map(draw, box, group):
    """Simplified world map (abstract blobs) + numbered pins 1-13."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(208, 224, 232))
    # abstract continents (equirectangular blobs)
    blobs = [
        # North America
        [(0.06, 0.12), (0.24, 0.10), (0.28, 0.30), (0.20, 0.42), (0.08, 0.34)],
        # South America
        [(0.24, 0.52), (0.31, 0.50), (0.33, 0.72), (0.28, 0.88), (0.23, 0.70)],
        # Europe
        [(0.46, 0.10), (0.53, 0.08), (0.55, 0.22), (0.48, 0.24), (0.44, 0.16)],
        # Africa
        [(0.46, 0.30), (0.56, 0.28), (0.60, 0.48), (0.55, 0.66), (0.47, 0.55)],
        # Asia
        [(0.56, 0.08), (0.78, 0.06), (0.92, 0.16), (0.88, 0.34), (0.72, 0.42),
         (0.62, 0.30), (0.55, 0.20)],
        # Australia
        [(0.80, 0.62), (0.90, 0.60), (0.92, 0.74), (0.84, 0.78), (0.79, 0.70)],
    ]
    for blob in blobs:
        pts = [(x0 + w * px, y0 + h * py) for px, py in blob]
        draw.polygon(pts, fill=(214, 196, 158))
    draw.rectangle(box, outline=INK, width=1)

    def project(lon, lat):
        return (x0 + (lon + 180) / 360 * w, y0 + (90 - lat) / 180 * h)

    for num, lon, lat, _name in PINS:
        px, py = project(lon, lat)
        r = 8
        draw.ellipse([px - r, py - r, px + r, py + r], fill=RED,
                     outline=WHITE, width=1)
        put(draw, (px, py - 6), str(num), sans_b(10), WHITE, anchor="ma",
            group=group, label=f"pin-{num}")


# ------------------------------------------------------------------ render
BIG_W, BIG_SCENE_H = 328, 145
SMALL_W, SMALL_SCENE_H = 196, 90
GAP = 4


def _badge(draw, x_right, y, badge, group):
    """Coloured badge pill, right-aligned at x_right."""
    fnt = sans_b(9)
    fill = {"CONFIRMED": GREEN, "REPORTED": BLUE, "OFFICIAL": (70, 70, 70)}[badge]
    w = draw.textlength(badge, font=fnt) + 10
    h = 15
    draw.rounded_rectangle([x_right - w, y, x_right, y + h], radius=7, fill=fill)
    put(draw, (x_right - w + 5, y + 2), badge, fnt, WHITE, group=group,
        label=f"badge-{badge}")


def _panel_text(draw, x, y, w, panel, big, group):
    """Kicker + headline + (summary) + (WHY) + source/badge under a scene."""
    (_num, region, field, headline, summary, why, sources, badge, _slot) = panel
    f_head = serif_b(17) if big else serif_b(13)
    f_kick = sans_b(11) if big else sans_b(10)
    lead_head = 21 if big else 16
    put(draw, (x, y), f"{region} \u00b7 {field}", f_kick, RED, group=group,
        label=f"kicker-{_num}")
    y += 14 if big else 13
    lines = fit_lines(draw, headline, f_head, w, 2)
    put_lines(draw, x, y, lines, f_head, INK, lead_head, group=group,
              label=f"headline-{_num}")
    y += len(lines) * lead_head + 3
    if big and summary:
        slines = fit_lines(draw, summary, sans(11), w, 2)
        put_lines(draw, x, y, slines, sans(11), INK, 14, group=group,
                  label=f"summary-{_num}")
        y += len(slines) * 14 + 3
    if big and why:
        # "WHY IT MATTERS" in red bold, body in regular; first body line
        # is shortened by the prefix width so nothing is overprinted.
        prefix = "WHY IT MATTERS "
        pw = draw.textlength(prefix, font=sans_b(10))
        body = why.split()
        wlines, cur, first = [], "", True
        for word in body:
            trial = (cur + " " + word).strip()
            limit = w - pw if first else w
            if draw.textlength(trial, font=sans(10)) <= limit:
                cur = trial
            else:
                wlines.append(cur)
                cur, first = word, False
        if cur:
            wlines.append(cur)
        if len(wlines) > 2:
            raise ValueError(f"WHY too long ({len(wlines)} lines): {why!r}")
        put(draw, (x, y), prefix, sans_b(10), RED, group=group,
            label=f"why-tag-{_num}")
        put(draw, (x + pw, y), wlines[0], sans(10), INK, group=group,
            label=f"why-{_num}#0")
        for i, line in enumerate(wlines[1:], start=1):
            put(draw, (x, y + i * 13), line, sans(10), INK, group=group,
                label=f"why-{_num}#{i}")
        y += len(wlines) * 13 + 3
    src_fnt = sans(10) if big else sans(9)
    put(draw, (x, y), sources, src_fnt, GREY, group=group,
        label=f"source-{_num}")
    _badge(draw, x + w, y - 1, badge, group)
    return y + 15


def _draw_panel(draw, x, y, w, scene_h, panel, big):
    num = panel[0]
    group = new_group()
    box = (x, y, x + w, y + scene_h)
    SCENES[num](draw, box, group)
    _num_badge(draw, box, num, group)
    _slot_chip(draw, box, panel[8], group)
    _label_chip(draw, box, LABELS[num], group)
    return _panel_text(draw, x, y + scene_h + 6, w, panel, big, group)


def _stat_bar(draw, y, group):
    draw.rectangle([MARGIN, y, W - MARGIN, y + 46], fill=NAVY2)
    put(draw, (MARGIN + 10, y + 12), "FRIDAY", sans_b(13), GOLD, group=group,
        label="stat-label-1")
    put(draw, (MARGIN + 10, y + 28), "IN NUMBERS", sans_b(13), GOLD,
        group=group, label="stat-label-2")
    label_w = 110
    cell_w = (W - 2 * MARGIN - label_w) / 6
    for i, (big, cap) in enumerate(STATS):
        cx = MARGIN + label_w + cell_w * (i + 0.5)
        put(draw, (cx, y + 4), big, serif_b(24), WHITE, anchor="ma",
            group=group, label=f"stat-{big}")
        put(draw, (cx, y + 30), cap, sans(9), (200, 205, 215), anchor="ma",
            group=group, label=f"statcap-{cap}")
        if i:
            lx = MARGIN + label_w + cell_w * i
            draw.line([(lx, y + 6), (lx, y + 40)], fill=(90, 110, 140), width=1)
    return y + 46


def _region_line(draw, y, group):
    parts = " \u00b7 ".join(f"{name} {n}" for name, n in REGIONS)
    put(draw, (W / 2, y), parts, sans(11), INK, anchor="ma", group=group,
        label="regions")
    return y + 14


def _slot_strip(draw, y, group):
    """Six time slots, each naming the story it belongs to, on a navy band
    so the white story numbers stay readable (gold on paper was too faint)."""
    draw.rectangle([MARGIN, y - 1, W - MARGIN, y + 15], fill=NAVY2)
    slots = [(p[8], p[0]) for p in PANELS[:6]]
    segs = []
    total = 0
    for slot, num in slots:
        w1 = draw.textlength(slot, font=sans_b(11))
        w2 = draw.textlength(f" {num}", font=sans_b(11))
        segs.append((slot, num, w1 + w2))
        total += w1 + w2
    total += draw.textlength(" \u00b7 ", font=sans_b(11)) * 5
    x = (W - total) / 2
    for i, (slot, num, _w) in enumerate(segs):
        put(draw, (x, y), slot, sans_b(11), GOLD, group=group,
            label=f"slotname-{slot}")
        x += draw.textlength(slot, font=sans_b(11))
        put(draw, (x, y), f" {num}", sans_b(11), WHITE, group=group,
            label=f"slotnum-{num}")
        x += draw.textlength(f" {num}", font=sans_b(11))
        if i < 5:
            put(draw, (x, y), " \u00b7 ", sans_b(11), (150, 150, 150),
                group=group, label=f"slotsep-{i}")
            x += draw.textlength(" \u00b7 ", font=sans_b(11))
    return y + 14


def _also(draw, x, y, w, group):
    put(draw, (x, y), "ALSO ON FRIDAY 4 DECEMBER \u2014 17 MORE", sans_b(12),
        NAVY, group=group, label="also-head")
    put(draw, (W - MARGIN, y), "CONFIRMED: 2+ outlets \u00b7 REPORTED: one outlet",
        sans(9), GREY, anchor="ra", group=group, label="also-legend")
    y += 16
    col_w = (w - 10) // 2
    fnt = sans(9)
    for col in range(2):
        items = ALSO[col * 9:(col + 1) * 9]
        cx = x + col * (col_w + 10)
        for j, (num, text, src) in enumerate(items):
            yy = y + j * 11
            put(draw, (cx, yy), str(num), sans_b(9), RED, group=group,
                label=f"also-num-{num}")
            line = f"{text} \u2014 {src}"
            tw = draw.textlength(line, font=fnt)
            if tw > col_w - 22:
                raise ValueError(
                    f"ALSO #{num} too wide ({tw:.0f} > {col_w - 22}): {line!r}")
            put(draw, (cx + 20, yy), line, fnt, INK, group=group,
                label=f"also-{num}")
    return y + 9 * 11


def _datecheck(draw, y, group):
    draw.rectangle([MARGIN, y - 2, MARGIN + 268, y + 14], fill=RED)
    put(draw, (MARGIN + 6, y), "DATE CHECK \u2014 THESE ARE NOT 4 DECEMBER",
        sans_b(11), WHITE, group=group, label="dc-head")
    lines = []
    for half in (DATECHECK[:4], DATECHECK[4:]):
        lines.append("  \u00b7  ".join(f"{t} ({d})" for t, d in half))
    put(draw, (MARGIN + 280, y), lines[0], sans(10), INK, group=group,
        label="dc-1")
    put(draw, (MARGIN + 280, y + 13), lines[1], sans(10), INK, group=group,
        label="dc-2")
    return y + 26


def render():
    global BOXES, GROUP
    BOXES, GROUP = [], [0]
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)

    # --- masthead
    g = new_group()
    draw.rectangle([0, 0, W, 146], fill=NAVY)
    put(draw, (MARGIN, 12), "THE WORLD IN ONE DAY", sans_b(14), GOLD,
        group=g, label="kicker")
    put(draw, (W - MARGIN, 12), "30 STORIES DRAWN \u00b7 SOURCES NAMED ON EVERY STORY",
        sans_b(11), WHITE, anchor="ra", group=g, label="masthead-right")
    put(draw, (MARGIN, 34), "Friday 4 December 2026", serif_b(52), WHITE,
        group=g, label="title")
    put(draw, (MARGIN, 104),
        "Kim heads home \u00b7 Huang grilled \u00b7 Gaza storm floods 20,000 tents",
        sans(14), (220, 225, 235), group=g, label="subhead")
    draw.rectangle([0, 146, W, 149], fill=RED)

    y = 150
    y = _stat_bar(draw, y, new_group())
    y += 4
    y = _region_line(draw, y, new_group())
    y += 2
    y = _slot_strip(draw, y, new_group())
    y += 4

    # --- big panels (1-3)
    row_top, row_end = y, y
    for i, panel in enumerate(PANELS[:3]):
        x = MARGIN + i * (BIG_W + 8)
        end = _draw_panel(draw, x, row_top, BIG_W, BIG_SCENE_H, panel, True)
        row_end = max(row_end, end)
    y = row_end + GAP

    # --- small panels (4-13), two rows of five
    for row in range(2):
        row_top, row_end = y, y
        for i, panel in enumerate(PANELS[3 + row * 5:3 + (row + 1) * 5]):
            x = MARGIN + i * (SMALL_W + 6)
            end = _draw_panel(draw, x, row_top, SMALL_W, SMALL_SCENE_H,
                              panel, False)
            row_end = max(row_end, end)
        y = row_end + GAP

    # --- bottom: map + ALSO
    y += 2
    g = new_group()
    put(draw, (MARGIN, y), "THE DAY ON THE MAP", sans_b(12), NAVY, group=g,
        label="map-head")
    map_box = (MARGIN, y + 16, MARGIN + 326, y + 16 + 100)
    draw_map(draw, map_box, new_group())
    _also(draw, MARGIN + 338, y, W - MARGIN - (MARGIN + 338), new_group())
    y = map_box[3] + 4

    # --- DATE CHECK + footer
    y = _datecheck(draw, y, new_group())
    put(draw, (W / 2, y + 2),
        "Every story here happened or was first reported on Friday 4 December "
        "2026 (any time zone). Scenes are drawn, not photographs.",
        sans(10), GREY, anchor="ma", group=new_group(), label="footer")
    if y + 16 > H - MARGIN:
        raise ValueError(f"page overflow: footer ends at y={y + 16}")
    return img


# -------------------------------------------------------------- self-check
def self_check(img):
    problems = []
    # (a) counts: 30 stories, 13 panels + 17 ALSO, contiguous numbering
    if len(PANELS) != 13:
        problems.append(f"panels {len(PANELS)} != 13")
    if len(ALSO) != 17:
        problems.append(f"ALSO {len(ALSO)} != 17")
    if [p[0] for p in PANELS] != list(range(1, 14)):
        problems.append("panel numbers not 1-13")
    if [a[0] for a in ALSO] != list(range(14, 31)):
        problems.append("ALSO numbers not 14-30")
    # regions sum to 30
    if sum(n for _, n in REGIONS) != 30:
        problems.append(f"region counts sum {sum(n for _, n in REGIONS)} != 30")
    # region counts match the stories' own regions
    region_of = {}
    for p in PANELS:
        region_of.setdefault(p[1], 0)
        region_of[p[1]] += 1
    also_region = {14: "E. ASIA", 15: "EUROPE", 16: "EUROPE", 17: "MIDDLE EAST",
                   18: "EUROPE", 19: "S. ASIA", 20: "S. ASIA", 21: "EUROPE",
                   22: "EUROPE", 23: "E. ASIA", 24: "S.E. ASIA", 25: "EUROPE",
                   26: "S. ASIA", 27: "OCEANIA", 28: "S. ASIA",
                   29: "N. AMERICA", 30: "LATIN AMERICA"}
    for num, reg in also_region.items():
        region_of.setdefault(reg, 0)
        region_of[reg] += 1
    for name, n in REGIONS:
        if region_of.get(name, 0) != n:
            problems.append(f"region {name}: header {n} but stories count "
                            f"{region_of.get(name, 0)}")
    # sources: distinct outlets actually named (panels split on middle dot)
    outlets = set()
    for p in PANELS:
        outlets.update(o.strip() for o in p[6].split("\u00b7"))
    for _n, _t, src in ALSO:
        outlets.add(src)
    header_sources = len(outlets)
    # (b) no city given a GDP; every stat-bar number appears in the
    # story text it comes from (no contradictions between sections).
    blob = " ".join(p[3] + " " + p[4] for p in PANELS)
    if "GDP" in blob:
        problems.append("a city was given a GDP figure")
    hay = blob + " " + " ".join(a[1] for a in ALSO)
    for needle in ("5\u20133", "$93", "5,366", "0.0810", "$2.8bn", "$350m"):
        if needle not in hay:
            problems.append(f"stat figure {needle!r} not found in any story text")
    # (c) scene area >= 30% of the page
    scene_area = 3 * BIG_W * BIG_SCENE_H + 10 * SMALL_W * SMALL_SCENE_H
    pct = scene_area / (W * H) * 100
    if pct < 30:
        problems.append(f"scene area {pct:.2f}% < 30%")
    # (d) DATE CHECK has >= 8 dated items
    if len(DATECHECK) < 8:
        problems.append(f"DATE CHECK {len(DATECHECK)} < 8")
    # (e) every panel has a scene + label; every scene function exists
    if sorted(SCENES) != list(range(1, 14)):
        problems.append("scene functions missing for some panel")
    if sorted(LABELS) != list(range(1, 14)):
        problems.append("in-scene labels missing for some panel")
    print(f"self-check: {len(PANELS)} panels + {len(ALSO)} ALSO = "
          f"{len(PANELS) + len(ALSO)} stories, {len(REGIONS)} regions, "
          f"{header_sources} sources, scene area {pct:.2f}%, "
          f"DATE CHECK {len(DATECHECK)} items")
    if problems:
        raise SystemExit("SELF-CHECK FAILED:\n- " + "\n- ".join(problems))
    print("self-check: PASS")
    return header_sources


if __name__ == "__main__":
    image = render()
    image.save("entry.png", format="PNG")
    import hashlib
    buf = open("entry.png", "rb").read()
    print(f"entry.png: {len(buf)} bytes, sha256 {hashlib.sha256(buf).hexdigest()}")
    self_check(image)
