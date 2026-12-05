"""Flat 'animated history explainer' drawing kit (TED-Ed-like): palette, easing, people, buildings, props.
Everything is drawn with pycairo in a 1920x1080 world. Functions take the cairo context first; y is the ground line
unless stated otherwise. No logos, seals or likenesses of real people: all characters are generic."""
import math, random
import numpy as np
import cairo

W, H, FPS = 1920, 1080, 30


def hx(h, a=None):
    h = h.lstrip("#")
    c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return c if a is None else c + (a,)


P = dict(
    paper=hx("f3e9d2"), cream=hx("efe2c4"), sky=hx("cfdcd3"), sky2=hx("e9dcc0"), dusk=hx("e8b98a"), dusk2=hx("b7c4c4"),
    teal=hx("2f6f73"), teal2=hx("4f8f8a"), navy=hx("22314a"), navy2=hx("34476a"), ochre=hx("d9a043"), ochre2=hx("b8822e"),
    brick=hx("b5452f"), brick2=hx("8f3424"), sage=hx("8fa57a"), sage2=hx("6f8a62"), hill=hx("a9b98f"), hill2=hx("7f9a72"),
    ink=hx("2a2522"), stone=hx("e6dcc8"), stone2=hx("cbbd a2".replace(" ", "")), shadow=hx("1d1a18"), wood=hx("8a5a3c"),
    wood2=hx("6b4430"), white=hx("fbf7ee"), grey=hx("9a958c"), grey2=hx("6f6a63"), gold=hx("e2b04a"), water=hx("7fa7a8"),
    rose=hx("d98a6c"),
)
SKIN = [hx("e9b99a"), hx("c98f6a"), hx("8e5a3f"), hx("f0c9a8"), hx("a86f4e")]
HAIR = [hx("2a2522"), hx("5b3a26"), hx("8a8580"), hx("c49a5a"), hx("1d1a18")]


# ---------------- easing ----------------
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def ss(x): x = clamp(x); return x * x * (3 - 2 * x)
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def prog(t, t0, d): return clamp((t - t0) / d) if d > 0 else (1.0 if t >= t0 else 0.0)
def lerp(a, b, x): return a + (b - a) * x


# ---------------- primitives ----------------
def col(ctx, c, a=1.0):
    if len(c) == 4: ctx.set_source_rgba(*c)
    else: ctx.set_source_rgba(c[0], c[1], c[2], a)


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def frect(ctx, x, y, w, h, c, a=1.0, r=0):
    if r: rrect(ctx, x, y, w, h, r)
    else: ctx.rectangle(x, y, w, h)
    col(ctx, c, a); ctx.fill()


def poly(ctx, pts, c, a=1.0):
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    ctx.close_path(); col(ctx, c, a); ctx.fill()


def circle(ctx, x, y, r, c, a=1.0):
    ctx.arc(x, y, max(0.1, r), 0, 2 * math.pi); col(ctx, c, a); ctx.fill()


def line(ctx, x1, y1, x2, y2, c, w, a=1.0, cap=cairo.LINE_CAP_ROUND):
    ctx.set_line_cap(cap); ctx.set_line_width(w)
    ctx.move_to(x1, y1); ctx.line_to(x2, y2); col(ctx, c, a); ctx.stroke()


def shade(c, k):
    """darken (k<1) or lighten (k>1) a colour"""
    if k < 1: return tuple(v * k for v in c[:3])
    return tuple(v + (1 - v) * (k - 1) for v in c[:3])


def font(ctx, size, family="Fira Sans", bold=True, italic=False):
    ctx.select_font_face(family, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text(ctx, s, x, y, size, c, family="Fira Sans", bold=True, align="left", a=1.0, italic=False):
    font(ctx, size, family, bold, italic)
    e = ctx.text_extents(s)
    if align == "center": x -= e.x_advance / 2
    elif align == "right": x -= e.x_advance
    ctx.move_to(x, y); col(ctx, c, a); ctx.show_text(s)
    return e.x_advance


def text_w(ctx, s, size, family="Fira Sans", bold=True):
    font(ctx, size, family, bold); return ctx.text_extents(s).x_advance


def wrap(ctx, s, size, max_w, family="Fira Sans", bold=True):
    font(ctx, size, family, bold)
    out, cur = [], ""
    for w_ in s.split():
        tst = (cur + " " + w_).strip()
        if ctx.text_extents(tst).x_advance <= max_w or not cur: cur = tst
        else: out.append(cur); cur = w_
    if cur: out.append(cur)
    return out


# ---------------- sky / land ----------------
def sky(ctx, top, bottom):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bottom)
    ctx.rectangle(-400, -400, W + 800, H + 800); ctx.set_source(g); ctx.fill()


def sun(ctx, x, y, r, c=None, glow=0.25):
    c = c or P["gold"]
    for k in range(5, 0, -1):
        circle(ctx, x, y, r * (1 + k * 0.35), c, glow * 0.18)
    circle(ctx, x, y, r, c)


def cloud(ctx, x, y, s, c=None, a=0.9):
    c = c or P["white"]
    for dx, dy, r in [(-60, 8, 38), (-20, -18, 50), (30, -8, 44), (70, 10, 32), (0, 14, 40)]:
        circle(ctx, x + dx * s, y + dy * s, r * s, c, a)
    frect(ctx, x - 92 * s, y + 8 * s, 190 * s, 34 * s, c, a, 16 * s)


def hills(ctx, base, amp, c, seed=0, freq=1.0, x0=-300, x1=None):
    x1 = x1 or W + 300
    rng = random.Random(seed); ph = [rng.uniform(0, 6.28) for _ in range(3)]
    ctx.move_to(x0, H + 400)
    for x in range(int(x0), int(x1) + 20, 20):
        y = base - amp * (0.55 * math.sin(x / 260 * freq + ph[0]) + 0.3 * math.sin(x / 120 * freq + ph[1]) + 0.15 * math.sin(x / 55 * freq + ph[2]))
        ctx.line_to(x, y)
    ctx.line_to(x1, H + 400); ctx.close_path(); col(ctx, c); ctx.fill()


def hill_y(x, base, amp, seed=0, freq=1.0):
    rng = random.Random(seed); ph = [rng.uniform(0, 6.28) for _ in range(3)]
    return base - amp * (0.55 * math.sin(x / 260 * freq + ph[0]) + 0.3 * math.sin(x / 120 * freq + ph[1]) + 0.15 * math.sin(x / 55 * freq + ph[2]))


def tree(ctx, x, y, s=1.0, c=None, kind=0):
    c = c or P["sage2"]
    frect(ctx, x - 5 * s, y - 40 * s, 10 * s, 40 * s, P["wood2"])
    if kind == 0:
        circle(ctx, x, y - 70 * s, 34 * s, c); circle(ctx, x - 18 * s, y - 52 * s, 24 * s, c); circle(ctx, x + 18 * s, y - 50 * s, 24 * s, shade(c, 0.9))
    else:
        poly(ctx, [(x - 32 * s, y - 30 * s), (x, y - 120 * s), (x + 32 * s, y - 30 * s)], c)


def ground(ctx, y, c):
    frect(ctx, -400, y, W + 800, H - y + 400, c)


# ---------------- people ----------------
def person(ctx, x, y, s=1.0, suit=None, skin=None, hair=None, t=0.0, walk=None, facing=1,
           la=(0.15, 0.25), ra=(0.15, 0.25), hat=None, tie=None, skirt=False, seed=0, sign=None, head_tilt=0.0,
           legs=True, pants=None, hairstyle=0, cape=None, coat=False):
    """Flat, friendly figure. (x, y) = point between the feet. la/ra = (shoulder, elbow) angles in radians
    measured from hanging straight down, positive = towards `facing`. walk = phase (radians) or None."""
    suit = suit or P["navy"]; skin = skin or SKIN[seed % len(SKIN)]; hair = hair or HAIR[seed % len(HAIR)]
    pants = pants or shade(suit, 0.75)
    hip_y = y - 92 * s; sh_y = y - 182 * s
    # legs
    if legs:
        a = 0.38 * math.sin(walk) if walk is not None else 0.0
        bob = abs(math.sin(walk)) * 3 * s if walk is not None else 0
        for k, sgn in ((0, -1), (1, 1)):
            ang = a * (1 if k == 0 else -1)
            hx_ = x + sgn * 11 * s
            fx, fy = hx_ + math.sin(ang) * 88 * s * facing, hip_y + math.cos(ang) * 88 * s
            line(ctx, hx_, hip_y - bob, fx, fy - bob, pants, 20 * s)
            line(ctx, fx, fy - bob, fx + 12 * s * facing, fy - bob, P["ink"], 14 * s)
        y_off = -bob
    else:
        y_off = 0
    hip_y += y_off; sh_y += y_off
    # back arm (drawn before body)
    def arm(ang, front):
        a1, a2 = ang
        ex, ey = x + (16 if front else -16) * s * facing * (1 if front else 1), sh_y + 8 * s
        ex = x + (-14 * s if not front else 14 * s) * facing
        el = (ex + math.sin(a1) * 52 * s * facing, sh_y + 8 * s + math.cos(a1) * 52 * s)
        hd = (el[0] + math.sin(a1 + a2) * 48 * s * facing, el[1] + math.cos(a1 + a2) * 48 * s)
        cc = suit if front else shade(suit, 0.82)
        line(ctx, ex, sh_y + 8 * s, el[0], el[1], cc, 17 * s)
        line(ctx, el[0], el[1], hd[0], hd[1], cc, 15 * s)
        circle(ctx, hd[0], hd[1], 9 * s, skin)
        return hd
    hb = arm(la, False)
    # torso
    if skirt:
        poly(ctx, [(x - 26 * s, sh_y), (x + 26 * s, sh_y), (x + 40 * s, hip_y + 34 * s), (x - 40 * s, hip_y + 34 * s)], suit)
    else:
        rrect(ctx, x - 30 * s, sh_y - 6 * s, 60 * s, hip_y - sh_y + 14 * s, 18 * s); col(ctx, suit); ctx.fill()
    if coat:
        poly(ctx, [(x - 30 * s, hip_y - 6 * s), (x - 38 * s, hip_y + 44 * s), (x - 8 * s, hip_y + 8 * s)], shade(suit, 0.85))
        poly(ctx, [(x + 30 * s, hip_y - 6 * s), (x + 38 * s, hip_y + 44 * s), (x + 8 * s, hip_y + 8 * s)], shade(suit, 0.85))
        poly(ctx, [(x - 12 * s, sh_y - 4 * s), (x + 12 * s, sh_y - 4 * s), (x + 4 * s, sh_y + 40 * s), (x - 4 * s, sh_y + 40 * s)], P["white"])
        for k in range(3): circle(ctx, x + 14 * s, sh_y + 14 * s + k * 18 * s, 3 * s, P["gold"])
    if tie:
        poly(ctx, [(x - 9 * s, sh_y - 4 * s), (x + 9 * s, sh_y - 4 * s), (x, sh_y + 6 * s)], P["white"])
        poly(ctx, [(x - 4 * s, sh_y + 2 * s), (x + 4 * s, sh_y + 2 * s), (x + 6 * s, sh_y + 52 * s), (x, sh_y + 60 * s), (x - 6 * s, sh_y + 52 * s)], tie)
    # head
    hx_, hy = x + head_tilt * 6 * s, sh_y - 38 * s
    frect(ctx, x - 7 * s, sh_y - 18 * s, 14 * s, 16 * s, skin)
    circle(ctx, hx_, hy, 27 * s, skin)
    if hairstyle == 0:
        ctx.arc(hx_ - 2 * s * facing, hy - 4 * s, 29 * s, math.pi * 1.0, math.pi * 2.0); col(ctx, hair); ctx.fill()
    elif hairstyle == 1:  # long
        ctx.arc(hx_, hy - 3 * s, 30 * s, math.pi * 0.95, math.pi * 2.05); col(ctx, hair); ctx.fill()
        bx = hx_ - 30 * s if facing > 0 else hx_ + 18 * s
        frect(ctx, bx, hy - 6 * s, 12 * s, 44 * s, hair, r=6 * s)
    elif hairstyle == 2:  # bald-ish
        ctx.arc(hx_ - 10 * s * facing, hy - 2 * s, 26 * s, math.pi * 0.85, math.pi * 1.25); col(ctx, hair); ctx.set_line_width(7 * s); ctx.stroke()
    # face
    blink = ((t + seed * 1.37) % 4.1) < 0.13
    ex1 = hx_ + 8 * s * facing; ex2 = hx_ + 20 * s * facing
    if blink:
        line(ctx, ex1 - 3 * s, hy + 2 * s, ex1 + 3 * s, hy + 2 * s, P["ink"], 2.5 * s)
        line(ctx, ex2 - 3 * s, hy + 2 * s, ex2 + 3 * s, hy + 2 * s, P["ink"], 2.5 * s)
    else:
        circle(ctx, ex1, hy + 1 * s, 3.2 * s, P["ink"]); circle(ctx, ex2, hy + 1 * s, 3.2 * s, P["ink"])
    line(ctx, hx_ + 10 * s * facing, hy + 13 * s, hx_ + 19 * s * facing, hy + 12 * s, shade(skin, 0.6), 2.4 * s)
    if hat == "hardhat":
        ctx.arc(hx_, hy - 8 * s, 30 * s, math.pi, 2 * math.pi); col(ctx, P["ochre"]); ctx.fill()
        frect(ctx, hx_ - 36 * s, hy - 10 * s, 72 * s, 7 * s, P["ochre2"], r=3 * s)
    elif hat == "cap":
        ctx.arc(hx_, hy - 6 * s, 29 * s, math.pi, 2 * math.pi); col(ctx, P["teal"]); ctx.fill()
        frect(ctx, hx_ + (0 if facing > 0 else -38 * s), hy - 9 * s, 38 * s, 6 * s, P["teal"], r=3 * s)
    elif hat == "tricorn":
        poly(ctx, [(hx_ - 40 * s, hy - 14 * s), (hx_, hy - 50 * s), (hx_ + 40 * s, hy - 14 * s), (hx_, hy - 24 * s)], P["ink"])
        line(ctx, hx_ - 40 * s, hy - 14 * s, hx_ + 40 * s, hy - 14 * s, P["gold"], 3 * s)
    elif hat == "wig":
        for dx in (-26, 26): circle(ctx, hx_ + dx * s, hy + 2 * s, 11 * s, P["white"])
        ctx.arc(hx_, hy - 4 * s, 29 * s, math.pi, 2 * math.pi); col(ctx, P["white"]); ctx.fill()
    elif hat == "crown":
        pts = [(hx_ - 28 * s, hy - 16 * s)]
        for k in range(5):
            pts += [(hx_ - 28 * s + (k + 0.5) * 11.2 * s, hy - (52 if k % 2 == 0 else 38) * s), (hx_ - 28 * s + (k + 1) * 11.2 * s, hy - 26 * s)]
        pts += [(hx_ + 28 * s, hy - 16 * s)]
        poly(ctx, pts, P["gold"])
        circle(ctx, hx_, hy - 22 * s, 4 * s, P["brick"])
    elif hat == "top":
        frect(ctx, hx_ - 22 * s, hy - 72 * s, 44 * s, 52 * s, P["ink"], r=3 * s)
        frect(ctx, hx_ - 36 * s, hy - 24 * s, 72 * s, 8 * s, P["ink"], r=3 * s)
    elif hat == "helmet":
        ctx.arc(hx_, hy - 6 * s, 31 * s, math.pi, 2 * math.pi); col(ctx, P["grey2"]); ctx.fill()
        frect(ctx, hx_ - 34 * s, hy - 8 * s, 68 * s, 7 * s, shade(P["grey2"], 0.8), r=3 * s)
    elif hat == "shako":
        frect(ctx, hx_ - 22 * s, hy - 64 * s, 44 * s, 50 * s, P["ink"], r=4 * s)
        frect(ctx, hx_ - 26 * s, hy - 18 * s, 52 * s, 7 * s, P["ink"], r=3 * s)
        circle(ctx, hx_, hy - 50 * s, 6 * s, P["gold"])
    # front arm
    hf = arm(ra, True)
    if sign:
        sign_board(ctx, hf[0], hf[1], s, sign, t, seed)
    if cape:
        pass
    return hb, hf


def sign_board(ctx, hx_, hy, s, kind, t=0, seed=0):
    sway = math.sin(t * 2 + seed) * 0.04
    ctx.save(); ctx.translate(hx_, hy); ctx.rotate(sway)
    line(ctx, 0, 10 * s, 0, -120 * s, P["wood"], 7 * s)
    frect(ctx, -58 * s, -200 * s, 116 * s, 86 * s, P["white"], r=6 * s)
    cx, cy = 0, -157 * s
    if kind == "leaf": leaf_icon(ctx, cx, cy, 30 * s, P["sage2"])
    elif kind == "river": river_icon(ctx, cx, cy, 34 * s)
    elif kind == "turbine": turbine(ctx, cx, cy + 34 * s, 0.25 * s, t, P["teal"])
    elif kind == "drop": oil_drop(ctx, cx, cy, 26 * s)
    elif kind == "gear": gear(ctx, cx, cy, 26 * s, P["brick"], t)
    elif kind == "?": text(ctx, "?", cx, cy + 22 * s, 64 * s, P["brick"], align="center")
    elif kind == "no":
        circle(ctx, cx, cy, 30 * s, P["brick"]); circle(ctx, cx, cy, 22 * s, P["white"])
        line(ctx, cx - 16 * s, cy + 16 * s, cx + 16 * s, cy - 16 * s, P["brick"], 8 * s, cap=cairo.LINE_CAP_BUTT)
    ctx.restore()


# ---------------- icons ----------------
def leaf_icon(ctx, x, y, r, c):
    ctx.save(); ctx.translate(x, y); ctx.rotate(-0.6)
    ctx.move_to(0, -r); ctx.curve_to(r * 0.9, -r * 0.5, r * 0.9, r * 0.5, 0, r)
    ctx.curve_to(-r * 0.9, r * 0.5, -r * 0.9, -r * 0.5, 0, -r); col(ctx, c); ctx.fill()
    line(ctx, 0, -r * 0.8, 0, r * 1.25, shade(c, 0.7), r * 0.12)
    ctx.restore()


def river_icon(ctx, x, y, r):
    poly(ctx, [(x - r, y + r * 0.3), (x - r * 0.3, y - r * 0.6), (x + r * 0.1, y - r * 0.1), (x + r * 0.45, y - r * 0.75), (x + r, y + r * 0.3)], P["sage2"])
    ctx.set_line_width(r * 0.22); ctx.move_to(x - r, y + r * 0.6)
    ctx.curve_to(x - r * 0.3, y + r * 0.3, x + r * 0.2, y + r * 0.9, x + r, y + r * 0.55); col(ctx, P["water"]); ctx.stroke()


def oil_drop(ctx, x, y, r):
    ctx.move_to(x, y - r * 1.2); ctx.curve_to(x + r * 0.2, y - r * 0.6, x + r, y, x + r * 0.9, y + r * 0.35)
    ctx.arc(x, y + r * 0.3, r * 0.9, 0, math.pi); ctx.curve_to(x - r, y, x - r * 0.2, y - r * 0.6, x, y - r * 1.2)
    col(ctx, P["ink"]); ctx.fill()


def gear(ctx, x, y, r, c, t=0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(t * 0.6)
    for k in range(8):
        ctx.save(); ctx.rotate(k * math.pi / 4); frect(ctx, -r * 0.18, -r * 1.15, r * 0.36, r * 0.5, c); ctx.restore()
    circle(ctx, 0, 0, r * 0.85, c); circle(ctx, 0, 0, r * 0.35, P["white"])
    ctx.restore()


def coin(ctx, x, y, r, a=1.0):
    circle(ctx, x, y, r, P["ochre2"], a); circle(ctx, x - r * 0.08, y - r * 0.08, r * 0.86, P["gold"], a)
    text(ctx, "$", x - r * 0.08, y + r * 0.32, r * 1.0, P["ochre2"], align="center", a=a)


def padlock(ctx, x, y, s, c=None, closed=1.0):
    c = c or P["ochre2"]
    ctx.set_line_width(10 * s); ctx.arc(x, y - 22 * s - (1 - closed) * 18 * s, 22 * s, math.pi, 2 * math.pi); col(ctx, P["grey2"]); ctx.stroke()
    line(ctx, x - 22 * s, y - 22 * s - (1 - closed) * 18 * s, x - 22 * s, y - 6 * s - (1 - closed) * 18 * s, P["grey2"], 10 * s, cap=cairo.LINE_CAP_BUTT)
    line(ctx, x + 22 * s, y - 22 * s, x + 22 * s, y - 6 * s, P["grey2"], 10 * s, cap=cairo.LINE_CAP_BUTT)
    frect(ctx, x - 36 * s, y - 10 * s, 72 * s, 56 * s, c, r=8 * s)
    circle(ctx, x, y + 12 * s, 7 * s, P["ink"]); frect(ctx, x - 3 * s, y + 12 * s, 6 * s, 16 * s, P["ink"])


def check_mark(ctx, x, y, s, c=None, a=1.0):
    c = c or P["teal"]
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(x - 20 * s, y); ctx.line_to(x - 5 * s, y + 16 * s); ctx.line_to(x + 24 * s, y - 18 * s)
    ctx.set_line_width(9 * s); ctx.set_line_cap(cairo.LINE_CAP_ROUND); col(ctx, c, a); ctx.stroke()


# ---------------- buildings ----------------
def columns_facade(ctx, cx, by, w, h, s=1.0, n=6, c=None, pediment=True, steps=3, door=True, dark=None):
    c = c or P["stone"]; dark = dark or shade(c, 0.78)
    x0 = cx - w / 2
    for k in range(steps):
        frect(ctx, x0 - 30 * s + k * 12 * s, by - (k + 1) * 12 * s, w + 60 * s - k * 24 * s, 12 * s, shade(c, 0.92 - k * 0.03))
    top = by - steps * 12 * s
    frect(ctx, x0, top - h, w, h, dark)
    if door:
        frect(ctx, cx - w * 0.07, top - h * 0.55, w * 0.14, h * 0.55, P["wood2"], r=4 * s)
    cw = w / (n * 2 - 1)
    for k in range(n):
        xk = x0 + k * 2 * cw
        frect(ctx, xk, top - h, cw, h, c)
        frect(ctx, xk + cw * 0.7, top - h, cw * 0.3, h, shade(c, 0.9))
        frect(ctx, xk - cw * 0.15, top - h - 8 * s, cw * 1.3, 10 * s, shade(c, 1.05))
        frect(ctx, xk - cw * 0.15, top - 10 * s, cw * 1.3, 10 * s, shade(c, 0.95))
    frect(ctx, x0 - 18 * s, top - h - 40 * s, w + 36 * s, 34 * s, c)
    frect(ctx, x0 - 18 * s, top - h - 10 * s, w + 36 * s, 6 * s, shade(c, 0.85))
    if pediment:
        poly(ctx, [(x0 - 24 * s, top - h - 40 * s), (cx, top - h - 40 * s - w * 0.2), (x0 + w + 24 * s, top - h - 40 * s)], c)
        poly(ctx, [(x0 + 20 * s, top - h - 46 * s), (cx, top - h - 40 * s - w * 0.2 + 18 * s), (x0 + w - 20 * s, top - h - 46 * s)], shade(c, 0.9))
    return top - h - 40 * s


def capitol(ctx, cx, by, s=1.0, c=None, lit=0.0, t=0.0):
    """Generic domed legislature (Capitol-like silhouette)."""
    c = c or P["stone"]; d = shade(c, 0.8)
    frect(ctx, cx - 520 * s, by - 34 * s, 1040 * s, 34 * s, shade(c, 0.88))
    for side in (-1, 1):  # wings
        wx = cx + side * 330 * s
        frect(ctx, wx - 170 * s, by - 170 * s, 340 * s, 136 * s, c)
        frect(ctx, wx - 170 * s, by - 178 * s, 340 * s, 12 * s, shade(c, 1.04))
        for r in range(2):
            for k in range(9):
                frect(ctx, wx - 150 * s + k * 35 * s, by - 150 * s + r * 52 * s, 14 * s, 30 * s, P["navy"] if lit < 0.5 else P["gold"], 0.55 + 0.35 * lit)
        poly(ctx, [(wx - 70 * s, by - 178 * s), (wx, by - 214 * s), (wx + 70 * s, by - 178 * s)], c)
    # centre block + portico
    frect(ctx, cx - 160 * s, by - 210 * s, 320 * s, 176 * s, c)
    for k in range(8):
        xk = cx - 140 * s + k * 38 * s
        frect(ctx, xk, by - 196 * s, 16 * s, 162 * s, P["white"])
        frect(ctx, xk + 11 * s, by - 196 * s, 5 * s, 162 * s, shade(c, 0.9))
    poly(ctx, [(cx - 168 * s, by - 210 * s), (cx, by - 262 * s), (cx + 168 * s, by - 210 * s)], shade(c, 1.03))
    # drum
    frect(ctx, cx - 140 * s, by - 300 * s, 280 * s, 46 * s, shade(c, 0.95))
    frect(ctx, cx - 112 * s, by - 380 * s, 224 * s, 82 * s, c)
    for k in range(12):
        frect(ctx, cx - 104 * s + k * 18.5 * s, by - 376 * s, 8 * s, 74 * s, P["white"])
    frect(ctx, cx - 120 * s, by - 392 * s, 240 * s, 14 * s, shade(c, 1.04))
    # dome
    ctx.save(); ctx.translate(cx, by - 392 * s); ctx.scale(1, 1.05)
    ctx.arc(0, 0, 112 * s, math.pi, 2 * math.pi); col(ctx, P["white"]); ctx.fill()
    ctx.arc(0, 0, 112 * s, math.pi * 1.5, 2 * math.pi); ctx.line_to(0, 0); col(ctx, shade(c, 0.92)); ctx.fill()
    for k in range(1, 8):
        a = math.pi + k * math.pi / 8
        line(ctx, 0, 0, math.cos(a) * 112 * s, math.sin(a) * 112 * s, shade(c, 0.86), 2.2 * s)
    ctx.restore()
    frect(ctx, cx - 22 * s, by - 540 * s, 44 * s, 36 * s, P["white"])
    ctx.arc(cx, by - 540 * s, 22 * s, math.pi, 2 * math.pi); col(ctx, P["white"]); ctx.fill()
    line(ctx, cx, by - 560 * s, cx, by - 590 * s, P["grey2"], 6 * s)
    circle(ctx, cx, by - 594 * s, 6 * s, P["grey2"])


def house(ctx, x, by, s=1.0, c=None, roof=None, lit=0.0):
    c = c or P["cream"]; roof = roof or P["brick"]
    frect(ctx, x - 50 * s, by - 70 * s, 100 * s, 70 * s, c)
    poly(ctx, [(x - 62 * s, by - 66 * s), (x, by - 118 * s), (x + 62 * s, by - 66 * s)], roof)
    frect(ctx, x - 34 * s, by - 54 * s, 22 * s, 20 * s, P["gold"] if lit > 0.5 else P["navy2"], 0.9)
    frect(ctx, x + 12 * s, by - 54 * s, 22 * s, 20 * s, P["gold"] if lit > 0.5 else P["navy2"], 0.9)
    frect(ctx, x - 10 * s, by - 34 * s, 20 * s, 34 * s, P["wood2"])


def datacenter(ctx, x, by, s=1.0, t=0.0, w=520):
    w = w * s
    frect(ctx, x - w / 2, by - 170 * s, w, 170 * s, P["grey"])
    frect(ctx, x - w / 2, by - 178 * s, w, 12 * s, P["grey2"])
    for k in range(int(w / (60 * s))):  # roof fans
        fx = x - w / 2 + 40 * s + k * 60 * s
        frect(ctx, fx - 22 * s, by - 206 * s, 44 * s, 28 * s, P["grey2"], r=4 * s)
        ctx.save(); ctx.translate(fx, by - 192 * s); ctx.rotate(t * 6 + k)
        line(ctx, -12 * s, 0, 12 * s, 0, P["stone"], 4 * s); line(ctx, 0, -10 * s, 0, 10 * s, P["stone"], 4 * s); ctx.restore()
    rows = 3; cols = int(w / (34 * s))
    rng = random.Random(4)
    for r in range(rows):
        for k in range(cols):
            lx = x - w / 2 + 20 * s + k * 34 * s; ly = by - 145 * s + r * 40 * s
            frect(ctx, lx, ly, 22 * s, 26 * s, P["navy"])
            on = math.sin(t * rng.uniform(2, 7) + rng.uniform(0, 6)) > 0
            circle(ctx, lx + 6 * s, ly + 7 * s, 3 * s, P["teal2"] if on else P["navy2"])
            circle(ctx, lx + 15 * s, ly + 7 * s, 3 * s, P["gold"] if not on else P["navy2"])


def power_plant(ctx, x, by, s=1.0, t=0.0):
    frect(ctx, x - 140 * s, by - 120 * s, 280 * s, 120 * s, P["stone"])
    for k in range(4): frect(ctx, x - 120 * s + k * 62 * s, by - 90 * s, 36 * s, 40 * s, P["navy2"])
    for sx in (-80, 40):
        poly(ctx, [(x + (sx - 26) * s, by - 120 * s), (x + (sx - 16) * s, by - 300 * s), (x + (sx + 16) * s, by - 300 * s), (x + (sx + 26) * s, by - 120 * s)], P["grey"])
        frect(ctx, x + (sx - 17) * s, by - 268 * s, 34 * s, 12 * s, P["brick"])
        for i in range(5):  # smoke puffs
            ph = (t * 0.35 + i / 5) % 1
            circle(ctx, x + (sx + ph * 60) * s, by - (310 + ph * 170) * s, (12 + ph * 30) * s, P["white"], 0.55 * (1 - ph))


def turbine(ctx, x, by, s=1.0, t=0.0, c=None, spin=1.0, ang0=0.0):
    c = c or P["white"]
    poly(ctx, [(x - 7 * s, by), (x - 3.5 * s, by - 260 * s), (x + 3.5 * s, by - 260 * s), (x + 7 * s, by)], c)
    hub = (x, by - 262 * s)
    a0 = ang0 + t * 1.6 * spin
    for k in range(3):
        a = a0 + k * 2 * math.pi / 3
        ctx.save(); ctx.translate(*hub); ctx.rotate(a)
        ctx.move_to(0, -3 * s); ctx.curve_to(40 * s, -9 * s, 100 * s, -6 * s, 130 * s, 0)
        ctx.curve_to(100 * s, 5 * s, 40 * s, 7 * s, 0, 4 * s); ctx.close_path(); col(ctx, c); ctx.fill(); ctx.restore()
    circle(ctx, hub[0], hub[1], 8 * s, shade(c, 0.85))


def pylon(ctx, x, by, s=1.0, c=None):
    c = c or P["grey2"]; ctx.set_line_width(4 * s); col(ctx, c)
    pts = [(x - 30 * s, by), (x - 8 * s, by - 200 * s), (x + 8 * s, by - 200 * s), (x + 30 * s, by)]
    ctx.move_to(*pts[0]); ctx.line_to(*pts[1]); ctx.line_to(*pts[2]); ctx.line_to(*pts[3]); ctx.stroke()
    for k in range(5):
        y1 = by - k * 40 * s; y2 = by - (k + 1) * 40 * s
        w1 = 30 - 22 * k / 5; w2 = 30 - 22 * (k + 1) / 5
        line(ctx, x - w1 * s, y1, x + w2 * s, y2, c, 3 * s); line(ctx, x + w1 * s, y1, x - w2 * s, y2, c, 3 * s)
    line(ctx, x - 50 * s, by - 170 * s, x + 50 * s, by - 170 * s, c, 5 * s)
    line(ctx, x - 36 * s, by - 130 * s, x + 36 * s, by - 130 * s, c, 5 * s)
    return [(x - 48 * s, by - 168 * s), (x + 48 * s, by - 168 * s), (x - 34 * s, by - 128 * s), (x + 34 * s, by - 128 * s)]


def wire(ctx, p1, p2, sag, frac=1.0, c=None, w=2.5):
    c = c or P["ink"]
    n = 24; m = max(1, int(n * frac))
    ctx.move_to(*p1)
    for i in range(1, m + 1):
        u = i / n
        ctx.line_to(lerp(p1[0], p2[0], u), lerp(p1[1], p2[1], u) + sag * 4 * u * (1 - u))
    ctx.set_line_width(w); col(ctx, c); ctx.stroke()


def pumpjack(ctx, x, by, s=1.0, t=0.0):
    a = math.sin(t * 1.8) * 0.28
    poly(ctx, [(x - 40 * s, by), (x - 6 * s, by - 110 * s), (x + 6 * s, by - 110 * s), (x + 40 * s, by)], P["grey2"])
    ctx.save(); ctx.translate(x, by - 112 * s); ctx.rotate(a)
    frect(ctx, -110 * s, -9 * s, 200 * s, 18 * s, P["ink"], r=4 * s)
    ctx.arc(-112 * s, 0, 28 * s, math.pi * 0.5, math.pi * 1.5); col(ctx, P["ink"]); ctx.fill()
    ctx.restore()
    hx_ = x - 112 * s * math.cos(a); hy = by - 112 * s - 112 * s * math.sin(a)
    line(ctx, hx_ - 26 * s, hy + 20 * s, hx_ - 26 * s, by, P["grey2"], 3 * s)
    frect(ctx, x + 70 * s, by - 50 * s, 50 * s, 50 * s, P["brick"])


def pipeline(ctx, x1, x2, y, s=1.0, frac=1.0, c=None):
    c = c or P["grey"]
    xe = lerp(x1, x2, frac)
    k = x1
    while k < xe:
        frect(ctx, k + 30 * s, y, 8 * s, 40 * s, P["grey2"]); k += 120 * s
    frect(ctx, x1, y - 22 * s, xe - x1, 24 * s, c, r=10 * s)
    frect(ctx, x1, y - 22 * s, xe - x1, 7 * s, shade(c, 1.15), r=4 * s)


def flag(ctx, x, top, s=1.0, t=0.0, pole_h=360):
    """Simplified US flag on a pole (stripes + star field)."""
    line(ctx, x, top, x, top + pole_h * s, P["grey2"], 7 * s)
    circle(ctx, x, top - 6 * s, 8 * s, P["gold"])
    fw, fh = 190 * s, 120 * s; n = 13; sh = fh / n
    for i in range(n):
        c = P["brick"] if i % 2 == 0 else P["white"]
        ctx.move_to(x, top + i * sh)
        pts = []
        for j in range(13):
            u = j / 12
            dy = math.sin(u * 5 - t * 3.0) * 7 * s * u
            pts.append((x + u * fw, top + i * sh + dy))
        for p in pts: ctx.line_to(*p)
        for p in reversed(pts): ctx.line_to(p[0], p[1] + sh + 0.6)
        ctx.close_path(); col(ctx, c); ctx.fill()
    cw, chh = fw * 0.42, sh * 7
    ctx.move_to(x, top)
    for j in range(6):
        u = j / 5 * 0.42; ctx.line_to(x + u * fw, top + math.sin(u * 5 - t * 3.0) * 7 * s * u)
    for j in range(5, -1, -1):
        u = j / 5 * 0.42; ctx.line_to(x + u * fw, top + chh + math.sin(u * 5 - t * 3.0) * 7 * s * u)
    ctx.close_path(); col(ctx, P["navy"]); ctx.fill()
    for r in range(4):
        for k in range(5):
            u = (k + 0.6) / 5.6 * 0.42
            circle(ctx, x + u * fw, top + (r + 0.7) * chh / 4.4 + math.sin(u * 5 - t * 3.0) * 7 * s * u, 2.2 * s, P["white"])


def paper_sheet(ctx, x, y, w, h, rot=0.0, lines_=5, c=None, a=1.0):
    c = c or P["white"]
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    frect(ctx, -w / 2 + 5, -h / 2 + 6, w, h, P["shadow"], 0.15 * a)
    frect(ctx, -w / 2, -h / 2, w, h, c, a)
    for i in range(lines_):
        frect(ctx, -w / 2 + w * 0.12, -h / 2 + h * 0.18 + i * h * 0.13, w * (0.76 if i % 3 else 0.5), h * 0.035, P["grey"], 0.8 * a)
    ctx.restore()


def calendar(ctx, x, y, s, top_text, big, flip=0.0, c=None):
    c = c or P["brick"]
    frect(ctx, x - 104 * s + 8, y - 10 * s + 10, 208 * s, 220 * s, P["shadow"], 0.18, r=12 * s)
    frect(ctx, x - 104 * s, y - 10 * s, 208 * s, 220 * s, P["white"], r=12 * s)
    frect(ctx, x - 104 * s, y - 10 * s, 208 * s, 62 * s, c, r=12 * s)
    frect(ctx, x - 104 * s, y + 30 * s, 208 * s, 22 * s, c)
    for k in (-50, 50): frect(ctx, x + k * s - 6 * s, y - 26 * s, 12 * s, 34 * s, P["grey2"], r=5 * s)
    hs = 30 * s
    while text_w(ctx, top_text, hs) > 180 * s and hs > 14: hs -= 1
    text(ctx, top_text, x, y + 36 * s, hs, P["white"], align="center")
    fs = 90 * s if len(big) <= 3 else 70 * s if len(big) <= 4 else 56 * s
    text(ctx, big, x, y + 160 * s, fs, P["ink"], align="center")
    if flip > 0:  # page flipping up
        ctx.save(); ctx.translate(x, y + 52 * s); ctx.scale(1, max(0.02, 1 - flip))
        frect(ctx, -104 * s, 0, 208 * s, 158 * s, shade(P["white"], 0.93), r=8 * s); ctx.restore()


def clock(ctx, x, y, r, t, speed=1.0):
    circle(ctx, x + 6, y + 8, r, P["shadow"], 0.15); circle(ctx, x, y, r, P["ink"]); circle(ctx, x, y, r * 0.88, P["white"])
    for k in range(12):
        a = k * math.pi / 6
        line(ctx, x + math.cos(a) * r * 0.72, y + math.sin(a) * r * 0.72, x + math.cos(a) * r * 0.8, y + math.sin(a) * r * 0.8, P["ink"], r * 0.04)
    a1 = t * speed * 2 * math.pi / 6; a2 = a1 / 12
    line(ctx, x, y, x + math.sin(a1) * r * 0.7, y - math.cos(a1) * r * 0.7, P["ink"], r * 0.05)
    line(ctx, x, y, x + math.sin(a2) * r * 0.45, y - math.cos(a2) * r * 0.45, P["brick"], r * 0.08)
    circle(ctx, x, y, r * 0.06, P["ink"])


def desk(ctx, cx, by, w, s=1.0):
    frect(ctx, cx - w / 2, by - 150 * s, w, 18 * s, P["wood"], r=4 * s)
    frect(ctx, cx - w / 2 + 14 * s, by - 132 * s, w - 28 * s, 132 * s, P["wood2"])
    for k in range(3):
        frect(ctx, cx - w / 2 + 40 * s + k * (w - 80 * s) / 3, by - 112 * s, (w - 80 * s) / 3 - 20 * s, 92 * s, shade(P["wood2"], 1.12), r=6 * s)


def stamp_mark(ctx, x, y, s, word, c=None, a=1.0, rot=-0.15):
    c = c or P["brick"]
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    w = text_w(ctx, word, 44 * s) + 40 * s
    rrect(ctx, -w / 2, -36 * s, w, 60 * s, 8 * s); ctx.set_line_width(6 * s); col(ctx, c, a); ctx.stroke()
    text(ctx, word, 0, 10 * s, 44 * s, c, align="center", a=a)
    ctx.restore()


def balance(ctx, cx, by, s, tilt, t=0.0):
    """Scales: tilt>0 lowers the right pan. Returns pan centre positions (left, right)."""
    frect(ctx, cx - 90 * s, by - 24 * s, 180 * s, 24 * s, P["ochre2"], r=6 * s)
    frect(ctx, cx - 9 * s, by - 380 * s, 18 * s, 360 * s, P["ochre2"])
    circle(ctx, cx, by - 392 * s, 18 * s, P["ochre"])
    L = 330 * s; ay = by - 380 * s
    lx, ly = cx - math.cos(tilt) * L, ay - math.sin(tilt) * L
    rx, ry = cx + math.cos(tilt) * L, ay + math.sin(tilt) * L
    line(ctx, lx, ly, rx, ry, P["ochre"], 14 * s)
    pans = []
    for px, py in ((lx, ly), (rx, ry)):
        line(ctx, px, py, px - 80 * s, py + 150 * s, P["ochre2"], 3 * s)
        line(ctx, px, py, px + 80 * s, py + 150 * s, P["ochre2"], 3 * s)
        ctx.move_to(px - 110 * s, py + 150 * s); ctx.curve_to(px - 80 * s, py + 196 * s, px + 80 * s, py + 196 * s, px + 110 * s, py + 150 * s)
        ctx.close_path(); col(ctx, P["ochre"]); ctx.fill()
        pans.append((px, py + 150 * s))
    return pans


# ---------------- US map ----------------
_US = None
def us_polys():
    global _US
    if _US is None:
        import json, os
        d = json.load(open(os.path.join(os.path.dirname(__file__), "assets", "states.geojson")))
        polys = []
        for f in d["features"]:
            if f["properties"].get("name") in ("Alaska", "Hawaii"): continue
            g = f["geometry"]
            rings = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
            for poly_ in rings: polys.append(poly_[0])
        _US = polys
    return _US


def _lcc(lon, lat):
    n = math.sin(math.radians(38))
    F_ = math.cos(math.radians(33)) * math.tan(math.pi / 4 + math.radians(33) / 2) ** n / n
    rho = F_ / math.tan(math.pi / 4 + math.radians(lat) / 2) ** n
    rho0 = F_ / math.tan(math.pi / 4 + math.radians(38) / 2) ** n
    th = n * math.radians(lon + 96)
    return rho * math.sin(th), rho0 - rho * math.cos(th)


_BB = None
def us_xy(lon, lat, cx, cy, w):
    """Lower-48 Lambert conformal projection fitted so the map is `w` px wide and centred on (cx, cy)."""
    global _BB
    if _BB is None:
        xs, ys = [], []
        for ring in us_polys():
            for lo, la in ring:
                x, y = _lcc(lo, la); xs.append(x); ys.append(y)
        _BB = (min(xs), max(xs), min(ys), max(ys))
    x0, x1, y0, y1 = _BB
    k = w / (x1 - x0)
    x, y = _lcc(lon, lat)
    return cx + (x - (x0 + x1) / 2) * k, cy - (y - (y0 + y1) / 2) * k


def us_map(ctx, cx, cy, w, land=None, border=None):
    land = land or P["sage"]; border = border or shade(land, 1.25)
    for ring in us_polys():
        pts = [us_xy(lo, la, cx, cy, w) for lo, la in ring]
        ctx.move_to(*pts[0])
        for p in pts[1:]: ctx.line_to(*p)
        ctx.close_path()
    col(ctx, (0, 0, 0), 0.12); ctx.save(); ctx.translate(8, 10); ctx.fill_preserve(); ctx.restore(); ctx.new_path()
    for ring in us_polys():
        pts = [us_xy(lo, la, cx, cy, w) for lo, la in ring]
        ctx.move_to(*pts[0])
        for p in pts[1:]: ctx.line_to(*p)
        ctx.close_path()
    col(ctx, land); ctx.fill_preserve(); ctx.set_line_width(2.5); col(ctx, border); ctx.stroke()


# ---------------- world map ----------------
_WORLD = None
def world_polys():
    global _WORLD
    if _WORLD is None:
        import json, os
        d = json.load(open(os.path.join(os.path.dirname(__file__), "assets", "countries.geojson")))
        out = []
        for f in d["features"]:
            pr = f["properties"]; iso = pr.get("ADM0_A3") or pr.get("ISO_A3")
            g = f["geometry"]
            rings = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
            for poly_ in rings: out.append((iso, pr.get("NAME", ""), poly_[0]))
        _WORLD = out
    return _WORLD


def world_xy(lon, lat, view):
    """equirectangular-ish (lat stretched slightly) projection into a view = (lon0, lat0, px_per_degree)"""
    lon0, lat0, k = view
    return W / 2 + (lon - lon0) * k, H / 2 - (lat - lat0) * k * 1.15


def world_map(ctx, view, land=None, border=None, highlight=None):
    """highlight: {ISO3: (colour, alpha)}"""
    land = land or P["hill"]; border = border or P["paper"]; highlight = highlight or {}
    lon0, lat0, k = view
    for iso, name, ring in world_polys():
        lons = [p[0] for p in ring]
        if max(lons) - min(lons) > 300: continue  # skip antimeridian-wrapping slivers
        pts = [world_xy(lo, la, view) for lo, la in ring]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        if max(xs) < -200 or min(xs) > W + 200 or max(ys) < -200 or min(ys) > H + 200: continue
        ctx.move_to(*pts[0])
        for p_ in pts[1:]: ctx.line_to(*p_)
        ctx.close_path()
        c = land
        if iso in highlight:
            hc, ha = highlight[iso]
            col(ctx, land); ctx.fill_preserve()
            col(ctx, hc, ha); ctx.fill_preserve()
        else:
            col(ctx, c); ctx.fill_preserve()
        ctx.set_line_width(1.6); col(ctx, border); ctx.stroke()


def arrow_curve(ctx, p1, p2, frac, c, w=8, bend=0.25):
    """curved arrow p1->p2 drawn up to frac"""
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    cx, cy = mx - dy * bend, my + dx * bend
    n = 40; m = max(2, int(n * frac))
    pts = []
    for i in range(m + 1):
        u = i / n
        pts.append(((1 - u) ** 2 * p1[0] + 2 * u * (1 - u) * cx + u * u * p2[0], (1 - u) ** 2 * p1[1] + 2 * u * (1 - u) * cy + u * u * p2[1]))
    ctx.move_to(*pts[0])
    for p_ in pts[1:]: ctx.line_to(*p_)
    ctx.set_line_width(w); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_dash([w * 1.6, w * 1.3]); col(ctx, c); ctx.stroke(); ctx.set_dash([])
    (ax, ay), (bx, by) = pts[-2], pts[-1]
    a = math.atan2(by - ay, bx - ax)
    poly(ctx, [(bx + math.cos(a) * w * 2.2, by + math.sin(a) * w * 2.2), (bx + math.cos(a + 2.4) * w * 2.2, by + math.sin(a + 2.4) * w * 2.2),
               (bx + math.cos(a - 2.4) * w * 2.2, by + math.sin(a - 2.4) * w * 2.2)], c)


def ship(ctx, x, y, s, t, sail=None, hull=None, flagc=None):
    sail = sail or P["white"]; hull = hull or P["wood2"]
    bob = math.sin(t * 1.6 + x * 0.01) * 6 * s; rock = math.sin(t * 1.3 + x * 0.02) * 0.04
    ctx.save(); ctx.translate(x, y + bob); ctx.rotate(rock)
    poly(ctx, [(-150 * s, -40 * s), (150 * s, -40 * s), (110 * s, 10 * s), (-120 * s, 10 * s)], hull)
    frect(ctx, -150 * s, -48 * s, 300 * s, 10 * s, shade(hull, 1.25))
    for k in range(5): circle(ctx, -90 * s + k * 45 * s, -22 * s, 6 * s, P["ink"])
    for mx, hh in ((-60, 230), (40, 270), (120, 180)):
        line(ctx, mx * s, -40 * s, mx * s, -(40 + hh) * s, P["wood2"], 6 * s)
        for j in range(2 if hh > 200 else 1):
            top = -(40 + hh) * s + 20 * s + j * 110 * s
            ctx.move_to((mx - 50) * s, top); ctx.curve_to((mx - 30) * s, top + 50 * s, (mx + 30) * s, top + 50 * s, (mx + 50) * s, top)
            ctx.line_to((mx + 50) * s, top + 90 * s); ctx.curve_to((mx + 25) * s, top + 105 * s, (mx - 25) * s, top + 105 * s, (mx - 50) * s, top + 90 * s)
            ctx.close_path(); col(ctx, sail); ctx.fill()
        if flagc and mx == 40:
            poly(ctx, [(mx * s, -(40 + hh) * s), (mx * s + 50 * s, -(40 + hh) * s + 10 * s + math.sin(t * 4) * 4 * s), (mx * s, -(40 + hh) * s + 26 * s)], flagc)
    ctx.restore()


def waves(ctx, y, t, c=None, amp=10, k=0):
    c = c or P["water"]
    ctx.move_to(-300, H + 300)
    for x in range(-300, W + 320, 20):
        ctx.line_to(x, y + math.sin(x / 70 + t * 1.5 + k) * amp + math.sin(x / 31 - t * 2.1) * amp * 0.4)
    ctx.line_to(W + 300, H + 300); ctx.close_path(); col(ctx, c); ctx.fill()


# ---------------- finishing layers ----------------
def make_grain(seed=1):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    n = np.kron(n, np.ones((2, 2), np.float32))
    alpha = np.clip(np.abs(n) * 0.05, 0, 0.13)
    rgb = np.where(n > 0, 30, 250).astype(np.float32)
    arr = np.zeros((H, W, 4), np.uint8)
    for i in range(3): arr[..., i] = (rgb * alpha).astype(np.uint8)
    arr[..., 3] = (alpha * 255).astype(np.uint8)
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, W)
    grain = cairo.ImageSurface.create_for_data(arr, cairo.FORMAT_ARGB32, W, H, stride)
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(out); c.set_source_surface(grain); c.paint()
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, W * 0.75)
    g.add_color_stop_rgba(0, 0.1, 0.08, 0.06, 0); g.add_color_stop_rgba(1, 0.1, 0.08, 0.06, 0.38)
    c.rectangle(0, 0, W, H); c.set_source(g); c.paint()
    return out, arr
