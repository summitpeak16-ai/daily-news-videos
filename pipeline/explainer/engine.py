#!/usr/bin/env python3
"""Animated history-explainer renderer (TED-Ed-like) for the daily political briefing.

Usage:
  python3 pipeline/explainer/engine.py scripts/DATE.json --voice kokoro:/home/claude/voices/kokoro:am_michael --out /home/claude/out
  add --preview 0:3,1:6.5  to write preview JPEGs (unit:second) without rendering the video.
Units: 0 = title, 1..n = slides, then debate, then closing. Output: <out>/<slug>.mp4, <out>/<slug>_thumb.png.
"""
import argparse, json, math, os, re, subprocess, sys, wave
from multiprocessing import Pool
import numpy as np
import cairo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from art import *  # noqa
from shots import SHOTS

SR = 24000
XFADE = 0.7
LEAD, GAP, TAIL = 0.6, 0.32, 0.9


# ---------------- narration ----------------
_tts = None
def tts(text, voice, speed):
    global _tts
    if voice.startswith("kokoro:"):
        from kokoro_onnx import Kokoro
        _, d, name = voice.split(":", 2)
        if _tts is None: _tts = Kokoro(os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin"))
        smp, sr = _tts.create(text, voice=name, speed=speed, lang="en-gb" if name.startswith("b") else "en-us")
        smp = np.asarray(smp, np.float32)
        if sr != SR:
            x = np.linspace(0, len(smp) - 1, int(len(smp) * SR / sr)); smp = np.interp(x, np.arange(len(smp)), smp).astype(np.float32)
        return smp
    import io
    from piper import PiperVoice, SynthesisConfig
    if _tts is None: _tts = PiperVoice.load(voice)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf: _tts.synthesize_wav(text, wf, syn_config=SynthesisConfig(length_scale=1.0 / speed))
    buf.seek(0)
    with wave.open(buf) as wf:
        a = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768; sr = wf.getframerate()
    x = np.linspace(0, len(a) - 1, int(len(a) * SR / sr)); return np.interp(x, np.arange(len(a)), a).astype(np.float32)


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\"'])", text.strip())
    return [p for p in parts if p]


def narrate(text, voice, speed):
    sents = sentences(text)
    chunks, beats, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
    for s in sents:
        a = tts(s, voice, speed)
        # trim leading/trailing near-silence
        nz = np.where(np.abs(a) > 0.01)[0]
        if len(nz): a = a[max(0, nz[0] - 600): nz[-1] + 1200]
        beats.append(t); chunks.append(a); t += len(a) / SR
        chunks.append(np.zeros(int(GAP * SR), np.float32)); t += GAP
    chunks.append(np.zeros(int(TAIL * SR), np.float32)); t += TAIL
    audio = np.concatenate(chunks)
    dur = math.ceil(len(audio) / SR * FPS) / FPS
    audio = np.pad(audio, (0, int(dur * SR) - len(audio)))
    return audio, beats, dur, sents


# ---------------- script -> units ----------------
def build_units(s):
    U = []
    U.append(dict(name="title", narration=s["title_narration"], caption=s.get("title_caption", ""),
                  shots=s.get("title_shots") or [{"type": "capitol", "mood": "dusk", "at": 0}],
                  facts=s.get("title_facts", []), title=s["title"], subtitle=s.get("subtitle", "")))
    for i, sl in enumerate(s["slides"]):
        U.append(dict(name=f"s{i}", narration=sl["narration"], caption=sl.get("caption", ""), shots=sl["shots"],
                      facts=sl.get("facts", []), facts_pos=sl.get("facts_pos", "tl")))
    d = s["debate"]
    U.append(dict(name="debate", narration=d["narration"], caption=d.get("caption", ""), facts=[],
                  shots=[{"type": "debate", "at": 0, "left": d["left"], "right": d["right"], "left_head": d.get("left_head", "SUPPORTERS SAY"),
                          "right_head": d.get("right_head", "CRITICS SAY"), "left_at": d.get("left_at", 0), "right_at": d.get("right_at", 1)}]))
    c = s["closing"]
    U.append(dict(name="closing", narration=c["narration"], caption=c.get("caption", ""), facts=[],
                  shots=c.get("shots") or [{"type": "closing", "at": 0, "question": c["question"], "question_at": c.get("question_at", 1), "style": c.get("style", "modern")}]))
    return U


class Shot:
    def __init__(self, spec, unit):
        self.spec = spec; self.fn = SHOTS[spec["type"]]; self.unit = unit; self.overlay = False
        self.p = {k: v for k, v in spec.items() if k not in ("type", "at")}
        if unit["name"] == "title" and spec.get("title", True) and spec is unit["shots"][0]:
            self.p.setdefault("title", unit["title"]); self.p.setdefault("subtitle", unit["subtitle"])
            self.overlay = spec["type"] != "capitol"  # capitol draws its own title; others get a paper band


def beat_time(unit, x):
    b = unit["beats"]; x = float(x)
    i = int(math.floor(x)); f = x - i
    if i >= len(b): return unit["dur"] - TAIL
    end = b[i + 1] if i + 1 < len(b) else unit["dur"] - TAIL
    return b[i] + f * (end - b[i])


class Ctx:
    pass


def draw_shot(ctx, unit, k, t):
    """draw shot k of unit at slide time t (t may run past the shot's end)"""
    spec = unit["shots"][k]
    start = 0.0 if k == 0 else beat_time(unit, spec.get("at", 0))
    end = beat_time(unit, unit["shots"][k + 1]["at"]) if k + 1 < len(unit["shots"]) else unit["dur"]
    S = Ctx(); S.t = t; S.lt = t - start; S.sd = max(1.0, end - start + XFADE); S.p = unit["_shots"][k].p
    S.bt = lambda x, st=start: beat_time(unit, x) - st
    sh = unit["_shots"][k]
    ctx.save(); sh.fn(ctx, S); ctx.restore()
    if sh.overlay:
        import shots as _sh
        a = ss(prog(S.lt, 0.3, 0.8))
        off = 1 - ss(prog(S.lt, S.bt(sh.p.get("title_until", 1)) - 0.4, 0.7))  # title clears before the shot's action
        if off > 0:
            ctx.push_group()
            frect(ctx, 0, 40, W, 380, P["paper"], 0.82 * a)
            _sh.title_overlay(ctx, S)
            ctx.pop_group_to_source(); ctx.paint_with_alpha(off)


def shot_index(unit, t):
    k = 0
    for i, sp in enumerate(unit["shots"]):
        if i == 0 or t >= beat_time(unit, sp.get("at", 0)): k = i
    return k


def fact_cards(ctx, unit, t):
    facts = unit.get("facts", [])
    if not facts: return
    pos = unit.get("facts_pos", "tl")
    out = 1 - ss(prog(t, unit["dur"] - 0.5, 0.45))
    y = 60 if pos[0] == "t" else H - 140
    stack = []
    for f in facts:
        t0 = beat_time(unit, f.get("at", 0)) + f.get("delay", 0.3)
        k = back(prog(t, t0, 0.55))
        if k <= 0: continue
        stack.append((f, k))
    if pos[0] == "b": stack = list(reversed(stack))
    for i, (f, k) in enumerate(stack):
        main = f["text"]; sub = f.get("sub", "")
        w = max(text_w(ctx, main, 44), text_w(ctx, sub, 26, bold=False) if sub else 0) + 70
        h = 78 if not sub else 112
        x = 70 if pos[1] == "l" else W - 70 - w
        yy = y if pos[0] == "t" else y - h
        ctx.save(); ctx.translate(x + w / 2, yy + h / 2); ctx.scale(k, k); ctx.rotate(-0.012 + 0.02 * (i % 2))
        frect(ctx, -w / 2 + 7, -h / 2 + 9, w, h, P["shadow"], 0.22 * out, r=6)
        frect(ctx, -w / 2, -h / 2, w, h, P["paper"], out, r=6)
        frect(ctx, -w / 2, -h / 2, 12, h, f.get("color") and hx(f["color"]) or P["brick"], out)
        frect(ctx, -40, -h / 2 - 14, 80, 26, P["ochre"], 0.55 * out)  # tape
        text(ctx, main, -w / 2 + 36, -h / 2 + 56, 44, P["ink"], a=out)
        if sub: text(ctx, sub, -w / 2 + 36, -h / 2 + 94, 26, P["grey2"], bold=False, a=out)
        ctx.restore()
        if pos[0] == "t": y += h + 24
        else: y -= h + 24


def caption_line(ctx, unit, t):
    c = unit.get("caption", "")
    if not c: return
    a = ss(prog(t, 0.4, 0.6)) * (1 - ss(prog(t, unit["dur"] - 0.5, 0.45)))
    w = text_w(ctx, c, 24, bold=False) + 40
    frect(ctx, 50, H - 62, w, 40, P["paper"], 0.78 * a, r=8)
    text(ctx, c, 70, H - 34, 24, P["ink"], bold=False, a=0.85 * a)


def render_frame(units, ui, t, grain, surfA, surfB):
    unit = units[ui]
    ctx = cairo.Context(surfA)
    k = shot_index(unit, t)
    draw_shot(ctx, unit, k, t)
    # crossfade from the previous shot (or previous unit's last shot)
    st = 0.0 if k == 0 else beat_time(unit, unit["shots"][k]["at"])
    if t - st < XFADE and (k > 0 or ui > 0):
        a = ss((t - st) / XFADE)
        cb = cairo.Context(surfB)
        if k > 0: draw_shot(cb, unit, k - 1, t)
        else:
            pu = units[ui - 1]; draw_shot(cb, pu, len(pu["shots"]) - 1, pu["dur"] + t)
        cb.set_source_surface(surfA); cb.paint_with_alpha(a)
        ctx.set_source_surface(surfB); ctx.paint()
    fact_cards(ctx, unit, t)
    caption_line(ctx, unit, t)
    ctx.set_source_surface(grain); ctx.paint()
    return surfA


def render_unit(job):
    units, ui, out = job
    grain, _keep = make_grain(3)
    unit = units[ui]
    for u in units:
        u["_shots"] = [Shot(sp, u) for sp in u["shots"]]
    surfA = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); surfB = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    tmp = out[:-4] + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp],
                         stdin=subprocess.PIPE)
    n = int(round(unit["dur"] * FPS))
    for f in range(n):
        render_frame(units, ui, f / FPS, grain, surfA, surfB)
        surfA.flush(); p.stdin.write(bytes(surfA.get_data()))
    p.stdin.close()
    if p.wait() != 0: raise RuntimeError("ffmpeg failed " + out)
    os.replace(tmp, out)
    return out


# ---------------- audio ----------------
def piano_bed(seconds, seed=2):
    """Soft, warm piano-like arpeggios (C - Am - F - G) at 70 bpm with a quiet pad."""
    t_all = np.zeros(int(seconds * SR) + SR * 3, np.float32)
    beat = 60 / 70 / 2  # eighth notes
    prog_ = [[48, 55, 60, 64, 67, 64, 60, 55], [45, 52, 57, 60, 64, 60, 57, 52], [41, 48, 53, 57, 60, 57, 53, 48], [43, 50, 55, 59, 62, 59, 55, 50]]
    rng = np.random.default_rng(seed)
    nl = int(2.2 * SR); tt = np.arange(nl) / SR
    i = 0; tpos = 0.0
    while tpos < seconds:
        chord = prog_[(i // 16) % 4]
        m = chord[i % 8]
        f = 440 * 2 ** ((m - 69) / 12)
        env = np.exp(-tt * 2.6) * np.minimum(1, tt / 0.006)
        tone = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 3) + 0.12 * np.sin(2 * np.pi * 3 * f * tt) * np.exp(-tt * 5))
        vel = 0.55 + 0.25 * (i % 8 == 0) + rng.uniform(-0.05, 0.05)
        s0 = int(tpos * SR); t_all[s0:s0 + nl] += (tone * env * vel * 0.22).astype(np.float32)
        if i % 16 == 0:  # pad under each chord
            pl = int(16 * beat * SR) + SR; pt = np.arange(pl) / SR
            penv = np.minimum(1, pt / 1.5) * np.clip((pl / SR - pt) / 1.5, 0, 1)
            for mm in chord[:3]:
                ff = 440 * 2 ** ((mm - 57) / 12)
                t_all[s0:s0 + pl] += (np.sin(2 * np.pi * ff * pt) * penv * 0.05)[: len(t_all) - s0].astype(np.float32)
        i += 1; tpos += beat
    a = t_all[: int(seconds * SR)]
    # gentle low-pass for warmth
    a = np.convolve(a, np.ones(6) / 6, "same")
    fade = int(3 * SR); a[-fade:] *= np.linspace(1, 0, fade); a[: SR] *= np.linspace(0, 1, SR)
    return (a / (np.abs(a).max() + 1e-9) * 0.7).astype(np.float32)


def whoosh(d=0.8, seed=7):
    n = int(d * SR); x = np.random.default_rng(seed).standard_normal(n)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    y = np.convolve(x, np.ones(40) / 40, "same") * env
    return (y / np.abs(y).max() * 0.18).astype(np.float32)


def pop():
    n = int(0.09 * SR); kt = np.arange(n) / SR
    return (np.sin(2 * np.pi * (520 - 300 * kt / 0.09) * kt) * np.exp(-kt * 45) * 0.16).astype(np.float32)


def write_wav(p, a):
    with wave.open(p, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("--voice", default="kokoro:/home/claude/voices/kokoro:am_michael")
    ap.add_argument("--speed", type=float, default=1.0); ap.add_argument("--out", default="/home/claude/out")
    ap.add_argument("--preview", default=""); ap.add_argument("--only", default="", help="comma list of unit indexes to (re)render")
    a = ap.parse_args()
    s = json.load(open(a.script)); slug = s["slug"]
    os.makedirs(a.out, exist_ok=True); work = os.path.join(a.out, "work_" + slug); os.makedirs(work, exist_ok=True)
    units = build_units(s)
    # narration (cached per unit text)
    cache = os.path.join(work, "narr.npz"); cached = dict(np.load(cache, allow_pickle=True)) if os.path.exists(cache) else {}
    store = {}
    for i, u in enumerate(units):
        key = f"u{i}"
        if key in cached and str(cached[key + "_txt"]) == u["narration"] + a.voice + str(a.speed):
            audio = cached[key]; beats = list(cached[key + "_b"]); dur = float(cached[key + "_d"])
        else:
            audio, beats, dur, _ = narrate(u["narration"], a.voice, a.speed)
        u["audio"], u["beats"], u["dur"] = audio, beats, dur
        store.update({key: audio, key + "_b": np.array(beats), key + "_d": dur, key + "_txt": u["narration"] + a.voice + str(a.speed)})
        print(f"  {u['name']}: {dur:.1f}s, {len(beats)} sentences", flush=True)
    np.savez(cache, **store)
    lite = [{k: v for k, v in u.items() if k != "audio"} for u in units]
    if a.preview:
        grain, _k = make_grain(3)
        for u in lite: u["_shots"] = [Shot(sp, u) for sp in u["shots"]]
        A = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); B = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        for item in a.preview.split(","):
            ui, t = item.split(":"); ui = int(ui); t = float(t)
            render_frame(lite, ui, t, grain, A, B)
            pth = os.path.join(work, f"prev_{ui}_{t:.1f}.png"); A.write_to_png(pth)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", pth, "-q:v", "3", pth[:-4] + ".jpg"]); os.remove(pth)
            print(pth[:-4] + ".jpg")
        return
    files = [os.path.join(work, f"{i:02d}_{u['name']}.mp4") for i, u in enumerate(lite)]
    todo = [i for i in range(len(lite)) if (a.only and str(i) in a.only.split(",")) or (not a.only and not os.path.exists(files[i]))]
    with Pool(min(2, os.cpu_count() or 1)) as pool:
        for f in pool.imap_unordered(render_unit, [(lite, i, files[i]) for i in todo]): print("  rendered", os.path.basename(f), flush=True)
    lst = os.path.join(work, "list.txt"); open(lst, "w").write("".join(f"file '{f}'\n" for f in files))
    silent = os.path.join(work, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    # audio tracks
    voice = np.concatenate([u["audio"] for u in units]); total = len(voice) / SR
    sfx = np.zeros_like(voice); off = 0.0
    for ui, u in enumerate(units):
        for k, sp in enumerate(u["shots"]):
            t0 = off + (0 if k == 0 else beat_time(u, sp["at"]))
            if ui > 0 or k > 0:
                w = whoosh(seed=ui * 7 + k); i0 = max(0, int((t0 - 0.35) * SR)); sfx[i0:i0 + len(w)] += w[: len(sfx) - i0]
        for f in u.get("facts", []):
            t0 = off + beat_time(u, f.get("at", 0)) + f.get("delay", 0.3)
            pp = pop(); i0 = int(t0 * SR); sfx[i0:i0 + len(pp)] += pp[: len(sfx) - i0]
        off += u["dur"]
    vw, mw, sw = (os.path.join(work, n) for n in ("voice.wav", "music.wav", "sfx.wav"))
    write_wav(vw, voice); write_wav(mw, piano_bed(total)); write_wav(sw, sfx)
    out = os.path.join(a.out, slug + ".mp4")
    fc = ("[1:a]highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,asplit=2[v1][vsc];"
          "[2:a]volume=0.30[m];[m][vsc]sidechaincompress=threshold=0.03:ratio=6:attack=30:release=500[md];"
          "[3:a]volume=1.0[fx];[v1][md][fx]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", vw, "-i", mw, "-i", sw, "-filter_complex", fc,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-shortest", out], check=True)
    make_thumb(s, lite, os.path.join(a.out, slug + "_thumb.png"))
    print(out, f"{os.path.getsize(out) / 1e6:.1f} MB, {total:.1f}s")


def make_thumb(s, units, path):
    th = s.get("thumb", {"unit": 1, "t": 4.0})
    for u in units: u.setdefault("_shots", [Shot(sp, u) for sp in u["shots"]])
    grain, _k = make_grain(3)
    A = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); B = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    u = dict(units[th["unit"]]); u["facts"] = []; u["caption"] = ""
    us = list(units); us[th["unit"]] = u
    render_frame(us, th["unit"], th["t"], grain, A, B)
    ctx = cairo.Context(A)
    g = cairo.LinearGradient(0, 0, W * 0.62, 0)
    g.add_color_stop_rgba(0, *P["ink"], 0.88); g.add_color_stop_rgba(0.75, *P["ink"], 0.6); g.add_color_stop_rgba(1, *P["ink"], 0)
    ctx.rectangle(0, 0, W, H); ctx.set_source(g); ctx.fill()
    tag = s.get("tag", "POLITICS")
    w = text_w(ctx, tag, 50) + 60; frect(ctx, 90, 90, w, 84, P["brick"], r=8); text(ctx, tag, 120, 150, 50, P["white"])
    for i, (ln, c) in enumerate(((s["thumb_line1"], P["white"]), (s["thumb_line2"], P["gold"]))):
        size = 190
        while text_w(ctx, ln, size, family="Fira Sans") > 1100 and size > 90: size -= 6
        text(ctx, ln, 90, 400 + i * 175, size if i == 0 else int(size * 0.8), c, family="Fira Sans")
    A.write_to_png(path + ".big.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path + ".big.png", "-vf", "scale=1280:720:flags=lanczos", path], check=True)
    os.remove(path + ".big.png")


if __name__ == "__main__":
    main()
