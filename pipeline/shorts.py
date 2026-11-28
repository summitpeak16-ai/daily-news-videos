#!/usr/bin/env python3
"""Vertical 1080x1920 Shorts: story-style segment bar, animated fact cards, word-by-word captions."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from common import *

W, H = 1080, 1920
COLORS = {"red": RED, "white": WHITE, "cyan": CYAN}
BG = make_background(W, H)

def big_layer(text, col):
    for size in range(200, 60, -6):
        f = F("black", size)
        lay = text_layer(text, f, col, max_w=940, line_h=int(size * 1.02), align="center")
        if lay.width <= 960 and lay.height <= 2 * size * 1.05 + 10: return lay
    return lay

def word_times(cues):
    out = []
    for st, en, s in cues:
        ws = s.split(); tot = sum(len(w) + 1 for w in ws); t = st
        for w in ws:
            d = (en - st) * (len(w) + 1) / tot; out.append((t, t + d, w)); t += d
    return out

def render(S, OUT):
    spec = {"tag": S.get("tag", "POLITICS"),
            "beats": [(b["kicker"], b["big"], COLORS.get(str(b.get("color", "white")).lower(), WHITE), b["sub"], b["narration"]) for b in S["short"]["beats"]]}
    name = S["slug"]
    work = f"{OUT}/{name}_short_work"; os.makedirs(work, exist_ok=True)
    beats = spec["beats"]
    # narrate each beat as one block of sentences, back to back
    audio, beat_t, cues, t = [], [], [], 0.0
    for k, b in enumerate(beats):
        a, c, d = narrate(split_sentences(b[4]), lead=0.25 if k == 0 else 0.05, gap=0.18, tail=0.2)
        audio.append(a); beat_t.append((t, t + d)); cues += [(t + x, t + y, s) for x, y, s in c]; t += d
    total = math.ceil((t + 0.8) * FPS) / FPS
    voice = np.concatenate(audio); voice = np.pad(voice, (0, int(total * SR) - len(voice)))
    words = word_times(cues)
    # caption groups of up to 3 words, never across sentences
    groups, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) == 3 or w[2].endswith((".", "?", ",", ":")):
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    cards = [(text_layer(b[0], F("bold", 44), CYAN, align="center"), big_layer(b[1], b[2]),
              text_layer(b[3], F("semibold", 46), (205, 210, 220), max_w=900, line_h=60, align="center")) for b in beats]
    tagl = text_layer(spec["tag"], F("bold", 34), WHITE)
    path = f"{work}/video.mp4"
    enc = Encoder(path, W, H)
    nf = int(round(total * FPS))
    cf = F("black", 84)
    for fi in range(nf):
        tt = fi / FPS
        c = bg_frame(BG, W, H, tt); d = ImageDraw.Draw(c)
        # story segments
        n = len(beats); sw = (W - 80 - (n - 1) * 10) / n
        for k, (bs, be) in enumerate(beat_t):
            x = 40 + k * (sw + 10)
            d.rounded_rectangle([x, 60, x + sw, 68], radius=4, fill=(45, 55, 80))
            fr = max(0, min(1, (tt - bs) / (be - bs)))
            if fr > 0: d.rounded_rectangle([x, 60, x + sw * fr, 68], radius=4, fill=WHITE)
        # header
        d.rounded_rectangle([60, 110, 60 + tagl.width + 40, 170], radius=10, fill=RED)
        c.alpha_composite(tagl, (80, 118))
        d.text((60 + tagl.width + 66, 122), "DAILY BRIEFING", font=F("bold", 34), fill=GREY)
        # active card
        k = max([i for i, (bs, be) in enumerate(beat_t) if tt >= bs], default=0)
        bs, be = beat_t[k]; p = prog(tt, bs, 0.45); out_p = prog(tt, be - 0.25, 0.25) if k < n - 1 else 0
        op = p * (1 - out_p)
        kick, big, sub = cards[k]
        cy = 420 + (1 - p) * 60
        paste(c, kick, (W - kick.width) / 2, cy, op)
        d.rectangle([W / 2 - 90 * p, cy + 70, W / 2 + 90 * p, cy + 76], fill=RED)
        s = 1.25 - 0.25 * prog(tt, bs + 0.08, 0.4)
        bl = big.resize((int(big.width * s), int(big.height * s)), Image.BILINEAR) if s > 1.001 else big
        paste(c, bl, (W - bl.width) / 2, cy + 110 + (big.height - bl.height) / 2, prog(tt, bs + 0.08, 0.3) * (1 - out_p))
        paste(c, sub, (W - sub.width) / 2, cy + 140 + big.height, prog(tt, bs + 0.35, 0.4) * (1 - out_p))
        # captions: current 3-word group, active word in cyan, black outline
        for g in groups:
            if g[0][0] <= tt < g[-1][1] + 0.08:
                parts = [(w, cf) for _, _, w in g]
                widths = [d.textlength(w, font=cf) for w, _ in parts]; spc = d.textlength(" ", font=cf)
                tw = sum(widths) + spc * (len(parts) - 1)
                if tw > 980:
                    cf2 = F("black", int(84 * 980 / tw)); parts = [(w, cf2) for w, _ in parts]
                    widths = [d.textlength(w, font=cf2) for w, _ in parts]; tw = sum(widths) + spc * (len(parts) - 1)
                x = (W - tw) / 2; y = 1360 - (1 - prog(tt, g[0][0], 0.12)) * 18
                for (w, fnt), ww, (ws, we, _) in zip(parts, widths, g):
                    col = CYAN if ws <= tt < we else WHITE
                    d.text((x, y), w, font=fnt, fill=col, stroke_width=7, stroke_fill=(0, 0, 0))
                    x += ww + spc
                break
        enc.write(c)
    enc.close()
    write_wav(work + "/voice.wav", voice)
    write_wav(work + "/music.wav", music_bed(total + 1))
    final = f"{OUT}/{name}_short.mp4"
    mix_final(path, work + "/voice.wav", work + "/music.wav", final)
    print(name, round(total, 1), "s")

if __name__ == "__main__":
    import argparse, common
    ap = argparse.ArgumentParser(); ap.add_argument("script"); ap.add_argument("--voice", required=True); ap.add_argument("--out", default="out")
    a = ap.parse_args(); common.VOICE = a.voice
    os.makedirs(a.out, exist_ok=True)
    render(json.load(open(a.script)), a.out)
