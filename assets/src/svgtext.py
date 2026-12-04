"""Text-to-path helpers: shape with HarfBuzz, draw outlines with fontTools.

Text is converted to SVG paths so the profile graphics render identically on
every OS (SVGs embedded as <img> cannot load web fonts).
"""
import io
import os
import html

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FS = os.environ.get("FONTS_DIR", "node_modules/@fontsource")


def num(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def num1(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def esc(s):
    return html.escape(s, quote=True)


class Doc:
    """Per-SVG glyph registry: each glyph outline is stored once in <defs> and placed with <use>."""

    def __init__(self):
        self.glyphs = {}

    def gid(self, font, name):
        key = (id(font), name)
        if key not in self.glyphs:
            pen = SVGPathPen(font.gs, ntos=lambda v: str(int(round(v))))
            font.gs[name].draw(pen)
            self.glyphs[key] = (f"gly{len(self.glyphs)}", pen.getCommands())
        return self.glyphs[key]

    def defs(self):
        return "<defs>" + "".join(f'<path id="{i}" d="{d}"/>' for i, d in self.glyphs.values() if d) + "</defs>"


class Font:
    def __init__(self, path, features=None):
        f = TTFont(path)
        f.flavor = None
        b = io.BytesIO()
        f.save(b)
        data = b.getvalue()
        self.tt = TTFont(io.BytesIO(data))
        self.upem = self.tt["head"].unitsPerEm
        self.gs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.hb = hb.Font(hb.Face(hb.Blob(data)))
        self.features = features or {"kern": True, "liga": True, "calt": True}

    def shape(self, text, size, tracking=0.0):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, self.features)
        s = size / self.upem
        x = 0.0
        out = []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            name = self.order[info.codepoint]
            if name == ".notdef":
                raise ValueError(f"missing glyph for {text!r}")
            out.append((name, x + pos.x_offset * s, pos.y_offset * s, info.cluster))
            x += pos.x_advance * s + tracking
        width = x - tracking if out else 0.0
        return out, width

    def width(self, text, size, tracking=0.0):
        return self.shape(text, size, tracking)[1]

    def d(self, text, size, x, y, tracking=0.0, anchor="start"):
        glyphs, w = self.shape(text, size, tracking)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        pen = SVGPathPen(self.gs, ntos=num1)
        s = size / self.upem
        for name, gx, gy, _ in glyphs:
            self.gs[name].draw(TransformPen(pen, (s, 0, 0, -s, x + gx, y - gy)))
        return pen.getCommands(), w

    def run(self, doc, text, size, x, y, fill, tracking=0.0, anchor="start"):
        """Text as <use> references to shared glyph outlines (much smaller than inline paths)."""
        glyphs, w = self.shape(text, size, tracking)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        s = size / self.upem
        uses = []
        for name, gx, gy, _ in glyphs:
            gid, d = doc.gid(self, name)
            if not d:
                continue
            ux = int(round(gx / s))
            uy = int(round(-gy / s))
            uses.append(f'<use href="#{gid}" x="{ux}"' + (f' y="{uy}"' if uy else "") + "/>")
        markup = (f'<g fill="{fill}" transform="translate({num(x)} {num(y)}) scale({s:.6f} {-s:.6f})">'
                  + "".join(uses) + "</g>")
        return markup, w

    def stops(self, text, size, tracking=0.0):
        """x offset after each character (one glyph per char; ligatures off)."""
        glyphs, w = self.shape(text, size, tracking)
        assert len(glyphs) == len(text), "typing text must map 1:1 to glyphs"
        xs = [0.0]
        for i in range(1, len(glyphs)):
            xs.append(glyphs[i][1])
        xs.append(w)
        return xs


def load():
    inter = lambda w: Font(f"{FS}/inter/files/inter-latin-{w}-normal.woff2")
    mono = lambda w: Font(
        f"{FS}/jetbrains-mono/files/jetbrains-mono-latin-{w}-normal.woff2",
        features={"kern": True, "liga": False, "calt": False},
    )
    return {
        "s400": inter(400), "s500": inter(500), "s600": inter(600),
        "s700": inter(700), "s800": inter(800),
        "m400": mono(400), "m500": mono(500), "m600": mono(600), "m700": mono(700),
    }


def wrap(font, text, size, maxw):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if font.width(trial, size) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


ARROW = "→"


def rich(font, text, size, x, y, fill, tracking=0.0, extra="", doc=None):
    """Render text where U+2192 is drawn as a vector arrow (not in the font subsets)."""
    parts = text.split(ARROW)
    out, cx = [], x
    aw = size * 0.95
    for i, part in enumerate(parts):
        if part:
            if doc is not None:
                m, w = font.run(doc, part, size, cx, y, fill, tracking)
                out.append(m)
            else:
                d, w = font.d(part, size, cx, y, tracking)
                out.append(f'<path d="{d}" fill="{fill}"{extra}/>')
            cx += w
        if i < len(parts) - 1:
            pad = size * 0.28
            ay = y - size * 0.33
            x0, x1 = cx + pad, cx + pad + aw
            hs = size * 0.26
            sw = num(size * 0.085)
            out.append(
                f'<path d="M{num(x0)} {num(ay)}H{num(x1)}M{num(x1 - hs)} {num(ay - hs)}'
                f'L{num(x1)} {num(ay)}L{num(x1 - hs)} {num(ay + hs)}" fill="none" stroke="{fill}" '
                f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"{extra}/>'
            )
            cx = x1 + pad
    return "".join(out), cx - x
