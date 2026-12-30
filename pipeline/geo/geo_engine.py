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
def _load_borders():
    """Country outlines (Natural Earth 50m) as (lat, lon) radian arrays, drawn crisply at regional zooms."""
    try: g = json.load(open(f"{A}/ne_50m_admin_0_countries.geojson"))
    except Exception: return []
    rings = []
    for f in g["features"]:
        geo = f["geometry"]; polys = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
        for poly in polys:
            for r in poly:
                a_ = np.radians(np.array(r, np.float64))
                if len(a_) > 2:
                    la, lo = a_[:, 1], a_[:, 0]
                    v = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1)
                    c = v.mean(0); c /= np.linalg.norm(c)
                    rad = float(np.arccos(np.clip(v @ c, -1, 1)).max())
                    rings.append((la, lo, c, rad))
    return rings
BORDERS = _load_borders()

def draw_borders(d, lat0, lon0, R, alpha):
    p0, l0 = math.radians(lat0), math.radians(lon0)
    sp0, cp0 = math.sin(p0), math.cos(p0)
    cv = np.array([math.cos(p0) * math.cos(l0), math.cos(p0) * math.sin(l0), math.sin(p0)])
    view = min(math.pi / 2, math.hypot(W, H) * 0.6 / R)       # angular radius that can reach the screen
    for la, lo, c, rad in BORDERS:
        if math.acos(max(-1.0, min(1.0, float(c @ cv)))) - rad > view: continue
        cl = np.cos(la); dl = lo - l0
        cosc = sp0 * np.sin(la) + cp0 * cl * np.cos(dl)
        x = W / 2 + R * cl * np.sin(dl)
        y = H * 0.47 - R * (cp0 * np.sin(la) - sp0 * cl * np.cos(dl))
        vis = (cosc > 0) & (x > -200) & (x < W + 200) & (y > -200) & (y < H + 200)
        if not vis.any(): continue
        idx = np.flatnonzero(vis); runs = np.split(idx, np.flatnonzero(np.diff(idx) != 1) + 1)
        for rn in runs:
            if len(rn) > 1: d.line(list(zip(x[rn].tolist(), y[rn].tolist())), fill=(255, 255, 255, alpha), width=2)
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
    fx = (np.degrees(lon) + 180) % 360 / 360 * TW - 0.5
    fy = np.clip((90 - np.degrees(lat)) / 180 * TH - 0.5, 0, TH - 1.001)
    x0 = np.floor(fx).astype(np.int32); y0 = np.floor(fy).astype(np.int32)
    wx = (fx - x0)[..., None]; wy = (fy - y0)[..., None]
    x0 %= TW; x1 = (x0 + 1) % TW; y1 = np.minimum(y0 + 1, TH - 1)
    img = ((TEX[y0, x0] * (1 - wx) + TEX[y0, x1] * wx) * (1 - wy) +
           (TEX[y1, x0] * (1 - wx) + TEX[y1, x1] * wx) * wy).astype(np.float32)
    ids = IDS[np.clip(np.rint(fy).astype(np.int32), 0, TH - 1), np.rint(fx).astype(np.int32) % TW]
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
    if voice == "chatterbox" or voice.startswith("chatterbox:"):   # chatterbox[:<ref.wav>]  (free, Resemble AI, MIT)
        from chatterbox.tts import ChatterboxTTS
        ref = voice.split(":", 1)[1] if ":" in voice else None
        if _voice is None: _voice = ChatterboxTTS.from_pretrained(device="cpu")
        kw = {"exaggeration": float(os.environ.get("CB_EXAG", "0.5")), "cfg_weight": float(os.environ.get("CB_CFG", "0.5"))}
        if ref: kw["audio_prompt_path"] = ref
        wav = _voice.generate(text, **kw).squeeze().cpu().numpy().astype(np.float32)
        sr = _voice.sr
        if abs(speed - 1.0) > 1e-3:                  # tempo change without pitch shift
            p = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "pipe:0",
                                "-filter:a", f"atempo={speed}", "-f", "f32le", "-ar", str(sr), "-ac", "1", "pipe:1"],
                               input=wav.tobytes(), capture_output=True, check=True)
            wav = np.frombuffer(p.stdout, np.float32)
        x = np.linspace(0, len(wav) - 1, int(len(wav) * SR / sr))
        return np.interp(x, np.arange(len(wav)), wav).astype(np.float32)
    if voice.startswith("kokoro:"):                 # kokoro:<model_dir>:<voice_name>  (free, natural voice)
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
    V4 = S.get("format") == "v4"                      # v4: opens on the map, no globe intro, no logo outro, ends on the question
    if V4:
        first = dict(S["open"]); last_ = {**{q: first[q] for q in ("country", "place", "lat", "lon", "zoom", "hl")}, **S["close"]}
        stories = [first] + stories + [last_]
    # ---- narration timeline ----
    segs = [("story", s["text"]) for s in stories] if V4 else [("intro", S["intro"])] + [("story", s["text"]) for s in stories] + \
           ([("take", S["take"])] if S.get("take") else []) + [("outro", S["outro"])]
    cache = os.path.join(a.out, S["slug"] + "_narr.npz")
    if os.path.exists(cache):
        z = np.load(cache, allow_pickle=True); clips = list(z["clips"])
    else:
        say = S.get("say", {})                       # optional {"Written": "spoken"} pronunciation fixes, TTS only (captions keep the written form)
        def _say(x):
            for k, v in say.items(): x = x.replace(k, v)
            return x
        clips = [tts(_say(clean(t)), a.voice, a.speed) for _, t in segs]
        np.savez(cache, clips=np.array(clips, dtype=object))
    lead = {"intro": 0.3, "story": 0.28 if V4 else 0.45, "take": 0.5, "outro": 0.4}
    t, seg_t, words = 0.0, [], []
    for (kind, text), c in zip(segs, clips):
        st = t + (0.05 if V4 and not seg_t else lead[kind]); d = len(c) / SR
        seg_t.append((t, st, st + d))
        ws = words_with_keys(text); tot = sum(len(w) + 1 for w, _ in ws); u = st
        for w, k in ws:
            dw = d * (len(w) + 1) / tot; words.append((u, u + dw, w, k)); u += dw
        t = st + d + (0.05 if V4 else 0.12)
    total = math.ceil((t + (0.15 if V4 else 1.2)) * FPS) / FPS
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
    story_start = [seg_t[i + (0 if V4 else 1)][0] for i in range(len(stories))]
    outro_start = total + 1 if V4 else seg_t[-1][0]
    take_start = seg_t[-2][0] if S.get("take") else outro_start
    FLY = 0.8 if V4 else 1.15
    def fly(k): return 0.1 if V4 and k == 0 else FLY
    def pose(k, tt):                                  # v4 camera while a beat holds: push in, then glide to optional cam2
        s_ = stories[k]; t0 = story_start[k]; t1 = story_start[k + 1] if k + 1 < len(stories) else total
        u = max(0.0, tt - t0); z = s_["zoom"] * (1 + 0.03 * u); ll = (s_["lat"], s_["lon"])
        if k == 0: z *= 0.6 + 0.4 * eo(u / 0.9)
        if s_.get("cam2"):
            c2 = s_["cam2"]; q = eio((tt - (t0 + 0.4 * (t1 - t0))) / 1.4)
            ll = slerp_ll(ll, (c2["lat"], c2["lon"]), q); z = z ** (1 - q) * (c2["zoom"] * (1 + 0.03 * u)) ** q
        return ll, z
    def camera(tt):
        if V4:
            k = max(i for i in range(len(stories)) if tt >= story_start[i])
            b_, zb = pose(k, tt)
            if k == 0 or tt - story_start[k] >= FLY: return b_, zb
            a_, za = pose(k - 1, story_start[k]); p = eio((tt - story_start[k]) / FLY)
            dist = math.degrees(math.acos(max(-1, min(1, float(vec(*a_) @ vec(*b_))))))
            return slerp_ll(a_, b_, p), (za ** (1 - p) * zb ** p) * (1 - min(0.75, dist / 70) * math.sin(math.pi * p))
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
    cards = [card_layer(s) if s.get("card") else None for s in stories]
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
    tag = tl(S.get("tagline", "THE LAST 24 HOURS IN 90 SECONDS"), F("bold", 34), GREY, 3)
    years = {k_: tl(s_["year"], F("black", 150), (255, 214, 64), 8) for k_, s_ in enumerate(stories) if s_.get("year")}
    def small_label(txt):
        f_ = F("black", 26); tw_ = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(txt, font=f_)
        im_ = Image.new("RGBA", (int(tw_) + 32, 46), (0, 0, 0, 0)); dd_ = ImageDraw.Draw(im_)
        dd_.rounded_rectangle([0, 0, im_.width - 1, 45], radius=10, fill=(12, 14, 20, 225), outline=(255, 255, 255, 200), width=2)
        dd_.text((16, 8), txt, font=f_, fill=WHITE); return im_
    def measure_label(txt):
        f_ = F("black", 34); tw_ = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(txt, font=f_)
        im_ = Image.new("RGBA", (int(tw_) + 40, 60), (0, 0, 0, 0)); dd_ = ImageDraw.Draw(im_)
        dd_.rounded_rectangle([0, 0, im_.width - 1, 59], radius=12, fill=(255, 214, 64, 245))
        dd_.text((20, 10), txt, font=f_, fill=(15, 15, 20)); return im_
    cf = F("black", 78 if V4 else 70)
    subchip = Image.new("RGBA", (640, 84), (0, 0, 0, 0)); sd_ = ImageDraw.Draw(subchip)
    sd_.rounded_rectangle([0, 0, 639, 83], radius=42, fill=RED + (245,))
    sd_.text((320, 42), "SUBSCRIBE  ·  NEW MAP DAILY", font=F("black", 32), fill=WHITE, anchor="mm")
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
        i = int((story_start[k] + fly(k) + 0.05) * SR); p_ = pop(); sfx[i:i + len(p_)] += p_[: len(sfx) - i]
    frames = range(nf) if not want else sorted(want)
    for fi in frames:
        tt = fi / FPS
        (la0, lo0), R = camera(tt)
        k = max([i for i in range(len(stories)) if tt >= story_start[i]], default=-1)
        in_outro = tt >= outro_start
        hl = []
        if 0 <= k and not in_outro:
            fade = eo((tt - story_start[k] - fly(k) * 0.6) / 0.5)
            hl = [(c, COL[col], 0.5 * fade) for c, col in stories[k]["hl"]]
        frame = render_globe(la0, lo0, R, hl)
        d = ImageDraw.Draw(frame)
        if R >= 1400 and BORDERS: draw_borders(d, la0, lo0, R, int(min(150, (R - 1400) / 6 + 60)))
        if 0 <= k and not in_outro:
            s_ = stories[k]; t_in = tt - story_start[k] - fly(k)
            for m_ in s_.get("measure", []):
                mp = eo((t_in - 0.2) / 0.8)
                if mp <= 0: continue
                (ya, xa), (yb, xb) = m_["a"], m_["b"]
                pa = project(ya, xa, la0, lo0, R); pb = project(yb, xb, la0, lo0, R)
                if not (pa[2] and pb[2]): continue
                ex, ey = pa[0] + (pb[0] - pa[0]) * mp, pa[1] + (pb[1] - pa[1]) * mp
                n_ = max(2, int(math.hypot(ex - pa[0], ey - pa[1]) / 22))
                for i_ in range(n_):
                    if i_ % 2: continue
                    u0, u1 = i_ / n_, min(1, (i_ + 1) / n_)
                    d.line([(pa[0] + (ex - pa[0]) * u0, pa[1] + (ey - pa[1]) * u0), (pa[0] + (ex - pa[0]) * u1, pa[1] + (ey - pa[1]) * u1)], fill=(255, 214, 64, 255), width=8)
                for (qx, qy) in [(pa[0], pa[1])] + ([(pb[0], pb[1])] if mp >= 1 else []):
                    d.ellipse([qx - 11, qy - 11, qx + 11, qy + 11], fill=(255, 214, 64, 255), outline=(15, 15, 20, 255), width=3)
                if mp >= 1 and m_.get("label"):
                    lb = measure_label(m_["label"]); lp = eo((t_in - 1.0) / 0.3)
                    mx_ = min(max(20, (pa[0] + pb[0]) / 2 - lb.width / 2), W - 20 - lb.width)
                    frame.alpha_composite(opac(lb, lp), (int(mx_), int(max(pa[1], pb[1]) + 34)))
            for i_, pn in enumerate(s_.get("pins", [])):
                pp_ = eo((t_in - 0.4 - 0.5 * i_) / 0.3)
                px_, py_, pv = project(pn[0], pn[1], la0, lo0, R)
                if pp_ <= 0 or not pv: continue
                d.ellipse([px_ - 12, py_ - 12, px_ + 12, py_ + 12], fill=WHITE, outline=(15, 15, 20, 255), width=4)
                if len(pn) > 2 and pn[2]:
                    lb = small_label(pn[2]); lx_ = min(max(20, px_ - lb.width / 2), W - 20 - lb.width)
                    frame.alpha_composite(opac(lb, pp_), (int(lx_), int(py_ + 22)))
            if k in years:
                yp = eo((t_in + 0.6) / 0.3) * (1 - eo((tt - ((story_start[k + 1] if k + 1 < len(stories) else take_start) - 0.3)) / 0.3))
                yl = years[k]; frame.alpha_composite(opac(yl, yp), (int((W - yl.width) / 2), 420))
        # route arcs: completed (faint) + current (drawn during flight)
        for j in range(1, len(stories) if S.get("arcs", True) else 1):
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
            pp = eo((tt - story_start[k] - fly(k) + 0.1) / 0.35)
            if vis and pp > 0:
                pulse = 1 + 0.35 * (0.5 + 0.5 * math.sin(tt * 6))
                rr = 16 * pp
                d.ellipse([x - rr * 2.2 * pulse, y - rr * 2.2 * pulse, x + rr * 2.2 * pulse, y + rr * 2.2 * pulse], outline=(232, 38, 48, 150), width=4)
                d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=RED, outline=WHITE, width=4)
                lab = opac(labels[k], pp)
                lx = min(max(30, x - lab.width / 2), W - 30 - lab.width)
                frame.alpha_composite(lab, (int(lx), int(y - 100)))
            # news card
            cp = eo((tt - story_start[k] - fly(k) - 0.05) / 0.35)
            nxt = story_start[k + 1] if k + 1 < len(stories) else take_start
            co = 1 - eo((tt - (nxt - 0.25)) / 0.25)
            if cp > 0 and cards[k] is not None:
                c = cards[k]; sc = 0.9 + 0.1 * cp
                cl = c.resize((int(c.width * sc), int(c.height * sc)), Image.BILINEAR) if sc < 0.999 else c
                frame.alpha_composite(opac(cl, cp * co), (int((W - cl.width) / 2), int(1190 + (1 - cp) * 40)))
        # intro title
        if V4 and tt < story_start[1] + 0.3:          # hook card is readable on the very first frame
            op = 1 - eo((tt - story_start[1]) / 0.3); gr = 1 + 0.18 * (1 - eo(tt / 0.35)); y0 = 200
            for im_ in (t1, t3):
                g_ = im_.resize((int(im_.width * gr), int(im_.height * gr)), Image.BILINEAR)
                g_ = g_ if g_.width <= W else im_
                frame.alpha_composite(opac(g_, op), (int((W - g_.width) / 2), y0)); y0 += im_.height + 8
        if V4 and S.get("subscribe_beat") and k == S["subscribe_beat"]:
            u = tt - story_start[k + 1] + 3.0; q = eo(u / 0.3) * (1 - eo((u - 2.7) / 0.3))
            if q > 0: frame.alpha_composite(opac(subchip, q), (int((W - subchip.width) / 2), 1500))
        if not V4 and tt < story_start[0] + 0.6:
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
                        frame.alpha_composite(pr, (int(x), int((530 if V4 and tt < story_start[1] else 300) - pr.height / 2)))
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
