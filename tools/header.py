"""Build header-dark.svg and header-light.svg.

The night sky, ridges, moon and the little one come from the personal site's world.
The name is outlined from Archivo ExtraBold (SIL OFL), because an SVG shown through
<img> on GitHub cannot load web fonts.

Usage: python tools/header.py path/to/Archivo-800.ttf
(Archivo[wdth,wght].ttf from google/fonts, instanced with
 `fonttools varLib.instancer Archivo[wdth,wght].ttf wght=800 wdth=100`.)
Needs fonttools and uharfbuzz.
"""
import math
import random
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

W, H = 1200, 380
P = 4  # pixel size of the landscape art
NAME = "Tom Gringauz"
SIZE = 150  # font size of the name
LEFT = 64
BASE = 214  # baseline of the name
TRACK = -0.02  # letter-spacing in em, as on the site
LOOP = 12.0  # seconds, the little one's loop

THEMES = {
    "dark": dict(
        sky=["#0f1013", "#15161d", "#1d2431", "#3a4650"],
        ridges=["#3f3e4a", "#2f3743", "#232d35", "#161f23"],
        mist="#ffd7b3", mist_a=0.11,
        ink="#f2ede4",
        star="#ffebc4", star_a=0.63, sparkle="#fff6df",
        cloud="#ffe4be", cloud_a=0.19,
        orb="moon", orb_hi="#e9d3a5", orb_lo="#c9bd96", crater="#a89d7f", glow="#ffe7b8", glow_a=0.16,
        accent="#ff5a24", gold="#ffd23f", dim="#5a4a40", feet="#2a120a", eye="#fffaf2", pupil="#1a0b04",
        shadow="rgba(0,0,0,.35)", after_a=0.6, dust="#cdc7bc",
        grass="#4f6d55",
    ),
    "light": dict(
        sky=["#a98596", "#cf9590", "#e8a985", "#f6c595"],
        ridges=["#c48f8c", "#ad7f86", "#7a6374", "#3c4852"],
        mist="#ffe2c2", mist_a=0.22,
        ink="#1d1a16",
        star="#fff4dc", star_a=0.3, sparkle="#fff8ea",
        cloud="#fff0d8", cloud_a=0.36,
        orb="sun", orb_hi="#ffe2b0", orb_lo="#fcd2a1", crater=None, glow="#ffe7b8", glow_a=0.42,
        accent="#ec4c17", gold="#ffd23f", dim="#7a5a48", feet="#2a120a", eye="#fffaf2", pupil="#1a0b04",
        shadow="rgba(60,35,20,.25)", after_a=0.5, dust="#fff4e4",
        grass="#bab47b",
    ),
}


def f1(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


# ---------- the name, outlined ----------
def name_glyphs(font_path):
    blob = hb.Blob.from_file_path(font_path)
    font = hb.Font(hb.Face(blob))
    buf = hb.Buffer()
    buf.add_str(NAME)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": True, "liga": True})
    tt = TTFont(font_path)
    gs = tt.getGlyphSet()
    order = tt.getGlyphOrder()
    k = SIZE / tt["head"].unitsPerEm
    x = 0.0
    out = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = order[info.codepoint]
        ox = LEFT + (x + pos.x_offset) * k
        pen = SVGPathPen(gs, ntos=f1)
        gs[name].draw(TransformPen(pen, (k, 0, 0, -k, ox, BASE)))
        from fontTools.pens.boundsPen import BoundsPen
        bp = BoundsPen(gs)
        gs[name].draw(bp)
        b = bp.bounds
        box = None if b is None else (ox + b[0] * k, BASE - b[3] * k, ox + b[2] * k, BASE - b[1] * k)
        out.append((name, pen.getCommands(), box))
        x += pos.x_advance + TRACK * tt["head"].unitsPerEm
    return out


# ---------- landscape ----------
def ridge(rng, base, amp, freqs, trees=0):
    phases = [rng.random() * math.tau for _ in freqs]
    tops = []
    for x in range(0, W + P, P):
        y = base
        for (f, a), ph in zip(freqs, phases):
            y -= a * amp * math.sin(x * f + ph)
        tops.append(y)
    if trees:
        cx = rng.randint(0, 30)
        while cx < W + 40:
            th = rng.randint(14, trees)
            tw = th * 0.42
            for i, x in enumerate(range(0, W + P, P)):
                d = abs(x - cx)
                if d < tw:
                    tops[i] = min(tops[i], tops[i] - (th - d * th / tw) + 2)
            cx += rng.randint(10, 34)
    # quantize to pixel steps and draw a staircase
    q = [round(t / P) * P for t in tops]
    d = [f"M0 {H}"]
    for i, y in enumerate(q):
        x = i * P
        d.append(f"V{y}H{min(W, x + P)}")
    d.append(f"V{H}Z")
    return "".join(d)


def stars(rng, theme):
    plain, sparkles = [], []
    for _ in range(110):
        x = rng.randrange(0, W, 2)
        y = rng.randrange(6, 250, 2)
        s = 2 if rng.random() < 0.8 else 3
        a = round(0.25 + rng.random() * 0.75, 2)
        plain.append((x, y, s, a))
    for _ in range(9):
        sparkles.append((rng.randrange(24, W - 24, 2), rng.randrange(18, 190, 2)))
    return plain, sparkles


def disc_rows(cx, cy, r):
    rows = []
    y = -r
    while y < r:
        yc = y + P / 2
        half = math.sqrt(max(0, r * r - yc * yc))
        half = round(half / P) * P
        if half > 0:
            rows.append((cx - half, cy + y, 2 * half))
        y += P
    return rows


# ---------- the little one ----------
S = 2.2  # character scale (the site draws it at 20 x 17 units)
BW, BH = 20 * S, 17 * S


def rr(x, y, w, h, r, fill, extra=""):
    return f'<rect x="{f1(x)}" y="{f1(y)}" width="{f1(w)}" height="{f1(h)}" rx="{f1(r)}" fill="{fill}"{extra}/>'


def character(t):
    top = -3 * S - BH
    eye_y = -3 * S - BH * 0.62
    parts = []
    parts.append(f'<ellipse class="shadow" cx="0" cy="0.5" rx="{f1(11 * S)}" ry="{f1(2.2 * S)}" fill="{t["shadow"]}"/>')
    parts.append('<g class="sq">')
    for side in (-1, 1):
        parts.append(rr(side * 5 * S - 3.2 * S, -3.4 * S, 6.4 * S, 3.6 * S, 1.6 * S, t["feet"]))
    parts.append('<g class="ant">')
    parts.append(f'<path d="M0 {f1(top + 1)}Q0 {f1(top - 4 * S)} 0 {f1(top - 8 * S)}" stroke="{t["feet"]}" stroke-width="{f1(1.6 * S)}" stroke-linecap="round" fill="none"/>')
    parts.append(f'<circle class="halo" cx="0" cy="{f1(top - 8 * S)}" r="{f1(5.5 * S)}" fill="{t["gold"]}" fill-opacity=".25"/>')
    parts.append(f'<circle class="ring" cx="0" cy="{f1(top - 8 * S)}" r="{f1(4 * S)}" fill="none" stroke="{t["gold"]}" stroke-width="2"/>')
    parts.append(f'<circle class="bulb" cx="0" cy="{f1(top - 8 * S)}" r="{f1(2.4 * S)}" fill="{t["gold"]}"/>')
    parts.append("</g>")
    parts.append(rr(-BW / 2, top, BW, BH, 6 * S, t["accent"]))
    parts.append(rr(-BW / 2, -3 * S - BH * 0.32, BW, BH * 0.32, min(5 * S, BH * 0.16), "rgba(0,0,0,.18)"))
    parts.append('<g class="look"><g class="blink">')
    for side in (-1, 1):
        ex = side * 4.6 * S
        parts.append(f'<ellipse cx="{f1(ex)}" cy="{f1(eye_y)}" rx="{f1(2.6 * S)}" ry="{f1(3.1 * S)}" fill="{t["eye"]}"/>')
    parts.append('<g class="pupils">')
    for side in (-1, 1):
        ex = side * 4.6 * S
        parts.append(f'<ellipse cx="{f1(ex)}" cy="{f1(eye_y)}" rx="{f1(1.35 * S)}" ry="{f1(1.9 * S)}" fill="{t["pupil"]}"/>')
    parts.append("</g></g></g>")
    parts.append("</g>")
    return "".join(parts)


def silhouette(t):
    top = -3 * S - BH
    return rr(-BW / 2, top, BW, BH, 6 * S, t["accent"])


# ---------- the loop ----------
def pct(sec):
    v = f"{sec / LOOP * 100:.2f}"
    if "." in v:
        v = v.rstrip("0").rstrip(".")
    return v + "%"


UP = "cubic-bezier(.33,.66,.66,1)"  # ease-out quad: rising
DOWN = "cubic-bezier(.33,0,.66,.33)"  # ease-in quad: falling
LIN = "linear"
STEP = "cubic-bezier(.4,0,.2,1)"


def keyframes(name, frames, prop):
    """frames: list of (sec, value, timing-to-next)."""
    out = [f"@keyframes {name}{{"]
    for sec, val, tf in frames:
        tfs = f"animation-timing-function:{tf};" if tf else ""
        out.append(f"{pct(sec)}{{{prop(val)};{tfs}}}")
    out.append("}")
    return "".join(out)


def build(font_path, theme_name):
    t = THEMES[theme_name]
    rng = random.Random(10)
    glyphs = name_glyphs(font_path)
    boxes = {}
    for i, (g, _, box) in enumerate(glyphs):
        if box:
            boxes.setdefault(g, box)

    # where the little one stands: the bar of the T, the top of the G, the top of the u
    def stand(g, frac=0.5, inset=0):
        x0, y0, x1, _ = boxes[g]
        return (x0 + (x1 - x0) * frac, y0 + inset)

    xT, yT = stand("T", 0.42)
    xG, yG = stand("G", 0.5, 2)
    xU, yU = stand("u", 0.5)
    yU += 2  # the u's shoulders are slightly rounded

    # (sec, value, timing)
    X = [(0, xT, LIN), (2.12, xT, LIN), (2.77, xG, LIN), (4.62, xG, "cubic-bezier(.2,.8,.4,1)"), (4.88, xU, LIN),
         (7.72, xU, LIN), (8.35, xG, LIN), (9.5, xG, LIN), (10.15, xT, LIN), (12, xT, None)]
    ap1 = min(yT, yG) - 64
    ap2 = min(yU, yG) - 58
    Y = [(0, yT, LIN), (2.12, yT, UP), (2.44, ap1, DOWN), (2.77, yG, LIN), (4.62, yG, LIN), (4.88, yG, DOWN),
         (5.12, yU, LIN), (7.72, yU, UP), (8.04, ap2, DOWN), (8.35, yG, LIN), (9.5, yG, UP), (9.82, ap1, DOWN),
         (10.15, yT, LIN), (12, yT, None)]
    SQ = [(0, (1, 1), None), (2.0, (1, 1), STEP), (2.12, (1.16, .8), STEP), (2.26, (.86, 1.16), STEP), (2.44, (1, 1), None),
          (2.77, (1, 1), STEP), (2.83, (1.22, .76), STEP), (2.98, (1, 1), None),
          (4.5, (1, 1), STEP), (4.58, (.9, 1.08), STEP), (4.62, (1.32, .74), None), (4.88, (1.32, .74), STEP), (4.95, (.9, 1.12), None),
          (5.12, (.9, 1.12), STEP), (5.18, (1.22, .76), STEP), (5.32, (1, 1), None),
          (7.6, (1, 1), STEP), (7.72, (1.16, .8), STEP), (7.86, (.86, 1.16), STEP), (8.04, (1, 1), None),
          (8.35, (1, 1), STEP), (8.41, (1.22, .76), STEP), (8.55, (1, 1), None),
          (9.38, (1, 1), STEP), (9.5, (1.16, .8), STEP), (9.64, (.86, 1.16), STEP), (9.82, (1, 1), None),
          (10.15, (1, 1), STEP), (10.21, (1.22, .76), STEP), (10.35, (1, 1), None), (12, (1, 1), None)]
    # facing: right, then turns left on the u, back right on the T
    LOOK = [(0, 1, None), (6.55, 1, STEP), (6.65, -1, None), (11.3, -1, STEP), (11.4, 1, None), (12, 1, None)]
    BLINK = []
    for b in (1.1, 3.9, 6.1, 11.0):
        BLINK += [(b, 1, STEP), (b + 0.06, 0.1, STEP), (b + 0.13, 1, None)]
    BLINK = [(0, 1, None)] + BLINK + [(12, 1, None)]
    # antenna: trails behind on takeoff and the dash, springs on landing
    ANT = [(0, 0, None)]
    for (t0, land, d) in ((2.12, 2.77, 1), (7.72, 8.35, -1), (9.5, 10.15, -1)):
        ANT += [(t0, 0, STEP), (t0 + 0.12, -18 * d, STEP), (land - 0.05, -8 * d, STEP), (land + 0.06, 22 * d, STEP),
                (land + 0.22, -10 * d, STEP), (land + 0.4, 4 * d, STEP), (land + 0.55, 0, None)]
    ANT += [(4.6, 0, STEP), (4.64, -38, None), (4.88, -38, STEP), (5.12, -14, STEP), (5.2, 20, STEP), (5.36, -9, STEP), (5.52, 3, STEP), (5.7, 0, None)]
    ANT.sort(key=lambda f: f[0])
    ANT.append((12, 0, None))
    SHADOW = [(0, 1, None), (2.12, 1, None), (2.13, 0, None), (2.76, 0, None), (2.77, 1, None), (4.62, 1, None), (4.63, 0, None),
              (5.11, 0, None), (5.12, 1, None), (7.72, 1, None), (7.73, 0, None), (8.34, 0, None), (8.35, 1, None),
              (9.5, 1, None), (9.51, 0, None), (10.14, 0, None), (10.15, 1, None), (12, 1, None)]
    # the dash spends the bulb; touching ground refills it
    BULB = [(0, t["gold"], None), (4.62, t["gold"], None), (4.63, t["dim"], None), (5.11, t["dim"], None), (5.12, t["gold"], None), (12, t["gold"], None)]
    HALO = [(0, .25, None), (4.62, .25, None), (4.63, 0, None), (5.11, 0, None), (5.12, .25, None), (12, .25, None)]
    RING = [(0, (0, .6), None), (5.11, (0, .6), None), (5.12, (1, .6), "ease-out"), (5.6, (0, 1.9), None), (12, (0, 1.9), None)]

    css = []
    css.append(keyframes("px", X, lambda v: f"transform:translateX({f1(v)}px)"))
    css.append(keyframes("py", Y, lambda v: f"transform:translateY({f1(v)}px)"))
    css.append(keyframes("sq", SQ, lambda v: f"transform:scale({v[0]},{v[1]})"))
    css.append(keyframes("look", LOOK, lambda v: f"transform:translateX({f1(v * 1.6 * S)}px)"))
    css.append(keyframes("pupils", LOOK, lambda v: f"transform:translateX({f1(v * 1.0 * S)}px)"))
    css.append(keyframes("blink", BLINK, lambda v: f"transform:scaleY({v})"))
    css.append(keyframes("ant", ANT, lambda v: f"transform:rotate({v}deg)"))
    css.append(keyframes("shadow", SHADOW, lambda v: f"opacity:{v}"))
    css.append(keyframes("bulb", BULB, lambda v: f"fill:{v}"))
    css.append(keyframes("halo", HALO, lambda v: f"opacity:{v / .25:.2f}"))
    css.append(keyframes("ring", RING, lambda v: f"opacity:{v[0]};transform:scale({v[1]})"))

    css.append(
        f".px{{animation:px {LOOP}s infinite}}"
        f".py{{animation:py {LOOP}s infinite}}"
        f".sq{{animation:sq {LOOP}s infinite;transform-box:fill-box;transform-origin:50% 100%}}"
        f".look{{animation:look {LOOP}s infinite}}"
        f".pupils{{animation:pupils {LOOP}s infinite}}"
        f".blink{{animation:blink {LOOP}s infinite;transform-box:fill-box;transform-origin:center}}"
        f".ant{{animation:ant {LOOP}s infinite;transform-box:fill-box;transform-origin:50% 100%}}"
        f".shadow{{animation:shadow {LOOP}s infinite}}"
        f".bulb{{animation:bulb {LOOP}s infinite}}"
        f".halo{{animation:halo {LOOP}s infinite}}"
        f".ring{{animation:ring {LOOP}s infinite;transform-box:fill-box;transform-origin:center;opacity:0}}"
    )

    # afterimages along the dash
    after = []
    for i, fr in enumerate((0.18, 0.42, 0.66)):
        ax = xG + (xU - xG) * fr
        t0 = 4.62 + 0.26 * fr
        css.append(keyframes(f"af{i}", [(0, 0, None), (t0 - 0.01, 0, None), (t0, t["after_a"], "ease-in"), (t0 + 0.34, 0, None), (12, 0, None)], lambda v: f"opacity:{v}"))
        css.append(f".af{i}{{animation:af{i} {LOOP}s infinite;opacity:0}}")
        after.append(f'<g class="af{i}" transform="translate({f1(ax)} {f1(yG)}) scale(1.18 .84)">{silhouette(t)}</g>')

    # dust on each landing
    dust = []
    for i, (lx, ly, tl) in enumerate(((xG, yG, 2.77), (xU, yU, 5.12), (xG, yG, 8.35), (xT, yT, 10.15))):
        for side in (-1, 1):
            for j, (dx, dy, sz) in enumerate(((16, -5, 4), (26, -2, 3))):
                cls = f"d{i}{'l' if side < 0 else 'r'}{j}"
                frames = [(0, (0, 0, 0), None), (tl - 0.01, (0, 0, 0), None), (tl, (1, 0, 0), "ease-out"),
                          (tl + 0.38, (0, side * dx, dy), None), (12, (0, side * dx, dy), None)]
                css.append(keyframes(cls, frames, lambda v: f"opacity:{v[0]};transform:translate({v[1]}px,{v[2]}px)"))
                css.append(f".{cls}{{animation:{cls} {LOOP}s infinite;opacity:0}}")
                bx = lx + side * (12 + j * 5) - sz / 2
                dust.append(f'<rect class="{cls}" x="{f1(bx)}" y="{f1(ly - sz - 1)}" width="{sz}" height="{sz}" fill="{t["dust"]}"/>')

    # stars, sparkles, clouds
    plain, sparkles = stars(rng, t)
    star_svg = []
    tw = []
    for i, (x, y, s, a) in enumerate(plain):
        if i % 7 == 0:
            dur = 3 + (i % 5)
            css.append(f".t{i}{{animation:tw {dur}s {-(i % 11) * 0.37:.2f}s infinite ease-in-out}}")
            star_svg.append(f'<rect class="t{i}" x="{x}" y="{y}" width="{s}" height="{s}" fill="{t["star"]}" fill-opacity="{a * t["star_a"]:.2f}"/>')
        else:
            star_svg.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{t["star"]}" fill-opacity="{a * t["star_a"]:.2f}"/>')
    css.append("@keyframes tw{0%,100%{opacity:1}50%{opacity:.15}}")
    for i, (x, y) in enumerate(sparkles):
        dur = 4 + (i % 4) * 1.3
        css.append(f".sp{i}{{animation:sp {dur:.1f}s {-(i * 0.9):.1f}s infinite ease-in-out;transform-box:fill-box;transform-origin:center}}")
        c = t["sparkle"]
        star_svg.append(
            f'<g class="sp{i}" fill="{c}"><rect x="{x - 1}" y="{y - 5}" width="2" height="10" fill-opacity=".85"/>'
            f'<rect x="{x - 5}" y="{y - 1}" width="10" height="2" fill-opacity=".85"/></g>'
        )
    css.append("@keyframes sp{0%,100%{opacity:.9;transform:scale(1)}50%{opacity:.25;transform:scale(.55)}}")

    clouds = []
    for i, (cx, cy, w) in enumerate(((180, 72, 150), (640, 44, 200), (430, 168, 120), (930, 190, 170))):
        lines = []
        for k, (ox, ww) in enumerate(((0, w), (w * 0.18, w * 0.7), (w * 0.38, w * 0.4))):
            lines.append(f'<rect x="{f1(cx + ox)}" y="{cy + k * 4}" width="{f1(ww)}" height="2"/>')
        dur = 50 + i * 13
        css.append(f".c{i}{{animation:drift {dur}s {-i * 9}s infinite alternate ease-in-out}}")
        clouds.append(f'<g class="c{i}" fill="{t["cloud"]}" fill-opacity="{t["cloud_a"]}">{"".join(lines)}</g>')
    css.append("@keyframes drift{from{transform:translateX(-24px)}to{transform:translateX(24px)}}")

    # moon or sun
    ox, oy, orad = 1098, 70, 40
    orb = []
    orb.append(f'<circle cx="{ox}" cy="{oy}" r="{orad * 2.2}" fill="url(#glow)"/>')
    for (x, y, w) in disc_rows(ox, oy, orad):
        col = t["orb_hi"] if y + P / 2 < oy + (orad * 0.1 if t["orb"] == "sun" else 0) else t["orb_lo"]
        orb.append(f'<rect x="{f1(x)}" y="{f1(y)}" width="{f1(w)}" height="{P}" fill="{col}"/>')
    if t["crater"]:
        for (cx, cy, r) in ((ox - 14, oy + 10, 8), (ox + 12, oy + 20, 5), (ox + 6, oy - 16, 4)):
            for (x, y, w) in disc_rows(cx, cy, r):
                orb.append(f'<rect x="{f1(x)}" y="{f1(y)}" width="{f1(w)}" height="{P}" fill="{t["crater"]}" fill-opacity=".45"/>')
    else:
        # the sun sets behind a band of cloud
        for k in range(3):
            orb.append(f'<rect x="{ox - orad - 10 + k * 14}" y="{oy + 14 + k * 8}" width="{orad * 2 + 20 - k * 28}" height="2" fill="{t["sky"][2]}" fill-opacity=".9"/>')

    # ridges
    rr_ = random.Random(4)
    ridges = [
        (ridge(rr_, 262, 1.0, [(0.0045, 34), (0.011, 14), (0.031, 4)]), t["ridges"][0]),
        (ridge(rr_, 298, 1.0, [(0.006, 22), (0.017, 9), (0.04, 3)]), t["ridges"][1]),
        (ridge(rr_, 328, 1.0, [(0.008, 14), (0.023, 6)]), t["ridges"][2]),
        (ridge(rr_, 360, 1.0, [(0.01, 6)], trees=40), t["ridges"][3]),
    ]
    mists = [(250, 70), (292, 50), (324, 40)]

    reduce = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.ring,[class^=af],[class^=d]{opacity:0}}"

    name_paths = "".join(f'<path d="{d}"/>' for _, d, box in glyphs if d)

    sky = t["sky"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="title">
<title id="title">Tom Gringauz</title>
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky[0]}"/><stop offset=".35" stop-color="{sky[1]}"/><stop offset=".7" stop-color="{sky[2]}"/><stop offset="1" stop-color="{sky[3]}"/></linearGradient>
<radialGradient id="glow"><stop offset=".3" stop-color="{t['glow']}" stop-opacity="{t['glow_a']}"/><stop offset="1" stop-color="{t['glow']}" stop-opacity="0"/></radialGradient>
<linearGradient id="mist" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['mist']}" stop-opacity="0"/><stop offset=".6" stop-color="{t['mist']}" stop-opacity="{t['mist_a']}"/><stop offset="1" stop-color="{t['mist']}" stop-opacity="0"/></linearGradient>
<clipPath id="card"><rect width="{W}" height="{H}" rx="18"/></clipPath>
</defs>
<style>{"".join(css)}{reduce}</style>
<g clip-path="url(#card)" shape-rendering="crispEdges">
<rect width="{W}" height="{H}" fill="url(#sky)"/>
{"".join(star_svg)}
{"".join(clouds)}
{"".join(orb)}
<path d="{ridges[0][0]}" fill="{ridges[0][1]}"/>
<rect y="{mists[0][0]}" width="{W}" height="{mists[0][1]}" fill="url(#mist)"/>
<path d="{ridges[1][0]}" fill="{ridges[1][1]}"/>
<rect y="{mists[1][0]}" width="{W}" height="{mists[1][1]}" fill="url(#mist)"/>
<path d="{ridges[2][0]}" fill="{ridges[2][1]}"/>
<rect y="{mists[2][0]}" width="{W}" height="{mists[2][1]}" fill="url(#mist)"/>
<path d="{ridges[3][0]}" fill="{ridges[3][1]}"/>
</g>
<g fill="{t['ink']}">{name_paths}</g>
{"".join(after)}
{"".join(dust)}
<g class="px" transform="translate({f1(xT)} 0)"><g class="py" transform="translate(0 {f1(yT)})">{character(t)}</g></g>
</svg>
"""
    return svg


if __name__ == "__main__":
    font = sys.argv[1]
    root = Path(__file__).resolve().parent.parent
    for theme in THEMES:
        (root / f"header-{theme}.svg").write_text(build(font, theme))
        print(f"header-{theme}.svg", len((root / f"header-{theme}.svg").read_text()) // 1024, "KB")
