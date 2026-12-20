"""Shot library for the animated explainer. Each shot is fn(ctx, S) drawing one frame of an illustrated, animated scene.
S fields: lt (seconds since shot start), sd (shot length), t (seconds since slide start), p (params dict),
bt(x) -> shot-local time of narration beat x (x=2 -> start of sentence 3, 2.5 -> halfway through it).
Keep every shot generic (no real people, logos or seals) so any political story can reuse it."""
import math, random
import cairo
from art import *  # noqa: F401,F403


def cam(ctx, S, depth=1.0, focus=None, push=0.07, pan=0.0):
    fx, fy = focus or S.p.get("focus", (W / 2, H / 2))
    u = ss(S.lt / max(S.sd, 0.1))
    z = 1 + push * depth * u
    ctx.translate(fx + pan * depth * (u - 0.5), fy); ctx.scale(z, z); ctx.translate(-fx, -fy)


def layer(ctx, S, depth, fn, **kw):
    ctx.save(); cam(ctx, S, depth, **kw); fn(); ctx.restore()


def drift_clouds(ctx, S, y0=160, n=4, seed=1, a=0.85):
    rng = random.Random(seed)
    for k in range(n):
        x = (rng.uniform(0, W) + S.t * rng.uniform(6, 14)) % (W + 400) - 200
        cloud(ctx, x, y0 + rng.uniform(-60, 90), rng.uniform(0.7, 1.3), a=a)


# =============================== EXTERIORS ===============================
def capitol_shot(ctx, S):
    """Domed legislature. p: mood ('dusk'|'day'|'night'), calendar ('JAN','2027') appears at p['calendar_at']."""
    mood = S.p.get("mood", "day")
    if mood == "dusk": sky(ctx, P["dusk2"], P["dusk"])
    elif mood == "night": sky(ctx, P["navy"], P["navy2"])
    else: sky(ctx, P["sky"], P["sky2"])
    layer(ctx, S, 0.2, lambda: (sun(ctx, 1500, 300 if mood != "dusk" else 560, 70, glow=0.4) if mood != "night" else circle(ctx, 1500, 240, 50, P["stone"]), drift_clouds(ctx, S, 170, 4, 2, 0.7 if mood != "night" else 0.15)))
    lit = 1.0 if mood in ("dusk", "night") else 0.0
    layer(ctx, S, 0.5, lambda: (hills(ctx, 900, 30, P["hill2"] if mood != "night" else P["navy2"], 3),))
    cs = S.p.get("scale", 0.72 if S.p.get("title") else 1.0)
    def main():
        capitol(ctx, W / 2, 900, cs, c=P["stone"] if mood != "night" else shade(P["stone"], 0.6), lit=lit, t=S.t)
        ground(ctx, 898, P["sage2"] if mood != "night" else shade(P["sage2"], 0.5))
        for k in range(14):
            tree(ctx, 120 + k * 135 + (60 if 4 < k < 10 else 0) * (1 if k > 6 else -1), 960, 1.1, kind=0, c=P["sage2"] if k % 2 else P["hill2"])
        frect(ctx, -300, 955, W + 600, 200, shade(P["sage2"], 0.85))
    layer(ctx, S, 1.0, main)
    if "calendar" in S.p:
        k = back(prog(S.lt, S.bt(S.p.get("calendar_at", 0)) , 0.6))
        if k > 0:
            ctx.save(); ctx.translate(1580, 330); ctx.scale(k, k); calendar(ctx, 0, 0, 1.1, S.p["calendar"][0], S.p["calendar"][1]); ctx.restore()
    if S.p.get("title"):
        title_overlay(ctx, S)


def title_overlay(ctx, S):
    a = ss(prog(S.lt, 0.5, 1.2))
    ttl = S.p["title"]; sub = S.p.get("subtitle", "")
    frect(ctx, 0, 0, W, 330, P["paper"], 0.0)
    lines_ = wrap(ctx, ttl, 92, 1500, family="Gelasio")
    y = 150
    for i, ln in enumerate(lines_):
        k = ss(prog(S.lt, 0.5 + i * 0.25, 1.0))
        text(ctx, ln, W / 2 + 3, y + 3 + (1 - k) * 20, 92, P["shadow"], family="Gelasio", align="center", a=0.25 * k)
        text(ctx, ln, W / 2, y + (1 - k) * 20, 92, P["ink"] if S.p.get("mood") != "night" else P["white"], family="Gelasio", align="center", a=k)
        y += 104
    if sub:
        k = ss(prog(S.lt, 1.4, 1.0))
        text(ctx, sub, W / 2, y + 6, 38, P["brick2"], family="Gelasio", bold=False, italic=True, align="center", a=k)


def us_map_shot(ctx, S):
    """Map of the lower 48. p: mode 'projects' (icons pop up nationwide) or 'grid' (power lines draw between cities)."""
    sky(ctx, P["paper"], P["cream"])
    mode = S.p.get("mode", "projects")
    def m():
        # ocean hatch
        for k in range(-20, 60):
            line(ctx, k * 50, 0, k * 50 - 600, H, P["water"], 1.2, a=0.18)
        us_map(ctx, W / 2, H / 2 + 20, 1500, land=P["hill"], border=P["paper"])
    layer(ctx, S, 1.0, m)
    ctx.save(); cam(ctx, S, 1.0)
    X = lambda lo, la: us_xy(lo, la, W / 2, H / 2 + 20, 1500)
    if mode == "projects":
        items = [("turbine", -101, 41.5), ("pump", -102.5, 31.8), ("pylon", -93, 39), ("dc", -77.5, 38.9), ("pipe", -88.5, 33.5),
                 ("plant", -84, 41), ("turbine", -98.5, 36), ("solar", -112, 33.5), ("turbine", -120, 45.5), ("pylon", -111, 42),
                 ("dc", -97, 32.8), ("pipe", -105, 46), ("plant", -80, 35.5), ("solar", -117, 36)]
        for i, (k, lo, la) in enumerate(items):
            x, y = X(lo, la)
            sc = back(prog(S.lt, S.bt(S.p.get("start", 0)) + 0.35 + i * 0.22, 0.5))
            if sc <= 0: continue
            ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
            circle(ctx, 0, 0, 44, P["paper"], 0.9)
            if k == "turbine": turbine(ctx, 0, 28, 0.2, S.t, P["teal"])
            elif k == "pump": pumpjack(ctx, 8, 24, 0.3, S.t)
            elif k == "pylon": pylon(ctx, 0, 28, 0.26)
            elif k == "dc": datacenter(ctx, 0, 22, 0.13, S.t, w=520)
            elif k == "pipe": pipeline(ctx, -34, 34, 8, 0.6)
            elif k == "plant": power_plant(ctx, 0, 26, 0.17, S.t)
            elif k == "solar":
                for j in range(3):
                    poly(ctx, [(-34 + j * 24, 18), (-24 + j * 24, -6), (-4 + j * 24, -6), (-14 + j * 24, 18)], P["navy2"])
            ctx.restore()
    else:
        cities = [(-122.3, 47.6), (-118.2, 34.1), (-112.1, 33.4), (-104.9, 39.7), (-97.5, 35.5), (-96.8, 32.8), (-90.1, 30),
                  (-87.6, 41.9), (-84.4, 33.7), (-83, 42.3), (-77, 38.9), (-74, 40.7), (-100.8, 46.8), (-93.3, 45)]
        links = [(0, 3), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (4, 7), (7, 9), (9, 11), (8, 10), (6, 8), (12, 13), (13, 7), (3, 12), (10, 11)]
        t0 = S.bt(S.p.get("start", 0))
        for i, (a_, b_) in enumerate(links):
            f = ss(prog(S.lt, t0 + 0.3 + i * 0.3, 0.9))
            if f <= 0: continue
            p1, p2 = X(*cities[a_]), X(*cities[b_])
            mx = lerp(p1[0], p2[0], f); my = lerp(p1[1], p2[1], f)
            line(ctx, p1[0], p1[1], mx, my, P["ochre2"], 7)
            line(ctx, p1[0], p1[1], mx, my, P["gold"], 3)
            if f >= 1:  # little current pulse
                u = (S.t * 0.6 + i * 0.13) % 1
                circle(ctx, lerp(p1[0], p2[0], u), lerp(p1[1], p2[1], u), 6, P["white"], 0.9)
        for i, c_ in enumerate(cities):
            x, y = X(*c_)
            k = back(prog(S.lt, t0 + i * 0.12, 0.4))
            circle(ctx, x, y, 13 * k, P["brick"]); circle(ctx, x, y, 6 * k, P["white"])
        # wind farms in the plains feeding the grid
        for j, (lo, la) in enumerate([(-101, 41), (-99, 37.5), (-102.5, 44)]):
            x, y = X(lo, la)
            k = back(prog(S.lt, t0 + 1.0 + j * 0.3, 0.5))
            if k > 0:
                ctx.save(); ctx.translate(x, y); ctx.scale(k, k); turbine(ctx, 0, 30, 0.22, S.t, P["white"]); ctx.restore()
    ctx.restore()


def landscape_base(ctx, S, mood="day", seed=1):
    sky(ctx, P["sky"], P["sky2"]) if mood == "day" else sky(ctx, P["dusk2"], P["dusk"])
    layer(ctx, S, 0.15, lambda: (sun(ctx, 1560, 250, 66, glow=0.35), drift_clouds(ctx, S, 170, 4, seed)))
    layer(ctx, S, 0.4, lambda: hills(ctx, 690, 70, P["hill"], seed + 1, 0.8))
    layer(ctx, S, 0.7, lambda: hills(ctx, 800, 50, P["hill2"], seed + 2, 1.1))


def wind_farm_shot(ctx, S):
    """Rolling hills with spinning turbines. p['block_at']: some turbines stop and get barrier tape; p['people_at'] adds people with '?' signs."""
    landscape_base(ctx, S, seed=5)
    block = S.bt(S.p["block_at"]) if "block_at" in S.p else 1e9
    def far():
        for k, x in enumerate([180, 420, 640, 880, 1120, 1380, 1620, 1820]):
            by = hill_y(x, 690, 70, 6, 0.8) + 8
            turbine(ctx, x, by, 0.55, S.t, shade(P["white"], 0.96), ang0=k)
    layer(ctx, S, 0.45, far)
    def near():
        for k, x in enumerate([300, 760, 1240, 1660]):
            by = hill_y(x, 800, 50, 7, 1.1) + 10
            stopped = k in (1, 2)
            spin = 1.0
            if stopped:
                u = clamp((S.lt - block) / 2.5)
                spin = 1 - u
                # integrate a slowing rotor
                ang = 1.6 * (min(S.lt, block) + (2.5 * (u - u * u / 2) if S.lt > block else 0))
                turbine(ctx, x, by, 1.0, 0, P["white"], spin=0, ang0=ang + k)
            else:
                turbine(ctx, x, by, 1.0, S.lt, P["white"], ang0=k)
            if stopped and S.lt > block:
                f = ss(prog(S.lt, block + 0.6, 0.8))
                for j in range(2):
                    yy = by - 60 - j * 40
                    ctx.save(); ctx.rectangle(x - 160, yy - 14, 320 * f, 28); ctx.clip()
                    frect(ctx, x - 160, yy - 12, 320, 24, P["gold"])
                    for q in range(12):
                        poly(ctx, [(x - 160 + q * 28, yy + 12), (x - 146 + q * 28, yy - 12), (x - 134 + q * 28, yy - 12), (x - 148 + q * 28, yy + 12)], P["ink"])
                    ctx.restore()
                for px in (x - 165, x + 165):
                    frect(ctx, px - 5, by - 120, 10, 120, P["grey2"])
        frect(ctx, -300, 980, W + 600, 300, shade(P["sage2"], 0.85))
        if "people_at" in S.p:
            for j, (x, sd) in enumerate([(980, 3), (1080, 6)]):
                k = ss(prog(S.lt, S.bt(S.p["people_at"]) + j * 0.3, 0.7))
                if k > 0:
                    person(ctx, x + (1 - k) * 300, 1040, 0.85, suit=P["navy2"], t=S.t, seed=sd, facing=-1, walk=S.t * 7 if k < 1 else None,
                           ra=(2.6, 0.3), sign="?", tie=P["teal"])
    layer(ctx, S, 1.0, near)


def river_gate_shot(ctx, S):
    """A pipeline approaches a river; a barrier gate lifts at p['open_at'] (blocking powers narrowed)."""
    landscape_base(ctx, S, seed=9)
    op = ss(prog(S.lt, S.bt(S.p.get("open_at", 0.5)), 1.2))
    def near():
        ground(ctx, 820, P["sage"])
        for k in range(6): tree(ctx, 100 + k * 110, 830, 0.9, c=P["sage2"])
        # river running down through the scene
        ctx.move_to(1020, 800); ctx.curve_to(1000, 900, 1120, 960, 1080, 1100); ctx.line_to(1260, 1100)
        ctx.curve_to(1300, 960, 1170, 900, 1180, 800); ctx.close_path(); col(ctx, P["water"]); ctx.fill()
        for q in range(4):
            u = (S.t * 0.3 + q / 4) % 1
            line(ctx, 1050 + 60 * u + 20 * q % 40, 830 + 240 * u, 1080 + 60 * u + 20 * q % 40, 830 + 240 * u, P["white"], 3, a=0.6)
        pipeline(ctx, -200, 880, 930, 1.0, 1.0)
        f = ss(prog(S.lt, S.bt(S.p.get("open_at", 0.5)) + 0.8, 1.8))
        if f > 0: pipeline(ctx, 880, 880 + 1300 * f, 930, 1.0, 1.0)
        # gate
        frect(ctx, 900, 770, 30, 170, P["grey2"])
        ctx.save(); ctx.translate(915, 790); ctx.rotate(-op * 1.35)
        frect(ctx, 0, -14, 420, 28, P["white"], r=6)
        for q in range(6): frect(ctx, 20 + q * 70, -14, 35, 28, P["brick"])
        ctx.restore()
        circle(ctx, 915, 790, 16, P["ink"])
        for j, x in enumerate([1420, 1540]):
            person(ctx, x, 900, 0.8, suit=[P["teal"], P["brick"]][j], t=S.t, seed=j + 2, facing=-1, la=(0.3, 0.6), ra=(0.2, 0.3), skirt=(j == 1), hairstyle=j)
    layer(ctx, S, 1.0, near)


def datacenter_shot(ctx, S):
    """Grid -> data center; coins flow from the data center back to the grid at p['pay_at']; people with '?' at p['people_at']."""
    landscape_base(ctx, S, seed=13)
    def mid():
        turbine(ctx, 150, 720, 0.7, S.t); turbine(ctx, 320, 712, 0.6, S.t, ang0=1); power_plant(ctx, 520, 760, 0.8, S.t)
    layer(ctx, S, 0.6, mid)
    def near():
        ground(ctx, 840, P["sage"])
        tops = []
        for x in (760, 1060, 1360):
            tops.append(pylon(ctx, x, 880, 1.0))
        p0 = (600, 690)
        wire(ctx, p0, tops[0][0], 26); wire(ctx, p0, tops[0][2], 26)
        for a_, b_ in zip(tops[:-1], tops[1:]):
            wire(ctx, a_[1], b_[0], 36); wire(ctx, a_[3], b_[2], 36)
        wire(ctx, tops[-1][1], (1560, 700), 30); wire(ctx, tops[-1][3], (1560, 730), 30)
        datacenter(ctx, 1700, 890, 0.85, S.t, w=520)
        if "pay_at" in S.p:
            t0 = S.bt(S.p["pay_at"])
            for i in range(7):
                u = (S.lt - t0 - i * 0.45) / 2.6
                if 0 < u < 1:
                    x = lerp(1560, 640, u); y = 660 + 30 * math.sin(u * math.pi * 3) - 60 * math.sin(u * math.pi)
                    coin(ctx, x, y, 22, a=min(1, (1 - u) * 4))
            k = back(prog(S.lt, t0 + 2.2, 0.5))
            if k > 0:
                ctx.save(); ctx.translate(1700, 600); ctx.scale(k, k); circle(ctx, 0, 0, 44, P["white"]); check_mark(ctx, 0, 2, 1.3); ctx.restore()
        frect(ctx, -300, 990, W + 600, 300, shade(P["sage2"], 0.9))
        for k, x in enumerate([180, 330, 480, 1060, 1220]):
            house(ctx, x, 1000, 1.0, c=[P["cream"], P["stone"], P["white"]][k % 3], roof=[P["brick"], P["teal"], P["ochre2"]][k % 3])
        if "people_at" in S.p:
            for j, x in enumerate([1330, 1450, 1570]):
                k = ss(prog(S.lt, S.bt(S.p["people_at"]) + j * 0.25, 1.2))
                if k > 0:
                    person(ctx, x - (1 - k) * 700, 1050, 0.75, suit=[P["teal"], P["ochre2"], P["navy2"]][j], t=S.t, seed=j + 5,
                           walk=S.t * 7 if k < 1 else None, ra=(2.6, 0.3), sign=["?", "no", "?"][j])
    layer(ctx, S, 1.0, near)


def both_ways_shot(ctx, S):
    """Split screen: pipeline (left) and wind farm (right), each protected by a padlock at p['lock_at']."""
    sky(ctx, P["sky"], P["sky2"])
    lk = S.bt(S.p.get("lock_at", 0.3))
    def left():
        ctx.save(); ctx.rectangle(0, 0, W / 2, H); ctx.clip()
        hills(ctx, 720, 60, P["hill"], 21, 1.0, -300, W / 2 + 300); ground(ctx, 800, P["ochre"] if False else P["hill2"])
        pumpjack(ctx, 300, 800, 1.1, S.t); pipeline(ctx, 0, W / 2, 900, 1.2, 1.0)
        k = back(prog(S.lt, lk, 0.6));
        if k > 0: ctx.save(); ctx.translate(700, 520); ctx.scale(k, k); padlock(ctx, 0, 0, 1.6, closed=ss(prog(S.lt, lk + 0.5, 0.4))); ctx.restore()
        ctx.restore()
    def right():
        ctx.save(); ctx.rectangle(W / 2, 0, W / 2, H); ctx.clip()
        hills(ctx, 700, 60, P["hill"], 22, 1.0, W / 2 - 300, W + 300); ground(ctx, 800, P["hill2"])
        for k, x in enumerate([1080, 1330, 1600, 1820]): turbine(ctx, x, 820, 0.9 - 0.1 * (k % 2), S.t, ang0=k)
        k = back(prog(S.lt, lk + 0.4, 0.6))
        if k > 0: ctx.save(); ctx.translate(1460, 520); ctx.scale(k, k); padlock(ctx, 0, 0, 1.6, closed=ss(prog(S.lt, lk + 0.9, 0.4))); ctx.restore()
        ctx.restore()
    layer(ctx, S, 1.0, lambda: (left(), right()))
    frect(ctx, W / 2 - 4, 0, 8, H, P["paper"])


# =============================== INTERIORS ===============================
def hall_bg(ctx, S):
    frect(ctx, -300, -300, W + 600, H + 600, P["cream"])
    for k in range(7):
        x = 80 + k * 300
        frect(ctx, x, 0, 70, 820, shade(P["cream"], 0.92)); frect(ctx, x + 50, 0, 20, 820, shade(P["cream"], 0.85))
    frect(ctx, -300, 0, W + 600, 60, shade(P["cream"], 0.88))
    for side in (-1, 1):  # drapes
        x0 = 0 if side < 0 else W - 330
        for j in range(6):
            frect(ctx, x0 + j * 55, 40, 55, 760, P["navy"] if j % 2 else P["navy2"])
        frect(ctx, x0, 40, 330, 50, P["gold"])
    frect(ctx, -300, 800, W + 600, 600, P["wood"])
    for k in range(-6, 30): line(ctx, k * 90, 800, k * 90 - 200, H, P["wood2"], 3)
    poly(ctx, [(500, 1080), (720, 820), (1200, 820), (1420, 1080)], P["brick2"])


def signing_shot(ctx, S):
    """Ceremony hall: an official signs a bill at a desk while onlookers applaud at p['clap_at'];
    optional speech bubble (coins + up arrow) at p['bubble_at']."""
    layer(ctx, S, 0.3, lambda: hall_bg(ctx, S))
    def mid():
        flag(ctx, 520, 250, 1.0, S.t, 520); flag(ctx, 1220, 250, 1.0, S.t + 1.3, 520)
        clap = S.bt(S.p["clap_at"]) if "clap_at" in S.p else 1e9
        for j, (x, sd, sc, su) in enumerate([(640, 1, 0.95, P["teal"]), (790, 2, 1.0, P["navy2"]), (1130, 3, 1.0, P["brick2"]), (1280, 4, 0.95, P["ochre2"]), (1420, 6, 0.9, P["grey2"])]):
            c = S.lt > clap
            ph = math.sin(S.t * 14 + j) if c else 0
            la = (0.9 + 0.35 * ph, 1.1) if c else (0.12, 0.2)
            ra = (0.9 - 0.35 * ph, 1.1) if c else (0.12, 0.2)
            person(ctx, x, 830, sc, suit=su, t=S.t, seed=sd, facing=1 if x < 960 else -1, la=la, ra=ra, tie=P["white"] if j % 2 else None, skirt=(j == 3), hairstyle=1 if j == 3 else 0)
    layer(ctx, S, 0.65, mid)
    def front():
        # signer, seen at the desk
        pen = math.sin(S.t * 9) * 0.10
        _, hand = person(ctx, 960, 1070, 1.45, suit=P["navy"], t=S.t, seed=0, la=(0.35, 1.0), ra=(0.42 + pen, 0.25), tie=P["brick"], hairstyle=0, hair=HAIR[2])
        desk(ctx, 960, 1150, 900, 1.1)
        paper_sheet(ctx, 1010, 960, 240, 64, 0.0, 0)
        frect(ctx, 905, 944, 200, 4, P["grey"])
        line(ctx, hand[0] - 4, hand[1] + 6, hand[0] + 22, hand[1] - 46, P["ink"], 6)
        if S.lt > 0.8:  # signature scribble growing
            n = int(clamp((S.lt - 0.8) / 3) * 40)
            ctx.move_to(915, 975)
            for i in range(n): ctx.line_to(915 + i * 3.2, 975 + math.sin(i * 1.3) * 6)
            ctx.set_line_width(2.5); col(ctx, P["navy"]); ctx.stroke()
        if "bubble_at" in S.p:
            k = back(prog(S.lt, S.bt(S.p["bubble_at"]), 0.6))
            if k > 0:
                ctx.save(); ctx.translate(960, 410); ctx.scale(k, k)
                frect(ctx, -150, -100, 300, 180, P["white"], r=40)
                poly(ctx, [(-40, 70), (0, 270), (40, 70)], P["white"])
                for i in range(3): coin(ctx, -70 + i * 40, 20 - i * 26, 30)
                poly(ctx, [(60, 40), (60, -30), (40, -30), (80, -80), (120, -30), (100, -30), (100, 40)], P["teal"])
                ctx.restore()
    layer(ctx, S, 1.0, front)


def chamber_shot(ctx, S):
    """Two vote arcs. p: house [yes, no], senate [yes, no], house_at, senate_at (beats)."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    layer(ctx, S, 0.3, lambda: [line(ctx, -300, y, W + 300, y, P["cream"], 18) for y in range(0, H, 60)])
    def arc_block(cx, cy, R0, rows, total, yes, no, t0, label, gap, r_):
        Rs = [R0 + q * gap for q in range(rows)]
        counts = [int(round(total * R / sum(Rs))) for R in Rs]
        counts[-1] += total - sum(counts)
        seats = []
        for R, n in zip(Rs, counts):
            for i in range(n): seats.append((math.pi * (1 - i / max(1, n - 1)), R))
        seats.sort(key=lambda a: -a[0])
        f = clamp((S.lt - t0) / 2.4)
        ny, nn = int(round(yes * ss(f))), int(round(no * ss(f)))
        for i, (a, R) in enumerate(seats):
            c = P["teal"] if i < ny else P["brick"] if i >= total - nn else P["stone"]
            circle(ctx, cx + math.cos(a) * R, cy - math.sin(a) * R, r_, c)
        text(ctx, label, cx, cy + 150, 44, P["grey2"], align="center")
        k = ss(prog(S.lt, t0, 0.4))
        text(ctx, f"{ny}", cx - 34, cy + 90, 92, P["teal"], align="right", a=k)
        text(ctx, "–", cx, cy + 86, 92, P["ink"], align="center", a=k)
        text(ctx, f"{nn}", cx + 34, cy + 90, 92, P["brick"], align="left", a=k)
    def m():
        h = S.p.get("house", [249, 176]); s_ = S.p.get("senate", [62, 33])
        arc_block(540, 660, 150, 9, 435, h[0], h[1], S.bt(S.p.get("house_at", 0)) + 0.2, "HOUSE", 25, 9)
        arc_block(1400, 660, 170, 5, 100, s_[0], s_[1], S.bt(S.p.get("senate_at", 0.5)), "SENATE", 40, 15)
        frect(ctx, 960 - 3, 330, 6, 520, P["cream"])
        circle(ctx, 760, 965, 14, P["teal"]); text(ctx, "YES", 785, 978, 34, P["teal"])
        circle(ctx, 1080, 965, 14, P["brick"]); text(ctx, "NO", 1105, 978, 34, P["brick"])
    layer(ctx, S, 1.0, m)


def coalition_shot(ctx, S):
    """Lawmakers from both parties shake hands (center); supporters walk in from the left at p['support_at'],
    opponents from the right at p['oppose_at']. p['label_l'], p['label_r'] small banners over the groups."""
    sky(ctx, P["sky"], P["sky2"])
    layer(ctx, S, 0.25, lambda: (drift_clouds(ctx, S, 150, 3, 4), capitol(ctx, W / 2, 760, 0.55, c=shade(P["stone"], 0.97))))
    layer(ctx, S, 0.5, lambda: hills(ctx, 800, 20, P["hill"], 30, 0.6))
    def near():
        ground(ctx, 860, P["sage"])
        # four lawmakers shaking hands, 2 red ties + 2 blue ties
        for j, (x, tie, f) in enumerate([(820, P["brick"], 1), (900, P["navy2"], -1), (1020, P["brick"], 1), (1100, P["navy2"], -1)]):
            shake = math.sin(S.t * 10) * 0.15
            person(ctx, x, 940, 0.85, suit=P["grey2"] if j % 2 else P["navy"], t=S.t, seed=10 + j, facing=f, tie=tie,
                   ra=(1.3 + shake, 0.2), la=(0.1, 0.2), skirt=(j == 2), hairstyle=1 if j == 2 else 0)
        ts = S.bt(S.p.get("support_at", 1)); to = S.bt(S.p.get("oppose_at", 2))
        sup = [("hardhat", P["ochre2"], "gear"), ("hardhat", P["teal2"], "turbine"), ("cap", P["grey2"], "drop"), ("hardhat", P["brick2"], None)]
        plain = S.p.get("plain", False)  # plain=True: suited lawmakers, no hats or signs (left ties brick, right ties navy)
        for j, (hat, su, sg) in enumerate(sup):
            k = ss(prog(S.lt, ts + j * 0.25, 1.6))
            if k <= 0: continue
            x = lerp(-200, 140 + j * 130, k)
            if plain:
                person(ctx, x, 1010 - (j % 2) * 30, 0.9, suit=[P["navy"], P["grey2"], P["navy2"], P["grey2"]][j], t=S.t, seed=20 + j,
                       tie=P["brick"], walk=S.t * 8 if k < 1 else None, skirt=(j == 1), hairstyle=1 if j == 1 else 0)
                continue
            person(ctx, x, 1010 - (j % 2) * 30, 0.9, suit=su, t=S.t, seed=20 + j, hat=hat, walk=S.t * 8 if k < 1 else None,
                   ra=(2.7, 0.2) if sg else (0.2, 0.3), sign=sg)
        opp = [(P["sage2"], "leaf"), (P["teal"], "river"), (P["ochre"], "leaf"), (P["navy2"], "no")]
        for j, (su, sg) in enumerate(opp):
            k = ss(prog(S.lt, to + j * 0.25, 1.6))
            if k <= 0: continue
            x = lerp(W + 200, W - 140 - j * 130, k)
            if plain:
                person(ctx, x, 1010 - (j % 2) * 30, 0.9, suit=[P["grey2"], P["navy"], P["navy2"], P["grey2"]][j], t=S.t, seed=30 + j,
                       facing=-1, tie=P["navy2"] if j % 2 == 0 else P["white"], walk=S.t * 8 if k < 1 else None, skirt=(j % 2 == 1),
                       hairstyle=1 if j % 2 else 0)
                continue
            person(ctx, x, 1010 - (j % 2) * 30, 0.9, suit=su, t=S.t, seed=30 + j, facing=-1, walk=S.t * 8 if k < 1 else None,
                   ra=(2.7, 0.2), sign=sg, skirt=(j % 2 == 1), hairstyle=1 if j % 2 else 0)
        for side, lab, t0 in ((-1, S.p.get("label_l"), ts + 1.2), (1, S.p.get("label_r"), to + 1.2)):
            if not lab: continue
            k = back(prog(S.lt, t0, 0.5))
            if k <= 0: continue
            cx = 330 if side < 0 else W - 330
            ctx.save(); ctx.translate(cx, 500); ctx.scale(k, k)
            w = text_w(ctx, lab, 36) + 50
            frect(ctx, -w / 2, -34, w, 60, P["teal"] if side < 0 else P["brick"], r=10)
            text(ctx, lab, 0, 8, 36, P["white"], align="center"); ctx.restore()
    layer(ctx, S, 1.0, near)


def paperwork_shot(ctx, S):
    """Office: a towering stack of review paperwork beside a small official; calendar flips then lands on p['calendar']
    (e.g. ['TARGET','2 YRS']) at p['target_at']; the stack shrinks at p['shrink_at']; a clock spins."""
    frect(ctx, -300, -300, W + 600, H + 600, P["stone"])
    layer(ctx, S, 0.3, lambda: (frect(ctx, 1180, 140, 420, 300, P["sky"]), frect(ctx, 1180, 140, 420, 300, P["white"], 0.0),
                                line(ctx, 1390, 140, 1390, 440, P["wood2"], 10), line(ctx, 1180, 290, 1600, 290, P["wood2"], 10),
                                rrect(ctx, 1180, 140, 420, 300, 4), ctx.set_line_width(14), col(ctx, P["wood2"]), ctx.stroke(),
                                cloud(ctx, 1300 + (S.t * 10) % 200, 220, 0.6)))
    tgt = S.bt(S.p.get("target_at", 0.5)); shr = S.bt(S.p["shrink_at"]) if "shrink_at" in S.p else 1e9
    def m():
        frect(ctx, -300, 860, W + 600, 400, P["wood"])
        # stack
        full = 50; n = int(full * (1 - 0.65 * ss(prog(S.lt, shr, 2.0))))
        grow = ss(prog(S.lt, 0, 1.6))
        n = int(n * grow)
        for i in range(n):
            ox = math.sin(i * 0.7 + S.t * 1.5) * (i / full) * 10
            frect(ctx, 520 + ox + (i % 3) * 3, 860 - i * 11 - 11, 300, 10, P["white"] if i % 2 else shade(P["white"], 0.93))
        person(ctx, 940, 900, 0.95, suit=P["teal"], t=S.t, seed=7, facing=-1, head_tilt=-1, la=(0.2, 0.3), ra=(0.6, 0.9), tie=P["ochre"])
        clock(ctx, 1000, 250, 80, S.t, speed=4.0)
        # calendar flips quickly until the target beat, then shows the target
        flipping = S.lt < tgt
        months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
        if flipping:
            i = int(S.lt * 4) % 12; fl = (S.lt * 4) % 1
            calendar(ctx, 1640, 520, 1.15, months[i], str(2026 + int(S.lt * 4) // 12), flip=fl, c=P["navy2"])
        else:
            k = back(prog(S.lt, tgt, 0.5))
            ctx.save(); ctx.translate(1640, 620); ctx.scale(0.8 + 0.2 * k, 0.8 + 0.2 * k); ctx.translate(-1640, -620)
            cal = S.p.get("calendar", ["TARGET", "2 YRS"])
            calendar(ctx, 1640, 520, 1.15, cal[0], cal[1], c=P["brick"]); ctx.restore()
        if S.lt > shr:
            k = back(prog(S.lt, shr + 1.6, 0.4))
            if k > 0: stamp_mark(ctx, 680, 360, 1.0 * k, "FASTER", c=P["teal"])
    layer(ctx, S, 1.0, m)


def courthouse_shot(ctx, S):
    """Courthouse; a lawyer walks up; a day counter runs to p['days'] from p['count_at'] (days 0 = no counter);
    a gate closes at p['close_at'] (only if given). p['calendar'] ["HEADER","BIG"] at p['calendar_at'] replaces the counter."""
    sky(ctx, P["sky"], P["sky2"])
    layer(ctx, S, 0.2, lambda: drift_clouds(ctx, S, 150, 3, 8))
    days = S.p.get("days", 150)
    ca = S.bt(S.p.get("count_at", 0.3)); cl = S.bt(S.p["close_at"]) if "close_at" in S.p else (ca + 3.4 if days and "calendar" not in S.p else 1e9)
    def m():
        ground(ctx, 900, P["sage"])
        top = columns_facade(ctx, W / 2 - 140, 900, 900, 430, 1.0, 7)
        # scales emblem in pediment (generic)
        cx, cy = W / 2 - 140, top - 70
        line(ctx, cx - 60, cy, cx + 60, cy, P["ochre2"], 6); line(ctx, cx, cy - 30, cx, cy + 30, P["ochre2"], 6)
        for sx in (-60, 60): ctx.arc(cx + sx, cy + 18, 20, 0, math.pi); col(ctx, P["ochre2"]); ctx.fill()
        # walking lawyer
        k = ss(prog(S.lt, 0.2, 4.0))
        person(ctx, lerp(-100, 600, k), 1010, 0.9, suit=P["navy2"], t=S.t, seed=12, walk=S.t * 7 if k < 1 else None, la=(0.05, 0.05), tie=P["brick"])
        bx = lerp(-100, 600, k) - 30
        frect(ctx, bx - 22, 905, 44, 34, P["wood2"], r=5)
        # gate
        g = ss(prog(S.lt, cl, 1.0))
        if g > 0:
            gy = lerp(380, 900, g)
            for q in range(15): frect(ctx, W / 2 - 600 + q * 64, 380 - (900 - gy) + 0, 10, 900 - 380, P["ink"])
            frect(ctx, W / 2 - 600, gy - 520, 900 + 10, 12, P["ink"]); frect(ctx, W / 2 - 600, gy - 20, 900 + 10, 14, P["ink"])
        frect(ctx, -300, 1000, W + 600, 200, shade(P["sage2"], 0.9))
    layer(ctx, S, 1.0, m)
    if "calendar" in S.p:  # optional calendar card instead of / besides the counter
        k = back(prog(S.lt, S.bt(S.p.get("calendar_at", 0.5)), 0.5))
        if k > 0:
            ctx.save(); ctx.translate(1600, 330); ctx.scale(k, k)
            calendar(ctx, 0, 0, 1.3, S.p["calendar"][0], S.p["calendar"][1], c=P["navy2"]); ctx.restore()
        return
    # day counter (screen space)
    f = clamp((S.lt - ca) / 3.0)
    if days and S.lt > ca:
        k = back(prog(S.lt, ca, 0.5))
        ctx.save(); ctx.translate(1600, 330); ctx.scale(k, k)
        calendar(ctx, 0, 0, 1.3, "DAYS TO SUE", str(max(1, int(days * ss(f)))), c=P["brick"])
        ctx.restore()


def permit_shot(ctx, S):
    """A permit on a desk: stamped APPROVED at p['stamp_at'], then padlocked at p['lock_at']."""
    frect(ctx, -300, -300, W + 600, H + 600, P["wood"])
    layer(ctx, S, 0.3, lambda: [line(ctx, -300, y, W + 300, y + 40, P["wood2"], 3) for y in range(-100, H + 100, 70)])
    st = S.bt(S.p.get("stamp_at", 0.2)); lk = S.bt(S.p.get("lock_at", 1))
    def m():
        paper_sheet(ctx, 960, 560, 640, 820, -0.03, 9)
        text(ctx, "PERMIT", 960, 260, 70, P["ink"], family="Gelasio", align="center")
        k = prog(S.lt, st, 0.25)
        if k > 0:
            sc = 1.6 - 0.6 * eo(k)
            stamp_mark(ctx, 960, 760, 1.6 * sc, "APPROVED", c=P["teal"], a=k)
        # rubber stamp coming down
        if st - 0.6 < S.lt < st + 0.6:
            y = 700 - 260 * abs(S.lt - st) / 0.6
            frect(ctx, 900, y - 170, 120, 70, P["wood2"], r=10); frect(ctx, 940, y - 260, 40, 100, P["wood2"], r=10)
        k2 = back(prog(S.lt, lk, 0.5))
        if k2 > 0:
            ctx.save(); ctx.translate(1300, 420); ctx.scale(k2, k2); padlock(ctx, 0, 0, 2.0, closed=ss(prog(S.lt, lk + 0.5, 0.4))); ctx.restore()
            # chain across the page
            f = ss(prog(S.lt, lk + 0.3, 0.8))
            for i in range(int(18 * f)):
                ctx.save(); ctx.translate(640 + i * 36, 480 + i * 2); ctx.scale(1, 0.6)
                ctx.arc(0, 0, 16, 0, 2 * math.pi); ctx.set_line_width(7); col(ctx, P["grey2"]); ctx.stroke(); ctx.restore()
    layer(ctx, S, 1.0, m)


def law_building_shot(ctx, S):
    """Agency building with a glowing law document; check mark at p['check_at']. Officials stand on the steps."""
    sky(ctx, P["sky"], P["sky2"])
    layer(ctx, S, 0.2, lambda: (sun(ctx, 1700, 200, 60), drift_clouds(ctx, S, 160, 3, 11)))
    def m():
        ground(ctx, 900, P["sage"])
        columns_facade(ctx, 700, 900, 980, 420, 1.0, 8)
        for j, x in enumerate([560, 680, 820]):
            person(ctx, x, 900, 0.8, suit=[P["navy"], P["grey2"], P["navy2"]][j], t=S.t, seed=40 + j, tie=P["white"], facing=1)
        k = back(prog(S.lt, S.bt(S.p.get("doc_at", 0)) + 0.3, 0.7))
        if k > 0:
            ctx.save(); ctx.translate(1480, 520); ctx.scale(k, k)
            for r in range(6, 0, -1): circle(ctx, 0, 0, 160 + r * 26, P["gold"], 0.06)
            paper_sheet(ctx, 0, 0, 320, 400, 0.04, 6)
            text(ctx, S.p.get("doc_title", "THE LAW"), 0, -148, 40 if len(S.p.get("doc_title", "THE LAW")) <= 9 else 34, P["ink"], family="Gelasio", align="center")
            kc = back(prog(S.lt, S.bt(S.p.get("check_at", 0.5)), 0.5))
            if kc > 0: circle(ctx, 110, 150, 60 * kc, P["teal"]); check_mark(ctx, 110, 150, 1.6 * kc, P["white"])
            ctx.restore()
    layer(ctx, S, 1.0, m)


def debate_shot(ctx, S):
    """Balance scale: p left/right = lists of short points, heads left_head/right_head; left points arrive across beat
    p['left_at']..p['right_at'], right points from p['right_at'] to the end. Scale tips toward the side speaking."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    layer(ctx, S, 0.3, lambda: (circle(ctx, W / 2, 560, 420, P["cream"]), circle(ctx, W / 2, 560, 300, shade(P["cream"], 1.03))))
    L, R = S.p.get("left", []), S.p.get("right", [])
    la, ra = S.bt(S.p.get("left_at", 0)), S.bt(S.p.get("right_at", 1))
    end = S.sd - 1.0
    def times(n, a, b): return [a + 0.5 + i * (b - a - 1.0) / max(1, n) for i in range(n)]
    lt_, rt_ = times(len(L), la, ra), times(len(R), ra, end)
    nl = sum(S.lt > x for x in lt_); nr = sum(S.lt > x for x in rt_)
    tilt = 0.10 * (nr - nl) / 3 + 0.02 * math.sin(S.t * 1.3)
    def m():
        pans = balance(ctx, W / 2, 1010, 1.0, tilt, S.t)
        for side, (px, py) in zip((-1, 1), pans):
            n = nl if side < 0 else nr
            for i in range(n):
                circle(ctx, px - 50 + i * 50, py - 12, 20, P["teal"] if side < 0 else P["brick"])
        person(ctx, 170, 990, 0.95, suit=P["teal"], t=S.t, seed=50, ra=(1.9 + 0.15 * math.sin(S.t * 3), 0.3) if S.lt < ra else (0.2, 0.2), tie=P["white"])
        person(ctx, W - 170, 990, 0.95, suit=P["brick"], t=S.t, seed=51, facing=-1, ra=(1.9 + 0.15 * math.sin(S.t * 3), 0.3) if S.lt >= ra else (0.2, 0.2), skirt=True, hairstyle=1)
    layer(ctx, S, 1.0, m)
    # heads + points (screen space so they stay readable)
    for side, head, pts, ts, x0 in ((-1, S.p.get("left_head", "SUPPORTERS SAY"), L, lt_, 70), (1, S.p.get("right_head", "CRITICS SAY"), R, rt_, W - 70 - 560)):
        k = ss(prog(S.lt, (la if side < 0 else ra), 0.5))
        if k <= 0: continue
        frect(ctx, x0, 70, 560, 70, P["teal"] if side < 0 else P["brick"], k, r=10)
        text(ctx, head, x0 + 280, 118, 38, P["white"], align="center", a=k)
        y = 190
        for i, (pt, t0) in enumerate(zip(pts, ts)):
            kk = back(prog(S.lt, t0, 0.5))
            if kk <= 0: continue
            ls = wrap(ctx, pt, 34, 500)
            h = 26 + 44 * len(ls)
            ctx.save(); ctx.translate(x0 + 280, y + h / 2); ctx.scale(kk, kk); ctx.rotate(0.012 * (1 if i % 2 else -1))
            frect(ctx, -280 + 6, -h / 2 + 8, 560, h, P["shadow"], 0.15, r=8)
            frect(ctx, -280, -h / 2, 560, h, P["white"], r=8)
            for j, ln in enumerate(ls): text(ctx, ln, -250, -h / 2 + 50 + j * 44, 34, P["ink"])
            ctx.restore()
            y += h + 18


def closing_shot(ctx, S):
    """Sunrise hilltop: a figure looks over a landscape of turbines, power lines, a pipeline and a town;
    the closing question and comment/subscribe buttons appear."""
    sky(ctx, P["dusk2"], P["dusk"])
    layer(ctx, S, 0.15, lambda: (sun(ctx, 1450, 640, 110, glow=0.5), drift_clouds(ctx, S, 200, 3, 17, 0.6)))
    hist = S.p.get("style") == "history"
    def far():
        hills(ctx, 760, 50, shade(P["hill"], 0.95), 40, 0.8)
        if not hist:
            for k, x in enumerate([1150, 1300, 1450, 1650, 1800]): turbine(ctx, x, hill_y(x, 760, 50, 40, 0.8) + 8, 0.45, S.t, ang0=k)
        else:
            for k, x in enumerate([1150, 1320, 1500, 1700, 1850]): tree(ctx, x, hill_y(x, 760, 50, 40, 0.8) + 8, 0.8, kind=k % 2)
        for k, x in enumerate([700, 820, 940, 1060]): house(ctx, x, hill_y(x, 760, 50, 40, 0.8) + 10, 0.5, lit=1)
    layer(ctx, S, 0.45, far)
    def near():
        hills(ctx, 880, 40, P["hill2"], 41, 0.6)
        if not hist: pipeline(ctx, -100, 900, 900, 0.8, 1.0)
        hills(ctx, 980, 90, shade(P["sage2"], 0.8), 43, 0.4, -300, 900)
        person(ctx, 640, hill_y(640, 980, 90, 43, 0.4) + 6, 1.0, suit=P["teal"], t=S.t, seed=60, facing=1, la=(0.1, 0.2), ra=(0.1, 0.2), hairstyle=1, skirt=True)
    layer(ctx, S, 0.9, near)
    q = S.p.get("question", "")
    k = ss(prog(S.lt, S.bt(S.p.get("question_at", 0)), 1.0))
    if q and k > 0:
        text(ctx, "WHAT DO YOU THINK?", W / 2, 120, 40, P["brick2"], align="center", a=k)
        lines_ = wrap(ctx, q, 72, 1500, family="Gelasio")
        for i, ln in enumerate(lines_):
            text(ctx, ln, W / 2 + 3, 220 + i * 86 + 3, 72, P["shadow"], family="Gelasio", align="center", a=0.2 * k)
            text(ctx, ln, W / 2, 220 + i * 86, 72, P["ink"], family="Gelasio", align="center", a=k)
        kb = back(prog(S.lt, S.bt(S.p.get("question_at", 0)) + 1.2, 0.5))
        if kb > 0:
            y = 240 + len(lines_) * 86
            for lab, x, c in (("COMMENT BELOW", W / 2 - 200, P["teal"]), ("SUBSCRIBE", W / 2 + 200, P["brick"])):
                ctx.save(); ctx.translate(x, y); ctx.scale(kb, kb)
                w = text_w(ctx, lab, 38) + 70
                frect(ctx, -w / 2, -40, w, 76, c, r=38); text(ctx, lab, 0, 13, 38, P["white"], align="center"); ctx.restore()


# =============================== HISTORY ===============================
def C(name, default="brick"):
    v = name or default
    return P[v] if v in P else hx(v)


def world_map_shot(ctx, S):
    """World map. p: view [lon, lat, px_per_deg] (start) and view_to (end, camera glides between them);
    highlight [{"iso": ["GBR"], "color": "brick", "at": 0}], arrows [{"from": [lon,lat], "to": [lon,lat], "at": 1, "color": "brick"}],
    pins [{"text": "LONDON", "lonlat": [lon,lat], "at": 0}]."""
    frect(ctx, -300, -300, W + 600, H + 600, P["water"])
    for k in range(-30, 70): line(ctx, k * 48, 0, k * 48 - 700, H, shade(P["water"], 1.12), 1.4, a=0.35)
    v0 = S.p.get("view", [-30, 40, 9]); v1 = S.p.get("view_to", v0)
    u = ss(S.lt / max(S.sd, 0.1))
    view = (lerp(v0[0], v1[0], u), lerp(v0[1], v1[1], u), lerp(v0[2], v1[2], u))
    hl = {}
    for h in S.p.get("highlight", []):
        a = ss(prog(S.lt, S.bt(h.get("at", 0)), 0.8))
        if a > 0:
            for iso in h["iso"]: hl[iso] = (C(h.get("color")), 0.85 * a)
    world_map(ctx, view, land=P["cream"], border=shade(P["cream"], 0.82), highlight=hl)
    for ar in S.p.get("arrows", []):
        f = ss(prog(S.lt, S.bt(ar.get("at", 0)), 1.6))
        if f > 0:
            arrow_curve(ctx, world_xy(*ar["from"], view), world_xy(*ar["to"], view), f, C(ar.get("color")), 9, ar.get("bend", 0.25))
    for pn in S.p.get("pins", []):
        k = back(prog(S.lt, S.bt(pn.get("at", 0)), 0.5))
        if k <= 0: continue
        x, y = world_xy(*pn["lonlat"], view)
        circle(ctx, x, y, 12 * k, P["ink"]); circle(ctx, x, y, 5 * k, P["white"])
        w = text_w(ctx, pn["text"], 30) + 30
        ctx.save(); ctx.translate(x, y - 30); ctx.scale(k, k)
        frect(ctx, -w / 2, -44, w, 46, P["ink"], 0.85, r=6); text(ctx, pn["text"], 0, -11, 30, P["white"], align="center"); ctx.restore()


def timeline_shot(ctx, S):
    """Timeline. p: nodes [{"year": "1765", "label": "Stamp Act", "at": 0}] (2-6 nodes); the line draws and nodes pop at their beats.
    Optional p['y'] moves the line (default 470; ~620 leaves room for top-left fact cards)."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    nodes = S.p.get("nodes", [])
    n = max(1, len(nodes)); x0, x1 = S.p.get("pad", 200), W - S.p.get("pad", 200)
    xs = [x0 + (x1 - x0) * (i / (n - 1) if n > 1 else 0.5) for i in range(n)]
    def m():
        for k in range(0, H, 54): line(ctx, -300, k, W + 300, k, P["cream"], 2)
        y = S.p.get("y", 470)
        f = ss(prog(S.lt, 0.2, 1.2))
        line(ctx, 120, y, lerp(120, W - 120, f), y, P["ink"], 8)
        for i, (nd, x) in enumerate(zip(nodes, xs)):
            k = back(prog(S.lt, S.bt(nd.get("at", i)), 0.6))
            if k <= 0: continue
            up = i % 2 == 0
            circle(ctx, x, y, 22 * k, P["brick"]); circle(ctx, x, y, 10 * k, P["paper"])
            ctx.save(); ctx.translate(x, y); ctx.scale(k, k)
            line(ctx, 0, -30 if up else 30, 0, -110 if up else 110, P["ink"], 3)
            text(ctx, nd["year"], 0, -130 if up else 190, 64, P["brick2"], family="Gelasio", align="center")
            ls = wrap(ctx, nd.get("label", ""), 32, 300)
            for j, ln in enumerate(ls):
                text(ctx, ln, 0, (-210 - (len(ls) - 1 - j) * 40) if up else (245 + j * 40), 32, P["ink"], align="center")
            ctx.restore()
    layer(ctx, S, 1.0, m)


def assembly_shot(ctx, S):
    """18th/19th-century assembly hall: delegates in coats around a table; one stands to speak at p['speak_at'];
    a delegate signs with a quill at p['sign_at']. p['hats']: 'wig' (default) or 'top' or 'tricorn'."""
    frect(ctx, -300, -300, W + 600, H + 600, hx("e7d6b5"))
    def bg():
        for k in range(4):
            x = 240 + k * 440
            frect(ctx, x, 120, 200, 420, P["sky"], r=0)
            ctx.arc(x + 100, 120, 100, math.pi, 2 * math.pi); col(ctx, P["sky"]); ctx.fill()
            line(ctx, x + 100, 20, x + 100, 540, P["white"], 8); line(ctx, x, 330, x + 200, 330, P["white"], 8)
            frect(ctx, x - 20, 540, 240, 20, P["white"])
            ctx.save(); ctx.translate(x + 100, 560); g = cairo.LinearGradient(0, 0, 60, 380)
            g.add_color_stop_rgba(0, 1, 0.97, 0.85, 0.25); g.add_color_stop_rgba(1, 1, 0.97, 0.85, 0)
            ctx.move_to(-100, 0); ctx.line_to(100, 0); ctx.line_to(220, 380); ctx.line_to(20, 380); ctx.close_path(); ctx.set_source(g); ctx.fill(); ctx.restore()
        frect(ctx, -300, 740, W + 600, 600, P["wood"])
        for k in range(-6, 30): line(ctx, k * 90, 740, k * 90 - 160, H, P["wood2"], 3)
    layer(ctx, S, 0.3, bg)
    hat = S.p.get("hats", "wig")
    sp = S.bt(S.p["speak_at"]) if "speak_at" in S.p else 1e9
    sg = S.bt(S.p["sign_at"]) if "sign_at" in S.p else 1e9
    def m():
        coats = [P["navy"], P["brick2"], P["teal"], P["ochre2"], P["grey2"], P["navy2"], P["sage2"]]
        xs = [380, 560, 740, 1180, 1360, 1540]
        for j, x in enumerate(xs):
            speaking = j == 4 and S.lt > sp
            gest = (2.0 + 0.25 * math.sin(S.t * 3), 0.4) if speaking else (0.25, 0.3)
            person(ctx, x, 880 - (40 if speaking else 0), 0.95, suit=coats[j], t=S.t, seed=70 + j, facing=1 if x < 960 else -1,
                   ra=gest, la=(0.2, 0.3), hat=hat if hat != "none" else None, coat=True, hairstyle=2 if hat == "wig" else 0)
        # table
        frect(ctx, 260, 820, 1400, 30, hx("2f5a3f"), r=6)
        frect(ctx, 280, 850, 1360, 120, hx("244832"))
        for x in (300, 1600): frect(ctx, x, 850, 24, 200, P["wood2"])
        paper_sheet(ctx, 960, 815, 300, 46, 0.0, 0)
        circle(ctx, 1120, 808, 14, P["ink"])
        if S.lt > sg:
            k = ss(prog(S.lt, sg, 0.6))
            person(ctx, 960, 900, 1.0, suit=P["navy"], t=S.t, seed=77, ra=(0.9 + math.sin(S.t * 9) * 0.1, 0.9), la=(0.3, 0.4), hat=hat if hat != "none" else None, coat=True, hairstyle=2)
            line(ctx, 1010, 800, 1040, 740, P["white"], 5)
            n = int(clamp((S.lt - sg - 0.5) / 2.5) * 30)
            ctx.move_to(880, 822)
            for i in range(n): ctx.line_to(880 + i * 5, 822 + math.sin(i * 1.4) * 4)
            ctx.set_line_width(2.4); col(ctx, P["ink"]); ctx.stroke()
        else:
            line(ctx, 1110, 800, 1135, 760, P["white"], 5)
    layer(ctx, S, 1.0, m)


def army_shot(ctx, S):
    """Soldiers march across a field. p: left {"color","hat","flag"} marches right; optional right {...} marches left;
    smoke (cannon/musket) at p['clash_at']."""
    landscape_base(ctx, S, seed=31)
    L = S.p.get("left", {"color": "brick", "hat": "shako"}); R = S.p.get("right")
    ca = S.bt(S.p["clash_at"]) if "clash_at" in S.p else 1e9
    def m():
        ground(ctx, 860, P["hill2"])
        arrive = ss(clamp(S.lt / max(2.5, min(ca, 8.0))))
        for side, cfg in ((1, L), (-1, R)):
            if not cfg: continue
            c = C(cfg.get("color"))
            moving = arrive < 1
            for row in range(2):
                for i in range(6):
                    start = -760 + i * 110 + row * 55; end = 90 + i * 100 + row * 50
                    if side < 0: start, end = W - start, W - end
                    x = lerp(start, end, arrive)
                    y = 960 + row * 70
                    person(ctx, x, y, 0.75, suit=c, t=S.t, seed=80 + i + row * 7, facing=side, walk=S.t * 6 + i if moving else None,
                           hat=cfg.get("hat", "shako"), ra=(0.5, -0.4), la=(0.15, 0.2), coat=True)
                    line(ctx, x + side * 30, y - 150 * 0.75, x + side * 40, y - 300 * 0.75, P["wood2"], 4)
            fx = lerp(-760 + 5 * 110 + 55, 90 + 5 * 100 + 50, arrive) + 120
            if side < 0: fx = W - fx
            line(ctx, fx, 1010, fx, 700, P["wood2"], 6)
            fc = C(cfg.get("flag", cfg.get("color")))
            ctx.move_to(fx, 700)
            for j in range(9):
                u = j / 8; ctx.line_to(fx + side * u * 140, 700 + math.sin(u * 5 - S.t * 4) * 8 * u)
            for j in range(8, -1, -1):
                u = j / 8; ctx.line_to(fx + side * u * 140, 790 + math.sin(u * 5 - S.t * 4) * 8 * u)
            ctx.close_path(); col(ctx, fc); ctx.fill()
        if S.lt > ca:
            for i in range(14):
                ph = ((S.lt - ca) * 0.25 + i / 14) % 1
                circle(ctx, 620 + i * 50 + math.sin(i) * 40, 900 - ph * 260, 30 + ph * 60, P["white"], 0.6 * (1 - ph))
    layer(ctx, S, 1.0, m)


def ships_shot(ctx, S):
    """Sailing ships cross the sea. p: count (1-4), sail colour, flag colour, direction 1 (left->right) or -1, coast (bool)."""
    sky(ctx, P["sky"], P["sky2"])
    layer(ctx, S, 0.15, lambda: (sun(ctx, 1550, 230, 60), drift_clouds(ctx, S, 170, 4, 41)))
    n = S.p.get("count", 3); d = S.p.get("direction", 1)
    def m():
        if S.p.get("coast"):
            hills(ctx, 640, 60, P["hill2"], 44, 1.0, 1200 if d > 0 else -300, W + 300 if d > 0 else 700)
        waves(ctx, 640, S.t, shade(P["water"], 0.85), 8, 1)
        for i in range(n):
            x = (-300 + i * 520 + S.lt * 55) if d > 0 else (W + 300 - i * 520 - S.lt * 55)
            ship(ctx, x, 700 + (i % 2) * 60, 0.8 + 0.15 * (i % 2), S.t + i, sail=C(S.p.get("sail", "white")), flagc=C(S.p.get("flag", "brick")))
        waves(ctx, 760, S.t, P["water"], 10, 2)
        waves(ctx, 900, S.t, shade(P["water"], 1.1), 12, 3)
    layer(ctx, S, 1.0, m)


def throne_shot(ctx, S):
    """Throne room: a crowned ruler (generic) stands before a throne; courtiers bow at p['bow_at']; the ruler holds out a decree at p['decree_at']."""
    frect(ctx, -300, -300, W + 600, H + 600, hx("6b3b2e"))
    def bg():
        for k in range(8): frect(ctx, k * 280 - 60, 0, 90, 820, hx("7d4636")); frect(ctx, k * 280 - 60, 0, 14, 820, hx("8f5442"))
        frect(ctx, -300, 800, W + 600, 600, hx("c9a46a"))
        poly(ctx, [(820, 1080), (900, 800), (1020, 800), (1100, 1080)], P["brick"])
        for side in (-1, 1):
            for j in range(5): frect(ctx, (W / 2 + side * 260) - 30 + j * 0, 160 + j * 0, 60, 520, P["brick2"] if j % 2 else P["brick"])
    layer(ctx, S, 0.3, bg)
    bw = S.bt(S.p["bow_at"]) if "bow_at" in S.p else 1e9
    dc = S.bt(S.p["decree_at"]) if "decree_at" in S.p else 1e9
    def m():
        # throne
        frect(ctx, 860, 380, 200, 420, P["gold"], r=30); frect(ctx, 890, 410, 140, 300, P["brick"], r=20)
        frect(ctx, 840, 700, 240, 60, P["ochre2"], r=10)
        dec = S.lt > dc
        person(ctx, 960, 860, 1.25, suit=hx("5a2d6b"), t=S.t, seed=90, hat="crown", ra=(1.4, 0.2) if dec else (0.2, 0.2), la=(0.2, 0.2), coat=True, hair=HAIR[2])
        if dec:
            k = back(prog(S.lt, dc, 0.5))
            ctx.save(); ctx.translate(1075, 700); ctx.scale(k, k); paper_sheet(ctx, 40, 0, 90, 120, 0.1, 4, c=hx("f1e3bf")); ctx.restore()
        b = ss(prog(S.lt, bw, 0.8))
        for j, x in enumerate([360, 540, 1380, 1560]):
            f = 1 if x < 960 else -1
            ctx.save(); ctx.translate(x, 1000); ctx.rotate(f * 0.35 * b); ctx.translate(-x, -1000)
            person(ctx, x, 1000, 0.95, suit=[P["navy"], P["teal"], P["ochre2"], P["sage2"]][j], t=S.t, seed=91 + j, facing=f, coat=True, hat="wig" if j % 2 else None)
            ctx.restore()
    layer(ctx, S, 1.0, m)


def crowd_shot(ctx, S):
    """Town square crowd raising fists and signs at p['raise_at']. p: period 'old' (tricorns, top hats) or 'modern', signs list of icons."""
    sky(ctx, P["dusk2"], P["dusk"]) if S.p.get("mood") == "dusk" else sky(ctx, P["sky"], P["sky2"])
    def bg():
        for k, x in enumerate([60, 360, 640, 1240, 1540, 1820]):
            h = 300 + (k * 53) % 120
            frect(ctx, x - 130, 780 - h, 260, h, [P["brick"], P["stone"], P["ochre"], P["cream"]][k % 4])
            poly(ctx, [(x - 145, 780 - h), (x, 700 - h), (x + 145, 780 - h)], P["wood2"])
            for r in range(2):
                for q in range(3): frect(ctx, x - 100 + q * 75, 800 - h + r * 100, 40, 60, P["navy2"])
        columns_facade(ctx, 960, 790, 360, 260, 0.7, 5)
    layer(ctx, S, 0.35, bg)
    ra_ = S.bt(S.p.get("raise_at", 0.5)); old = S.p.get("period", "old") == "old"
    signs = S.p.get("signs", ["?", "no", None])
    def m():
        ground(ctx, 780, P["stone"])
        rng = random.Random(7)
        for row in range(3):
            for i in range(9):
                x = 120 + i * 210 + (row % 2) * 100 + rng.uniform(-30, 30); y = 880 + row * 90
                up = S.lt > ra_ + (i * 0.07)
                pump = math.sin(S.t * 5 + i) * 0.15
                sg = signs[(i + row) % len(signs)] if up and row == 2 and i % 3 == 0 else None
                hat = (["tricorn", "top", None][(i + row) % 3] if old else [None, "cap", None][(i + row) % 3])
                person(ctx, x, y, 0.7 + row * 0.08, suit=[P["navy"], P["brick2"], P["teal"], P["ochre2"], P["grey2"]][(i + row) % 5], t=S.t,
                       seed=100 + i + row * 10, facing=1 if i % 2 else -1, hat=hat, coat=old,
                       ra=(2.8 + pump, 0.1) if up else (0.2, 0.2), sign=sg, hairstyle=(i % 2))
    layer(ctx, S, 1.0, m)


def document_shot(ctx, S):
    """A parchment document: title p['title'] (e.g. 'TREATY OF PARIS'), lines write in with a quill, wax seal at p['seal_at']."""
    frect(ctx, -300, -300, W + 600, H + 600, P["wood"])
    layer(ctx, S, 0.3, lambda: [line(ctx, -300, y, W + 300, y + 40, P["wood2"], 3) for y in range(-100, H + 100, 70)])
    def m():
        DX = S.p.get("x", 1220)
        ctx.save(); ctx.translate(DX, 560); ctx.rotate(-0.02)
        frect(ctx, -350 + 10, -470 + 12, 700, 940, P["shadow"], 0.2, r=10)
        frect(ctx, -350, -470, 700, 940, hx("f1e3bf"), r=10)
        ttl = S.p.get("title", "")
        ls = wrap(ctx, ttl, 54, 600, family="Gelasio")
        for j, ln in enumerate(ls): text(ctx, ln, 0, -370 + j * 62, 54, P["ink"], family="Gelasio", align="center")
        n = 14; f = clamp(S.lt / max(1.0, S.sd * 0.6))
        y0 = -370 + len(ls) * 62 + 30
        for i in range(n):
            u = clamp(f * n - i)
            if u <= 0: break
            ww = (520 if i % 4 != 3 else 280) * u
            ctx.move_to(-270, y0 + i * 44)
            for q in range(int(ww / 8)): ctx.line_to(-270 + q * 8, y0 + i * 44 + math.sin(q * 1.7 + i) * 3)
            ctx.set_line_width(3); col(ctx, shade(P["ink"], 1.4)); ctx.stroke()
        if "seal_at" in S.p:
            k = back(prog(S.lt, S.bt(S.p["seal_at"]), 0.4))
            if k > 0:
                circle(ctx, 220, 360, 70 * k, P["brick2"]); circle(ctx, 220, 360, 48 * k, P["brick"])
                text(ctx, S.p.get("seal_text", "★"), 220, 378, 46 * k, P["brick2"], align="center")
        ctx.restore()
        # quill
        qx = -270 + DX + 520 * ((f * 14) % 1); qy = 560 + y0 + int(f * 14) * 44 - 20
        if f < 1:
            ctx.save(); ctx.translate(qx, qy); ctx.rotate(-0.6)
            ctx.move_to(0, 0); ctx.curve_to(30, -120, 60, -200, 40, -280); ctx.curve_to(10, -200, -10, -100, 0, 0); col(ctx, P["white"]); ctx.fill()
            line(ctx, 0, 0, 30, -200, P["grey"], 2); ctx.restore()
    layer(ctx, S, 1.0, m)


# =============================== COURTS & SECRETS ===============================
def bubble(ctx, x, y, txt, k, c=None, tail=1, size=46):
    """Speech bubble centred at (x, y) scaled by k; tail points down-left (tail=-1) or down-right (tail=1)."""
    if k <= 0: return
    c = c or P["white"]
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k)
    w = text_w(ctx, txt, size) + 70; h = size + 50
    frect(ctx, -w / 2 + 6, -h / 2 + 8, w, h, P["shadow"], 0.18, r=h / 2)
    poly(ctx, [(tail * 10, h / 2 - 6), (tail * 60, h / 2 + 50), (tail * 50, h / 2 - 6)], c)
    frect(ctx, -w / 2, -h / 2, w, h, c, r=h / 2)
    text(ctx, txt, 0, size * 0.36, size, P["ink"], align="center")
    ctx.restore()


def courtroom_bg(ctx, S):
    frect(ctx, -300, -300, W + 600, H + 600, P["cream"])
    for k in range(-1, 9):  # tall windows with light shafts
        x = 120 + k * 240
        frect(ctx, x, 70, 120, 330, shade(P["sky"], 1.02), r=60)
        frect(ctx, x + 57, 70, 6, 330, P["cream"]); frect(ctx, x, 230, 120, 6, P["cream"])
    poly(ctx, [(240, 400), (360, 400), (560, 900), (300, 900)], P["white"], 0.10)
    poly(ctx, [(1440, 400), (1560, 400), (1700, 900), (1460, 900)], P["white"], 0.10)
    frect(ctx, -300, 430, W + 600, 470, P["wood"])  # wainscot
    for k in range(-2, 16): frect(ctx, k * 150 + 20, 460, 110, 400, shade(P["wood"], 1.08), r=6)
    frect(ctx, -300, 900, W + 600, 400, P["wood2"])  # floor
    for k in range(-6, 30): line(ctx, k * 90, 900, k * 90 - 160, H + 40, shade(P["wood2"], 0.9), 3)


def courtroom_shot(ctx, S):
    """Courtroom interior: a robed judge at a raised bench (generic scales emblem, flags), defense table left,
    prosecution table right. p: gavel_at (judge strikes the gavel), asks ["LEFT TEXT","RIGHT TEXT"] + asks_at
    (speech bubbles from the defense / prosecution tables), verdict "6 MONTHS" + verdict_at (card drops in over the bench),
    podium_at (a defendant walks to the lectern and speaks), zoom (e.g. 1.3) + focus [x, y] to frame part of the room."""
    z = S.p.get("zoom", 1.0); fx, fy = S.p.get("focus", (W / 2, H / 2))
    ctx.translate(fx, fy); ctx.scale(z, z); ctx.translate(-fx, -fy)
    layer(ctx, S, 0.3, lambda: courtroom_bg(ctx, S))
    ga = S.bt(S.p["gavel_at"]) if "gavel_at" in S.p else 1e9
    pa = S.bt(S.p["podium_at"]) if "podium_at" in S.p else 1e9
    def bench():
        flag(ctx, 540, 250, 0.9, S.t, 560); flag(ctx, 1260, 250, 0.9, S.t + 1.1, 560)
        # emblem: generic scales on a round plaque (no seal)
        circle(ctx, 960, 250, 92, P["ochre2"]); circle(ctx, 960, 250, 80, P["paper"])
        line(ctx, 905, 235, 1015, 235, P["ochre2"], 6); line(ctx, 960, 200, 960, 295, P["ochre2"], 6)
        for sx in (-50, 50): ctx.arc(960 + sx, 250, 20, 0, math.pi); col(ctx, P["ochre2"]); ctx.fill()
        frect(ctx, 925, 292, 70, 10, P["ochre2"], r=4)
        # judge (behind the bench) with gavel
        dt = S.lt - ga
        if dt < -0.5: ang = 1.7
        elif dt < 0: ang = lerp(1.7, 2.8, ss((dt + 0.5) / 0.5))
        elif dt < 0.12: ang = lerp(2.8, 1.7, dt / 0.12)
        else: ang = 1.7 + 0.12 * math.exp(-dt * 6) * math.sin(dt * 30)
        _, hand = person(ctx, 960, 910, 1.5, suit=P["ink"], t=S.t, seed=3, la=(0.2, 0.9), ra=(ang, 0.35), hair=HAIR[2], hairstyle=0)
        line(ctx, hand[0], hand[1], hand[0] + 30, hand[1] - 34, P["wood2"], 9)
        ctx.save(); ctx.translate(hand[0] + 34, hand[1] - 40); ctx.rotate(-0.85)
        frect(ctx, -30, -16, 60, 32, P["wood2"], r=6); frect(ctx, -34, -16, 8, 32, P["ochre2"]); frect(ctx, 26, -16, 8, 32, P["ochre2"])
        ctx.restore()
        frect(ctx, 600, 680, 720, 240, P["wood2"], r=8); frect(ctx, 580, 662, 760, 30, shade(P["wood"], 1.2), r=6)
        for k in range(4): frect(ctx, 630 + k * 170, 715, 140, 180, shade(P["wood2"], 1.15), r=6)
        frect(ctx, 1080, 646, 80, 18, P["wood"], r=4)  # sound block
        if 0 <= dt < 0.5:
            a = 1 - dt / 0.5
            for k in range(5):
                ang2 = -math.pi / 2 + (k - 2) * 0.45
                line(ctx, 1120 + math.cos(ang2) * 50, 630 + math.sin(ang2) * 50, 1120 + math.cos(ang2) * (80 + dt * 120), 630 + math.sin(ang2) * (80 + dt * 120), P["ochre"], 6, a)
    layer(ctx, S, 0.6, bench)
    def tables():
        # defense (left) and prosecution (right) seated at tables
        for j, (x, su, sd, fc) in enumerate([(330, P["navy2"], 21, 1), (500, P["grey2"], 22, 1), (1420, P["teal"], 23, -1), (1590, P["navy"], 24, -1)]):
            person(ctx, x, 1010, 0.95, suit=su, t=S.t, seed=sd, facing=fc, la=(0.6, 0.9), ra=(0.6, 0.9), tie=P["white"] if j != 3 else P["brick"], skirt=(j == 2), hairstyle=1 if j == 2 else (2 if j == 1 else 0), hair=HAIR[2] if j == 1 else None)
        for x0 in (200, 1320):
            frect(ctx, x0, 868, 400, 26, shade(P["wood"], 1.3), r=5); frect(ctx, x0 + 20, 894, 360, 190, shade(P["wood2"], 0.8))
            frect(ctx, x0 + 50, 920, 140, 130, shade(P["wood2"], 0.95), r=6); frect(ctx, x0 + 210, 920, 140, 130, shade(P["wood2"], 0.95), r=6)
            paper_sheet(ctx, x0 + 120, 862, 120, 18, 0.05, 0); paper_sheet(ctx, x0 + 270, 862, 110, 18, -0.04, 0)
        # defendant walks to the lectern
        if S.lt > pa - 2.0:
            k = ss(prog(S.lt, pa - 1.6, 1.4))
            x = lerp(500, 820, k)
            speak = S.lt > pa
            person(ctx, x, 1060, 1.0, suit=P["grey2"], t=S.t, seed=22, facing=1, walk=S.t * 7 if 0 < k < 1 else None, hair=HAIR[2], hairstyle=2,
                   la=(0.15, 0.2), ra=((0.9 + 0.15 * math.sin(S.t * 4)) if speak else 0.15, 0.6 if speak else 0.2), tie=P["white"])
            frect(ctx, 880, 880, 90, 200, P["wood"], r=6); frect(ctx, 860, 865, 130, 26, P["wood2"], r=6)
    layer(ctx, S, 1.0, tables)
    if "asks" in S.p:
        t0 = S.bt(S.p.get("asks_at", 0.3))
        bubble(ctx, 430, 640, S.p["asks"][0], back(prog(S.lt, t0, 0.5)), tail=-1)
        if len(S.p["asks"]) > 1: bubble(ctx, 1490, 640, S.p["asks"][1], back(prog(S.lt, t0 + 1.0, 0.5)), tail=1)
    if "verdict" in S.p:
        k = back(prog(S.lt, S.bt(S.p.get("verdict_at", 0.5)), 0.6))
        if k > 0:
            ctx.save(); ctx.translate(S.p.get("verdict_x", 1440), 200 - 120 * (1 - k)); ctx.rotate(-0.02)
            w = text_w(ctx, S.p["verdict"], 84, family="Gelasio") + 110
            frect(ctx, -w / 2 + 8, -80, w, 170, P["shadow"], 0.2 * k, r=10)
            frect(ctx, -w / 2, -90, w, 170, P["paper"], k, r=10); frect(ctx, -w / 2, -90, w, 16, P["brick"], k, r=6)
            text(ctx, S.p.get("verdict_head", "SENTENCE"), 0, -30, 30, P["brick2"], align="center", a=k)
            text(ctx, S.p["verdict"], 0, 55, 84, P["ink"], family="Gelasio", align="center", a=k)
            ctx.restore()


def envelope(ctx, x, y, s, c=None, a=1.0, rot=0.0):
    c = c or P["white"]
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    frect(ctx, -40 * s + 3, -26 * s + 4, 80 * s, 52 * s, P["shadow"], 0.15 * a, r=4 * s)
    frect(ctx, -40 * s, -26 * s, 80 * s, 52 * s, c, a, r=4 * s)
    ctx.move_to(-40 * s, -24 * s); ctx.line_to(0, 6 * s); ctx.line_to(40 * s, -24 * s)
    ctx.set_line_width(3 * s); col(ctx, P["grey2"], a); ctx.stroke()
    ctx.restore()


def diary_email_shot(ctx, S):
    """Home office at night: a diary fills with handwritten notes beside a laptop; envelopes fly along an arc to a house
    (family) from p['send_at']. p: stamp_at ('CLASSIFIED' stamp on the diary), hack_at (a hooded hacker at a red-glowing
    laptop intercepts copies of the envelopes), book_at (a hardcover book labelled p['book'] rises from the notes),
    house_label (default 'FAMILY')."""
    sky(ctx, hx("2c3b55"), hx("4c5d78"))
    layer(ctx, S, 0.15, lambda: [circle(ctx, (k * 397) % W, 60 + (k * 131) % 360, 2.5 + (k % 3), P["white"], 0.5 + 0.4 * math.sin(S.t * 2 + k)) for k in range(26)])
    sa = S.bt(S.p.get("send_at", 0.5)); st = S.bt(S.p["stamp_at"]) if "stamp_at" in S.p else 1e9
    ha = S.bt(S.p["hack_at"]) if "hack_at" in S.p else 1e9; bk = S.bt(S.p["book_at"]) if "book_at" in S.p else 1e9
    P0, P1 = (700, 640), (1500, 640)
    def arcpt(u, bend=-260):
        return (lerp(P0[0], P1[0], u), lerp(P0[1], P1[1], u) + bend * 4 * u * (1 - u))
    def far():
        hills(ctx, 860, 30, hx("3d4d63"), 3, 0.7)
        house(ctx, 1560, 870, 2.2, lit=1)
        lab = S.p.get("house_label", "FAMILY")
        frect(ctx, 1560 - text_w(ctx, lab, 34) / 2 - 24, 540, text_w(ctx, lab, 34) + 48, 56, P["paper"], r=28)
        text(ctx, lab, 1560, 580, 34, P["ink"], align="center")
    layer(ctx, S, 0.4, far)
    def near():
        # desk with lamp, diary, laptop
        frect(ctx, 120, 760, 820, 26, P["wood"], r=6); frect(ctx, 150, 786, 760, 300, P["wood2"])
        line(ctx, 230, 760, 280, 560, P["grey2"], 10); poly(ctx, [(240, 560), (330, 520), (360, 600)], P["ochre2"])
        poly(ctx, [(300, 580), (360, 600), (520, 760), (220, 760)], P["gold"], 0.12)
        # diary (open book)
        frect(ctx, 300, 700, 300, 66, P["brick2"], r=6)
        poly(ctx, [(310, 700), (450, 712), (450, 760), (310, 752)], P["white"]); poly(ctx, [(450, 712), (590, 700), (590, 752), (450, 760)], P["white"])
        n = int(clamp(S.lt / 4.0) * 10)
        for i in range(n):
            bx = 322 if i < 5 else 462; yy = 716 + (i % 5) * 8
            line(ctx, bx, yy, bx + 110 - (i * 13) % 40, yy, P["navy"], 2)
        if S.lt > st:
            k = prog(S.lt, st, 0.25)
            stamp_mark(ctx, 450, 660, 1.0 * (1.5 - 0.5 * eo(k)), "CLASSIFIED", c=P["brick"], a=k)
        # laptop
        poly(ctx, [(640, 600), (800, 600), (790, 720), (650, 720)], P["grey2"]); poly(ctx, [(650, 610), (790, 610), (782, 710), (658, 710)], hx("9fc3c6"))
        frect(ctx, 610, 720, 220, 16, P["grey"], r=5)
        # book
        kb = back(prog(S.lt, bk, 0.8))
        if kb > 0:
            ctx.save(); ctx.translate(1040, 520 + 60 * (1 - kb)); ctx.scale(kb, kb); ctx.rotate(-0.04)
            frect(ctx, -110 + 8, -150 + 10, 220, 300, P["shadow"], 0.25, r=8)
            frect(ctx, -110, -150, 220, 300, P["teal"], r=8); frect(ctx, -110, -150, 26, 300, shade(P["teal"], 0.8), r=6)
            frect(ctx, -70, -60, 160, 4, P["gold"]); frect(ctx, -70, 50, 160, 4, P["gold"])
            text(ctx, S.p.get("book", "MEMOIR"), 10, 10, 34, P["gold"], family="Gelasio", align="center")
            ctx.restore()
        # hacker
        kh = ss(prog(S.lt, ha, 0.8))
        if kh > 0:
            hxp, hyp = 1130, 950 + 200 * (1 - kh)
            circle(ctx, hxp, hyp - 210, 260, P["brick"], 0.10 + 0.05 * math.sin(S.t * 6))
            person(ctx, hxp, hyp + 40, 1.05, suit=hx("26262c"), t=S.t, seed=31, facing=-1, la=(0.9, 0.6), ra=(1.0, 0.5), hair=hx("26262c"), skin=hx("4a3f3a"))
            hy_ = hyp + 40 - (182 + 38) * 1.05
            ctx.arc(hxp, hy_ - 2, 36, math.pi * 0.8, math.pi * 2.2); col(ctx, hx("26262c")); ctx.fill()
            poly(ctx, [(hxp - 150, hyp - 90), (hxp - 10, hyp - 90), (hxp - 30, hyp - 20), (hxp - 130, hyp - 20)], P["grey2"])
            poly(ctx, [(hxp - 140, hyp - 84), (hxp - 20, hyp - 84), (hxp - 36, hyp - 28), (hxp - 124, hyp - 28)], hx("e0614a"))
            # dashed red intercept line from the arc
            ax, ay = arcpt(0.55)
            f = ss(prog(S.lt, ha + 0.4, 0.8))
            ex, ey = lerp(ax, hxp - 80, f), lerp(ay, hyp - 120, f)
            ctx.set_dash([18, 12], -S.t * 60); line(ctx, ax, ay, ex, ey, hx("e0614a"), 6); ctx.set_dash([])
            if f > 0.9:
                ka = back(prog(S.lt, ha + 1.2, 0.5))
                circle(ctx, ax, ay - 70, 38 * ka, hx("e0614a")); text(ctx, "!", ax, ay - 52, 54 * ka, P["white"], align="center")
    layer(ctx, S, 1.0, near)
    # envelopes along the arc (screen space over the scene)
    if S.lt > sa:
        dashf = ss(prog(S.lt, sa, 0.8))
        ctx.set_dash([10, 14]); ctx.move_to(*P0)
        for i in range(1, 41):
            if i / 40 > dashf: break
            ctx.line_to(*arcpt(i / 40))
        ctx.set_line_width(3); col(ctx, P["white"], 0.5); ctx.stroke(); ctx.set_dash([])
        for j in range(4):
            u = ((S.lt - sa) / 2.4 - j * 0.25)
            if u < 0: continue
            u = u % 1.0
            x, y = arcpt(u)
            envelope(ctx, x, y, 0.9, a=min(1, u * 8, (1 - u) * 8), rot=-0.3 + 0.6 * u)
            if S.lt > ha + 1.0 and 0.5 < u < 0.95:  # a copy peels off toward the hacker
                v = (u - 0.5) / 0.45
                envelope(ctx, lerp(arcpt(0.5)[0], 1050, v), lerp(arcpt(0.5)[1], 930, v), 0.75, c=hx("f2b8a8"), a=1 - v * 0.6, rot=0.4)


# =============================== MILITARY & JUSTICE ===============================
OLIVE, OLIVE2, DRESS = hx("6b7550"), hx("4f5a3a"), hx("2b3550")


def soldier(ctx, x, y, s, t, seed, dress=False, walk=None, facing=1, la=(0.08, 0.1), ra=(0.08, 0.1), salute=False):
    """Generic soldier: olive fatigues + patrol cap, or dark dress uniform + service cap. No insignia."""
    suit = DRESS if dress else OLIVE
    if salute: ra = (2.5, 1.9)
    person(ctx, x, y, s, suit=suit, pants=shade(suit, 0.85), t=t, seed=seed, walk=walk, facing=facing, la=la, ra=ra,
           hair=HAIR[0], hairstyle=0, tie=P["ink"] if dress else None)
    hy = y - 220 * s
    if dress:
        frect(ctx, x - 32 * s, hy - 26 * s, 64 * s, 14 * s, DRESS, r=4 * s)
        poly(ctx, [(x - 26 * s, hy - 26 * s), (x + 30 * s, hy - 26 * s), (x + 34 * s, hy - 44 * s), (x - 30 * s, hy - 44 * s)], DRESS)
        frect(ctx, x - 30 * s, hy - 16 * s, 60 * s, 5 * s, P["gold"])
    else:
        frect(ctx, x - 29 * s, hy - 40 * s, 58 * s, 26 * s, OLIVE2, r=5 * s)
        frect(ctx, x + (0 if facing > 0 else -34 * s), hy - 18 * s, 34 * s, 7 * s, OLIVE2, r=3 * s)


def base_gate_shot(ctx, S):
    """Military base entrance: stone sign p['sign'] (default 'ARMY POST'), guard booth, waving flag, barracks and a water tower;
    soldiers walk by. p: mood day|dusk, open_at (barrier arm rises and a jeep drives in), halfstaff (flag at half-staff)."""
    mood = S.p.get("mood", "day")
    sky(ctx, P["dusk2"], P["dusk"]) if mood == "dusk" else sky(ctx, P["sky"], P["sky2"])
    layer(ctx, S, 0.15, lambda: (sun(ctx, 1560, 520 if mood == "dusk" else 230, 70, glow=0.4), drift_clouds(ctx, S, 170, 4, 21)))
    def far():
        hills(ctx, 760, 40, P["hill"], 21, 0.7)
        for k in range(5):  # long low barracks
            x = 80 + k * 380
            frect(ctx, x, 640, 320, 130, [P["stone"], P["cream"]][k % 2]); frect(ctx, x - 10, 625, 340, 22, P["brick2"], r=4)
            for q in range(5): frect(ctx, x + 22 + q * 60, 672, 34, 40, P["navy2"], 0.85)
        line(ctx, 1640, 770, 1600, 470, P["grey2"], 8); line(ctx, 1720, 770, 1760, 470, P["grey2"], 8)  # water tower
        frect(ctx, 1580, 400, 200, 90, P["stone"], r=30); frect(ctx, 1580, 440, 200, 10, P["grey"])
    layer(ctx, S, 0.4, far)
    oa = S.bt(S.p["open_at"]) if "open_at" in S.p else 1e9
    def mid():
        ground(ctx, 800, P["sage"])
        poly(ctx, [(820, 800), (1100, 800), (1500, H + 40), (420, H + 40)], P["grey"])  # road
        for k in range(6): frect(ctx, 952, 830 + k * 50, 16, 26 + k * 4, P["white"], 0.8)
        # flag pole
        top = 260 + (120 if S.p.get("halfstaff") else 0)
        line(ctx, 330, 800, 330, 240, P["grey2"], 8); circle(ctx, 330, 236, 9, P["gold"])
        ctx.save(); ctx.translate(330, top)
        for r in range(7):  # simple striped flag (generic), waving
            for q in range(12):
                x0 = q * 16; dy = math.sin(S.t * 3 + q * 0.5) * 6 * (q / 12)
                frect(ctx, x0, r * 14 + dy, 17, 14, P["brick"] if r % 2 == 0 else P["white"])
        for q in range(6):
            dy = math.sin(S.t * 3 + q * 0.5) * 6 * (q / 12)
            frect(ctx, q * 16, dy, 17, 56, P["navy2"])
        ctx.restore()
        # guard booth + barrier
        frect(ctx, 1150, 640, 130, 160, P["cream"], r=6); frect(ctx, 1140, 620, 150, 26, P["brick2"], r=4)
        frect(ctx, 1170, 670, 90, 60, hx("9fc3c6"))
        ang = -1.25 * ss(prog(S.lt, oa, 1.0))
        ctx.save(); ctx.translate(1140, 760); ctx.rotate(math.pi + ang * -1)
        for q in range(8): frect(ctx, q * 50, -9, 50, 18, P["brick"] if q % 2 else P["white"])
        ctx.restore()
        # entrance sign
        frect(ctx, 470, 690, 360, 120, P["stone"], r=10); frect(ctx, 460, 800, 380, 24, shade(P["stone"], 0.8), r=6)
        sg = S.p.get("sign", "ARMY POST")
        text(ctx, sg, 650, 770, 58 if len(sg) <= 10 else 44, P["ink"], family="Gelasio", align="center")
        # jeep
        if S.lt > oa:
            u = ss(prog(S.lt, oa + 0.6, 3.0)); jx = lerp(1500, 900, u); jy = lerp(1000, 820, u); sc = lerp(1.0, 0.55, u)
            ctx.save(); ctx.translate(jx, jy); ctx.scale(sc, sc)
            frect(ctx, -150, -110, 300, 90, OLIVE, r=14); frect(ctx, -90, -170, 170, 70, OLIVE2, r=10)
            frect(ctx, -70, -160, 130, 44, hx("9fc3c6"))
            for wx in (-90, 90): circle(ctx, wx, -18, 34, P["ink"]); circle(ctx, wx, -18, 14, P["grey"])
            ctx.restore()
    layer(ctx, S, 0.8, mid)
    def near():
        for j in range(3):
            u = ((S.t * 0.05 + j * 0.33) % 1.0)
            soldier(ctx, lerp(-120, 2040, u), 1010 + j * 12, 0.62, S.t, 60 + j, walk=S.t * 7 + j)
    layer(ctx, S, 1.0, near)


def formation_shot(ctx, S):
    """Parade-ground infographic: p['n'] (default 14) soldiers in dress uniform pop in a row from count_at; then each gets a
    marker: groups p['groups'] e.g. [[4,"LIVE ROUNDS","brick"],[9,"BLANKS","grey2"],[1,"OFFICER","gold"]] at groups_at.
    No weapons are drawn."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    n = S.p.get("n", 14); ca = S.bt(S.p.get("count_at", 0)); ga = S.bt(S.p.get("groups_at", 0.5))
    groups = S.p.get("groups", [])
    def m():
        for k in range(0, H, 54): line(ctx, -300, k, W + 300, k, P["cream"], 2)
        frect(ctx, -300, 820, W + 600, 400, P["sage"])
        frect(ctx, -300, 812, W + 600, 14, P["sage2"])
        x0, x1 = 190, W - 190
        idx = 0; marks = []
        for gi, g in enumerate(groups):
            for _ in range(g[0]): marks.append(gi)
        for i in range(n):
            x = x0 + (x1 - x0) * i / max(1, n - 1)
            k = back(prog(S.lt, ca + i * 0.09, 0.45))
            if k <= 0: continue
            ctx.save(); ctx.translate(x, 880); ctx.scale(k, k)
            soldier(ctx, 0, 0, 0.78, S.t, 70 + i, dress=True, salute=(marks[i] == len(groups) - 1 if i < len(marks) and groups and groups[-1][0] == 1 else False))
            ctx.restore()
            if i < len(marks):
                g = groups[marks[i]]; kk = back(prog(S.lt, ga + marks[i] * 0.7 + 0.05 * i, 0.4))
                if kk > 0: circle(ctx, x, 620, 22 * kk, P[g[2]]); circle(ctx, x, 620, 9 * kk, P["white"])
        # group brackets + labels
        start = 0
        for gi, g in enumerate(groups):
            kk = ss(prog(S.lt, ga + gi * 0.7 + 0.3, 0.5))
            if kk > 0:
                xa = x0 + (x1 - x0) * start / max(1, n - 1); xb = x0 + (x1 - x0) * (start + g[0] - 1) / max(1, n - 1)
                line(ctx, xa - 30, 570, xb + 30, 570, P[g[2]], 6, kk)
                y = 520 - (gi % 2) * 0
                lab = f"{g[0]}  {g[1]}"
                text(ctx, lab, (xa + xb) / 2, 540 - 0, 40 if g[0] > 1 else 34, P["ink"], align="center", a=kk)
            start += g[0]
        kt = ss(prog(S.lt, ca, 0.6))
        text(ctx, S.p.get("heading", f"{n} VOLUNTEER SOLDIERS"), W / 2, 330, 72, P["ink"], family="Gelasio", align="center", a=kt)
    layer(ctx, S, 1.0, m, push=0.04)


def memorial_shot(ctx, S):
    """Quiet memorial at dusk: a low stone wall, a flag lowering to half-staff (lower_at), p['n'] (default 13) candles that light one
    by one from light_at, and a few mourners standing with heads bowed."""
    sky(ctx, hx("8796a3"), P["dusk"])
    layer(ctx, S, 0.15, lambda: (sun(ctx, 960, 720, 90, glow=0.5), drift_clouds(ctx, S, 200, 3, 31, 0.6)))
    layer(ctx, S, 0.4, lambda: hills(ctx, 760, 40, hx("7d8a78"), 31, 0.8))
    la_ = S.bt(S.p.get("lower_at", 0)); li = S.bt(S.p.get("light_at", 0.3)); n = S.p.get("n", 13)
    def m():
        ground(ctx, 800, hx("6f8466"))
        # flag lowering
        top = 220 + 170 * ss(prog(S.lt, la_, 2.5))
        line(ctx, 1600, 800, 1600, 200, P["grey2"], 8); circle(ctx, 1600, 196, 9, P["gold"])
        ctx.save(); ctx.translate(1600, top)
        for r in range(7):
            for q in range(12):
                dy = math.sin(S.t * 2 + q * 0.5) * 5 * (q / 12)
                frect(ctx, q * 16, r * 14 + dy, 17, 14, P["brick"] if r % 2 == 0 else P["white"])
        for q in range(6): frect(ctx, q * 16, math.sin(S.t * 2 + q * 0.5) * 5 * (q / 12), 17, 56, P["navy2"])
        ctx.restore()
        frect(ctx, 240, 640, 1180, 170, P["stone"], r=8); frect(ctx, 220, 620, 1220, 30, shade(P["stone"], 0.85), r=6)
        for i in range(n):
            x = 300 + i * (1060 / max(1, n - 1))
            frect(ctx, x - 14, 700, 28, 60, P["white"], r=4)
            k = ss(prog(S.lt, li + i * 0.28, 0.4))
            if k > 0:
                fl = 1 + 0.12 * math.sin(S.t * 11 + i * 1.7)
                circle(ctx, x, 670, 40 * k, P["gold"], 0.18 * k)
                ctx.save(); ctx.translate(x, 690); ctx.scale(k, k * fl)
                poly(ctx, [(-8, 0), (0, -26), (8, 0)], P["ochre"]); circle(ctx, 0, -2, 8, P["gold"])
                ctx.restore()
        for j, x in enumerate([520, 700, 1120, 1300]):
            person(ctx, x, 1040, 0.95, suit=[P["navy"], OLIVE, P["grey2"], P["brick2"]][j], t=S.t, seed=80 + j, facing=1 if x < 960 else -1,
                   head_tilt=0.6, la=(0.1, 0.4), ra=(0.1, 0.4), skirt=(j == 2), hairstyle=1 if j == 2 else 0)
    layer(ctx, S, 1.0, m)


def livestream_shot(ctx, S):
    """A big screen with a LIVE badge and a camera; p['label'] on screen. outcry_at: figures from both parties (navy / brick)
    raise objections ('!'); cancel_at: a CANCELED stamp slams on the screen (p['stamp'])."""
    layer(ctx, S, 0.3, lambda: hall_bg(ctx, S))
    oc = S.bt(S.p["outcry_at"]) if "outcry_at" in S.p else 1e9; cn = S.bt(S.p["cancel_at"]) if "cancel_at" in S.p else 1e9
    def m():
        ctx.save(); ctx.translate(0, 120)
        frect(ctx, 520, 150, 880, 520, P["ink"], r=24); frect(ctx, 548, 178, 824, 464, hx("3d4d63"), r=10)
        frect(ctx, 930, 670, 60, 70, P["grey2"]); frect(ctx, 820, 730, 280, 22, P["grey2"], r=8)
        # play triangle + scanning bar
        circle(ctx, 960, 400, 90, P["white"], 0.18); poly(ctx, [(930, 350), (930, 450), (1015, 400)], P["white"], 0.85)
        f = (S.t * 0.25) % 1
        frect(ctx, 600, 590, 720, 10, P["white"], 0.25, r=5); frect(ctx, 600, 590, 720 * f, 10, P["brick"], 0.9, r=5)
        lab = S.p.get("label", "")
        if lab: text(ctx, lab, 960, 250, 40, P["white"], align="center", a=0.9)
        blink = 0.6 + 0.4 * (math.sin(S.t * 5) > 0)
        frect(ctx, 580, 205, 130, 54, P["brick"], blink, r=10); circle(ctx, 607, 232, 9, P["white"]); text(ctx, "LIVE", 625, 246, 34, P["white"])
        ctx.restore()
        # camera on tripod
        line(ctx, 1790, 900, 1750, 1060, P["ink"], 8); line(ctx, 1790, 900, 1830, 1060, P["ink"], 8); line(ctx, 1790, 900, 1790, 1060, P["ink"], 8)
        frect(ctx, 1710, 790, 170, 110, P["ink"], r=14); circle(ctx, 1710, 845, 38, P["grey2"]); circle(ctx, 1710, 845, 20, hx("9fc3c6"))
        circle(ctx, 1860, 805, 9, P["brick"], blink)
        # objecting figures from both parties
        for j, (x, su, fc) in enumerate([(170, P["navy2"], 1), (340, P["brick2"], 1), (1620, P["navy"], -1), (1470, P["brick"], -1)]):
            up = S.lt > oc + j * 0.25
            pump = math.sin(S.t * 6 + j) * 0.12 if up else 0
            person(ctx, x, 1060, 0.95, suit=su, t=S.t, seed=90 + j, facing=fc, ra=(2.6 + pump, 0.3) if up else (0.15, 0.2), tie=P["white"], skirt=(j == 2), hairstyle=1 if j == 2 else 0)
            if up:
                k = back(prog(S.lt, oc + j * 0.25, 0.4))
                circle(ctx, x + 50 * fc, 780, 34 * k, P["white"]); text(ctx, "!", x + 50 * fc, 798, 50 * k, P["brick"], align="center")
        k = prog(S.lt, cn, 0.25)
        if k > 0:
            stamp_mark(ctx, 960, 530, 2.2 * (1.5 - 0.5 * eo(k)), S.p.get("stamp", "CANCELED"), c=P["brick"], a=k)
    layer(ctx, S, 1.0, m)


def court_ladder_shot(ctx, S):
    """Appeals ladder: three columned court buildings climbing left-to-right (p['levels'] labels, default trial/appeals/supreme).
    A case folder hops up the steps; stamps p['stamps'] [{"text": "PAUSED", "at": 1, "color": "ochre2"}, ...] land on each level."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    levels = S.p.get("levels", ["FEDERAL JUDGE", "APPEALS COURT", "SUPREME COURT"])
    stamps = S.p.get("stamps", [])
    pos = [(420, 870), (980, 690), (1540, 510)]
    def m():
        for k in range(0, H, 54): line(ctx, -300, k, W + 300, k, P["cream"], 2)
        for i, ((x, by), lab) in enumerate(zip(pos, levels)):
            frect(ctx, x - 300, by, 600 if i < 2 else 700, H - by + 300, [P["sage"], P["hill"], P["hill2"]][i])
            k = back(prog(S.lt, 0.2 + i * 0.3, 0.5))
            if k <= 0.001: continue
            ctx.save(); ctx.translate(x, by); ctx.scale(k, k)
            columns_facade(ctx, 0, 0, 340, 210, 0.55, 5)
            w = text_w(ctx, lab, 30) + 40
            frect(ctx, -w / 2, 24, w, 50, P["white"], r=25); text(ctx, lab, 0, 60, 30, P["ink"], align="center")
            ctx.restore()
        # case folder hopping between the stamp beats
        times = [S.bt(st.get("at", i)) for i, st in enumerate(stamps)] or [0]
        lvl = 0
        for i, tt in enumerate(times):
            if S.lt > tt - 0.6: lvl = i
        x, by = pos[min(lvl, 2)]
        tt = times[min(lvl, len(times) - 1)]
        u = ss(prog(S.lt, tt - 0.6, 0.6))
        if lvl > 0:
            px, pby = pos[lvl - 1]
            fx_ = lerp(px, x, u) - 230; fy_ = lerp(pby, by, u) - 120 * math.sin(math.pi * u) - 60
        else:
            fx_ = x - 230; fy_ = by - 60
        ctx.save(); ctx.translate(fx_, fy_); ctx.rotate(-0.05)
        frect(ctx, -50, -36, 100, 72, P["ochre"], r=6); frect(ctx, -50, -46, 44, 14, P["ochre"], r=4); frect(ctx, -36, -14, 72, 6, P["ochre2"])
        ctx.restore()
        for i, st in enumerate(stamps[:3]):
            kk = prog(S.lt, S.bt(st.get("at", i)), 0.25)
            if kk > 0:
                x, by = pos[i]
                stamp_mark(ctx, x + 10, by - 300, 1.1 * (1.5 - 0.5 * eo(kk)), st["text"], c=P[st.get("color", "brick")], a=kk)
    layer(ctx, S, 1.0, m, push=0.04)


def statements_shot(ctx, S):
    """Split screen of public reactions: left an official at a flag-flanked podium, right a lawyer on courthouse steps.
    p: left "TEXT" + left_at, right "TEXT" + right_at (speech bubbles); heads left_head / right_head (small labels);
    drop (px, e.g. 250) lowers heads and bubbles to clear top fact cards."""
    dy = S.p.get("drop", 0)
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    la_ = S.bt(S.p.get("left_at", 0.2)); ra_ = S.bt(S.p.get("right_at", 1))
    def left():
        frect(ctx, -300, -300, 960 + 300, H + 600, P["cream"])
        frect(ctx, -300, 860, 1260, 400, P["wood2"])
        flag(ctx, 200, 250, 0.9, S.t, 560); flag(ctx, 700, 250, 0.9, S.t + 1.1, 560)
        talk = S.lt > la_
        person(ctx, 480, 1070, 1.4, suit=P["navy"], t=S.t, seed=5, tie=P["brick"], hair=HAIR[1],
               la=(0.3, 0.5), ra=((0.8 + 0.2 * math.sin(S.t * 5)) if talk else 0.3, 0.7))
        frect(ctx, 380, 880, 200, 220, P["wood"], r=8); frect(ctx, 360, 860, 240, 34, P["wood2"], r=8)
        line(ctx, 470, 860, 455, 790, P["grey2"], 5); circle(ctx, 453, 784, 10, P["ink"])
    def right():
        frect(ctx, 960, -300, 1260, H + 600, P["sky"])
        columns_facade(ctx, 1440, 760, 760, 380, 0.85, 6)
        frect(ctx, 960, 760, 1260, 600, P["stone"])
        for k in range(4): frect(ctx, 960, 760 + k * 40, 1260, 6, shade(P["stone"], 0.85))
        talk = S.lt > ra_
        person(ctx, 1440, 1040, 1.2, suit=P["grey2"], t=S.t, seed=26, tie=P["navy"], hairstyle=2, hair=HAIR[2],
               la=(0.2, 0.3), ra=((0.9 + 0.2 * math.sin(S.t * 5)) if talk else 0.25, 0.6))
        frect(ctx, 1340, 880, 70, 54, P["wood2"], r=5)
    ctx.save(); ctx.rectangle(0, 0, 960, H); ctx.clip(); layer(ctx, S, 1.0, left); ctx.restore()
    ctx.save(); ctx.rectangle(960, 0, 960, H); ctx.clip(); layer(ctx, S, 1.0, right); ctx.restore()
    frect(ctx, 954, 0, 12, H, P["ink"])
    for x, head, at in ((480, S.p.get("left_head", ""), la_), (1440, S.p.get("right_head", ""), ra_)):
        if head:
            k = ss(prog(S.lt, at - 0.3, 0.4)); w = text_w(ctx, head, 30) + 40
            frect(ctx, x - w / 2, 160 + dy, w, 46, P["ink"], 0.85 * k, r=23); text(ctx, head, x, 193 + dy, 30, P["white"], align="center", a=k)
    if "left" in S.p: bubble(ctx, 480, 300 + dy, S.p["left"], back(prog(S.lt, la_, 0.5)), tail=-1, size=40)
    if "right" in S.p: bubble(ctx, 1440, 300 + dy, S.p["right"], back(prog(S.lt, ra_, 0.5)), tail=1, size=40)


# =============================== LEADERSHIP / ELECTIONS (Dec 7, 2026) ===============================
def torch(ctx, x, y, s, t, glow=1.0):
    """Hand-held torch; (x, y) = the hand."""
    line(ctx, x, y + 40 * s, x + 6 * s, y - 70 * s, P["wood"], 12 * s)
    poly(ctx, [(x - 16 * s, y - 70 * s), (x + 28 * s, y - 70 * s), (x + 18 * s, y - 100 * s), (x - 6 * s, y - 100 * s)], P["ochre2"])
    fx, fy = x + 6 * s, y - 104 * s
    circle(ctx, fx, fy - 30 * s, 90 * s, P["gold"], 0.12 * glow); circle(ctx, fx, fy - 30 * s, 55 * s, P["gold"], 0.16 * glow)
    for k, (c, r) in enumerate(((P["brick"], 1.0), (P["ochre"], 0.7), (P["white"], 0.38))):
        fl = math.sin(t * 13 + k) * 6 * s; fl2 = math.sin(t * 9 + k * 2) * 8 * s
        poly(ctx, [(fx - 24 * s * r, fy), (fx - 18 * s * r + fl, fy - 40 * s * r), (fx + fl2, fy - 90 * s * r),
                   (fx + 16 * s * r - fl, fy - 44 * s * r), (fx + 24 * s * r, fy)], c)


def torch_pass_shot(ctx, S):
    """Warm stage at sunset: a grey-haired leader holds a torch; at p['pass_at'] it travels to a younger figure at the head of a line
    of new leaders. Optional small banners p['label_l'] / p['label_r']. Embers drift upward."""
    sky(ctx, P["dusk2"], P["dusk"])
    pa = S.bt(S.p.get("pass_at", 0.5))
    def bg():
        sun(ctx, 960, 720, 150, glow=0.5)
        hills(ctx, 820, 40, shade(P["hill"], 0.95), 12, 0.7)
        for k in range(9):
            x = 120 + k * 220; h = 120 + (k * 67) % 160
            frect(ctx, x, 820 - h, 120, h, shade(P["navy2"], 1.15), 0.35)
    layer(ctx, S, 0.3, bg)
    rng = random.Random(4)
    def m():
        frect(ctx, -300, 860, W + 600, 400, P["wood"]); frect(ctx, -300, 860, W + 600, 16, P["wood2"])
        for k in range(-6, 30): line(ctx, k * 110, 876, k * 110 - 160, H + 40, P["wood2"], 3)
        u = ss(prog(S.lt, pa, 1.6))
        # line of younger figures on the right
        for j, x in enumerate([1720, 1580, 1440]):
            person(ctx, x, 1000 - j * 4, 0.95, suit=[P["teal"], P["brick2"], P["ochre2"]][j], t=S.t, seed=40 + j, facing=-1,
                   hairstyle=[1, 0, 0][j], skirt=(j == 0), hair=HAIR[[3, 0, 1][j]], tie=None if j == 0 else P["white"])
        # elder (left) and receiver (right)
        reach = 1.35 + 0.35 * ss(prog(S.lt, pa - 0.5, 0.6))
        _, hl = person(ctx, 640, 1010, 1.15, suit=P["navy"], t=S.t, seed=3, facing=1, hair=HAIR[2], hairstyle=2, tie=P["brick"],
                       ra=(reach if u < 0.98 else 0.25, -0.35 if u < 0.98 else 0.2))
        recv = 1.1 + 0.6 * ss(prog(S.lt, pa, 0.8))
        _, hr = person(ctx, 1260, 1010, 1.1, suit=P["teal2"], t=S.t, seed=11, facing=-1, hair=HAIR[0], tie=P["ochre"],
                       ra=(recv if u > 0.02 else 0.2, -0.35 if u > 0.02 else 0.2))
        tx, ty = lerp(hl[0], hr[0], u), lerp(hl[1], hr[1], u) - 60 * math.sin(math.pi * u)
        torch(ctx, tx, ty, 1.0, S.t, glow=1.0 + 0.4 * math.sin(math.pi * u))
        for k in range(14):  # embers
            ph = (S.t * 0.35 + k / 14) % 1
            ex = tx + rng.uniform(-60, 60) + math.sin(S.t * 2 + k) * 20
            circle(ctx, ex, ty - 140 - ph * 300, 4 * (1 - ph), P["gold"], 0.8 * (1 - ph))
    layer(ctx, S, 1.0, m, push=0.05)
    for x, lab, at in ((640, S.p.get("label_l"), 0.2), (1450, S.p.get("label_r"), pa)):
        if lab:
            k = ss(prog(S.lt, at, 0.5)); w = text_w(ctx, lab, 32) + 44
            frect(ctx, x - w / 2, 560, w, 50, P["ink"], 0.85 * k, r=25); text(ctx, lab, x, 596, 32, P["white"], align="center", a=k)


def skyline(ctx, base, c, tall_x=None, seed=5):
    rng = random.Random(seed)
    x = -200
    while x < W + 200:
        w = rng.uniform(70, 150); h = rng.uniform(160, 380)
        frect(ctx, x, base - h, w, h, c)
        for r in range(int(h // 46)):
            for q in range(int(w // 34)):
                if rng.random() < 0.45: frect(ctx, x + 12 + q * 34, base - h + 18 + r * 46, 14, 20, P["gold"], 0.35)
        x += w + rng.uniform(6, 30)
    if tall_x is not None:  # one generic tall glass tower with a thin spire
        poly(ctx, [(tall_x - 80, base), (tall_x - 60, base - 640), (tall_x + 60, base - 640), (tall_x + 80, base)], shade(c, 1.25))
        poly(ctx, [(tall_x, base), (tall_x - 60, base - 640), (tall_x + 60, base - 640)], shade(c, 1.1))
        line(ctx, tall_x, base - 640, tall_x, base - 820, shade(c, 1.2), 6)


def announcement_shot(ctx, S):
    """Outdoor announcement: city skyline with a generic tall tower, a stage with a plain podium (no seal), a grey-haired speaker
    gesturing, family standing behind, press cameras flashing in the foreground from p['flash_at']. Optional bubble p['quote'] at p['quote_at']."""
    sky(ctx, P["sky"], P["sky2"])
    fa = S.bt(S.p.get("flash_at", 0.3))
    layer(ctx, S, 0.15, lambda: (sun(ctx, 1600, 230, 60, glow=0.3), drift_clouds(ctx, S, 160, 3, 8, 0.7)))
    layer(ctx, S, 0.35, lambda: skyline(ctx, 760, shade(P["navy2"], 1.35), tall_x=1450))
    def m():
        frect(ctx, -300, 740, W + 600, 600, P["stone"])
        frect(ctx, 420, 700, 1080, 90, P["navy"], r=6); frect(ctx, 420, 700, 1080, 14, P["gold"])
        # family behind the speaker
        fam = [(620, P["brick2"], True, 1, 0.95), (760, P["ochre2"], False, 0, 0.8), (1180, P["teal"], True, 1, 0.9),
               (1310, P["grey2"], False, 0, 0.95), (1420, P["sage2"], True, 1, 0.62)]
        for j, (x, su, sk, hs, sc) in enumerate(fam):
            clap = math.sin(S.t * 7 + j) * 0.2 if S.lt > fa + 1 else 0
            person(ctx, x, 720, sc, suit=su, t=S.t, seed=70 + j, facing=1 if x < 960 else -1, skirt=sk, hairstyle=hs,
                   ra=(0.55 + clap, 1.7), la=(0.1, 0.15))
        talk = S.lt > 0.3
        person(ctx, 960, 735, 1.15, suit=P["navy"], t=S.t, seed=3, hair=HAIR[2], hairstyle=2, tie=P["brick"],
               ra=((1.0 + 0.3 * math.sin(S.t * 4)) if talk else 0.3, 0.6), la=(0.25, 0.4))
        frect(ctx, 870, 560, 180, 180, P["wood"], r=8); frect(ctx, 850, 545, 220, 28, P["wood2"], r=8)
        for dx in (-20, 20): line(ctx, 960 + dx, 545, 960 + dx * 1.4, 480, P["grey2"], 4); circle(ctx, 960 + dx * 1.4, 476, 8, P["ink"])
        # press row with cameras
        for j, x in enumerate([140, 420, 1520, 1800]):
            fc = 1 if x < 960 else -1
            person(ctx, x, 1150, 1.15, suit=[P["grey2"], P["ochre2"], P["teal2"], P["brick2"]][j], t=S.t, seed=120 + j, facing=fc,
                   ra=(2.2, -0.9), la=(2.0, -0.7), hairstyle=j % 2)
            cx_, cy_ = x + 70 * fc, 870
            frect(ctx, cx_ - 50, cy_ - 34, 100, 68, P["ink"], r=10); circle(ctx, cx_ + 30 * fc, cy_, 22, P["grey2"])
            if S.lt > fa and ((S.t * 1.7 + j * 0.37) % 1.3) < 0.12:
                circle(ctx, cx_ - 20 * fc, cy_ - 40, 70, P["white"], 0.7); circle(ctx, cx_ - 20 * fc, cy_ - 40, 26, P["white"])
    layer(ctx, S, 1.0, m, push=0.06)
    if "quote" in S.p: bubble(ctx, 960, 300, S.p["quote"], back(prog(S.lt, S.bt(S.p.get("quote_at", 0.5)), 0.5)), tail=1, size=46)


def secret_ballot_shot(ctx, S):
    """Closed-door secret ballot: lawmakers drop folded slips into a ballot box; at p['tally_at'] a paper tally board counts up
    p['counts'] [a, b] under p['labels'] ["A", "B"] (first column wins, teal)."""
    layer(ctx, S, 0.3, lambda: hall_bg(ctx, S))
    ta = S.bt(S.p.get("tally_at", 1)); counts = S.p.get("counts", [38, 12]); labels = S.p.get("labels", ["A", "B"])
    def m():
        frect(ctx, 260, 760, 760, 26, P["wood"], r=6); frect(ctx, 290, 786, 700, 200, P["wood2"])
        # ballot box
        frect(ctx, 520, 600, 240, 170, P["stone"], r=10); frect(ctx, 520, 600, 240, 22, shade(P["stone"], 0.85), r=10)
        frect(ctx, 590, 606, 100, 10, P["ink"], r=5); text(ctx, "BALLOTS", 640, 710, 34, P["grey2"], align="center")
        # line of lawmakers taking turns
        for j in range(5):
            x = 330 - j * 130
            ph = (S.t * 0.5 + j * 0.2) % 1
            at_box = j == 0
            person(ctx, x + (150 if at_box else 0), 1000, 1.0, suit=[P["navy"], P["grey2"], P["brick2"], P["teal"], P["ochre2"]][j], t=S.t,
                   seed=30 + j, facing=1, tie=P["white"] if j % 2 else P["gold"], skirt=(j == 2), hairstyle=1 if j == 2 else j % 3 // 2 * 2,
                   ra=((2.2 - 0.5 * math.sin(ph * math.pi)) if at_box else 0.15, 0.2))
        for k in range(4):  # slips falling into the slot
            ph = (S.t * 0.8 + k * 0.25) % 1
            y = lerp(470, 612, ss(ph))
            ctx.save(); ctx.translate(620 + 20 * math.sin(ph * 6 + k), y); ctx.rotate(0.3 * math.sin(ph * 9 + k))
            frect(ctx, -26, -14, 52, 28, P["white"], 1 - ph * 0.6, r=3); line(ctx, -14, 0, 14, 0, P["grey"], 2, a=1 - ph * 0.6)
            ctx.restore()
        # tally board
        k = back(prog(S.lt, ta - 0.4, 0.6))
        if k > 0:
            ctx.save(); ctx.translate(1440, 560); ctx.scale(k, k); ctx.rotate(0.015)
            frect(ctx, -330 + 10, -330 + 12, 660, 640, P["shadow"], 0.2, r=10); frect(ctx, -330, -330, 660, 640, P["paper"], r=10)
            frect(ctx, -60, -350, 120, 34, P["ochre"], 0.6)
            text(ctx, "SECRET BALLOT", 0, -250, 40, P["ink"], align="center")
            f = ss(prog(S.lt, ta, 2.2))
            for i, (lab, n, c) in enumerate(zip(labels, counts, (P["teal"], P["brick"]))):
                cx = -150 + i * 300
                v = int(round(n * f))
                bh = 330 * v / max(counts)
                frect(ctx, cx - 70, 200 - bh, 140, bh, c, r=6)
                text(ctx, str(v), cx, 190 - bh - 16, 86, c, align="center")
                lsz = 32
                while text_w(ctx, lab, lsz) > 270 and lsz > 18: lsz -= 1
                text(ctx, lab, cx, 262, lsz, P["ink"], align="center")
            line(ctx, -280, 205, 280, 205, P["ink"], 4)
            ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05)


def senate_majority_shot(ctx, S):
    """100-seat chamber arc: p['base'] seats fill first, then p['gain'] seats flip one by one (gold flash) at p['flip_at'];
    big counter + '+gain' badge and label p['label']."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    base = S.p.get("base", 47); gain = S.p.get("gain", 9); fa = S.bt(S.p.get("flip_at", 1)); lab = S.p.get("label", "SEATS")
    def m():
        for y in range(0, H, 60): line(ctx, -300, y, W + 300, y, P["cream"], 18)
        cx, cy = 960, 760
        Rs = [250 + q * 62 for q in range(5)]
        cnt = [int(round(100 * R / sum(Rs))) for R in Rs]; cnt[-1] += 100 - sum(cnt)
        seats = []
        for R, n in zip(Rs, cnt):
            for i in range(n): seats.append((math.pi * (1 - i / max(1, n - 1)), R))
        seats.sort(key=lambda a: -a[0])
        fb = ss(prog(S.lt, 0.3, 1.6)); nb = int(round(base * fb))
        shown = nb
        for i, (a, R) in enumerate(seats):
            x, y = cx + math.cos(a) * R, cy - math.sin(a) * R
            c, r = P["stone"], 21
            if i < nb: c = P["navy2"]
            elif base <= i < base + gain:
                t0 = fa + (i - base) * 0.22
                kk = prog(S.lt, t0, 0.5)
                if kk > 0:
                    shown += 1
                    c = P["gold"] if kk < 1 else P["navy2"]; r = 21 * (1 + 0.5 * math.sin(math.pi * kk))
                    if kk < 1: circle(ctx, x, y, 40 * kk, P["gold"], 0.35 * (1 - kk))
            circle(ctx, x, y, r, c)
        text(ctx, str(shown), cx, cy - 40, 150, P["navy2"], family="Gelasio", align="center")
        text(ctx, lab, cx, cy + 60, 42, P["grey2"], align="center")
        k = back(prog(S.lt, fa + gain * 0.22, 0.5))
        if k > 0:
            ctx.save(); ctx.translate(cx + 520, cy - 420); ctx.scale(k, k); ctx.rotate(0.08)
            circle(ctx, 0, 0, 92, P["gold"]); text(ctx, f"+{gain}", 0, 26, 78, P["ink"], align="center"); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05)


def _icon(ctx, kind, x, y, s, t):
    if kind == "family":
        for dx, sc, c in ((-46, 0.8, P["teal"]), (46, 0.8, P["brick"]), (0, 1.0, P["navy"])):
            circle(ctx, x + dx * s, y - 22 * s * sc, 20 * s * sc, SKIN[1 if dx else 0]); rrect(ctx, x + dx * s - 24 * s * sc, y, 48 * s * sc, 50 * s * sc, 16 * s * sc); col(ctx, c); ctx.fill()
    elif kind == "clock": clock(ctx, x, y + 10 * s, 52 * s, t, 0.6)
    elif kind == "torch": torch(ctx, x - 6 * s, y + 70 * s, 0.6 * s, t, 0.6)
    elif kind == "flag": flag(ctx, x - 40 * s, y - 50 * s, 0.35 * s, t, 120 * s)
    elif kind == "lock":
        paper_sheet(ctx, x - 26 * s, y, 100 * s, 130 * s, -0.08, 5); padlock(ctx, x + 34 * s, y + 24 * s, 0.9 * s)
    elif kind == "privacy":  # anonymous head and shoulders with a covering bar
        circle(ctx, x, y - 26 * s, 34 * s, P["grey"]); rrect(ctx, x - 58 * s, y + 14 * s, 116 * s, 62 * s, 28 * s); col(ctx, P["grey"]); ctx.fill()
        frect(ctx, x - 52 * s, y - 40 * s, 104 * s, 24 * s, P["ink"], r=3 * s)
    elif kind == "badge":  # generic official with an ID badge and an exclamation mark
        person(ctx, x - 24 * s, y + 92 * s, 0.72 * s, suit=P["navy2"], t=t, seed=3, tie=P["white"])
        circle(ctx, x + 54 * s, y - 14 * s, 32 * s, P["ochre"]); text(ctx, "!", x + 54 * s, y + 5 * s, 54 * s, P["ink"], align="center")
    elif kind == "?": text(ctx, "?", x, y + 40 * s, 120 * s, P["brick"], align="center", family="Gelasio")


def three_reasons_shot(ctx, S):
    """Three paper cards pinned to a board, each popping in at its beat with an icon (family, clock, torch, flag, ?) and a label.
    p['cards'] [{"label": "LIFE AFTER THE SENATE", "icon": "family", "at": 1}, ...]. The newest card is highlighted."""
    frect(ctx, -300, -300, W + 600, H + 600, P["wood"])
    layer(ctx, S, 0.3, lambda: [line(ctx, -300, y, W + 300, y + 30, P["wood2"], 3) for y in range(-100, H + 100, 64)])
    cards = S.p.get("cards", [])
    xs = [400, 960, 1520]
    def m():
        frect(ctx, 120, 170, 1680, 760, hx("c9a77c"), r=14); frect(ctx, 120, 170, 1680, 760, P["shadow"], 0.08, r=14)
        latest = -1
        for i, cd in enumerate(cards[:3]):
            if S.lt >= S.bt(cd.get("at", i)): latest = i
        for i, cd in enumerate(cards[:3]):
            k = back(prog(S.lt, S.bt(cd.get("at", i)), 0.55))
            if k <= 0: continue
            x = xs[i]; y = 560 + (-14 if i == latest else 0) * ss(prog(S.lt, S.bt(cd.get("at", i)), 0.6))
            ctx.save(); ctx.translate(x, y); ctx.scale(k, k); ctx.rotate([-0.03, 0.02, -0.015][i])
            frect(ctx, -230 + 10, -280 + 14, 460, 560, P["shadow"], 0.22, r=8)
            frect(ctx, -230, -280, 460, 560, P["paper"], r=8)
            frect(ctx, -230, -280, 460, 16, [P["teal"], P["brick"], P["ochre2"]][i], r=4)
            circle(ctx, 0, -250, 16, P["brick2"])
            text(ctx, str(i + 1), -180, -200, 58, P["grey"], family="Gelasio")
            _icon(ctx, cd.get("icon", "?"), 0, -90, 1.4, S.t)
            ls = wrap(ctx, cd.get("label", ""), 40, 380)
            for j, ln in enumerate(ls): text(ctx, ln, 0, 120 + j * 50, 40, P["ink"], align="center")
            ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05)


def open_seat_shot(ctx, S):
    """An empty chamber desk and chair under a spotlight with a nameplate p['label'] (e.g. "NEW YORK SEAT"); a pulsing '?' above it.
    From p['queue_at'] generic hopefuls walk in from both sides and line up, each with a small '?' bubble. p['n'] hopefuls (default 5)."""
    frect(ctx, -300, -300, W + 600, H + 600, P["navy2"])
    qa = S.bt(S.p.get("queue_at", 0.5)); n = S.p.get("n", 5)
    def bg():
        for r in range(3):  # tiers of desks receding
            y = 520 + r * 90
            for k in range(-1, 12):
                desk(ctx, 80 + k * 190 + (r % 2) * 95, y, 150, 0.45)
            frect(ctx, -300, y, W + 600, 10, shade(P["navy2"], 0.8))
        for k in range(8): frect(ctx, 60 + k * 260, 0, 60, 360, shade(P["navy2"], 1.12))
    layer(ctx, S, 0.35, bg)
    def m():
        frect(ctx, -300, 800, W + 600, 500, shade(P["navy"], 0.9))
        poly(ctx, [(880, -50), (1040, -50), (1250, 980), (670, 980)], P["gold"], 0.13)
        # chair + desk
        frect(ctx, 900, 560, 120, 160, P["brick2"], r=24); frect(ctx, 890, 700, 140, 50, P["brick"], r=10)
        line(ctx, 910, 750, 900, 840, P["ink"], 8); line(ctx, 1010, 750, 1020, 840, P["ink"], 8)
        desk(ctx, 960, 930, 360, 1.0)
        lab = S.p.get("label", "OPEN SEAT")
        w = max(220, text_w(ctx, lab, 30) + 50)
        frect(ctx, 960 - w / 2, 760, w, 48, P["gold"], r=6); text(ctx, lab, 960, 795, 30, P["ink"], align="center")
        pulse = 1 + 0.08 * math.sin(S.t * 4)
        ctx.save(); ctx.translate(960, 440); ctx.scale(pulse, pulse)
        circle(ctx, 0, 0, 70, P["white"], 0.9); text(ctx, "?", 0, 40, 110, P["brick"], align="center", family="Gelasio"); ctx.restore()
        for j in range(n):
            side = -1 if j % 2 == 0 else 1
            slot = j // 2
            tx = 960 + side * (330 + slot * 170)
            t0 = qa + j * 0.35
            u = ss(prog(S.lt, t0, 1.6))
            if u <= 0: continue
            x = lerp(960 + side * 1200, tx, u)
            walking = u < 1
            person(ctx, x, 985, 0.95 - slot * 0.06, suit=[P["teal"], P["brick2"], P["ochre2"], P["grey2"], P["sage2"], P["teal2"]][j % 6],
                   t=S.t, seed=50 + j, facing=-side, walk=(S.t * 7 + j) if walking else None, skirt=(j % 3 == 1), hairstyle=1 if j % 3 == 1 else j % 2 * 2,
                   tie=P["white"] if j % 3 != 1 else None)
            if not walking:
                kk = back(prog(S.lt, t0 + 1.6, 0.4))
                ctx.save(); ctx.translate(x + 30 * -side, 720); ctx.scale(kk, kk)
                circle(ctx, 0, 0, 30, P["white"]); text(ctx, "?", 0, 16, 44, P["brick"], align="center"); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05)

# =============================== FUNDING FIGHTS (Dec 8, 2026) ===============================
def shutdown_shot(ctx, S):
    """Federal office building at night: a big clock ticks toward midnight; at p['close_at'] the windows go dark one by one,
    a CLOSED sign swings down over the door and workers walk out carrying boxes. p['essential_at'] adds a uniformed essential
    worker who stays at the door with a small tag p['essential'] (default "NO PAY"). Optional p['calendar'] ["SATURDAY","DEC 12"]
    + p['calendar_at']; p['clock_label'] under the clock. p['stay_open'] true = the lights never go out."""
    sky(ctx, P["navy"], P["navy2"])
    ca = S.bt(S.p.get("close_at", 1)) if not S.p.get("stay_open") else 1e6
    def far():
        rng = random.Random(4)
        for k in range(40):
            x, y = rng.uniform(0, W), rng.uniform(20, 520)
            circle(ctx, x, y, rng.uniform(1.5, 3.2), P["white"], 0.35 + 0.35 * math.sin(S.t * 2 + k))
        circle(ctx, 260, 170, 54, P["cream"], 0.9); circle(ctx, 282, 156, 50, P["navy"])
        hills(ctx, 820, 30, shade(P["navy2"], 0.85), 7, 0.7)
    layer(ctx, S, 0.2, far)
    def m():
        ground(ctx, 880, shade(P["sage2"], 0.55))
        stone = shade(P["stone"], 0.82)
        cx, by, w, h, n = 760, 880, 1000, 400, 7
        columns_facade(ctx, cx, by, w, h, 1.0, n, c=stone, door=False)
        top = by - 36; x0 = cx - w / 2; cw = w / (n * 2 - 1)
        wins = []
        for k in range(n - 1):
            gx = x0 + (2 * k + 1) * cw
            for r in range(3): wins.append((gx + cw * 0.18, top - h + 40 + r * 112, cw * 0.64, 70))
        order = random.Random(9).sample(range(len(wins)), len(wins))
        for idx, (wx, wy, ww, wh) in enumerate(wins):
            off = prog(S.lt, ca + 0.3 + order.index(idx) * 0.12, 0.25)
            frect(ctx, wx, wy, ww, wh, P["ink"], 0.9)
            frect(ctx, wx, wy, ww, wh, P["gold"], 0.85 * (1 - off))
        # door + CLOSED sign
        frect(ctx, cx - 70, top - 230, 140, 230, P["wood2"], r=6)
        frect(ctx, cx - 70, top - 230, 140, 230, P["gold"], 0.25 * (1 - prog(S.lt, ca, 0.6)), r=6)
        ks = prog(S.lt, ca, 0.35)
        if ks > 0:
            sw = math.exp(-(S.lt - ca) * 1.6) * math.sin((S.lt - ca) * 7) * 0.35
            ctx.save(); ctx.translate(cx, top - 250); ctx.rotate(sw)
            line(ctx, -50, 0, -60, 40 * ks, P["grey"], 3); line(ctx, 50, 0, 60, 40 * ks, P["grey"], 3)
            frect(ctx, -110, 40 * ks, 220, 76, P["brick"], r=8); text(ctx, "CLOSED", 0, 40 * ks + 52, 44, P["white"], align="center")
            ctx.restore()
        # workers leave with boxes
        for j in range(4):
            t0 = ca + 0.6 + j * 0.55
            u = prog(S.lt, t0, 3.2)
            if u <= 0 or u >= 1: continue
            side = -1 if j % 2 == 0 else 1
            x = cx + side * lerp(40, 900, u); y = 950 + 40 * (j // 2)
            su = [P["teal"], P["ochre2"], P["grey2"], P["brick2"]][j]
            hb, hf = person(ctx, x, y, 0.8, suit=su, t=S.t, seed=60 + j, facing=side, walk=S.t * 8 + j,
                            ra=(1.2, 0.9), la=(1.2, 0.9), skirt=(j == 1), hairstyle=1 if j == 1 else 0)
            frect(ctx, hf[0] - 34 + 10 * side, hf[1] - 40, 68, 52, P["wood"], r=4); line(ctx, hf[0] - 30 + 10 * side, hf[1] - 22, hf[0] + 30 + 10 * side, hf[1] - 22, P["wood2"], 3)
        ea = S.p.get("essential_at")
        if ea is not None:
            ke = ss(prog(S.lt, S.bt(ea), 0.8))
            if ke > 0:
                person(ctx, cx + 190, 880, 0.9, suit=P["navy2"], t=S.t, seed=77, hat="cap", facing=-1, ra=(0.3, 0.4), la=(0.2, 0.3))
                kb = max(1e-3, back(prog(S.lt, S.bt(ea) + 0.4, 0.5)))
                lab = S.p.get("essential", "NO PAY")
                ww = text_w(ctx, lab, 30) + 36
                ctx.save(); ctx.translate(cx + 190, 545); ctx.scale(kb, kb)
                frect(ctx, -ww / 2, -28, ww, 50, P["gold"], r=8); text(ctx, lab, 0, 8, 30, P["ink"], align="center"); ctx.restore()
        # clock counting down to midnight
        mins = -40 * (1 - ss(prog(S.lt, 0, max(0.5, ca)))) + max(0.0, S.lt - ca) * 0.4
        X, Y, R = 1560, 370, 140
        circle(ctx, X + 8, Y + 10, R, P["shadow"], 0.3); circle(ctx, X, Y, R, P["ink"]); circle(ctx, X, Y, R * 0.88, P["cream"])
        for k in range(12):
            a = k * math.pi / 6
            line(ctx, X + math.cos(a) * R * 0.7, Y + math.sin(a) * R * 0.7, X + math.cos(a) * R * 0.8, Y + math.sin(a) * R * 0.8, P["ink"], 6)
        am = mins / 60 * 2 * math.pi; ah = mins / 60 / 12 * 2 * math.pi
        line(ctx, X, Y, X + math.sin(am) * R * 0.72, Y - math.cos(am) * R * 0.72, P["ink"], 8)
        line(ctx, X, Y, X + math.sin(ah) * R * 0.48, Y - math.cos(ah) * R * 0.48, P["brick"], 12)
        circle(ctx, X, Y, 10, P["ink"])
        if S.lt > ca:
            g = 1 - prog(S.lt, ca, 1.2)
            circle(ctx, X, Y, R * (1 + 0.4 * (1 - g)), P["brick"], 0.35 * g)
        lab = S.p.get("clock_label", "MIDNIGHT")
        text(ctx, lab, X, Y + R + 62, 40, P["cream"], align="center")
        cal = S.p.get("calendar")
        if cal:
            kc = back(prog(S.lt, S.bt(S.p.get("calendar_at", 0)), 0.6))
            if kc > 0:
                ctx.save(); ctx.translate(1560, 670); ctx.scale(kc, kc); calendar(ctx, 0, 0, 0.9, cal[0], cal[1]); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.06, focus=(900, 560))


def _block(ctx, x, y, w, h, c, lab):
    frect(ctx, x - w / 2 + 8, y - h / 2 + 10, w, h, P["shadow"], 0.2, r=8)
    frect(ctx, x - w / 2, y - h / 2, w, h, c, r=8)
    frect(ctx, x - w / 2, y - h / 2, w, 12, shade(c, 1.15), r=6)
    for k in range(3): line(ctx, x + w / 2 - 30 - k * 12, y - h / 2 + 18, x + w / 2 - 30 - k * 12, y + h / 2 - 12, shade(c, 0.8), 3)
    sz = 40
    while text_w(ctx, lab, sz) > w - 110 and sz > 20: sz -= 1
    text(ctx, lab, x - 20, y + sz * 0.36, sz, P["white"], align="center")


def two_bills_shot(ctx, S):
    """Rival funding plans on a desk. Left (SENATE PLAN): binders labelled p['blocks'] [{"label","at"}] drop onto a growing,
    teetering stack. Right (HOUSE PLAN): a slim folder titled p['slim'] (default "STOPGAP") slides in at p['slim_at'] with a tag
    p['slim_tag'] and paper strips p['tabs'] [{"label","at"}]. p['mode'] "both" | "senate" | "house" (one side centred).
    Optional p['quote'] bubble at p['quote_at']; p['label_l'] / p['label_r'] banner texts."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    layer(ctx, S, 0.3, lambda: [line(ctx, -300, y, W + 300, y, P["cream"], 18) for y in range(0, H, 60)])
    mode = S.p.get("mode", "both")
    lx = {"both": 560, "senate": 900}.get(mode); rx = {"both": 1400, "house": 820}.get(mode)
    def m():
        frect(ctx, -300, 930, W + 600, 400, P["wood"]); frect(ctx, -300, 930, W + 600, 14, P["wood2"])
        if lx is not None:
            blocks = S.p.get("blocks", [])
            cols = [P["navy2"], P["teal"], P["sage2"], P["ochre2"], P["brick2"], P["grey2"]]
            nshown = sum(1 for b in blocks if S.lt >= S.bt(b.get("at", 0)))
            wob = 0.012 * max(0, nshown - 2) * math.sin(S.t * 2.2)
            ctx.save(); ctx.translate(lx, 930); ctx.rotate(wob)
            for i, b in enumerate(blocks):
                t0 = S.bt(b.get("at", i))
                u = prog(S.lt, t0, 0.55)
                if u <= 0: continue
                yt = -55 - i * 104
                y = lerp(yt - 700, yt, eo(u)) + (math.sin(min(1, prog(S.lt, t0 + 0.55, 0.3)) * math.pi) * -10 if u >= 1 else 0)
                _block(ctx, (i % 2) * 14 - 7, y, 540 - i * 8, 96, cols[i % len(cols)], b.get("label", ""))
            ctx.restore()
            lab = S.p.get("label_l", "SENATE PLAN")
            w = text_w(ctx, lab, 36) + 50
            frect(ctx, lx - w / 2, 200, w, 60, P["teal"], r=10); text(ctx, lab, lx, 242, 36, P["white"], align="center")
        if rx is not None:
            u = ss(prog(S.lt, S.bt(S.p.get("slim_at", 0)), 0.9))
            if u > 0:
                fx = lerp(rx + 900, rx, u)
                ctx.save(); ctx.translate(fx, 640); ctx.rotate(-0.03)
                frect(ctx, -200 + 8, -270 + 12, 400, 540, P["shadow"], 0.2, r=10)
                frect(ctx, -200, -300, 160, 50, P["ochre"], r=10)
                frect(ctx, -200, -270, 400, 540, P["ochre"], r=10)
                frect(ctx, -170, -230, 340, 220, P["paper"], r=6)
                for k in range(5): line(ctx, -140, -150 + k * 28, 140 - (k % 2) * 60, -150 + k * 28, P["grey"], 4)
                text(ctx, S.p.get("slim", "STOPGAP"), 0, -175, 46, P["ink"], align="center", family="Gelasio")
                tag = S.p.get("slim_tag")
                if tag:
                    kt = max(1e-3, back(prog(S.lt, S.bt(S.p.get("slim_at", 0)) + 0.9, 0.5)))
                    ctx.save(); ctx.translate(0, 120); ctx.scale(kt, kt); ctx.rotate(0.05)
                    ww = text_w(ctx, tag, 36) + 40
                    frect(ctx, -ww / 2, -36, ww, 64, P["brick"], r=8); text(ctx, tag, 0, 10, 36, P["white"], align="center"); ctx.restore()
                ctx.restore()
                for j, tb in enumerate(S.p.get("tabs", [])):
                    kt = ss(prog(S.lt, S.bt(tb.get("at", 1)), 0.6))
                    if kt <= 0: continue
                    lab = tb.get("label", "")
                    ww = text_w(ctx, lab, 30) + 40
                    x = lerp(fx + 120, fx + 230, kt); y = 420 + j * 96
                    frect(ctx, x + 6, y - 30, ww, 62, P["shadow"], 0.18 * kt, r=6)
                    frect(ctx, x, y - 36, ww, 62, P["white"], kt, r=6); frect(ctx, x, y - 36, 10, 62, P["teal"], kt)
                    text(ctx, lab, x + 26, y + 6, 30, P["ink"], a=kt)
            lab = S.p.get("label_r", "HOUSE PLAN")
            w = text_w(ctx, lab, 36) + 50
            frect(ctx, rx - w / 2, 200, w, 60, P["brick"], r=10); text(ctx, lab, rx, 242, 36, P["white"], align="center")
    layer(ctx, S, 1.0, m, push=0.05)
    if "quote" in S.p:
        bubble(ctx, 1680 if mode != "house" else 1150, 380, S.p["quote"], back(prog(S.lt, S.bt(S.p.get("quote_at", 0.5)), 0.5)), tail=-1, size=44)


def _barn(ctx, x, by, s):
    frect(ctx, x - 130 * s, by - 190 * s, 260 * s, 190 * s, P["brick"])
    poly(ctx, [(x - 150 * s, by - 186 * s), (x, by - 300 * s), (x + 150 * s, by - 186 * s)], P["brick2"])
    frect(ctx, x - 50 * s, by - 120 * s, 100 * s, 120 * s, P["white"])
    line(ctx, x - 50 * s, by - 120 * s, x + 50 * s, by, P["brick2"], 6 * s); line(ctx, x + 50 * s, by - 120 * s, x - 50 * s, by, P["brick2"], 6 * s)
    frect(ctx, x + 150 * s, by - 330 * s, 80 * s, 330 * s, P["stone"]); circle(ctx, x + 190 * s, by - 330 * s, 40 * s, P["grey"])


def _tractor(ctx, x, by, s, t):
    frect(ctx, x - 80 * s, by - 110 * s, 150 * s, 60 * s, P["teal"], r=8 * s)
    frect(ctx, x - 70 * s, by - 190 * s, 70 * s, 85 * s, P["teal2"], r=6 * s); frect(ctx, x - 60 * s, by - 180 * s, 50 * s, 40 * s, P["sky"])
    line(ctx, x + 40 * s, by - 110 * s, x + 40 * s, by - 160 * s, P["ink"], 8 * s)
    for wx, r in ((x - 40 * s, 52 * s), (x + 60 * s, 30 * s)):
        circle(ctx, wx, by - r, r, P["ink"]); circle(ctx, wx, by - r, r * 0.45, P["ochre"])
        a = -t * 4
        line(ctx, wx, by - r, wx + math.cos(a) * r * 0.8, by - r + math.sin(a) * r * 0.8, P["grey"], 4 * s)
    for k in range(3):  # puffs of exhaust
        ph = (t * 0.8 + k / 3) % 1
        circle(ctx, x + 40 * s + ph * 30 * s, by - 170 * s - ph * 90 * s, (10 + ph * 18) * s, P["white"], 0.5 * (1 - ph))


def farm_shot(ctx, S):
    """Farm country: crop rows, a red barn and silo, a tractor driving across. At p['bag_at'] a grocery bag labelled p['bag']
    (default "SNAP") pops up; optional calendar p['calendar'] ["SNAP CUTS","2 YRS"] at p['calendar_at']; at p['pump_at'] a fuel
    pump labelled p['pump'] (default "E15") pops up."""
    landscape_base(ctx, S, "day", 21)
    def m():
        ground(ctx, 830, P["hill"])
        for k in range(-12, 30):  # crop rows converging
            poly(ctx, [(k * 90, 830), (k * 90 + 40, 830), (960 + (k * 90 - 960) * 2.6 + 100, 1200), (960 + (k * 90 - 960) * 2.6, 1200)],
                 P["sage2"] if k % 2 else P["ochre"], 0.55)
        _barn(ctx, 330, 840, 1.0)
        tx = 1500 - ((S.lt * 90) % 1900)
        _tractor(ctx, tx, 900, 1.0, S.t)
        ba = S.p.get("bag_at")
        if ba is not None:
            k = back(prog(S.lt, S.bt(ba), 0.6))
            if k > 0:
                ctx.save(); ctx.translate(1180, 640); ctx.scale(k, k)
                frect(ctx, -110 + 8, -130 + 10, 220, 260, P["shadow"], 0.2, r=10)
                for j, (dx, c) in enumerate(((-50, P["sage"]), (0, P["ochre"]), (50, P["brick"]))):
                    circle(ctx, dx, -130 - 10 * (j % 2), 40, c)
                frect(ctx, -110, -130, 220, 260, P["wood"], r=10); frect(ctx, -110, -130, 220, 20, shade(P["wood"], 1.2), r=8)
                text(ctx, S.p.get("bag", "SNAP"), 0, 30, 58, P["white"], align="center")
                ctx.restore()
        cal = S.p.get("calendar")
        if cal:
            kc = back(prog(S.lt, S.bt(S.p.get("calendar_at", 0)), 0.6))
            if kc > 0:
                ctx.save(); ctx.translate(1460, 470); ctx.scale(kc, kc); calendar(ctx, 0, 0, 1.0, cal[0], cal[1]); ctx.restore()
        pa = S.p.get("pump_at")
        if pa is not None:
            k = back(prog(S.lt, S.bt(pa), 0.6))
            if k > 0:
                ctx.save(); ctx.translate(1660, 880); ctx.scale(k, k)
                frect(ctx, -70, -300, 140, 300, P["teal"], r=10); frect(ctx, -50, -270, 100, 70, P["cream"], r=6)
                text(ctx, S.p.get("pump", "E15"), 0, -220, 40, P["ink"], align="center")
                line(ctx, 70, -200, 110, -170, P["ink"], 10); line(ctx, 110, -170, 110, -60, P["ink"], 10)
                frect(ctx, -90, -20, 180, 20, P["grey2"], r=4)
                ctx.restore()
    layer(ctx, S, 1.0, m, push=0.06)


# =============================== VOTING / HIGH COURT (Dec 9, 2026) ===============================
def _robe(ctx, x, y, s, t, seed, raise_=0.0):
    """Seated robed figure behind a bench; (x, y) = feet (hidden by the bench). raise_ 0..1 lifts the right hand to ask."""
    bob = math.sin(t * 1.3 + seed) * 0.03
    person(ctx, x, y, s, suit=P["ink"], t=t, seed=seed, la=(0.25, 0.9), ra=(lerp(0.25, 2.3, raise_), lerp(0.9, 0.5, raise_)),
           hair=HAIR[seed % len(HAIR)], hairstyle=seed % 3, head_tilt=bob)
    frect(ctx, x - 9 * s, y - 182 * s, 18 * s, 30 * s, P["white"])  # collar


def justices_shot(ctx, S):
    """High-court bench: nine generic robed justices behind a long raised bench before a drape; a lawyer at the lectern
    in the foreground. p: asks [{"text", "seat" 0-8, "at"}] speech bubbles over a seat (the asker raises a hand; each bubble
    fades when the next starts), reply + reply_at (bubble from the lectern), label (small banner, e.g. "ORAL ARGUMENT")."""
    frect(ctx, -300, -300, W + 600, H + 600, P["cream"])
    asks = S.p.get("asks", [])
    times = [S.bt(a.get("at", i)) for i, a in enumerate(asks)]
    def bg():
        frect(ctx, -300, -300, W + 600, 900, P["brick2"])
        for k in range(-3, 26): frect(ctx, k * 90, -300, 30, 900, shade(P["brick2"], 0.85))  # drape folds
        for x in (-40, 1840): frect(ctx, x, -300, 120, 1000, P["stone"]); frect(ctx, x - 20, 120, 160, 24, shade(P["stone"], 0.9))
        for x in (330, 960, 1590): frect(ctx, x - 50, -300, 100, 1000, P["stone"], 0.95); frect(ctx, x - 64, 110, 128, 20, shade(P["stone"], 0.88))
        circle(ctx, 960, 210, 70, P["ochre2"]); circle(ctx, 960, 210, 58, P["paper"])  # generic scales plaque
        line(ctx, 920, 200, 1000, 200, P["ochre2"], 5); line(ctx, 960, 168, 960, 250, P["ochre2"], 5)
        frect(ctx, -300, 900, W + 600, 400, P["wood2"])
        for k in range(-6, 30): line(ctx, k * 90, 900, k * 90 - 160, H + 40, shade(P["wood2"], 0.9), 3)
    layer(ctx, S, 0.3, bg)
    def bench():
        xs = [220 + i * 185 for i in range(9)]
        for i, x in enumerate(xs):
            r = 0.0
            for j, a in enumerate(asks):
                if a.get("seat") == i:
                    t0 = times[j]; t1 = times[j + 1] if j + 1 < len(times) else 1e9
                    r = max(r, ss(prog(S.lt, t0 - 0.3, 0.4)) * (1 - ss(prog(S.lt, t1 - 0.3, 0.4))))
            _robe(ctx, x, 720, 0.86, S.t, 60 + i, r)
        frect(ctx, -300, 680, W + 600, 260, P["wood"]); frect(ctx, -300, 662, W + 600, 34, shade(P["wood"], 1.2))
        for k in range(-1, 12): frect(ctx, 40 + k * 190, 720, 150, 180, shade(P["wood"], 1.08), r=6)
    layer(ctx, S, 0.6, bench)
    def front():
        ra = S.bt(S.p.get("reply_at", 1e6)); talk = S.lt > ra
        person(ctx, 960, 1150, 1.25, suit=P["navy2"], t=S.t, seed=31, tie=P["brick"], hair=HAIR[1],
               la=(0.2, 0.4), ra=((0.8 + 0.2 * math.sin(S.t * 5)) if talk else 0.25, 0.7))
        frect(ctx, 870, 930, 180, 220, P["wood2"], r=8); frect(ctx, 840, 910, 240, 36, shade(P["wood2"], 1.25), r=8)
        line(ctx, 930, 910, 915, 850, P["grey2"], 5); circle(ctx, 913, 844, 9, P["ink"])
        frect(ctx, 600, 1000, 160, 60, P["wood"], r=6); frect(ctx, 1160, 1000, 160, 60, P["wood"], r=6)
    layer(ctx, S, 1.0, front)
    lab = S.p.get("label")
    if lab:
        k = ss(prog(S.lt, 0.3, 0.5)); w = text_w(ctx, lab, 30) + 40
        frect(ctx, W - 70 - w, H - 120, w, 48, P["ink"], 0.85 * k, r=24); text(ctx, lab, W - 70 - w / 2, H - 86, 30, P["white"], align="center", a=k)
    for j, a in enumerate(asks):
        t0 = times[j]; t1 = times[j + 1] if j + 1 < len(times) else 1e9
        k = back(prog(S.lt, t0, 0.5)) * (1 - ss(prog(S.lt, t1 - 0.3, 0.3)))
        x = 220 + a.get("seat", 4) * 185
        w = text_w(ctx, a["text"], 42) + 70
        bx = clamp(x, 60 + w / 2, W - 60 - w / 2)
        bubble(ctx, bx, 370, a["text"], k, tail=1 if bx >= x else -1, size=42)
    if "reply" in S.p:
        k = back(prog(S.lt, S.bt(S.p["reply_at"]), 0.5))
        bubble(ctx, 1380, 820, S.p["reply"], k, tail=-1, size=42)


def _form(ctx, x, y, title, rows=6, rot=0.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    frect(ctx, -280 + 10, -360 + 14, 560, 720, P["shadow"], 0.2, r=6)
    frect(ctx, -280, -360, 560, 720, P["white"], r=6)
    frect(ctx, -280, -360, 560, 90, P["navy2"], r=6); frect(ctx, -280, -290, 560, 20, P["navy2"])
    sz = 44
    while text_w(ctx, title, sz) > 500 and sz > 24: sz -= 1
    text(ctx, title, 0, -302, sz, P["white"], align="center")
    for k in range(rows):
        yy = -220 + k * 62
        text(ctx, ["NAME", "ADDRESS", "BIRTH DATE", "ID NUMBER", "PARTY", "SIGNATURE"][k % 6], -240, yy - 8, 20, P["grey2"])
        line(ctx, -240, yy + 12, 240, yy + 12, P["grey"], 3)
    ctx.restore()


def two_forms_shot(ctx, S):
    """Voter registration forms on a desk. Left "FEDERAL FORM": a pen ticks the box "I swear I am a U.S. citizen" at p['check_at'].
    Right "STATE FORM": a proof-of-citizenship document (p['doc'], default "BIRTH CERTIFICATE") is clipped on at p['attach_at'].
    p['mode'] "both" | "federal" | "state" (one form centred); optional p['stamp'] (e.g. "FEDERAL ONLY") on the state form at
    p['stamp_at']; labels p['label_l'] / p['label_r'] over each form; p['x'] moves a single form (default 960)."""
    frect(ctx, -300, -300, W + 600, H + 600, P["wood"])
    layer(ctx, S, 0.3, lambda: [line(ctx, -300, y, W + 300, y + 40, P["wood2"], 3) for y in range(-100, H + 100, 70)])
    mode = S.p.get("mode", "both")
    fx = {"both": 560, "federal": S.p.get("x", 960)}.get(mode); sx = {"both": 1360, "state": S.p.get("x", 960)}.get(mode)
    def m():
        if fx is not None:
            _form(ctx, fx, 600, "FEDERAL FORM", 5, -0.02)
            bx, by = fx - 240, 600 + 130
            frect(ctx, bx, by, 44, 44, P["white"]); ctx.rectangle(bx, by, 44, 44); ctx.set_line_width(4); col(ctx, P["ink"]); ctx.stroke()
            text(ctx, "I swear I am a U.S. citizen", bx + 64, by + 34, 30, P["ink"])
            line(ctx, fx - 240, 600 + 260, fx + 100, 600 + 260, P["ink"], 3); text(ctx, "under penalty of perjury", fx - 240, 600 + 300, 22, P["grey2"], bold=False, italic=True)
            ca = S.bt(S.p.get("check_at", 0.5))
            k = ss(prog(S.lt, ca, 0.5))
            if k > 0: check_mark(ctx, bx + 22, by + 20, 1.2, P["teal"], a=k)
            # pen
            u = ss(prog(S.lt, ca - 1.0, 1.0)); out = ss(prog(S.lt, ca + 0.7, 0.8))
            px = lerp(fx + 330, bx + 30, u) + out * 260 + 8 * math.sin(S.t * 18) * (1 if ca < S.lt < ca + 0.5 else 0)
            py = lerp(by + 300, by + 30, u) + out * 200
            ctx.save(); ctx.translate(px, py); ctx.rotate(-0.7)
            frect(ctx, -12, -190, 24, 170, P["brick"], r=8); poly(ctx, [(-12, -20), (12, -20), (0, 12)], P["stone"]); ctx.restore()
        if sx is not None:
            _form(ctx, sx, 600, "STATE FORM", 5, 0.02)
            aa = S.bt(S.p.get("attach_at", 1))
            k = eo(prog(S.lt, aa, 0.7))
            if k > 0:
                ctx.save(); ctx.translate(lerp(sx + 900, sx + 120, k), lerp(380, 520, k)); ctx.rotate(0.06)
                frect(ctx, -170 + 8, -120 + 10, 340, 240, P["shadow"], 0.2, r=6)
                frect(ctx, -170, -120, 340, 240, P["cream"], r=6)
                ctx.rectangle(-156, -106, 312, 212); ctx.set_line_width(3); col(ctx, P["ochre2"]); ctx.stroke()
                doc = S.p.get("doc", "BIRTH CERTIFICATE")
                text(ctx, doc, 0, -60, 26 if len(doc) > 12 else 34, P["ink"], family="Gelasio", align="center")
                for j in range(3): line(ctx, -120, -10 + j * 34, 120 - j * 30, -10 + j * 34, P["grey"], 3)
                poly(ctx, [(90, 50), (130, 50), (120, 100), (110, 85), (100, 100)], P["brick"])  # ribbon
                ctx.restore()
                if k >= 1:  # paper clip
                    ctx.save(); ctx.translate(sx + 30, 420); ctx.rotate(0.2)
                    rrect(ctx, -14, -50, 28, 100, 14); ctx.set_line_width(6); col(ctx, P["grey2"]); ctx.stroke(); ctx.restore()
                    kt = back(prog(S.lt, aa + 0.8, 0.5))
                    if kt > 0:
                        ctx.save(); ctx.translate(sx + 120, 720); ctx.scale(kt, kt)
                        lab = "PROOF OF CITIZENSHIP"; w = text_w(ctx, lab, 30) + 40
                        frect(ctx, -w / 2, -30, w, 56, P["brick"], r=8); text(ctx, lab, 0, 10, 30, P["white"], align="center"); ctx.restore()
            if "stamp" in S.p:
                ks = prog(S.lt, S.bt(S.p.get("stamp_at", 2)), 0.25)
                if ks > 0: stamp_mark(ctx, sx - 40, 880, 1.2 * (1.5 - 0.5 * eo(ks)), S.p["stamp"], c=P["ochre2"], a=ks)
        for x, key, dflt, c in ((fx, "label_l", None, P["teal"]), (sx, "label_r", None, P["brick"])):
            lab = S.p.get(key)
            if x is not None and lab:
                w = text_w(ctx, lab, 34) + 50
                frect(ctx, x - w / 2, 150, w, 58, c, r=10); text(ctx, lab, x, 191, 34, P["white"], align="center")
    layer(ctx, S, 1.0, m, push=0.05)


def voter_rolls_shot(ctx, S):
    """A voter-roll ledger: a magnifying glass scans down the rows from p['scan_at']; flagged rows turn red and are struck out at
    p['strike_at']; at p['quiet_at'] a calendar (p['cal_head'] "DAYS BEFORE" / p['days'] "90") pops up and a QUIET PERIOD
    band with a padlock drops across the ledger (p['quiet_label']). p['x'] ledger centre (default 1180)."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    layer(ctx, S, 0.3, lambda: [line(ctx, -300, k, W + 300, k, P["cream"], 2) for k in range(0, H, 54)])
    cx = S.p.get("x", 1180)
    sa = S.bt(S.p.get("scan_at", 0.2)); sk = S.bt(S.p.get("strike_at", 1e6)); qa = S.bt(S.p.get("quiet_at", 1e6))
    rows = 11; flagged = {2, 6, 9}
    def m():
        frect(ctx, cx - 330 + 10, 170 + 14, 660, 860, P["shadow"], 0.2, r=8)
        frect(ctx, cx - 330, 170, 660, 860, P["white"], r=8)
        frect(ctx, cx - 330, 170, 660, 100, P["teal"], r=8); frect(ctx, cx - 330, 250, 660, 20, P["teal"])
        text(ctx, "VOTER ROLLS", cx, 238, 50, P["white"], align="center", family="Gelasio")
        rng = random.Random(4)
        for i in range(rows):
            y = 320 + i * 64
            fl = i in flagged
            ks = ss(prog(S.lt, sk + 0.25 * sorted(flagged).index(i), 0.4)) if fl else 0
            if ks > 0: frect(ctx, cx - 300, y - 26, 600 * ks, 52, P["brick"], 0.18)
            circle(ctx, cx - 270, y, 14, P["sage2"] if not fl or ks < 0.5 else P["brick"])
            w1 = rng.uniform(160, 260); w2 = rng.uniform(90, 160)
            line(ctx, cx - 230, y, cx - 230 + w1, y, P["grey2"], 12)
            line(ctx, cx + 60, y, cx + 60 + w2, y, P["grey"], 12)
            if ks > 0: line(ctx, cx - 250, y, cx - 250 + 520 * ks, y, P["brick2"], 6)
        # magnifier
        if S.lt > sa:
            u = ((S.lt - sa) / 5.0) % 1.0
            my = 320 + u * (rows - 1) * 64; mx = cx + 40 * math.sin(S.t * 1.7)
            a = 1 - ss(prog(S.lt, qa - 0.2, 0.4))
            if a > 0:
                circle(ctx, mx, my, 70, P["sky"], 0.35 * a)
                ctx.arc(mx, my, 70, 0, 2 * math.pi); ctx.set_line_width(12); col(ctx, P["ink"], a); ctx.stroke()
                line(ctx, mx + 50, my + 50, mx + 130, my + 130, P["ink"], 22, a)
        kq = eo(prog(S.lt, qa, 0.6))
        if kq > 0:
            yb = lerp(-200, 560, kq)
            frect(ctx, cx - 400, yb - 60, 800, 120, P["ochre"], 0.95, r=10)
            ctx.save(); ctx.rectangle(cx - 400, yb - 60, 800, 120); ctx.clip(); ctx.new_path()
            for k in range(-1, 9): poly(ctx, [(cx - 400 + k * 110, yb - 60), (cx - 340 + k * 110, yb - 60), (cx - 400 + k * 110 + 20, yb + 60), (cx - 460 + k * 110 + 20, yb + 60)], P["ink"], 0.08)
            ctx.restore(); ctx.new_path()
            ctx.save(); ctx.translate(cx - 320, yb + 4); padlock(ctx, 0, 0, 1.2, closed=ss(prog(S.lt, qa + 0.6, 0.4))); ctx.restore(); ctx.new_path()
            text(ctx, S.p.get("quiet_label", "QUIET PERIOD"), cx + 70, yb + 22, 56, P["ink"], align="center"); ctx.new_path()
    layer(ctx, S, 1.0, m, push=0.05)
    kc = back(prog(S.lt, qa + 0.2, 0.6))
    if kc > 0:
        ctx.save(); ctx.translate(S.p.get("cal_x", 360), 620); ctx.scale(kc, kc)
        calendar(ctx, 0, 0, 1.3, S.p.get("cal_head", "DAYS BEFORE"), S.p.get("days", "90"), c=P["brick"]); ctx.restore()


# =============================== VOTES & WAR FUNDING (Dec 10, 2026) ===============================
def vote_threshold_shot(ctx, S):
    """Vote tally gauge on a paper board: a YES bar and a NO bar rise (counters tick up) from p['count_at'] to p['yes'] / p['no']
    out of p['seats'] (default 100). Optional dashed threshold line p['need'] (e.g. 60) labelled "<need> NEEDED" (0 = none).
    At p['stamp_at'] a stamp p['stamp'] (e.g. "FAILED", "PASSED") lands, colour p['stamp_color'] (default brick).
    p['label'] header (e.g. "SENATE TEST VOTE"), p['x'] board centre (default 1150)."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    layer(ctx, S, 0.3, lambda: [line(ctx, -300, y, W + 300, y, P["cream"], 18) for y in range(0, H, 60)])
    yes, no = S.p.get("yes", 45), S.p.get("no", 50); seats = S.p.get("seats", 100); need = S.p.get("need", 0)
    ca = S.bt(S.p.get("count_at", 0.2)); sa = S.bt(S.p.get("stamp_at", 1e6)); cx = S.p.get("x", 1150)
    top, base = 390, 900; hmax = base - top
    def m():
        frect(ctx, cx - 430 + 12, 150 + 14, 860, 880, P["shadow"], 0.2, r=10)
        frect(ctx, cx - 430, 150, 860, 880, P["white"], r=10)
        frect(ctx, cx - 430, 150, 860, 96, P["navy2"], r=10); frect(ctx, cx - 430, 226, 860, 20, P["navy2"])
        text(ctx, S.p.get("label", "THE VOTE"), cx, 214, 46, P["white"], align="center", family="Gelasio")
        line(ctx, cx - 360, base, cx + 360, base, P["ink"], 6)
        for i, (lab, v, c, d) in enumerate((("YES", yes, P["teal"], 0.0), ("NO", no, P["brick"], 0.35))):
            x = cx - 170 + i * 340
            u = eo(prog(S.lt, ca + d, 2.2))
            hgt = hmax * (v / seats) * u
            frect(ctx, x - 100, base - hgt, 200, hgt, c, r=6)
            frect(ctx, x - 100, base - hgt, 200, min(hgt, 16), shade(c, 1.2), r=6)
            text(ctx, lab, x, base + 60, 44, P["grey2"], align="center")
        if need:
            kn = ss(prog(S.lt, ca + 0.6, 0.8))
            if kn > 0:
                yn = base - hmax * need / seats
                ctx.save(); ctx.set_dash([26, 16]); line(ctx, cx - 380, yn, cx - 380 + 760 * kn, yn, P["ochre2"], 7, cap=cairo.LINE_CAP_BUTT); ctx.restore()
                ctx.new_path()
                nx = cx + 300 if S.p.get("need_side") == "right" else cx - 300; nw = max(180, text_w(ctx, f"{need} NEEDED", 30) + 24); frect(ctx, nx - nw / 2, yn - 74, nw, 50, P["ochre"], kn, r=6)
                text(ctx, f"{need} NEEDED", nx, yn - 37, 30, P["ink"], align="center", a=kn)
        for i, (v, c, d) in enumerate(((yes, P["teal"], 0.0), (no, P["brick"], 0.35))):  # counters drawn above the line
            x = cx - 170 + i * 340; u = eo(prog(S.lt, ca + d, 2.2)); hgt = hmax * (v / seats) * u
            frect(ctx, x - 80, base - hgt - 86, 160, 74, P["white"], 0.92, r=10)
            text(ctx, str(int(round(v * u))), x, base - hgt - 22, 76, c, align="center", family="Gelasio")
        k = back(prog(S.lt, sa, 0.45))
        if k > 0:
            ctx.save(); ctx.translate(cx, S.p.get("stamp_y", 320)); ctx.scale(1 + 1.2 * (1 - k), 1 + 1.2 * (1 - k))
            stamp_mark(ctx, 0, 0, 1.25, S.p.get("stamp", "FAILED"), c=P[S.p.get("stamp_color", "brick")], a=min(1, k * 1.4))
            ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05)


def _shield(ctx, x, y, s, c):
    ctx.move_to(x, y - 60 * s); ctx.curve_to(x + 40 * s, y - 40 * s, x + 56 * s, y - 50 * s, x + 56 * s, y - 50 * s)
    ctx.curve_to(x + 60 * s, y + 10 * s, x + 30 * s, y + 50 * s, x, y + 66 * s)
    ctx.curve_to(x - 30 * s, y + 50 * s, x - 60 * s, y + 10 * s, x - 56 * s, y - 50 * s)
    ctx.curve_to(x - 56 * s, y - 50 * s, x - 40 * s, y - 40 * s, x, y - 60 * s); ctx.close_path(); col(ctx, c); ctx.fill()


def funding_pipe_shot(ctx, S):
    """War-funding pipeline: coins flow from a small domed legislature (left) along a pipe that forks into two branches.
    Top branch p['top'] (default "OFFENSIVE OPERATIONS", arrow/target icon), bottom branch p['bottom'] (default "DEFENSE", shield
    icon). At p['valve_at'] a valve on the top branch turns shut, its coins stop and a red X appears; the bottom keeps flowing.
    At p['crates_at'] supply crates labelled p['crates'] (default "MUNITIONS") stack up beside the bottom branch."""
    sky(ctx, P["sky"], P["sky2"])
    va = S.bt(S.p.get("valve_at", 1e6)); cra = S.bt(S.p.get("crates_at", 1e6))
    layer(ctx, S, 0.2, lambda: (drift_clouds(ctx, S, 150, 4, seed=8), hills(ctx, 760, 40, P["hill"], 3, 0.8)))
    def m():
        ground(ctx, 860, P["sage"])
        capitol(ctx, 300, 860, 0.62, t=S.t)
        # pipes
        x0, y0, xf = 470, 700, 900
        ytop, ybot, xe = 420, 700, 1560
        pc = P["grey2"]
        line(ctx, x0, y0, xf, y0, pc, 46, cap=cairo.LINE_CAP_BUTT)
        line(ctx, xf, y0, xf, ytop, pc, 46); line(ctx, xf - 23, ytop, xe, ytop, pc, 46, cap=cairo.LINE_CAP_BUTT)
        line(ctx, xf, y0, xe, ybot, pc, 46, cap=cairo.LINE_CAP_BUTT)
        for (yy) in (ytop, ybot): line(ctx, xf - 23, yy - 14, xe, yy - 14, shade(pc, 1.35), 6, a=0.6)
        line(ctx, x0, y0 - 14, xf, y0 - 14, shade(pc, 1.35), 6, a=0.6)
        closed = ss(prog(S.lt, va, 0.9))
        # coins along the path
        L1 = xf - x0; L2t = (y0 - ytop) + (xe - xf); L2b = xe - xf
        for k in range(14):
            d = (S.t * 150 + k * 95) % (L1 + L2t)
            if d < L1: coin(ctx, x0 + d, y0, 15); continue
            d2 = d - L1
            if k % 2 == 0:  # top branch
                if d2 < (y0 - ytop): x, y = xf, y0 - d2
                else: x, y = xf + d2 - (y0 - ytop), ytop
                vx = 1160
                if closed > 0.5 and (x > vx - 30 or y == ytop and x > vx - 30): continue
                coin(ctx, x, y, 15, a=1 - 0.7 * closed if x > vx else 1)
            else:
                if d2 < L2b: coin(ctx, xf + d2, ybot, 15)
        # destinations
        frect(ctx, xe, ytop - 110, 300, 240, P["white"], r=12); frect(ctx, xe, ybot - 110, 300, 240, P["white"], r=12)
        cxT, cxB = xe + 150, xe + 150
        for r_, c in ((54, P["brick"]), (38, P["white"]), (22, P["brick"])): circle(ctx, cxT, ytop - 38, r_, c)
        _shield(ctx, cxB, ybot - 38, 0.75, P["teal"]); check_mark(ctx, cxB, ybot - 38, 0.4, c=P["white"])
        for (lab, yy) in ((S.p.get("top", "OFFENSIVE OPERATIONS"), ytop), (S.p.get("bottom", "DEFENSE"), ybot)):
            ls = wrap(ctx, lab, 26, 280)
            for j, ln in enumerate(ls): text(ctx, ln, xe + 150, yy + 54 + j * 32, 26, P["ink"], align="center")
        # valve on the top branch
        vx = 1160
        frect(ctx, vx - 34, ytop - 40, 68, 80, P["navy2"], r=8)
        ctx.save(); ctx.translate(vx, ytop - 74); ctx.rotate(closed * math.pi / 2)
        line(ctx, -60, 0, 60, 0, P["brick2"] if closed > 0.5 else P["navy"], 18); circle(ctx, 0, 0, 16, P["ink"]); ctx.restore()
        line(ctx, vx, ytop - 40, vx, ytop - 74, P["ink"], 10)
        kx = back(prog(S.lt, va + 0.7, 0.4))
        if kx > 0:
            ctx.save(); ctx.translate(cxT, ytop - 38); ctx.scale(kx, kx)
            line(ctx, -70, -70, 70, 70, P["brick2"], 22); line(ctx, -70, 70, 70, -70, P["brick2"], 22); ctx.restore()
        # crates
        for j in range(5):
            kc = back(prog(S.lt, cra + j * 0.25, 0.4))
            if kc <= 0: continue
            bx, byy = 940 + j * 125, 860
            ctx.save(); ctx.translate(bx + 60, byy); ctx.scale(kc, kc)
            frect(ctx, -60, -96, 120, 96, P["wood"], r=4); frect(ctx, -60, -96, 120, 12, P["wood2"])
            line(ctx, -52, -84, 52, -8, P["wood2"], 6); ctx.restore()
        kl = ss(prog(S.lt, cra + 0.8, 0.5))
        if kl > 0:
            lab = S.p.get("crates", "MUNITIONS"); w = text_w(ctx, lab, 30) + 40
            frect(ctx, 1250 - w / 2, 880, w, 50, P["ochre"], kl, r=6); text(ctx, lab, 1250, 916, 30, P["ink"], align="center", a=kl)
    layer(ctx, S, 1.0, m, push=0.05)


# =============================== THE PACKAGE SPLITS (Dec 11, 2026) ===============================
def package_split_shot(ctx, S):
    """A year-end package comes apart. A stack of binders p['blocks'] (labels, bottom first) sits tied with a red ribbon and a
    tag p['tag'] (default "YEAR-END PACKAGE"). At p['split_at'] the ribbon snaps, the stack wobbles and every binder except
    p['keep'] (default the first label) flies one by one into a tray on the left labelled p['later'] (default "LATER?").
    At p['keep_at'] the kept binder slides right toward a flagged door p['door'] (default "SENATE FLOOR") and a tag
    p['keep_tag'] (e.g. "VOTE FRIDAY") pops above it. p['keep'] "" = every binder flies to the tray; p['later'] "" hides the tray; p['door'] "" hides the
    door; p['tied'] false starts without the ribbon."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    layer(ctx, S, 0.3, lambda: [line(ctx, -300, y, W + 300, y, P["cream"], 18) for y in range(0, H, 60)])
    blocks = S.p.get("blocks", ["STOPGAP", "FARM BILL", "DEFENSE BILL", "SURVEILLANCE", "MUNITIONS"])
    keep = S.p.get("keep", blocks[0])
    sa = S.bt(S.p.get("split_at", 1)); ka = S.bt(S.p.get("keep_at", 1e6))
    cols = [P["navy2"], P["teal"], P["sage2"], P["ochre2"], P["brick2"], P["grey2"]]
    cx, desk_y, bh = 900, 930, 96
    def m():
        frect(ctx, -300, desk_y, W + 600, 400, P["wood"]); frect(ctx, -300, desk_y, W + 600, 14, P["wood2"])
        # tray on the left
        tx, tw = 330, 470
        lab = S.p.get("later", "LATER?")
        if lab:
          frect(ctx, tx - tw / 2 + 8, desk_y - 70 + 10, tw, 70, P["shadow"], 0.2, r=8)
          frect(ctx, tx - tw / 2, desk_y - 70, tw, 70, P["grey2"], r=8); frect(ctx, tx - tw / 2 + 14, desk_y - 70, tw - 28, 16, shade(P["grey2"], 1.25), r=4)
          w = text_w(ctx, lab, 34) + 44
          frect(ctx, tx - w / 2, desk_y + 12, w, 56, P["ochre"], r=8); text(ctx, lab, tx, desk_y + 52, 34, P["ink"], align="center")
        # door on the right
        dx = 1580; dl = S.p.get("door", "SENATE FLOOR")
        if dl:
          frect(ctx, dx - 130, desk_y - 420, 260, 420, P["wood2"], r=10); frect(ctx, dx - 110, desk_y - 400, 220, 400, shade(P["wood"], 1.1), r=8)
          circle(ctx, dx + 80, desk_y - 200, 10, P["gold"])
          kd = ss(prog(S.lt, ka, 1.0))
          frect(ctx, dx - 110, desk_y - 400, 220, 400, P["gold"], 0.25 * kd, r=8)
          w = text_w(ctx, dl, 30) + 40
          frect(ctx, dx - w / 2, desk_y - 490, w, 54, P["navy2"], r=8); text(ctx, dl, dx, desk_y - 452, 30, P["white"], align="center")
          flag(ctx, dx + 165, desk_y - 560, 0.5, S.t, pole_h=560)
        # binders
        others = [i for i, b in enumerate(blocks) if b != keep]
        wob = (0.02 * math.sin(S.t * 9) * math.exp(-max(0, S.lt - sa) * 1.2)) if S.lt > sa else 0.006 * math.sin(S.t * 2)
        stack_h = len(blocks) * 104
        ki = blocks.index(keep) if keep in blocks else -1
        for i, b in enumerate(blocks):
            x0, y0 = (i % 2) * 14 - 7 + cx, desk_y - 55 - i * 104
            bw = 500 - i * 8
            x, y, rot = x0, y0, wob
            if i != ki:
                j = others.index(i); t0 = sa + 0.35 + (len(others) - 1 - j) * 0.3   # top binder leaves first
                u = ss(prog(S.lt, t0, 0.8))
                if u > 0:
                    slot = len(others) - 1 - j
                    xt, yt = tx + (slot % 2) * 12 - 6, desk_y - 70 - 50 - slot * 100
                    x = lerp(x0, xt, u); y = lerp(y0, yt, u) - math.sin(u * math.pi) * 220
                    rot = lerp(wob, -0.03 + 0.06 * (slot % 2), u) + math.sin(u * math.pi) * -0.6
                    bw = lerp(bw, 420, u)
            else:
                # the kept binder settles onto the desk once the others are gone, then slides to the door
                gone = sa + 0.35 + len(others) * 0.3 + 0.6
                ud = ss(prog(S.lt, gone, 0.6))
                y = lerp(y0, desk_y - 55, ud)
                us = ss(prog(S.lt, ka, 1.2))
                x = lerp(x0, dx - 420, us)
            ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
            _block(ctx, 0, 0, bw, bh, cols[i % len(cols)], b); ctx.restore()
        # ribbon + tag around the stack until it snaps
        kr = prog(S.lt, sa, 0.5)
        top_y = desk_y - stack_h
        if kr < 1 and S.p.get("tied", True):
            a = 1 - kr
            rx_ = cx + 175
            line(ctx, rx_ - kr * 160, desk_y, rx_ - kr * 160, top_y - 10 + kr * 200, P["brick"], 22, a=a)
            line(ctx, rx_ + 4 + kr * 160, desk_y, rx_ + 4 + kr * 160, top_y - 10 + kr * 200, P["brick"], 8, a=a * 0.6)
            for sgn in (-1, 1):
                ctx.save(); ctx.translate(rx_ + sgn * 6, top_y - 20 - kr * 80); ctx.rotate(sgn * (0.5 + kr * 2))
                poly(ctx, [(0, 0), (sgn * 70, -40), (sgn * 70, 40)], P["brick2"], a); ctx.restore()
            tg = S.p.get("tag", "YEAR-END PACKAGE"); w = text_w(ctx, tg, 32) + 40
            ctx.save(); ctx.translate(cx + 380, top_y + 40 + kr * 300); ctx.rotate(0.12 + kr)
            frect(ctx, -w / 2, -30, w, 58, P["white"], a, r=6); circle(ctx, -w / 2 + 18, -1, 7, P["grey"], a)
            text(ctx, tg, 8, 10, 32, P["ink"], align="center", a=a); ctx.restore()
        if S.lt > sa and S.lt < sa + 0.6 and S.p.get("tied", True):  # snap flash
            g = 1 - prog(S.lt, sa, 0.6)
            for k in range(8):
                an = k * math.pi / 4
                line(ctx, cx + 175 + math.cos(an) * 40, top_y + math.sin(an) * 40, cx + 175 + math.cos(an) * (40 + 90 * (1 - g)), top_y + math.sin(an) * (40 + 90 * (1 - g)), P["gold"], 8, a=g)
        kt = S.p.get("keep_tag")
        if kt:
            kk = back(prog(S.lt, ka + 0.9, 0.5))
            if kk > 0:
                ctx.save(); ctx.translate(dx - 420, desk_y - 200); ctx.scale(kk, kk); ctx.rotate(-0.04)
                w = text_w(ctx, kt, 40) + 50
                frect(ctx, -w / 2, -40, w, 72, P["teal"], r=10); text(ctx, kt, 0, 10, 40, P["white"], align="center"); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05)


# =============================== STOPGAP PASSES (Dec 12, 2026) ===============================
def bridge_shot(ctx, S):
    """A stopgap as a temporary bridge. Two cliffs over a river gorge: the left cliff carries a calendar p['left']
    (default ["FUNDING ENDS","DEC 12"]), the right one p['right'] (default ["NEW DEADLINE","MAR 19"]). From p['build_at'] wooden
    planks drop in one by one and rope rails draw across; a banner p['label'] (default "STOPGAP") swings up in the middle.
    At p['cross_at'] a small columned office building on a wagon rolls across from left to right. p['wobble'] true makes
    the planks sway (a fragile bridge). p['wagon'] false hides the parked wagon until cross_at."""
    sky(ctx, P["sky"], P["sky2"])
    layer(ctx, S, 0.15, lambda: (sun(ctx, 1500, 190, 70), drift_clouds(ctx, S, 150, 4, seed=3)))
    layer(ctx, S, 0.35, lambda: hills(ctx, 640, 60, P["hill"], 3, 0.8))
    ba = S.bt(S.p.get("build_at", 0.2)); ca = S.bt(S.p.get("cross_at", 1e6))
    L, R, Y = 560, 1360, 690
    def m():
        # shadowed gorge + river at the bottom
        poly(ctx, [(L - 60, Y), (R + 60, Y), (R + 20, 920), (L - 20, 920)], shade(P["hill2"], 0.62))
        poly(ctx, [(L - 60, Y), (R + 60, Y), (R + 40, 800), (L - 40, 800)], shade(P["hill2"], 0.5), 0.5)
        frect(ctx, L - 40, 900, R - L + 80, 300, P["water"])
        waves(ctx, 930, S.t, shade(P["water"], 1.15), amp=8)
        # cliffs
        for side in (-1, 1):
            if side < 0: pts = [(-300, Y), (L, Y), (L - 40, 820), (L - 90, 1000), (L - 60, 1300), (-300, 1300)]
            else: pts = [(R, Y), (W + 300, Y), (W + 300, 1300), (R + 60, 1300), (R + 90, 1000), (R + 40, 820)]
            poly(ctx, pts, P["hill2"])
            poly(ctx, [(p[0], p[1] + (0 if p[1] <= Y else 0)) for p in pts[:2]] + [(pts[1][0], Y + 40), (pts[0][0], Y + 40)], P["sage2"])
        for x in (110, 280, 1680, 1830): tree(ctx, x, Y, 0.9, kind=x % 2)
        # calendars on posts
        for (x, cal, c) in ((420, S.p.get("left", ["FUNDING ENDS", "DEC 12"]), P["brick"]),
                            (1520, S.p.get("right", ["NEW DEADLINE", "MAR 19"]), P["teal"])):
            line(ctx, x, Y, x, Y - 100, P["wood2"], 12)
            calendar(ctx, x, Y - 310, 1.0, cal[0], cal[1], c=c)
        # planks
        n = 14; pw = (R - L) / n
        wob = S.p.get("wobble", False)
        built = 0
        for k in range(n):
            u = prog(S.lt, ba + k * 0.11, 0.35)
            if u <= 0: continue
            built = k + 1
            sag = math.sin((k + 0.5) / n * math.pi) * 40
            sway = (math.sin(S.t * 3 + k * 0.7) * 6) if wob else 0
            y = lerp(Y - 400, Y + sag + sway, eo(u))
            frect(ctx, L + k * pw + 3, y, pw - 6, 22, P["wood"], r=3)
            line(ctx, L + k * pw + 10, y + 11, L + (k + 1) * pw - 10, y + 11, P["wood2"], 3)
        # ropes
        fr = prog(S.lt, ba + 0.4, n * 0.11 + 0.4)
        if fr > 0:
            for dy in (0, -90):
                ctx.save(); col(ctx, P["wood2"]); ctx.set_line_width(6)
                steps = 30
                for i in range(int(steps * fr) + 1):
                    xx = L + (R - L) * i / steps
                    yy = Y + dy + 12 + math.sin(i / steps * math.pi) * (40 if dy == 0 else 55)
                    (ctx.move_to if i == 0 else ctx.line_to)(xx, yy)
                ctx.stroke(); ctx.restore()
            for x in (L, R):
                line(ctx, x, Y + 10, x, Y - 110, P["wood2"], 14)
        # banner
        lab = S.p.get("label", "STOPGAP")
        kb = back(prog(S.lt, ba + n * 0.11 + 0.3, 0.6))
        if kb > 0 and lab:
            w = text_w(ctx, lab, 46) + 60
            ctx.save(); ctx.translate((L + R) / 2, Y - 170); ctx.scale(kb, kb); ctx.rotate(0.03 * math.sin(S.t * 1.5))
            line(ctx, -w / 2 + 20, 30, -w / 2 + 20, 120, P["wood2"], 6); line(ctx, w / 2 - 20, 30, w / 2 - 20, 120, P["wood2"], 6)
            frect(ctx, -w / 2 + 6, -40 + 8, w, 76, P["shadow"], 0.2, r=8)
            frect(ctx, -w / 2, -40, w, 76, P["ochre"], r=8); text(ctx, lab, 0, 16, 46, P["ink"], align="center")
            ctx.restore()
        # wagon with an office building
        u = ss(prog(S.lt, ca, 4.5))
        x = lerp(170, 1790, u) if S.lt >= ca else 170
        if S.lt >= ca or S.p.get("wagon", True):
            on = L < x < R
            sag = math.sin(clamp((x - L) / (R - L)) * math.pi) * 40 if on else 0
            by = Y + sag - 26
            frect(ctx, x - 130, by - 40, 260, 34, P["wood2"], r=6)
            columns_facade(ctx, x, by - 40, 200, 120, 0.6, 5, c=P["stone"], door=True)
            poly(ctx, [(x - 120, by - 40 - 7 - 120), (x + 120, by - 40 - 7 - 120), (x, by - 40 - 7 - 175)], P["stone"])
            for wx in (-85, 85):
                ctx.save(); ctx.translate(x + wx, by + 4); ctx.rotate(x / 34)
                circle(ctx, 0, 0, 30, P["ink"]); circle(ctx, 0, 0, 20, P["wood"])
                line(ctx, -20, 0, 20, 0, P["ink"], 4); line(ctx, 0, -20, 0, 20, P["ink"], 4); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05, focus=(960, 620))


def senate_hold_shot(ctx, S):
    """A senator's hold stalls a vote. Chamber interior: wood-panelled wall, a big wall clock whose hands race (hours pass),
    rows of desks with seated generic lawmakers. A lawmaker at the front desk rises at p['hold_at'] and raises a red sign
    p['sign'] (default "HOLD"). A card p['topic'] (default "DAYLIGHT TIME", sun/moon icon) pops beside him at p['topic_at'].
    At p['lift_at'] the sign lowers and a teal badge p['lift_label'] (default "HOLD LIFTED") pops up; the clock slows."""
    frect(ctx, -300, -300, W + 600, H + 600, shade(P["cream"], 0.95))
    ha = S.bt(S.p.get("hold_at", 0.1)); ta = S.bt(S.p.get("topic_at", 1e6)); la = S.bt(S.p.get("lift_at", 1e6))
    def back_():
        for k in range(-2, 12):
            frect(ctx, k * 190, 0, 170, 640, shade(P["wood"], 1.25), r=6)
            frect(ctx, k * 190 + 20, 40, 130, 260, shade(P["wood"], 1.35), r=4)
        frect(ctx, -300, 620, W + 600, 40, P["wood2"])
        # drape + plain emblem-free banner
        frect(ctx, 760, 40, 400, 220, P["navy2"], r=8); frect(ctx, 780, 60, 360, 180, P["navy"], r=6)
        for k in range(5): circle(ctx, 860 + k * 50, 150, 10, P["gold"])
    layer(ctx, S, 0.3, back_)
    def m():
        frect(ctx, -300, 660, W + 600, 700, P["wood2"]); frect(ctx, -300, 660, W + 600, 10, shade(P["wood2"], 1.2))
        # clock (hands race while the hold lasts)
        speed = 6.0 if S.lt < la else 0.5
        tt = (min(S.lt, la) - ha) * 6.0 + max(0, S.lt - la) * 0.5 if S.lt > ha else 0
        clock(ctx, 1640, 250, 130, tt, 1.0)
        text(ctx, S.p.get("clock_label", "WAITING..."), 1640, 440, 34, P["ink"], align="center")
        # seated lawmakers in two rows
        for row, (yb, s) in enumerate(((800, 0.75), (990, 0.95))):
            for j in range(6):
                x = 140 + j * 300 + row * 120
                if (row == 1 and j == 2) or (row == 0 and j == 2): continue
                suit = [P["navy2"], P["brick2"], P["grey2"], P["teal"], P["navy"], P["ochre2"]][(j + row * 3) % 6]
                person(ctx, x, yb, s, suit=suit, t=S.t, seed=j + row * 7, legs=False, la=(0.1, 0.2), ra=(0.1, 0.2),
                       head_tilt=0.15 * math.sin(S.t * 0.7 + j), skirt=(j + row) % 3 == 0, hairstyle=(j + row) % 2)
                frect(ctx, x - 110 * s, yb - 70 * s, 220 * s, 90 * s, P["wood"], r=6)
                frect(ctx, x - 110 * s, yb - 70 * s, 220 * s, 14 * s, shade(P["wood"], 1.2), r=4)
        # standing lawmaker with the HOLD sign
        x0, yb = 780, 1100
        up = ss(prog(S.lt, ha, 0.8)) * (1 - ss(prog(S.lt, la, 0.8)))
        hb, hf = person(ctx, x0, yb, 1.35, suit=P["navy2"], t=S.t, seed=11, facing=1,
                        ra=(lerp(0.2, 2.9, up), lerp(0.3, 0.1, up)), la=(0.15, 0.3))
        if up > 0.02:
            sg = S.p.get("sign", "HOLD")
            w = text_w(ctx, sg, 64) + 60
            ctx.save(); ctx.translate(hf[0], hf[1]); ctx.rotate(0.04 * math.sin(S.t * 2))
            line(ctx, 0, 30, 0, -60, P["wood"], 8)
            frect(ctx, -w / 2, -60 - 110 * up, w, 110 * up, P["brick"], r=10)
            if up > 0.6: text(ctx, sg, 0, -60 - 110 * up + 80, 64, P["white"], align="center", a=ss((up - 0.6) / 0.4))
            ctx.restore()
        frect(ctx, x0 - 170, yb - 120, 340, 140, P["wood"], r=8); frect(ctx, x0 - 170, yb - 120, 340, 16, shade(P["wood"], 1.2), r=6)
        # topic card with sun / moon
        kt = back(prog(S.lt, ta, 0.6)) * (1 - ss(prog(S.lt, la + 0.5, 0.5)) * 0.0)
        if kt > 0:
            tp = S.p.get("topic", "DAYLIGHT TIME")
            w = max(300, text_w(ctx, tp, 38) + 60)
            ctx.save(); ctx.translate(1180, 420); ctx.scale(kt, kt); ctx.rotate(-0.03)
            frect(ctx, -w / 2 + 8, -150 + 10, w, 250, P["shadow"], 0.2, r=10)
            frect(ctx, -w / 2, -150, w, 250, P["white"], r=10)
            ang = S.t * 0.8
            circle(ctx, -55, -50, 42, P["gold"])
            for k in range(8):
                a = ang + k * math.pi / 4
                line(ctx, -55 + math.cos(a) * 52, -50 + math.sin(a) * 52, -55 + math.cos(a) * 66, -50 + math.sin(a) * 66, P["gold"], 6)
            circle(ctx, 60, -50, 40, P["navy2"]); circle(ctx, 78, -64, 36, P["white"])
            text(ctx, tp, 0, 70, 38, P["ink"], align="center")
            ctx.restore()
        kl = back(prog(S.lt, la + 0.5, 0.6))
        if kl > 0:
            lb = S.p.get("lift_label", "HOLD LIFTED")
            w = text_w(ctx, lb, 48) + 120
            ctx.save(); ctx.translate(x0 + 40, 560); ctx.scale(kl, kl); ctx.rotate(-0.04)
            frect(ctx, -w / 2 + 8, -44 + 10, w, 88, P["shadow"], 0.2, r=12)
            frect(ctx, -w / 2, -44, w, 88, P["teal"], r=12)
            check_mark(ctx, -w / 2 + 50, 0, 0.6, P["white"])
            text(ctx, lb, 30, 17, 48, P["white"], align="center"); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05, focus=(900, 600))


# =============================== DEFENSE BILL LOGJAM (Dec 13, 2026) ===============================
def _at(S, key, default=None):
    """beat time for an optional trigger; missing or >= 90 means never (beat_time clamps big beats to the unit's end)"""
    v = S.p.get(key, default)
    return 1e9 if v is None or v >= 90 else S.bt(v)

def streak_shot(ctx, S):
    """A long winning streak on a paper board: p['n'] (default 65) small tiles pop in one by one with green checks from
    p['count_at'] while a big counter ticks up to n and a caption p['label'] (default "YEARS IN A ROW") appears. At p['doubt_at']
    a larger final tile p['last'] (default "THIS YEAR") drops in with a pulsing "?"; at p['crack_at'] a red crack splits it.
    p['heading'] (default "DEFENSE BILL BECOMES LAW") sits on the board header."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    layer(ctx, S, 0.3, lambda: [line(ctx, -300, y, W + 300, y, P["cream"], 18) for y in range(0, H, 60)])
    n = S.p.get("n", 65); ca = S.bt(S.p.get("count_at", 0.1)); da = _at(S, "doubt_at"); kr = _at(S, "crack_at")
    bx, by, bw, bh = 640, 150, 1200, 800
    def m():
        frect(ctx, bx + 12, by + 14, bw, bh, P["shadow"], 0.2, r=10)
        frect(ctx, bx, by, bw, bh, P["white"], r=10)
        frect(ctx, bx, by, bw, 96, P["navy2"], r=10); frect(ctx, bx, by + 76, bw, 20, P["navy2"])
        text(ctx, S.p.get("heading", "DEFENSE BILL BECOMES LAW"), bx + bw / 2, by + 64, 44, P["white"], align="center", family="Gelasio")
        cols_ = 13; tw, th, gap = 64, 54, 14
        gx = bx + 60; gy = by + 140
        dur = 3.2
        shown = 0
        for i in range(n):
            k = back(prog(S.lt, ca + dur * i / n, 0.35))
            if k <= 0: continue
            shown = i + 1
            r_, c_ = divmod(i, cols_)
            x = gx + c_ * (tw + gap) + tw / 2; y = gy + r_ * (th + gap) + th / 2
            ctx.save(); ctx.translate(x, y); ctx.scale(k, k)
            frect(ctx, -tw / 2, -th / 2, tw, th, P["teal"] if i % 2 else P["teal2"], r=6)
            check_mark(ctx, 0, 2, 0.32, c=P["white"])
            ctx.restore()
        # counter
        u = eo(prog(S.lt, ca, dur))
        cx = bx + 60 + (cols_ * (tw + gap)) / 2
        frect(ctx, cx - 250, by + bh - 190, 500, 130, P["cream"], r=12)
        text(ctx, str(int(round(n * u))), cx - 120, by + bh - 92, 96, P["teal"], align="center", family="Gelasio")
        kl = ss(prog(S.lt, ca + 0.5, 0.6))
        text(ctx, S.p.get("label", "YEARS IN A ROW"), cx + 60, by + bh - 110, 30, P["ink"], align="center", a=kl)
        text(ctx, "AND COUNTING?" if S.lt >= da else "", cx + 60, by + bh - 74, 26, P["brick"], align="center", a=kl)
        # final tile
        kd = back(prog(S.lt, da, 0.5))
        if kd > 0:
            fx, fy = bx + bw - 140, by + bh - 150
            ctx.save(); ctx.translate(fx, fy - 40 * (1 - kd)); ctx.scale(kd, kd)
            frect(ctx, -95 + 6, -110 + 8, 190, 220, P["shadow"], 0.2, r=10)
            frect(ctx, -95, -110, 190, 220, P["ochre"], r=10)
            text(ctx, S.p.get("last", "THIS YEAR"), 0, -70, 28, P["ink"], align="center")
            pul = 1 + 0.08 * math.sin(S.t * 6)
            ctx.save(); ctx.scale(pul, pul); text(ctx, "?", 0, 70, 130, P["brick2"], align="center", family="Gelasio"); ctx.restore()
            kc = ss(prog(S.lt, kr, 0.5))
            if kc > 0:
                pts = [(-10, -110), (12, -60), (-14, -20), (16, 30), (-6, 70), (8, 110)]
                m_ = max(2, int(len(pts) * kc))
                ctx.move_to(*pts[0])
                for p_ in pts[1:m_]: ctx.line_to(*p_)
                ctx.set_line_width(9); col(ctx, P["brick2"]); ctx.stroke()
            ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05, focus=(1240, 560))


def _binder(ctx, x, y, w, h, c, title, sub=""):
    frect(ctx, x - w / 2 + 10, y - h / 2 + 12, w, h, P["shadow"], 0.22, r=12)
    frect(ctx, x - w / 2, y - h / 2, w, h, c, r=12)
    frect(ctx, x - w / 2, y - h / 2, 46, h, shade(c, 0.8), r=12)
    for k in (-0.3, 0.3): circle(ctx, x - w / 2 + 23, y + k * h, 9, P["grey"])
    frect(ctx, x - w / 2 + 80, y - h / 2 + 70, w - 130, 120 if sub else 90, P["white"], r=8)
    fs = 46
    while text_w(ctx, title, fs, family="Gelasio") > w - 180 and fs > 20: fs -= 2
    text(ctx, title, x + 23, y - h / 2 + 132, fs, P["ink"], align="center", family="Gelasio")
    if sub: text(ctx, sub, x + 23, y - h / 2 + 172, 26, P["grey2"], align="center")


def defense_binder_shot(ctx, S):
    """The annual defense bill as a thick navy binder on a desk, labelled p['title'] (default "DEFENSE BILL").
    At p['tag_at'] a gold price tag p['tag'] (e.g. "$1.15 TRILLION") swings down beside it; from p['tabs_at'] coloured tabs
    p['tabs'] (e.g. ["TROOP PAY","WEAPONS","BASES"]) slide out of the side one by one. At p['split_at'] the binder splits into
    two copies that slide apart, labelled p['left'] / p['right'] (default "HOUSE VERSION" / "SENATE VERSION"), with red
    jagged lines flashing between them. At p['note_at'] a sticky note p['note'] (e.g. "NO IRAN LIMITS") slaps onto the
    binder. p['pair'] (e.g. "SURVEILLANCE") adds a second teal binder behind it on the left; at p['pair_at'] a red ribbon
    ties the two together and a tag p['pair_tag'] (default "TIED TOGETHER") pops. p['x'] centre (default 1180)."""
    frect(ctx, -300, -300, W + 600, H + 600, P["cream"])
    layer(ctx, S, 0.3, lambda: [frect(ctx, x, -300, 90, H + 600, P["paper"], 0.6) for x in range(-300, W + 300, 180)])
    cx = S.p.get("x", 1180)
    ta = _at(S, "tag_at"); tb = _at(S, "tabs_at"); sa = _at(S, "split_at")
    na = _at(S, "note_at")
    def m():
        frect(ctx, -300, 880, W + 600, 400, P["wood"]); frect(ctx, -300, 880, W + 600, 18, P["wood2"])
        u = ss(prog(S.lt, sa, 1.2))
        w, h = 520, 640; y = 880 - h / 2 - 10
        tabs = S.p.get("tabs", [])
        tcols = [P["teal"], P["ochre"], P["brick"], P["sage2"], P["navy"]]
        if u <= 0:
            for j, lab in enumerate(tabs):
                k = eo(prog(S.lt, tb + j * 0.35, 0.5))
                if k <= 0: continue
                tw_ = text_w(ctx, lab, 28) + 50
                ty = y - h / 2 + 260 + j * 92
                frect(ctx, cx + w / 2 - 40, ty, 40 + (tw_ + 10) * k, 66, tcols[j % 5], r=8)
                if k > 0.6: text(ctx, lab, cx + w / 2 + 12, ty + 44, 28, P["white"])
            if S.p.get("pair"):
                ctx.save(); ctx.translate(cx - 500, y + 40); ctx.rotate(-0.04)
                _binder(ctx, 0, 0, 440, 560, P["teal"], S.p["pair"]); ctx.restore()
            _binder(ctx, cx, y, w, h, P["navy2"], S.p.get("title", "DEFENSE BILL"), S.p.get("sub", ""))
            pa = _at(S, "pair_at"); kp = ss(prog(S.lt, pa, 0.8))
            if S.p.get("pair") and kp > 0:
                yy = y + 60
                line(ctx, cx - 740, yy, lerp(cx - 740, cx + w / 2 + 10, kp), yy, P["brick"], 26, cap=cairo.LINE_CAP_BUTT)
                kt = back(prog(S.lt, pa + 0.7, 0.5))
                if kt > 0:
                    lab = S.p.get("pair_tag", "TIED TOGETHER"); tw_ = text_w(ctx, lab, 36) + 50
                    ctx.save(); ctx.translate(cx - 250, yy + 120); ctx.rotate(0.05); ctx.scale(kt, kt)
                    frect(ctx, -tw_ / 2 + 6, -36, tw_, 76, P["shadow"], 0.2, r=8)
                    frect(ctx, -tw_ / 2, -42, tw_, 76, P["white"], r=8); circle(ctx, -tw_ / 2 + 18, -4, 7, P["grey"])
                    text(ctx, lab, 10, 10, 36, P["ink"], align="center"); ctx.restore()
        else:
            d = 330 * u
            for sgn, lab, c in ((-1, S.p.get("left", "HOUSE VERSION"), P["navy2"]), (1, S.p.get("right", "SENATE VERSION"), P["teal"])):
                xx = cx + sgn * d; rot = sgn * 0.05 * u
                ctx.save(); ctx.translate(xx, y); ctx.rotate(rot); ctx.scale(lerp(1, 0.78, u), lerp(1, 0.78, u))
                _binder(ctx, 0, 0, w, h, c, S.p.get("title", "DEFENSE BILL"), lab)
                ctx.restore()
            if u > 0.6:
                fl = 0.5 + 0.5 * math.sin(S.t * 14)
                for j in range(3):
                    yy = y - 120 + j * 120
                    pts = [(cx - 50, yy), (cx - 15, yy - 30), (cx + 10, yy + 20), (cx + 50, yy - 10)]
                    ctx.move_to(*pts[0]); [ctx.line_to(*p_) for p_ in pts[1:]]
                    ctx.set_line_width(8); col(ctx, P["brick"], 0.5 + 0.5 * fl); ctx.stroke()
        k = back(prog(S.lt, ta, 0.6))
        if k > 0:
            lab = S.p.get("tag", "$1.15 TRILLION"); tw_ = text_w(ctx, lab, 40) + 60
            tx = cx - w / 2 - 60 - tw_ / 2 if u <= 0 else cx
            ty = 240 if u <= 0 else 170
            sw = 0.12 * math.sin(S.t * 2.2) * (1 - 0.5 * k)
            ctx.save(); ctx.translate(tx, ty - 120); ctx.rotate(sw)
            line(ctx, 0, 0, 0, 120 * k, P["ink"], 4)
            ctx.translate(0, 120 * k)
            frect(ctx, -tw_ / 2 + 6, 8, tw_, 86, P["shadow"], 0.2, r=10)
            frect(ctx, -tw_ / 2, 0, tw_, 86, P["gold"], r=10); circle(ctx, 0, 18, 8, P["white"])
            text(ctx, lab, 0, 68, 40, P["ink"], align="center")
            ctx.restore()
        kn = back(prog(S.lt, na, 0.45))
        if kn > 0:
            lab = S.p.get("note", "NOTE"); ls = wrap(ctx, lab, 34, 230)
            ctx.save(); ctx.translate(cx + 40, y + 120); ctx.rotate(-0.08); ctx.scale(1 + 0.6 * (1 - kn), 1 + 0.6 * (1 - kn))
            frect(ctx, -140 + 6, -90 + 8, 280, 200, P["shadow"], 0.2 * kn)
            frect(ctx, -140, -90, 280, 200, P["rose"], min(1, kn * 1.3))
            for j, ln in enumerate(ls): text(ctx, ln, 0, -20 + j * 44, 34, P["ink"], align="center", a=min(1, kn * 1.3))
            ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05, focus=(cx, 560))


def listening_post_shot(ctx, S):
    """How foreign-intelligence collection works, drawn generically. Left: an island town across the sea labelled p['abroad']
    (default "ABROAD") where a figure talks on a phone; right: a house labelled p['home'] (default "UNITED STATES") with a
    second caller. Signal waves travel across the water both ways; a big dish antenna in the middle sways and catches them,
    and message envelopes drop into a filing box p['box'] (default "COLLECTED"). At p['american_at'] the right-hand caller
    is highlighted with a tag p['tag'] (default "AN AMERICAN"); at p['warrant_at'] a stamp-like tag p['warrant'] (default
    "WARRANT?") pops above the box."""
    sky(ctx, P["dusk2"], P["sky2"])
    aa = _at(S, "american_at"); wa = _at(S, "warrant_at")
    layer(ctx, S, 0.15, lambda: drift_clouds(ctx, S, 140, 4, seed=21))
    def m():
        frect(ctx, -300, 760, W + 600, 600, P["water"]); waves(ctx, 790, S.t, amp=8)
        # left island
        poly(ctx, [(-300, 760), (520, 760), (460, 700), (-300, 690)], P["hill2"])
        for j, x in enumerate((90, 230, 360)): house(ctx, x, 700, 0.6 + 0.08 * (j % 2), roof=P["ochre2"])
        person(ctx, 450, 760, 0.75, suit=P["teal"], t=S.t, seed=31, ra=(2.4, 1.9), la=(0.1, 0.2), facing=1)
        # right shore
        poly(ctx, [(1420, 690), (W + 300, 680), (W + 300, 760), (1380, 760)], P["sage"])
        house(ctx, 1640, 690, 0.8, roof=P["brick2"])
        hl = ss(prog(S.lt, aa, 0.5))
        if hl > 0: circle(ctx, 1490, 650, 110, P["gold"], 0.25 * hl + 0.08 * hl * math.sin(S.t * 5))
        person(ctx, 1490, 760, 0.75, suit=P["navy"], t=S.t, seed=32, ra=(2.4, 1.9), la=(0.1, 0.2), facing=-1)
        for lab, x in ((S.p.get("abroad", "ABROAD"), 230), (S.p.get("home", "UNITED STATES"), 1640)):
            w = text_w(ctx, lab, 28) + 36; frect(ctx, x - w / 2, 470, w, 46, P["ink"], 0.8, r=23)
            text(ctx, lab, x, 503, 28, P["white"], align="center")
        # signal waves between callers
        for k in range(6):
            ph = (S.t * 0.45 + k / 6) % 1.0
            x = lerp(500, 1440, ph) if k % 2 == 0 else lerp(1440, 500, ph)
            yy = 560 - math.sin(ph * math.pi) * 170
            for r_ in (14, 26, 38):
                ctx.new_sub_path()
                ctx.arc(x, yy, r_, -0.9, 0.9) if k % 2 == 0 else ctx.arc(x, yy, r_, math.pi - 0.9, math.pi + 0.9)
                ctx.set_line_width(5); col(ctx, P["white"], 0.85); ctx.stroke()
        # dish antenna on a rock in the middle
        poly(ctx, [(840, 780), (1320, 780), (1290, 730), (1040, 720), (880, 715)], P["grey2"])
        line(ctx, 960, 720, 960, 560, P["grey2"], 16)
        ang = -0.35 + 0.12 * math.sin(S.t * 0.9)
        ctx.save(); ctx.translate(960, 560); ctx.rotate(ang)
        ctx.arc(0, 0, 120, 0, math.pi); ctx.close_path(); col(ctx, P["white"]); ctx.fill()
        ctx.arc(0, 0, 120, 0, math.pi); ctx.set_line_width(8); col(ctx, P["grey"]); ctx.stroke()
        line(ctx, 0, 0, 0, -110, P["grey2"], 6); circle(ctx, 0, -116, 12, P["brick"])
        ctx.restore()
        # envelopes dropping into a box
        bxx, byy = 1180, 700
        for k in range(4):
            ph = (S.t * 0.5 + k / 4) % 1.0
            ex = lerp(990, bxx, ph); ey = lerp(560, byy - 70, ph) - math.sin(ph * math.pi) * 60
            envelope(ctx, ex, ey, 0.55, a=min(1, (1 - ph) * 4))
        frect(ctx, bxx - 120, byy - 60, 240, 140, P["wood"], r=8); frect(ctx, bxx - 130, byy - 70, 260, 24, P["wood2"], r=6)
        text(ctx, S.p.get("box", "COLLECTED"), bxx, byy + 30, 30, P["white"], align="center")
        kt = back(prog(S.lt, aa + 0.3, 0.5))
        if kt > 0:
            lab = S.p.get("tag", "AN AMERICAN"); w = text_w(ctx, lab, 30) + 40
            ctx.save(); ctx.translate(1490, 840); ctx.scale(kt, kt)
            frect(ctx, -w / 2, -28, w, 56, P["gold"], r=10); text(ctx, lab, 0, 12, 30, P["ink"], align="center"); ctx.restore()
        kw = back(prog(S.lt, wa, 0.5))
        if kw > 0:
            ctx.save(); ctx.translate(bxx, byy - 150); ctx.scale(1 + 0.8 * (1 - kw), 1 + 0.8 * (1 - kw))
            frect(ctx, -140, -44, 280, 74, P["white"], min(1, kw * 1.4), r=8)
            stamp_mark(ctx, 0, 0, 1.0, S.p.get("warrant", "WARRANT?"), c=P["brick"], a=min(1, kw * 1.4), rot=-0.05)
            ctx.restore()
    layer(ctx, S, 1.0, m, push=0.06, focus=(960, 600))


def crossroads_shot(ctx, S):
    """A choice of paths. A road climbs from the bottom and forks; signposts point left p['left'] (default "PASS IT NOW")
    and right p['right'] (default "NEW CONGRESS"), each with an optional small calendar p['left_cal'] / p['right_cal']
    (["HEADER","BIG"]). From p['roll_at'] a wagon carrying a binder p['cargo'] (default "DEFENSE BILL") rolls up the road and
    stops at the fork; at p['ask_at'] a pulsing "?" bubble pops above it. p['go'] "left"/"right" + p['go_at'] sends the wagon
    down one branch (omit to leave it waiting)."""
    sky(ctx, P["sky"], P["sky2"])
    layer(ctx, S, 0.15, lambda: (sun(ctx, 1560, 200, 70), drift_clouds(ctx, S, 150, 4, seed=12)))
    layer(ctx, S, 0.35, lambda: hills(ctx, 560, 70, P["hill"], 9, 0.7))
    ra = S.bt(S.p.get("roll_at", 0.1)); qa = _at(S, "ask_at"); ga = _at(S, "go_at"); go = S.p.get("go")
    fx, fy = 960, 640
    def m():
        ground(ctx, 600, P["sage"])
        poly(ctx, [(840, H + 20), (1080, H + 20), (990, fy), (930, fy)], P["stone"])
        poly(ctx, [(930, fy + 6), (990, fy + 6), (520, 600), (420, 600)], P["stone"])
        poly(ctx, [(930, fy + 6), (990, fy + 6), (1500, 600), (1400, 600)], P["stone"])
        for k in range(8): frect(ctx, 955, 720 + k * 50, 10, 26, P["white"], 0.7)
        # signposts
        for sgn, key in ((-1, "left"), (1, "right")):
            lab = S.p.get(key, "PASS IT NOW" if key == "left" else "NEW CONGRESS")
            px = fx + sgn * 260; py = 560
            line(ctx, px, py + 150, px, py - 40, P["wood2"], 14)
            sw = 0.03 * math.sin(S.t * 1.5 + sgn)
            ctx.save(); ctx.translate(px, py - 40); ctx.rotate(sw)
            w = text_w(ctx, lab, 34) + 70
            pts = [(0, -40), (sgn * w, -40), (sgn * (w + 40), 0), (sgn * w, 40), (0, 40)]
            poly(ctx, pts, P["wood"]); text(ctx, lab, sgn * (w / 2 + 10), 12, 34, P["white"], align="center")
            ctx.restore()
            cal = S.p.get(key + "_cal")
            if cal:
                kc = back(prog(S.lt, ra + 0.6, 0.5))
                if kc > 0:
                    ctx.save(); ctx.translate(px + sgn * 300, 300); ctx.scale(kc, kc); calendar(ctx, 0, 0, 0.8, cal[0], cal[1]); ctx.restore()
        # wagon
        u = ss(prog(S.lt, ra, 3.0))
        x, y = fx, lerp(1180, fy + 150, u); s = lerp(1.15, 0.85, u)
        if go and S.lt >= ga:
            g = ss(prog(S.lt, ga, 3.0)); tx = 470 if go == "left" else 1450
            x = lerp(fx, tx, g); y = lerp(fy + 150, 640, g); s = lerp(0.85, 0.55, g)
        ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
        frect(ctx, -150, -40, 300, 40, P["wood2"], r=6)
        _binder(ctx, 0, -160, 220, 240, P["navy2"], "", "")
        lab = S.p.get("cargo", "DEFENSE BILL"); ls = lab.split(" ") if len(lab) > 8 else [lab]; fs = 40
        while max(text_w(ctx, l_, fs) for l_ in ls) > 160 and fs > 16: fs -= 2
        frect(ctx, -75, -250, 190, 40 + 46 * len(ls), P["white"], r=6)
        for j, l_ in enumerate(ls): text(ctx, l_, 20, -212 + j * 46, fs, P["ink"], align="center")
        rot = (S.t * 3) if (0 < prog(S.lt, ra, 3.0) < 1 or (go and S.lt >= ga)) else 0
        for wx in (-100, 100):
            ctx.save(); ctx.translate(wx, 6); ctx.rotate(rot)
            circle(ctx, 0, 0, 38, P["ink"]); circle(ctx, 0, 0, 26, P["wood"])
            line(ctx, -26, 0, 26, 0, P["ink"], 5); line(ctx, 0, -26, 0, 26, P["ink"], 5); ctx.restore()
        ctx.restore()
        kq = back(prog(S.lt, qa, 0.5))
        if kq > 0 and not (go and S.lt >= ga + 0.5):
            pul = 1 + 0.07 * math.sin(S.t * 6)
            ctx.save(); ctx.translate(x, y - 330 * s); ctx.scale(kq * pul, kq * pul)
            circle(ctx, 0, 0, 62, P["white"]); poly(ctx, [(-14, 52), (14, 52), (0, 86)], P["white"])
            text(ctx, "?", 0, 34, 96, P["brick"], align="center", family="Gelasio"); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05, focus=(960, 640))

# =============================== SUMMITS (Dec 14, 2026) ===============================
GEN_FLAGS = [("teal", "gold"), ("brick", "white"), ("ochre", "navy"), ("sage2", "white"), ("navy2", "rose"),
             ("grey2", "ochre"), ("brick2", "gold"), ("teal2", "white")]


def gen_flag(ctx, x, top, s, t, k, pole_h=260, raise_=1.0):
    """Generic two-colour banner flag (no real country) on a pole; raise_ 0..1 hoists it."""
    c1, c2 = GEN_FLAGS[k % len(GEN_FLAGS)]
    line(ctx, x, top, x, top + pole_h * s, P["grey2"], 5 * s); circle(ctx, x, top - 4 * s, 6 * s, P["gold"])
    fy = top + (1 - raise_) * (pole_h - 70) * s
    fw, fh = 92 * s, 60 * s
    for band in range(2):
        pts = []
        for j in range(9):
            u = j / 8; dy = math.sin(u * 5 - t * 3.2 + k) * 5 * s * u
            pts.append((x + u * fw, fy + band * fh / 2 + dy))
        ctx.move_to(*pts[0])
        for p_ in pts[1:]: ctx.line_to(*p_)
        for p_ in reversed(pts): ctx.line_to(p_[0], p_[1] + fh / 2 + 0.6)
        ctx.close_path(); col(ctx, P[c1] if band == 0 else P[c2]); ctx.fill()
    circle(ctx, x + fw * 0.35, fy + fh / 2 + math.sin(0.35 * 5 - t * 3.2 + k) * 5 * s * 0.35, 9 * s, P["white"] if c2 != "white" else P["ink"], 0.8)


def palm(ctx, x, by, s, t, seed=0):
    sway = math.sin(t * 1.3 + seed) * 0.05
    tx = x + 40 * s; ty = by - 330 * s
    ctx.move_to(x - 12 * s, by); ctx.curve_to(x - 4 * s, by - 150 * s, tx - 20 * s, ty + 120 * s, tx - 6 * s, ty)
    ctx.line_to(tx + 6 * s, ty); ctx.curve_to(tx - 6 * s, ty + 120 * s, x + 14 * s, by - 150 * s, x + 12 * s, by)
    ctx.close_path(); col(ctx, P["wood"]); ctx.fill()
    for k in range(7):
        a = -math.pi / 2 + (k - 3) * 0.48 + sway
        ln = 150 * s
        ex, ey = tx + math.cos(a) * ln, ty + math.sin(a) * ln * 0.6 + abs(k - 3) * 22 * s
        mx, my = tx + math.cos(a) * ln * 0.5, ty + math.sin(a) * ln * 0.5 - 30 * s
        ctx.move_to(tx, ty); ctx.curve_to(mx, my - 14 * s, ex, ey - 10 * s, ex, ey)
        ctx.curve_to(ex, ey + 8 * s, mx, my + 22 * s, tx, ty + 8 * s); ctx.close_path()
        col(ctx, P["sage2"] if k % 2 else P["sage"]); ctx.fill()


def car(ctx, x, by, s, c=None, facing=1, t=0.0):
    c = c or P["ink"]
    frect(ctx, x - 110 * s, by - 62 * s, 220 * s, 44 * s, c, r=14 * s)
    poly(ctx, [(x - 60 * s, by - 60 * s), (x - 36 * s * 1, by - 98 * s), (x + 46 * s, by - 98 * s), (x + 76 * s, by - 60 * s)], c)
    poly(ctx, [(x - 44 * s, by - 62 * s), (x - 28 * s, by - 90 * s), (x + 6 * s, by - 90 * s), (x + 6 * s, by - 62 * s)], P["water"], 0.8)
    poly(ctx, [(x + 14 * s, by - 62 * s), (x + 14 * s, by - 90 * s), (x + 42 * s, by - 90 * s), (x + 64 * s, by - 62 * s)], P["water"], 0.8)
    for wx in (-64, 64):
        circle(ctx, x + wx * s, by - 18 * s, 22 * s, P["shadow"]); circle(ctx, x + wx * s, by - 18 * s, 9 * s, P["grey"])
    circle(ctx, x + 104 * s * facing, by - 46 * s, 6 * s, P["gold"])


def resort_shot(ctx, S):
    """Golf resort hosting a summit: palms, a low clubhouse with arches and a terracotta roof, a banner p['banner']
    (default "G20 SUMMIT"), a row of generic two-colour flags that hoist from p['flags_at'], a putting green with a pin flag
    in front. p['checkpoint_at']: fence + guard booth slide in; p['arrive_at']: barrier lifts and a motorcade of dark cars
    drives in. p['mood'] day/dusk/night (night: windows glow). p['notes'] [{text, head, color, at}] slap paper notes over the scene."""
    mood = S.p.get("mood", "day")
    if mood == "night": sky(ctx, P["navy"], P["navy2"])
    elif mood == "dusk": sky(ctx, P["dusk2"], P["dusk"])
    else: sky(ctx, P["sky"], P["sky2"])
    fa = S.bt(S.p.get("flags_at", 0.15)); ca = _at(S, "checkpoint_at"); aa = _at(S, "arrive_at")
    layer(ctx, S, 0.15, lambda: (sun(ctx, 1560, 220, 64, glow=0.3) if mood != "night" else circle(ctx, 1560, 200, 44, P["cream"]),
                                 drift_clouds(ctx, S, 150, 3, seed=21, a=0.5 if mood == "night" else 0.85)))
    def back_():
        frect(ctx, -300, 600, W + 600, 300, P["hill2"] if mood != "night" else shade(P["hill2"], 0.6))
        for j, x in enumerate([60, 260, 1700, 1880]): palm(ctx, x, 640, 1.05, S.t, j)
    layer(ctx, S, 0.35, back_)
    def m():
        lit = 1.0 if mood == "night" else (0.5 if mood == "dusk" else 0.0)
        # clubhouse
        bx, by, bw, bh = 520, 640, 880, 250
        frect(ctx, bx, by - bh, bw, bh, P["cream"])
        poly(ctx, [(bx - 50, by - bh), (bx + bw + 50, by - bh), (bx + bw - 30, by - bh - 90), (bx + 30, by - bh - 90)], P["rose"])
        poly(ctx, [(840, by - bh - 90), (1080, by - bh - 90), (1040, by - bh - 160), (880, by - bh - 160)], shade(P["rose"], 0.9))
        frect(ctx, 870, by - bh - 70, 180, 160, P["cream"])
        for k in range(7):
            ax = bx + 70 + k * 120
            frect(ctx, ax, by - 170, 70, 170, P["gold"] if lit > 0 else shade(P["cream"], 0.78), 0.55 + 0.35 * lit if lit else 1.0)
            ctx.arc(ax + 35, by - 170, 35, math.pi, 2 * math.pi); col(ctx, P["gold"] if lit > 0 else shade(P["cream"], 0.78), 0.55 + 0.35 * lit if lit else 1.0); ctx.fill()
        lab = S.p.get("banner", "G20 SUMMIT")
        if lab:
            kb = ss(prog(S.lt, fa, 0.8)); w = text_w(ctx, lab, 46) + 80
            frect(ctx, 960 - w / 2, by - bh - 64 + (1 - kb) * -40, w, 66, P["navy"], kb, r=6)
            text(ctx, lab, 960, by - bh - 16 + (1 - kb) * -40, 46, P["white"], align="center", a=kb)
        for k in range(8):
            x = 300 + k * 190 + (120 if k >= 4 else 0)
            if 760 < x < 1180: continue
            gen_flag(ctx, x, 380, 0.95, S.t, k, raise_=ss(prog(S.lt, fa + k * 0.12, 1.2)))
        # driveway + green
        frect(ctx, -300, 640, W + 600, 600, P["sage"])
        poly(ctx, [(820, 640), (1100, 640), (1500, H + 40), (420, H + 40)], P["stone"])
        ctx.save(); ctx.translate(300, 900); ctx.scale(1, 0.32); circle(ctx, 0, 0, 260, P["hill"]); ctx.restore()
        line(ctx, 330, 900, 330, 740, P["white"], 5)
        poly(ctx, [(330, 740), (330 + 70 + 6 * math.sin(S.t * 3), 760), (330, 782)], P["brick"])
        circle(ctx, 330, 902, 10, P["ink"])
        # checkpoint
        kc = ss(prog(S.lt, ca, 0.8))
        if kc > 0:
            ctx.save(); ctx.translate(0, (1 - kc) * 300)
            for x in range(-40, 760, 34): line(ctx, x, 760, x, 860, P["grey2"], 4)
            for x in range(1300, W + 40, 34): line(ctx, x, 760, x, 860, P["grey2"], 4)
            line(ctx, -40, 770, 760, 770, P["grey2"], 4); line(ctx, 1300, 770, W + 40, 770, P["grey2"], 4)
            frect(ctx, 1320, 660, 130, 200, P["white"], r=6); frect(ctx, 1336, 690, 98, 70, P["water"], 0.8)
            frect(ctx, 1310, 650, 150, 20, P["navy"], r=4)
            lift = ss(prog(S.lt, aa, 0.8))
            ctx.save(); ctx.translate(1300, 820); ctx.rotate(-lift * 1.35)
            for k in range(9): frect(ctx, -60 - k * 60, -10, 60, 20, P["brick"] if k % 2 == 0 else P["white"])
            ctx.restore(); frect(ctx, 1286, 800, 28, 60, P["ink"], r=4)
            person(ctx, 1480, 870, 0.8, suit=P["navy"], t=S.t, seed=9, hat="cap", ra=(0.3 + 0.6 * lift, 0.4))
            ctx.restore()
        # motorcade
        if S.lt > aa:
            for j in range(3):
                u = ss(prog(S.lt, aa + 0.5 + j * 0.7, 3.2))
                if u <= 0: continue
                y = lerp(H + 120, 700, u); s = lerp(1.3, 0.55, u)
                car(ctx, lerp(1320, 960, u), y, s, P["ink"] if j != 1 else P["navy"])
    layer(ctx, S, 1.0, m, push=0.06, focus=(960, 600))
    for j, nt in enumerate(S.p.get("notes", [])):
        k = back(prog(S.lt, S.bt(nt.get("at", 0)), 0.5))
        if k <= 0: continue
        txt = nt["text"]; w = text_w(ctx, txt, 44) + 80
        x = 1380 if j % 2 == 0 else 620; y = 560 + j * 170
        ctx.save(); ctx.translate(x, y); ctx.scale(k, k); ctx.rotate(-0.04 if j % 2 == 0 else 0.035)
        frect(ctx, -w / 2 + 8, -48, w, 104, P["shadow"], 0.2, r=8)
        frect(ctx, -w / 2, -56, w, 104, P["paper"], r=8); frect(ctx, -w / 2, -56, 14, 104, C(nt.get("color")))
        frect(ctx, -40, -70, 80, 26, P["ochre"], 0.6)
        if nt.get("head"): text(ctx, nt["head"], -w / 2 + 40, -22, 24, P["grey2"])
        text(ctx, txt, -w / 2 + 40, 30 if nt.get("head") else 12, 44, P["ink"])
        ctx.restore()


def summit_table_shot(ctx, S):
    """Summit meeting room: a long table with p['n'] seats (default 10); delegates in varied suits sit down one by one from
    p['fill_at'] while a counter p['count'] (default 34) + p['count_label'] ticks up top-right. p['empty'] [{seat, label, at}]
    leaves seats empty with a red tag; p['screen'] {seat, label, at} puts a video screen (generic silhouette, blinking dot)
    behind that seat. p['banner'] hangs above (default "G20"). Generic flags stand behind."""
    frect(ctx, -300, -300, W + 600, H + 600, P["cream"])
    n = S.p.get("n", 10); fa = S.bt(S.p.get("fill_at", 0.1))
    empty = {e["seat"]: e for e in S.p.get("empty", [])}
    scr = S.p.get("screen")
    xs = [260 + (W - 520) * (i / (n - 1)) for i in range(n)]
    def bg():
        for k in range(9): frect(ctx, 40 + k * 230, 0, 120, 560, shade(P["cream"], 0.93))
        frect(ctx, -300, 540, W + 600, 30, P["wood2"])
        for k in range(10): gen_flag(ctx, 120 + k * 190, 250, 0.8, S.t, k + 3, pole_h=300)
        lab = S.p.get("banner", "G20")
        if lab:
            w = text_w(ctx, lab, 56) + 120
            frect(ctx, 960 - w / 2, 120, w, 84, P["navy"], r=8); text(ctx, lab, 960, 180, 56, P["gold"], align="center", family="Gelasio")
    layer(ctx, S, 0.35, bg)
    def m():
        frect(ctx, -300, 570, W + 600, 700, shade(P["stone"], 0.95))
        if scr:
            ks = ss(prog(S.lt, S.bt(scr.get("at", 0)), 0.7))
            if ks > 0:
                sx = xs[scr.get("seat", 0)]
                ctx.save(); ctx.translate(sx, 560); ctx.scale(ks, ks)
                frect(ctx, -10, -40, 20, 90, P["grey2"])
                frect(ctx, -150, -260, 300, 200, P["ink"], r=10); frect(ctx, -138, -248, 276, 176, P["navy2"])
                circle(ctx, 0, -180, 34, P["grey"]); frect(ctx, -60, -140, 120, 70, P["grey"], r=30)
                if (S.t % 1.0) < 0.6: circle(ctx, 116, -226, 9, P["brick"])
                lab = scr.get("label", "BY VIDEO"); w = text_w(ctx, lab, 28) + 30
                frect(ctx, -w / 2, -300, w, 40, P["brick"], r=6); text(ctx, lab, 0, -270, 28, P["white"], align="center")
                ctx.restore()
        order = sorted(range(n), key=lambda i: abs(i - (n - 1) / 2))
        for rank, i in enumerate(order):
            x = xs[i]
            frect(ctx, x - 54, 590, 108, 200, P["brick2"] if i % 2 else P["teal2"], r=22)
            if i in empty or (scr and scr.get("seat") == i): continue
            u = ss(prog(S.lt, fa + rank * 0.22, 0.6))
            if u <= 0: continue
            nod = math.sin(S.t * 2 + i) * 0.04
            ctx.save(); ctx.translate(0, (1 - u) * 60); ctx.push_group()
            person(ctx, x, 850, 1.05, suit=[P["navy"], P["grey2"], P["navy2"], P["ink"], P["teal"], P["wood2"]][i % 6], t=S.t,
                   seed=30 + i, tie=[P["brick"], P["gold"], P["teal2"], P["white"]][i % 4] if i % 3 else None, skirt=(i % 3 == 0),
                   hairstyle=1 if i % 3 == 0 else (2 if i % 4 == 1 else 0), head_tilt=nod * 10,
                   ra=(0.9 + 0.3 * math.sin(S.t * 3 + i) if i % 4 == 2 else 0.6, 0.9), la=(0.5, 0.9))
            ctx.pop_group_to_source(); ctx.paint_with_alpha(u); ctx.restore()
        # table
        frect(ctx, 80, 790, W - 160, 34, P["wood"], r=10); frect(ctx, 110, 824, W - 220, 200, P["navy"])
        frect(ctx, 110, 824, W - 220, 14, P["gold"]); frect(ctx, 110, 1010, W - 220, 14, P["gold"])
        for i, x in enumerate(xs):
            frect(ctx, x - 44, 752, 88, 40, P["white"], r=3)
            line(ctx, x - 24, 772, x + 24, 772, P["grey"], 4)
            circle(ctx, x + 58, 776, 12, P["water"], 0.7)
            frect(ctx, x - 30, 786, 60, 6, P["white"], 0.8)
            e = empty.get(i)
            if e:
                ke = back(prog(S.lt, S.bt(e.get("at", 0)), 0.5))
                if ke > 0:
                    lab = e.get("label", "EMPTY"); w = text_w(ctx, lab, 26) + 30
                    ctx.save(); ctx.translate(x, 680); ctx.scale(ke, ke); ctx.rotate(-0.06)
                    frect(ctx, -w / 2, -22, w, 44, P["brick"], r=6); text(ctx, lab, 0, 9, 26, P["white"], align="center"); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05, focus=(960, 700))
    cnt = S.p.get("count", 34)
    if cnt:
        ca = S.bt(S.p.get("count_at", S.p.get("fill_at", 0.1)))
        u = ss(prog(S.lt, ca, 2.0)); k = ss(prog(S.lt, ca - 0.2, 0.4))
        if k > 0:
            lab = S.p.get("count_label", "DELEGATIONS")
            w = max(260, text_w(ctx, lab, 28) + 60)
            frect(ctx, W - 80 - w, 260, w, 150, P["paper"], k, r=8); frect(ctx, W - 80 - w, 260, w, 12, P["teal"], k)
            text(ctx, str(int(round(cnt * u))), W - 80 - w / 2, 352, 82, P["ink"], family="Gelasio", align="center", a=k)
            text(ctx, lab, W - 80 - w / 2, 392, 28, P["grey2"], align="center", a=k)


def state_dinner_shot(ctx, S):
    """Evening dinner for two leaders: a round table with a white cloth and flickering candles, two generic leaders seated
    facing each other, a waiter. p['shake_at']: they reach across and shake hands; p['doc'] (default "TRADE TRUCE") scroll
    unrolls above the table at p['doc_at']; p['cal'] ["HEADER","BIG"] calendar pops at p['cal_at'] with a pulsing "?" if
    p['ask'] (default true). p['label'] small plaque (e.g. "DINNER  |  TUESDAY")."""
    sky(ctx, P["navy"], P["navy2"])
    sa = _at(S, "shake_at"); da = _at(S, "doc_at"); ka = _at(S, "cal_at")
    def bg():
        for k in range(6):
            x = 120 + k * 340
            frect(ctx, x, 120, 200, 380, P["navy"], r=100); frect(ctx, x + 12, 132, 176, 368, shade(P["navy2"], 1.2), r=90)
            for j in range(12):
                circle(ctx, x + 30 + (j * 37) % 150, 180 + (j * 53) % 280, 3, P["cream"], 0.4 + 0.4 * math.sin(S.t * 2 + j + k))
        frect(ctx, -300, 500, W + 600, 30, P["wood2"])
        for k in range(4): circle(ctx, 240 + k * 480, 70, 40, P["gold"], 0.25 + 0.05 * math.sin(S.t * 3 + k))
    layer(ctx, S, 0.35, bg)
    def m():
        frect(ctx, -300, 530, W + 600, 700, shade(P["brick2"], 0.7))
        shake = ss(prog(S.lt, sa, 0.8))
        sc = 1.15; by = 930; sh_y = by - 182 * sc
        for side in (-1, 1):
            x = 960 + side * 230
            frect(ctx, x - 60 + side * 30, 560, 120, 260, P["gold"], r=24)
            person(ctx, x, by, sc, suit=P["navy"] if side < 0 else P["ink"], t=S.t, seed=41 if side < 0 else 44,
                   tie=P["brick"] if side < 0 else P["teal2"], hair=HAIR[2] if side < 0 else HAIR[0], hairstyle=2 if side < 0 else 0,
                   facing=-side, ra=(0.3, 0.6) if shake <= 0 else (0.0, 0.0), la=(0.45, 0.8))
            if shake > 0:  # arm reaching to the clasp
                f = -side; sx, sy = x + 14 * sc * f, sh_y + 8 * sc
                hx_, hy_ = lerp(x + 60 * f, 960 + 8 * side, shake), lerp(sh_y + 110, 700 + 4 * math.sin(S.t * 8), shake)
                ex, ey = lerp(sx, hx_, 0.5), max(sy, hy_) + 30
                cc = P["navy"] if side < 0 else P["ink"]
                line(ctx, sx, sy, ex, ey, cc, 17 * sc); line(ctx, ex, ey, hx_, hy_, cc, 15 * sc)
                circle(ctx, hx_, hy_, 11 * sc, SKIN[0] if side < 0 else SKIN[1])
        if shake > 0.95: circle(ctx, 960, 700, 46, P["gold"], 0.15 + 0.08 * math.sin(S.t * 6))
        # waiter
        wx = lerp(-200, 330, ss(prog(S.lt, 0.3, 2.0)))
        person(ctx, wx, 1010, 1.0, suit=P["white"], t=S.t, seed=12, tie=P["ink"], walk=S.t * 6 if wx < 325 else None,
               ra=(2.6, 0.1), la=(0.2, 0.3))
        ctx.save(); ctx.translate(wx + 20, 770); ctx.scale(1, 0.3); circle(ctx, 0, 0, 60, P["grey"]); ctx.restore()
        # table (lower and smaller so the diners show)
        ctx.save(); ctx.translate(960, 830); ctx.scale(1, 0.28); circle(ctx, 0, 0, 300, P["white"]); ctx.restore()
        frect(ctx, 660, 830, 600, 200, P["white"]); frect(ctx, 660, 1010, 600, 24, shade(P["white"], 0.9))
        for dx in (-140, 140):
            ctx.save(); ctx.translate(960 + dx, 830); ctx.scale(1, 0.32); circle(ctx, 0, 0, 52, P["cream"]); circle(ctx, 0, 0, 32, P["white"]); ctx.restore()
        for dx in (-40, 40):
            frect(ctx, 960 + dx - 6, 776, 12, 54, P["cream"])
            fl = 1 + 0.15 * math.sin(S.t * 13 + dx)
            ctx.save(); ctx.translate(960 + dx, 768); ctx.scale(1, fl)
            circle(ctx, 0, 0, 20, P["gold"], 0.25); poly(ctx, [(-7, 4), (0, -20), (7, 4)], P["ochre"]); ctx.restore()
        lab = S.p.get("label")
        if lab:
            w = text_w(ctx, lab, 30) + 40
            frect(ctx, 960 - w / 2, 920, w, 50, P["gold"], r=6); text(ctx, lab, 960, 955, 30, P["ink"], align="center")
    layer(ctx, S, 1.0, m, push=0.06, focus=(960, 650))
    kd = ss(prog(S.lt, da, 0.9))
    if kd > 0:
        doc = S.p.get("doc", "TRADE TRUCE"); w = max(380, text_w(ctx, doc, 44, family="Gelasio") + 140)
        ww = w * kd
        frect(ctx, 960 - ww / 2, 250, ww, 120, P["paper"], r=6)
        for xx in (960 - ww / 2, 960 + ww / 2): frect(ctx, xx - 14, 236, 28, 148, P["wood"], r=12)
        if kd > 0.8: text(ctx, doc, 960, 326, 44, P["ink"], align="center", family="Gelasio", a=ss((kd - 0.8) * 5))
    kk = back(prog(S.lt, ka, 0.5))
    if kk > 0 and "cal" in S.p:
        ctx.save(); ctx.translate(1560, 300); ctx.scale(kk, kk); calendar(ctx, 0, 0, 0.9, S.p["cal"][0], S.p["cal"][1]); ctx.restore()
        if S.p.get("ask", True):
            pul = 1 + 0.08 * math.sin(S.t * 6)
            ctx.save(); ctx.translate(1700, 190); ctx.scale(kk * pul, kk * pul)
            circle(ctx, 0, 0, 44, P["white"]); text(ctx, "?", 0, 26, 70, P["brick"], align="center", family="Gelasio"); ctx.restore()


# =============================== SCHOOLS & PRECEDENT (Dec 15, 2026) ===============================
def _tablet_poster(ctx, x, y, w, h):
    """Generic framed wall poster: two blank stone tablets under the title TEN COMMANDMENTS. (x, y) = centre."""
    frect(ctx, x - w / 2 + 7, y - h / 2 + 10, w, h, P["shadow"], 0.22, r=4)
    frect(ctx, x - w / 2, y - h / 2, w, h, P["wood2"], r=4); frect(ctx, x - w / 2 + 9, y - h / 2 + 9, w - 18, h - 18, P["paper"])
    sz = w * 0.125
    while text_w(ctx, "COMMANDMENTS", sz * 0.82, "Gelasio") > w - 44: sz -= 1
    text(ctx, "THE TEN", x, y - h * 0.34, sz, P["ink"], family="Gelasio", align="center")
    text(ctx, "COMMANDMENTS", x, y - h * 0.25, sz * 0.82, P["ink"], family="Gelasio", align="center")
    tw, th = w * 0.36, h * 0.56
    for sx in (-1, 1):
        cx = x + sx * tw * 0.55; top = y - h * 0.17
        ctx.new_sub_path(); ctx.arc(cx, top + tw / 2, tw / 2, math.pi, 2 * math.pi)
        ctx.line_to(cx + tw / 2, top + th); ctx.line_to(cx - tw / 2, top + th); ctx.close_path(); col(ctx, P["stone2"]); ctx.fill()
        for k in range(5): line(ctx, cx - tw * 0.32, top + th * 0.3 + k * th * 0.14, cx + tw * (0.32 if k % 2 else 0.2), top + th * 0.3 + k * th * 0.14, P["grey2"], max(2, w * 0.012))


def classroom_shot(ctx, S):
    """Public-school classroom: window, chalkboard, teacher, pupils at desks. The poster slides onto the wall at p['poster_at'].
    p: size_at (dimension arrows, p['size'] ["16 IN","20 IN"]), donate_at (box labelled p['donate'] "DONATED" slides in),
    strike_at + strike (stamp lands and the poster drops off the wall), chalk (chalkboard text), calendar ["HEADER","BIG"] + calendar_at,
    zoom (1 = wide; e.g. 1.25 pushes toward the poster)."""
    frect(ctx, -300, -300, W + 600, H + 600, hx("dfe0c8"))
    PX, PY, PW, PH = 1520, 400, 272, 340
    pa = S.bt(S.p.get("poster_at", 0.3)); st = S.bt(S.p["strike_at"]) if "strike_at" in S.p else 1e9
    def m():
        z = S.p.get("zoom", 1.0); ctx.translate(PX, 480); ctx.scale(z, z); ctx.translate(-PX, -480)
        frect(ctx, -300, 760, W + 600, 30, P["wood"]); frect(ctx, -300, 790, W + 600, 600, hx("c9a77c"))
        for k in range(-3, 24): line(ctx, k * 110, 790, k * 110 - 120, H + 100, hx("b8946a"), 3)
        # window with drifting clouds
        frect(ctx, 90, 290, 330, 360, P["white"], r=6); ctx.save(); ctx.rectangle(108, 308, 294, 324); ctx.clip()
        frect(ctx, 100, 300, 320, 340, P["sky"]); cloud(ctx, 110 + (S.t * 16) % 420, 410, 0.7); frect(ctx, 100, 570, 320, 80, P["sage"]); ctx.restore()
        frect(ctx, 248, 308, 14, 324, P["white"]); frect(ctx, 108, 462, 294, 14, P["white"])
        # chalkboard
        frect(ctx, 520, 290, 700, 360, P["wood"], r=6); frect(ctx, 538, 308, 664, 324, hx("37564a"))
        ch = S.p.get("chalk", "GOOD MORNING"); n = int(len(ch) * clamp((S.lt - 0.2) / 1.2))
        text(ctx, ch[:n], 870 - text_w(ctx, ch, 52, "Gelasio") / 2, 420, 52, P["cream"], family="Gelasio")
        for k in range(2): line(ctx, 620, 490 + k * 50, 620 + 480 * ss(prog(S.lt, 1 + k * 0.5, 0.8)) + 0.1, 490 + k * 50, P["cream"], 4, a=0.55)
        # poster
        k = eo(prog(S.lt, pa, 0.9)); d = prog(S.lt, st + 0.7, 1.0)
        if k > 0 and d < 1:
            ctx.save(); ctx.translate(PX, PY + (1 - k) * -620 + d * d * 700); ctx.rotate((1 - k) * 0.15 + d * 0.5)
            col(ctx, P["ink"]); _tablet_poster(ctx, 0, 0, PW, PH); ctx.restore()
        if d > 0.3: ctx.set_dash([14, 12]); ctx.rectangle(PX - PW / 2, PY - PH / 2, PW, PH); ctx.set_line_width(4); col(ctx, P["grey"]); ctx.stroke(); ctx.set_dash([])
        if "size_at" in S.p:
            a = ss(prog(S.lt, S.bt(S.p["size_at"]), 0.7)); sz = S.p.get("size", ["16 IN", "20 IN"])
            if a > 0:
                yb = PY + PH / 2 + 34; xr = PX + PW / 2 + 34
                line(ctx, PX - PW / 2 * a, yb, PX + PW / 2 * a, yb, P["brick"], 6); line(ctx, xr, PY - PH / 2 * a, xr, PY + PH / 2 * a, P["brick"], 6)
                for q in (-1, 1):
                    line(ctx, PX + q * PW / 2 * a, yb - 13, PX + q * PW / 2 * a, yb + 13, P["brick"], 6); line(ctx, xr - 13, PY + q * PH / 2 * a, xr + 13, PY + q * PH / 2 * a, P["brick"], 6)
                text(ctx, sz[0], PX, yb + 52, 42, P["brick"], align="center", a=a); text(ctx, sz[1], xr + 22, PY + 14, 42, P["brick"], a=a)
        # teacher
        person(ctx, 1290, 850, 1.1, suit=P["teal"], t=S.t, seed=41, skirt=True, hairstyle=1, la=(0.2, 0.3), facing=-1, ra=(0.7 + 0.25 * math.sin(S.t * 2.2), 0.8))
        if "donate_at" in S.p:
            u = eo(prog(S.lt, S.bt(S.p["donate_at"]), 1.0))
            if u > 0:
                bx = lerp(2300, 1640, u)
                for q in range(4): frect(ctx, bx - 88 + q * 48, 690 - (q % 2) * 22, 32, 130, P["paper"], r=14); frect(ctx, bx - 88 + q * 48, 720 - (q % 2) * 22, 32, 9, P["brick"])
                frect(ctx, bx - 120, 770, 240, 130, P["ochre2"], r=6); frect(ctx, bx - 120, 770, 240, 18, shade(P["ochre2"], 0.85))
                text(ctx, S.p.get("donate", "DONATED"), bx, 852, 38, P["white"], align="center")
        # pupils seen at their desks, two rows
        for r, (y, s, xs) in enumerate(((985, 0.74, (250, 560, 870, 1180)), (1130, 0.9, (120, 480, 840, 1200, 1560)))):
            for i, x in enumerate(xs):
                sd = 70 + r * 5 + i
                person(ctx, x, y, s, suit=[P["brick"], P["navy2"], P["ochre"], P["sage2"], P["rose"]][(i + r * 2) % 5], t=S.t, seed=sd, hair=HAIR[(0, 1, 3, 4)[sd % 4]], legs=False, hairstyle=sd % 2,
                       head_tilt=0.9 * math.sin(S.t * 0.8 + sd), la=(0.5, 1.0), ra=((2.5, 0.2) if r == 0 and i == 2 and S.lt % 7 > 3.5 else (0.5, 1.0)))
                frect(ctx, x - 125 * s, y - 100 * s, 250 * s, 20 * s, P["wood"], r=5); frect(ctx, x - 108 * s, y - 80 * s, 216 * s, 190 * s, P["wood2"], r=5)
                frect(ctx, x + 30 * s, y - 112 * s, 60 * s, 12 * s, P["white"], r=3)
        ks = prog(S.lt, st, 0.25)
        if ks > 0: stamp_mark(ctx, PX - 20, PY + 40, 1.35 * (1.5 - 0.5 * eo(ks)), S.p.get("strike", "STRUCK DOWN"), a=ks)
    layer(ctx, S, 1.0, m, push=0.05, focus=(PX - 150, 480))
    if "calendar" in S.p:
        k = back(prog(S.lt, S.bt(S.p.get("calendar_at", 0)), 0.5))
        if k > 0:
            ctx.save(); ctx.translate(S.p.get("cal_x", 255), 330); ctx.scale(k, k); calendar(ctx, 0, 0, 1.35, *S.p["calendar"]); ctx.restore()


_ST = None
def _state_rings(name):
    global _ST
    if _ST is None:
        import json, os
        import art
        d = json.load(open(os.path.join(os.path.dirname(art.__file__), "assets", "states.geojson"))); _ST = {}
        for f in d["features"]:
            g = f["geometry"]; _ST[f["properties"].get("name")] = [r[0] for r in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"])]
    return _ST[name]


def states_map_shot(ctx, S):
    """Lower-48 map; named states light up on their beats with a flag-style label.
    p: states [{"name": "Texas", "label": "IN EFFECT", "color": "teal", "at": 0, "dx": 0, "dy": -200}] (dx/dy = label offset from the state),
    view [lon, lat, zoom] -> view_to [lon, lat, zoom] camera glide (default whole map)."""
    sky(ctx, P["paper"], P["cream"])
    v0 = S.p.get("view", [-96, 38.5, 1.0]); v1 = S.p.get("view_to", v0); u = ss(S.lt / max(1.0, S.sd * 0.7))
    lo, la, z = [lerp(a, b, u) for a, b in zip(v0, v1)]
    MW = 1500 * z; ox, oy = us_xy(lo, la, 0, 0, MW); cx, cy = W / 2 - ox, H / 2 + 40 - oy
    for k in range(-20, 60): line(ctx, k * 50, 0, k * 50 - 600, H, P["water"], 1.2, a=0.18)
    us_map(ctx, cx, cy, MW, land=P["hill"], border=P["paper"])
    lab = []
    for i, s in enumerate(S.p.get("states", [])):
        k = ss(prog(S.lt, S.bt(s.get("at", i)), 0.6))
        if k <= 0: continue
        big = max(_state_rings(s["name"]), key=len); c = C(s.get("color", "teal"), "teal")
        for ring in _state_rings(s["name"]):
            for j, (a, b) in enumerate(ring): (ctx.line_to if j else ctx.move_to)(*us_xy(a, b, cx, cy, MW))
            ctx.close_path()
        col(ctx, c, k * (0.88 + 0.12 * math.sin(S.t * 2.5 + i))); ctx.fill_preserve(); ctx.set_line_width(5); col(ctx, P["white"], k); ctx.stroke()
        xs = [q[0] for q in big]; ys = [q[1] for q in big]
        lab.append((s, c, us_xy((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, cx, cy, MW), back(prog(S.lt, S.bt(s.get("at", i)) + 0.3, 0.5))))
    for s, c, (x, y), k in lab:
        if k <= 0: continue
        lx, ly = x + s.get("dx", 0), y + s.get("dy", -170)
        line(ctx, x, y, lerp(x, lx, min(k, 1)), lerp(y, ly, min(k, 1)), P["ink"], 5); circle(ctx, x, y, 11, P["ink"])
        ctx.save(); ctx.translate(lx, ly); ctx.scale(k, k)
        nm = s.get("text", s["name"].upper()); sub = s.get("label", ""); w = max(text_w(ctx, nm, 42), text_w(ctx, sub, 32)) + 60; h = 124 if sub else 74
        frect(ctx, -w / 2 + 6, -h / 2 + 8, w, h, P["shadow"], 0.2, r=10); frect(ctx, -w / 2, -h / 2, w, h, P["white"], r=10); frect(ctx, -w / 2, -h / 2, 14, h, c, r=6)
        text(ctx, nm, 5, -h / 2 + 52, 42, P["ink"], align="center")
        if sub: text(ctx, sub, 5, -h / 2 + 98, 32, shade(c, 0.85), align="center")
        ctx.restore()


def legal_blocks_shot(ctx, S):
    """Precedent as stone blocks: a ruling (p['top'] ["1980 RULING","No classroom displays"]) rests on a legal test (p['base']).
    At pull_at a rope hauls the base away (tag p['pull'] "ABANDONED 2022") and the ruling teeters on two thin props.
    Robed judges on each side speak: left/left_at (block tilts), right/right_at (block steadies); left_head / right_head labels."""
    frect(ctx, -300, -300, W + 600, H + 600, P["cream"])
    T = lambda k, d=1e6: S.bt(S.p[k]) if k in S.p else d
    pl, la, ra = T("pull_at"), T("left_at"), T("right_at")
    def bg():
        for x in (-60, 330, 1470, 1860): frect(ctx, x, -300, 120, 1200, P["stone"]); frect(ctx, x - 20, 100, 160, 26, shade(P["stone"], 0.9))
    layer(ctx, S, 0.3, bg)
    def slab(w, h, c, a, b):
        frect(ctx, -w / 2 + 10, -h + 12, w, h, P["shadow"], 0.16, r=8); frect(ctx, -w / 2, -h, w, h, c, r=8); frect(ctx, -w / 2, -h, w, 16, shade(c, 1.25), r=8)
        s1 = 58
        while text_w(ctx, a, s1, "Gelasio") > w - 50: s1 -= 1
        text(ctx, a, 0, -h / 2 + 8, s1, P["ink"], family="Gelasio", align="center"); text(ctx, b, 0, -h / 2 + 58, 34, P["grey2"], align="center")
    def m():
        frect(ctx, -300, 900, W + 600, 500, P["wood"]); frect(ctx, -300, 900, W + 600, 16, shade(P["wood"], 1.2))
        u = ss(prog(S.lt, pl, 1.6)); cx = 960
        k0 = back(prog(S.lt, S.bt(S.p.get("base_at", 0)), 0.6)); k1 = prog(S.lt, S.bt(S.p.get("top_at", 0)), 0.6)
        if u > 0:
            for q in (-1, 1): frect(ctx, cx + q * 255 - 13, 900 - 220 * min(1, u * 3), 26, 220 * min(1, u * 3), P["wood2"])
        if k0 > 0 and u < 1:
            bx = cx + u * 1500
            if S.lt > pl - 0.6: line(ctx, bx + 290, 800, 2300, 780, P["ochre2"], 9)
            ctx.save(); ctx.translate(bx, 900); ctx.scale(k0, k0); slab(580, 220, P["stone2"], *S.p.get("base", ["1971 TEST", "The legal foundation"])); ctx.restore()
        if k1 > 0:
            tilt = 0.035 * math.sin(S.t * 3.2) * ss(prog(S.lt, pl + 0.6, 0.6))
            tilt = lerp(tilt, -0.13 + 0.01 * math.sin(S.t * 3), ss(prog(S.lt, la, 0.8))); tilt = lerp(tilt, 0.0, ss(prog(S.lt, ra, 0.8)))
            ctx.save(); ctx.translate(cx, 680 - 500 * (1 - eo(k1))); ctx.rotate(tilt); slab(620, 230, hx("ddd0ae"), *S.p.get("top", ["1980 RULING", "No classroom displays"])); ctx.restore()
        kt = back(prog(S.lt, pl + 1.0, 0.5))
        if kt > 0 and "pull" in S.p:
            stamp_mark(ctx, cx, 815, 1.0 * kt, S.p["pull"], c=P["brick"], rot=-0.04)
        for x, f, at, key, seed in ((250, 1, la, "left", 61), (1670, -1, ra, "right", 65)):
            e = ss(prog(S.lt, at - 0.8, 0.8))
            if e <= 0: continue
            px = lerp(x - f * 500, x, e); talk = S.lt > at and (f < 0 or S.lt < ra)
            person(ctx, px, 1010, 1.35, suit=P["ink"], t=S.t, seed=seed, facing=f, skirt=True, hairstyle=0 if f > 0 else 1, walk=S.t * 7 if e < 1 else None, la=(0.15, 0.2),
                   ra=((1.3 + 0.2 * math.sin(S.t * 5)) if talk else 0.2, 0.4))
            frect(ctx, px - 11, 758, 22, 34, P["white"])
    layer(ctx, S, 1.0, m, push=0.05)
    for x, at, key, tl in ((430, la, "left", -1), (1490, ra, "right", 1)):
        if key in S.p:
            y = 400; bubble(ctx, x, y, S.p[key], back(prog(S.lt, at, 0.5)), tail=tl, size=42)
            hd = S.p.get(key + "_head"); k = ss(prog(S.lt, at, 0.4))
            if hd and k > 0:
                w = text_w(ctx, hd, 32) + 44; frect(ctx, x - w / 2, y - 130, w, 52, P["teal"] if tl < 0 else P["brick"], k, r=26); text(ctx, hd, x, y - 93, 32, P["white"], align="center", a=k)


def court_order_shot(ctx, S):
    """A court's one-page order on a desk: case rows appear and get stamped p['stamp'] ("DENIED"); below, form lines fill in.
    p: title, rows [{"text": "TEXAS LAW", "at": 0}], stamp_at (first stamp; the rest follow), notes [{"label": "EXPLANATION", "text": "NONE GIVEN", "at": 1}], x."""
    frect(ctx, -300, -300, W + 600, H + 600, P["wood"])
    layer(ctx, S, 0.3, lambda: [line(ctx, -300, y, W + 300, y + 40, P["wood2"], 3) for y in range(-100, H + 100, 70)])
    rows = S.p.get("rows", []); notes = S.p.get("notes", []); sa = S.bt(S.p.get("stamp_at", 1))
    def m():
        e = eo(prog(S.lt, 0, 0.8)); X = S.p.get("x", 1200)
        ctx.save(); ctx.translate(X, 560 + (1 - e) * 900); ctx.rotate(-0.015)
        frect(ctx, -450 + 12, -450 + 16, 900, 900, P["shadow"], 0.22, r=8); frect(ctx, -450, -450, 900, 900, P["white"], r=8)
        line(ctx, -50, -400, 50, -400, P["ochre2"], 6); line(ctx, 0, -418, 0, -366, P["ochre2"], 6)
        for q in (-50, 50): ctx.new_path(); ctx.arc(q, -394, 17, 0, math.pi); col(ctx, P["ochre2"]); ctx.fill()
        text(ctx, S.p.get("title", "ORDER LIST"), 0, -300, 62, P["ink"], family="Gelasio", align="center"); line(ctx, -380, -268, 380, -268, P["ink"], 4)
        for i, r in enumerate(rows):
            y = -190 + i * 110; a = ss(prog(S.lt, S.bt(r.get("at", 0)) + 0.4 + i * 0.3, 0.5))
            frect(ctx, -390, y - 52, 780, 84, P["cream"], a, r=8); text(ctx, r["text"], -365, y + 4, 38, P["ink"], a=a)
            ks = prog(S.lt, sa + i * 0.45, 0.25)
            if ks > 0: stamp_mark(ctx, 270, y - 4, 0.95 * (1.6 - 0.6 * eo(ks)), S.p.get("stamp", "DENIED"), a=ks, rot=-0.07)
        y0 = -190 + len(rows) * 110 + 40
        for i, n in enumerate(notes):
            y = y0 + i * 96; a = ss(prog(S.lt, S.bt(n.get("at", 1)), 0.4)); tx = n["text"]; c_ = int(len(tx) * clamp((S.lt - S.bt(n.get("at", 1)) - 0.3) / 0.8))
            text(ctx, n["label"], -380, y, 34, P["grey2"], a=a); line(ctx, -80, y + 12, 380, y + 12, P["grey"], 3, a=a)
            text(ctx, tx[:c_], -60, y, 40, P["brick2"], family="Gelasio")
        ctx.restore()
        # gavel resting on the desk; it taps with each stamp
        hit = 0.0
        for i in range(len(rows)): d = S.lt - (sa + i * 0.45); hit = max(hit, 1 - abs(d) / 0.22 if abs(d) < 0.22 else 0)
        ctx.save(); ctx.translate(360, 860); frect(ctx, -110, 70, 220, 34, P["wood2"], r=12); frect(ctx, -110, 70, 220, 10, shade(P["wood2"], 1.3), r=6)
        ctx.translate(230, 60); ctx.rotate(0.35 * (1 - hit)); frect(ctx, -250, -16, 260, 24, P["ochre2"], r=10); frect(ctx, -290, -76, 100, 132, shade(P["wood2"], 0.8), r=12)
        for q in (-58, 26): frect(ctx, -290, q, 100, 12, P["gold"])
        ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05)


# =============================== HEALTH COVERAGE / SIGN-UPS ===============================
def _warn(ctx, x, y, r, c):
    poly(ctx, [(x, y - r), (x + r * 1.05, y + r * 0.8), (x - r * 1.05, y + r * 0.8)], c)
    frect(ctx, x - r * 0.08, y - r * 0.4, r * 0.16, r * 0.65, P["white"], r=r * 0.06); circle(ctx, x, y + r * 0.5, r * 0.1, P["white"])


def enroll_laptop_shot(ctx, S):
    """Sign-up website on a big laptop: three plan cards pop in while a shopper watches. At p['check_at'] an identity window
    p['window'] (default "VERIFY YOUR IDENTITY") opens; p['steps'] [{"text", "at"}] appear with spinners (p['tick']=true turns them to checks).
    At clock_at a fast clock pops up; offline_at greys the page with a warning and p['offline'] (default "TEMPORARILY OFFLINE");
    done_at shows a green check p['done'] (default "ENROLLED"). p['site'] page header, p['x'] laptop centre (default 1335)."""
    frect(ctx, -300, -300, W + 600, H + 600, hx("e3dcc4"))
    cx = S.p.get("x", 1335); ck, off, dn, cl = _at(S, "check_at"), _at(S, "offline_at"), _at(S, "done_at"), _at(S, "clock_at")
    def bg():
        frect(ctx, 90, 300, 300, 320, P["white"], r=6); frect(ctx, 106, 316, 268, 288, P["sky"])
        ctx.save(); ctx.rectangle(106, 316, 268, 288); ctx.clip(); cloud(ctx, 90 + (S.t * 14) % 380, 400, 0.6); frect(ctx, 100, 540, 280, 80, P["sage"]); ctx.restore()
        frect(ctx, 234, 316, 12, 288, P["white"])
    layer(ctx, S, 0.4, bg)
    def m():
        frect(ctx, -300, 890, W + 600, 500, P["wood"]); frect(ctx, -300, 890, W + 600, 16, shade(P["wood"], 1.2))
        person(ctx, cx - 700, 1080, 1.75, suit=P["teal"], t=S.t, seed=61, hairstyle=1, la=(0.3, 0.6), legs=False,
               ra=(1.0 + 0.12 * math.sin(S.t * 2), 0.5) if S.lt < min(ck, off) else (0.5, 1.9 + 0.1 * math.sin(S.t * 2.4)))
        frect(ctx, -300, 925, W + 600, 500, P["wood"])
        ctx.save(); ctx.translate(cx, 925); ctx.scale(0.9, 0.9); ctx.translate(-cx, -925)
        X, Y, SW, SH = cx - 500, 170, 1000, 660
        frect(ctx, X - 24 + 10, Y - 24 + 14, SW + 48, SH + 48, P["shadow"], 0.2, r=24); frect(ctx, X - 24, Y - 24, SW + 48, SH + 48, P["ink"], r=24)
        poly(ctx, [(X - 40, Y + SH + 24), (X + SW + 40, Y + SH + 24), (X + SW + 110, 925), (X - 110, 925)], P["grey"]); frect(ctx, X - 110, 922, SW + 220, 18, P["grey2"], r=8)
        for r in range(3): frect(ctx, X - 5 - r * 22, Y + SH + 36 + r * 12, SW + 10 + r * 44, 7, P["grey2"], r=3)
        ctx.save(); ctx.rectangle(X, Y, SW, SH); ctx.clip()
        frect(ctx, X, Y, SW, SH, P["white"]); frect(ctx, X, Y, SW, 84, P["teal"])
        text(ctx, S.p.get("site", "HEALTH PLAN MARKETPLACE"), X + 36, Y + 56, 40, P["white"])
        for i, (nm, c) in enumerate((("BRONZE", P["rose"]), ("SILVER", P["grey"]), ("GOLD", P["gold"]))):
            k = back(prog(S.lt, 0.3 + i * 0.3, 0.5)); x = X + 180 + i * 320; y = Y + 350
            if k <= 0: continue
            ctx.save(); ctx.translate(x, y); ctx.scale(k, k)
            frect(ctx, -140, -210, 280, 430, P["paper"], r=14); frect(ctx, -140, -210, 280, 76, c, r=14); text(ctx, nm, 0, -158, 38, P["ink"], align="center")
            frect(ctx, -16, -100, 32, 96, P["brick"], r=5); frect(ctx, -48, -68, 96, 32, P["brick"], r=5)
            for q in range(3): frect(ctx, -100, 36 + q * 34, 200 - q * 36, 12, P["stone2"], r=6)
            frect(ctx, -90, 148, 180, 48, P["teal2"], r=24); text(ctx, "CHOOSE", 0, 182, 28, P["white"], align="center"); ctx.restore()
        a = ss(prog(S.lt, ck, 0.4))
        if a > 0:
            frect(ctx, X, Y, SW, SH, P["ink"], 0.55 * a); ctx.save(); ctx.translate(cx, Y + SH / 2 + (1 - eo(prog(S.lt, ck, 0.6))) * 600)
            st = S.p.get("steps", []); frect(ctx, -380, -270, 760, 540, P["white"], r=16); frect(ctx, -380, -270, 760, 84, P["navy2"], r=16)
            text(ctx, S.p.get("window", "VERIFY YOUR IDENTITY"), 0, -214, 42, P["white"], align="center")
            for i, q in enumerate(st[:4]):
                kk = back(prog(S.lt, S.bt(q["at"]), 0.45))
                if kk <= 0: continue
                yy = -125 + i * 98; frect(ctx, -340, yy - 40, 680 * min(kk, 1), 78, P["cream"], r=10); text(ctx, q["text"], -230, yy + 14, 38, P["ink"], a=min(kk, 1))
                if S.p.get("tick") and S.lt > S.bt(q["at"]) + 1.2: circle(ctx, -288, yy, 26, P["teal"]); check_mark(ctx, -289, yy, 0.75, c=P["white"])
                else:
                    for d in range(8):
                        an = d * math.pi / 4; circle(ctx, -288 + 22 * math.cos(an), yy + 22 * math.sin(an), 5, P["brick"], 0.2 + 0.8 * (((d / 8) - S.t * 0.9) % 1))
            ctx.restore()
        o = ss(prog(S.lt, off, 0.5))
        if o > 0:
            frect(ctx, X, Y, SW, SH, hx("d8d2c6"), 0.94 * o)
            if (S.lt - off) < 1.0 and int(S.lt * 14) % 2:
                for q in range(6): frect(ctx, X, Y + (q * 137 + int(S.lt * 40) * 53) % SH, SW, 12, P["ink"], 0.25)
            _warn(ctx, cx, Y + 250, 110 * (1 + 0.04 * math.sin(S.t * 4)), P["brick"]); text(ctx, S.p.get("offline", "TEMPORARILY OFFLINE"), cx, Y + 460, 58, P["ink"], align="center", a=o)
            for d in range(3): circle(ctx, cx - 40 + d * 40, Y + 530, 10, P["grey2"], 0.3 + 0.7 * (int(S.t * 2) % 3 == d))
        g = back(prog(S.lt, dn, 0.5))
        if g > 0:
            frect(ctx, X, Y, SW, SH, P["white"], min(1, g)); ctx.save(); ctx.translate(cx, Y + 290); ctx.scale(g, g); circle(ctx, 0, 0, 130, P["teal"]); check_mark(ctx, -2, 0, 3.6, c=P["white"]); ctx.restore()
            text(ctx, S.p.get("done", "ENROLLED"), cx, Y + 540, 72, P["teal"], align="center", a=min(1, g))
        ctx.restore(); ctx.restore()
        kc = back(prog(S.lt, cl, 0.5))
        if kc > 0: clock(ctx, cx + 480, 250, 120 * kc, S.t, 4.5)
    layer(ctx, S, 1.0, m, push=0.04, focus=(cx, 520))


def deadline_shift_shot(ctx, S):
    """Deadlines moving on a wall: each row slides a marker from an old calendar page (struck out) to a new one.
    p['rows'] (1-2) [{"from": ["DEC","15"], "to": ["DEC","22"], "label": "COVERAGE FROM JAN 1", "at": 0}]; p['x'] centre (default 1290)."""
    frect(ctx, -300, -300, W + 600, H + 600, P["cream"])
    layer(ctx, S, 0.3, lambda: [frect(ctx, x, -300, 60, H + 600, P["paper"]) for x in range(-240, W + 300, 150)])
    rows = S.p.get("rows", []); cx = S.p.get("x", 1290); ys = [330] if len(rows) == 1 else [140, 560]; s = 1.5 if len(rows) == 1 else 1.2
    def m():
        for i, r in enumerate(rows[:2]):
            ka = back(prog(S.lt, 0.2 + i * 0.3, 0.5)); t0 = S.bt(r.get("at", i)); u = ss(prog(S.lt, t0, 1.3)); y = ys[i]
            if ka <= 0: continue
            xa, xb = cx - 330, cx + 330; mid = y + 100 * s
            ctx.save(); ctx.translate(xa, y); ctx.scale(ka, ka); calendar(ctx, 0, 0, s, *r["from"], c=P["grey2"]); ctx.restore()
            if u > 0:
                x1, x2 = xa + 135 * s, lerp(xa + 135 * s, xb - 150 * s, u)
                line(ctx, x1, mid, x2, mid, P["ochre2"], 16); poly(ctx, [(x2 + 36, mid), (x2 - 8, mid - 32), (x2 - 8, mid + 32)], P["ochre2"])
                v = ss(prog(S.lt, t0, 0.5)); line(ctx, xa - 95 * s, y + 195 * s, xa - 95 * s + 190 * s * v, y + 195 * s - 120 * s * v, P["brick"], 12)
            kb = back(prog(S.lt, t0 + 1.0, 0.55))
            if kb > 0:
                ctx.save(); ctx.translate(xb, y + 100 * s); ctx.scale(kb, kb); ctx.rotate(0.02 * math.sin(S.t * 2)); calendar(ctx, 0, -100 * s, s, *r["to"], c=P["teal"]); ctx.restore()
            tx = r.get("label", ""); w = text_w(ctx, tx, 38) + 60; a = min(1, ka)
            frect(ctx, cx - w / 2, y + 228 * s, w, 62, P["navy2"], a, r=31); text(ctx, tx, cx, y + 228 * s + 45, 38, P["white"], align="center", a=a)
    layer(ctx, S, 1.0, m, push=0.04)


def id_gate_shot(ctx, S):
    """Checkpoint for applications: a queue of people holding forms walks through an ID-check arch one by one. At slow_at the queue
    stops and a clock pops up. From flag_at flagged paper forms (no faces) fly off into a bin p['bin'] (default "CANCELED") while a
    counter p['count'] + p['count_label'] ticks up. p['sign'] arch label."""
    sky(ctx, P["sky"], P["sky2"]); layer(ctx, S, 0.2, lambda: drift_clouds(ctx, S, 230, 4, 12, 0.7))
    sl, fl = _at(S, "slow_at"), _at(S, "flag_at"); gx = 1080
    layer(ctx, S, 0.5, lambda: hills(ctx, 820, 30, P["hill"], 8))
    def m():
        ground(ctx, 880, P["stone2"]); frect(ctx, -300, 880, W + 600, 12, shade(P["stone2"], 0.85))
        review = fl < 1e8  # review mode: the queue waits at the arch so no person is shown as flagged
        wt = 0 if review else min(S.lt, sl); sp = 250; move = wt * 75; walking = S.lt < sl and not review
        frect(ctx, gx - 130, 470, 34, 410, P["navy"]); n = 12
        for i in range(n):
            x = gx - 700 + move - (i - 4) * sp + 30
            if -150 < x < (gx - 60 if review else W + 150):
                hb, hf = person(ctx, x, 885, 1.12, suit=[P["teal"], P["brick"], P["ochre2"], P["navy2"], P["sage2"]][i % 5], t=S.t, seed=70 + i, walk=S.lt * 5 + i if walking else None,
                                hairstyle=i % 2, skirt=i % 3 == 1, ra=(0.6, 1.1))
                paper_sheet(ctx, hf[0] - 10, hf[1] - 48, 46, 58, 0.06, 3)
        frect(ctx, gx + 96, 470, 34, 410, P["navy"]); frect(ctx, gx - 170, 380, 340, 100, P["navy2"], r=12)
        text(ctx, S.p.get("sign", "ID CHECK"), gx, 450, 54, P["white"], align="center")
        by = 500 + 170 * (1 + math.sin(S.t * 3)); frect(ctx, gx - 96, by, 192, 8, P["gold"], 0.8); frect(ctx, gx - 96, by - 30, 192, 30, P["gold"], 0.15)
        kc = back(prog(S.lt, sl, 0.5))
        if kc > 0: clock(ctx, gx, 250, 95 * kc, S.t, 4)
        if fl < 1e8:
            ka = back(prog(S.lt, fl - 0.5, 0.5)); bx = 1570
            for q in range(26):
                t0 = fl + q * 0.22; u = prog(S.lt, t0, 1.0)
                if 0 < u < 1:
                    x = lerp(gx, bx, u); y = lerp(640, 690, u) - 110 * math.sin(math.pi * u)
                    paper_sheet(ctx, x, y, 84, 108, 0.5 * math.sin(u * 5 + q), 0); text(ctx, "?", x, y + 22, 62, P["brick"], align="center")
            if ka > 0:
                ctx.save(); ctx.translate(bx, 880); ctx.scale(ka, ka); frect(ctx, -170, -200, 340, 200, P["brick2"], r=10); frect(ctx, -186, -216, 372, 34, P["brick"], r=8)
                text(ctx, S.p.get("bin", "CANCELED"), 0, -84, 50, P["white"], align="center")
                if "count" in S.p:
                    v = int(S.p["count"] * eo(prog(S.lt, fl, 3.5))); v = v // 1000 * 1000 if v < S.p["count"] else v
                    frect(ctx, -250, -640, 500, 200, P["white"], r=14); text(ctx, f"{v:,}", 0, -540, 100, P["brick2"], align="center", family="Gelasio"); text(ctx, S.p.get("count_label", "PEOPLE"), 0, -476, 36, P["grey2"], align="center")
                ctx.restore()
    layer(ctx, S, 1.0, m, push=0.04)


def headcount_shot(ctx, S):
    """Enrollment drop as people: p['n'] small figures on a paper board (default 25, one per million); from drop_at the last p['lost']
    turn into dashed outlines while the counter runs p['a'] -> p['b'] (p['unit'] "MILLION PEOPLE"). p['heading'], p['note'] (scale line)."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"])
    layer(ctx, S, 0.3, lambda: [line(ctx, -300, y, W + 300, y, P["cream"], 18) for y in range(0, H, 60)])
    n, lost = S.p.get("n", 25), S.p.get("lost", 5); d0 = _at(S, "drop_at"); bx, by, bw, bh = 800, 110, 1040, 870
    def m():
        frect(ctx, bx + 12, by + 14, bw, bh, P["shadow"], 0.2, r=10); frect(ctx, bx, by, bw, bh, P["white"], r=10); frect(ctx, bx, by, bw, 92, P["navy2"], r=10); frect(ctx, bx, by + 72, bw, 20, P["navy2"])
        text(ctx, S.p.get("heading", "ENROLLMENT"), bx + bw / 2, by + 62, 42, P["white"], align="center", family="Gelasio")
        for i in range(n):
            k = back(prog(S.lt, 0.2 + i * 0.05, 0.4)); r_, c_ = divmod(i, 9); x = bx + 120 + c_ * 100; y = by + 290 + r_ * 175
            if k <= 0: continue
            g = prog(S.lt, d0 + (i - (n - lost)) * 0.45, 0.7) if i >= n - lost else 0
            if g < 1:
                ctx.save(); ctx.push_group(); person(ctx, x, y + (1 - min(k, 1)) * 20, 0.66, suit=[P["teal"], P["brick"], P["ochre2"], P["navy2"], P["sage2"]][i % 5], t=S.t, seed=i, hairstyle=i % 2, skirt=i % 3 == 1)
                ctx.pop_group_to_source(); ctx.paint_with_alpha(min(1, k) * (1 - g)); ctx.restore()
            if g > 0:
                ctx.save(); ctx.set_dash([9, 8]); ctx.set_line_width(4); circle_y = y - 145; ctx.new_sub_path(); ctx.arc(x, circle_y, 18, 0, 2 * math.pi); col(ctx, P["grey"], g); ctx.stroke(); rrect(ctx, x - 24, circle_y + 24, 48, 118, 16); ctx.stroke(); ctx.restore()
        u = ss(prog(S.lt, d0, lost * 0.45 + 0.7)); v = lerp(S.p.get("a", 25.2), S.p.get("b", 20.0), u)
        text(ctx, f"{v:.1f}" if 0 < u < 1 or not S.p.get("about") or u == 0 else S.p["about"], bx + 340, by + bh - 70, 120, P["brick2"] if u > 0 else P["teal"], align="center", family="Gelasio")
        text(ctx, S.p.get("unit", "MILLION PEOPLE"), bx + 530, by + bh - 110, 38, P["ink"]); text(ctx, S.p.get("note", "Each figure = 1 million"), bx + 530, by + bh - 66, 28, P["grey2"], bold=False)
    layer(ctx, S, 1.0, m, push=0.04, focus=(1320, 540))


def premium_bars_shot(ctx, S):
    """Price bars built to scale from coins: p['bars'] [{"label": "2025", "v": 1.0, "tag": "", "at": 0}, ...] (v relative to the first bar) rise
    with a tag (e.g. "+26%"). At credit_at a discount ticket p['credit'] tears in two and falls away. p['heading']."""
    frect(ctx, -300, -300, W + 600, H + 600, hx("dfe3d2")); layer(ctx, S, 0.3, lambda: [circle(ctx, x, 300, 260, hx("e6e9db")) for x in (200, 900, 1600)])
    bars = S.p.get("bars", []); cr = _at(S, "credit_at"); x0 = S.p.get("x", 1330)
    def m():
        frect(ctx, -300, 900, W + 600, 500, P["wood"]); frect(ctx, -300, 900, W + 600, 14, shade(P["wood"], 1.2))
        w = text_w(ctx, S.p.get("heading", "AVERAGE PREMIUM"), 40) + 70; frect(ctx, x0 - w / 2, 80, w, 70, P["navy2"], r=12); text(ctx, S.p.get("heading", "AVERAGE PREMIUM"), x0, 129, 40, P["white"], align="center")
        for i, b in enumerate(bars):
            t0 = S.bt(b.get("at", i)); u = eo(prog(S.lt, t0, 1.2)); x = x0 + (i - (len(bars) - 1) / 2) * 290; h = 400 * b["v"] * u
            if u <= 0: continue
            frect(ctx, x - 92, 900 - h, 184, h, [P["teal"], P["ochre2"], P["brick"]][i % 3], r=8)
            ctx.save(); ctx.rectangle(x - 92, 900 - h, 184, h); ctx.clip()
            for q in range(14): coin(ctx, x, 860 - q * 66, 24, a=0.55)
            ctx.restore(); text(ctx, b["label"], x, 962, 50, P["white"], align="center", a=min(1, u * 2))
            k = back(prog(S.lt, t0 + 0.8, 0.45))
            if b.get("tag") and k > 0: ctx.save(); ctx.translate(x, 900 - h - 52); ctx.scale(k, k); frect(ctx, -84, -38, 168, 74, P["white"], r=12); text(ctx, b["tag"], 0, 18, 52, P["brick2"], align="center"); ctx.restore()
        if cr < 1e8:
            a = back(prog(S.lt, S.bt(S.p.get("ticket_at", 0)) + 0.2, 0.5)); g = prog(S.lt, cr, 1.6); g2 = g * g
            for q in (-1, 1):
                if a <= 0 or g >= 1: continue
                ctx.save(); ctx.translate(430 + q * g * 120, 560 + g2 * 700); ctx.rotate(-0.05 + q * g * 0.7); ctx.scale(a, a)
                zz = [(0, -110)] + [(10 * (1 if j % 2 else -1), -110 + j * 27.5) for j in range(1, 8)] + [(0, 110)]
                ctx.move_to(*zz[0]); [ctx.line_to(*z) for z in zz[1:]]; ctx.line_to(q * 290, 110); ctx.line_to(q * 290, -110); ctx.close_path(); ctx.clip()
                frect(ctx, -280, -105, 560, 210, P["gold"], r=16); ctx.set_dash([12, 10]); rrect(ctx, -262, -88, 524, 176, 10); ctx.set_line_width(4); col(ctx, P["ochre2"]); ctx.stroke(); ctx.set_dash([])
                text(ctx, S.p.get("credit", "EXTRA SUBSIDY"), 0, 4, 54, P["ink"], align="center"); text(ctx, S.p.get("credit_sub", "ENDED DEC. 2025"), 0, 56, 32, P["ink"], align="center"); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.04)


def balance_pans_shot(ctx, S):
    """Trade-off on a balance scale: p['left'] / p['right'] ["BIG", "small"] drop onto the pans at left_at / right_at; the scale ends level (no side
    is shown as heavier). p['heading'] plate on top."""
    frect(ctx, -300, -300, W + 600, H + 600, P["paper"]); layer(ctx, S, 0.3, lambda: (circle(ctx, W / 2, 560, 440, P["cream"]), circle(ctx, W / 2, 560, 310, shade(P["cream"], 1.03))))
    la, ra = S.bt(S.p.get("left_at", 0)), S.bt(S.p.get("right_at", 1))
    def m():
        a, b = ss(prog(S.lt, la + 0.5, 0.7)), ss(prog(S.lt, ra + 0.5, 0.9)); tilt = -0.14 * (a - b) + 0.012 * math.sin(S.t * 1.4)
        pans = balance(ctx, W / 2, 990, 1.55, tilt, S.t)
        for (px, py), k0, (big, small), c in zip(pans, (la, ra), (S.p["left"], S.p["right"]), (P["brick"], P["teal"])):
            k = prog(S.lt, k0, 0.6)
            if k <= 0: continue
            ctx.save(); ctx.translate(px, py - (1 - k * k) * 700); frect(ctx, -265, -178, 540, 170, P["shadow"], 0.15, r=14); frect(ctx, -270, -184, 540, 170, c, r=14)
            text(ctx, big, 0, -98, 62, P["white"], align="center"); text(ctx, small, 0, -44, 38, P["white"], align="center", bold=False); ctx.restore()
        h = S.p.get("heading", "")
        if h: w = text_w(ctx, h, 42) + 70; hx_ = S.p.get("heading_x", 1400); frect(ctx, hx_ - w / 2, 130, w, 74, P["navy2"], r=12); text(ctx, h, hx_, 182, 42, P["white"], align="center")
    layer(ctx, S, 1.0, m, push=0.03)


# =============================== VETO / OVERRIDE / RECORDS (Dec 17, 2026) ===============================
def veto_stamp_shot(ctx, S):
    """Night office desk: a bill lies on the desk while a wall clock runs from p['from_min'] to p['to_min'] minutes before midnight; at
    p['stamp_at'] a big hand stamp slams down and leaves p['stamp'] ("VETOED"). p: title, sub, calendar ["HEADER","BIG"], x (bill centre)."""
    frect(ctx, -300, -300, W + 600, H + 600, P["navy"])
    sa = _at(S, "stamp_at", 1); X = S.p.get("x", 1230)
    def bg():
        frect(ctx, 80, 120, 420, 560, P["wood2"], r=6); frect(ctx, 98, 138, 384, 524, hx("16213a"))
        for q in range(16): circle(ctx, 120 + (q * 97) % 350, 160 + (q * 61) % 300, 2.4, P["white"], 0.5 + 0.4 * math.sin(S.t * 2 + q))
        circle(ctx, 390, 230, 34, P["stone"]); line(ctx, 290, 138, 290, 662, P["wood2"], 12); line(ctx, 98, 400, 482, 400, P["wood2"], 12)
        for x in (0, 500): frect(ctx, x, 80, 80, 640, P["brick2"])
    layer(ctx, S, 0.3, bg)
    def m():
        m0, m1 = S.p.get("from_min", 60), S.p.get("to_min", 20); left = lerp(m0, m1, ss(prog(S.lt, 0.4, max(1.5, min(sa, S.sd) - 0.6))))
        cx, cy, r = 710, 300, 130; circle(ctx, cx + 8, cy + 10, r, P["shadow"], 0.3); circle(ctx, cx, cy, r, P["ochre2"]); circle(ctx, cx, cy, r * 0.88, P["white"])
        for q in range(12):
            a = q * math.pi / 6; line(ctx, cx + math.sin(a) * r * 0.7, cy - math.cos(a) * r * 0.7, cx + math.sin(a) * r * 0.79, cy - math.cos(a) * r * 0.79, P["ink"], 8 if q % 3 == 0 else 4)
        ma = -left / 60 * 2 * math.pi; ha = -left / 720 * 2 * math.pi
        line(ctx, cx, cy, cx + math.sin(ha) * r * 0.42, cy - math.cos(ha) * r * 0.42, P["ink"], 11); line(ctx, cx, cy, cx + math.sin(ma) * r * 0.66, cy - math.cos(ma) * r * 0.66, P["brick"], 7); circle(ctx, cx, cy, 10, P["ink"])
        frect(ctx, -300, 760, W + 600, 700, P["wood"]); frect(ctx, -300, 760, W + 600, 16, shade(P["wood"], 1.25))
        for q in range(5): line(ctx, -300, 830 + q * 62, W + 300, 840 + q * 62, P["wood2"], 3)
        line(ctx, 330, 900, 330, 690, P["ochre2"], 14); frect(ctx, 250, 890, 160, 22, P["ochre2"], r=10)  # desk lamp
        poly(ctx, [(240, 700), (420, 700), (385, 610), (275, 610)], P["teal"]); poly(ctx, [(250, 702), (410, 702), (640, 900), (60, 900)], P["gold"], 0.13)
        u = S.lt - sa; hit = 0 <= u < 0.35; sh = math.sin(u * 60) * 6 * (1 - u / 0.35) if hit else 0
        ctx.save(); ctx.translate(X, 560 + sh); ctx.rotate(-0.02)
        frect(ctx, -350 + 12, -440 + 16, 700, 880, P["shadow"], 0.3, r=6); frect(ctx, -350, -440, 700, 880, P["paper"], r=6)
        for j, ln in enumerate(wrap(ctx, S.p.get("title", "THE BILL"), 56, 600, family="Gelasio")): text(ctx, ln, 0, -345 + j * 62, 56, P["ink"], align="center", family="Gelasio")
        line(ctx, -280, -190, 280, -190, P["ink"], 4)
        for q in range(11): frect(ctx, -280, -150 + q * 46, 560 if q % 4 != 3 else 330, 12, P["grey"], 0.6, r=4)
        if S.p.get("sub"): text(ctx, S.p["sub"], 0, 400, 30, P["grey2"], align="center")
        if u >= 0:
            ctx.save(); ctx.translate(0, 60); ctx.rotate(-0.16); w = text_w(ctx, S.p.get("stamp", "VETOED"), 130) + 70
            frect(ctx, -w / 2, -100, w, 180, P["paper"], 0.75, r=14); rrect(ctx, -w / 2, -100, w, 180, 14); ctx.set_line_width(13); col(ctx, P["brick"]); ctx.stroke()
            text(ctx, S.p.get("stamp", "VETOED"), 0, 36, 130, P["brick"], align="center"); ctx.restore()
        ctx.restore()
        # the hand stamp comes down, then lifts away to the right
        if -0.9 < u < 1.4:
            if u < 0: f = (-u / 0.9) ** 0.5; sx, sy = X + 260 * f, 600 - 760 * f
            else: f = ss(prog(u, 0.25, 1.1)); sx, sy = X + 620 * f, 600 - 900 * f
            ctx.save(); ctx.translate(sx, sy); ctx.rotate(-0.16)
            frect(ctx, -330, -60, 660, 90, P["wood2"], r=14); frect(ctx, -330, 18, 660, 26, P["brick2"], r=6); frect(ctx, -46, -230, 92, 180, P["wood"], r=20); circle(ctx, 0, -250, 74, P["wood"]); circle(ctx, -20, -272, 18, shade(P["wood"], 1.3)); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05)
    if "calendar" in S.p:
        k = back(prog(S.lt, S.bt(S.p.get("calendar_at", 0)) + 0.3, 0.5))
        if k > 0: ctx.save(); ctx.translate(1760, 130); ctx.scale(k, k); calendar(ctx, 0, 0, 0.95, *S.p["calendar"]); ctx.restore()


def override_path_shot(ctx, S):
    """Road of a vetoed bill: HOUSE and SENATE stations, each with a ring gauge marking the two-thirds share needed, then a BECOMES LAW scroll.
    Stations pop at house_at / senate_at / law_at. The bill rolls to the first station at roll_at and waits under a pulsing "?" (no outcome shown)."""
    sky(ctx, P["sky"], P["sky2"]); layer(ctx, S, 0.2, lambda: drift_clouds(ctx, S, 130, 4, 31)); layer(ctx, S, 0.5, lambda: hills(ctx, 760, 50, P["hill"], 33, 0.8))
    xs = (620, 1130, 1640); ats = [S.bt(S.p.get(k_, d)) for k_, d in (("house_at", 0.4), ("senate_at", 0.8), ("law_at", 1.2))]
    def m():
        ground(ctx, 830, P["sage"]); frect(ctx, -300, 880, W + 600, 110, shade(P["wood"], 1.25)); frect(ctx, -300, 990, W + 600, 300, P["sage2"])
        for q in range(26): frect(ctx, -60 + q * 90, 930, 46, 8, P["paper"], 0.8)
        for i, (x, lab) in enumerate(zip(xs, ("HOUSE", "SENATE", "BECOMES LAW"))):
            k = back(prog(S.lt, ats[i], 0.6))
            if k <= 0: continue
            ctx.save(); ctx.translate(x, 880); ctx.scale(k, k)
            if i < 2:
                columns_facade(ctx, 0, 0, 330, 150, 0.6, 6, door=False)
                f = ss(prog(S.lt, ats[i] + 0.5, 1.4)); cy = -390
                circle(ctx, 0, cy, 118, P["white"]); ctx.set_line_width(26); ctx.new_path(); ctx.arc(0, cy, 96, 0, 2 * math.pi); col(ctx, P["stone2"]); ctx.stroke()
                ctx.new_path(); ctx.arc(0, cy, 96, -math.pi / 2, -math.pi / 2 + 2 * math.pi * f * 2 / 3 + 0.001); col(ctx, P["teal"]); ctx.stroke()
                text(ctx, "2/3", 0, cy + 24, 66, P["ink"], align="center", family="Gelasio")
            else:
                frect(ctx, -115, -420, 230, 300, P["paper"], r=8); frect(ctx, -130, -436, 260, 30, P["ochre2"], r=15); frect(ctx, -130, -134, 260, 30, P["ochre2"], r=15)
                text(ctx, "LAW", 0, -320, 66, P["ink"], align="center", family="Gelasio")
                for q in range(4): frect(ctx, -80, -280 + q * 32, 160 if q < 3 else 90, 9, P["grey"], 0.7)
                line(ctx, 0, -108, 0, 0, P["wood2"], 16)
            w = text_w(ctx, lab, 36) + 44; frect(ctx, -w / 2, -54, w, 58, P["navy2"], r=8); text(ctx, lab, 0, -12, 36, P["white"], align="center"); ctx.restore()
        for i in range(2):
            f = ss(prog(S.lt, ats[i + 1] - 0.2, 0.7))
            if f > 0: arrow_curve(ctx, (xs[i] + 135, 470), (xs[i + 1] - 135, 470), f, P["brick"], w=9, bend=0.12)
        ra = S.bt(S.p.get("roll_at", 0)) + 0.2; f = ss(prog(S.lt, ra, 2.4)); bx = lerp(-150, 330, f); by = 900
        ctx.save(); ctx.translate(bx, by - 150 + math.sin(S.t * 9) * 3 * (1 - f)); frect(ctx, -84, -110, 180, 220, P["shadow"], 0.18, r=6); frect(ctx, -90, -116, 180, 220, P["paper"], r=6); text(ctx, "BILL", 0, -64, 44, P["ink"], align="center", family="Gelasio")
        for q in range(4): frect(ctx, -62, -34 + q * 30, 124, 8, P["grey"], 0.7)
        stamp_mark(ctx, 0, 24, 0.82, "VETOED"); ctx.restore()
        frect(ctx, bx - 120, by - 46, 240, 24, P["wood2"], r=6)
        for q in (-70, 70):
            circle(ctx, bx + q, by + 4, 32, P["ink"]); circle(ctx, bx + q, by + 4, 20, P["ochre2"]); a = bx / 32
            line(ctx, bx + q - math.cos(a) * 18, by + 4 - math.sin(a) * 18, bx + q + math.cos(a) * 18, by + 4 + math.sin(a) * 18, P["ink"], 5)
        if f >= 1:
            k = 1 + 0.08 * math.sin(S.t * 4); circle(ctx, bx, by - 330, 46 * k, P["gold"]); text(ctx, "?", bx, by - 308, 64 * k, P["ink"], align="center", family="Gelasio")
    layer(ctx, S, 1.0, m, push=0.03)


def file_vault_shot(ctx, S):
    """Records room: shelves of boxes; pages stream from a box onto a RELEASED stack as a counter climbs to p['count'] (p['count_label']) from
    p['count_at'] (counter box at count_x / count_y); at p['redact_at'] a page held up front gets black redaction bars one by one; at p['sealed_at'] some boxes get tags p['tag']."""
    frect(ctx, -300, -300, W + 600, H + 600, hx("c9c3b0")); ca = _at(S, "count_at", 0); ra = _at(S, "redact_at"); sa = _at(S, "sealed_at")
    def shelves():
        for r_ in range(3):
            y = 300 + r_ * 235; frect(ctx, -200, y, W + 400, 20, P["wood2"])
            for c_ in range(13):
                x = -120 + c_ * 165; cc = [P["wood"], P["ochre2"], shade(P["wood"], 1.2)][(r_ + c_) % 3]
                frect(ctx, x, y - 130, 145, 130, cc, r=4); frect(ctx, x, y - 130, 145, 26, shade(cc, 0.85), r=4); frect(ctx, x + 42, y - 84, 62, 36, P["paper"], r=3)
                if sa < 1e8 and (r_ * 5 + c_ * 3) % 4 == 0:
                    k = back(prog(S.lt, sa + ((c_ * 7 + r_) % 9) * 0.12, 0.4))
                    if k > 0: ctx.save(); ctx.translate(x + 73, y - 66); ctx.scale(k, k); padlock(ctx, 0, 0, 0.62); ctx.restore()
    layer(ctx, S, 0.5, shelves)
    def m():
        frect(ctx, -300, 880, W + 600, 500, P["wood"]); frect(ctx, -300, 880, W + 600, 16, shade(P["wood"], 1.25))
        u = ss(prog(S.lt, ca, 2.6)); h = 24 + 250 * u
        for q in range(int(h / 11)): paper_sheet(ctx, 1040 + math.sin(q * 2.3) * 9, 872 - q * 11, 270, 18, 0.02 * math.sin(q), 0)
        for q in range(9):  # pages in flight from a shelf box to the stack
            f = prog(S.lt, ca + q * 0.28, 0.9)
            if 0 < f < 1: paper_sheet(ctx, lerp(1800, 1040, f), lerp(420, 850 - h, f) - math.sin(f * math.pi) * 170, 120, 150, f * 5, 4)
        k = back(prog(S.lt, ca, 0.5))
        if k > 0:
            lab = S.p.get("count_label", "PAGES RELEASED"); v = S.p.get("count", 3500000) * u; tx = S.p.get("count_text") if u >= 1 and S.p.get("count_text") else f"{int(v / 10000) * 10000:,}"
            ctx.save(); ctx.translate(S.p.get("count_x", 1040), S.p.get("count_y", 985)); ctx.scale(k, k); frect(ctx, -300, -72, 600, 130, P["navy2"], r=12); text(ctx, tx, 0, 2, 70, P["gold"], align="center", family="Gelasio"); text(ctx, lab, 0, 42, 30, P["white"], align="center"); ctx.restore()
        if ra < 1e8:
            e = eo(prog(S.lt, ra, 0.7))
            if e > 0:
                ctx.save(); ctx.translate(1520, 520 + (1 - e) * 900); ctx.rotate(0.03); frect(ctx, -250, -350, 520, 720, P["shadow"], 0.25, r=6); frect(ctx, -260, -360, 520, 720, P["white"], r=6)
                text(ctx, "RECORD", 0, -285, 48, P["ink"], align="center", family="Gelasio")
                for q in range(11):
                    y = -235 + q * 50; frect(ctx, -205, y, 410 if q % 4 != 3 else 250, 12, P["grey"], 0.7, r=4)
                    if q in (1, 2, 4, 6, 7, 9): g = ss(prog(S.lt, ra + 0.7 + q * 0.16, 0.35)); frect(ctx, -205 + (q * 47) % 120, y - 12, (290 - (q * 31) % 90) * g, 36, P["ink"])
                ctx.restore()
    layer(ctx, S, 1.0, m, push=0.04)


def right_to_sue_shot(ctx, S):
    """Who could go to court: labelled generic figures walk up and stop in front of a courthouse, each with a folder.
    p['who'] [{"label": "SURVIVORS", "at": 1}, ...] (max 3)."""
    sky(ctx, P["sky"], P["sky2"]); layer(ctx, S, 0.2, lambda: drift_clouds(ctx, S, 130, 4, 12))
    who = S.p.get("who", [])
    def m():
        ground(ctx, 830, P["sage"]); columns_facade(ctx, 1250, 830, 980, 340, 1.0, 8); frect(ctx, -300, 830, W + 600, 40, P["stone2"]); frect(ctx, -300, 870, W + 600, 500, P["stone"])
        for i, w_ in enumerate(who[:3]):
            t0 = S.bt(w_.get("at", i)); x1 = 830 + i * 420; f = ss(prog(S.lt, t0, 1.5)); x = lerp(-150 if i < 2 else W + 150, x1, f)
            if S.lt < t0: continue
            face = 1 if i < 2 else -1; moving = f < 1
            _, hd = person(ctx, x, 985, 1.25, suit=[P["teal"], P["navy2"], P["brick2"]][i], t=S.t, seed=[21, 33, 46][i], facing=face, walk=S.t * 8 if moving else None, ra=(0.55, 0.9), hairstyle=[1, 0, 0][i], skirt=(i == 0), tie=None if i == 0 else P["white"])
            ctx.save(); ctx.translate(hd[0], hd[1]); ctx.rotate(-0.1 * face); frect(ctx, -34, -48, 68, 84, P["gold"], r=5); frect(ctx, -34, -58, 32, 14, P["gold"], r=4); ctx.restore()
            k = back(prog(S.lt, t0 + 1.2, 0.45))
            if k > 0:
                ls = w_["label"].split("\n"); ww = max(text_w(ctx, l_, 34) for l_ in ls) + 50; hh = 26 + 40 * len(ls)
                ctx.save(); ctx.translate(x1, 645 - hh / 2); ctx.scale(k, k); frect(ctx, -ww / 2 + 5, -hh / 2 + 7, ww, hh, P["shadow"], 0.2, r=10); frect(ctx, -ww / 2, -hh / 2, ww, hh, P["white"], r=10)
                for j, l_ in enumerate(ls): text(ctx, l_, 0, -hh / 2 + 45 + j * 40, 34, P["ink"], align="center")
                ctx.restore()
    layer(ctx, S, 1.0, m, push=0.04)


def records_counter_shot(ctx, S):
    """Public records counter: a clerk between shelves; recipients p['who'] [{"label", "folder", "at"}] (max 2) walk in and a folder slides to each."""
    frect(ctx, -300, -300, W + 600, H + 600, P["cream"])
    def bg():
        for r_ in range(3):
            y = 290 + r_ * 180; frect(ctx, 760, y, 1300, 16, P["wood2"])
            for c_ in range(24):
                hh = 96 + (c_ * 37 + r_ * 13) % 34; frect(ctx, 775 + c_ * 52, y - hh, 44, hh, [P["teal"], P["ochre2"], P["brick2"], P["navy2"], P["sage2"]][(c_ * 3 + r_) % 5], r=3); frect(ctx, 783 + c_ * 52, y - hh + 20, 28, 12, P["paper"], 0.8)
    layer(ctx, S, 0.4, bg)
    def m():
        who = S.p.get("who", [])[:2]; live = [S.bt(w_.get("at", 0)) + 1.3 for w_ in who]; reach = max([math.sin(prog(S.lt, a, 1.2) * math.pi) for a in live] + [0])
        person(ctx, 1200, 900, 1.35, suit=P["grey2"], t=S.t, seed=8, la=(0.3, 0.8), ra=(0.3 + 0.8 * reach, 0.8), tie=P["teal"])
        frect(ctx, 560, 800, 1500, 34, P["wood"], r=6); frect(ctx, 590, 834, 1440, 400, P["wood2"])
        for q in range(6): frect(ctx, 630 + q * 235, 870, 205, 260, shade(P["wood2"], 1.13), r=8)
        for i, w_ in enumerate(who):
            t0 = S.bt(w_.get("at", i)); x1 = 760 + i * 880; f = ss(prog(S.lt, t0, 1.4)); x = lerp(-160 if i == 0 else W + 160, x1, f); face = 1 if i == 0 else -1
            if S.lt < t0: continue
            g = ss(prog(S.lt, t0 + 1.4, 0.8)); fx = lerp(1200, x1 + face * 215, g); ls = w_["folder"]
            if g > 0:
                ww = text_w(ctx, ls, 32) + 44; frect(ctx, fx - ww / 2, 690, ww, 108, P["gold"], r=6); frect(ctx, fx - ww / 2, 676, 70, 20, P["gold"], r=5); text(ctx, ls, fx, 756, 32, P["ink"], align="center")
            person(ctx, x, 1030, 1.4, suit=[P["teal"], P["navy"]][i], t=S.t, seed=[21, 33][i], facing=face, walk=S.t * 8 if f < 1 else None, ra=(0.3 + 0.7 * g, 0.5), hairstyle=[1, 0][i], skirt=(i == 0), tie=None if i == 0 else P["brick"])
            k = back(prog(S.lt, t0 + 1.1, 0.45))
            if k > 0:
                ww = text_w(ctx, w_["label"], 36) + 50; ctx.save(); ctx.translate(x1, 610); ctx.scale(k, k); frect(ctx, -ww / 2, -34, ww, 62, P["navy2"], r=10); text(ctx, w_["label"], 0, 10, 36, P["white"], align="center"); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.04)


def _gavel(ctx, x, y, s, rot=0.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    line(ctx, 0, 0, 150 * s, 0, P["wood"], 18 * s); frect(ctx, -40 * s, -48 * s, 80 * s, 96 * s, P["wood2"], r=12 * s)
    frect(ctx, -46 * s, -52 * s, 92 * s, 16 * s, P["ochre2"], r=6 * s); frect(ctx, -46 * s, 36 * s, 92 * s, 16 * s, P["ochre2"], r=6 * s); ctx.restore()


def comply_or_court_shot(ctx, S):
    """A new law on a desk is reviewed part by part: a NOW LAW ribbon stamps on at law_at, a magnifier sweeps the page from review_at, then
    from sort_at each part strip lifts out and flies either to a WILL COMPLY tray (left, teal check) or a COURT CHALLENGE folder (right, gavel taps).
    p: title, parts (labels, max 5), court (indices sent to court), left / right (tray labels), law_label. Generic: does not say WHICH parts."""
    frect(ctx, -300, -300, W + 600, H + 600, hx("d9cdb3"))
    la, ra, sa = _at(S, "law_at", 0), _at(S, "review_at", 1), _at(S, "sort_at", 2)
    parts = S.p.get("parts", ["PART 1", "PART 2", "PART 3", "PART 4"])[:5]; court = set(S.p.get("court", [1, 3]))
    def bg():
        frect(ctx, 700, 70, 520, 330, P["wood2"], r=8); frect(ctx, 716, 86, 488, 298, P["sky"])
        for q in range(3): columns_facade(ctx, 830 + q * 130, 384, 110, 60, 0.18, 4, door=False)
        line(ctx, 960, 86, 960, 384, P["wood2"], 10); line(ctx, 716, 235, 1204, 235, P["wood2"], 10)
        for x in (180, 1620): frect(ctx, x, -100, 120, 760, shade(hx("d9cdb3"), 0.93))
    layer(ctx, S, 0.3, bg)
    X, Y, DW, DH = 960, 560, 560, 700; top = Y - DH / 2; rows = [top + 250 + i * 78 for i in range(len(parts))]
    def m():
        frect(ctx, -300, 800, W + 600, 600, P["wood"]); frect(ctx, -300, 800, W + 600, 16, shade(P["wood"], 1.25))
        for q in range(4): line(ctx, -300, 870 + q * 60, W + 300, 878 + q * 60, P["wood2"], 3)
        # left tray + right folder
        for side, x, lab, c in ((0, 330, S.p.get("left", "WILL COMPLY"), P["teal"]), (1, 1590, S.p.get("right", "COURT CHALLENGE"), P["brick"])):
            k = back(prog(S.lt, ra + 0.4 + side * 0.25, 0.5))
            if k <= 0: continue
            ctx.save(); ctx.translate(x, 840); ctx.scale(k, k)
            if side == 0:
                frect(ctx, -190, -40, 380, 60, shade(P["wood2"], 1.1), r=8); frect(ctx, -170, -60, 340, 26, P["wood2"], r=6)
            else:
                frect(ctx, -190, -70, 380, 90, P["gold"], r=8); frect(ctx, -190, -88, 110, 26, P["gold"], r=6)
            ww = text_w(ctx, lab, 34) + 46; frect(ctx, -ww / 2, -470, ww, 64, c, r=10); text(ctx, lab, 0, -426, 34, P["white"], align="center")
            if side == 0: circle(ctx, 0, -320, 62, P["white"]); check_mark(ctx, 0, -320, 1.0, P["teal"])
            ctx.restore()
        if S.lt > ra + 0.65:  # gavel taps whenever a part lands in court
            taps = [sa + i * 0.75 + 0.7 for i in range(len(parts)) if i in court]; hit = max([math.sin(prog(S.lt, t_, 0.4) * math.pi) for t_ in taps] + [0])
            _gavel(ctx, 1600, 510 + 26 * hit, 1.1, -0.5 + 0.45 * hit)
        # the law
        ctx.save(); ctx.translate(X, Y); ctx.rotate(-0.015)
        frect(ctx, -DW / 2 + 12, -DH / 2 + 16, DW, DH, P["shadow"], 0.25, r=6); frect(ctx, -DW / 2, -DH / 2, DW, DH, P["paper"], r=6)
        for j, ln in enumerate(wrap(ctx, S.p.get("title", "THE NEW LAW"), 44, DW - 80, family="Gelasio")): text(ctx, ln, 0, -DH / 2 + 82 + j * 52, 44, P["ink"], align="center", family="Gelasio")
        line(ctx, -DW / 2 + 50, -DH / 2 + 205, DW / 2 - 50, -DH / 2 + 205, P["ink"], 4)
        for i, lab in enumerate(parts):
            ry = rows[i] - Y; gone = prog(S.lt, sa + i * 0.75, 0.15)
            frect(ctx, -DW / 2 + 50, ry - 30, DW - 100, 62, P["stone"], 1 - 0.75 * gone, r=6)
            if gone < 1: text(ctx, lab, -DW / 2 + 74, ry + 12, 30, P["ink"]); frect(ctx, 30, ry - 4, 160, 10, P["grey"], 0.7, r=4)
            else: rrect(ctx, -DW / 2 + 50, ry - 30, DW - 100, 62, 6); ctx.set_dash([10, 8]); ctx.set_line_width(3); col(ctx, P["grey"]); ctx.stroke(); ctx.set_dash([])
        k = back(prog(S.lt, la, 0.5))
        if k > 0:
            ctx.save(); ctx.translate(DW / 2 - 40, -DH / 2 + 10); ctx.rotate(0.22); ctx.scale(k, k)
            lab = S.p.get("law_label", "NOW LAW"); w = text_w(ctx, lab, 40) + 60
            frect(ctx, -w / 2, -32, w, 66, P["teal"], r=8); text(ctx, lab, 0, 14, 40, P["white"], align="center"); ctx.restore()
        ctx.restore()
        # magnifier sweep
        if ra <= S.lt < sa + 0.2:
            f = prog(S.lt, ra, max(0.8, sa - ra)); mx = X - 150 + 300 * math.sin(f * math.pi * 2.0) * 0.5 + 60; my = lerp(rows[0], rows[-1], f)
            a = min(1.0, (S.lt - ra) * 3, (sa + 0.2 - S.lt) * 5)
            line(ctx, mx + 60, my + 60, mx + 150, my + 150, P["wood2"], 22, a); circle(ctx, mx, my, 86, P["ink"], a); circle(ctx, mx, my, 72, P["white"], 0.45 * a)
        # parts in flight to their destination
        for i, lab in enumerate(parts):
            f = ss(prog(S.lt, sa + i * 0.75, 0.75))
            if f <= 0: continue
            dx = 1590 if i in court else 330; dy = 790 - 44 * sum(1 for j in range(i) if (j in court) == (i in court))
            x = lerp(X - DW / 2 + 50 + (DW - 100) / 2, dx, f); y = lerp(rows[i], dy, f) - math.sin(f * math.pi) * 200; w = lerp(DW - 100, 300, f)
            ctx.save(); ctx.translate(x, y); ctx.rotate(math.sin(f * math.pi) * (0.25 if i in court else -0.25))
            frect(ctx, -w / 2 + 5, -26, w, 58, P["shadow"], 0.2, r=6); frect(ctx, -w / 2, -31, w, 62, P["white"], r=6); text(ctx, lab, 0, 11, 28, P["ink"], align="center")
            if f >= 1: stamp_mark(ctx, w / 2 - 10, -20, 0.55, "COURT" if i in court else "OK", P["brick"] if i in court else P["teal"])
            ctx.restore()
    layer(ctx, S, 1.0, m, push=0.035)


# =============================== FARM BILL / SNAP (Dec 19, 2026) ===============================
def _grocery_bag(ctx, x, y, s, label):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    frect(ctx, -110 + 8, -130 + 10, 220, 260, P["shadow"], 0.2, r=10)
    for j, (dx, c) in enumerate(((-50, P["sage"]), (0, P["ochre"]), (50, P["brick"]))):
        circle(ctx, dx, -130 - 10 * (j % 2), 40, c)
    line(ctx, 18, -150, 30, -230, P["sage2"], 14); circle(ctx, 32, -236, 16, P["sage"])  # leafy top
    frect(ctx, -110, -130, 220, 260, P["wood"], r=10); frect(ctx, -110, -130, 220, 20, shade(P["wood"], 1.2), r=8)
    text(ctx, label, 0, 30, 54 if len(label) <= 5 else 40, P["white"], align="center")
    ctx.restore()


def cost_shift_shot(ctx, S):
    """Who pays for food aid: coins arc from a columned FEDERAL building into a grocery bag (p['bag'], default "SNAP"). At gauge_at a
    payment-error-rate meter pops up and its needle swings past the p['line'] mark ("6%"). At shift_at a small domed STATE capitol
    starts sending coins too and a tag p['tag'] ("UP TO 15%") pops above it. At pause_at the state stream stops and a stamp
    p['pause'] ("DELAYED") lands on it, with optional calendar p['calendar'] ["UNTIL OCT","2029"]. p: left, right (plates)."""
    frect(ctx, -300, -300, W + 600, H + 600, P["cream"])
    layer(ctx, S, 0.3, lambda: [circle(ctx, x, 380, 300, shade(P["cream"], 1.03)) for x in (500, 1250, 1900)])
    ga, sa, pa = _at(S, "gauge_at"), _at(S, "shift_at"), _at(S, "pause_at")
    fx, bx, sx = 760, 1230, 1660; by = 880
    def plate(x, y, s_):
        w = text_w(ctx, s_, 34) + 50; frect(ctx, x - w / 2, y, w, 56, P["navy2"], r=10); text(ctx, s_, x, y + 40, 34, P["white"], align="center")
    def stream(x0, y0, x1, y1, n, ph0, a=1.0):
        for q in range(n):
            u = (S.t * 0.55 + q / n + ph0) % 1
            x = lerp(x0, x1, u); y = lerp(y0, y1, u) - 230 * math.sin(math.pi * u)
            coin(ctx, x, y, 22, a=a * min(1, 4 * min(u, 1 - u) + 0.2))
    def m():
        frect(ctx, -300, by, W + 600, 400, P["wood"]); frect(ctx, -300, by, W + 600, 14, shade(P["wood"], 1.2))
        columns_facade(ctx, fx, by, 330, 230, 1.0, n=5); plate(fx, by - 420, S.p.get("left", "FEDERAL"))
        capitol(ctx, sx, by, 0.42, c=P["stone"]); plate(sx, by - 330, S.p.get("right", "STATE"))
        stream(fx + 200, by - 330, bx - 30, by - 300, 7, 0.0)
        ks = ss(prog(S.lt, sa, 0.8)) * (1 - ss(prog(S.lt, pa + 0.2, 0.6)))
        if ks > 0: stream(sx - 40, by - 300, bx + 40, by - 300, 3, 0.3, a=ks)
        _grocery_bag(ctx, bx, by - 140, 1.05 + 0.02 * math.sin(S.t * 3), S.p.get("bag", "SNAP"))
        kt = back(prog(S.lt, sa + 0.5, 0.5))
        if kt > 0 and sa < 1e8:
            ctx.save(); ctx.translate(sx, by - 430); ctx.scale(kt, kt); tg = S.p.get("tag", "UP TO 15%"); w = text_w(ctx, tg, 44) + 50
            frect(ctx, -w / 2 + 6, -46, w, 80, P["shadow"], 0.2, r=12); frect(ctx, -w / 2, -52, w, 80, P["white"], r=12); text(ctx, tg, 0, 4, 44, P["brick2"], align="center"); ctx.restore()
        kp = back(prog(S.lt, pa, 0.4))
        if kp > 0 and pa < 1e8:
            ctx.save(); ctx.translate(1660, by - 170); ctx.scale(1.6 - 0.6 * min(kp, 1), 1.6 - 0.6 * min(kp, 1))
            stamp_mark(ctx, 0, 0, 1.3, S.p.get("pause", "DELAYED"), c=P["brick"], a=min(1, kp)); ctx.restore()
            cal = S.p.get("calendar")
            kc = back(prog(S.lt, pa + 0.6, 0.5))
            if cal and kc > 0:
                ctx.save(); ctx.translate(1740, 110); ctx.scale(kc, kc); calendar(ctx, 0, 0, 0.95, cal[0], cal[1], c=P["teal"]); ctx.restore()
        kg = back(prog(S.lt, ga, 0.5))
        if kg > 0 and ga < 1e8:
            gx, gy, r = 1230, 330, 150
            ctx.save(); ctx.translate(gx, gy); ctx.scale(kg, kg)
            frect(ctx, -225, -235, 450, 290, P["white"], r=16)
            lim = S.p.get("limit", 15.0); thr = S.p.get("threshold", 6.0)
            for lo, hi, c in ((0, thr, P["sage"]), (thr, lim, P["brick"])):
                ctx.new_path(); ctx.arc(0, 0, r - 20, math.pi + math.pi * lo / lim, math.pi + math.pi * hi / lim); ctx.set_line_width(34); col(ctx, c, 0.85); ctx.stroke()
            ta = math.pi + math.pi * thr / lim
            line(ctx, math.cos(ta) * (r - 50), math.sin(ta) * (r - 50), math.cos(ta) * (r + 8), math.sin(ta) * (r + 8), P["ink"], 5)
            text(ctx, S.p.get("line", "6%"), math.cos(ta) * (r + 30) - 10, math.sin(ta) * (r + 30) - 4, 30, P["ink"], align="center")
            v = 2.5 + (S.p.get("needle", 10.0) - 2.5) * ss(prog(S.lt, ga + 0.6, 1.4)) + 0.25 * math.sin(S.t * 5)
            na = math.pi + math.pi * v / lim
            line(ctx, 0, 0, math.cos(na) * (r - 40), math.sin(na) * (r - 40), P["navy"], 9); circle(ctx, 0, 0, 16, P["navy"])
            text(ctx, S.p.get("gauge", "PAYMENT ERROR RATE"), 0, 34, 28, P["grey2"], align="center")
            ctx.restore()
    layer(ctx, S, 1.0, m, push=0.04, focus=(1230, 560))


def _beef_pack(ctx, x, y, w, h, seed):
    frect(ctx, x - w / 2 + 5, y - h / 2 + 7, w, h, P["shadow"], 0.18, r=10)
    frect(ctx, x - w / 2, y - h / 2, w, h, P["white"], r=10)
    rng = random.Random(seed); ctx.save(); ctx.translate(x, y)
    ctx.save(); ctx.scale(w * 0.40, h * 0.34); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); col(ctx, hx("b4473f")); ctx.fill()
    for _ in range(5):
        a = rng.uniform(0, 6.28); d = rng.uniform(0.1, 0.7)
        line(ctx, math.cos(a) * w * 0.3 * d, math.sin(a) * h * 0.25 * d, math.cos(a + 0.6) * w * 0.3 * d, math.sin(a + 0.6) * h * 0.25 * d, hx("e8b2a6"), 5)
    frect(ctx, -w / 2 + 10, -h / 2 + 8, w * 0.35, 10, P["white"], 0.6, r=5); ctx.restore()


def beef_label_shot(ctx, S):
    """Grocery meat case: rows of generic beef packages under a sign p['sign'] ("MEAT"); a shopper with a cart walks in. A big package sits
    in front; at label_at a label p['label'] ("COUNTRY OF ORIGIN") slaps onto it, its lines fill in and a globe icon spins; at check_at
    a magnifier sweeps over and a check mark appears. Optional stamp p['stamp'] at stamp_at. No real country or brand is named."""
    frect(ctx, -300, -300, W + 600, H + 600, hx("dfe7e2"))
    layer(ctx, S, 0.3, lambda: [frect(ctx, x, y, 118, 58, hx("e9efeb"), r=3) for x in range(-240, W + 300, 124) for y in range(-200, 560, 64)])
    la, ca, sa = _at(S, "label_at"), _at(S, "check_at"), _at(S, "stamp_at")
    def m():
        frect(ctx, 800, 120, 800, 100, P["brick2"], r=14); text(ctx, S.p.get("sign", "MEAT"), 1200, 192, 64, P["white"], align="center", family="Gelasio")
        frect(ctx, 620, 280, 1170, 420, hx("c9d6d4")); frect(ctx, 620, 280, 1170, 24, shade(hx("c9d6d4"), 0.85))
        for r_ in range(2):
            for c_ in range(6):
                _beef_pack(ctx, 725 + c_ * 192, 380 + r_ * 170, 150, 110, r_ * 10 + c_)
        frect(ctx, 620, 280, 1170, 420, P["white"], 0.18); line(ctx, 620, 300, 1790, 300, P["white"], 6, a=0.6)
        frect(ctx, -300, 700, W + 600, 500, P["stone"]); frect(ctx, 600, 690, 1210, 40, P["grey2"], r=6)
        # shopper with cart walks in from the right and stops
        u = ss(prog(S.lt, 0.2, 2.6)); px = lerp(2200, 1760, u); walking = 0 < u < 1
        frect(ctx, px - 250, 860, 200, 110, P["grey"], 0.0)
        line(ctx, px - 270, 840, px - 70, 840, P["grey2"], 8); line(ctx, px - 270, 840, px - 250, 950, P["grey2"], 8); line(ctx, px - 70, 840, px - 90, 950, P["grey2"], 8)
        line(ctx, px - 250, 950, px - 90, 950, P["grey2"], 8); line(ctx, px - 70, 840, px - 30, 800, P["grey2"], 8)
        for wx in (px - 235, px - 105): circle(ctx, wx, 975, 18, P["ink"])
        person(ctx, px, 1000, 1.05, suit=P["teal"], t=S.t, seed=41, walk=S.lt * 5 if walking else None, facing=-1, hairstyle=1, ra=(0.9, 0.3), la=(0.7, 0.2))
        # hero package
        kb = back(prog(S.lt, 0.4, 0.6))
        if kb > 0:
            ctx.save(); ctx.translate(1130, 830); ctx.scale(kb, kb); ctx.rotate(-0.03)
            _beef_pack(ctx, 0, 0, 520, 300, 99)
            kl = back(prog(S.lt, la, 0.45))
            if kl > 0 and la < 1e8:
                ctx.save(); ctx.translate(150, 40); ctx.scale(kl, kl); ctx.rotate(0.05)
                frect(ctx, -170 + 6, -95 + 8, 340, 190, P["shadow"], 0.2, r=8); frect(ctx, -170, -95, 340, 190, P["gold"], r=8)
                text(ctx, S.p.get("label", "COUNTRY OF ORIGIN"), 0, -52, 26, P["ink"], align="center")
                ga = S.t * 1.2; circle(ctx, -110, 20, 38, P["water"])
                for k in range(3):
                    xo = math.sin(ga + k * 2.1) * 30; line(ctx, -110 + xo, -10, -110 + xo * 0.6, 50, P["sage2"], 7, a=0.9 if math.cos(ga + k * 2.1) > 0 else 0)
                circle(ctx, -110, 20, 38, P["ink"], 0.0); ctx.new_path(); ctx.arc(-110, 20, 38, 0, 6.29); ctx.set_line_width(4); col(ctx, P["ink"]); ctx.stroke()
                f = ss(prog(S.lt, la + 0.4, 1.2))
                for j in range(3):
                    line(ctx, -50, -8 + j * 34, -50 + 190 * clamp(f * 3 - j), -8 + j * 34, P["ink"], 8, a=0.75)
                kc = back(prog(S.lt, ca + 0.8, 0.4))
                if kc > 0 and ca < 1e8: check_mark(ctx, 130, 70, 1.1 * kc, P["teal"])
                ctx.restore()
            ctx.restore()
        if ca < 1e8:
            u2 = ss(prog(S.lt, ca, 1.2)); k2 = 1 - ss(prog(S.lt, ca + 2.2, 0.5))
            if u2 > 0 and k2 > 0:
                mx = lerp(870, 1280, u2); my = 820 + 30 * math.sin(u2 * 6)
                ctx.save(); ctx.push_group()
                line(ctx, mx + 60, my + 60, mx + 140, my + 140, P["wood2"], 26); ctx.new_path(); ctx.arc(mx, my, 85, 0, 6.29); col(ctx, P["white"], 0.25); ctx.fill_preserve(); ctx.set_line_width(16); col(ctx, P["navy"]); ctx.stroke()
                ctx.pop_group_to_source(); ctx.paint_with_alpha(k2); ctx.restore()
        ks = back(prog(S.lt, sa, 0.4))
        if ks > 0 and sa < 1e8:
            ctx.save(); ctx.translate(1560, 560); ctx.scale(1.7 - 0.7 * min(ks, 1), 1.7 - 0.7 * min(ks, 1)); stamp_mark(ctx, 0, 0, 1.4, S.p.get("stamp", "REQUIRED"), c=P["brick"], a=min(1, ks)); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.05, focus=(1250, 700))


# =============================== COLLEGE SPORTS (Dec 20, 2026) ===============================
def _crowd_stands(ctx, y0, y1, t, seed, night):
    rows = 8; rh = (y1 - y0) / rows; rng = random.Random(seed)
    for r in range(rows):
        y = y0 + r * rh
        frect(ctx, -300, y, W + 600, rh - 4, shade(P["navy2"] if night else P["stone2"], 0.85 + 0.03 * r))
        for i in range(72):
            x = -280 + i * 33 + (r % 2) * 16
            c = [P["teal"], P["brick"], P["ochre"], P["white"], P["sage"], P["rose"]][rng.randrange(6)]
            bob = 4 * max(0, math.sin(t * 5 + i * 0.9 + r * 1.7)) if rng.random() < 0.45 else 0
            circle(ctx, x, y + rh * 0.55 - bob, 8.5, c, 0.85 if night else 0.95)


def stadium_shot(ctx, S):
    """College football stadium: stands with a bobbing crowd, light towers, players jogging across the field, a ball arcing between them.
    p['mood'] night/day; p['board'] ["HEADER","BIG"] scoreboard (pops at board_at); p['doc_at'] a small signing table with a paper,
    pen and pulsing "?" appears on the field, tagged p['doc'] (default "AWAITING SIGNATURE")."""
    night = S.p.get("mood", "night") == "night"
    if night: sky(ctx, P["navy"], P["navy2"])
    else: sky(ctx, P["sky"], P["sky2"])
    ba = _at(S, "board_at", 0); da = _at(S, "doc_at")
    def back_():
        if not night: drift_clouds(ctx, S, 120, 3, 5, 0.8)
        for x in (150, 1770):  # light towers
            frect(ctx, x - 9, 120, 18, 260, P["grey2"])
            frect(ctx, x - 90, 60, 180, 80, P["ink"], r=8)
            on = ss(prog(S.lt, 0.2, 0.6)) if night else 0.0
            for i in range(4):
                for j in range(2):
                    circle(ctx, x - 66 + i * 44, 82 + j * 36, 14, P["gold"] if night else P["stone"])
            if on > 0:
                circle(ctx, x, 100, 220, P["gold"], 0.08 * on); circle(ctx, x, 100, 120, P["gold"], 0.12 * on)
        _crowd_stands(ctx, 330, 640, S.t, 7, night)
        frect(ctx, -300, 624, W + 600, 22, P["brick2"])
    layer(ctx, S, 0.4, back_)
    def field():
        frect(ctx, -300, 646, W + 600, H, P["sage2"])
        for k in range(-3, 16):
            x = k * 160
            frect(ctx, x, 646, 80, H, P["sage"], 0.25)
            line(ctx, x, 650, x + (x - 960) * 0.35, H + 20, P["white"], 5, a=0.65)
        # players jogging both ways (generic, no logos)
        pa = 1 - ss(prog(S.lt, da - 0.6, 0.6)) if da < 1e8 else 1.0
        for i in range(6 if pa > 0 else 0):
            d = 1 if i % 2 == 0 else -1; sp = 70 + 12 * i
            x = ((300 * i + S.t * sp * d) % (W + 500)) - 250
            y = 800 + (i % 3) * 70
            ctx.save(); ctx.push_group()
            person(ctx, x, y, 0.62 + (i % 3) * 0.06, suit=P["teal"] if d > 0 else P["brick"], t=S.t, seed=40 + i, facing=d, walk=S.t * 9 + i,
                   hat="helmet", pants=P["white"])
            ctx.pop_group_to_source(); ctx.paint_with_alpha(pa); ctx.restore()
        u = (S.t * 0.45) % 1.0  # ball arc
        bx = lerp(520, 1400, u); by = 760 - 260 * math.sin(math.pi * u)
        ctx.save(); ctx.translate(bx, by); ctx.rotate(S.t * 6); ctx.scale(1.0, 0.6); circle(ctx, 0, 0, 22, P["wood"]); ctx.restore()
        if da < 1e8:
            k = back(prog(S.lt, da, 0.6))
            if k > 0:
                ctx.save(); ctx.translate(1160, 900); ctx.scale(k, k)
                frect(ctx, -230, -40, 460, 30, P["wood"], r=6); frect(ctx, -200, -10, 22, 150, P["wood2"]); frect(ctx, 178, -10, 22, 150, P["wood2"])
                paper_sheet(ctx, -30, -60, 150, 40, -0.05, 2)
                line(ctx, 70, -64, 140, -110, P["ink"], 7)
                q = 1 + 0.08 * math.sin(S.t * 5)
                circle(ctx, 120, -250, 62 * q, P["white"]); poly(ctx, [(90, -200), (120, -200), (80, -160)], P["white"])
                text(ctx, "?", 120, -222, 80, P["brick"], align="center", family="Gelasio")
                lab = S.p.get("doc", "AWAITING SIGNATURE"); w = text_w(ctx, lab, 34) + 50
                frect(ctx, -w / 2, 160, w, 60, P["navy2"], r=30); text(ctx, lab, 0, 202, 34, P["white"], align="center")
                ctx.restore()
    layer(ctx, S, 1.0, field, push=0.05)
    if "board" in S.p:
        k = back(prog(S.lt, ba, 0.6))
        if k > 0:
            hd, big = S.p["board"]
            ctx.save(); ctx.translate(1280, 190); ctx.scale(k, k)
            frect(ctx, -330 + 10, -130 + 12, 660, 280, P["shadow"], 0.3, r=14)
            frect(ctx, -330, -130, 660, 280, P["ink"], r=14); frect(ctx, -310, -110, 620, 240, P["navy"], r=10)
            for i in range(22):
                on = (int(S.t * 6) + i) % 3 != 0
                circle(ctx, -300 + i * 28.5, -120, 5, P["gold"], 0.9 if on else 0.3); circle(ctx, -300 + i * 28.5, 140, 5, P["gold"], 0.3 if on else 0.9)
            text(ctx, hd, 0, -50, 44, P["white"], align="center")
            text(ctx, big, 0, 90, 118, P["gold"], align="center", family="Gelasio")
            frect(ctx, -30, 150, 18, 140, P["grey2"]); frect(ctx, 12, 150, 18, 140, P["grey2"])
            ctx.restore()


def cap_jar_shot(ctx, S):
    """Spending cap as a glass jar on a desk: coloured coin layers p['layers'] [{"label", "v" (share of jar height), "color", "at"}] fill
    from the bottom (coins drop in) with labels on the right; at lid_at a lid p['lid'] (default "CAP") drops on; at total_at a tag
    p['total'] ["BIG","small"] pops below the jar. p['x'] jar centre (default 1150)."""
    frect(ctx, -300, -300, W + 600, H + 600, hx("dfe3d2")); layer(ctx, S, 0.3, lambda: [circle(ctx, x, 300, 260, hx("e6e9db")) for x in (200, 900, 1600)])
    cx = S.p.get("x", 1150); layers = S.p.get("layers", []); la = _at(S, "lid_at"); ta = _at(S, "total_at")
    top, base, hw = 330, 880, 230
    def m():
        frect(ctx, -300, 900, W + 600, 500, P["wood"]); frect(ctx, -300, 900, W + 600, 14, shade(P["wood"], 1.2))
        frect(ctx, cx - hw + 14, top + 18, 2 * hw, base - top + 20, P["shadow"], 0.15, r=40)
        y = base; filling = False
        for i, L in enumerate(layers):
            t0 = S.bt(L.get("at", i)); u = eo(prog(S.lt, t0, 1.4)); h = (base - top - 40) * L.get("v", 0.3) * u
            if 0 < u < 1: filling = True
            if h > 0:
                c = P.get(L.get("color", ["teal", "ochre2", "brick"][i % 3]), P["teal"])
                ctx.save(); rrect(ctx, cx - hw + 10, top + 10, 2 * hw - 20, base - top - 10, 34); ctx.clip()
                frect(ctx, cx - hw, y - h, 2 * hw, h, c)
                ctx.rectangle(cx - hw, y - h, 2 * hw, h); ctx.clip()
                for q in range(int(h / 44) + 2):
                    for j in range(5): coin(ctx, cx - hw + 50 + j * 92 + (q % 2) * 40, y - 22 - q * 44, 20, a=0.5)
                ctx.restore()
                k = back(prog(S.lt, t0 + 0.6, 0.5))
                if k > 0 and L.get("label"):
                    lab = L["label"]; w = text_w(ctx, lab, 34) + 44; ly = y - h / 2
                    line(ctx, cx + hw - 10, ly, cx + hw + 40, ly, P["ink"], 4, a=k)
                    ctx.save(); ctx.translate(cx + hw + 40 + w / 2, ly); ctx.scale(k, k)
                    frect(ctx, -w / 2, -32, w, 64, P["white"], r=10); frect(ctx, -w / 2, -32, 12, 64, c, r=4)
                    text(ctx, lab, 6, 12, 34, P["ink"], align="center"); ctx.restore()
            y -= h
        if filling:  # coins dropping in
            for q in range(4):
                u = (S.t * 1.6 + q * 0.25) % 1.0
                coin(ctx, cx - 60 + q * 40, lerp(top - 120, y - 20, u * u), 20)
        # glass
        rrect(ctx, cx - hw, top, 2 * hw, base - top, 40); col(ctx, P["white"], 0.18); ctx.fill_preserve(); ctx.set_line_width(8); col(ctx, P["grey2"], 0.8); ctx.stroke()
        frect(ctx, cx - hw + 30, top + 40, 18, base - top - 120, P["white"], 0.45, r=9)
        frect(ctx, cx - hw + 20, top - 34, 2 * hw - 40, 40, P["white"], 0.25, r=8)
        k = prog(S.lt, la, 0.5)
        if la < 1e8 and k > 0:
            ly = lerp(-200, top - 60, eo(k)) + (6 * math.sin(min(1, (S.lt - la - 0.5) * 8) * math.pi) if k >= 1 and S.lt - la < 0.62 else 0)
            frect(ctx, cx - hw - 20 + 6, ly + 8, 2 * hw + 40, 80, P["shadow"], 0.2, r=12)
            frect(ctx, cx - hw - 20, ly, 2 * hw + 40, 80, P["navy2"], r=12)
            text(ctx, S.p.get("lid", "CAP"), cx, ly + 58, 50, P["white"], align="center")
        kt = back(prog(S.lt, ta, 0.5))
        if ta < 1e8 and kt > 0:
            big, sm = (S.p.get("total", ["", ""]) + [""])[:2]
            w = max(text_w(ctx, big, 64, family="Gelasio"), text_w(ctx, sm, 30)) + 70
            ctx.save(); ctx.translate(cx, 990); ctx.scale(kt, kt); ctx.rotate(-0.02)
            frect(ctx, -w / 2 + 6, -62, w, 124, P["shadow"], 0.25, r=12); frect(ctx, -w / 2, -68, w, 124, P["gold"], r=12)
            text(ctx, big, 0, -8, 64, P["ink"], align="center", family="Gelasio"); text(ctx, sm, 0, 38, 30, P["ink"], align="center")
            ctx.restore()
    layer(ctx, S, 1.0, m, push=0.04, focus=(cx, 600))


def _folder(ctx, x, y, s, lab, rot=0.0, a=1.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s)
    frect(ctx, -90, -70, 70, 22, P["ochre2"], a, r=5); frect(ctx, -90, -58, 180, 120, P["gold"], a, r=6)
    text(ctx, lab, 0, 14, 26, P["ink"], align="center", a=a); ctx.restore()


def rule_shield_shot(ctx, S):
    """A national rulebook on a lectern: coloured tabs p['tabs'] (e.g. PAY / TRANSFERS / ELIGIBILITY) slide out at tabs_at; at shield_at a
    gold shield p['shield'] (label below, default "ANTITRUST EXEMPTION") rises in front; from suits_at folders p['suit'] (default "LAWSUIT")
    fly in from the right and bounce off the shield. p['book'] cover title (\\n allowed)."""
    frect(ctx, -300, -300, W + 600, H + 600, P["cream"])
    layer(ctx, S, 0.3, lambda: [frect(ctx, x, -300, 60, H + 600, P["paper"]) for x in range(-240, W + 300, 150)])
    tb, sh, su = _at(S, "tabs_at", 0.3), _at(S, "shield_at"), _at(S, "suits_at")
    bx, by = 1080, 560
    def m():
        frect(ctx, -300, 940, W + 600, 300, P["wood2"]); frect(ctx, -300, 940, W + 600, 14, P["wood"])
        poly(ctx, [(bx - 200, 940), (bx + 200, 940), (bx + 150, 760), (bx - 150, 760)], P["wood"])
        poly(ctx, [(bx - 260, 790), (bx + 260, 790), (bx + 230, 740), (bx - 230, 740)], P["wood2"])
        ka = max(0.001, back(prog(S.lt, 0.15, 0.6)))
        ctx.save(); ctx.translate(bx, by); ctx.scale(ka, ka); ctx.rotate(0.01 * math.sin(S.t))
        tabs = S.p.get("tabs", [])
        for i, lab in enumerate(tabs):
            u = eo(prog(S.lt, tb + i * 0.35, 0.6)); c = [P["teal"], P["brick"], P["ochre2"], P["sage2"]][i % 4]
            w = text_w(ctx, lab, 30) + 50; x0 = 160 - w + (w + 40) * u
            frect(ctx, x0, -190 + i * 95, w, 70, c, r=10); text(ctx, lab, x0 + w / 2 + 10, -144 + i * 95, 30, P["white"], align="center")
        frect(ctx, -220 + 10, -260 + 12, 420, 500, P["shadow"], 0.25, r=12)
        frect(ctx, -220, -260, 420, 500, P["navy2"], r=12); frect(ctx, -220, -260, 40, 500, P["navy"], r=12)
        frect(ctx, -150, -200, 300, 6, P["gold"]); frect(ctx, -150, 150, 300, 6, P["gold"])
        for j, ln in enumerate(S.p.get("book", "NATIONAL\nRULES").split("\n")): text(ctx, ln, 10, -80 + j * 70, 56, P["white"], align="center", family="Gelasio")
        ctx.restore()
        ks = back(prog(S.lt, sh, 0.6)); sx, sy = bx + 560, 600
        if sh < 1e8 and ks > 0:
            glow = 0.15 + 0.08 * math.sin(S.t * 4)
            circle(ctx, sx, sy, 220 * ks, P["gold"], glow)
            ctx.save(); ctx.translate(sx, sy); ctx.scale(ks * 2.2, ks * 2.2); _shield(ctx, 0, 0, 1.0, P["ochre"]); _shield(ctx, 0, 4, 0.78, P["gold"]); ctx.restore()
            check_mark(ctx, sx, sy + 10, 1.6 * ks, P["white"])
            lab = S.p.get("shield", "ANTITRUST EXEMPTION"); w = text_w(ctx, lab, 36) + 60
            frect(ctx, sx - w / 2, 800, w, 66, P["navy2"], min(1, ks), r=33); text(ctx, lab, sx, 846, 36, P["white"], align="center", a=min(1, ks))
        if su < 1e8:
            for q in range(6):
                t0 = su + q * 0.75; u = prog(S.lt, t0, 1.0)
                if u <= 0: continue
                y0 = 420 + (q % 3) * 120
                if u < 0.55:
                    f = u / 0.55; x = lerp(W + 160, sx + 210, f); y = y0 + (sy - 60 - y0) * f * 0.3; r = -0.2
                else:
                    f = (u - 0.55) / 0.45; x = sx + 210 + 260 * f; y = y0 + (sy - 60 - y0) * 0.3 - 120 * math.sin(f * 2.2) + 500 * f * f; r = 2.5 * f
                _folder(ctx, x, y, 1.0, S.p.get("suit", "LAWSUIT"), r, 1 - max(0, u - 0.8) * 5 if sh < 1e8 else 1)
    layer(ctx, S, 1.0, m, push=0.04, focus=(1100, 600))


def eligibility_shot(ctx, S):
    """Eligibility clock and a transfer: five year tiles p['n'] (default 5) fill one by one from years_at (label p['years'], default
    "5 YEARS TO PLAY"); an athlete with a duffel bag walks from SCHOOL A to SCHOOL B along a dashed arc at transfer_at, tag p['tag']
    (default "1 FREE TRANSFER")."""
    sky(ctx, P["sky"], P["sky2"]); layer(ctx, S, 0.2, lambda: drift_clouds(ctx, S, 380, 3, 21, 0.7))
    ya, ta = _at(S, "years_at", 0.3), _at(S, "transfer_at"); n = S.p.get("n", 5)
    layer(ctx, S, 0.5, lambda: hills(ctx, 780, 30, P["hill"], 11))
    def m():
        ground(ctx, 860, P["sage"]); frect(ctx, -300, 860, W + 600, 14, shade(P["sage"], 0.85))
        for x, c, lab in ((330, P["teal"], "SCHOOL A"), (1590, P["brick"], "SCHOOL B")):
            columns_facade(ctx, x, 860, 440, 230, 0.8, 5)
            line(ctx, x + 250, 860, x + 250, 520, P["grey2"], 7)
            wv = math.sin(S.t * 4 + x) * 10
            poly(ctx, [(x + 254, 530), (x + 254, 610), (x + 390, 570 + wv)], c)
            w = text_w(ctx, lab, 34) + 40; frect(ctx, x - w / 2, 900, w, 56, c, r=10); text(ctx, lab, x, 940, 34, P["white"], align="center")
        # year tiles
        tw = 150; gap = 22; x0 = 1060 - (n * tw + (n - 1) * gap) / 2 + 300
        ky = back(prog(S.lt, ya - 0.3, 0.5))
        if ky > 0:
            lab = S.p.get("years", "5 YEARS TO PLAY"); text(ctx, lab, x0 + (n * tw + (n - 1) * gap) / 2, 120, 44, P["navy2"], align="center", a=min(1, ky))
        for i in range(n):
            k = back(prog(S.lt, ya + i * 0.35, 0.45))
            if k <= 0: continue
            x = x0 + i * (tw + gap)
            ctx.save(); ctx.translate(x + tw / 2, 220); ctx.scale(k, k)
            frect(ctx, -tw / 2 + 5, -55 + 7, tw, 110, P["shadow"], 0.2, r=10); frect(ctx, -tw / 2, -55, tw, 110, P["white"], r=10)
            frect(ctx, -tw / 2, -55, tw, 30, P["teal"], r=10); frect(ctx, -tw / 2, -40, tw, 15, P["teal"])
            text(ctx, f"YEAR {i + 1}", 0, -32, 22, P["white"], align="center")
            text(ctx, str(i + 1), 0, 40, 56, P["ink"], align="center", family="Gelasio")
            ctx.restore()
        # athlete + transfer arc
        u = ss(prog(S.lt, ta, 3.2)) if ta < 1e8 else 0.0
        ax0, ax1 = 600, 1330
        if ta < 1e8:
            kk = ss(prog(S.lt, ta - 0.4, 0.6))
            ctx.save(); ctx.set_dash([22, 16]); ctx.set_line_width(7); col(ctx, P["ochre2"], kk)
            ctx.move_to(ax0, 600); ctx.curve_to(ax0 + 200, 420, ax1 - 200, 420, ax1, 600); ctx.stroke(); ctx.restore()
            poly(ctx, [(ax1 + 18, 612), (ax1 - 30, 590), (ax1 - 4, 560)], P["ochre2"], kk)
            kt = back(prog(S.lt, ta + 0.4, 0.5))
            if kt > 0:
                lab = S.p.get("tag", "1 FREE TRANSFER"); w = text_w(ctx, lab, 38) + 60
                ctx.save(); ctx.translate((ax0 + ax1) / 2, 470); ctx.scale(kt, kt); frect(ctx, -w / 2 + 5, -40 + 7, w, 72, P["shadow"], 0.2, r=36)
                frect(ctx, -w / 2, -40, w, 72, P["navy2"], r=36); text(ctx, lab, 0, 10, 38, P["white"], align="center"); ctx.restore()
        x = lerp(ax0, ax1, u); moving = 0 < u < 1
        hb, hf = person(ctx, x, 880, 1.1, suit=P["teal"] if u < 0.5 else P["brick"], t=S.t, seed=17, walk=S.t * 8 if moving else None, pants=P["navy"], ra=(0.1, 0.1))
        frect(ctx, hf[0] - 40, hf[1] - 4, 80, 44, P["navy"], r=16); frect(ctx, hf[0] - 12, hf[1] - 18, 24, 18, P["navy"], r=6)
    layer(ctx, S, 1.0, m, push=0.04)


def _jersey(ctx, x, y, s, c, num):
    poly(ctx, [(x - 50 * s, y - 60 * s), (x - 20 * s, y - 70 * s), (x, y - 58 * s), (x + 20 * s, y - 70 * s), (x + 50 * s, y - 60 * s), (x + 78 * s, y - 30 * s),
               (x + 56 * s, y - 12 * s), (x + 44 * s, y - 24 * s), (x + 44 * s, y + 60 * s), (x - 44 * s, y + 60 * s), (x - 44 * s, y - 24 * s), (x - 56 * s, y - 12 * s),
               (x - 78 * s, y - 30 * s)], c)
    text(ctx, str(num), x, y + 32 * s, 52 * s, P["white"], align="center", family="Gelasio")


def roster_board_shot(ctx, S):
    """Locker room with a roster board of jersey cards. p['n'] cards (default 10, two rows); p['teams'] labels (sport names) shown under the
    jerseys instead of numbers. p['badges'] indices get a small globe badge at badge_at; at cap_at a dashed bracket groups them and tag
    p['cap_label'] (e.g. "20% MAX") pops. At lock_at a padlock drops on the board with tag p['lock_tag']. p['heading']."""
    frect(ctx, -300, -300, W + 600, H + 600, P["stone2"])
    def lockers():
        for i in range(-2, 16):
            x = i * 150; frect(ctx, x + 6, 0, 138, 860, shade(P["teal2"], 0.9)); frect(ctx, x + 6, 0, 138, 860, P["white"], 0.04)
            for j in range(4): frect(ctx, x + 40, 120 + j * 22, 70, 8, P["shadow"], 0.25, r=4)
            frect(ctx, x + 112, 400, 14, 50, P["grey"], r=5)
        frect(ctx, -300, 860, W + 600, 400, P["wood"]); frect(ctx, -300, 860, W + 600, 14, shade(P["wood"], 1.2))
    layer(ctx, S, 0.35, lockers)
    teams = S.p.get("teams"); n = len(teams) if teams else S.p.get("n", 10)
    badges = S.p.get("badges", []); bda, cpa, lka = _at(S, "badge_at"), _at(S, "cap_at"), _at(S, "lock_at")
    bx, by, bw, bh = 700, 150, 1120, 740
    cols = (n + 1) // 2
    def m():
        frect(ctx, bx + 12, by + 14, bw, bh, P["shadow"], 0.25, r=12); frect(ctx, bx, by, bw, bh, P["white"], r=12)
        frect(ctx, bx, by, bw, 92, P["navy2"], r=12); frect(ctx, bx, by + 72, bw, 20, P["navy2"])
        text(ctx, S.p.get("heading", "TEAM ROSTER"), bx + bw / 2, by + 64, 44, P["white"], align="center", family="Gelasio")
        pos = []
        for i in range(n):
            r_, c_ = divmod(i, cols); x = bx + bw / 2 + (c_ - (cols - 1) / 2) * (bw - 120) / max(cols, 1); y = by + 260 + r_ * 300
            pos.append((x, y)); k = back(prog(S.lt, 0.2 + i * 0.08, 0.45))
            if k <= 0: continue
            ctx.save(); ctx.translate(x, y); ctx.scale(k, k)
            _jersey(ctx, 0, 0, 1.0, [P["teal"], P["brick"], P["ochre2"], P["sage2"], P["navy2"]][i % 5] if teams else P["teal"], "" if teams else [3, 7, 11, 14, 22, 5, 9, 18, 24, 30, 1, 8][i % 12])
            if teams:
                text(ctx, teams[i], 0, 108, 30, P["ink"], align="center")
            ctx.restore()
            if i in badges and bda < 1e8:
                kb = back(prog(S.lt, bda + badges.index(i) * 0.3, 0.45))
                if kb > 0:
                    gx, gy = x + 52, y - 60; circle(ctx, gx, gy, 30 * kb, P["water"]); ctx.new_path(); ctx.arc(gx, gy, 30 * kb, 0, 6.29); ctx.set_line_width(4); col(ctx, P["ink"]); ctx.stroke()
                    ga = S.t * 1.5
                    for q in range(2):
                        xo = math.sin(ga + q * 3.1) * 18 * kb; line(ctx, gx + xo, gy - 22 * kb, gx + xo * 0.6, gy + 22 * kb, P["sage2"], 5, a=0.9 if math.cos(ga + q * 3.1) > 0 else 0.2)
                    line(ctx, gx - 30 * kb, gy, gx + 30 * kb, gy, P["ink"], 3)
        if cpa < 1e8 and badges:
            k = ss(prog(S.lt, cpa, 0.6))
            if k > 0:
                xs = [pos[i][0] for i in badges]; ys = [pos[i][1] for i in badges]
                x0, x1, y0, y1 = min(xs) - 100, max(xs) + 100, min(ys) - 110, max(ys) + 90
                ctx.save(); ctx.set_dash([18, 12]); rrect(ctx, x0, y0, x1 - x0, y1 - y0, 16); ctx.set_line_width(7); col(ctx, P["brick"], k); ctx.stroke(); ctx.restore()
                kt = back(prog(S.lt, cpa + 0.3, 0.5))
                if kt > 0:
                    lab = S.p.get("cap_label", "20% MAX"); w = text_w(ctx, lab, 44) + 60
                    ctx.save(); ctx.translate((x0 + x1) / 2, y1 + 50); ctx.scale(kt, kt); frect(ctx, -w / 2, -36, w, 70, P["brick"], r=35); text(ctx, lab, 0, 14, 44, P["white"], align="center"); ctx.restore()
        if lka < 1e8:
            u = prog(S.lt, lka, 0.5)
            if u > 0:
                ly = lerp(-200, by + bh / 2 - 20, eo(u)); ctx.new_path(); padlock(ctx, bx + bw / 2, ly, 2.2, closed=ss(prog(S.lt, lka + 0.5, 0.4)))
                kt = back(prog(S.lt, lka + 0.7, 0.5))
                if kt > 0:
                    lab = S.p.get("lock_tag", "PROTECTED"); w = text_w(ctx, lab, 42) + 60
                    ctx.save(); ctx.translate(bx + bw / 2, by + bh + 70); ctx.scale(kt, kt); frect(ctx, -w / 2, -38, w, 72, P["navy2"], r=36); text(ctx, lab, 0, 14, 42, P["white"], align="center"); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.04, focus=(1260, 520))


def coach_buyout_shot(ctx, S):
    """Coach buyouts: a generic coach (cap, whistle, clipboard) on the sideline beside a giant check "BUYOUT"; at cap_at the long amount bar
    shrinks to a short one labelled p['cap'] (default "ABOUT 1 YEAR OF BASE SALARY"); stamp p['stamp'] lands at stamp_at."""
    sky(ctx, P["sky"], P["sky2"]); layer(ctx, S, 0.2, lambda: drift_clouds(ctx, S, 150, 3, 33))
    ca, sa = _at(S, "cap_at"), _at(S, "stamp_at"); kc0 = _at(S, "check_at", 0.3)
    layer(ctx, S, 0.45, lambda: (_crowd_stands(ctx, 420, 640, S.t, 9, False), frect(ctx, -300, 624, W + 600, 22, P["brick2"])))
    def m():
        frect(ctx, -300, 646, W + 600, H, P["sage2"])
        for k in range(-3, 16): frect(ctx, k * 160, 646, 80, H, P["sage"], 0.25)
        _, hf = person(ctx, 470, 960, 1.3, suit=P["navy2"], t=S.t, seed=5, hat="cap", pants=P["grey2"], ra=(0.9 + 0.15 * math.sin(S.t * 2), 1.2), la=(0.2, 0.3))
        frect(ctx, hf[0] - 30, hf[1] - 60, 60, 80, P["wood"], r=5); frect(ctx, hf[0] - 22, hf[1] - 48, 44, 60, P["white"])
        circle(ctx, 470, 960 - 1.3 * 170, 9, P["grey"])
        k = back(prog(S.lt, kc0, 0.6))
        if k <= 0: return
        ctx.save(); ctx.translate(1230, 520); ctx.scale(k, k); ctx.rotate(-0.02)
        frect(ctx, -440 + 10, -200 + 12, 880, 400, P["shadow"], 0.25, r=14); frect(ctx, -440, -200, 880, 400, hx("e8f0e4"), r=14)
        ctx.set_line_width(4); col(ctx, P["teal2"]); rrect(ctx, -420, -180, 840, 360, 10); ctx.stroke()
        text(ctx, "BUYOUT", -390, -110, 52, P["teal"], family="Gelasio")
        text(ctx, "PAY TO: FIRED HEAD COACH", -390, -50, 30, P["grey2"])
        u = ss(prog(S.lt, ca, 1.2)) if ca < 1e8 else 0.0
        wbar = lerp(760, 260, u)
        frect(ctx, -390, 10, wbar, 80, P["ochre"] if u < 1 else P["teal"], r=10)
        nd = max(1, int(round(lerp(9, 2, u)))); text(ctx, "$" * nd, -390 + wbar / 2, 70, 56, P["ink"], align="center")
        if u > 0.6:
            text(ctx, S.p.get("cap", "ABOUT 1 YEAR OF BASE SALARY"), -390, 145, 32, P["ink"], a=ss((u - 0.6) / 0.4))
        line(ctx, 160, 140, 400, 140, P["grey2"], 3)
        ctx.restore()
        ks = back(prog(S.lt, sa, 0.4))
        if sa < 1e8 and ks > 0:
            ctx.save(); ctx.translate(1500, 380); ctx.scale(1.7 - 0.7 * min(ks, 1), 1.7 - 0.7 * min(ks, 1)); stamp_mark(ctx, 0, 0, 1.4, S.p.get("stamp", "CAPPED"), c=P["brick"], a=min(1, ks)); ctx.restore()
    layer(ctx, S, 1.0, m, push=0.04, focus=(1000, 600))


SHOTS = {
    "stadium": stadium_shot, "cap_jar": cap_jar_shot, "rule_shield": rule_shield_shot, "eligibility": eligibility_shot,
    "roster_board": roster_board_shot, "coach_buyout": coach_buyout_shot,
    "cost_shift": cost_shift_shot, "beef_label": beef_label_shot,
    "comply_or_court": comply_or_court_shot,
    "veto_stamp": veto_stamp_shot, "override_path": override_path_shot, "file_vault": file_vault_shot, "right_to_sue": right_to_sue_shot, "records_counter": records_counter_shot,
    "balance_pans": balance_pans_shot,
    "enroll_laptop": enroll_laptop_shot, "deadline_shift": deadline_shift_shot, "id_gate": id_gate_shot, "headcount": headcount_shot, "premium_bars": premium_bars_shot,
    "classroom": classroom_shot, "states_map": states_map_shot, "legal_blocks": legal_blocks_shot, "court_order": court_order_shot,
    "resort": resort_shot, "summit_table": summit_table_shot, "state_dinner": state_dinner_shot,
    "streak": streak_shot, "defense_binder": defense_binder_shot, "listening_post": listening_post_shot,
    "crossroads": crossroads_shot,
    "bridge": bridge_shot, "senate_hold": senate_hold_shot,
    "package_split": package_split_shot,
    "vote_threshold": vote_threshold_shot, "funding_pipe": funding_pipe_shot,
    "justices": justices_shot, "two_forms": two_forms_shot, "voter_rolls": voter_rolls_shot,
    "capitol": capitol_shot, "us_map": us_map_shot, "wind_farm": wind_farm_shot, "river_gate": river_gate_shot,
    "datacenter": datacenter_shot, "both_ways": both_ways_shot, "signing": signing_shot, "chamber": chamber_shot,
    "coalition": coalition_shot, "paperwork": paperwork_shot, "courthouse": courthouse_shot, "permit": permit_shot,
    "law_building": law_building_shot, "debate": debate_shot, "closing": closing_shot,
    "world_map": world_map_shot, "timeline": timeline_shot, "assembly": assembly_shot, "army": army_shot, "ships": ships_shot,
    "throne": throne_shot, "crowd": crowd_shot, "document": document_shot,
    "courtroom": courtroom_shot, "diary_email": diary_email_shot,
    "base_gate": base_gate_shot, "formation": formation_shot, "memorial": memorial_shot, "livestream": livestream_shot,
    "court_ladder": court_ladder_shot, "statements": statements_shot,
    "torch_pass": torch_pass_shot, "announcement": announcement_shot, "secret_ballot": secret_ballot_shot,
    "senate_majority": senate_majority_shot, "three_reasons": three_reasons_shot, "open_seat": open_seat_shot,
    "shutdown": shutdown_shot, "two_bills": two_bills_shot, "farm": farm_shot,
}
