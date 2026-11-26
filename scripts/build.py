#!/usr/bin/env python3
"""Builds every SVG card in assets/ for the $ESHW profile README.

Stdlib only. Run:  python scripts/build.py
The GitHub Action in .github/workflows/build.yml re-runs it daily so the
"trading volume" chart follows the real contribution calendar.
"""
import datetime as dt
import html
import random
import re
import urllib.request
from pathlib import Path

USER = "Eshwaranand26"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(exist_ok=True)

SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": dict(bg="#0b0f17", panel="#111826", line="#243042", grid="#1a2333", text="#e6edf3",
                 muted="#8b98a9", up="#2ee59d", down="#ff6b81", accent="#7aa2ff", amber="#f5b74e",
                 tape="#0e1520", glow="0.55"),
    "light": dict(bg="#ffffff", panel="#f6f8fa", line="#d0d7de", grid="#eaeef2", text="#1f2328",
                  muted="#59636e", up="#1a7f37", down="#cf222e", accent="#3b5bdb", amber="#9a6700",
                  tape="#f3f5f8", glow="0.25"),
}


def esc(s):
    return html.escape(str(s), quote=True)


def base_css(t):
    return f"""
  .sans{{font-family:{SANS}}} .mono{{font-family:{MONO}}}
  .t{{fill:{t['text']}}} .m{{fill:{t['muted']}}} .u{{fill:{t['up']}}} .d{{fill:{t['down']}}}
  .a{{fill:{t['accent']}}} .am{{fill:{t['amber']}}}
  .fade{{animation:fade .8s ease-out both}}
  .rise{{animation:rise .8s cubic-bezier(.2,.8,.2,1) both}}
  .grow{{transform-box:fill-box;transform-origin:bottom;animation:grow .9s cubic-bezier(.2,.8,.2,1) both}}
  .growx{{transform-box:fill-box;transform-origin:left;animation:growx 1.2s cubic-bezier(.2,.8,.2,1) both}}
  .draw{{stroke-dasharray:1;stroke-dashoffset:0;animation:draw 2.4s cubic-bezier(.4,0,.2,1) both}}
  .pulse{{transform-box:fill-box;transform-origin:center;animation:pulse 1.8s ease-in-out infinite}}
  .blink{{animation:blink 1.2s steps(2,start) infinite}}
  @keyframes fade{{from{{opacity:0}}}}
  @keyframes rise{{from{{opacity:0;transform:translateY(10px)}}}}
  @keyframes grow{{from{{transform:scaleY(0)}}}}
  @keyframes growx{{from{{transform:scaleX(0)}}}}
  @keyframes draw{{from{{stroke-dashoffset:1}}}}
  @keyframes pulse{{50%{{transform:scale(1.9);opacity:0}}}}
  @keyframes blink{{to{{visibility:hidden}}}}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""


def svg(w, h, t, body, title, extra_css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>'
            f'<style>{base_css(t)}{extra_css}</style>'
            f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="14" fill="{t["bg"]}" stroke="{t["line"]}"/>'
            f'{body}</svg>')


def write(name, theme, content):
    (OUT / f"{name}-{theme}.svg").write_text(content, encoding="utf-8")


def delay(s):
    return f' style="animation-delay:{s:.2f}s"'


# ---------------------------------------------------------------- hero
def walk(n, seed=26):
    rnd = random.Random(seed)
    v, pts = 0.0, []
    for i in range(n):
        drift = 0.55 if i < n * 0.35 else 1.0 if i < n * 0.7 else 1.6
        v += drift + rnd.uniform(-2.2, 2.0)
        pts.append(v)
    return pts


def hero(t, theme):
    W, H = 900, 372
    x0, x1, y0, y1 = 470, 872, 78, 286
    vals = walk(60)
    lo, hi = min(vals), max(vals)
    pts = [(x0 + (x1 - x0) * i / (len(vals) - 1), y1 - 14 - (y1 - y0 - 40) * (v - lo) / (hi - lo))
           for i, v in enumerate(vals)]
    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = path + f" L{x1},{y1} L{x0},{y1} Z"

    grid = "".join(f'<line x1="{x0}" x2="{x1}" y1="{y}" y2="{y}" stroke="{t["grid"]}"/>'
                   for y in range(y0, y1 + 1, 52))
    # faint candles behind the line
    rnd = random.Random(7)
    candles = []
    for i in range(2, len(pts) - 1, 3):
        x, y = pts[i]
        up = pts[i][1] <= pts[i - 2][1]
        h = rnd.uniform(10, 26)
        c = t["up"] if up else t["down"]
        candles.append(f'<g class="grow"{delay(0.3 + i * 0.025)} opacity=".28">'
                       f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y-h*.9:.1f}" y2="{y+h*.9:.1f}" stroke="{c}"/>'
                       f'<rect x="{x-3:.1f}" y="{y-h/2:.1f}" width="6" height="{h:.1f}" rx="1" fill="{c}"/></g>')

    milestones = [(4, "2023", "IIT Hyderabad"), (24, "2025", "QuickVerse"),
                  (43, "2026", "Shipping AI tools"), (59, "2027", "IPO")]
    ms = []
    for idx, yr, label in milestones:
        x, y = pts[idx]
        d = 0.4 + 2.4 * idx / len(pts)
        anchor = "end" if idx == 59 else "start" if idx < 10 else "middle"
        lx = x - 6 if anchor == "end" else x
        if idx == 59:
            ms.append(f'<g class="fade"{delay(d)}><text x="{x-14:.1f}" y="{y+4:.1f}" text-anchor="end" class="mono am" font-size="11" font-weight="700">2027 · IPO</text></g>')
            continue
        ms.append(f'<g class="fade"{delay(d)}>'
                  f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y-8:.1f}" y2="{y-34:.1f}" stroke="{t["muted"]}" stroke-dasharray="2 3"/>'
                  f'<text x="{lx:.1f}" y="{y-50:.1f}" text-anchor="{anchor}" class="mono am" font-size="11" font-weight="700">{yr}</text>'
                  f'<text x="{lx:.1f}" y="{y-37:.1f}" text-anchor="{anchor}" class="sans m" font-size="11">{esc(label)}</text>'
                  f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{t["bg"]}" stroke="{t["up"]}" stroke-width="2"/></g>')
    ex, ey = pts[-1]

    tape_items = [("CAMPUSES", "20+", 1), ("USERS", "10,000+", 1), ("ENGAGEMENT", "3x", 1),
                  ("FULFILMENT SPEED", "+50%", 1), ("FACT-CHECKS INDEXED", "17K", 1),
                  ("NINJATRADER ARENA", "TOP 3.5%", 1), ("JOB POSTINGS ANALYSED", "788K", 1),
                  ("VENDOR DEALS", "10+", 1), ("EV TAM SIZED", "$48B", 1)]
    spans = "".join(f'<tspan class="m">{esc(k)} </tspan><tspan class="u" font-weight="700">▲ {esc(v)}</tspan>'
                    f'<tspan class="m">   ·   </tspan>' for k, v, _ in tape_items)
    plain = "".join(f"{k} ▲ {v}   ·   " for k, v, _ in tape_items)
    L = round(len(plain) * 7.6)
    tape = (f'<clipPath id="tc"><rect x="1" y="{H-44}" width="{W-2}" height="43" rx="0"/></clipPath>'
            f'<g clip-path="url(#tc)"><rect x="1" y="{H-44}" width="{W-2}" height="43" fill="{t["tape"]}"/>'
            f'<line x1="1" x2="{W-1}" y1="{H-44}" y2="{H-44}" stroke="{t["line"]}"/>'
            f'<g class="tape">'
            f'<text x="0" y="{H-17}" class="mono" font-size="12.5" textLength="{L}" lengthAdjust="spacing">{spans}</text>'
            f'<text x="{L}" y="{H-17}" class="mono" font-size="12.5" textLength="{L}" lengthAdjust="spacing">{spans}</text>'
            f'</g></g>')
    tape_css = f".tape{{animation:tape {L/38:.0f}s linear infinite}} @keyframes tape{{to{{transform:translateX(-{L}px)}}}}"

    body = f"""
<defs><linearGradient id="ar" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="{t['up']}" stop-opacity="{t['glow']}"/><stop offset="1" stop-color="{t['up']}" stop-opacity="0"/></linearGradient></defs>
<line x1="1" x2="{W-1}" y1="46" y2="46" stroke="{t['line']}"/>
<circle cx="30" cy="25" r="4.5" fill="{t['up']}"/><circle cx="30" cy="25" r="4.5" fill="{t['up']}" class="pulse"/>
<text x="42" y="29.5" class="mono u" font-size="12" font-weight="700">LIVE</text>
<text x="82" y="29.5" class="mono m" font-size="12">ESHW · IIT HYDERABAD EXCHANGE · B.TECH '27</text>
<text x="{W-24}" y="29.5" text-anchor="end" class="mono m" font-size="12">IPO <tspan class="am" font-weight="700">JUN 2027</tspan></text>

<g class="rise"{delay(.05)}><text x="32" y="98" class="mono a" font-size="13" font-weight="700" letter-spacing="2">$ESHW</text></g>
<g class="rise"{delay(.15)}><text x="30" y="146" class="sans t" font-size="44" font-weight="800" letter-spacing="-1">Eshwar Anand</text></g>
<g class="rise"{delay(.25)}><text x="32" y="180" class="sans t" font-size="18" font-weight="600">Product <tspan class="m">·</tspan> Data <tspan class="m">·</tspan> AI</text></g>
<g class="rise"{delay(.32)}><text x="32" y="205" class="sans m" font-size="14">Biotechnology &amp; Bioinformatics at IIT Hyderabad.</text>
<text x="32" y="225" class="sans m" font-size="14">I turn messy data and big markets into things people use.</text></g>
<g class="rise"{delay(.45)}>
<rect x="32" y="248" width="168" height="30" rx="15" fill="none" stroke="{t['up']}" stroke-width="1.5"/>
<circle cx="50" cy="263" r="4" fill="{t['up']}"/><circle cx="50" cy="263" r="4" fill="{t['up']}" class="pulse"/>
<text x="62" y="267.5" class="mono u" font-size="12" font-weight="700">RATING: STRONG BUY</text>
<text x="32" y="304" class="sans m" font-size="13">Open to 2027 roles in <tspan class="t" font-weight="600">product, analytics &amp; AI</tspan></text></g>

{grid}
{''.join(candles)}
<path d="{area}" fill="url(#ar)" class="fade"{delay(1.2)}/>
<path d="{path}" pathLength="1" fill="none" stroke="{t['up']}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" class="draw"/>
{''.join(ms)}
<g class="fade"{delay(2.4)}><circle cx="{ex:.1f}" cy="{ey:.1f}" r="5" fill="{t['up']}"/><circle cx="{ex:.1f}" cy="{ey:.1f}" r="5" fill="{t['up']}" class="pulse"/></g>
{tape}"""
    write("hero", theme, svg(W, H, t, body,
                             "$ESHW, Eshwar Anand: Product, Data and AI. B.Tech Biotechnology and Bioinformatics at IIT Hyderabad, "
                             "class of 2027. A stock chart climbs from 2023 (IIT Hyderabad) through 2025 (QuickVerse) to an IPO in 2027.",
                             tape_css))


# ---------------------------------------------------------------- project cards
PROJECTS = [
    dict(slug="stok", sym="$STOK", sector="ML · MARKETS", repo="SmartStock", title="SmartStock",
         desc=["Will L&T stock move tomorrow? Six models,", "each held to an honest naive baseline."],
         stats=[("24 yrs", "of daily data"), ("6", "models compared"), ("63.2%", "vs 58.8% baseline")], seed=3),
    dict(slug="skil", sym="$SKIL", sector="SQL · ANALYTICS", repo="Job_Postings_Facts", title="Job Market Skills",
         desc=["Which data skills are most wanted and best", "paid? Answered from real postings in SQL."],
         stats=[("788K", "job postings"), ("24", "skills compared"), ("8 / 8", "top roles need SQL")], seed=11),
    dict(slug="evgo", sym="$EVGO", sector="STRATEGY · GTM", repo="ev-gtm-strategy", title="EV Go-To-Market",
         desc=["How would a ₹11 lakh city EV win India?", "Market sizing, segments and a beta plan."],
         stats=[("~$48B", "market sized"), ("5", "segments ranked"), ("75", "user beta designed")], seed=5),
    dict(slug="mind", sym="$MIND", sector="ML · WELLBEING", repo="Mental_Health_Score_Predictor",
         title="Mental Health Predictor",
         desc=["Predicts student wellbeing from sleep, study", "and screen habits, served as a live web API."],
         stats=[("5,000", "survey records"), ("R² 0.88", "vs 0.75 baseline"), ("API", "+ web frontend")], seed=9),
]


def spark(x, y, w, h, seed, t, d=0.4):
    vals = walk(22, seed)
    lo, hi = min(vals), max(vals)
    p = "M" + " L".join(f"{x + w*i/21:.1f},{y + h - h*(v-lo)/(hi-lo):.1f}" for i, v in enumerate(vals))
    return (f'<path d="{p}" pathLength="1" fill="none" stroke="{t["up"]}" stroke-width="1.8" '
            f'stroke-linejoin="round" class="draw"{delay(d)}/>')


def project_card(p, t, theme):
    W, H = 440, 250
    stats = ""
    for i, (v, lbl) in enumerate(p["stats"]):
        sx = 24 + i * 136
        stats += (f'<g class="rise"{delay(.5 + i*.12)}><text x="{sx}" y="190" class="sans t" font-size="21" font-weight="800">{esc(v)}</text>'
                  f'<text x="{sx}" y="208" class="sans m" font-size="11.5">{esc(lbl)}</text></g>')
    body = f"""
<text x="24" y="36" class="mono a" font-size="13" font-weight="700" letter-spacing="1.5">{p['sym']}</text>
<text x="{24 + len(p['sym'])*9.5+8:.0f}" y="36" class="mono u" font-size="11" font-weight="700">▲</text>
<rect x="{W-24-len(p['sector'])*7.4-18:.0f}" y="20" width="{len(p['sector'])*7.4+18:.0f}" height="22" rx="11" fill="{t['panel']}" stroke="{t['line']}"/>
<text x="{W-24-(len(p['sector'])*7.4+18)/2:.0f}" y="35" text-anchor="middle" class="mono m" font-size="10.5" font-weight="700">{p['sector']}</text>
<g class="rise"{delay(.1)}><text x="24" y="74" class="sans t" font-size="22" font-weight="800">{esc(p['title'])}</text></g>
<g class="rise"{delay(.2)}><text x="24" y="102" class="sans m" font-size="13.5">{esc(p['desc'][0])}</text>
<text x="24" y="121" class="sans m" font-size="13.5">{esc(p['desc'][1])}</text></g>
<line x1="24" x2="{W-24}" y1="148" y2="148" stroke="{t['grid']}"/>
{spark(W-110, 58, 86, 30, p['seed'], t)}
{stats}
<text x="24" y="{H-16}" class="mono m" font-size="11">VIEW REPO <tspan class="a">→</tspan></text>"""
    write(f"card-{p['slug']}", theme, svg(W, H, t, body, f"{p['title']}: {' '.join(p['desc'])} "
                                          + "; ".join(f"{v} {l}" for v, l in p['stats'])))


def flagship(t, theme):
    W, H = 900, 270
    stats = [("17K", "fact-checks indexed"), ("3", "languages"),
             ("0", "wrong-source answers"), ("~15", "people use it")]
    st = ""
    for i, (v, l) in enumerate(stats):
        sx, sy = 30 + (i % 2) * 240, 186 + (i // 2) * 40
        st += (f'<g class="rise"{delay(.5+i*.1)}><text x="{sx}" y="{sy}" class="sans t" font-size="22" font-weight="800">{v}</text>'
               f'<text x="{sx + len(v)*14 + 8}" y="{sy}" class="sans m" font-size="12">{esc(l)}</text></g>')
    # chat mock on the right
    cx = 520
    chat = f"""
<rect x="{cx}" y="22" width="356" height="226" rx="12" fill="{t['panel']}" stroke="{t['line']}"/>
<text x="{cx+16}" y="44" class="mono m" font-size="10.5" font-weight="700">FAMILY GROUP · 23 MEMBERS</text>
<g class="rise"{delay(.4)}>
<rect x="{cx+16}" y="58" width="262" height="58" rx="10" fill="{t['bg']}" stroke="{t['line']}"/>
<text x="{cx+28}" y="76" class="sans m" font-size="10.5" font-style="italic">↪ Forwarded many times</text>
<text x="{cx+28}" y="95" class="sans t" font-size="13">New ₹2000 notes have a GPS nano-chip</text>
<text x="{cx+28}" y="109" class="sans t" font-size="13">inside them!!! Share with everyone 🙏</text></g>
<g class="typing fade"{delay(1.0)}>
<circle cx="{cx+330}" cy="140" r="3" fill="{t['muted']}" class="dot1"/><circle cx="{cx+341}" cy="140" r="3" fill="{t['muted']}" class="dot2"/><circle cx="{cx+352}" cy="140" r="3" fill="{t['muted']}" class="dot3"/></g>
<g class="rise"{delay(2.2)}>
<rect x="{cx+66}" y="156" width="274" height="78" rx="10" fill="{t['up']}" fill-opacity=".12" stroke="{t['up']}" stroke-opacity=".6"/>
<rect x="{cx+80}" y="168" width="52" height="18" rx="4" fill="{t['down']}"/>
<text x="{cx+106}" y="181" text-anchor="middle" class="mono" fill="#fff" font-size="10.5" font-weight="800">FALSE</text>
<text x="{cx+140}" y="181" class="sans m" font-size="11">matched a published fact-check</text>
<text x="{cx+80}" y="204" class="sans t" font-size="12.5">Hi Uncle! This one has been checked and</text>
<text x="{cx+80}" y="221" class="sans t" font-size="12.5">it isn't true. Here's the source 🙂</text></g>"""
    css = (".typing{animation:fade .3s 1s both, hide .3s 2.1s forwards}"
           "@keyframes hide{to{opacity:0}}"
           ".dot1,.dot2,.dot3{animation:bob 1s ease-in-out infinite}.dot2{animation-delay:.15s}.dot3{animation-delay:.3s}"
           "@keyframes bob{50%{transform:translateY(-3px)}}")
    body = f"""
<text x="30" y="40" class="mono a" font-size="13" font-weight="700" letter-spacing="1.5">$FACT</text>
<text x="88" y="40" class="mono u" font-size="11" font-weight="700">▲ FLAGSHIP</text>
<g class="rise"{delay(.1)}><text x="30" y="80" class="sans t" font-size="26" font-weight="800">WhatsApp Forward Checker</text></g>
<g class="rise"{delay(.2)}>
<text x="30" y="108" class="sans m" font-size="14">Paste a forward from the family group. It finds the published</text>
<text x="30" y="127" class="sans m" font-size="14">fact-check and drafts a polite reply you can send back. If it</text>
<text x="30" y="146" class="sans m" font-size="14">can't find one, it says "Unverified" instead of guessing.</text></g>
{st}
{chat}"""
    write("card-fact", theme, svg(W, H, t, body,
                                  "WhatsApp Forward Checker: paste a forward and it finds the published fact-check and drafts a polite reply. "
                                  "17K fact-checks, Hindi, English and Hinglish, 0 wrong-source answers after fixes, used by about 15 people.", css))


# ---------------------------------------------------------------- experience
def earnings(t, theme):
    W, H = 900, 250
    kpis = [("20+", "campuses", .55), ("10K+", "users", .9), ("3×", "user engagement", .75),
            ("+50%", "fulfilment speed", .6), ("10+", "vendor deals I closed", .5)]
    tiles = ""
    for i, (v, l, f) in enumerate(kpis):
        x = 30 + i * 170
        tiles += f"""<g class="rise"{delay(.3+i*.12)}>
<rect x="{x}" y="112" width="156" height="104" rx="10" fill="{t['panel']}" stroke="{t['line']}"/>
<text x="{x+14}" y="132" class="mono u" font-size="10" font-weight="700">▲ BEAT</text>
<text x="{x+14}" y="166" class="sans t" font-size="28" font-weight="800">{v}</text>
<text x="{x+14}" y="186" class="sans m" font-size="12">{esc(l)}</text>
<rect x="{x+14}" y="198" width="128" height="5" rx="2.5" fill="{t['grid']}"/>
<rect x="{x+14}" y="198" width="{128*f:.0f}" height="5" rx="2.5" fill="{t['up']}" class="growx"{delay(.6+i*.12)}/></g>"""
    body = f"""
<text x="30" y="40" class="mono a" font-size="12" font-weight="700" letter-spacing="1.5">EARNINGS REPORT</text>
<text x="{W-30}" y="40" text-anchor="end" class="mono m" font-size="12">MAR – JUL 2025 · HYDERABAD</text>
<g class="rise"{delay(.1)}><text x="30" y="74" class="sans t" font-size="22" font-weight="800">QuickVerse <tspan class="m" font-weight="400" font-size="16">· Business Development Intern</tspan></text></g>
<g class="rise"{delay(.2)}><text x="30" y="96" class="sans m" font-size="13.5">A drone-enabled delivery startup for colleges. I took it across Hyderabad's campuses: partners, people and operations.</text></g>
{tiles}
<text x="30" y="{H-12}" class="sans m" font-size="10.5" opacity=".8">Network-wide results I contributed to, plus the vendor partnerships I negotiated myself.</text>"""
    write("earnings", theme, svg(W, H, t, body,
                                 "Experience: Business Development Intern at QuickVerse, a drone-enabled delivery startup, March to July 2025. "
                                 "Helped scale to 20+ campuses and 10,000+ users, 3x engagement, 50% faster fulfilment; closed 10+ vendor partnerships."))


# ---------------------------------------------------------------- skills
SECTORS = [
    ("Product & Strategy", "accent", ["Market sizing", "Go-to-market", "Customer segments", "A/B test design", "PRDs & roadmaps"]),
    ("Data & Analytics", "up", ["SQL · PostgreSQL", "Excel models", "Python · pandas", "Tableau · Power BI", "Metrics & evaluation"]),
    ("AI & ML", "amber", ["RAG · LangChain", "Vector search", "scikit-learn · XGBoost", "TensorFlow · Keras", "Model baselining"]),
    ("Build & Ship", "down", ["FastAPI · REST", "Streamlit apps", "Docker", "Git · GitHub", "Pydantic"]),
]


def sectors(t, theme):
    W, H = 900, 250
    weights = [10, 9, 10, 11]
    tot = sum(weights)
    x, bar = 30, ""
    span = W - 60
    for i, ((name, col, _), w) in enumerate(zip(SECTORS, weights)):
        ww = span * w / tot
        bar += (f'<rect x="{x:.1f}" y="62" width="{ww-4:.1f}" height="12" rx="6" fill="{t[col]}" '
                f'class="growx"{delay(.2+i*.15)}/>')
        x += ww
    cols = ""
    for i, (name, col, items) in enumerate(SECTORS):
        cx = 30 + i * 214
        rows = "".join(f'<text x="{cx}" y="{140 + j*20}" class="sans t" font-size="13">{esc(it)}</text>'
                       for j, it in enumerate(items))
        cols += (f'<g class="rise"{delay(.5+i*.12)}><circle cx="{cx+5}" cy="107" r="5" fill="{t[col]}"/>'
                 f'<text x="{cx+16}" y="112" class="sans t" font-size="14" font-weight="800">{esc(name)}</text>{rows}</g>')
    body = f"""
<text x="30" y="40" class="mono a" font-size="12" font-weight="700" letter-spacing="1.5">SECTOR EXPOSURE</text>
<text x="{W-30}" y="40" text-anchor="end" class="mono m" font-size="12">DIVERSIFIED · LOW CORRELATION</text>
{bar}
{cols}"""
    write("sectors", theme, svg(W, H, t, body, "Skills. " + " ".join(
        f"{n}: {', '.join(i)}." for n, _, i in SECTORS)))


# ---------------------------------------------------------------- contributions
def fetch_contributions():
    try:
        req = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                     headers={"User-Agent": "profile-readme-build"})
        page = urllib.request.urlopen(req, timeout=20).read().decode()
    except Exception as e:  # offline: keep whatever chart already exists
        print("contributions fetch failed:", e)
        return None
    dates = dict(re.findall(r'data-date="(\d{4}-\d\d-\d\d)" id="([^"]+)"', page))
    dates = {v: k for k, v in dates.items()}
    days = {}
    for cid, txt in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)', page):
        if cid in dates:
            m = re.match(r"(\d+) contribution", txt)
            days[dates[cid]] = int(m.group(1)) if m else 0
    return dict(sorted(days.items())) or None


def fetch_repo_count():
    try:
        import json
        req = urllib.request.Request(f"https://api.github.com/users/{USER}", headers={"User-Agent": "profile-readme-build"})
        return json.load(urllib.request.urlopen(req, timeout=20))["public_repos"]
    except Exception as e:
        print("repo count fetch failed:", e)
        return 5


def volume(t, theme, days, repos):
    W, H = 900, 260
    items = list(days.items())
    # weekly buckets, oldest first
    first_active = next((i for i, (_, c) in enumerate(items) if c), 0)
    start = max(0, min(first_active - 28, len(items) - 7 * 12))
    start -= start % 7  # keep weeks aligned to Sundays
    items = items[start:]
    weeks = [sum(c for _, c in items[i:i+7]) for i in range(0, len(items), 7)]
    total = sum(weeks)
    best = max(weeks) if weeks else 0
    active = sum(1 for _, c in items if c > 0)
    x0, x1, yb, top = 30, 620, 212, 76
    n = len(weeks)
    bw = (x1 - x0) / max(n, 1)
    bars, cum, run, line = "", [], 0, []
    for i, w in enumerate(weeks):
        h = 0 if best == 0 else (yb - top - 10) * w / best
        x = x0 + i * bw
        if w:
            bars += (f'<rect x="{x+1:.1f}" y="{yb-h:.1f}" width="{max(bw-2,1):.1f}" height="{h:.1f}" rx="1.5" '
                     f'fill="{t["up"]}" fill-opacity=".85" class="grow"{delay(.2 + i*.02)}/>')
        else:
            bars += f'<rect x="{x+1:.1f}" y="{yb-2}" width="{max(bw-2,1):.1f}" height="2" fill="{t["grid"]}"/>'
        run += w
        cum.append((x + bw/2, run))
    if total:
        line = "M" + " L".join(f"{x:.1f},{yb - (yb-top-10)*v/total:.1f}" for x, v in cum)
        line = (f'<path d="{line}" pathLength="1" fill="none" stroke="{t["accent"]}" stroke-width="2" '
                f'stroke-dasharray="1" class="draw"{delay(.6)}/>')
    first = dt.date.fromisoformat(items[0][0]).strftime("%b %Y").upper()
    last = dt.date.fromisoformat(items[-1][0]).strftime("%b %Y").upper()
    stat = ""
    for i, (v, l) in enumerate([(f"{total:,}", "contributions"), (str(best), "best week"),
                                (str(active), "active days"), (str(repos), "public repositories")]):
        y = 92 + i * 40
        stat += (f'<g class="rise"{delay(.4+i*.1)}><text x="660" y="{y}" class="sans t" font-size="24" font-weight="800">{v}</text>'
                 f'<text x="{660 + len(v)*15 + 8}" y="{y}" class="sans m" font-size="12.5">{esc(l)}</text></g>')
    body = f"""
<text x="30" y="40" class="mono a" font-size="12" font-weight="700" letter-spacing="1.5">TRADING VOLUME</text>
<text x="{W-30}" y="40" text-anchor="end" class="mono m" font-size="12">AUTO-UPDATED DAILY · {dt.date.today().strftime('%d %b %Y').upper()}</text>
<line x1="{x0}" x2="{x1}" y1="{yb}" y2="{yb}" stroke="{t['line']}"/>
{bars}{line}
<text x="{x0}" y="{yb+20}" class="mono m" font-size="10.5">{first}</text>
<text x="{x1}" y="{yb+20}" text-anchor="end" class="mono m" font-size="10.5">{last}</text>
<rect x="{x0}" y="{H-24}" width="10" height="10" rx="2" fill="{t['up']}"/><text x="{x0+16}" y="{H-15}" class="sans m" font-size="11">commits per week</text>
<rect x="{x0+140}" y="{H-20}" width="14" height="2.5" fill="{t['accent']}"/><text x="{x0+160}" y="{H-15}" class="sans m" font-size="11">running total</text>
<line x1="640" x2="640" y1="62" y2="{yb+8}" stroke="{t['grid']}"/>
{stat}"""
    write("volume", theme, svg(W, H, t, body,
                               f"GitHub activity: {total} contributions, best week {best}, {active} active days, {repos} public repositories."))


# ---------------------------------------------------------------- buttons
def button(t, theme, name, verb, label, color):
    W, H = 280, 56
    c = t[color]
    body = f"""<rect x="10" y="12" width="52" height="32" rx="7" fill="{c}"/>
<text x="36" y="33" text-anchor="middle" class="mono" fill="{t['bg']}" font-size="12" font-weight="800">{verb}</text>
<text x="76" y="34" class="sans t" font-size="15" font-weight="700">{esc(label)}</text>
<text x="{W-18}" y="34" text-anchor="end" class="mono" fill="{c}" font-size="15">→</text>"""
    write(f"btn-{name}", theme, svg(W, H, t, body, f"{verb} {label}"))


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
        button(t, theme, "linkedin", "BUY", "Connect on LinkedIn", "up")
        button(t, theme, "email", "ASK", "Send me an email", "accent")
        button(t, theme, "repos", "VIEW", "All my repositories", "amber")
    print("built", len(list(OUT.glob("*.svg"))), "svgs")


if __name__ == "__main__":
    main()
