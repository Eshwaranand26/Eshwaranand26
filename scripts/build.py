#!/usr/bin/env python3
"""Builds every SVG in assets/ for the wanted-poster profile README.

Stdlib only:  python scripts/build.py
.github/workflows/build.yml re-runs it daily so the "sea miles" chart stays current.

Look: an original pirate wanted poster pinned to an antique sea chart, in a straw-hat
palette (straw yellow, vest red, sea blue, parchment, ink). Dark mode is the same
chart, tea-stained deeper.
Display type is Rye (SIL Open Font License, see scripts/fonts/OFL-Rye.txt),
subset and embedded so it renders inside GitHub's <img> sandbox.
"""
import base64
import datetime as dt
import html
import json
import math
import random
import re
import urllib.request
from pathlib import Path

USER = "Eshwaranand26"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(exist_ok=True)
FONT_B64 = base64.b64encode((ROOT / "scripts/fonts/rye-subset.woff2").read_bytes()).decode()

DISPLAY = "Rye, 'Rockwell Extra Bold', Rockwell, Georgia, serif"
SERIF = "Georgia, 'Times New Roman', Times, serif"
TYPE = "'Courier New', Courier, ui-monospace, monospace"
EASE = (0.4, 0.0, 0.2, 1.0)

INK, INK2 = "#2B1B10", "#6E4F33"
RED, STRAW, SEA, SEA2, LEAF, WOOD = "#C0262D", "#E9B640", "#2F6FA3", "#1F4E79", "#5E8C3A", "#7A4A26"

THEMES = {
    # dark mode is the same chart, tea-stained a few shades deeper so it sits calmly on GitHub's dark page
    "light": dict(paper="#F1DEB0", edge="#C9A25E", panel="#E8CF96", bubble="#FBF3DF",
                  chart="#E9D3A2", chartedge="#B88E4C", skyink=INK, skymuted=INK2, route=INK),
    "dark": dict(paper="#E2C68D", edge="#A9864A", panel="#D6B676", bubble="#F1E3C2",
                 chart="#C9A66C", chartedge="#7A5828", skyink=INK, skymuted="#4E3621", route=INK),
}


# ---------------------------------------------------------------- helpers
def esc(s):
    return html.escape(str(s), quote=True)


def bez(p1, p2, s):
    return 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3


def ease_time(progress):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if bez(EASE[1], EASE[3], mid) < progress:
            lo = mid
        else:
            hi = mid
    return bez(EASE[0], EASE[2], lo)


def delay(s):
    return f' style="animation-delay:{s:.2f}s"'


def walk(n, seed=26):
    rnd = random.Random(seed)
    v, pts = 0.0, []
    for i in range(n):
        drift = 0.55 if i < n * 0.35 else 1.0 if i < n * 0.7 else 1.5
        v += drift + rnd.uniform(-2.2, 2.0)
        pts.append(v)
    return pts


def torn(x, y, w, h, seed, j=2.2, step=14):
    """Rectangle with slightly ragged, hand-cut edges."""
    rnd = random.Random(seed)
    pts = []
    for (ax, ay, bx, by, nx, ny) in [(x, y, x + w, y, 0, -1), (x + w, y, x + w, y + h, 1, 0),
                                     (x + w, y + h, x, y + h, 0, 1), (x, y + h, x, y, -1, 0)]:
        n = max(2, int(math.hypot(bx - ax, by - ay) / step))
        for i in range(n):
            f = i / n
            o = rnd.uniform(-j, j * .6)
            pts.append((ax + (bx - ax) * f + nx * o, ay + (by - ay) * f + ny * o))
    return "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts) + " Z"


def css(t):
    return f"""
  @font-face{{font-family:Rye;src:url(data:font/woff2;base64,{FONT_B64}) format('woff2')}}
  text{{font-variant-numeric:tabular-nums}}
  .d{{font-family:{DISPLAY}}} .s{{font-family:{SERIF}}} .ty{{font-family:{TYPE}}}
  .ink{{fill:{INK}}} .ink2{{fill:{INK2}}} .red{{fill:{RED}}} .sk{{fill:{t['skyink']}}} .skm{{fill:{t['skymuted']}}}
  .rise{{animation:rise .9s cubic-bezier(.16,1,.3,1) both}}
  .pop{{transform-box:fill-box;transform-origin:center;animation:pop .6s cubic-bezier(.34,1.56,.64,1) both}}
  .grow{{transform-box:fill-box;transform-origin:bottom;animation:grow .8s cubic-bezier(.34,1.45,.64,1) both}}
  .growx{{transform-box:fill-box;transform-origin:left;animation:growx 1.1s cubic-bezier(.4,0,.2,1) both}}
  .draw{{stroke-dasharray:1;stroke-dashoffset:0;animation:draw 2.2s cubic-bezier(.4,0,.2,1) both}}
  .glint{{stroke-dasharray:.07 .93;animation:glint 3.4s cubic-bezier(.45,0,.55,1) infinite both}}
  .roll{{animation:roll 1.6s cubic-bezier(.16,1,.3,1) both}}
  .fade{{animation:fade .5s ease-out both}}
  .pen{{stroke-dasharray:1;stroke-dashoffset:0;animation:draw .22s cubic-bezier(.4,0,1,1) both}}
  .stampin{{transform-box:fill-box;transform-origin:center;animation:stampin .42s cubic-bezier(.2,1.5,.4,1) both}}
  .lup{{animation:lup .55s cubic-bezier(.16,1,.3,1) both}}
  .bob{{animation:bob 2.6s ease-in-out infinite}}
  .throb{{transform-box:fill-box;transform-origin:center;animation:throb 1.8s ease-in-out infinite}}
  @keyframes rise{{from{{opacity:0;transform:translateY(12px)}}}}
  @keyframes pop{{from{{opacity:0;transform:scale(.3)}}}}
  @keyframes grow{{from{{transform:scaleY(0)}}}}
  @keyframes growx{{from{{transform:scaleX(0)}}}}
  @keyframes draw{{from{{stroke-dashoffset:1}}}}
  @keyframes glint{{from{{stroke-dashoffset:1.07}}to{{stroke-dashoffset:0}}}}
  @keyframes roll{{from{{transform:translateY(0)}}}}
  @keyframes fade{{from{{opacity:0}}}}
  @keyframes stampin{{from{{opacity:0;transform:scale(1.9)}}60%{{opacity:1}}}}
  @keyframes lup{{from{{opacity:0;transform:translateY(14px)}}}}
  @keyframes bob{{50%{{transform:translateY(-2.5px) rotate(-3deg)}}}}
  @keyframes throb{{50%{{transform:scale(1.18)}}}}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""


def _speckles(seed=4, n=70, size=90):
    rnd = random.Random(seed)
    dots = "".join(f'<circle cx="{rnd.uniform(0, size):.1f}" cy="{rnd.uniform(0, size):.1f}" r="{rnd.uniform(.3, .9):.2f}" '
                   f'fill="#2B1B10" opacity="{rnd.uniform(.05, .22):.2f}"/>' for _ in range(n))
    return f'<pattern id="grain" width="{size}" height="{size}" patternUnits="userSpaceOnUse">{dots}</pattern>'


# paper speckle is a tiny tiled pattern, not an SVG filter: filters are re-rasterised on
# every animation frame and made the swaying poster stutter.
PAPER_DEFS = ("<defs>" + _speckles() +
              '<radialGradient id="vig" cx=".5" cy=".45" r=".75"><stop offset=".55" stop-color="{edge}" stop-opacity="0"/>'
              '<stop offset="1" stop-color="{edge}" stop-opacity=".75"/></radialGradient></defs>')


def paper(x, y, w, h, t, seed, frame=True):
    d = torn(x, y, w, h, seed)
    out = (f'<path d="{d}" fill="{t["paper"]}"/><path d="{d}" fill="url(#vig)"/>'
           f'<path d="{d}" fill="url(#grain)"/>')
    if frame:
        out += (f'<rect x="{x+10}" y="{y+10}" width="{w-20}" height="{h-20}" fill="none" stroke="{INK2}" stroke-width="1.4" opacity=".7"/>'
                f'<rect x="{x+14}" y="{y+14}" width="{w-28}" height="{h-28}" fill="none" stroke="{INK2}" stroke-width=".6" opacity=".6"/>')
    return out


def doc(w, h, t, body, title, extra_css="", bg=True):
    defs = PAPER_DEFS.replace("{edge}", t["edge"])
    base = paper(1, 1, w - 2, h - 2, t, seed=w * 7 + h) if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>'
            f'<style>{css(t)}{extra_css}</style>{defs}{base}{body}</svg>')


def write(name, theme, content):
    (OUT / f"{name}-{theme}.svg").write_text(content, encoding="utf-8")


def tlabel(x, y, text, size=11, cls="ink2", anchor="start", bold=True):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="ty {cls}" font-size="{size}" letter-spacing="1.5" '
            f'font-weight="{"700" if bold else "400"}">{esc(text)}</text>')


def ship(scale=1.0):
    s = scale
    return (f'<g transform="scale({s})"><g class="bob">'
            f'<path d="M-17,1 L17,1 L12,10 L-12,10 Z" fill="{WOOD}" stroke="{INK}" stroke-width="1.2" stroke-linejoin="round"/>'
            f'<line x1="0" y1="1" x2="0" y2="-26" stroke="{INK}" stroke-width="1.6"/>'
            f'<path d="M1.5,-23 Q12,-13 14,-2 L1.5,-2 Z" fill="#FBF3DF" stroke="{INK}" stroke-width="1"/>'
            f'<path d="M-1.5,-20 Q-9,-12 -11,-3 L-1.5,-3 Z" fill="#FBF3DF" stroke="{INK}" stroke-width="1"/>'
            f'<path d="M3,-10 L12.5,-10 L13.4,-7 L3,-7 Z" fill="{RED}"/>'
            f'<path d="M0,-26 L9,-23 L0,-20 Z" fill="{RED}"/></g></g>')


# Rye advance widths (font units, 2048/em), read once from the font with fontTools so
# words can be split into separately animated letters and digits without guessing.
RYE_ADV = {' ': 500, '!': 848, '"': 1059, '#': 1392, '$': 1255, '%': 2314, '&': 1707, "'": 582, '(': 791, ')': 791,
           '*': 985, '+': 1078, ',': 701, '-': 860, '.': 678, '/': 817, '0': 1463, '1': 923, '2': 1299, '3': 1245,
           '4': 1424, '5': 1287, '6': 1461, '7': 1250, '8': 1407, '9': 1461, ':': 678, ';': 678, '?': 1174, '~': 1351,
           'A': 1458, 'B': 1521, 'C': 1320, 'D': 1590, 'E': 1441, 'F': 1351, 'G': 1473, 'H': 1721, 'I': 898, 'J': 1233,
           'K': 1541, 'L': 1351, 'M': 2094, 'N': 1658, 'O': 1575, 'P': 1424, 'Q': 1575, 'R': 1553, 'S': 1255, 'T': 1510,
           'U': 1548, 'V': 1417, 'W': 2161, 'X': 1377, 'Y': 1357, 'Z': 1428, '·': 678, '×': 1031, '²': 915,
           'a': 1281, 'b': 1383, 'c': 1113, 'd': 1366, 'e': 1220, 'f': 854, 'g': 1226, 'h': 1391, 'i': 716, 'j': 735,
           'k': 1375, 'l': 734, 'm': 2048, 'n': 1385, 'o': 1375, 'p': 1384, 'q': 1337, 'r': 1101, 's': 1060, 't': 895,
           'u': 1389, 'v': 1220, 'w': 1837, 'x': 1236, 'y': 1210, 'z': 1207, '’': 701, '—': 1222, '–': 1002}
DIGIT_ADV = 1463          # digits share one slot width so rolling columns never jitter


def adv(ch, size, ls=0.0):
    return RYE_ADV.get(ch, 1300) * size / 2048 + ls


def text_width(text, size, ls=0.0):
    return sum(adv(c, size, ls) for c in text) - ls


def letters(text, x, y, size, cls, anim, d0, step, ls=0.0, anchor="middle"):
    """Each letter is its own element so it can stamp/rise in on a stagger."""
    w = text_width(text, size, ls)
    cx = x - w / 2 if anchor == "middle" else x
    out, k = "", 0
    for ch in text:
        if ch != " ":
            out += (f'<g class="{anim}" style="animation-delay:{d0 + k*step:.2f}s"><text x="{cx:.1f}" y="{y}" '
                    f'class="d {cls}" font-size="{size}">{esc(ch)}</text></g>')
            k += 1
        cx += adv(ch, size, ls)
    return out


def odometer(x, y, text, size, cls, clip_id, d0, anchor="start"):
    """Digits spin a full turn and settle on their value; other characters fade in."""
    step = size * 1.15
    slot = DIGIT_ADV * size / 2048
    w = sum(slot if c in "0123456789" else adv(c, size) for c in text)
    cx = x - w / 2 if anchor == "middle" else x
    out = ""
    for i, ch in enumerate(text):
        if ch in "0123456789":
            n = int(ch) + 10
            off = (slot - adv(ch, size)) / 2
            col = "".join(f'<text x="{cx+off:.1f}" y="{y + j*step:.1f}" class="d {cls}" font-size="{size}">{j % 10}</text>'
                          for j in range(n + 1))
            out += f'<g class="roll" style="transform:translateY(-{n*step:.1f}px);animation-delay:{d0 + i*.06:.2f}s">{col}</g>'
            cx += slot
        else:
            out += (f'<g class="fade" style="animation-delay:{d0:.2f}s"><text x="{cx:.1f}" y="{y}" class="d {cls}" '
                    f'font-size="{size}">{esc(ch)}</text></g>')
            cx += adv(ch, size)
    clip = f'<clipPath id="{clip_id}"><rect x="{x - (w/2 if anchor == "middle" else 0) - 4:.1f}" y="{y-size*1.02:.1f}" width="{w+8:.1f}" height="{size*1.3:.1f}"/></clipPath>'
    return clip + f'<g clip-path="url(#{clip_id})">{out}</g>', cx


def strike_x(cx, cy, r, d0, width=3.4):
    """A red X drawn as two quick pen strokes."""
    return (f'<path d="M{cx-r},{cy-r} L{cx+r},{cy+r}" pathLength="1" stroke="{RED}" stroke-width="{width}" stroke-linecap="round" '
            f'class="pen" style="animation-delay:{d0:.2f}s"/>'
            f'<path d="M{cx+r},{cy-r} L{cx-r},{cy+r}" pathLength="1" stroke="{RED}" stroke-width="{width}" stroke-linecap="round" '
            f'class="pen" style="animation-delay:{d0+.18:.2f}s"/>')


# ---------------------------------------------------------------- hero
def cubic_pts(p0, p1, p2, p3, n=40):
    return [(bez_pt(p0[0], p1[0], p2[0], p3[0], k / n), bez_pt(p0[1], p1[1], p2[1], p3[1], k / n)) for k in range(n + 1)]


def bez_pt(a, b, c, d, s):
    return (1 - s) ** 3 * a + 3 * (1 - s) ** 2 * s * b + 3 * (1 - s) * s ** 2 * c + s ** 3 * d


def hero(t, theme):
    W, H = 900, 500

    # the backdrop: an old sea chart (grid, rhumb lines, compass rose), same parchment family as the poster
    CX, CY = 846, 428
    chart = (f'<defs><linearGradient id="sheen" x1="0" x2="1"><stop offset="0" stop-color="#FFF8E6" stop-opacity="0"/><stop offset=".5" stop-color="#FFF8E6" stop-opacity=".55"/><stop offset="1" stop-color="#FFF8E6" stop-opacity="0"/></linearGradient><radialGradient id="cvig" cx=".5" cy=".5" r=".72"><stop offset=".45" stop-color="{t["chartedge"]}" stop-opacity="0"/>'
             f'<stop offset="1" stop-color="{t["chartedge"]}" stop-opacity=".95"/></radialGradient>'
             f'<clipPath id="hc"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>'
             f'<rect width="{W}" height="{H}" rx="14" fill="{t["chart"]}"/><g clip-path="url(#hc)">')
    for k in range(16):
        a = k * math.pi / 8
        chart += (f'<line x1="{CX}" y1="{CY}" x2="{CX + math.cos(a)*1100:.0f}" y2="{CY + math.sin(a)*1100:.0f}" '
                  f'stroke="{INK}" stroke-opacity="{".16" if k % 2 == 0 else ".08"}" stroke-width=".8"/>')
    for x in range(75, W, 75):
        chart += f'<line x1="{x}" x2="{x}" y1="0" y2="{H}" stroke="{INK}" stroke-opacity=".10" stroke-dasharray="1 5"/>'
    for y in range(62, H, 75):
        chart += f'<line x1="0" x2="{W}" y1="{y}" y2="{y}" stroke="{INK}" stroke-opacity=".10" stroke-dasharray="1 5"/>'
    for i, x in enumerate(range(450, W - 20, 75)):
        chart += f'<text x="{x+3}" y="28" class="ty ink2" font-size="9" opacity=".7">{17 + i}°N</text>'
    rnd = random.Random(8)
    near = [(506, 352), (618, 226), (746, 330), (840, 176), (CX, CY), (560, 70), (650, 75)]
    waves, placed = "", 0
    while placed < 26:
        x, y = rnd.uniform(450, 880), rnd.uniform(110, 470)
        if any(math.hypot(x - a, y - b) < 58 for a, b in near):
            continue
        placed += 1
        waves += (f'<path class="wv" style="animation-delay:-{rnd.uniform(0, 4):.1f}s" d="M{x:.0f},{y:.0f} q5,-5 10,0 q5,-5 10,0" '
                  f'fill="none" stroke="{SEA}" stroke-width="1.5" stroke-linecap="round" opacity=".65"/>')
    chart += waves + '</g>'
    chart += (f'<rect width="{W}" height="{H}" rx="14" fill="url(#grain)"/><rect width="{W}" height="{H}" rx="14" fill="url(#cvig)"/>'
              f'<rect x="10" y="10" width="{W-20}" height="{H-20}" rx="8" fill="none" stroke="{INK2}" stroke-opacity=".55" stroke-width="1.2"/>'
              f'<rect x="14" y="14" width="{W-28}" height="{H-28}" rx="6" fill="none" stroke="{INK2}" stroke-opacity=".4" stroke-width=".6"/>')
    star = ""
    for k in range(8):
        a = k * math.pi / 4 - math.pi / 2
        L = 32 if k % 2 == 0 else 17
        tip = (CX + math.cos(a) * L, CY + math.sin(a) * L)
        for side, fill in ((1, INK), (-1, t["paper"])):
            b = a + side * math.pi / 4
            base = (CX + math.cos(b) * 6, CY + math.sin(b) * 6)
            star += (f'<path d="M{CX},{CY} L{tip[0]:.1f},{tip[1]:.1f} L{base[0]:.1f},{base[1]:.1f} Z" fill="{fill}" '
                     f'stroke="{INK}" stroke-width=".7"/>')
    compass = (f'<circle cx="{CX}" cy="{CY}" r="36" fill="none" stroke="{INK2}" stroke-width="1"/>'
               f'<circle cx="{CX}" cy="{CY}" r="40" fill="none" stroke="{INK2}" stroke-width=".5" stroke-dasharray="1 3"/>'
               f'<g class="needle">{star}<circle cx="{CX}" cy="{CY}" r="2.5" fill="{RED}"/></g>'
               f'<text x="{CX}" y="{CY-44}" text-anchor="middle" class="d ink" font-size="13">N</text>')
    whale = (f'<g class="whale"><path d="M640,452 C640,440 636,430 628,424 C636,426 641,430 644,436 C647,430 652,426 660,424 '
             f'C652,430 648,440 648,452 Z" fill="{SEA}" stroke="{INK}" stroke-width="1.2" stroke-linejoin="round"/></g>'
             f'<path d="M626,454 q6,-5 12,0 q6,-5 12,0 q6,-5 12,0" fill="none" stroke="{SEA}" stroke-width="1.6" stroke-linecap="round"/>')

    # the route: four islands joined by dotted sea lanes
    isl = [(506, 352, "2023", "Joined IIT Hyderabad", "below"), (618, 226, "2025", "Interned at QuickVerse", "above"),
           (746, 330, "2026", "Building side projects", "below"), (840, 176, "2027", "Graduating", "above")]
    segs = [((506, 352), (520, 280), (560, 236), (618, 226)), ((618, 226), (680, 216), (700, 336), (746, 330)),
            ((746, 330), (800, 324), (800, 196), (840, 176))]
    d_route = f"M{segs[0][0][0]},{segs[0][0][1]} " + " ".join(f"C{a[0]},{a[1]} {b[0]},{b[1]} {c[0]},{c[1]}" for _, a, b, c in segs)
    poly = []
    for sgm in segs:
        poly += cubic_pts(*sgm)[(1 if poly else 0):]
    lens = [0.0]
    for i in range(1, len(poly)):
        lens.append(lens[-1] + math.dist(poly[i - 1], poly[i]))
    seg_end = [lens[40 * (k + 1)] / lens[-1] for k in range(3)]
    R0, RD = 5.0, 4.4                                   # the voyage starts once the poster story has played
    arrive = [R0 - .2] + [R0 + RD * ease_time(f) for f in seg_end]

    islands = ""
    for k, (x, y, yr, txt, side) in enumerate(isl):
        rnd = random.Random(k + 11)
        blob = " ".join(f"{x + math.cos(a)*(30 + rnd.uniform(-3, 3)):.1f},{y + math.sin(a)*(11 + rnd.uniform(-2, 2)):.1f}"
                        for a in [i * math.pi / 8 for i in range(16)])
        hill = f'<path d="M{x-16},{y-2} Q{x-4},{y-24} {x+12},{y-3} Z" fill="{LEAF}" stroke="{INK}" stroke-width="1"/>'
        palm = (f'<path d="M{x+14},{y-3} Q{x+17},{y-16} {x+13},{y-26}" fill="none" stroke="{WOOD}" stroke-width="2"/>'
                f'<path d="M{x+13},{y-26} q-10,-2 -14,5 M{x+13},{y-26} q9,-4 13,3 M{x+13},{y-26} q-2,-8 -9,-10 M{x+13},{y-26} q5,-8 12,-7" '
                f'fill="none" stroke="{LEAF}" stroke-width="2.2" stroke-linecap="round"/>')
        ly1, ly2 = (y + 30, y + 44) if side == "below" else (y - 62, y - 47)
        last = k == 3
        art = f'<polygon points="{blob}" fill="{STRAW}" stroke="{INK}" stroke-width="1.3"/>{hill}{palm}'
        islands += (f'<g opacity=".3">{art}</g><g class="land"{delay(arrive[k])}>{art}</g>'
                    f'<g class="rise"{delay(arrive[k] + .1)}>'
                    f'<text x="{x}" y="{ly1}" text-anchor="middle" class="d {"red" if last else "sk"}" font-size="15">{yr}</text>'
                    f'<text x="{x}" y="{ly2}" text-anchor="middle" class="s skm" font-size="12" font-style="italic">{esc(txt)}</text></g>')
    xmark = f'<g class="throb" style="animation-delay:{arrive[3]+.7:.2f}s">{strike_x(824, 176, 6, arrive[3] + .25, 4.5)}</g>'

    route = (f'<mask id="rm"><path d="{d_route}" fill="none" stroke="#fff" stroke-width="10" pathLength="1" class="draw" '
             f'style="animation-duration:{RD}s;animation-delay:{R0}s"/></mask>'
             f'<path d="{d_route}" fill="none" stroke="{t["route"]}" stroke-width="2.2" stroke-dasharray="2 7" stroke-linecap="round" '
             f'mask="url(#rm)" opacity=".85"/><path id="route" d="{d_route}" fill="none"/>')
    voyage = (f'<g opacity="0"><set attributeName="opacity" to="1" begin="{R0}s" fill="freeze"/>'
              f'<animateMotion dur="{RD}s" begin="{R0}s" fill="freeze" calcMode="spline" keyTimes="0;1" keyPoints="0;.93" '
              f'keySplines="{" ".join(map(str, EASE))}"><mpath xlink:href="#route"/></animateMotion>'
              f'<g transform="translate(0,-6)">{ship(.9)}</g></g>')
    for k, lag in enumerate((.10, .2, .3)):
        voyage += (f'<circle r="{2.4 - k*.6:.1f}" fill="none" stroke="{SEA}" stroke-width="1.2" opacity="0">'
                   f'<animate attributeName="opacity" values="0;.7;.7;0" keyTimes="0;.1;.85;1" dur="{RD}s" begin="{R0+lag}s" fill="freeze"/>'
                   f'<animateMotion dur="{RD}s" begin="{R0+lag}s" fill="freeze" calcMode="spline" keyTimes="0;1" keyPoints="0;.93" '
                   f'keySplines="{" ".join(map(str, EASE))}"><mpath xlink:href="#route"/></animateMotion></circle>')

    title = (f'<g class="rise"{delay(.3)}><text x="470" y="66" class="d sk" font-size="24">The route so far</text>'
             f'<text x="471" y="88" class="s skm" font-size="13" font-style="italic">four stops so far, more to come</text></g>')

    # the poster is pinned straight onto the chart; a soft shadow lifts it off the paper
    px, py, pw, ph = 40, 40, 382, 420
    cx = px + pw / 2
    shadow = f'<path d="{torn(px+5, py+7, pw, ph, 3)}" fill="{INK}" opacity=".16"/>'
    vals = walk(34, 26)
    lo, hi = min(vals), max(vals)
    fx0, fy0, fx1, fy1 = px + 34, py + 92, px + pw - 34, py + 262
    cpts = [(fx0 + 14 + (fx1 - fx0 - 28) * i / 33, fy1 - 16 - (fy1 - fy0 - 52) * (v - lo) / (hi - lo)) for i, v in enumerate(vals)]
    cpath = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in cpts)
    grid = "".join(f'<line x1="{fx0+10}" x2="{fx1-10}" y1="{y}" y2="{y}" stroke="{INK2}" stroke-opacity=".22" stroke-dasharray="3 4"/>'
                   for y in range(fy0 + 40, fy1 - 4, 34))
    bounty, bx_end = odometer(cx - 104, py + 378, "2,027,000", 30, "ink", "odo", 2.7)
    poster = f"""
<clipPath id="pclip"><path d="{torn(px, py, pw, ph, 3)}"/></clipPath>
<g class="sway"><g class="jolt">
{paper(px, py, pw, ph, t, seed=3)}
{letters("WANTED", cx, py+74, 68, "ink", "stampin", 1.0, .09, ls=3)}
<rect x="{fx0}" y="{fy0}" width="{fx1-fx0}" height="{fy1-fy0}" fill="{t['panel']}" stroke="{INK}" stroke-width="3"/>
{tlabel(fx0+12, fy0+20, "BOUNTY HISTORY  ·  2023 → 2027", 10)}
{grid}
<path d="{cpath} L{cpts[-1][0]:.1f},{fy1-6} L{cpts[0][0]:.1f},{fy1-6} Z" fill="{STRAW}" fill-opacity=".45" class="fade" style="animation-delay:2.9s;animation-duration:.8s"/>
<path d="{cpath}" pathLength="1" fill="none" stroke="{RED}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" class="draw" style="animation-delay:1.6s;animation-duration:1.6s"/>
<path d="{cpath}" pathLength="1" fill="none" stroke="#FFF6DC" stroke-width="3.6" stroke-linecap="round" class="glint" style="animation-delay:5.2s"/>
<circle cx="{cpts[-1][0]:.1f}" cy="{cpts[-1][1]:.1f}" r="5" fill="{RED}" class="pop" style="animation-delay:3.15s"/>
<g class="lup" style="animation-delay:2.0s"><text x="{cx}" y="{py+298}" text-anchor="middle" class="d ink" font-size="21" letter-spacing="2">OPEN TO 2027 ROLES</text></g>
{letters("ESHWAR ANAND", cx, py+340, 38, "ink", "lup", 2.2, .04, ls=1)}
<g class="fade" style="animation-delay:2.7s"><text x="{cx-120}" y="{py+378}" text-anchor="middle" class="s ink" font-size="24" font-weight="700">₹</text></g>
{bounty}
<g class="fade" style="animation-delay:3.6s"><text x="{bx_end+6}" y="{py+378}" class="d ink" font-size="30">-</text></g>
<g class="fade" style="animation-delay:3.7s"><text x="{cx}" y="{py+404}" text-anchor="middle" class="s ink2" font-size="12.5" font-style="italic">bounty still rising · learning by building small things</text></g>
<g transform="translate({px+pw-104},{fy1-40}) rotate(-9) scale(.9)"><g class="stamp">
<g><rect x="-74" y="-25" width="148" height="50" rx="5" fill="none" stroke="{RED}" stroke-width="3"/>
<rect x="-68" y="-19" width="136" height="38" rx="3" fill="none" stroke="{RED}" stroke-width="1"/>
<text x="0" y="-2" text-anchor="middle" class="d red" font-size="15">IIT HYDERABAD</text>
<text x="0" y="13" text-anchor="middle" class="ty red" font-size="9.5" font-weight="700" letter-spacing=".4">B.TECH · CLASS OF '27</text></g></g>
<circle r="40" fill="none" stroke="{RED}" stroke-width="2" class="splash"/></g>
<g class="pop" style="animation-delay:.75s"><circle cx="{px+26}" cy="{py+20}" r="6" fill="{RED}" stroke="{INK}" stroke-width="1"/><circle cx="{px+24}" cy="{py+18}" r="1.8" fill="#fff" opacity=".7"/></g>
<g class="pop" style="animation-delay:.85s"><circle cx="{px+pw-26}" cy="{py+20}" r="6" fill="{RED}" stroke="{INK}" stroke-width="1"/><circle cx="{px+pw-28}" cy="{py+18}" r="1.8" fill="#fff" opacity=".7"/></g>
<g clip-path="url(#pclip)"><rect class="sheen" x="{px-160}" y="{py-40}" width="110" height="{ph+80}" fill="url(#sheen)" transform="skewX(-18)"/></g>
</g></g>"""
    hero_css = f"""
.sway{{transform-box:view-box;transform-origin:{cx}px {py+20}px;animation:drop .85s cubic-bezier(.3,0,.2,1) both, sway 8s ease-in-out .85s infinite}}
@keyframes drop{{0%{{opacity:0;transform:translateY(-70px) rotate(-5deg)}}55%{{opacity:1;transform:translateY(5px) rotate(.6deg) scale(1.01,.975)}}78%{{transform:translateY(-3px) rotate(-.3deg)}}100%{{transform:none}}}}
@keyframes sway{{0%,100%{{transform:rotate(0deg)}}50%{{transform:rotate(-1.1deg)}}}}
.jolt{{transform-box:view-box;transform-origin:{cx}px {py+20}px;animation:jolt .4s ease-out 4.45s both}}
@keyframes jolt{{0%{{transform:none}}25%{{transform:translateY(3px) scale(.997)}}60%{{transform:translateY(-1px)}}100%{{transform:none}}}}
.stamp{{transform-box:fill-box;transform-origin:center;animation:stamp .85s cubic-bezier(.3,0,.2,1) 3.65s both}}
@keyframes stamp{{0%{{opacity:0;transform:scale(2.6) rotate(-20deg)}}45%{{opacity:.9;transform:scale(1.45) rotate(-14deg)}}62%{{transform:scale(1.5) rotate(-14deg)}}88%{{opacity:1;transform:scale(.93) rotate(0deg)}}100%{{transform:none}}}}
.splash{{opacity:0;transform-box:fill-box;transform-origin:center;animation:splash .7s ease-out 4.45s both}}
@keyframes splash{{from{{opacity:.7;transform:scale(.5)}}to{{opacity:0;transform:scale(1.7)}}}}
.sheen{{animation:sheen 11s cubic-bezier(.45,0,.55,1) 4.9s infinite both}}
@keyframes sheen{{0%{{transform:skewX(-18deg) translateX(0)}}14%,100%{{transform:skewX(-18deg) translateX(640px)}}}}
.land{{transform-box:fill-box;transform-origin:center;animation:land .5s cubic-bezier(.34,1.56,.64,1) both}}
@keyframes land{{from{{opacity:0;transform:scale(.6)}}}}
.wv{{animation:wv 3.6s ease-in-out infinite}} @keyframes wv{{50%{{transform:translateY(-2.5px)}}}}
.needle{{transform-box:view-box;transform-origin:846px 428px;animation:needle 6s ease-in-out infinite}}
@keyframes needle{{0%,100%{{transform:rotate(-7deg)}}50%{{transform:rotate(9deg)}}}}
.whale{{animation:whale 9s ease-in-out infinite}}
@keyframes whale{{0%,55%,100%{{transform:translateY(24px);opacity:0}}65%,85%{{transform:none;opacity:1}}}}"""

    body = chart + compass + whale + title + route + islands + xmark + voyage + shadow + poster
    title_txt = ("Wanted poster for Eshwar Anand, nailed to a harbour post. A red bounty-history chart climbs from 2023 to 2027, "
                 "'Open to 2027 roles', bounty still rising, stamped IIT Hyderabad, B.Tech class of 2027. Beside it a small ship "
                 "sails a dotted route across four islands: 2023 joined IIT Hyderabad, 2025 interned at QuickVerse, "
                 "2026 building side projects, 2027 graduating.")
    write("hero", theme, doc(W, H, t, body, title_txt, hero_css, bg=False))


# ---------------------------------------------------------------- project cards
PROJECTS = [
    dict(slug="stok", file="03", sector="ML · MARKETS", title="SmartStock",
         desc=["Tried to call L&T's next-day move with six", "models, each one up against a simple baseline."],
         stats=[("24 yrs", "of daily data"), ("6", "models compared"), ("63.2%", "vs 58.8% baseline")], seed=3),
    dict(slug="skil", file="04", sector="SQL · ANALYTICS", title="Job Market Skills",
         desc=["Which data skills get asked for most, and", "which ones pay? Dug through real postings in SQL."],
         stats=[("788K", "job postings"), ("24", "skills compared"), ("8 / 8", "top roles need SQL")], seed=11),
    dict(slug="evgo", file="05", sector="STRATEGY · GTM", title="EV Go-To-Market",
         desc=["Could a ₹11 lakh city EV find buyers in India?", "Sized the market and planned a small beta."],
         stats=[("~$48B", "market sized"), ("5", "segments ranked"), ("75", "user beta designed")], seed=5),
    dict(slug="mind", file="06", sector="ML · WELLBEING", title="Mental Health Predictor",
         desc=["Guesses a student's wellbeing score from sleep,", "study and screen time. Runs behind a small API."],
         stats=[("5,000", "survey records"), ("R² 0.88", "vs 0.75 baseline"), ("API", "+ web frontend")], seed=9),
]


def treasure_line(x, y, w, h, seed, d=.3):
    vals = walk(14, seed)
    lo, hi = min(vals), max(vals)
    pts = [(x + w * i / 13, y + h - h * (v - lo) / (hi - lo)) for i, v in enumerate(vals)]
    p = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    ex, ey = pts[-1]
    return (f'<mask id="tm"><path d="{p}" fill="none" stroke="#fff" stroke-width="8" pathLength="1" class="draw" '
            f'style="animation-duration:1.6s;animation-delay:{d}s"/></mask>'
            f'<path d="{p}" fill="none" stroke="{INK}" stroke-width="2" stroke-dasharray="2 5" stroke-linecap="round" mask="url(#tm)" class="march"/>'
            f'<g class="throb" style="animation-delay:{d + 2:.2f}s">' + strike_x(ex, ey, 6, d + 1.55) + '</g>')


def project_card(p, t, theme, k=0):
    W, H = 440, 256
    sh, shc = sheen(W, H, 2.5 + k * 1.3, 11)
    stats = ""
    for i, (v, lbl) in enumerate(p["stats"]):
        sx = 30 + i * 132
        num, _ = odometer(sx, 198, v, 21, "ink", f"o{i}", .45 + i*.12)
        stats += (num + f'<g class="rise"{delay(.6 + i*.12)}><text x="{sx}" y="216" class="s ink2" font-size="11.5" font-style="italic">{esc(lbl)}</text></g>')
    body = f"""
{tlabel(30, 42, f"FILE Nº {p['file']}", 10.5, "red")}
{tlabel(122, 42, "· WANTED FOR " + p['sector'], 10.5)}
<g class="rise"{delay(.1)}><text x="30" y="82" class="d ink" font-size="23">{esc(p['title'])}</text></g>
<g class="rise"{delay(.2)}><text x="30" y="110" class="s ink2" font-size="13.5">{esc(p['desc'][0])}</text>
<text x="30" y="129" class="s ink2" font-size="13.5">{esc(p['desc'][1])}</text></g>
<line x1="30" x2="{W-30}" y1="154" y2="154" stroke="{INK2}" stroke-opacity=".4" stroke-dasharray="3 4"/>
{treasure_line(W-96, 26, 62, 22, p['seed'])}
{stats}
{tlabel(30, H-24, "FOLLOW THE MAP", 10, "red")}
<g class="nudge"><text x="146" y="{H-24}" class="ty red" font-size="11" font-weight="700">→</text></g>
{sh}"""
    write(f"card-{p['slug']}", theme, doc(W, H, t, body, f"{p['title']}: {' '.join(p['desc'])} "
                                          + "; ".join(f"{v} {l}" for v, l in p['stats']), shc + AMBIENT_CSS))


def flagship(t, theme):
    W, H = 900, 286
    sh, shc = sheen(W, H, 2.5, 11)
    stats = [("17K", "fact-checks indexed"), ("3", "languages"), ("0", "wrong-source answers"), ("~15", "people use it")]
    st = ""
    for i, (v, l) in enumerate(stats):
        sx, sy = 34 + (i % 2) * 230, 206 + (i // 2) * 40
        num, end = odometer(sx, sy, v, 23, "ink", f"f{i}", .45 + i*.12)
        st += num + f'<g class="rise"{delay(.6+i*.12)}><text x="{end + 10:.0f}" y="{sy}" class="s ink2" font-size="12.5" font-style="italic">{esc(l)}</text></g>'
    cx = 516
    chat = f"""
<rect x="{cx}" y="30" width="356" height="226" rx="10" fill="{t['panel']}" stroke="{INK2}" stroke-opacity=".5"/>
{tlabel(cx+18, 54, "FAMILY GROUP", 10)}
<g class="loop-fwd">
<rect x="{cx+18}" y="68" width="262" height="60" rx="10" fill="{t['bubble']}" stroke="{INK2}" stroke-opacity=".5"/>
<text x="{cx+30}" y="87" class="s ink2" font-size="10.5" font-style="italic">↪ Forwarded many times</text>
<text x="{cx+30}" y="106" class="s ink" font-size="13">New ₹2000 notes have a GPS nano-chip</text>
<text x="{cx+30}" y="121" class="s ink" font-size="13">inside them!! Share with everyone 🙏</text></g>
<g class="loop-typ">
<rect x="{cx+300}" y="140" width="50" height="22" rx="11" fill="{t['bubble']}" stroke="{INK2}" stroke-opacity=".5"/>
<circle cx="{cx+314}" cy="151" r="2.6" fill="{INK2}" class="b1"/><circle cx="{cx+325}" cy="151" r="2.6" fill="{INK2}" class="b2"/><circle cx="{cx+336}" cy="151" r="2.6" fill="{INK2}" class="b3"/></g>
<g class="loop-rep">
<rect x="{cx+70}" y="168" width="270" height="76" rx="10" fill="{t['bubble']}" stroke="{SEA}" stroke-width="1.4"/>
<g transform="translate({cx+112},189) rotate(-6)"><g><rect x="-28" y="-12" width="56" height="22" rx="3" fill="none" stroke="{RED}" stroke-width="2.2"/>
<text x="0" y="4" text-anchor="middle" class="d red" font-size="13">FALSE</text></g></g>
<text x="{cx+150}" y="193" class="s ink2" font-size="11" font-style="italic">matched a published fact-check</text>
<text x="{cx+84}" y="217" class="s ink" font-size="12.5">Hi Uncle! This one has been checked and</text>
<text x="{cx+84}" y="234" class="s ink" font-size="12.5">it isn't true. Here's the source 🙂</text></g>"""
    c = """
.loop-fwd{animation:fwd 11s cubic-bezier(.16,1,.3,1) infinite}
.loop-typ{opacity:0;animation:typ 11s linear infinite}
.loop-rep{animation:rep 11s cubic-bezier(.34,1.56,.64,1) infinite}
@keyframes fwd{0%{opacity:0;transform:translateY(12px)}6%,88%{opacity:1;transform:none}95%,100%{opacity:0}}
@keyframes typ{0%,11%{opacity:0}14%,26%{opacity:1}29%,100%{opacity:0}}
@keyframes rep{0%,28%{opacity:0;transform:translateY(12px)}34%,88%{opacity:1;transform:none}95%,100%{opacity:0}}
.b1,.b2,.b3{animation:bb 1s ease-in-out infinite}.b2{animation-delay:.15s}.b3{animation-delay:.3s}
@keyframes bb{50%{transform:translateY(-3px)}}"""
    body = f"""
{tlabel(34, 48, "FILE Nº 02", 10.5, "red")}
{tlabel(126, 48, "· MOST WANTED", 10.5)}
<g class="rise"{delay(.1)}><text x="34" y="92" class="d ink" font-size="27">WhatsApp Forward Checker</text></g>
<g class="rise"{delay(.2)}>
<text x="34" y="122" class="s ink2" font-size="14">Paste in a forward from the family group. It finds the fact-check</text>
<text x="34" y="141" class="s ink2" font-size="14">that already exists and writes a polite reply you can send back.</text>
<text x="34" y="160" class="s ink2" font-size="14">No match? It says "Unverified" rather than making something up.</text></g>
{st}
{chat}
{sh}"""
    write("card-fact", theme, doc(W, H, t, body,
                                  "WhatsApp Forward Checker: paste a forward and it looks for a published fact-check and drafts a polite reply. "
                                  "17K fact-checks, 3 languages, 0 wrong-source answers after fixes, used by about 15 people.", c + shc))


# ---------------------------------------------------------------- newest project: antibiotic resistance
AMR_ROWS = [  # MCC: catalog lookup rule vs model on the lineage split (from the repo's results table)
    ("ceftazidime", .22, .83, ""), ("meropenem", .84, .81, "no gain"), ("gentamicin", .42, .83, ""),
    ("ciprofloxacin", .34, .80, ""), ("trimeth / sulfa", .74, .73, "no gain"), ("colistin", .20, .40, "control"),
]
AMR_GENES = [(.14, "KPC", RED), (.33, "NDM", RED), (.52, "OXA-48", RED), (.71, "sul1", SEA), (.88, "aac(6')", SEA)]


def amr(t, theme):
    W, H = 900, 340
    # left: the story
    tsize = 21
    while text_width("Antibiotic Resistance Predictor", tsize, .2) > 400:
        tsize -= .5
    desc, _ = paragraph([("A lab needs days to grow a bacterium and test each antibiotic. This one", False),
                         ("reads the genome instead,", True),
                         ("calls 6 antibiotics, and explains each call from a gene catalog. The LLM only writes the sentence, and it's", False),
                         ("allowed to say the catalog can't explain it.", True)], 34, 150, 13.5, 19.5, 404, 1.6, cls="ink2")
    st = ""
    for i, (v, l) in enumerate([("31,216", "lab results"), ("7,940", "genomes"), ("171", "genes as features"), ("1.4M", "gene hits sorted")]):
        sx, sy = 34 + (i % 2) * 214, 246 + (i // 2) * 36
        num, end = odometer(sx, sy, v, 22, "ink", f"a{i}", .5 + i * .12)
        st += num + f'<g class="rise"{delay(.65 + i*.12)}><text x="{end + 9:.0f}" y="{sy}" class="s ink2" font-size="12" font-style="italic">{esc(l)}</text></g>'
    left = f"""
{tlabel(34, 48, "FILE Nº 01", 10.5, "red")}
{tlabel(126, 48, "· MOST WANTED · BIO × ML", 10.5)}
<g class="rise"{delay(.1)}><text x="34" y="90" class="d ink" font-size="{tsize}" letter-spacing=".2">Antibiotic Resistance Predictor</text></g>
<g class="rise"{delay(.2)}><text x="34" y="114" class="s ink2" font-size="13.5" font-style="italic">for <tspan font-weight="700">Klebsiella pneumoniae</tspan>, a WHO critical-priority bacterium</text></g>
<g class="rise"{delay(.3)}>{desc}</g>
{st}
<g class="rise"{delay(1.1)}><text x="34" y="{H-22}" class="s ink2" font-size="11" font-style="italic">Research only. Built on public data and never tested on a real patient sample.</text></g>
<g transform="translate(418,40) rotate(-9)"><g class="newstamp"><rect x="-34" y="-15" width="68" height="28" rx="3" fill="none" stroke="{RED}" stroke-width="2.4"/>
<rect x="-30" y="-11" width="60" height="20" rx="2" fill="none" stroke="{RED}" stroke-width=".8"/>
<text x="0" y="5" text-anchor="middle" class="d red" font-size="15" letter-spacing="1">NEW</text></g></g>"""

    # right: genome scan on top, then "does ML beat a lookup table?" dumbbells
    px, py, pw, ph = 470, 26, 400, H - 48
    dx0, dx1, dy = px + 20, px + pw - 20, py + 46
    helix_a = "M" + " L".join(f"{dx0 + k*4:.1f},{dy + 9*math.sin(k*4/26*math.pi):.1f}" for k in range(int((dx1-dx0)/4) + 1))
    helix_b = "M" + " L".join(f"{dx0 + k*4:.1f},{dy - 9*math.sin(k*4/26*math.pi):.1f}" for k in range(int((dx1-dx0)/4) + 1))
    rungs = "".join(f'<line x1="{x:.0f}" x2="{x:.0f}" y1="{dy - 7*abs(math.sin((x-dx0)/26*math.pi)):.1f}" '
                    f'y2="{dy + 7*abs(math.sin((x-dx0)/26*math.pi)):.1f}" stroke="{INK2}" stroke-width="1.2" opacity=".55"/>'
                    for x in range(dx0 + 6, dx1, 13))
    scan_t, scan_d = 7.0, 2.0
    genes = ""
    for f, name, col in AMR_GENES:
        gx = dx0 + (dx1 - dx0) * f
        hit = scan_d + f * scan_t * .7
        genes += (f'<rect x="{gx-3:.1f}" y="{dy-11}" width="6" height="22" rx="2" fill="{col}" stroke="{INK}" stroke-width=".8" '
                  f'class="gene" style="animation-delay:{hit:.2f}s"/>'
                  f'<g class="glab" style="animation-delay:{hit:.2f}s"><text x="{gx:.1f}" y="{dy+26}" text-anchor="middle" class="ty" '
                  f'font-size="9" font-weight="700" fill="{col}">{esc(name)}</text></g>')
    scan = (f'<clipPath id="scl"><rect x="{dx0-6}" y="{dy-18}" width="{dx1-dx0+12}" height="36"/></clipPath>'
            f'<g clip-path="url(#scl)"><g class="scan" style="animation-delay:{scan_d}s">'
            f'<rect x="{dx0-30}" y="{dy-18}" width="26" height="36" fill="url(#scg)"/>'
            f'<line x1="{dx0-4}" x2="{dx0-4}" y1="{dy-18}" y2="{dy+18}" stroke="{RED}" stroke-width="1.6"/></g></g>')
    ax0, ax1 = px + 128, px + pw - 52
    X = lambda v: ax0 + (ax1 - ax0) * v
    rows = ""
    for i, (drug, base, model, note) in enumerate(AMR_ROWS):
        ry = py + 132 + i * 23
        d0 = 1.4 + i * .22
        ctrl = note == "control"
        col = INK2 if ctrl else RED
        rows += (f'<g class="rise"{delay(d0 - .2)}><text x="{px+20}" y="{ry+4}" class="s {"ink2" if ctrl else "ink"}" font-size="12.5"'
                 f'{" font-style=\"italic\"" if ctrl else ""}>{esc(drug)}</text></g>'
                 f'<line x1="{ax0}" x2="{ax1}" y1="{ry}" y2="{ry}" stroke="{INK2}" stroke-opacity=".18"/>'
                 f'<circle cx="{X(base):.1f}" cy="{ry}" r="4.5" fill="{t["bubble"]}" stroke="{INK}" stroke-width="1.4" class="pop"{delay(d0)}/>'
                 f'<path d="M{X(base):.1f},{ry} L{X(model):.1f},{ry}" pathLength="1" stroke="{col}" stroke-width="2.4" '
                 f'stroke-linecap="round" class="pen" style="animation-duration:.5s;animation-delay:{d0+.25:.2f}s"/>'
                 f'<circle cx="{X(model):.1f}" cy="{ry}" r="5.5" fill="{col}" stroke="{INK}" stroke-width="1.2" class="ping" '
                 f'style="animation:pop .6s cubic-bezier(.34,1.56,.64,1) {d0+.7:.2f}s both,ping 9s ease-in-out {d0+4+i*.5:.2f}s infinite"/>'
                 f'<g class="fade"{delay(d0+.8)}><text x="{px+pw-16}" y="{ry+4}" text-anchor="end" class="d ink" font-size="12.5">'
                 f'{model:.2f}</text></g>')
        if note:
            if note == "no gain":
                lx, anc, lbl = min(X(base), X(model)) - 10, "end", "no gain over lookup"
            else:
                lx, anc, lbl = X(model) + 12, "start", "kept as a negative control"
            rows += (f'<g class="fade"{delay(d0+1.1)}><text x="{lx:.1f}" y="{ry+3.5}" text-anchor="{anc}" class="s red" font-size="10" '
                     f'font-style="italic">{lbl}</text></g>')
    ticks = "".join(f'<text x="{X(v):.1f}" y="{py+ph-26}" text-anchor="middle" class="ty ink2" font-size="9">{v:g}</text>'
                    f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{py+118}" y2="{py+ph-38}" stroke="{INK2}" stroke-opacity=".15" stroke-dasharray="2 3"/>'
                    for v in (0, .5, 1))
    right = f"""
<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="10" fill="{t['panel']}" stroke="{INK2}" stroke-opacity=".5"/>
{tlabel(px+20, py+22, "1 · READ THE GENOME", 9.5)}
<path d="{helix_a}" fill="none" stroke="{SEA}" stroke-width="2" class="draw" style="animation-duration:1.4s;animation-delay:.3s" pathLength="1"/>
<path d="{helix_b}" fill="none" stroke="{SEA2}" stroke-width="2" opacity=".7" class="draw" style="animation-duration:1.4s;animation-delay:.45s" pathLength="1"/>
<g class="fade"{delay(1)}>{rungs}</g>
{genes}{scan}
{tlabel(px+20, py+106, "2 · ML VS. A LOOKUP TABLE", 9.5)}
<g class="fade"{delay(1.2)}><circle cx="{px+pw-150}" cy="{py+102}" r="3.5" fill="{t['bubble']}" stroke="{INK}"/>
<text x="{px+pw-142}" y="{py+106}" class="s ink2" font-size="10.5" font-style="italic">catalog rule</text>
<circle cx="{px+pw-72}" cy="{py+102}" r="4" fill="{RED}" stroke="{INK}"/>
<text x="{px+pw-64}" y="{py+106}" class="s ink2" font-size="10.5" font-style="italic">model</text></g>
{ticks}
{rows}
<text x="{px+20}" y="{py+ph-10}" class="s ink2" font-size="10.5" font-style="italic">MCC on a lineage split, so near-identical outbreak genomes never sit on both sides.</text>"""
    c = f"""
.newstamp{{transform-box:fill-box;transform-origin:center;animation:nst .8s cubic-bezier(.2,1.4,.4,1) 2.4s both}}
@keyframes nst{{0%{{opacity:0;transform:scale(2.4) rotate(14deg)}}45%{{opacity:.9;transform:scale(1.35) rotate(4deg)}}100%{{opacity:1;transform:none}}}}
.scan{{animation:scan {scan_t}s cubic-bezier(.45,0,.55,1) infinite both}}
@keyframes scan{{0%{{transform:translateX(0);opacity:0}}5%{{opacity:1}}70%{{transform:translateX({dx1-dx0+8}px);opacity:1}}76%,100%{{transform:translateX({dx1-dx0+8}px);opacity:0}}}}
.gene{{transform-box:fill-box;transform-origin:center;animation:gene {scan_t}s ease-out infinite both}}
@keyframes gene{{0%{{opacity:.25;transform:scaleY(.5)}}4%{{opacity:1;transform:scaleY(1.35)}}12%,88%{{opacity:1;transform:none}}100%{{opacity:.25;transform:scaleY(.5)}}}}
.glab{{animation:glab {scan_t}s ease-out infinite both}}
@keyframes glab{{0%{{opacity:0;transform:translateY(4px)}}6%,86%{{opacity:1;transform:none}}96%,100%{{opacity:0}}}}"""
    defs = (f'<defs><linearGradient id="scg" x1="0" x2="1"><stop offset="0" stop-color="{STRAW}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{STRAW}" stop-opacity=".7"/></linearGradient></defs>')
    sh, shc = sheen(W, H, 3.5, 12)
    alt = ("Antibiotic Resistance Predictor for Klebsiella pneumoniae. Reads a bacterium's genome, predicts resistance to 6 antibiotics "
           "and explains each call from a gene catalog; the LLM only writes the explanation or refuses. Trained on 31,216 lab results "
           "from 7,940 genomes. MCC on a lineage split versus a catalog lookup rule: ceftazidime 0.83 vs 0.22, meropenem 0.81 vs 0.84 "
           "(no gain), gentamicin 0.83 vs 0.42, ciprofloxacin 0.80 vs 0.34, trimethoprim/sulfamethoxazole 0.73 vs 0.74, "
           "colistin 0.40 vs 0.20 (kept as a negative control). Research only.")
    write("card-amr", theme, doc(W, H, t, defs + left + right + sh, alt, c + shc + AMBIENT_CSS))


# ---------------------------------------------------------------- experience
def earnings(t, theme):
    W, H = 900, 270
    sh, shc = sheen(W, H, 3, 12)
    kpis = [("20+", "campuses", .55), ("10K+", "users", .9), ("3×", "user engagement", .75),
            ("+50%", "fulfilment speed", .6), ("10+", "vendor partners", .5)]
    tiles = ""
    for i, (v, l, f) in enumerate(kpis):
        x = 34 + i * 168
        tiles += f"""<g class="rise"{delay(.35+i*.1)}><g class="lift" style="animation-delay:{3 + i*.5:.1f}s">
<path d="{torn(x, 128, 154, 96, 40+i, j=1.4, step=12)}" fill="{t['panel']}" stroke="{INK2}" stroke-opacity=".35"/>
{odometer(x+16, 168, v, 28, "ink", f"e{i}", .5+i*.12)[0]}
<text x="{x+16}" y="189" class="s ink2" font-size="12" font-style="italic">{esc(l)}</text>
<rect x="{x+16}" y="203" width="122" height="4" rx="2" fill="{INK2}" fill-opacity=".2"/>
<rect x="{x+16}" y="203" width="{122*f:.0f}" height="4" rx="2" fill="{RED}" class="growx"{delay(.7+i*.1)}/></g></g>"""
    body = f"""
{tlabel(34, 48, "VOYAGE LOG", 11, "red")}
{tlabel(W-34, 48, "MAR – JUL 2025  ·  HYDERABAD", 11, anchor="end")}
<g class="rise"{delay(.1)}><text x="34" y="86" class="d ink" font-size="25">QuickVerse <tspan class="s ink2" font-size="16" font-style="italic">· Business Development Intern</tspan></text></g>
<g class="rise"{delay(.2)}><text x="34" y="110" class="s ink2" font-size="13.5">A drone-delivery startup for colleges. I worked on getting it into more Hyderabad campuses: vendors, delivery partners, day-to-day ops.</text></g>
{tiles}
<text x="34" y="{H-24}" class="s ink2" font-size="11" font-style="italic">Most of these are team numbers. The vendor deals were the part I handled myself.</text>
{sh}"""
    write("earnings", theme, doc(W, H, t, body,
                                 "Experience: Business Development Intern at QuickVerse, a drone-enabled delivery startup, March to July 2025. "
                                 "Part of a team that reached 20+ campuses and 10,000+ users, 3x engagement, 50% faster fulfilment; "
                                 "negotiated 10+ vendor partnerships.", shc + AMBIENT_CSS))


# ---------------------------------------------------------------- skills
SECTORS = [
    ("Product & Strategy", RED, ["Market sizing", "Go-to-market", "Customer segments", "A/B test design", "PRDs & roadmaps"]),
    ("Data & Analytics", SEA, ["SQL · PostgreSQL", "Excel models", "Python · pandas", "Tableau · Power BI", "Metrics & evaluation"]),
    ("AI & ML", STRAW, ["RAG · LangChain", "Chroma · vector search", "scikit-learn · XGBoost", "TensorFlow · Keras", "SHAP explanations"]),
    ("Build & Ship", LEAF, ["FastAPI · REST", "Streamlit apps", "Docker", "Git · GitHub", "Pydantic"]),
]


def sectors(t, theme):
    W, H = 900, 270
    sh, shc = sheen(W, H, 3.5, 12)
    span, x, bar, d = W - 68, 34.0, "", .2
    for name, col, items in SECTORS:
        ww = span / len(SECTORS)
        bar += (f'<rect x="{x:.1f}" y="70" width="{ww-4:.1f}" height="9" rx="4.5" fill="{col}" stroke="{INK}" stroke-width="1" '
                f'class="growx"{delay(d)}/>')
        x += ww
        d += .25
    cols = ""
    for i, (name, col, items) in enumerate(SECTORS):
        cx = 34 + i * 212
        rows = "".join(f'<text x="{cx}" y="{150 + j*20}" class="s ink" font-size="13.5">{esc(it)}</text>' for j, it in enumerate(items))
        cols += (f'<g class="rise"{delay(.45+i*.12)}><circle cx="{cx+6}" cy="115" r="6" fill="{col}" stroke="{INK}" class="ping" style="animation-delay:{2.5 + i*.6:.1f}s"/>'
                 f'<text x="{cx+20}" y="120" class="d ink" font-size="15">{esc(name)}</text>{rows}</g>')
    body = f"""
{tlabel(34, 48, "ARSENAL", 11, "red")}
{tlabel(W-34, 48, "STILL ADDING TO THE SHIP", 11, anchor="end")}
{bar}
{cols}
{sh}"""
    write("sectors", theme, doc(W, H, t, body, "Skills. " + " ".join(f"{n}: {', '.join(i)}." for n, _, i in SECTORS), shc + AMBIENT_CSS))


# ---------------------------------------------------------------- contributions
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-build"})
    return urllib.request.urlopen(req, timeout=20).read().decode()


def fetch_contributions():
    try:
        page = get(f"https://github.com/users/{USER}/contributions")
    except Exception as e:  # offline: keep whatever chart already exists
        print("contributions fetch failed:", e)
        return None
    ids = {cid: d for d, cid in re.findall(r'data-date="(\d{4}-\d\d-\d\d)" id="([^"]+)"', page)}
    days = {}
    for cid, txt in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)', page):
        if cid in ids:
            m = re.match(r"(\d+) contribution", txt)
            days[ids[cid]] = int(m.group(1)) if m else 0
    return dict(sorted(days.items())) or None


def fetch_repo_count():
    try:
        return json.loads(get(f"https://api.github.com/users/{USER}"))["public_repos"]
    except Exception as e:
        print("repo count fetch failed:", e)
        return 5


def volume(t, theme, days, repos):
    W, H = 900, 276
    sh, shc = sheen(W, H, 3, 12)
    items = list(days.items())
    first_active = next((i for i, (_, c) in enumerate(items) if c), 0)
    start = max(0, min(first_active - 28, len(items) - 7 * 12))
    start -= start % 7  # keep weeks aligned to Sundays
    items = items[start:]
    weeks = [sum(c for _, c in items[i:i+7]) for i in range(0, len(items), 7)]
    total, best = sum(weeks), max(weeks) if weeks else 0
    active = sum(1 for _, c in items if c > 0)
    x0, x1, yb, top = 34, 606, 214, 78
    bw = (x1 - x0) / max(len(weeks), 1)
    bars, cum, run, line = "", [], 0, ""
    for i, w in enumerate(weeks):
        x = x0 + i * bw
        if w:
            h = (yb - top - 10) * w / best
            bars += (f'<rect x="{x+bw*.2:.1f}" y="{yb-h:.1f}" width="{bw*.6:.1f}" height="{h:.1f}" rx="2" fill="{SEA}" '
                     f'stroke="{INK}" stroke-width="1" class="grow"{delay(.2 + i*.04)}/>')
        else:
            bars += f'<rect x="{x+bw*.2:.1f}" y="{yb-2}" width="{bw*.6:.1f}" height="2" rx="1" fill="{INK2}" fill-opacity=".3"/>'
        run += w
        cum.append((x + bw/2, run))
    if total:
        p = "M" + " L".join(f"{x:.1f},{yb - (yb-top-10)*v/total:.1f}" for x, v in cum)
        line = (f'<path d="{p}" pathLength="1" fill="none" stroke="{RED}" stroke-width="2.2" stroke-linejoin="round" class="draw"{delay(.5)}/>'
                f'<path d="{p}" pathLength="1" fill="none" stroke="#FFF6DC" stroke-width="2.6" class="glint" style="animation-delay:2.6s"/>'
                f'<g opacity="0">{ship(.62)}<animateMotion dur="12s" begin="2.8s" repeatCount="indefinite" path="{p}" '
                f'keyPoints="0;1;1" keyTimes="0;.8;1" calcMode="spline" keySplines=".45 0 .55 1;0 0 1 1"/>'
                f'<animate attributeName="opacity" dur="12s" begin="2.8s" repeatCount="indefinite" values="0;1;1;0;0" keyTimes="0;.05;.8;.88;1"/></g>')
    first = dt.date.fromisoformat(items[0][0]).strftime("%b %Y").upper()
    last = dt.date.fromisoformat(items[-1][0]).strftime("%b %Y").upper()
    stat = ""
    for i, (v, l) in enumerate([(f"{total:,}", "contributions"), (str(best), "in the busiest week"),
                                (str(active), "active days"), (str(repos), "public repositories")]):
        y = 100 + i * 38
        num, end = odometer(658, y, v, 23, "ink", f"v{i}", .4 + i*.12)
        stat += num + f'<g class="rise"{delay(.5+i*.12)}><text x="{end + 10:.0f}" y="{y}" class="s ink2" font-size="12.5" font-style="italic">{esc(l)}</text></g>'
    body = f"""
{tlabel(34, 48, "SEA MILES", 11, "red")}
{tlabel(W-34, 48, "UPDATED " + dt.date.today().strftime('%d %b %Y').upper(), 11, anchor="end")}
<line x1="{x0}" x2="{x1}" y1="{yb}" y2="{yb}" stroke="{INK2}" stroke-opacity=".5"/>
{bars}{line}
{tlabel(x0, yb+20, first, 10, bold=False)}
{tlabel(x1, yb+20, last, 10, anchor="end", bold=False)}
<rect x="{x0}" y="{H-36}" width="10" height="10" rx="2" fill="{SEA}" stroke="{INK}"/><text x="{x0+16}" y="{H-27}" class="s ink2" font-size="11.5" font-style="italic">commits per week</text>
<rect x="{x0+140}" y="{H-32}" width="16" height="2.5" fill="{RED}"/><text x="{x0+162}" y="{H-27}" class="s ink2" font-size="11.5" font-style="italic">running total</text>
<line x1="634" x2="634" y1="70" y2="{yb+6}" stroke="{INK2}" stroke-opacity=".35" stroke-dasharray="3 4"/>
{stat}
{sh}"""
    write("volume", theme, doc(W, H, t, body, f"GitHub activity: {total} contributions, {best} in the busiest week, "
                                             f"{active} active days, {repos} public repositories.", shc))


# ---------------------------------------------------------------- body text layout
# Georgia advance widths (2048/em) so paragraphs can be wrapped and phrases highlighted
# precisely inside an SVG. Other serif fallbacks are a little narrower, which only
# makes the highlighter look slightly more hand-drawn.
GEO_ADV = {' ': 494, '!': 678, '"': 843, '#': 1317, '$': 1249, '%': 1674, '&': 1455, "'": 441, '(': 768, ')': 768,
           '*': 967, '+': 1317, ',': 552, '-': 766, '.': 552, '/': 960, '0': 1257, '1': 880, '2': 1144, '3': 1130,
           '4': 1157, '5': 1082, '6': 1159, '7': 1029, '8': 1221, '9': 1159, ':': 640, ';': 640, '?': 980, '@': 1902,
           'A': 1374, 'B': 1339, 'C': 1315, 'D': 1534, 'E': 1338, 'F': 1227, 'G': 1485, 'H': 1669, 'I': 798, 'J': 1060,
           'K': 1422, 'L': 1236, 'M': 1899, 'N': 1571, 'O': 1524, 'P': 1249, 'Q': 1524, 'R': 1437, 'S': 1149, 'T': 1267,
           'U': 1549, 'V': 1365, 'W': 1998, 'X': 1455, 'Y': 1260, 'Z': 1232, 'a': 1032, 'b': 1147, 'c': 930, 'd': 1176,
           'e': 990, 'f': 666, 'g': 1043, 'h': 1192, 'i': 600, 'j': 598, 'k': 1097, 'l': 586, 'm': 1804, 'n': 1210,
           'o': 1104, 'p': 1170, 'q': 1146, 'r': 839, 's': 885, 't': 707, 'u': 1178, 'v': 1017, 'w': 1510, 'x': 1034,
           'y': 1008, 'z': 909, '’': 464, '—': 1755, '–': 1317, '·': 572, '₹': 1437}


def gw(text, size):
    return sum(GEO_ADV.get(c, 1100) for c in text) * size / 2048


def rich_lines(segments, size, maxw):
    """segments: [(text, highlighted)]. Returns lines of [(word, hl, x_offset)] wrapped to maxw."""
    words = [(w, hl) for txt, hl in segments for w in txt.split()]
    lines, cur, x, sp = [], [], 0.0, gw(" ", size)
    for w, hl in words:
        ww = gw(w, size)
        if cur and x + ww > maxw:
            lines.append(cur)
            cur, x = [], 0.0
        cur.append((w, hl, x))
        x += ww + sp
    return lines + ([cur] if cur else [])


def paragraph(segments, x, y, size, lead, maxw, d0, cls="ink"):
    """Wrapped serif paragraph; highlighted phrases get a straw marker swept in behind them."""
    marks, text, n = "", "", 0
    lines = rich_lines(segments, size, maxw)
    for li, line in enumerate(lines):
        ly = y + li * lead
        text += f'<text x="{x}" y="{ly:.1f}" class="s {cls}" font-size="{size}" xml:space="preserve">'
        text += esc(" ".join(w for w, _, _ in line)) + "</text>"
        run = None
        for w, hl, ox in line + [("", False, 0)]:
            if hl and run is None:
                run = [ox, ox + gw(w, size)]
            elif hl:
                run[1] = ox + gw(w, size)
            elif run is not None:
                marks += (f'<rect x="{x + run[0] - 3:.1f}" y="{ly - size*.78:.1f}" width="{run[1] - run[0] + 6:.1f}" '
                          f'height="{size*1.05:.1f}" rx="3" fill="{STRAW}" fill-opacity=".55" class="growx"'
                          f'{delay(d0 + n*.35)}/>')
                n += 1
                run = None
    return marks + text, y + len(lines) * lead


# ---------------------------------------------------------------- ambient extras
def sheen(W, H, d0=1.5, period=10):
    """A soft band of light that glides across the paper every few seconds."""
    k = f"sh{W}x{H}"
    css_ = (f".{k}{{animation:{k} {period}s cubic-bezier(.45,0,.55,1) infinite both;animation-delay:{d0}s}}"
            f"@keyframes {k}{{0%{{transform:translateX(-180px)}}22%,100%{{transform:translateX({W+60}px)}}}}")
    svg = (f'<defs><linearGradient id="shg" x1="0" x2="1"><stop offset="0" stop-color="#FFF8E4" stop-opacity="0"/>'
           f'<stop offset=".5" stop-color="#FFF8E4" stop-opacity=".42"/><stop offset="1" stop-color="#FFF8E4" stop-opacity="0"/>'
           f'</linearGradient><clipPath id="shc"><rect x="6" y="6" width="{W-12}" height="{H-12}"/></clipPath></defs>'
           f'<g clip-path="url(#shc)" pointer-events="none"><g class="{k}"><rect x="0" y="-20" width="110" height="{H+40}" '
           f'fill="url(#shg)" transform="skewX(-18)"/></g></g>')
    return svg, css_


def waves_strip(x0, x1, y, period=20, cls="wvs"):
    """A ribbon of little ink waves that drifts sideways forever."""
    n = int((x1 - x0) / period) + 3
    d = f"M{x0 - period},{y}" + "".join(f" q{period/4},-4 {period/2},0 q{period/4},4 {period/2},0" for _ in range(n))
    return (f'<clipPath id="wc{x0}"><rect x="{x0}" y="{y-8}" width="{x1-x0}" height="16"/></clipPath>'
            f'<g clip-path="url(#wc{x0})"><path class="{cls}" d="{d}" fill="none" stroke="{SEA}" stroke-width="1.6" '
            f'stroke-linecap="round" opacity=".75"/></g>')


AMBIENT_CSS = """
.wvs{animation:wvs 2.4s linear infinite}@keyframes wvs{to{transform:translateX(20px)}}
.lift{animation:lift 12s ease-in-out infinite both}@keyframes lift{0%,6%,100%{transform:none}3%{transform:translateY(-4px)}}
.ping{transform-box:fill-box;transform-origin:center;animation:ping 9s ease-in-out infinite both}
@keyframes ping{0%,8%,100%{transform:none}4%{transform:scale(1.45)}}
.march{animation:march 1.4s linear infinite}@keyframes march{to{stroke-dashoffset:-14}}
.nudge{animation:nudge 2.6s ease-in-out infinite}@keyframes nudge{0%,70%,100%{transform:none}80%{transform:translateX(4px)}}
.sway{transform-box:fill-box;transform-origin:50% 0;animation:swy 7s ease-in-out infinite}
@keyframes swy{0%,100%{transform:rotate(-.7deg)}50%{transform:rotate(.7deg)}}
"""


# ---------------------------------------------------------------- section banners
def mascot(kind):
    """Small looping characters that live on the right side of each section banner (x 560..866, y 18..62)."""
    if kind == "ship":
        art = f'<g class="m-sail"><g transform="translate(0,50)">{ship(.8)}</g></g>'
        c = (".m-sail{animation:sail 16s cubic-bezier(.45,0,.55,1) infinite}"
             "@keyframes sail{0%{transform:translateX(590px);opacity:0}6%{opacity:1}88%{transform:translateX(840px);opacity:1}"
             "96%,100%{transform:translateX(850px);opacity:0}}")
        return art + waves_strip(560, 866, 56), c
    if kind == "drone":
        rotor = lambda x: (f'<g transform="translate({x},-9)"><ellipse class="rot" cx="0" cy="0" rx="9" ry="1.6" fill="{INK}" '
                           f'opacity=".75"/></g>')
        art = (f'<g class="m-fly"><g class="m-hov">'
               f'<line x1="-14" y1="-6" x2="14" y2="-6" stroke="{INK}" stroke-width="2"/>'
               f'<line x1="-12" y1="-9" x2="-12" y2="-6" stroke="{INK}" stroke-width="1.6"/>'
               f'<line x1="12" y1="-9" x2="12" y2="-6" stroke="{INK}" stroke-width="1.6"/>{rotor(-12)}{rotor(12)}'
               f'<rect x="-7" y="-7" width="14" height="7" rx="3" fill="{RED}" stroke="{INK}" stroke-width="1.2"/>'
               f'<line x1="0" y1="0" x2="0" y2="6" stroke="{INK}" stroke-width="1"/>'
               f'<rect x="-6" y="6" width="12" height="9" rx="1" fill="{STRAW}" stroke="{INK}" stroke-width="1.1"/>'
               f'<line x1="-6" y1="10.5" x2="6" y2="10.5" stroke="{INK}" stroke-width=".7"/></g></g>')
        c = (".m-fly{animation:fly 14s cubic-bezier(.45,0,.55,1) infinite}"
             "@keyframes fly{0%{transform:translate(580px,44px);opacity:0}6%{opacity:1}"
             "30%{transform:translate(680px,30px)}55%{transform:translate(760px,40px)}85%{transform:translate(845px,28px);opacity:1}"
             "94%,100%{transform:translate(860px,22px);opacity:0}}"
             ".m-hov{animation:hov 1.2s ease-in-out infinite}@keyframes hov{50%{transform:translateY(-2px) rotate(2deg)}}"
             ".rot{transform-box:fill-box;transform-origin:center;animation:rot .18s linear infinite}"
             "@keyframes rot{50%{transform:scaleX(.25)}}")
        return art, c
    if kind == "compass":
        star = (f'<path d="M0,-17 L3,0 L0,17 L-3,0 Z" fill="{INK}"/><path d="M0,-17 L3,0 L-3,0 Z" fill="{RED}"/>'
                f'<path d="M-12,0 L0,2 L12,0 L0,-2 Z" fill="{INK2}"/>')
        art = (f'<g transform="translate(830,40)"><circle r="21" fill="none" stroke="{INK2}"/>'
               f'<circle r="24" fill="none" stroke="{INK2}" stroke-width=".6" stroke-dasharray="1 3"/>'
               f'<g class="m-ndl">{star}</g><circle r="2" fill="{RED}"/></g>'
               + "".join(f'<g class="m-spark" style="animation-delay:{i*1.1:.1f}s"><path d="M{x},{y-5} L{x+1.4},{y-1.4} L{x+5},{y} '
                         f'L{x+1.4},{y+1.4} L{x},{y+5} L{x-1.4},{y+1.4} L{x-5},{y} L{x-1.4},{y-1.4} Z" fill="{STRAW}" '
                         f'stroke="{INK}" stroke-width=".7"/></g>' for i, (x, y) in enumerate([(780, 28), (796, 54), (764, 46)])))
        c = (".m-ndl{animation:ndl 5s cubic-bezier(.45,0,.55,1) infinite}"
             "@keyframes ndl{0%,100%{transform:rotate(-14deg)}30%{transform:rotate(200deg)}55%{transform:rotate(160deg)}75%{transform:rotate(355deg)}}"
             ".m-spark{transform-box:fill-box;transform-origin:center;animation:spk 3.3s ease-in-out infinite both}"
             "@keyframes spk{0%,100%{transform:scale(0) rotate(0);opacity:0}20%{transform:scale(1) rotate(45deg);opacity:1}45%{transform:scale(0) rotate(90deg);opacity:0}}")
        return art, c
    if kind == "whale":
        tail = (f'<path d="M-4,0 C-4,-12 -8,-22 -16,-28 C-8,-26 -3,-22 0,-16 C3,-22 8,-26 16,-28 C8,-22 4,-12 4,0 Z" '
                f'fill="{SEA}" stroke="{INK}" stroke-width="1.2" stroke-linejoin="round"/>')
        art = (f'<clipPath id="whc"><rect x="560" y="0" width="310" height="57"/></clipPath>'
               f'<g clip-path="url(#whc)"><g class="m-whale"><g transform="translate(0,57)">{tail}</g></g></g>'
               + waves_strip(560, 866, 56))
        c = (".m-whale{animation:whl 10s cubic-bezier(.45,0,.55,1) infinite}"
             "@keyframes whl{0%,100%{transform:translate(800px,32px)}12%,30%{transform:translate(800px,0)}42%,58%{transform:translate(680px,32px)}"
             "70%,88%{transform:translate(680px,0)}}")
        return art, c
    if kind == "gull":
        bird = lambda s: (f'<g transform="scale({s})"><path class="m-flap" d="M-14,0 Q-7,-8 0,0 Q7,-8 14,0" fill="none" '
                          f'stroke="{INK}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></g>')
        art = (f'<g class="m-g1">{bird(1)}</g><g class="m-g2">{bird(.7)}</g>')
        c = (".m-g1{animation:g1 13s ease-in-out infinite}.m-g2{animation:g2 13s ease-in-out infinite}"
             "@keyframes g1{0%{transform:translate(590px,44px);opacity:0}8%{opacity:1}50%{transform:translate(720px,26px)}"
             "90%{transform:translate(850px,38px);opacity:1}100%{transform:translate(870px,34px);opacity:0}}"
             "@keyframes g2{0%{transform:translate(570px,30px);opacity:0}12%{opacity:1}55%{transform:translate(700px,44px)}"
             "92%{transform:translate(830px,24px);opacity:1}100%{transform:translate(850px,22px);opacity:0}}"
             ".m-flap{transform-box:fill-box;transform-origin:center;animation:flp .7s ease-in-out infinite}"
             "@keyframes flp{50%{transform:scaleY(-.5)}}")
        return art, c
    if kind == "bottle":
        art = (f'<g transform="translate(800,50)"><g class="m-bob">'
               f'<path d="M-20,-6 Q-22,-14 -14,-15 L8,-15 Q12,-15 14,-12 L22,-11 L22,-5 L14,-4 Q12,-1 8,-1 L-14,-1 Q-22,-2 -20,-6 Z" '
               f'fill="#CFE3D8" fill-opacity=".85" stroke="{INK}" stroke-width="1.3" stroke-linejoin="round"/>'
               f'<rect x="22" y="-10.5" width="5" height="5" rx="1" fill="{WOOD}" stroke="{INK}" stroke-width=".9"/>'
               f'<rect x="-11" y="-12" width="16" height="8" rx="2" fill="#FBF3DF" stroke="{INK2}" stroke-width=".8"/>'
               f'<line x1="-8" y1="-8" x2="2" y2="-8" stroke="{RED}" stroke-width="1"/></g></g>'
               + waves_strip(560, 866, 54))
        c = (".m-bob{animation:mbob 3.2s ease-in-out infinite}"
             "@keyframes mbob{0%,100%{transform:translateY(0) rotate(-6deg)}50%{transform:translateY(-4px) rotate(5deg)}}")
        return art, c
    return "", ""


BANNERS = [
    ("hello", "01", "Who's on the poster", "the short version", "gull"),
    ("maps", "02", "Treasure maps", "things I've built, newest first", "ship"),
    ("log", "03", "Voyage log", "where I've worked so far", "drone"),
    ("arsenal", "04", "Arsenal", "tools I reach for", "compass"),
    ("miles", "05", "Sea miles", "how much I've been shipping lately", "whale"),
    ("crew", "06", "Crew notes", "the other things I do", "gull"),
    ("bottle", "07", "Message in a bottle", "say hi, I'd like that", "bottle"),
]


def banner(t, theme, key, num, title, sub, kind):
    W, H = 900, 76
    tw = text_width(title, 25, .4)
    art, c = mascot(kind)
    sh, shc = sheen(W, H, 2.2, 12)
    body = f"""
{tlabel(30, 33, "CH. " + num, 10, "red")}
<line x1="30" x2="72" y1="40" y2="40" stroke="{RED}" stroke-width="1.6" pathLength="1" class="draw" style="animation-duration:.6s"/>
{letters(title, 86, 47, 25, "ink", "stampin", .1, .035, ls=.4, anchor="start")}
<g class="rise"{delay(.5)}><text x="{86 + tw + 14:.0f}" y="46" class="s ink2" font-size="13" font-style="italic">{esc(sub)}</text></g>
{art}
{sh}"""
    write(f"h-{key}", theme, doc(W, H, t, body, f"{title}: {sub}", c + shc + AMBIENT_CSS))


# ---------------------------------------------------------------- intro letter
INTRO = [
    [("Hey, I'm Eshwar. I'm in my", False), ("final year at IIT Hyderabad,", True),
     ("studying biotech and bioinformatics, which turned out to be a roundabout way into data and product work.", False)],
    [("In 2025 I interned at", False), ("QuickVerse,", True), ("a drone-delivery startup, and spent a lot of that time going", False),
     ("college to college", True), ("across Hyderabad and talking to local vendors.", False)],
    [("Since then I've been building small things on my own. The newest reads a bacterium's genome and guesses which "
      "antibiotics will still work, which is", False), ("the first time my degree and ML properly met.", True),
     ("Before that, a tool that checks WhatsApp forwards against published fact-checks (my family group was the first test), "
      "and a stock predictor that taught me", False), ("how hard it is to beat a simple baseline.", True)],
    [("I graduate in 2027 and I'm", False), ("open to roles where I'd learn fast.", True),
     ("Product, analytics, data, or something in between.", False)],
]


def letter(t, theme):
    W = 900
    y, body, d = 114, "", 1.2
    for i, para in enumerate(INTRO):
        segs = para if i else [(s.replace("Hey, I'm Eshwar. ", ""), h) for s, h in para]
        p, y2 = paragraph(segs, 34, y, 15, 23, 590, d)
        body += f'<g class="rise"{delay(.35 + i*.15)}>{p}</g>'
        d += .5
        y = y2 + 12
    H = int(y + 18)
    sx, sy = 772, 118
    seal = f"""
<g transform="translate({sx},{sy})"><g class="sealin"><g class="sway2">
<path d="{' '.join(('M' if k == 0 else 'L') + f'{math.cos(k*math.pi/12)*(52 + (3 if k % 2 else 0)):.1f},{math.sin(k*math.pi/12)*(52 + (3 if k % 2 else 0)):.1f}' for k in range(24))} Z" fill="{RED}" stroke="#8E1A1F" stroke-width="1.5"/>
<circle r="40" fill="none" stroke="#FBE3C8" stroke-opacity=".7" stroke-width="1.2"/>
<circle r="36" fill="none" stroke="#FBE3C8" stroke-opacity=".5" stroke-width=".6" stroke-dasharray="2 3"/>
<text y="12" text-anchor="middle" class="d" font-size="34" fill="#FBE3C8">EA</text>
<path d="M-26,-30 A40,40 0 0 1 10,-39" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="3" stroke-linecap="round"/>
</g></g></g>
<g class="rise"{delay(1.0)}><text x="{sx}" y="{sy+86}" text-anchor="middle" class="s ink2" font-size="12.5" font-style="italic">signed, sealed, still learning</text></g>
{tlabel(sx, sy+112, "CLASS OF 2027", 10, "red", anchor="middle")}
{tlabel(sx, sy+128, "OPEN TO ROLES", 10, anchor="middle")}"""
    c = """
.sealin{transform-box:fill-box;transform-origin:center;animation:sealin .8s cubic-bezier(.2,1.4,.4,1) .6s both}
@keyframes sealin{0%{opacity:0;transform:scale(2.2) rotate(-25deg)}55%{opacity:1}}
.sway2{transform-box:fill-box;transform-origin:center;animation:sway2 9s ease-in-out infinite}
@keyframes sway2{0%,100%{transform:rotate(-4deg)}50%{transform:rotate(4deg)}}"""
    sh, shc = sheen(W, H, 3, 11)
    head = f"""
{tlabel(34, 44, "LETTER Nº 00", 10.5, "red")}
{tlabel(140, 44, "· TO WHOEVER IS READING", 10.5)}
{letters("Hey, I'm Eshwar.", 34, 80, 28, "ink", "lup", .1, .04, ls=.3, anchor="start")}
<line x1="640" x2="640" y1="70" y2="{H-30}" stroke="{INK2}" stroke-opacity=".35" stroke-dasharray="3 4"/>"""
    alt = " ".join(" ".join(s for s, _ in p) for p in INTRO)
    write("intro", theme, doc(W, H, t, head + body + seal + sh, alt, c + shc + AMBIENT_CSS))


# ---------------------------------------------------------------- crew notes
def icon(kind, x, y):
    s = f'fill="none" stroke="{INK}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "chart":
        return (f'<g transform="translate({x},{y})"><path d="M0,30 L0,0 M0,30 L34,30" {s}/>'
                f'<path d="M4,24 L12,16 L18,20 L30,6" stroke="{RED}" stroke-width="2.2" fill="none" stroke-linecap="round" '
                f'stroke-linejoin="round" pathLength="1" class="draw loopdraw"/><path d="M24,6 L30,6 L30,12" {s}/></g>')
    if kind == "dna":
        return (f'<g transform="translate({x},{y+6}) scale(.55)"><g class="helix">'
                f'<path d="M0,16 C10,0 22,0 32,16 C42,32 54,32 64,16" fill="none" stroke="{SEA}" stroke-width="3.2"/>'
                f'<path d="M0,16 C10,32 22,32 32,16 C42,0 54,0 64,16" fill="none" stroke="{RED}" stroke-width="3.2"/>'
                + "".join(f'<line x1="{lx}" x2="{lx}" y1="{6 if lx % 32 else 14}" y2="{26 if lx % 32 else 18}" stroke="{INK}" stroke-width="2"/>'
                          for lx in (8, 16, 24, 40, 48, 56)) + '</g></g>')
    if kind == "lantern":
        return (f'<g transform="translate({x+17},{y})"><line x1="0" y1="-2" x2="0" y2="4" {s}/><g class="swing">'
                f'<rect x="-7" y="4" width="14" height="3" rx="1" fill="{INK}"/>'
                f'<ellipse cx="0" cy="17" rx="13" ry="11" fill="{RED}" stroke="{INK}" stroke-width="1.6"/>'
                f'<path d="M-6,8 Q-9,17 -6,26 M6,8 Q9,17 6,26 M0,6 L0,28" stroke="#8E1A1F" stroke-width="1" fill="none"/>'
                f'<ellipse class="glow" cx="0" cy="17" rx="5" ry="6" fill="{STRAW}" opacity=".55"/>'
                f'<rect x="-7" y="27" width="14" height="3" rx="1" fill="{INK}"/>'
                f'<path d="M-3,30 L-4,36 M0,30 L0,37 M3,30 L4,36" stroke="{STRAW}" stroke-width="1.4"/></g></g>')
    if kind == "clap":
        return (f'<g transform="translate({x},{y+6})"><rect x="0" y="8" width="34" height="22" rx="2" fill="{INK}"/>'
                f'<text x="17" y="24" text-anchor="middle" class="ty" font-size="8" font-weight="700" fill="#FBF3DF">TAKE 2</text>'
                f'<g class="clapper"><rect x="0" y="0" width="34" height="7" rx="1.5" fill="#FBF3DF" stroke="{INK}" stroke-width="1.4"/>'
                + "".join(f'<path d="M{6+k*8},0 L{2+k*8},7" stroke="{INK}" stroke-width="2.4"/>' for k in range(4)) + '</g></g>')
    return ""


CREW = [
    ("chart", "Trading", "Ranked 349th of 10,000 in the NinjaTrader Arena qualifier and made the Grand Finale. Also passed prop-firm funding evaluations."),
    ("dna", "Biotech by degree", "Bioinformatics was good practice for messy, noisy data. The antibiotic resistance project is where it finally paid off."),
    ("lantern", "Otaku Club", "Ran 5 events for 150+ people, and did weekly promo for the Cultural Council."),
    ("clap", "Video", "I edit in Premiere Pro and CapCut, mostly for fun. Also got a Distinction in the Trinity English exam."),
]


def crew(t, theme):
    W, H = 900, 268
    notes = ""
    for i, (ic, title, txt) in enumerate(CREW):
        x, y = 34 + (i % 2) * 424, 26 + (i // 2) * 118
        w, h = 408, 104
        rot = (-.8, .7, .6, -.7)[i]
        p, _ = paragraph([(txt, False)], x + 70, y + 54, 12.5, 17, w - 92, 0, cls="ink2")
        notes += (f'<g class="rise"{delay(.15 + i*.12)}><g transform="rotate({rot} {x + w/2} {y})"><g class="sway" style="animation-delay:-{i*1.7:.1f}s">'
                  f'<path d="{torn(x, y, w, h, 70+i, j=1.4, step=12)}" fill="{t["panel"]}" stroke="{INK2}" stroke-opacity=".4"/>'
                  f'<path d="{torn(x, y, w, h, 70+i, j=1.4, step=12)}" fill="url(#grain)"/>'
                  f'<circle cx="{x + w/2}" cy="{y + 6}" r="5" fill="{RED}" stroke="{INK}" stroke-width="1"/>'
                  f'<circle cx="{x + w/2 - 1.5}" cy="{y + 4.5}" r="1.5" fill="#fff" opacity=".6"/>'
                  f'{icon(ic, x + 20, y + 30)}'
                  f'<text x="{x + 70}" y="{y + 34}" class="d ink" font-size="16">{esc(title)}</text>{p}</g></g></g>')
    c = """
.loopdraw{animation:ldraw 6s cubic-bezier(.4,0,.2,1) infinite both}
@keyframes ldraw{0%{stroke-dashoffset:1}30%,85%{stroke-dashoffset:0}100%{stroke-dashoffset:-1}}
.helix{transform-box:fill-box;transform-origin:center;animation:hlx 3s ease-in-out infinite}
@keyframes hlx{0%,100%{transform:scaleY(1)}50%{transform:scaleY(-1)}}
.swing{transform-box:fill-box;transform-origin:50% 0;animation:swg 3.6s ease-in-out infinite}
@keyframes swg{0%,100%{transform:rotate(-8deg)}50%{transform:rotate(8deg)}}
.glow{animation:glw 2.4s ease-in-out infinite}@keyframes glw{50%{opacity:.95}}
.clapper{transform-box:fill-box;transform-origin:0 100%;animation:clp 4s cubic-bezier(.5,0,.2,1) infinite}
@keyframes clp{0%,60%,100%{transform:rotate(0)}70%{transform:rotate(-24deg)}76%{transform:rotate(0)}}"""
    sh, shc = sheen(W, H, 4, 13)
    write("crew", theme, doc(W, H, t, notes + sh, "Crew notes. " + " ".join(f"{a}: {b}" for _, a, b in CREW),
                             c + shc + AMBIENT_CSS))


# ---------------------------------------------------------------- buttons
def button(t, theme, name, verb, text):
    W, H = 280, 58
    body = f"""{tlabel(22, 34, verb, 10, "red")}
<text x="{22 + len(verb)*9 + 12}" y="35" class="d ink" font-size="14.5">{esc(text)}</text>
<g class="nudge"><text x="{W-22}" y="35" text-anchor="end" class="d red" font-size="16">→</text></g>"""
    c = ".nudge{animation:nudge 2.6s ease-in-out infinite}@keyframes nudge{0%,70%,100%{transform:none}80%{transform:translateX(4px)}}"
    write(f"btn-{name}", theme, doc(W, H, t, body, text, c))


def main():
    days = fetch_contributions()
    repos = fetch_repo_count()
    for theme, t in THEMES.items():
        hero(t, theme)
        letter(t, theme)
        crew(t, theme)
        for b in BANNERS:
            banner(t, theme, *b)
        amr(t, theme)
        flagship(t, theme)
        for p in PROJECTS:
            project_card(p, t, theme, PROJECTS.index(p))
        earnings(t, theme)
        sectors(t, theme)
        if days:
            volume(t, theme, days, repos)
        button(t, theme, "linkedin", "SAY HI", "LinkedIn")
        button(t, theme, "email", "WRITE", "Email me")
        button(t, theme, "repos", "BROWSE", "All repositories")
    print("built", len(list(OUT.glob("*.svg"))), "svgs")


if __name__ == "__main__":
    main()
