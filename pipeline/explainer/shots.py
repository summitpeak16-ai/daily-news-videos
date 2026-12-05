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
        for j, (hat, su, sg) in enumerate(sup):
            k = ss(prog(S.lt, ts + j * 0.25, 1.6))
            if k <= 0: continue
            x = lerp(-200, 140 + j * 130, k)
            person(ctx, x, 1010 - (j % 2) * 30, 0.9, suit=su, t=S.t, seed=20 + j, hat=hat, walk=S.t * 8 if k < 1 else None,
                   ra=(2.7, 0.2) if sg else (0.2, 0.3), sign=sg)
        opp = [(P["sage2"], "leaf"), (P["teal"], "river"), (P["ochre"], "leaf"), (P["navy2"], "no")]
        for j, (su, sg) in enumerate(opp):
            k = ss(prog(S.lt, to + j * 0.25, 1.6))
            if k <= 0: continue
            x = lerp(W + 200, W - 140 - j * 130, k)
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
    """Courthouse; a lawyer walks up; a day counter runs to p['days'] from p['count_at']; a gate closes at p['close_at']."""
    sky(ctx, P["sky"], P["sky2"])
    layer(ctx, S, 0.2, lambda: drift_clouds(ctx, S, 150, 3, 8))
    days = S.p.get("days", 150)
    ca = S.bt(S.p.get("count_at", 0.3)); cl = S.bt(S.p["close_at"]) if "close_at" in S.p else ca + 3.4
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
    # day counter (screen space)
    f = clamp((S.lt - ca) / 3.0)
    if S.lt > ca:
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
            paper_sheet(ctx, 0, 0, 300, 390, 0.04, 7)
            text(ctx, "THE LAW", 0, -120, 44, P["ink"], family="Gelasio", align="center")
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
    def far():
        hills(ctx, 760, 50, shade(P["hill"], 0.95), 40, 0.8)
        for k, x in enumerate([1150, 1300, 1450, 1650, 1800]): turbine(ctx, x, hill_y(x, 760, 50, 40, 0.8) + 8, 0.45, S.t, ang0=k)
        for k, x in enumerate([700, 820, 940, 1060]): house(ctx, x, hill_y(x, 760, 50, 40, 0.8) + 10, 0.5, lit=1)
    layer(ctx, S, 0.45, far)
    def near():
        hills(ctx, 880, 40, P["hill2"], 41, 0.6)
        pipeline(ctx, -100, 900, 900, 0.8, 1.0)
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


SHOTS = {
    "capitol": capitol_shot, "us_map": us_map_shot, "wind_farm": wind_farm_shot, "river_gate": river_gate_shot,
    "datacenter": datacenter_shot, "both_ways": both_ways_shot, "signing": signing_shot, "chamber": chamber_shot,
    "coalition": coalition_shot, "paperwork": paperwork_shot, "courthouse": courthouse_shot, "permit": permit_shot,
    "law_building": law_building_shot, "debate": debate_shot, "closing": closing_shot,
}
