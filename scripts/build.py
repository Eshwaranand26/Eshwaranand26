#!/usr/bin/env python3
"""Builds every SVG card in assets/ for the $ESHW profile README.

Stdlib only:  python scripts/build.py
.github/workflows/build.yml re-runs it daily so the activity chart stays current.

Design notes
- Warm "stock page in the morning paper" neutrals, ONE accent (deep teal).
  Colour only carries meaning: the accent marks the price line, the figures that
  matter and links. Everything else is ink and paper.
- Motion: one 2.4 s draw of the price line with a dot riding it; milestones and
  candles appear exactly as the dot passes them. Ambient loops are slow and few.
"""
import datetime as dt
import html
import json
import random
import re
import urllib.request
from pathlib import Path

USER = "Eshwaranand26"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(exist_ok=True)

SANS = "'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
EASE = (0.4, 0.0, 0.2, 1.0)          # the one easing curve used everywhere
DRAW = 2.4                           # seconds for the hero line

THEMES = {
    # paper, a shade deeper for panels, hairlines, ink, pencil, teal ink, a rare red for "false"
    "light": dict(bg="#FBF8F3", panel="#F3EEE6", line="#E3DCD0", grid="#ECE6DC", text="#1C1917",
                  muted="#78716C", accent="#0F766E", neg="#BE123C", ink2="#A8A29E"),
    "dark": dict(bg="#141312", panel="#1C1A18", line="#2E2A26", grid="#232019", text="#EDE8E1",
                 muted="#A29A90", accent="#5FB8AC", neg="#F0788C", ink2="#57514A"),
}


def esc(s):
    return html.escape(str(s), quote=True)


def bez(p1, p2, s):
    return 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3


def ease_time(progress):
    """Time fraction at which the eased animation reaches `progress` (0..1)."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if bez(EASE[1], EASE[3], mid) < progress:
            lo = mid
        else:
            hi = mid
    return bez(EASE[0], EASE[2], lo)


def base_css(t):
    return f"""
  text{{font-variant-numeric:tabular-nums}}
  .sans{{font-family:{SANS}}} .mono{{font-family:{MONO}}}
  .t{{fill:{t['text']}}} .m{{fill:{t['muted']}}} .a{{fill:{t['accent']}}}
  .fade{{animation:fade .7s ease-out both}}
  .rise{{animation:rise .9s cubic-bezier(.2,.8,.2,1) both}}
  .slide{{animation:slide 1s cubic-bezier(.2,.8,.2,1) both}}
  .grow{{transform-box:fill-box;transform-origin:bottom;animation:grow .9s cubic-bezier(.2,.8,.2,1) both}}
  .growx{{transform-box:fill-box;transform-origin:left;animation:growx 1.1s cubic-bezier(.4,0,.2,1) both}}
  .draw{{stroke-dasharray:1;stroke-dashoffset:0;animation:draw {DRAW}s cubic-bezier(.4,0,.2,1) both}}
  .pulse{{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-out infinite}}
  .breathe{{animation:breathe 5s ease-in-out infinite}}
  @keyframes fade{{from{{opacity:0}}}}
  @keyframes rise{{from{{opacity:0;transform:translateY(10px)}}}}
  @keyframes slide{{from{{transform:translateY(105%)}}}}
  @keyframes grow{{from{{transform:scaleY(0)}}}}
  @keyframes growx{{from{{transform:scaleX(0)}}}}
  @keyframes draw{{from{{stroke-dashoffset:1}}}}
  @keyframes pulse{{0%{{transform:scale(1);opacity:.55}}70%,100%{{transform:scale(3.2);opacity:0}}}}
  @keyframes breathe{{50%{{opacity:.55}}}}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""


def svg(w, h, t, body, title, extra_css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>'
            f'<style>{base_css(t)}{extra_css}</style>'
            f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="12" fill="{t["bg"]}" stroke="{t["line"]}"/>'
            f'{body}</svg>')


def write(name, theme, content):
    (OUT / f"{name}-{theme}.svg").write_text(content, encoding="utf-8")


def delay(s):
    return f' style="animation-delay:{s:.2f}s"'


def label(x, y, text, t, size=11, anchor="start", cls="m", extra=""):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="mono {cls}" font-size="{size}" '
            f'letter-spacing="1.2" {extra}>{esc(text)}</text>')


def walk(n, seed=26):
    rnd = random.Random(seed)
    v, pts = 0.0, []
    for i in range(n):
        drift = 0.55 if i < n * 0.35 else 1.0 if i < n * 0.7 else 1.5
        v += drift + rnd.uniform(-2.2, 2.0)
        pts.append(v)
    return pts


def polyline_fracs(pts):
    seg = [((pts[i][0] - pts[i-1][0]) ** 2 + (pts[i][1] - pts[i-1][1]) ** 2) ** .5 for i in range(1, len(pts))]
    tot, run, out = sum(seg), 0.0, [0.0]
    for s in seg:
        run += s
        out.append(run / tot)
    return out


def rider(path_id, dur, t, begin=0.0, r=4.5):
    """A dot that rides a path with the same easing as the CSS line draw."""
    motion = (f'<animateMotion dur="{dur}s" begin="{begin}s" fill="freeze" calcMode="spline" keyTimes="0;1" '
              f'keyPoints="0;1" keySplines="{" ".join(map(str, EASE))}"><mpath xlink:href="#{path_id}"/></animateMotion>')
    hide = f'<set attributeName="opacity" to="1" begin="{begin}s" fill="freeze"/>' if begin else ""
    op = ' opacity="0"' if begin else ""
    return (f'<g{op}>{hide}<circle r="{r*2.4}" fill="{t["accent"]}" opacity=".18">{motion}</circle>'
            f'<circle r="{r}" fill="{t["bg"]}" stroke="{t["accent"]}" stroke-width="2.2">{motion}</circle></g>')


# ---------------------------------------------------------------- hero
def hero(t, theme):
    W, H = 900, 372
    x0, x1, y0, y1 = 480, 868, 84, 292
    vals = walk(60)
    lo, hi = min(vals), max(vals)
    pts = [(x0 + (x1 - x0) * i / (len(vals) - 1), y1 - 16 - (y1 - y0 - 44) * (v - lo) / (hi - lo))
           for i, v in enumerate(vals)]
    fr = polyline_fracs(pts)
    at = lambda i: DRAW * ease_time(fr[i])          # when the rider reaches point i
    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = path + f" L{x1},{y1} L{x0},{y1} Z"

    grid = "".join(f'<line x1="{x0}" x2="{x1}" y1="{y}" y2="{y}" stroke="{t["grid"]}"/>'
                   for y in range(y0 + 4, y1 + 1, 52))
    rnd = random.Random(7)
    candles = []
    for i in range(2, len(pts) - 1, 3):
        x, y = pts[i]
        h = rnd.uniform(10, 24)
        up = pts[i][1] <= pts[i - 2][1]
        fill = t["accent"] if up else t["ink2"]
        candles.append(f'<g class="grow"{delay(at(i))} opacity="{".30" if up else ".55"}">'
                       f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y-h*.9:.1f}" y2="{y+h*.9:.1f}" stroke="{fill}"/>'
                       f'<rect x="{x-2.5:.1f}" y="{y-h/2:.1f}" width="5" height="{h:.1f}" rx="1" fill="{fill}"/></g>')

    milestones = [(4, "2023", "Joined IIT Hyderabad", "below"), (24, "2025", "Interned at QuickVerse", "above"),
                  (40, "2026", "Building side projects", "above")]
    ms = []
    for idx, yr, text, side in milestones:
        x, y = pts[idx]
        anchor = "start" if idx < 10 else "middle"
        if side == "above":
            stem, ty1, ty2 = (y - 9, y - 30), y - 48, y - 35
        else:
            stem, ty1, ty2 = (y + 9, y + 26), y + 40, y + 53
        ms.append(f'<g class="rise"{delay(at(idx))}>'
                  f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{stem[0]:.1f}" y2="{stem[1]:.1f}" stroke="{t["ink2"]}" stroke-dasharray="2 3"/>'
                  f'<text x="{x:.1f}" y="{ty1:.1f}" text-anchor="{anchor}" class="mono t" font-size="11" font-weight="700">{yr}</text>'
                  f'<text x="{x:.1f}" y="{ty2:.1f}" text-anchor="{anchor}" class="sans m" font-size="11">{esc(text)}</text>'
                  f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{t["bg"]}" stroke="{t["text"]}" stroke-width="1.5"/></g>')
    ex, ey = pts[-1]

    tape_items = [("CAMPUSES", "20+"), ("USERS", "10,000+"), ("ENGAGEMENT", "3x"), ("FULFILMENT SPEED", "+50%"),
                  ("FACT-CHECKS INDEXED", "17K"), ("NINJATRADER ARENA", "TOP 3.5%"),
                  ("JOB POSTINGS ANALYSED", "788K"), ("VENDOR PARTNERS", "10+"), ("EV MARKET SIZED", "$48B")]
    spans = "".join(f'<tspan class="m">{esc(k)} </tspan><tspan class="a" font-weight="700">{esc(v)}</tspan>'
                    f'<tspan class="m">     /     </tspan>' for k, v in tape_items)
    plain = "".join(f"{k} {v}     /     " for k, v in tape_items)
    L = round(len(plain) * 7.4)
    ty = H - 42
    tape = (f'<clipPath id="tc"><rect x="1" y="{ty}" width="{W-2}" height="41"/></clipPath>'
            f'<g clip-path="url(#tc)"><rect x="1" y="{ty}" width="{W-2}" height="41" fill="{t["panel"]}"/>'
            f'<line x1="1" x2="{W-1}" y1="{ty}" y2="{ty}" stroke="{t["line"]}"/>'
            f'<g class="tape">'
            f'<text x="0" y="{H-16}" class="mono" font-size="12" textLength="{L}" lengthAdjust="spacing">{spans}</text>'
            f'<text x="{L}" y="{H-16}" class="mono" font-size="12" textLength="{L}" lengthAdjust="spacing">{spans}</text>'
            f'</g></g>'
            f'<linearGradient id="fl"><stop offset="0" stop-color="{t["panel"]}"/><stop offset="1" stop-color="{t["panel"]}" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="fr"><stop offset="0" stop-color="{t["panel"]}" stop-opacity="0"/><stop offset="1" stop-color="{t["panel"]}"/></linearGradient>'
            f'<rect x="1" y="{ty+1}" width="60" height="38" fill="url(#fl)"/><rect x="{W-61}" y="{ty+1}" width="60" height="38" fill="url(#fr)"/>')
    tape_css = f".tape{{animation:tape {L/34:.0f}s linear infinite}} @keyframes tape{{to{{transform:translateX(-{L}px)}}}}"

    def reveal(i, y_clip, h_clip, inner, d):
        return (f'<clipPath id="rv{i}"><rect x="0" y="{y_clip}" width="{x0-20}" height="{h_clip}"/></clipPath>'
                f'<g clip-path="url(#rv{i})"><g class="slide"{delay(d)}>{inner}</g></g>')

    body = f"""
<defs><linearGradient id="ar" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="{t['accent']}" stop-opacity=".20"/><stop offset="1" stop-color="{t['accent']}" stop-opacity="0"/></linearGradient>
<clipPath id="wipe"><rect x="{x0}" y="{y0-60}" width="0" height="{y1-y0+70}">
<animate attributeName="width" from="0" to="{x1-x0+12}" dur="{DRAW}s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="{' '.join(map(str, EASE))}"/></rect></clipPath>
<path id="price" d="{path}"/></defs>

<line x1="1" x2="{W-1}" y1="44" y2="44" stroke="{t['line']}"/>
<circle cx="30" cy="22.5" r="3.5" fill="{t['accent']}"/><circle cx="30" cy="22.5" r="3.5" fill="{t['accent']}" class="pulse"/>
{label(42, 27, "ESHW", t, 11.5, cls="t", extra='font-weight="700"')}
{label(86, 27, "·  IIT HYDERABAD  ·  B.TECH, CLASS OF 2027", t, 11.5)}
{label(W-24, 27, "LISTING JUNE 2027", t, 11.5, anchor="end")}

{reveal(0, 76, 26, label(32, 96, "$ESHW", t, 12.5, cls="a", extra='font-weight="700"'), .05)}
{reveal(1, 102, 56, '<text x="29" y="146" class="sans t" font-size="46" font-weight="700" letter-spacing="-1.6">Eshwar Anand</text>', .15)}
{reveal(2, 164, 64, '<text x="32" y="186" class="sans t" font-size="15">B.Tech, Biotechnology &amp; Bioinformatics</text>'
                    '<text x="32" y="207" class="sans m" font-size="15">IIT Hyderabad · learning by building small things</text>', .3)}
<g class="rise"{delay(.55)}>
<line x1="32" x2="{x0-40}" y1="236" y2="236" stroke="{t['line']}"/>
{label(32, 262, "OUTLOOK", t, 10.5)}
<text x="32" y="284" class="sans t" font-size="15" font-weight="600">Early stage, still growing</text>
{label(250, 262, "OPEN TO", t, 10.5)}
<text x="250" y="284" class="sans t" font-size="15" font-weight="600">2027 new-grad roles</text></g>

{grid}
<g clip-path="url(#wipe)"><path d="{area}" fill="url(#ar)" class="breathe" style="animation-delay:{DRAW}s"/></g>
{''.join(candles)}
<path d="{path}" pathLength="1" fill="none" stroke="{t['accent']}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round" class="draw"/>
{''.join(ms)}
<g class="rise"{delay(DRAW-.1)}>
<line x1="{ex:.1f}" x2="{ex:.1f}" y1="{ey+9:.1f}" y2="{ey+26:.1f}" stroke="{t['accent']}" stroke-dasharray="2 3"/>
<text x="{ex+4:.1f}" y="{ey+40:.1f}" text-anchor="end" class="mono a" font-size="11" font-weight="700">2027</text>
<text x="{ex+4:.1f}" y="{ey+53:.1f}" text-anchor="end" class="sans a" font-size="11">Graduating</text></g>
<g class="fade"{delay(DRAW)}><circle cx="{ex:.1f}" cy="{ey:.1f}" r="4.5" fill="{t['accent']}" class="pulse" style="animation-delay:{DRAW}s"/></g>
{rider("price", DRAW, t)}
{tape}"""
    write("hero", theme, svg(W, H, t, body,
                             "$ESHW, Eshwar Anand. B.Tech in Biotechnology and Bioinformatics at IIT Hyderabad, class of 2027. "
                             "A stock chart climbs from joining IIT Hyderabad in 2023, through an internship at QuickVerse in 2025, "
                             "to graduating in 2027. Outlook: early stage, still growing. Open to 2027 new-grad roles.",
                             tape_css))


# ---------------------------------------------------------------- project cards
PROJECTS = [
    dict(slug="stok", sym="$STOK", sector="ML · MARKETS", title="SmartStock",
         desc=["Can you predict tomorrow's move for L&T stock?", "Six models, each checked against a naive baseline."],
         stats=[("24 yrs", "of daily data"), ("6", "models compared"), ("63.2%", "vs 58.8% baseline")], seed=3),
    dict(slug="skil", sym="$SKIL", sector="SQL · ANALYTICS", title="Job Market Skills",
         desc=["Which data skills are most wanted and best", "paid? Looked for answers in real postings."],
         stats=[("788K", "job postings"), ("24", "skills compared"), ("8 / 8", "top roles need SQL")], seed=11),
    dict(slug="evgo", sym="$EVGO", sector="STRATEGY · GTM", title="EV Go-To-Market",
         desc=["How might a ₹11 lakh city EV find buyers in", "India? Market sizing, segments, a beta plan."],
         stats=[("~$48B", "market sized"), ("5", "segments ranked"), ("75", "user beta designed")], seed=5),
    dict(slug="mind", sym="$MIND", sector="ML · WELLBEING", title="Mental Health Predictor",
         desc=["Estimates student wellbeing from sleep, study", "and screen habits, served as a small web API."],
         stats=[("5,000", "survey records"), ("R² 0.88", "vs 0.75 baseline"), ("API", "+ web frontend")], seed=9),
]


def spark(x, y, w, h, seed, t, pid, d=0.3, dur=1.6):
    vals = walk(22, seed)
    lo, hi = min(vals), max(vals)
    p = "M" + " L".join(f"{x + w*i/21:.1f},{y + h - h*(v-lo)/(hi-lo):.1f}" for i, v in enumerate(vals))
    return (f'<defs><path id="{pid}" d="{p}"/></defs>'
            f'<path d="{p}" pathLength="1" fill="none" stroke="{t["accent"]}" stroke-width="1.8" stroke-linejoin="round" '
            f'class="draw" style="animation-duration:{dur}s;animation-delay:{d}s"/>'
            f'{rider(pid, dur, t, begin=d, r=3)}')


def project_card(p, t, theme):
    W, H = 440, 250
    stats = ""
    for i, (v, lbl) in enumerate(p["stats"]):
        sx = 24 + i * 136
        stats += (f'<g class="rise"{delay(.45 + i*.1)}><text x="{sx}" y="192" class="sans t" font-size="21" font-weight="700" letter-spacing="-.4">{esc(v)}</text>'
                  f'<text x="{sx}" y="210" class="sans m" font-size="11.5">{esc(lbl)}</text></g>')
    pw = len(p['sector']) * 7.2 + 20
    body = f"""
{label(24, 37, p['sym'], t, 12.5, cls="a", extra='font-weight="700"')}
<rect x="{W-24-pw:.0f}" y="21" width="{pw:.0f}" height="22" rx="11" fill="none" stroke="{t['line']}"/>
{label(W-24-pw/2, 36, p['sector'], t, 10, anchor="middle")}
<g class="rise"{delay(.1)}><text x="24" y="76" class="sans t" font-size="21" font-weight="700" letter-spacing="-.4">{esc(p['title'])}</text></g>
<g class="rise"{delay(.2)}><text x="24" y="104" class="sans m" font-size="13.5">{esc(p['desc'][0])}</text>
<text x="24" y="123" class="sans m" font-size="13.5">{esc(p['desc'][1])}</text></g>
<line x1="24" x2="{W-24}" y1="150" y2="150" stroke="{t['grid']}"/>
{spark(W-112, 60, 86, 28, p['seed'], t, 'sp')}
{stats}
{label(24, H-16, "VIEW REPO  →", t, 10.5, cls="a")}"""
    write(f"card-{p['slug']}", theme, svg(W, H, t, body, f"{p['title']}: {' '.join(p['desc'])} "
                                          + "; ".join(f"{v} {l}" for v, l in p['stats'])))


def flagship(t, theme):
    W, H = 900, 270
    stats = [("17K", "fact-checks indexed"), ("3", "languages"), ("0", "wrong-source answers"), ("~15", "people use it")]
    st = ""
    for i, (v, l) in enumerate(stats):
        sx, sy = 30 + (i % 2) * 230, 192 + (i // 2) * 40
        st += (f'<g class="rise"{delay(.45+i*.1)}><text x="{sx}" y="{sy}" class="sans t" font-size="22" font-weight="700" letter-spacing="-.4">{v}</text>'
               f'<text x="{sx + len(v)*14 + 8}" y="{sy}" class="sans m" font-size="12.5">{esc(l)}</text></g>')
    cx = 520
    chat = f"""
<rect x="{cx}" y="22" width="356" height="226" rx="10" fill="{t['panel']}"/>
{label(cx+18, 46, "FAMILY GROUP", t, 10)}
<g class="loop-fwd">
<rect x="{cx+18}" y="60" width="262" height="60" rx="10" fill="{t['bg']}" stroke="{t['line']}"/>
<text x="{cx+30}" y="79" class="sans m" font-size="10.5" font-style="italic">↪ Forwarded many times</text>
<text x="{cx+30}" y="98" class="sans t" font-size="13">New ₹2000 notes have a GPS nano-chip</text>
<text x="{cx+30}" y="113" class="sans t" font-size="13">inside them!! Share with everyone 🙏</text></g>
<g class="loop-typ">
<rect x="{cx+300}" y="132" width="50" height="22" rx="11" fill="{t['bg']}" stroke="{t['line']}"/>
<circle cx="{cx+314}" cy="143" r="2.6" fill="{t['muted']}" class="b1"/><circle cx="{cx+325}" cy="143" r="2.6" fill="{t['muted']}" class="b2"/><circle cx="{cx+336}" cy="143" r="2.6" fill="{t['muted']}" class="b3"/></g>
<g class="loop-rep">
<rect x="{cx+70}" y="160" width="270" height="76" rx="10" fill="{t['bg']}" stroke="{t['accent']}" stroke-opacity=".55"/>
<rect x="{cx+84}" y="172" width="48" height="17" rx="3" fill="none" stroke="{t['neg']}"/>
<text x="{cx+108}" y="184.5" text-anchor="middle" class="mono" fill="{t['neg']}" font-size="10" font-weight="700" letter-spacing="1">FALSE</text>
<text x="{cx+140}" y="185" class="sans m" font-size="11">matched a published fact-check</text>
<text x="{cx+84}" y="207" class="sans t" font-size="12.5">Hi Uncle! This one has been checked and</text>
<text x="{cx+84}" y="224" class="sans t" font-size="12.5">it isn't true. Here's the source 🙂</text></g>"""
    css = """
.loop-fwd{animation:fwd 11s cubic-bezier(.2,.8,.2,1) infinite}
.loop-typ{opacity:0;animation:typ 11s linear infinite}
.loop-rep{animation:rep 11s cubic-bezier(.2,.8,.2,1) infinite}
@keyframes fwd{0%{opacity:0;transform:translateY(10px)}6%,88%{opacity:1;transform:none}95%,100%{opacity:0}}
@keyframes typ{0%,11%{opacity:0}14%,26%{opacity:1}29%,100%{opacity:0}}
@keyframes rep{0%,28%{opacity:0;transform:translateY(10px)}34%,88%{opacity:1;transform:none}95%,100%{opacity:0}}
.b1,.b2,.b3{animation:bob 1s ease-in-out infinite}.b2{animation-delay:.15s}.b3{animation-delay:.3s}
@keyframes bob{50%{transform:translateY(-3px)}}"""
    body = f"""
{label(30, 42, "$FACT", t, 12.5, cls="a", extra='font-weight="700"')}
{label(86, 42, "·  FEATURED", t, 11)}
<g class="rise"{delay(.1)}><text x="30" y="82" class="sans t" font-size="25" font-weight="700" letter-spacing="-.6">WhatsApp Forward Checker</text></g>
<g class="rise"{delay(.2)}>
<text x="30" y="110" class="sans m" font-size="14">Paste a forward from the family group. It looks for a published</text>
<text x="30" y="129" class="sans m" font-size="14">fact-check and drafts a polite reply you can send back. If it</text>
<text x="30" y="148" class="sans m" font-size="14">can't find one, it says "Unverified" instead of guessing.</text></g>
{st}
{chat}"""
    write("card-fact", theme, svg(W, H, t, body,
                                  "WhatsApp Forward Checker: paste a forward and it looks for a published fact-check and drafts a polite reply. "
                                  "17K fact-checks, 3 languages, 0 wrong-source answers after fixes, used by about 15 people.", css))


# ---------------------------------------------------------------- experience
def earnings(t, theme):
    W, H = 900, 250
    kpis = [("20+", "campuses", .55), ("10K+", "users", .9), ("3×", "user engagement", .75),
            ("+50%", "fulfilment speed", .6), ("10+", "vendor partners", .5)]
    tiles = ""
    for i, (v, l, f) in enumerate(kpis):
        x = 30 + i * 170
        tiles += f"""<g class="rise"{delay(.3+i*.1)}>
<rect x="{x}" y="116" width="156" height="96" rx="10" fill="{t['panel']}"/>
<text x="{x+16}" y="156" class="sans t" font-size="28" font-weight="700" letter-spacing="-.6">{v}</text>
<text x="{x+16}" y="177" class="sans m" font-size="12">{esc(l)}</text>
<rect x="{x+16}" y="192" width="124" height="3" rx="1.5" fill="{t['line']}"/>
<rect x="{x+16}" y="192" width="{124*f:.0f}" height="3" rx="1.5" fill="{t['accent']}" class="growx"{delay(.6+i*.1)}/></g>"""
    body = f"""
{label(30, 40, "EXPERIENCE", t, 11.5, cls="a", extra='font-weight="700"')}
{label(W-30, 40, "MAR – JUL 2025  ·  HYDERABAD", t, 11.5, anchor="end")}
<g class="rise"{delay(.1)}><text x="30" y="76" class="sans t" font-size="21" font-weight="700" letter-spacing="-.4">QuickVerse <tspan class="m" font-weight="400" font-size="16">· Business Development Intern</tspan></text></g>
<g class="rise"{delay(.2)}><text x="30" y="98" class="sans m" font-size="13.5">A drone-enabled delivery startup for colleges. I worked on campus expansion across Hyderabad: vendors, delivery partners, operations.</text></g>
{tiles}
<text x="30" y="{H-14}" class="sans m" font-size="10.5">Team results I was part of; the vendor partnerships were ones I negotiated.</text>"""
    write("earnings", theme, svg(W, H, t, body,
                                 "Experience: Business Development Intern at QuickVerse, a drone-enabled delivery startup, March to July 2025. "
                                 "Part of a team that reached 20+ campuses and 10,000+ users, 3x engagement, 50% faster fulfilment; "
                                 "negotiated 10+ vendor partnerships."))


# ---------------------------------------------------------------- skills
SECTORS = [
    ("Product & Strategy", 1.0, ["Market sizing", "Go-to-market", "Customer segments", "A/B test design", "PRDs & roadmaps"]),
    ("Data & Analytics", .72, ["SQL · PostgreSQL", "Excel models", "Python · pandas", "Tableau · Power BI", "Metrics & evaluation"]),
    ("AI & ML", .48, ["RAG · LangChain", "Vector search", "scikit-learn · XGBoost", "TensorFlow · Keras", "Model baselining"]),
    ("Build & Ship", .28, ["FastAPI · REST", "Streamlit apps", "Docker", "Git · GitHub", "Pydantic"]),
]


def sectors(t, theme):
    W, H = 900, 250
    span, x, bar, d = W - 60, 30.0, "", .2
    for name, op, items in SECTORS:
        ww = span / len(SECTORS)
        bar += (f'<rect x="{x:.1f}" y="62" width="{ww-3:.1f}" height="8" rx="4" fill="{t["accent"]}" fill-opacity="{op}" '
                f'class="growx"{delay(d)}/>')
        x += ww
        d += .28
    cols = ""
    for i, (name, op, items) in enumerate(SECTORS):
        cx = 30 + i * 214
        rows = "".join(f'<text x="{cx}" y="{140 + j*20}" class="sans t" font-size="13">{esc(it)}</text>'
                       for j, it in enumerate(items))
        cols += (f'<g class="rise"{delay(.45+i*.12)}><rect x="{cx}" y="100" width="10" height="10" rx="2" fill="{t["accent"]}" fill-opacity="{op}"/>'
                 f'<text x="{cx+18}" y="110" class="sans t" font-size="14" font-weight="700">{esc(name)}</text>{rows}</g>')
    body = f"""
{label(30, 40, "SKILLS", t, 11.5, cls="a", extra='font-weight="700"')}
{label(W-30, 40, "STILL ADDING TO THE PORTFOLIO", t, 11.5, anchor="end")}
{bar}
{cols}"""
    write("sectors", theme, svg(W, H, t, body, "Skills. " + " ".join(
        f"{n}: {', '.join(i)}." for n, _, i in SECTORS)))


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
    W, H = 900, 260
    items = list(days.items())
    first_active = next((i for i, (_, c) in enumerate(items) if c), 0)
    start = max(0, min(first_active - 28, len(items) - 7 * 12))
    start -= start % 7  # keep weeks aligned to Sundays
    items = items[start:]
    weeks = [sum(c for _, c in items[i:i+7]) for i in range(0, len(items), 7)]
    total = sum(weeks)
    best = max(weeks) if weeks else 0
    active = sum(1 for _, c in items if c > 0)
    x0, x1, yb, top = 30, 610, 206, 72
    n = len(weeks)
    bw = (x1 - x0) / max(n, 1)
    bars, cum, run, line = "", [], 0, ""
    for i, w in enumerate(weeks):
        x = x0 + i * bw
        if w:
            h = (yb - top - 10) * w / best
            bars += (f'<rect x="{x+bw*.18:.1f}" y="{yb-h:.1f}" width="{bw*.64:.1f}" height="{h:.1f}" rx="2" '
                     f'fill="{t["accent"]}" class="grow"{delay(.2 + i*.04)}/>')
        else:
            bars += f'<rect x="{x+bw*.18:.1f}" y="{yb-2}" width="{bw*.64:.1f}" height="2" rx="1" fill="{t["line"]}"/>'
        run += w
        cum.append((x + bw/2, run))
    if total:
        p = "M" + " L".join(f"{x:.1f},{yb - (yb-top-10)*v/total:.1f}" for x, v in cum)
        line = (f'<path d="{p}" pathLength="1" fill="none" stroke="{t["muted"]}" stroke-width="1.5" '
                f'class="draw"{delay(.5)}/>')
    first = dt.date.fromisoformat(items[0][0]).strftime("%b %Y").upper()
    last = dt.date.fromisoformat(items[-1][0]).strftime("%b %Y").upper()
    stat = ""
    for i, (v, l) in enumerate([(f"{total:,}", "contributions"), (str(best), "in the busiest week"),
                                (str(active), "active days"), (str(repos), "public repositories")]):
        y = 92 + i * 38
        stat += (f'<g class="rise"{delay(.4+i*.1)}><text x="660" y="{y}" class="sans t" font-size="23" font-weight="700" letter-spacing="-.4">{v}</text>'
                 f'<text x="{660 + len(v)*14 + 8}" y="{y}" class="sans m" font-size="12.5">{esc(l)}</text></g>')
    body = f"""
{label(30, 40, "ACTIVITY", t, 11.5, cls="a", extra='font-weight="700"')}
{label(W-30, 40, "UPDATED " + dt.date.today().strftime('%d %b %Y').upper(), t, 11.5, anchor="end")}
<line x1="{x0}" x2="{x1}" y1="{yb}" y2="{yb}" stroke="{t['line']}"/>
{bars}{line}
{label(x0, yb+20, first, t, 10)}
{label(x1, yb+20, last, t, 10, anchor="end")}
<rect x="{x0}" y="{H-25}" width="9" height="9" rx="2" fill="{t['accent']}"/><text x="{x0+15}" y="{H-17}" class="sans m" font-size="11">commits per week</text>
<rect x="{x0+138}" y="{H-21.5}" width="14" height="1.5" fill="{t['muted']}"/><text x="{x0+158}" y="{H-17}" class="sans m" font-size="11">running total</text>
<line x1="636" x2="636" y1="64" y2="{yb+6}" stroke="{t['grid']}"/>
{stat}"""
    write("volume", theme, svg(W, H, t, body,
                               f"GitHub activity: {total} contributions, {best} in the busiest week, {active} active days, "
                               f"{repos} public repositories."))


# ---------------------------------------------------------------- buttons
def button(t, theme, name, verb, text):
    W, H = 280, 52
    vx = 20 + len(verb) * 8 + 10
    body = f"""{label(20, 31, verb, t, 10.5, cls="a", extra='font-weight="700"')}
<line x1="{vx}" x2="{vx}" y1="16" y2="36" stroke="{t['line']}"/>
<text x="{vx+12}" y="31.5" class="sans t" font-size="14" font-weight="600">{esc(text)}</text>
<g class="nudge"><text x="{W-20}" y="31.5" text-anchor="end" class="sans a" font-size="15">→</text></g>"""
    css = ".nudge{animation:nudge 2.6s ease-in-out infinite}@keyframes nudge{0%,70%,100%{transform:none}80%{transform:translateX(3px)}}"
    write(f"btn-{name}", theme, svg(W, H, t, body, text, css))


def main():
    days = fetch_contributions()
    repos = fetch_repo_count()
    for theme, t in THEMES.items():
        hero(t, theme)
        flagship(t, theme)
        for p in PROJECTS:
            project_card(p, t, theme)
        earnings(t, theme)
        sectors(t, theme)
        if days:
            volume(t, theme, days, repos)
        button(t, theme, "linkedin", "SAY HI", "Connect on LinkedIn")
        button(t, theme, "email", "WRITE", "Send me an email")
        button(t, theme, "repos", "BROWSE", "All my repositories")
    print("built", len(list(OUT.glob("*.svg"))), "svgs")


if __name__ == "__main__":
    main()
