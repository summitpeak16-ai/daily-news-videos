#!/usr/bin/env python3
"""Stick-figure explainer renderer: same script.json schema as build.py, animated scenes instead of stills.

Usage: python3 stick.py script.json --voice voices/en_US-ryan-high.onnx --out out/
Produces out/<slug>.mp4, out/<slug>_thumb.png and out/work/<scene>.png (one keyframe per scene for review).

Figures are generic and unlabeled by person: a narrator (white) explains each slide at a whiteboard;
the debate scene uses two podium figures (cyan = supporters, red = critics) so neither side is a caricature.
"""
import argparse, json, math, os, subprocess, sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import F, W, H, CYAN, RED, WHITE, GREY, background, wrap, tts, draw_icon  # noqa: E402

FPS = 30
BOARD = (16, 26, 52)
BOARD_EDGE = (44, 66, 110)
DIM = (175, 184, 200)
INK = (8, 12, 26)  # head fill


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_col(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


# ---------------------------------------------------------------- stick figure
def _seg(d, p, q, col, lw):
    d.line([p, q], fill=col, width=lw)
    r = lw / 2
    for x, y in (p, q):
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)


def _limb(start, a1, bend, L):
    """Angles in degrees: 0 = straight down, +90 = toward +x, 180 = straight up."""
    r1 = math.radians(a1)
    mid = (start[0] + L * math.sin(r1), start[1] + L * math.cos(r1))
    r2 = math.radians(a1 + bend)
    end = (mid[0] + L * math.sin(r2), mid[1] + L * math.cos(r2))
    return mid, end


def aim(sx, sy, tx, ty):
    return math.degrees(math.atan2(tx - sx, ty - sy))


def figure(d, x, feet, s=1.0, col=WHITE, larm=(-20, -10), rarm=(20, 10), lleg=-12, rleg=12,
           mouth=0.0, face=1, accent=None, bob=0.0, tilt=0.0):
    lw = max(4, int(10 * s))
    feet = feet - bob
    hip = (x, feet - 110 * s)
    neck = (x + tilt * 6 * s, feet - 230 * s)
    head = (x + tilt * 10 * s, feet - 272 * s)
    hr = 40 * s
    sh = (x + tilt * 5 * s, feet - 215 * s)
    # legs
    for a in (lleg, rleg):
        k, foot = _limb(hip, a, -a * 0.25, 56 * s)
        _seg(d, hip, k, col, lw); _seg(d, k, foot, col, lw)
    _seg(d, hip, neck, col, lw)
    if accent:  # small tie/scarf so the narrator reads as a presenter
        d.polygon([(neck[0] - 9 * s, neck[1] + 6 * s), (neck[0] + 9 * s, neck[1] + 6 * s), (neck[0], neck[1] + 52 * s)], fill=accent)
    for a, b in (larm, rarm):
        e, h = _limb(sh, a, b, 62 * s)
        _seg(d, sh, e, col, lw); _seg(d, e, h, col, lw)
    d.ellipse([head[0] - hr, head[1] - hr, head[0] + hr, head[1] + hr], fill=INK, outline=col, width=lw)
    ex = head[0] + face * 12 * s
    for dx in (-13, 13):
        cx = ex + dx * s
        d.ellipse([cx - 4.5 * s, head[1] - 10 * s, cx + 4.5 * s, head[1] - 1 * s], fill=col)
    my = head[1] + 16 * s
    if mouth > 0.15:
        mh = 4 * s + 12 * s * mouth
        d.ellipse([ex - 11 * s, my - mh / 2, ex + 11 * s, my + mh / 2], fill=col)
    else:
        d.arc([ex - 13 * s, my - 12 * s, ex + 13 * s, my + 6 * s], 20, 160, fill=col, width=max(3, lw // 2))


def talk(t, on=True):
    if not on:
        return 0.0
    v = 0.5 + 0.5 * math.sin(t * 17) * math.sin(t * 5.3 + 1)
    return max(0.0, v)


def idle(t, k=1.0):
    return 3 * math.sin(t * 2.2) * k


# ---------------------------------------------------------------- shared layers
def base_frame(caption):
    img = background()
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 22, H], fill=CYAN)
    if caption:
        d.text((110, H - 70), caption, font=F("regular", 26), fill=GREY)
    return img


def fit_font(d, text, weight, size, max_w, min_size=30):
    while size > min_size and d.textlength(text, font=F(weight, size)) > max_w:
        size -= 2
    return F(weight, size), size


# ---------------------------------------------------------------- scenes
class Scene:
    def __init__(self, data, dur):
        self.data, self.dur = data, dur

    def draw(self, t):
        raise NotImplementedError


class TitleScene(Scene):
    def __init__(self, s, dur):
        super().__init__(s, dur)
        self.base = base_frame(s.get("title_caption", ""))
        d = ImageDraw.Draw(self.base)
        self.tag = s.get("tag", "POLITICS")
        self.tf = F("bold", 30)
        self.tw = d.textlength(self.tag, font=self.tf)
        self.f = F("black", 100)
        self.lines = wrap(d, s["title"], self.f, 1300)
        self.sf = F("semibold", 44)
        self.sub = wrap(d, s.get("subtitle", ""), self.sf, 1300)

    def draw(self, t):
        img = self.base.copy(); d = ImageDraw.Draw(img)
        a = ease(t / 0.4)
        c = lerp_col((10, 17, 36), CYAN, a)
        d.rectangle([110, 230, 110 + self.tw + 40, 280], outline=c, width=3)
        d.text((130, 236), self.tag, font=self.tf, fill=c)
        y = 320
        for i, ln in enumerate(self.lines):
            p = ease((t - 0.25 - i * 0.18) / 0.5)
            d.text((110 - (1 - p) * 60, y), ln, font=self.f, fill=lerp_col((10, 17, 36), WHITE, p)); y += 120
        bar = ease((t - 0.8) / 0.6)
        d.rectangle([110, y + 10, 110 + 450 * bar, y + 20], fill=RED)
        y += 50
        for ln in self.sub:
            d.text((110, y), ln, font=self.sf, fill=lerp_col((10, 17, 36), GREY, ease((t - 1.1) / 0.6))); y += 58
        # narrator walks in, waves, then talks
        walk = ease(t / 1.6)
        x = lerp(2080, 1660, walk)
        ph = t * 9
        if walk < 1:
            figure(d, x, 990, 1.45, larm=(-25 * math.sin(ph), -10), rarm=(25 * math.sin(ph), 10),
                   lleg=28 * math.sin(ph), rleg=-28 * math.sin(ph), face=-1, accent=RED, bob=abs(math.sin(ph)) * 6)
        elif t < 3.2:
            figure(d, x, 990, 1.45, larm=(-15, -5), rarm=(150 + 18 * math.sin(t * 12), 25), face=-1,
                   mouth=talk(t), accent=RED)
        else:
            g = math.sin(t * 2.1)
            figure(d, x, 990, 1.45, larm=(-20, -8), rarm=(60 + 20 * g, 70), face=-1, mouth=talk(t), accent=RED,
                   bob=idle(t))
        return img


class BulletScene(Scene):
    BX0, BY0, BX1, BY1 = 70, 55, 1450, 965

    def __init__(self, sl, dur):
        super().__init__(sl, dur)
        self.base = base_frame(sl.get("caption", ""))
        d = ImageDraw.Draw(self.base)
        d.rounded_rectangle([self.BX0, self.BY0, self.BX1, self.BY1], radius=28, fill=BOARD, outline=BOARD_EDGE, width=4)
        self.tfont, _ = fit_font(d, sl["title"], "bold", 66, 1250)
        self.title = sl["title"]
        self.tw = d.textlength(self.title, font=self.tfont)
        y0 = 290
        for size in range(54, 32, -2):
            f = F("bold", size)
            lh, gap = int(size * 1.25), int(size * 0.95)
            wrapped = [wrap(d, b, f, 1180) for b in sl["bullets"]]
            total = sum(len(l) * lh for l in wrapped) + gap * (len(wrapped) - 1)
            if y0 + total <= self.BY1 - 45:
                break
        self.f, self.size, self.lh, self.wrapped = f, size, lh, wrapped
        y = y0 + max(0, (self.BY1 - 45 - y0 - total) // 2)
        self.ys = []
        for lines in wrapped:
            self.ys.append(y); y += len(lines) * lh + gap
        n = len(wrapped)
        start, span = 0.7, max(1.0, dur * 0.78 - 0.7)
        self.times = [start + i * span / n for i in range(n)]

    def draw(self, t):
        img = self.base.copy(); d = ImageDraw.Draw(img)
        p = ease(t / 0.45)
        d.text((125, 95), self.title, font=self.tfont, fill=lerp_col(BOARD, WHITE, p))
        d.rectangle([125, 185, 125 + self.tw * ease((t - 0.2) / 0.5), 193], fill=RED)
        cur = -1
        for i, (lines, y, t0) in enumerate(zip(self.wrapped, self.ys, self.times)):
            q = ease((t - t0) / 0.45)
            if q <= 0:
                continue
            cur = i
        for i, (lines, y, t0) in enumerate(zip(self.wrapped, self.ys, self.times)):
            q = ease((t - t0) / 0.45)
            if q <= 0:
                continue
            col = WHITE if i == cur else DIM
            col = lerp_col(BOARD, col, q)
            dx = (1 - q) * 50
            sq = int(self.size * 0.38)
            pulse = 1 + (0.25 * math.sin(t * 6) if i == cur else 0)
            sqs = sq * pulse
            cy = y + self.size * 0.62
            d.rectangle([140 - sqs / 2 + sq / 2 + dx, cy - sqs / 2, 140 + sqs / 2 + sq / 2 + dx, cy + sqs / 2],
                        fill=lerp_col(BOARD, CYAN if i == cur else GREY, q))
            yy = y
            for ln in lines:
                d.text((190 + dx, yy), ln, font=self.f, fill=col); yy += self.lh
        # narrator beside the board, pointing at the newest bullet
        x, feet, s = 1690, 990, 1.45
        shx, shy = x, feet - 215 * s
        if cur >= 0:
            ty = self.ys[cur] + self.size * 0.6
            since = t - self.times[cur]
            point = ease(since / 0.35) if since < 1.8 else ease((2.6 - since) / 0.5)
            a = aim(shx, shy, 1420, ty)
            larm = (lerp(-25, a, point), lerp(-10, 0, point))
        else:
            larm = (-25, -10)
        g = math.sin(t * 1.9)
        rarm = (35 + 25 * g, 55 + 20 * g)
        figure(d, x, feet, s, larm=larm, rarm=rarm, face=-1, mouth=talk(t), accent=RED, bob=idle(t))
        return img


class DebateScene(Scene):
    def __init__(self, db, dur):
        super().__init__(db, dur)
        self.base = base_frame(db.get("caption", ""))
        d = ImageDraw.Draw(self.base)
        f = F("bold", 72)
        d.text((110, 70), db["title"], font=f, fill=WHITE)
        tw = d.textlength(db["title"], font=f)
        d.rectangle([110, 165, 110 + min(tw, 1700), 173], fill=RED)
        self.cols = [(290, db["left_head"], db["left"], CYAN, (5, 10, 25)), (1000, db["right_head"], db["right"], RED, WHITE)]
        self.hf = F("bold", 36)
        for size in range(38, 28, -2):
            self.bf = F("bold", size)
            self.lh = int(size * 1.3)
            ok = True
            for _, _, items, _, _ in self.cols:
                y = 360
                for it in items:
                    y += len(wrap(d, it, self.bf, 570)) * self.lh + 30
                if y > 960:
                    ok = False
            if ok:
                break
        n = len(db["left"])
        half = dur * 0.5
        self.lt = [0.6 + i * (half - 1.2) / n for i in range(n)]
        self.rt = [half + 0.3 + i * (half - 1.5) / len(db["right"]) for i in range(len(db["right"]))]
        self.half = half

    def draw(self, t):
        img = self.base.copy(); d = ImageDraw.Draw(img)
        for ci, (x, head, items, col, hcol) in enumerate(self.cols):
            times = self.lt if ci == 0 else self.rt
            p = ease((t - (0.1 if ci == 0 else 0.35)) / 0.5)
            d.rectangle([x, 240, x + 630 * p, 304], fill=col)
            if p > 0.6:
                d.text((x + 20, 251), head, font=self.hf, fill=hcol)
            y = 360
            for it, t0 in zip(items, times):
                q = ease((t - t0) / 0.45)
                lines = wrap(d, it, self.bf, 570)
                if q > 0:
                    c = lerp_col((10, 17, 36), WHITE, q)
                    for i, ln in enumerate(lines):
                        d.text((x + 20 + (1 - q) * 30, y), ("• " if i == 0 else "   ") + ln, font=self.bf, fill=c)
                        y += self.lh
                    y += 30
                else:
                    y += len(lines) * self.lh + 30
        # podium speakers: left speaks first half, right second half
        for side, x, col in ((0, 165, CYAN), (1, 1780, RED)):
            speaking = (t < self.half) if side == 0 else (t >= self.half)
            face = 1 if side == 0 else -1
            g = math.sin(t * 2.4 + side)
            if speaking:
                arm_out = (90 * face * 0.0 + face * (70 + 25 * g), face * 40)
                larm, rarm = ((-20, -10), arm_out) if side == 0 else (arm_out, (20, 10))
            else:
                larm, rarm = (-18, -6), (18, 6)
            figure(d, x, 960, 1.15, col=col, larm=larm, rarm=rarm, face=face, mouth=talk(t, speaking),
                   bob=idle(t, 1 if speaking else 0.4))
            d.rounded_rectangle([x - 70, 880, x + 70, 965], radius=8, fill=(22, 32, 58), outline=col, width=4)
        return img


class ClosingScene(Scene):
    def __init__(self, c, dur):
        super().__init__(c, dur)
        self.base = base_frame(c.get("caption", ""))
        d = ImageDraw.Draw(self.base)
        self.f = F("black", 80)
        self.lines = wrap(d, c["question"], self.f, 1300)
        self.btn = F("bold", 44)
        self.bw1 = d.textlength("COMMENT BELOW", font=self.btn) + 70
        self.bw2 = d.textlength("SUBSCRIBE", font=self.btn) + 70
        self.pop = dur * 0.55

    def draw(self, t):
        img = self.base.copy(); d = ImageDraw.Draw(img)
        d.text((110, 150), "WHAT DO YOU THINK?", font=F("bold", 44), fill=lerp_col((10, 17, 36), CYAN, ease(t / 0.4)))
        d.rectangle([110, 215, 110 + 450 * ease((t - 0.2) / 0.5), 223], fill=RED)
        y = 280
        for i, ln in enumerate(self.lines):
            p = ease((t - 0.3 - i * 0.15) / 0.5)
            d.text((110 - (1 - p) * 50, y), ln, font=self.f, fill=lerp_col((10, 17, 36), WHITE, p)); y += 100
        by = y + 50
        x = 110
        for i, (label, col, bw) in enumerate((("COMMENT BELOW", CYAN, self.bw1), ("SUBSCRIBE", RED, self.bw2))):
            q = (t - self.pop - i * 0.25) / 0.35
            if q > 0:
                sc = min(1.0, q) + (0.12 * math.sin(min(q, 2) * math.pi) if q < 2 else 0)
                cx, cy = x + bw / 2, by + 40
                w2, h2 = bw / 2 * sc, 40 * sc
                d.rounded_rectangle([cx - w2, cy - h2, cx + w2, cy + h2], radius=14, fill=col)
                if sc > 0.8:
                    d.text((cx, cy), label, font=self.btn, fill=WHITE, anchor="mm")
            x += bw + 40
        # narrator: talks, then points at the buttons, then waves goodbye
        fx, feet, s = 1660, 990, 1.45
        shy = feet - 215 * s
        if t < self.pop:
            g = math.sin(t * 2)
            larm, rarm = (-30 - 20 * g, -40), (30 + 20 * g, 40)
        elif t < self.dur - 1.6:
            a = aim(fx, shy, 700, by + 40)
            k = ease((t - self.pop) / 0.4)
            larm, rarm = (lerp(-25, a, k), 0), (30, 30)
        else:
            larm, rarm = (-20, -8), (150 + 18 * math.sin(t * 12), 25)
        figure(d, fx, feet, s, larm=larm, rarm=rarm, face=-1, mouth=talk(t, t < self.dur - 1.2), accent=RED, bob=idle(t))
        return img


# ---------------------------------------------------------------- render
def render_scene(scene, wav, mp4, keyframe, fade_in=False, fade_out=False):
    tmp = mp4[:-4] + ".tmp.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", wav, "-af", "apad", "-t", f"{scene.dur:.3f}", "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "20", "-tune", "animation", "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "128k",
           "-ar", "44100", tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(round(scene.dur * FPS))
    black = Image.new("RGB", (W, H), (2, 4, 10))
    for i in range(n):
        t = i / FPS
        img = scene.draw(t)
        if fade_in and t < 0.5:
            img = Image.blend(black, img, t / 0.5)
        if fade_out and scene.dur - t < 0.6:
            img = Image.blend(black, img, max(0.0, (scene.dur - t) / 0.6))
        p.stdin.write(img.tobytes())
    p.stdin.close()
    if p.wait() != 0:
        sys.exit(f"ffmpeg failed for {mp4}")
    os.replace(tmp, mp4)
    scene.draw(max(0.0, scene.dur - (2.0 if isinstance(scene, ClosingScene) else 0.7))).save(keyframe)


def render_thumb(s, path):
    tw, th = 1280, 720
    img = background(tw, th)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 16, th], fill=CYAN)
    tag = s.get("tag", "POLITICS")
    tf = F("black", 40)
    w_ = d.textlength(tag, font=tf)
    d.rectangle([60, 50, 60 + w_ + 44, 112], fill=RED)
    d.text((82, 57), tag, font=tf, fill=WHITE)
    l1, l2 = s["thumb_line1"], s["thumb_line2"]
    size = 200
    while size > 60:
        f = F("black", size)
        if max(d.textlength(l1, font=f), d.textlength(l2, font=f)) <= 850:
            break
        size -= 4
    y = 150
    d.text((60, y), l1, font=f, fill=WHITE)
    d.text((60, y + int(size * 1.08)), l2, font=f, fill=RED)
    ybar = y + int(size * 2.2) + 30
    d.rectangle([60, ybar, 420, ybar + 14], fill=CYAN)
    draw_icon(d, s.get("thumb_icon", "ballot"), 760, 600, 62)
    fx, feet, sc = 1150, 700, 1.4
    a = aim(fx, feet - 215 * sc, 900, 330)
    figure(d, fx, feet, sc, larm=(a, 0), rarm=(15, 15), face=-1, mouth=0.8, accent=RED)
    img.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("--voice", required=True); ap.add_argument("--out", default="out")
    ap.add_argument("--suffix", default="", help="appended to the slug for the output filenames")
    a = ap.parse_args()
    s = json.load(open(a.script))
    os.makedirs(a.out, exist_ok=True)
    work = os.path.join(a.out, "work"); os.makedirs(work, exist_ok=True)
    items = [("title", s["title_narration"], lambda d: TitleScene(s, d))]
    for i, sl in enumerate(s["slides"]):
        items.append((f"s{i}", sl["narration"], lambda d, sl=sl: BulletScene(sl, d)))
    items.append(("debate", s["debate"]["narration"], lambda d: DebateScene(s["debate"], d)))
    items.append(("closing", s["closing"]["narration"], lambda d: ClosingScene(s["closing"], d)))
    segs = []
    for k, (name, narr, make) in enumerate(items):
        png, wav, mp4 = (os.path.join(work, name + ext) for ext in (".png", ".wav", ".mp4"))
        dur = tts(narr, a.voice, wav) + 0.9
        render_scene(make(dur), wav, mp4, png, fade_in=(k == 0), fade_out=(k == len(items) - 1))
        segs.append(mp4)
        print(f"  {name}: {dur:.1f}s", flush=True)
    lst = os.path.join(work, "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in segs))
    slug = s["slug"] + a.suffix
    out = os.path.join(a.out, slug + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    "-movflags", "+faststart", out], check=True)
    render_thumb(s, os.path.join(a.out, slug + "_thumb.png"))
    print(out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    main()
