#!/usr/bin/env python3
"""DonBrer GeoPolitics daily Short: 'The last 24 hours in geopolitics' on a flying 3D globe.

python3 geo_engine.py script.json --voice VOICE.onnx --out OUTDIR
"""
import argparse, json, math, os, re, subprocess, sys, wave, io
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "assets")
W, H, FPS = 1080, 1920, 30
GW, GH = 720, 1280            # globe render size (upscaled to W,H)
SR = 22050
RED, BLUE, WHITE, GREY = (232, 38, 48), (46, 118, 235), (255, 255, 255), (165, 172, 185)
COL = {"red": RED, "blue": BLUE}

def font_path(weight):
    for d in [os.path.join(HERE, "fonts"), "/usr/share/fonts/opentype/inter", "/usr/share/fonts/truetype/inter"]:
        for n in {"black": ["Inter-Black.otf", "Inter-ExtraBold.otf"], "bold": ["Inter-Bold.otf"], "semibold": ["Inter-SemiBold.otf"],
                  "regular": ["Inter-Regular.otf"]}[weight]:
            p = os.path.join(d, n)
            if os.path.exists(p): return p
    sys.exit("Inter font missing")
_f = {}
def F(w, s):
    if (w, s) not in _f: _f[(w, s)] = ImageFont.truetype(font_path(w), s)
    return _f[(w, s)]

def eo(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def eio(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)

# ---------------- globe ----------------
TEX = np.load(f"{A}/tex.npy"); IDS = np.load(f"{A}/ids.npy"); CODES = json.load(open(f"{A}/codes.json"))
TH, TW = IDS.shape
yy, xx = np.mgrid[0:GH, 0:GW].astype(np.float32)

def vec(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])

def slerp_ll(a, b, t):
    va, vb = vec(*a), vec(*b)
    d = math.acos(max(-1, min(1, float(va @ vb))))
    if d < 1e-6: return a
    v = (math.sin((1 - t) * d) * va + math.sin(t * d) * vb) / math.sin(d)
    return (math.degrees(math.asin(v[2])), math.degrees(math.atan2(v[1], v[0])))

def render_globe(lat0, lon0, R, hl):
    """Orthographic globe. R = globe radius in final-frame pixels."""
    r = R * GW / W
    cx, cy = GW / 2, GH * 0.47
    X = (xx - cx) / r; Y = (cy - yy) / r
    rho2 = X * X + Y * Y
    inside = rho2 <= 1
    Z = np.sqrt(np.clip(1 - rho2, 0, 1))
    p0, l0 = math.radians(lat0), math.radians(lon0)
    lat = np.arcsin(np.clip(Z * math.sin(p0) + Y * math.cos(p0), -1, 1))
    lon = l0 + np.arctan2(X, Z * math.cos(p0) - Y * math.sin(p0))
    tx = ((np.degrees(lon) + 180) % 360 / 360 * TW).astype(np.int32) % TW
    ty = np.clip(((90 - np.degrees(lat)) / 180 * TH).astype(np.int32), 0, TH - 1)
    img = TEX[ty, tx].astype(np.float32)
    ids = IDS[ty, tx]
    for code, col, a in hl:
        if code not in CODES: continue
        m = (ids == CODES.index(code))[..., None]
        img = np.where(m, img * (1 - a) + np.array(col, np.float32) * a, img)
    shade = (0.45 + 0.55 * Z)[..., None]
    img = img * shade
    # space background + atmosphere halo
    rho = np.sqrt(rho2)
    bg = np.zeros((GH, GW, 3), np.float32) + np.array([4, 7, 14], np.float32)
    halo = np.clip(1 - (rho - 1) / 0.08, 0, 1) * (rho > 1)
    bg += halo[..., None] * np.array([40, 90, 160], np.float32) * 0.55
    out = np.where(inside[..., None], img, bg)
    # vignette
    vx = (xx / GW - 0.5); vy = (yy / GH - 0.5)
    out *= (1 - 0.55 * (vx * vx + vy * vy) * 2.2)[..., None]
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return im.convert("RGBA")

def project(lat, lon, lat0, lon0, R):
    p, l, p0, l0 = map(math.radians, (lat, lon, lat0, lon0))
    cosc = math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l - l0)
    x = W / 2 + R * math.cos(p) * math.sin(l - l0)
    y = H * 0.47 - R * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l - l0))
    return x, y, cosc >= 0

# ---------------- audio ----------------
_voice = None
def tts(text, voice, speed):
    global _voice
    if voice.startswith("kokoro:"):                  # kokoro:<model_dir>:<voice_name>  (free, natural voice)
        from kokoro_onnx import Kokoro
        _, d, name = voice.split(":", 2)
        if _voice is None: _voice = Kokoro(os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin"))
        lang = "en-gb" if name.startswith("b") else "en-us"
        samples, sr = _voice.create(text, voice=name, speed=speed, lang=lang)
        samples = np.asarray(samples, np.float32)
        x = np.linspace(0, len(samples) - 1, int(len(samples) * SR / sr))
        return np.interp(x, np.arange(len(samples)), samples).astype(np.float32)
    from piper import PiperVoice, SynthesisConfig
    if _voice is None: _voice = PiperVoice.load(voice)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        _voice.synthesize_wav(text, wf, syn_config=SynthesisConfig(length_scale=speed))
    buf.seek(0)
    with wave.open(buf) as wf:
        return np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768

def clean(t): return t.replace("*", "")

def words_with_keys(text):
    out, key = [], False
    for tok in text.split():
        st = tok.startswith("*"); en = tok.rstrip(".,?!:;'’s").endswith("*") or tok.endswith("*")
        k = key or st
        out.append((tok.replace("*", ""), k))
        if st and not en: key = True
        if en: key = False
    return out

def music(seconds, bpm=104):
    t = np.arange(int(seconds * SR)) / SR
    out = np.zeros_like(t)
    # drone: A1 + E2, slow swell
    for f, g in [(55, 0.5), (82.4, 0.3), (110, 0.15)]:
        out += g * np.sin(2 * np.pi * f * t) * (0.7 + 0.3 * np.sin(2 * np.pi * t / 8))
    # soft kick on each beat (low thump, no high tones)
    beat = 60 / bpm
    kl = int(0.18 * SR); kt = np.arange(kl) / SR
    kick = np.sin(2 * np.pi * (45 + 80 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 18)
    for b in np.arange(0, seconds, beat):
        i = int(b * SR); out[i:i + kl] += kick[: len(out) - i] * 0.9
    return (out / np.abs(out).max() * 0.5).astype(np.float32)

def whoosh(d=0.7):
    n = int(d * SR); rng = np.random.default_rng(7)
    x = rng.standard_normal(n)
    # crude band-limited sweep: moving average with changing window
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    y = np.convolve(x, np.ones(24) / 24, "same") * env
    return (y / np.abs(y).max() * 0.35).astype(np.float32)

def pop():
    n = int(0.06 * SR); kt = np.arange(n) / SR
    return (np.sin(2 * np.pi * 180 * kt) * np.exp(-kt * 70) * 0.35).astype(np.float32)

def write_wav(p, a):
    with wave.open(p, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())

# ---------------- text layers ----------------
def tl(text, font, fill, stroke=0):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bb = d.textbbox((0, 0), text, font=font, stroke_width=stroke)
    im = Image.new("RGBA", (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - bb[0], 2 - bb[1]), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    return im

def wrap(text, font, maxw):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1))); lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else: lines.append(cur); cur = w
    return lines + [cur]

def opac(im, a):
    if a >= 1: return im
    r, g, b, al = im.split(); return Image.merge("RGBA", (r, g, b, al.point(lambda v: int(v * a))))

def card_layer(story):
    f = F("bold", 44); lines = wrap(story["card"], f, 860)
    h = 70 + len(lines) * 56 + 30
    im = Image.new("RGBA", (960, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 959, h - 1], radius=26, fill=(12, 14, 20, 236), outline=(60, 66, 80, 255), width=2)
    d.rectangle([0, 26, 10, h - 26], fill=RED)
    d.text((44, 24), story["country"], font=F("black", 30), fill=RED)
    tw = d.textlength(story["country"], font=F("black", 30))
    d.text((44 + tw + 18, 28), "·  " + story["sources"].upper(), font=F("semibold", 24), fill=GREY)
    for i, l in enumerate(lines): d.text((44, 74 + i * 56), l, font=f, fill=WHITE)
    return im

def pin_label(text):
    f = F("black", 30); d = ImageDraw.Draw(Image.new("RGBA", (1, 1))); tw = d.textlength(text, font=f)
    im = Image.new("RGBA", (int(tw) + 44, 58), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle([0, 0, im.width - 1, 57], radius=12, fill=(232, 38, 48, 240))
    dd.text((22, 10), text, font=f, fill=WHITE)
    return im

# ---------------- main ----------------
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("script"); ap.add_argument("--voice", required=True)
    ap.add_argument("--out", default="out"); ap.add_argument("--speed", type=float, default=0.8)
    ap.add_argument("--preview", default="")
    a = ap.parse_args()
    S = json.load(open(a.script)); os.makedirs(a.out, exist_ok=True)
    stories = S["stories"]
    # ---- narration timeline ----
    segs = [("intro", S["intro"])] + [("story", s["text"]) for s in stories] + \
           ([("take", S["take"])] if S.get("take") else []) + [("outro", S["outro"])]
    cache = os.path.join(a.out, S["slug"] + "_narr.npz")
    if os.path.exists(cache):
        z = np.load(cache, allow_pickle=True); clips = list(z["clips"])
    else:
        clips = [tts(clean(t), a.voice, a.speed) for _, t in segs]
        np.savez(cache, clips=np.array(clips, dtype=object))
    lead = {"intro": 0.3, "story": 0.45, "take": 0.5, "outro": 0.4}
    t, seg_t, words = 0.0, [], []
    for (kind, text), c in zip(segs, clips):
        st = t + lead[kind]; d = len(c) / SR
        seg_t.append((t, st, st + d))
        ws = words_with_keys(text); tot = sum(len(w) + 1 for w, _ in ws); u = st
        for w, k in ws:
            dw = d * (len(w) + 1) / tot; words.append((u, u + dw, w, k)); u += dw
        t = st + d + 0.12
    total = math.ceil((t + 1.2) * FPS) / FPS
    print("starts", [round(x[0],1) for x in seg_t], "total", round(total,1))
    voice = np.zeros(int(total * SR) + SR, np.float32)
    for (s0, st, en), c in zip(seg_t, clips): i = int(st * SR); voice[i:i + len(c)] += c
    voice = voice[: int(total * SR)]
    # caption groups (<=3 words, break on punctuation)
    groups, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) == 3 or w[2][-1] in ".,?!:;": groups.append(cur); cur = []
    if cur: groups.append(cur)
    # ---- camera keyframes ----
    START = (20.0, -40.0)
    cam_ll = [START] + [(s["lat"], s["lon"]) for s in stories]
    story_start = [seg_t[i + 1][0] for i in range(len(stories))]
    outro_start = seg_t[-1][0]
    take_start = seg_t[-2][0] if S.get("take") else outro_start
    FLY = 1.15
    def camera(tt):
        if tt < story_start[0]:                      # intro: zoom from space to first story
            p = eio(tt / story_start[0])
            ll = slerp_ll(START, cam_ll[1], eio(max(0, (tt - 0.3) / (story_start[0] - 0.3))))
            R = 380 * (stories[0]["zoom"] / 380) ** p
            return ll, R
        if tt >= outro_start:                         # outro: pull back and spin
            p = eio((tt - outro_start) / 1.6)
            last = cam_ll[-1]
            R = stories[-1]["zoom"] * (420 / stories[-1]["zoom"]) ** p
            return (last[0] * (1 - p) + 15 * p, last[1] - 25 * max(0, tt - outro_start)), R
        k = max(i for i in range(len(stories)) if tt >= story_start[i])
        if k == 0 or tt - story_start[k] >= FLY:
            drift = 1 + 0.018 * max(0, tt - story_start[k] - (FLY if k else 0))
            return cam_ll[k + 1], stories[k]["zoom"] * drift
        p = eio((tt - story_start[k]) / FLY)
        a_, b_ = cam_ll[k], cam_ll[k + 1]
        za = stories[k - 1]["zoom"] * (1 + 0.018 * max(0, story_start[k] - story_start[k - 1] - (FLY if k > 1 else 0)))
        zb = stories[k]["zoom"]
        dist = math.degrees(math.acos(max(-1, min(1, float(vec(*a_) @ vec(*b_))))))
        dip = min(0.75, dist / 70)                    # zoom out more for long flights
        R = (za ** (1 - p) * zb ** p) * (1 - dip * math.sin(math.pi * p))
        return slerp_ll(a_, b_, p), R
    # ---- static layers ----
    cards = [card_layer(s) for s in stories]
    labels = [pin_label(s["place"]) for s in stories]
    hook = S.get("hook")                             # [white line, red line] shown instead of the generic title
    if hook:
        def fit(txt, col):
            for sz in range(84, 40, -4):
                im = tl(txt, F("black", sz), col, 6)
                if im.width <= 1000: return im
            return im
        t1 = fit(hook[0], WHITE); t2 = Image.new("RGBA", (1, 1), (0, 0, 0, 0)); t3 = fit(hook[1], RED)
    else:
        t1 = tl("THE LAST ", F("black", 84), WHITE, 6); t2 = tl("24 HOURS", F("black", 84), RED, 6)
        t3 = tl("IN GEOPOLITICS", F("black", 84), WHITE, 6)
    datel = tl(f"DAILY GEOPOLITICS  ·  {S['date']}", F("bold", 26), GREY, 3)
    b1 = tl(S["brand"][0], F("black", 120), WHITE, 6); b2 = tl(S["brand"][1], F("black", 120), RED, 6)
    tag = tl("THE LAST 24 HOURS IN 90 SECONDS", F("bold", 34), GREY, 3)
    cf = F("black", 70)
    # ---- render ----
    nf = int(total * FPS)
    want = None
    if a.preview: want = {int(float(x) * FPS) for x in a.preview.split(",")}
    path = os.path.join(a.out, S["slug"] + "_video.mp4")
    enc = None if want else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                 "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", path],
                stdin=subprocess.PIPE)
    sfx = np.zeros_like(voice)
    for k in range(1, len(stories)):
        i = int(story_start[k] * SR); w_ = whoosh(); sfx[i:i + len(w_)] += w_[: len(sfx) - i]
    i = int(0.1 * SR); w_ = whoosh(1.4); sfx[i:i + len(w_)] += w_
    i = int(outro_start * SR); w_ = whoosh(1.0); sfx[i:i + len(w_)] += w_[: len(sfx) - i]
    for k in range(len(stories)):
        i = int((story_start[k] + FLY + 0.05) * SR); p_ = pop(); sfx[i:i + len(p_)] += p_[: len(sfx) - i]
    frames = range(nf) if not want else sorted(want)
    for fi in frames:
        tt = fi / FPS
        (la0, lo0), R = camera(tt)
        k = max([i for i in range(len(stories)) if tt >= story_start[i]], default=-1)
        in_outro = tt >= outro_start
        hl = []
        if 0 <= k and not in_outro:
            fade = eo((tt - story_start[k] - FLY * 0.6) / 0.5)
            hl = [(c, COL[col], 0.5 * fade) for c, col in stories[k]["hl"]]
        frame = render_globe(la0, lo0, R, hl)
        d = ImageDraw.Draw(frame)
        # route arcs: completed (faint) + current (drawn during flight)
        for j in range(1, len(stories)):
            if story_start[j] > tt or in_outro: break
            prog = 1 if j < k else eo((tt - story_start[j]) / FLY)
            pts = []
            for s in np.linspace(0, prog, 40):
                lat, lon = slerp_ll(cam_ll[j], cam_ll[j + 1], s)
                x, y, vis = project(lat, lon, la0, lo0, R)
                if vis: pts.append((x, y))
            if len(pts) > 1:
                d.line(pts, fill=(232, 38, 48, 255 if j == k else 110), width=7 if j == k else 4, joint="curve")
        # pin + label
        if 0 <= k and not in_outro:
            s = stories[k]; x, y, vis = project(s["lat"], s["lon"], la0, lo0, R)
            pp = eo((tt - story_start[k] - FLY + 0.1) / 0.35)
            if vis and pp > 0:
                pulse = 1 + 0.35 * (0.5 + 0.5 * math.sin(tt * 6))
                rr = 16 * pp
                d.ellipse([x - rr * 2.2 * pulse, y - rr * 2.2 * pulse, x + rr * 2.2 * pulse, y + rr * 2.2 * pulse], outline=(232, 38, 48, 150), width=4)
                d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=RED, outline=WHITE, width=4)
                lab = opac(labels[k], pp)
                lx = min(max(30, x - lab.width / 2), W - 30 - lab.width)
                frame.alpha_composite(lab, (int(lx), int(y - 100)))
            # news card
            cp = eo((tt - story_start[k] - FLY - 0.05) / 0.35)
            nxt = story_start[k + 1] if k + 1 < len(stories) else take_start
            co = 1 - eo((tt - (nxt - 0.25)) / 0.25)
            if cp > 0:
                c = cards[k]; sc = 0.9 + 0.1 * cp
                cl = c.resize((int(c.width * sc), int(c.height * sc)), Image.BILINEAR) if sc < 0.999 else c
                frame.alpha_composite(opac(cl, cp * co), (int((W - cl.width) / 2), int(1190 + (1 - cp) * 40)))
        # intro title
        if tt < story_start[0] + 0.6:
            op = eo(tt / 0.35) * (1 - eo((tt - story_start[0]) / 0.5))
            y0 = 230
            row = Image.new("RGBA", (t1.width + t2.width, max(t1.height, t2.height)), (0, 0, 0, 0))
            row.alpha_composite(t1, (0, 0)); row.alpha_composite(t2, (t1.width, 0))
            frame.alpha_composite(opac(row, op), (int((W - row.width) / 2), y0))
            frame.alpha_composite(opac(t3, op), (int((W - t3.width) / 2), y0 + row.height + 8))
            frame.alpha_composite(opac(datel, op), (int((W - datel.width) / 2), y0 + row.height + t3.height + 36))
        # captions (top third) with red keywords
        if story_start[0] - 0.1 <= tt < outro_start:
            for g in groups:
                if g[0][0] <= tt < g[-1][1] + 0.06:
                    parts = [(tl(w, cf, RED if kk else WHITE, 7)) for _, _, w, kk in g]
                    sp = 22; tw = sum(p.width for p in parts) + sp * (len(parts) - 1)
                    scale = min(1, 990 / tw)
                    x = (W - tw * scale) / 2; pop_ = eo((tt - g[0][0]) / 0.1)
                    for p in parts:
                        pr = p.resize((int(p.width * scale * (0.92 + 0.08 * pop_)), int(p.height * scale * (0.92 + 0.08 * pop_))), Image.BILINEAR)
                        frame.alpha_composite(pr, (int(x), int(300 - pr.height / 2)))
                        x += (p.width + sp) * scale
                    break
        # outro brand + follow button
        if in_outro:
            p = eo((tt - outro_start - 0.3) / 0.5)
            frame.alpha_composite(opac(b1, p), (int((W - b1.width) / 2), 260))
            frame.alpha_composite(opac(b2, p), (int((W - b2.width) / 2), 260 + b1.height + 4))
            frame.alpha_composite(opac(tag, p), (int((W - tag.width) / 2), 270 + b1.height + b2.height + 26))
            q = eo((tt - outro_start - 0.7) / 0.4)
            if q > 0:
                cw, ch = 760, 150
                c = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); cd = ImageDraw.Draw(c)
                cd.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=28, fill=(250, 250, 252, 245))
                cd.ellipse([24, 25, 124, 125], fill=(10, 20, 40)); cd.ellipse([40, 41, 108, 109], outline=(46, 118, 235), width=6)
                cd.line([(40, 75), (108, 75)], fill=(46, 118, 235), width=4); cd.arc([56, 41, 92, 109], 0, 360, fill=(46, 118, 235), width=4)
                cd.text((146, 36), S["handle"], font=F("bold", 34), fill=(15, 15, 20))
                cd.text((146, 82), "Daily geopolitics", font=F("regular", 26), fill=(110, 110, 120))
                clicked = tt > outro_start + 1.9
                bl = "Following" if clicked else "Follow"
                bw = 190
                cd.rounded_rectangle([cw - bw - 28, 45, cw - 28, 105], radius=30, fill=(220, 222, 228) if clicked else RED)
                cd.text((cw - 28 - bw / 2, 75), bl, font=F("bold", 30), fill=(30, 30, 36) if clicked else WHITE, anchor="mm")
                frame.alpha_composite(opac(c, q), (int((W - cw) / 2), int(1250 + (1 - q) * 40)))
        if want:
            frame.convert("RGB").save(os.path.join(a.out, f"prev_{fi:05d}.jpg"), quality=85)
        else:
            enc.stdin.write(frame.tobytes())
    if want: return
    enc.stdin.close(); enc.wait()
    write_wav(os.path.join(a.out, "voice.wav"), voice)
    mus = music(total + 1)[: len(voice)]
    write_wav(os.path.join(a.out, "music.wav"), mus)
    write_wav(os.path.join(a.out, "sfx.wav"), sfx)
    final = os.path.join(a.out, S["slug"] + ".mp4")
    fc = ("[1:a]highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,asplit=2[v1][vsc];"
          "[2:a]volume=0.16[m];[m][vsc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[md];"
          "[3:a]volume=0.5[s];[v1][md][s]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-i", os.path.join(a.out, "voice.wav"),
                    "-i", os.path.join(a.out, "music.wav"), "-i", os.path.join(a.out, "sfx.wav"), "-filter_complex", fc,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-shortest", final], check=True)
    print(final, round(total, 1), "s")

if __name__ == "__main__":
    main()
