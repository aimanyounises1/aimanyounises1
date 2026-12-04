#!/usr/bin/env python3
"""Generate the profile README graphics (light + dark): banner, impact tiles, stack, project cards.

Sizes are tuned for GitHub's profile README column (~740 px wide), so full-width
graphics (1200 units) render at ~0.62x and half-width cards (520 units) at ~0.70x.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from svgtext import Doc, esc, load, num, rich, wrap  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
F = load()
DOC = Doc()

THEMES = {
    "dark": dict(
        bg="#0B1222", bg2="#101A2F", border="#22304A", grid="#2A3A5C", edge="#2C3D60",
        text="#E6EDF3", text2="#C3CEDD", muted="#8B9BB4", faint="#64748F",
        c1="#22D3EE", c2="#A78BFA", c3="#34D399",
        chip="#111C33", chipb="#2A3A5C", glow=0.20, cardglow=0.10,
    ),
    "light": dict(
        bg="#FFFFFF", bg2="#F5F8FC", border="#D5DDE8", grid="#CBD5E3", edge="#C3CEDD",
        text="#0F172A", text2="#2B3A52", muted="#55637A", faint="#7D8AA0",
        c1="#0891B2", c2="#7C3AED", c3="#059669",
        chip="#F3F6FA", chipb="#D5DDE8", glow=0.10, cardglow=0.06,
    ),
}


def T(fk, text, size, x, y, fill, tracking=0.0, anchor="start"):
    return F[fk].run(DOC, text, size, x, y, fill, tracking, anchor)


def new_doc():
    global DOC
    DOC = Doc()


def close(s):
    s.append(DOC.defs())
    s.append("</svg>")
    return "".join(s)


def svg_open(w, h, title, desc):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-labelledby="t d"><title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc>'
    )


def chip(x, y, text, P, fk="m500", size=15, h=30, padx=12, dot=None):
    tw = F[fk].width(text, size)
    extra = size * 0.95 if dot else 0
    w = tw + 2 * padx + extra
    out = [f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{h}" rx="{h / 2}" '
           f'fill="{P["chip"]}" stroke="{P["chipb"]}" stroke-width="1.3"/>']
    if dot:
        out.append(f'<circle cx="{num(x + padx + size * 0.25)}" cy="{num(y + h / 2)}" r="{num(size * 0.24)}" fill="{dot}"/>')
    m, _ = T(fk, text, size, x + padx + extra, y + h / 2 + size * 0.36, P["text2"])
    out.append(m)
    return "".join(out), w


def chip_width(text, fk="m500", size=15, padx=12):
    return F[fk].width(text, size) + 2 * padx


def grad_defs(P, prefix=""):
    return (f'<linearGradient id="{prefix}gr" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{P["c1"]}"/>'
            f'<stop offset="1" stop-color="{P["c2"]}"/></linearGradient>')


def frame(P, W, H, glow_x, glow_y, glow_r, glow_col="c2"):
    return [f'''<defs><clipPath id="cc"><rect width="{W}" height="{H}" rx="18"/></clipPath>{grad_defs(P)}
<radialGradient id="gl"><stop offset="0" stop-color="{P[glow_col]}" stop-opacity="{P["cardglow"]}"/><stop offset="1" stop-color="{P[glow_col]}" stop-opacity="0"/></radialGradient></defs>''',
            f'<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="17.5" fill="{P["bg"]}" stroke="{P["border"]}" stroke-width="1.5"/>',
            f'<g clip-path="url(#cc)"><circle cx="{glow_x}" cy="{glow_y}" r="{glow_r}" fill="url(#gl)"/>'
            f'<rect width="{W}" height="3" fill="url(#gr)"/></g>']


# ---------------------------------------------------------------- banner
PHRASES = [
    "I build multi-agent AI systems",
    "LangGraph · MCP · RAG · local LLMs",
    "Java/Spring · React · Python",
]

NODES = {
    "h1": (845, 150), "h2": (1005, 245),
    "a1": (722, 92), "a2": (712, 236), "a3": (800, 320), "a4": (940, 78), "a5": (948, 178),
    "a6": (1090, 120), "a7": (1122, 262), "a8": (1035, 342), "a9": (893, 284),
}
EDGES = [("h1", "a1"), ("h1", "a2"), ("h1", "a4"), ("h1", "a5"), ("h1", "a9"), ("h1", "h2"),
         ("h2", "a5"), ("h2", "a6"), ("h2", "a7"), ("h2", "a8"), ("h2", "a9"),
         ("a2", "a3"), ("a3", "a9"), ("a5", "a6"), ("a1", "a4"), ("a8", "a9")]
LABELS = {"h1": ("supervisor", 0, -26), "h2": ("mcp", 0, 38), "a1": ("planner", 0, -17),
          "a4": ("search", 0, -17), "a6": ("tools", 0, -17), "a7": ("verifier", 0, 30),
          "a3": ("memory", 0, 30)}
ROUTES = [  # (node path, color key, begin seconds)
    (["a1", "h1", "h2", "a7"], "c1", 0.0),
    (["a2", "h1", "a5", "a6"], "c2", 1.2),
    (["a4", "h1", "a9", "h2", "a8"], "c3", 2.4),
    (["a3", "a9", "h2", "a6"], "c1", 3.6),
    (["a6", "a5", "h1", "a2"], "c2", 4.8),
]
CYCLE = 6.0
SPEED = 150.0  # px per second


def typing_timeline(phrases, font, size):
    """Per-character keyframes: (time, phrase index, visible width)."""
    per_char, hold, del_char, gap = 0.065, 1.7, 0.028, 0.35
    stops = [font.stops(p, size) for p in phrases]
    t, events = 0.0, []
    for i, xs in enumerate(stops):
        for k in range(1, len(xs)):
            events.append((t, i, xs[k]))
            t += per_char
        t += hold
        for k in range(len(xs) - 2, -1, -1):
            events.append((t, i, xs[k]))
            t += del_char
        t += gap
    return events, t


def anim_discrete(attr, pairs, total, base):
    kt, vals = ["0"], [num(base)]
    for tm, v in pairs:
        k = tm / total
        if k <= float(kt[-1]):
            vals[-1] = num(v)
            continue
        kt.append(f"{k:.5f}")
        vals.append(num(v))
    return (f'<animate attributeName="{attr}" calcMode="discrete" dur="{num(total)}s" '
            f'repeatCount="indefinite" keyTimes="{";".join(kt)}" values="{";".join(vals)}"/>')


def banner(theme):
    new_doc()
    P = THEMES[theme]
    W, H = 1200, 400
    s = [svg_open(W, H, "Aiman Younis — Senior Software Engineer",
                  "I build multi-agent AI systems. LangGraph, MCP, RAG and local LLMs. "
                  "Java/Spring, React, Python. ex-Amdocs, Pioneer Award, Israel.")]
    s.append(f'''<defs>
<clipPath id="card"><rect width="{W}" height="{H}" rx="24"/></clipPath>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="11" cy="11" r="1.15" fill="{P["grid"]}"/></pattern>
<radialGradient id="fade" cx="910" cy="200" r="470" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
<mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>
<radialGradient id="glow1"><stop offset="0" stop-color="{P["c1"]}" stop-opacity="{P["glow"]}"/><stop offset="1" stop-color="{P["c1"]}" stop-opacity="0"/></radialGradient>
<radialGradient id="glow2"><stop offset="0" stop-color="{P["c2"]}" stop-opacity="{P["glow"]}"/><stop offset="1" stop-color="{P["c2"]}" stop-opacity="0"/></radialGradient>
<linearGradient id="hub" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{P["c1"]}"/><stop offset="1" stop-color="{P["c2"]}"/></linearGradient>
<linearGradient id="acc" x1="64" y1="0" x2="90" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{P["c1"]}"/><stop offset="1" stop-color="{P["c2"]}"/></linearGradient>
</defs>''')
    s.append(f'<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="23.5" fill="{P["bg"]}" stroke="{P["border"]}" stroke-width="1.5"/>')
    s.append('<g clip-path="url(#card)">')
    s.append(f'<rect width="{W}" height="{H}" fill="url(#dots)" mask="url(#m)"/>')
    s.append('<circle cx="1015" cy="110" r="300" fill="url(#glow1)"/><circle cx="805" cy="360" r="280" fill="url(#glow2)"/>')

    for a, b in EDGES:
        (x1, y1), (x2, y2) = NODES[a], NODES[b]
        s.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{P["edge"]}" stroke-width="1.4"/>')

    for path_nodes, ck, begin in ROUTES:
        pts = [NODES[n] for n in path_nodes]
        length = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        k = min(length / SPEED / CYCLE, 0.92)
        d = "M" + "L".join(f"{x} {y}" for x, y in pts)
        col = P[ck]
        s.append(
            f'<g opacity="0"><circle r="10" fill="{col}" opacity="0.22"/><circle r="4" fill="{col}"/>'
            f'<animateMotion path="{d}" dur="{CYCLE}s" begin="{begin}s" repeatCount="indefinite" '
            f'calcMode="linear" keyPoints="0;1;1" keyTimes="0;{k:.4f};1"/>'
            f'<animate attributeName="opacity" dur="{CYCLE}s" begin="{begin}s" repeatCount="indefinite" '
            f'values="0;1;1;0;0" keyTimes="0;0.03;{k - 0.03:.4f};{k:.4f};1"/></g>'
        )

    for i, (nid, (x, y)) in enumerate(NODES.items()):
        if nid.startswith("h"):
            b = "0s" if nid == "h1" else "1.5s"
            s.append(
                f'<circle cx="{x}" cy="{y}" r="18" fill="none" stroke="{P["c1"]}" stroke-width="1.5" opacity="0">'
                f'<animate attributeName="r" values="16;30" dur="3s" begin="{b}" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0.55;0" dur="3s" begin="{b}" repeatCount="indefinite"/></circle>'
                f'<circle cx="{x}" cy="{y}" r="17" fill="{P["bg"]}" stroke="url(#hub)" stroke-width="2.2"/>'
                f'<circle cx="{x}" cy="{y}" r="8.5" fill="url(#hub)"/>'
            )
        else:
            col = P["c1"] if i % 2 else P["c2"]
            s.append(f'<circle cx="{x}" cy="{y}" r="7.5" fill="{P["bg2"]}" stroke="{col}" stroke-width="2"/>'
                     f'<circle cx="{x}" cy="{y}" r="2.6" fill="{col}"/>')
    for nid, (label, dx, dy) in LABELS.items():
        x, y = NODES[nid]
        m, _ = T("m500", label, 15, x + dx, y + dy, P["muted"], tracking=0.3, anchor="middle")
        s.append(m)
    s.append("</g>")

    X = 64
    lm, _ = T("m600", "SENIOR SOFTWARE ENGINEER", 19, X + 24, 104, P["c1"], tracking=2.8)
    s.append(
        f'<circle cx="{X + 6}" cy="97" r="5.5" fill="{P["c3"]}"/>'
        f'<circle cx="{X + 6}" cy="97" r="5.5" fill="none" stroke="{P["c3"]}" stroke-width="1.6">'
        f'<animate attributeName="r" values="5.5;14" dur="2s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0.7;0" dur="2s" repeatCount="indefinite"/></circle>' + lm
    )
    m, _ = T("s800", "Aiman Younis", 78, X - 3, 188, P["text"], tracking=-1.7)
    s.append(m)

    size, mono = 26, F["m500"]
    pd, pw = F["m700"].d(">", size, X, 246)
    s.append(f'<path d="{pd}" fill="url(#acc)"/>')
    tx = X + pw + 14
    events, total = typing_timeline(PHRASES, mono, size)
    for i, phrase in enumerate(PHRASES):
        pm, _ = mono.run(DOC, phrase, size, tx, 246, P["text2"])
        pairs = [(t, w + 1 if w > 0 else 0) for (t, pi, w) in events if pi == i]
        s.append(f'<clipPath id="tc{i}"><rect x="{num(tx - 1)}" y="212" height="46" width="0">'
                 f'{anim_discrete("width", pairs, total, 0)}</rect></clipPath>')
        s.append(f'<g clip-path="url(#tc{i})">{pm}</g>')
    caret = [(t, tx + w + 3) for (t, _, w) in events]
    s.append(
        f'<rect x="{num(tx + 3)}" y="223" width="13" height="29" rx="2" fill="{P["c1"]}">'
        f'{anim_discrete("x", caret, total, tx + 3)}'
        f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1.05s" repeatCount="indefinite"/></rect>'
    )

    cx = X
    for text, dot in (("ex-Amdocs", P["c1"]), ("Pioneer Award", P["c2"]), ("Israel", P["c3"])):
        c, w = chip(cx, 280, text, P, size=18, h=40, padx=16, dot=dot)
        s.append(c)
        cx += w + 12
    return close(s)


# ---------------------------------------------------------------- impact tiles
def trophy(x, y, sz, stroke):
    k = sz / 56
    X = lambda a: num(x + a * k)
    Y = lambda b: num(y + b * k)
    p = lambda a, b: f"{X(a)} {Y(b)}"
    return (f'<g fill="none" stroke="{stroke}" stroke-width="{num(3.4 * k)}" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M{p(16, 6)}H{X(40)}V{Y(24)}C{p(40, 32)} {p(34, 38)} {p(28, 38)}C{p(22, 38)} {p(16, 32)} {p(16, 24)}Z"/>'
            f'<path d="M{p(16, 12)}H{X(8)}V{Y(16)}C{p(8, 22)} {p(12, 26)} {p(17, 27)}"/>'
            f'<path d="M{p(40, 12)}H{X(48)}V{Y(16)}C{p(48, 22)} {p(44, 26)} {p(39, 27)}"/>'
            f'<path d="M{p(28, 38)}V{Y(46)}M{p(19, 50)}H{X(37)}"/></g>')


def bolt(x, y, sz, stroke):
    k = sz / 56
    pts = [(31, 4), (12, 31), (26, 31), (23, 52), (44, 22), (30, 22), (31, 4)]
    d = "M" + "L".join(f"{num(x + a * k)} {num(y + b * k)}" for a, b in pts)
    return (f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{num(3.4 * k)}" '
            f'stroke-linejoin="round" stroke-linecap="round"/>')


def tiles(theme):
    new_doc()
    P = THEMES[theme]
    W, H, gap = 1200, 236, 24
    tw = (W - 2 * gap) / 3
    s = [svg_open(W, H, "Impact at Amdocs",
                  "HAR-tool: 96% fewer production incidents, from about 500 to about 20 a week. "
                  "Pioneer Award for a multi-agent system built with LangGraph and FastMCP. "
                  "Escalation point for critical production issues.")]
    s.append(f'<defs>{grad_defs(P)}<radialGradient id="gl"><stop offset="0" stop-color="{P["c1"]}" '
             f'stop-opacity="{P["cardglow"]}"/><stop offset="1" stop-color="{P["c1"]}" stop-opacity="0"/></radialGradient></defs>')
    items = [
        ("IMPACT · HAR-TOOL", "num", "96%", "fewer prod incidents", "~500 → ~20 a week"),
        ("RECOGNITION", "trophy", None, "Pioneer Award", "LangGraph + FastMCP agents"),
        ("OWNERSHIP", "bolt", None, "Escalation point", "for critical prod issues"),
    ]
    for i, (label, kind, big, title, sub) in enumerate(items):
        x = i * (tw + gap)
        s.append(f'<clipPath id="c{i}"><rect x="{num(x)}" y="0" width="{num(tw)}" height="{H}" rx="18"/></clipPath>')
        s.append(f'<rect x="{num(x + 0.75)}" y="0.75" width="{num(tw - 1.5)}" height="{H - 1.5}" rx="17.5" '
                 f'fill="{P["bg"]}" stroke="{P["border"]}" stroke-width="1.5"/>')
        s.append(f'<g clip-path="url(#c{i})"><circle cx="{num(x + tw - 30)}" cy="20" r="180" fill="url(#gl)"/>'
                 f'<rect x="{num(x)}" y="0" width="{num(tw)}" height="3" fill="url(#gr)"/></g>')
        px = x + 30
        m, _ = T("m600", label, 15, px, 46, P["c1"], tracking=2)
        s.append(m)
        gid = f"hg{i}"
        s.append(f'<linearGradient id="{gid}" x1="{num(px)}" y1="0" x2="{num(px + 120)}" y2="0" gradientUnits="userSpaceOnUse">'
                 f'<stop offset="0" stop-color="{P["c1"]}"/><stop offset="1" stop-color="{P["c2"]}"/></linearGradient>')
        if kind == "num":
            d, _ = F["s800"].d(big, 70, px - 3, 128, tracking=-1.8)
            s.append(f'<path d="{d}" fill="url(#{gid})"/>')
        elif kind == "trophy":
            s.append(trophy(px - 4, 70, 62, f"url(#{gid})"))
        else:
            s.append(bolt(px - 4, 70, 62, f"url(#{gid})"))
        m, _ = T("s700", title, 26, px, 172, P["text"], tracking=-0.3)
        s.append(m)
        r, _ = rich(F["m400"], sub, 17, px, 206, P["muted"], doc=DOC)
        s.append(r)
    return close(s)


# ---------------------------------------------------------------- stack
STACK = [
    ("AI & AGENTS", "c1", ["LangGraph", "LangChain", "MCP / FastMCP", "Ollama", "RAG", "GraphRAG", "AutoGen"]),
    ("BACKEND", "c2", ["Java", "Spring Boot", "Python", "Node.js", "Microservices"]),
    ("FRONTEND", "c3", ["React", "Redux", "Next.js", "TypeScript"]),
    ("DATA & INFRA", "c1", ["PostgreSQL", "MongoDB", "Couchbase", "ELK / Filebeat", "Docker", "Kubernetes", "AWS"]),
]


def stack(theme):
    new_doc()
    P = THEMES[theme]
    W, x0, x1, ch, cg, lg, size = 1200, 232, 1168, 38, 10, 12, 17
    rows, y = [], 30
    for label, ck, items in STACK:
        lines, cur, cx = [], [], x0
        for it in items:
            w = chip_width(it, size=size, padx=15)
            if cur and cx + w > x1:
                lines.append(cur)
                cur, cx = [], x0
            cur.append(it)
            cx += w + cg
        lines.append(cur)
        rows.append((label, ck, lines, y))
        y += len(lines) * ch + (len(lines) - 1) * lg + 34
    H = int(y - 34 + 30)
    s = [svg_open(W, H, "Tech stack", "; ".join(f"{k.title()}: {', '.join(v)}" for k, _, v in STACK))]
    s += frame(P, W, H, W - 60, H, 320, "c1")
    for r, (label, ck, lines, y) in enumerate(rows):
        m, _ = T("m600", label, 15.5, 34, y + ch / 2 + 5.5, P[ck], tracking=2)
        s.append(m)
        for li, line in enumerate(lines):
            cx, cy = x0, y + li * (ch + lg)
            for it in line:
                c, w = chip(cx, cy, it, P, size=size, h=ch, padx=15)
                s.append(c)
                cx += w + cg
        if r < len(rows) - 1:
            ly = y + len(lines) * ch + (len(lines) - 1) * lg + 17
            s.append(f'<line x1="34" y1="{ly}" x2="{W - 34}" y2="{ly}" stroke="{P["border"]}" '
                     f'stroke-width="1.2" stroke-dasharray="2 7"/>')
    return close(s)


# ---------------------------------------------------------------- project cards
def icon(kind, x, y, P):
    c1, c2, c3, fa = P["c1"], P["c2"], P["c3"], P["faint"]
    if kind == "search":
        return (f'<g fill="none" stroke-linecap="round" stroke-linejoin="round">'
                f'<rect x="{x + 4}" y="{y + 8}" width="30" height="38" rx="5" stroke="{fa}" stroke-width="2.2"/>'
                f'<path d="M{x + 11} {y + 19}h16M{x + 11} {y + 27}h11" stroke="{fa}" stroke-width="2.2"/>'
                f'<circle cx="{x + 34}" cy="{y + 32}" r="12" fill="{P["bg"]}" stroke="{c1}" stroke-width="2.8"/>'
                f'<path d="M{x + 43} {y + 41}l9 9" stroke="{c1}" stroke-width="3.2"/>'
                f'<path d="M{x + 28.5} {y + 32}l4 4 7-8" stroke="{c3}" stroke-width="2.8"/></g>')
    if kind == "graph":
        pts = [(x + 28 + 20 * math.cos(math.radians(a)), y + 28 + 20 * math.sin(math.radians(a)))
               for a in range(-90, 270, 72)]
        lines = "".join(f'<line x1="{num(x + 28)}" y1="{num(y + 28)}" x2="{num(px)}" y2="{num(py)}" stroke="{fa}" stroke-width="1.8"/>'
                        for px, py in pts)
        ring = "".join(f'<line x1="{num(pts[i][0])}" y1="{num(pts[i][1])}" x2="{num(pts[(i + 1) % 5][0])}" '
                       f'y2="{num(pts[(i + 1) % 5][1])}" stroke="{fa}" stroke-width="1.8"/>' for i in range(5))
        nodes = "".join(f'<circle cx="{num(px)}" cy="{num(py)}" r="4.8" fill="{P["bg"]}" stroke="{c1 if i % 2 else c2}" stroke-width="2.2"/>'
                        for i, (px, py) in enumerate(pts))
        return lines + ring + nodes + f'<circle cx="{x + 28}" cy="{y + 28}" r="6.5" fill="{c1}"/>'
    if kind == "loop":
        r, cx, cy = 19, x + 28, y + 28
        a0, a1 = math.radians(-60), math.radians(240)
        sx, sy = cx + r * math.cos(a0), cy + r * math.sin(a0)
        ex, ey = cx + r * math.cos(a1), cy + r * math.sin(a1)
        dots = "".join(f'<circle cx="{num(cx + r * math.cos(math.radians(a)))}" cy="{num(cy + r * math.sin(math.radians(a)))}" '
                       f'r="4.6" fill="{P["bg"]}" stroke="{col}" stroke-width="2.2"/>'
                       for a, col in ((30, c1), (150, c2), (270, c3)))
        return (f'<path d="M{num(sx)} {num(sy)}A{r} {r} 0 1 1 {num(ex)} {num(ey)}" fill="none" stroke="{fa}" '
                f'stroke-width="2.2" stroke-linecap="round"/>'
                f'<path d="M{num(ex - 1)} {num(ey - 7)}L{num(ex)} {num(ey)}L{num(ex + 7)} {num(ey - 1)}" fill="none" '
                f'stroke="{fa}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>' + dots)
    if kind == "road":
        return (f'<g fill="none" stroke-linecap="round">'
                f'<path d="M{x + 20} {y + 6}L{x + 4} {y + 52}M{x + 36} {y + 6}L{x + 52} {y + 52}" stroke="{c1}" stroke-width="2.8"/>'
                f'<path d="M{x + 28} {y + 8}V{y + 50}" stroke="{fa}" stroke-width="2.6" stroke-dasharray="6 6">'
                f'<animate attributeName="stroke-dashoffset" values="12;0" dur="0.9s" repeatCount="indefinite"/></path>'
                f'<rect x="{x + 21}" y="{y + 34}" width="14" height="18" rx="4" fill="{c2}" stroke="none"/></g>')
    return ""


def text_block(s, P, spec, x, maxw, title_max=30):
    m, _ = T("m600", spec["label"], 14, x, 48, P["c1"], tracking=1.9)
    s.append(m)
    size = title_max
    while F["s700"].width(spec["title"], size, -0.4) > maxw and size > 20:
        size -= 0.5
    m, _ = T("s700", spec["title"], size, x, 95, P["text"], tracking=-0.4)
    s.append(m)
    m, _ = T("m400", spec["repo"], 14.5, x, 123, P["muted"])
    s.append(m)
    y = 163
    lines = wrap(F["s400"], spec["desc"], 19, maxw)
    if len(lines) > 4 or len(lines[-1].split()) < 2:
        print(f"  ! layout warning: {spec['title']}: {len(lines)} lines, last={lines[-1]!r}")
    for line in lines:
        m, _ = T("s400", line, 19, x, y, P["text2"])
        s.append(m)
        y += 27
    return y


def chips_row(s, P, x, y, items):
    for t in items:
        c, w = chip(x, y, t, P, size=15, h=32, padx=13)
        s.append(c)
        x += w + 9


def card(theme, spec):
    new_doc()
    P = THEMES[theme]
    W, H = 520, 330
    s = [svg_open(W, H, spec["title"], spec["desc"])] + frame(P, W, H, W - 40, 10, 240)
    s.append(f'<g transform="translate({W - 28 - 50} 18) scale(0.9)">{icon(spec["icon"], 0, 0, P)}</g>')
    text_block(s, P, spec, 28, W - 56)
    chips_row(s, P, 28, H - 26 - 32, spec["chips"])
    return close(s)


def flagship(theme, spec):
    new_doc()
    P = THEMES[theme]
    W, H = 1050, 330
    s = [svg_open(W, H, spec["title"], spec["desc"])] + frame(P, W, H, W - 40, 10, 300)
    text_block(s, P, spec, 32, 486, title_max=31)
    chips_row(s, P, 32, H - 26 - 32, spec["chips"])

    cy = [96, 165, 234]
    sup = (566, 141, 110, 48)
    res = [(700, c - 20, 108, 40) for c in cy]
    mcp = (832, 137, 70, 56)
    tools = [(926, c - 17, 100, 34) for c in cy]

    def mid(r, side):
        x, y, w, h = r
        return (x + w, y + h / 2) if side == "r" else (x, y + h / 2)

    def curve(a, b):
        mx = (a[0] + b[0]) / 2
        return f"C{num(mx)} {num(a[1])} {num(mx)} {num(b[1])} {num(b[0])} {num(b[1])}"

    routes = []
    for i in range(3):
        a, b = mid(sup, "r"), mid(res[i], "l")
        c, dm = mid(res[i], "r"), mid(mcp, "l")
        e, f = mid(mcp, "r"), mid(tools[i], "l")
        for p0, p1 in ((a, b), (c, dm), (e, f)):
            s.append(f'<path d="M{num(p0[0])} {num(p0[1])}{curve(p0, p1)}" fill="none" stroke="{P["edge"]}" stroke-width="1.6"/>')
        routes.append(f"M{num(a[0])} {num(a[1])}{curve(a, b)}L{num(c[0])} {num(c[1])}{curve(c, dm)}"
                      f"L{num(e[0])} {num(e[1])}{curve(e, f)}")
    TC = 4.8
    for i, d in enumerate(routes):
        for col, begin, kp in ((P["c1"], i * 0.45, "0;1;1"), (P["c2"], i * 0.45 + 2.3, "1;0;0")):
            s.append(
                f'<g opacity="0"><circle r="9" fill="{col}" opacity="0.22"/><circle r="3.8" fill="{col}"/>'
                f'<animateMotion path="{d}" dur="{TC}s" begin="{num(begin)}s" repeatCount="indefinite" calcMode="linear" '
                f'keyPoints="{kp}" keyTimes="0;0.42;1"/>'
                f'<animate attributeName="opacity" dur="{TC}s" begin="{num(begin)}s" repeatCount="indefinite" '
                f'values="0;1;1;0;0" keyTimes="0;0.04;0.38;0.42;1"/></g>'
            )

    def box(r, label, strong=False, rx=10, size=15):
        x, y, w, h = r
        out = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{P["bg2"]}" '
               f'stroke="{"url(#gr)" if strong else P["chipb"]}" stroke-width="{2 if strong else 1.4}"/>')
        m, _ = T("m600" if strong else "m500", label, size, x + w / 2, y + h / 2 + size * 0.36,
                 P["text"] if strong else P["text2"], anchor="middle")
        return out + m

    s.append(box(sup, "supervisor", strong=True))
    for r in res:
        s.append(box(r, "researcher"))
    s.append(box(mcp, "MCP", strong=True, size=17))
    for r, n in zip(tools, ["perforce", "jira", "confluence"]):
        s.append(box(r, n, rx=17, size=14.5))
    for label, cx, cy_ in (("parallel agents", 754, 52), ("sources", 976, 52), ("one server", 867, 218)):
        m, _ = T("m500", label, 13.5, cx, cy_, P["faint"], tracking=0.4, anchor="middle")
        s.append(m)
    return close(s)


CARDS = {
    "enterprise-multi-agent-research": dict(
        label="FLAGSHIP · MULTI-AGENT · MCP",
        title="Enterprise Multi-Agent Research",
        repo="aimanyounises1/enterprise-multi-agent-research",
        desc="A supervisor agent splits the question, researcher agents work in parallel, and one MCP "
             "server gives them Perforce, JIRA and Confluence. Same idea as my Pioneer Award project at Amdocs.",
        chips=["LangGraph", "FastMCP", "Ollama", "Python"],
    ),
    "ollama-deep-researcher": dict(
        label="RAG · SELF-CHECKING", icon="search",
        title="Ollama Deep Researcher",
        repo="aimanyounises1/ollama-deep-researcher",
        desc="Research assistant on local models. Pulls from Jira, Confluence, Perforce and the web, uses "
             "hybrid search (BM25 + FAISS), and fact-checks its answer before replying.",
        chips=["LangGraph", "Ollama", "FAISS", "Next.js"],
    ),
    "AlphaAI": dict(
        label="GRAPH RAG · OFFLINE", icon="graph",
        title="AlphaAI",
        repo="aimanyounises1/AlphaAI",
        desc="Multi-agent RAG that runs fully offline. GraphRAG builds a knowledge graph from your docs "
             "and AutoGen agents query it with local Ollama models.",
        chips=["GraphRAG", "AutoGen", "Ollama", "Docker"],
    ),
    "LangChainTutorial": dict(
        label="AGENT PATTERNS", icon="loop",
        title="LangChain & LangGraph Tutorial",
        repo="aimanyounises1/LangChainTutorial",
        desc="Runnable examples of the core agent patterns: ReAct, Reflexion, multi-agent deep research, "
             "RAG with Pinecone and LCEL chains.",
        chips=["LangGraph", "LangChain", "Pinecone", "Ollama"],
    ),
    "FinalProject": dict(
        label="COMPUTER VISION · B.SC. PROJECT", icon="road",
        title="Autonomous RC Car",
        repo="aimanyounises1/FinalProject",
        desc="Our B.Sc. final project: a self-driving RC car. OpenCV finds the lanes, YOLOv5 on Android "
             "reads road signs, and an ESP32 steers.",
        chips=["YOLOv5", "OpenCV", "TF Lite", "ESP32"],
    ),
}


def main():
    for theme in THEMES:
        files = {f"banner-{theme}.svg": banner(theme), f"impact-{theme}.svg": tiles(theme),
                 f"stack-{theme}.svg": stack(theme)}
        for repo, spec in CARDS.items():
            fn = flagship if repo == "enterprise-multi-agent-research" else card
            files[f"card-{repo}-{theme}.svg"] = fn(theme, spec)
        for name, content in files.items():
            with open(os.path.join(OUT, name), "w") as fh:
                fh.write(content)
            print(f"{name:52s} {len(content) / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
