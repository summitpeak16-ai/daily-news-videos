#!/usr/bin/env python3
"""Premium 16:9 remake: kinetic hook, animated bullets, timeline, split debate, synced captions, music."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from common import *

W, H = 1920, 1080
import argparse, datetime
_ap = argparse.ArgumentParser(); _ap.add_argument("script"); _ap.add_argument("--voice", required=True); _ap.add_argument("--out", default="out")
_ap.add_argument("scenes", nargs="*", type=int)
ARGS = _ap.parse_args()
import common; common.VOICE = ARGS.voice
S = json.load(open(ARGS.script))
OUT = ARGS.out; WORK = f"{OUT}/{S['slug']}_premium_work"
os.makedirs(WORK, exist_ok=True)
_d = datetime.date.fromisoformat(S["date"])
DATE_BUG = "DAILY BRIEFING  \u2022  " + _d.strftime("%b %-d, %Y").upper()

def _first_sentences(text, n=2):
    return " ".join(split_sentences(text)[:n])

hk = S.get("hook") or {}
SCENES = [
    {"kind": "hook", "lines": [hk.get("line1", S["thumb_line1"]), hk.get("line2", S["thumb_line2"])],
     "sub": hk.get("sub", S["subtitle"]), "narr": hk.get("narration", _first_sentences(S["title_narration"], 2))},
    {"kind": "title", "narr": S["title_narration"] if not S.get("hook") else S["title_narration"]},
]
tl = S.get("timeline")
for idx, sl in enumerate(S["slides"]):
    SCENES.append({"kind": "bullets", "title": sl["title"], "bullets": sl["bullets"], "caption": sl["caption"], "narr": sl["narration"]})
    if tl and idx == tl.get("after_slide", 1):
        SCENES.append({"kind": "timeline", "title": tl.get("title", "How We Got Here"), "caption": tl.get("caption", ""),
                       "narr": tl["narration"], "nodes": [tuple(n) for n in tl["nodes"]]})
SCENES.append({"kind": "debate", **S["debate"], "narr": S["debate"]["narration"]})
SCENES.append({"kind": "closing", "question": S["closing"]["question"], "caption": S["closing"].get("caption"), "narr": S["closing"]["narration"]})

BG = make_background(W, H)
CHAPTERS = [i for i, s in enumerate(SCENES) if s["kind"] in ("bullets", "timeline")]

def chrome(c, t, sc_i, gt, total, caption=None, show_bar=True):
    d = ImageDraw.Draw(c)
    # accent bar grows in on first scene, stays after
    bh = H if gt > 0.6 else int(H * ease_out(gt / 0.6))
    d.rectangle([0, 0, 18, bh], fill=CYAN)
    # live bug
    f = F("bold", 24); txt = DATE_BUG; tw = d.textlength(txt, font=f)
    x0 = W - 70 - tw
    pulse = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(gt * 4))
    d.ellipse([x0 - 30, 52, x0 - 14, 68], fill=tuple(int(v * pulse) for v in RED))
    d.text((x0, 45), txt, font=f, fill=GREY)
    if caption:
        d.text((90, H - 78), caption, font=F("regular", 24), fill=DIM)
    if show_bar:
        d.rectangle([0, H - 8, W, H], fill=(25, 32, 50))
        d.rectangle([0, H - 8, int(W * gt / total), H], fill=RED)

def draw_caption_pill(c, chunks, t):
    for st, en, txt in chunks:
        if st <= t < en + 0.05:
            f = F("bold", 40)
            lay = text_layer(txt, f, WHITE)
            pw, ph = lay.width + 56, lay.height + 26
            x, y = (W - pw) // 2, 868
            op = min(1, (t - st) / 0.12)
            pill = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
            ImageDraw.Draw(pill).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=16, fill=(0, 0, 0, 175))
            pill.alpha_composite(lay, (28, 11))
            paste(c, pill, x, y + (1 - op) * 10, op)
            return

def title_block(c, title, t, y=96, chapter=None):
    if chapter:
        paste(c, text_layer(chapter, F("bold", 26), CYAN), 90, y - 40, prog(t, 0, 0.4))
    lay = text_layer(title, F("bold", 74), WHITE)
    p = prog(t, 0.05, 0.5)
    paste(c, lay, 90 + (1 - p) * -40, y, p)
    d = ImageDraw.Draw(c)
    uw = int(min(lay.width, 1700) * prog(t, 0.25, 0.6))
    d.rectangle([90, y + 98, 90 + uw, y + 106], fill=RED)
    return y + 140

def bullet_layers(bullets, top, bottom=835):
    for size in range(54, 34, -2):
        f = F("bold", size)
        lays = [text_layer(b, f, WHITE, max_w=1560, line_h=int(size * 1.25)) for b in bullets]
        gap = int(size * 0.75)
        total = sum(l.height for l in lays) + gap * (len(lays) - 1)
        if top + total <= bottom: return lays, gap, size, total
    return lays, gap, size, total

def render_scene(i, sc, t0, total):
    audio, cues, dur = sc["_audio"], sc["_cues"], sc["_dur"]
    chunks = caption_chunks(cues)
    path = f"{WORK}/scene{i:02d}.mp4"
    prev = None
    if prev:
        want = {int(round(float(x) * FPS)) if float(x) >= 0 else int(round(dur * FPS)) + int(float(x) * FPS) for x in prev.split(",")}
        class _E:
            def __init__(s): s.k = 0
            def write(s, img):
                if s.k in want: img.convert("RGB").save(f"{WORK}/prev_{i:02d}_{s.k:05d}.jpg", quality=88)
                s.k += 1
            def close(s): pass
        enc = _E()
    else:
        if os.path.exists(path): return path
        enc = Encoder(path, W, H)
    nf = int(round(dur * FPS))
    kind = sc["kind"]
    if kind == "bullets":
        top = 96 + 140 + 30
        lays, gap, size, tot = bullet_layers(sc["bullets"], top)
        ns = len(cues)
        cue_t = [cues[min(ns - 1, int(k * ns / len(lays)))][0] for k in range(len(lays))]
        cue_t[0] = min(cue_t[0], 0.5)
        dims = [with_opacity(l, 0.55) for l in lays]
        chap = f"{CHAPTERS.index(i) + 1:02d} / {len(CHAPTERS):02d}"
    if kind == "debate":
        f = F("bold", 38)
        L = [text_layer(x, f, WHITE, max_w=700, line_h=50) for x in sc["left"]]
        R = [text_layer(x, f, WHITE, max_w=700, line_h=50) for x in sc["right"]]
        s0, s1 = cues[0], cues[min(1, len(cues) - 1)]
        lt = [s0[0] + k * (s0[1] - s0[0]) / 3 for k in range(3)]
        rt = [s1[0] + k * (s1[1] - s1[0]) / 3 for k in range(3)]
    if kind == "timeline":
        n = len(sc["nodes"])
        xs = [200 + k * (W - 400) / max(1, n - 1) for k in range(n)]
        span_a, span_b = 0.6, max(1.0, cues[-1][1] - 0.6)
        nt = [span_a + k * (span_b - span_a) / max(1, n - 1) * 0.9 for k in range(n)]
        nlay = [(text_layer(a, F("black", 42), CYAN if k < n - 1 else RED, align="center"),
                 text_layer(b, F("bold", 38), WHITE, align="center"),
                 text_layer(cc, F("regular", 30), GREY, max_w=320, align="center")) for k, (a, b, cc) in enumerate(sc["nodes"])]
    if kind == "hook":
        l1 = text_layer(sc["lines"][0], F("black", 150), WHITE)
        l2 = text_layer(sc["lines"][1], F("black", 150), RED)
        sub = text_layer(sc["sub"], F("semibold", 46), GREY)
    if kind == "title":
        tl = text_layer(S["title"], F("black", 104), WHITE, max_w=1650, line_h=122)
        st = text_layer(S["subtitle"], F("semibold", 46), GREY, max_w=1650)
        tag = text_layer(S.get("tag", "POLITICS"), F("bold", 30), CYAN)
    if kind == "closing":
        ql = text_layer(sc["question"], F("black", 84), WHITE, max_w=1650, line_h=104)
        qcue = next((c[0] for c in cues if "?" in c[2] and "think" not in c[2].lower()), cues[min(2, len(cues)-1)][0])
        sub_t = cues[-1][0]

    last_needed = (max(want) + 1) if prev else nf
    for fi in range(min(nf, last_needed)):
        t = fi / FPS; gt = t0 + t
        c = bg_frame(BG, W, H, gt)
        d = ImageDraw.Draw(c)
        if kind == "hook":
            for k, (lay, y) in enumerate([(l1, 330), (l2, 500)]):
                p = prog(t, 0.15 + k * 0.35, 0.45)
                if p > 0:
                    s = 1.18 - 0.18 * p
                    lw, lh = int(lay.width * s), int(lay.height * s)
                    sl = lay.resize((lw, lh), Image.BILINEAR)
                    paste(c, sl, 110 - (lw - lay.width) / 2, y - (lh - lay.height) / 2, p)
            paste(c, sub, 115, 760, prog(t, 1.0, 0.5))
            d.rectangle([115, 728, 115 + int(520 * prog(t, 0.9, 0.6)), 736], fill=CYAN)
        elif kind == "title":
            paste(c, tag, 130, 260, prog(t, 0, 0.4))
            if prog(t, 0, 0.4) > 0:
                d.rectangle([110, 250, 110 + tag.width + 40, 300], outline=CYAN, width=3)
            p = prog(t, 0.2, 0.6); paste(c, tl, 110, 340 + (1 - p) * 30, p)
            yb = 340 + tl.height + 10
            d.rectangle([110, yb, 110 + int(450 * prog(t, 0.6, 0.6)), yb + 10], fill=RED)
            paste(c, st, 110, yb + 40, prog(t, 0.8, 0.5))
            paste(c, text_layer(S.get("title_caption", ""), F("regular", 28), DIM), 110, yb + 120, prog(t, 1.1, 0.5))
        elif kind == "bullets":
            y0 = title_block(c, sc["title"], t, chapter=chap) + 30
            y = y0
            active = max([k for k in range(len(lays)) if t >= cue_t[k]], default=-1)
            for k, lay in enumerate(lays):
                p = prog(t, cue_t[k], 0.4)
                if p > 0:
                    lay_k = lay if k == active else dims[k]
                    sq = int(size * 0.38)
                    d.rectangle([92, y + int(size * 0.42), 92 + sq, y + int(size * 0.42) + sq], fill=CYAN if k == active else (0, 110, 130))
                    paste(c, lay_k, 150 + (1 - p) * 50, y, p)
                y += lay.height + gap
        elif kind == "timeline":
            title_block(c, sc["title"], t, chapter=f"{CHAPTERS.index(i) + 1:02d} / {len(CHAPTERS):02d}")
            ly = 560
            # line draws up to the latest revealed node
            last = max([k for k in range(len(xs)) if t >= nt[k]], default=-1)
            if last >= 0:
                k = last; p = prog(t, nt[k], 0.5)
                xe = xs[k - 1] + (xs[k] - xs[k - 1]) * p if k > 0 else xs[0]
                d.rectangle([xs[0], ly - 3, xe, ly + 3], fill=(60, 80, 110))
            for k in range(len(xs)):
                p = prog(t, nt[k], 0.45)
                if p <= 0: continue
                r = 22 * p
                col = CYAN if k < len(xs) - 1 else RED
                d.ellipse([xs[k] - r, ly - r, xs[k] + r, ly + r], fill=col)
                a, b, cc = nlay[k]
                paste(c, a, xs[k] - a.width / 2, ly - 110 + (1 - p) * 20, p)
                paste(c, b, xs[k] - b.width / 2, ly + 45 + (1 - p) * 20, p)
                paste(c, cc, xs[k] - cc.width / 2, ly + 100 + (1 - p) * 20, p)
        elif kind == "debate":
            y0 = title_block(c, sc["title"], t) + 30
            for x, head, items, times, col in [(90, sc["left_head"], L, lt, CYAN), (1000, sc["right_head"], R, rt, RED)]:
                p = prog(t, times[0] - 0.3, 0.4)
                if p > 0:
                    d.rectangle([x, y0, x + int(820 * p), y0 + 66], fill=col)
                    paste(c, text_layer(head, F("bold", 38), (5, 10, 25) if col == CYAN else WHITE), x + 22, y0 + 10, p)
                y = y0 + 100
                for k, lay in enumerate(items):
                    q = prog(t, times[k], 0.4)
                    if q > 0:
                        d.ellipse([x + 10, y + 18, x + 24, y + 32], fill=col)
                        paste(c, lay, x + 44 + (1 - q) * 40, y, q)
                    y += lay.height + 34
        elif kind == "closing":
            paste(c, text_layer("WHAT DO YOU THINK?", F("bold", 44), CYAN), 110, 170, prog(t, 0, 0.4))
            d.rectangle([110, 235, 110 + int(450 * prog(t, 0.2, 0.5)), 243], fill=RED)
            p = prog(t, qcue, 0.6); paste(c, ql, 110, 300 + (1 - p) * 30, p)
            yb = 300 + ql.height + 50
            bx = 110
            for k, (label, col) in enumerate([("COMMENT BELOW", CYAN), ("SUBSCRIBE", RED)]):
                q = prog(t, sub_t + k * 0.3, 0.35)
                bf = F("bold", 44); bw = int(ImageDraw.Draw(c).textlength(label, font=bf)) + 70
                if q <= 0: bx += bw + 30; continue
                pulse = 1 + (0.04 * math.sin((t - sub_t) * 5) if label == "SUBSCRIBE" and q >= 1 else 0)
                btn = Image.new("RGBA", (bw, 84), (0, 0, 0, 0)); bd = ImageDraw.Draw(btn)
                bd.rounded_rectangle([0, 0, bw - 1, 83], radius=16, fill=col); bd.text((35, 14), label, font=bf, fill=WHITE)
                s = (0.7 + 0.3 * q) * pulse
                btn = btn.resize((int(bw * s), int(84 * s)), Image.BILINEAR)
                paste(c, btn, bx + (bw - btn.width) / 2, yb + (84 - btn.height) / 2, q)
                bx += bw + 30
        chrome(c, t, i, gt, total, sc.get("caption"), show_bar=kind not in ("hook",))
        if kind not in ("hook",):
            draw_caption_pill(c, chunks, t)
        enc.write(c)
    enc.close()
    return path

def main():
    only = set(ARGS.scenes) if ARGS.scenes else None
    meta_p = WORK + "/meta.json"
    if os.path.exists(meta_p):
        meta = json.load(open(meta_p))
        for sc, m in zip(SCENES, meta):
            sc["_cues"], sc["_dur"] = m["cues"], m["dur"]; sc["_audio"] = None
    else:
        meta = []
        for k, sc in enumerate(SCENES):
            a, cues, dur = narrate(split_sentences(sc["narr"]))
            np.save(f"{WORK}/a{k:02d}.npy", a)
            sc["_audio"], sc["_cues"], sc["_dur"] = a, cues, dur
            meta.append({"cues": cues, "dur": dur})
        json.dump(meta, open(meta_p, "w"))
    total = sum(sc["_dur"] for sc in SCENES)
    t0s = np.cumsum([0] + [sc["_dur"] for sc in SCENES])[:-1]
    files = [render_scene(k, sc, float(t0s[k]), total) for k, sc in enumerate(SCENES) if only is None or k in only]
    if only is not None: return
    concat(files, WORK + "/video.mp4")
    voice = np.concatenate([np.load(f"{WORK}/a{k:02d}.npy") for k in range(len(SCENES))])
    write_wav(WORK + "/voice.wav", voice)
    write_wav(WORK + "/music.wav", music_bed(len(voice) / SR + 1))
    final = f"{OUT}/{S['slug']}_premium.mp4"
    mix_final(WORK + "/video.mp4", WORK + "/voice.wav", WORK + "/music.wav", final)
    # chapters for the YouTube description
    lines, first = [], True
    for k, sc in enumerate(SCENES):
        if sc["kind"] == "title": continue
        name = {"hook": "Intro", "debate": sc.get("title", "Supporters vs Critics"), "closing": "Your turn"}.get(sc["kind"], sc.get("title"))
        tt = int(t0s[k]); lines.append(f"{tt // 60}:{tt % 60:02d} {name}")
    open(f"{OUT}/{S['slug']}_chapters.txt", "w").write("\n".join(lines) + "\n")
    print(final, round(total, 1), "s")

if __name__ == "__main__":
    main()
