"""Shared helpers for the showcase renders: fonts, easing, text layers, TTS, audio mix, encoding."""
import io, math, os, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import font_path  # Inter lookup

FPS = 30
NAVY_TOP, NAVY_BOT = (11, 19, 40), (2, 4, 10)
CYAN, RED, WHITE, GREY, DIM = (0, 200, 235), (230, 40, 50), (255, 255, 255), (150, 158, 172), (120, 128, 145)
VOICE = "/home/claude/voices/en_US-ryan-high.onnx"
SR = 22050

_fonts = {}
def F(weight, size):
    k = (weight, size)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(font_path(weight), size)
    return _fonts[k]

def ease_out(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

def ease_in_out(x):
    x = max(0.0, min(1.0, x)); return 3 * x * x - 2 * x * x * x

def prog(t, start, dur):
    return ease_out((t - start) / dur) if dur > 0 else float(t >= start)

_LUT = {}
def with_opacity(layer, op):
    op = round(max(0.0, min(1.0, op)) * 20) / 20
    if op >= 1: return layer
    if op not in _LUT:
        _LUT[op] = [int(v * op) for v in range(256)]
    r, g, b, a = layer.split()
    return Image.merge("RGBA", (r, g, b, a.point(_LUT[op])))

def paste(canvas, layer, x, y, op=1.0):
    if op <= 0.01: return
    l = with_opacity(layer, op)
    canvas.alpha_composite(l, (int(x), int(y)))

def wrap(text, font, max_w):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= max_w: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def text_layer(text, font, fill, max_w=None, line_h=None, align="left"):
    lines = wrap(text, font, max_w) if max_w else [text]
    asc, desc = font.getmetrics()
    lh = line_h or int((asc + desc) * 1.12)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    w = int(max(d.textlength(l, font=font) for l in lines)) + 4
    h = lh * len(lines) + 6
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        x = (w - dr.textlength(l, font=font)) / 2 if align == "center" else 0
        dr.text((x, i * lh), l, font=font, fill=fill)
    return img

def make_background(w, h, margin=120, seed=1):
    W, H = w + margin, h + margin
    y = np.linspace(0, 1, H)[:, None]
    base = np.zeros((H, W, 3), np.float32)
    for i in range(3):
        base[..., i] = NAVY_TOP[i] * (1 - y) + NAVY_BOT[i] * y
    # soft glows
    yy, xx = np.mgrid[0:H, 0:W]
    for cx, cy, r, col, s in [(0.78, 0.22, 0.55, (0, 90, 140), 0.35), (0.1, 0.9, 0.5, (90, 10, 30), 0.25)]:
        d = np.sqrt(((xx / W - cx) * (W / H)) ** 2 + (yy / H - cy) ** 2)
        g = np.clip(1 - d / r, 0, 1) ** 2 * s
        for i in range(3): base[..., i] += col[i] * g
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(grid)
    step = 80
    for x in range(0, W, step): gd.line([(x, 0), (x, H)], fill=(120, 170, 220, 10), width=1)
    for yv in range(0, H, step): gd.line([(0, yv), (W, yv)], fill=(120, 170, 220, 10), width=1)
    img.alpha_composite(grid)
    return img

def bg_frame(bg, w, h, t, margin=120):
    ox = margin / 2 + math.sin(t * 0.13) * margin / 2.2
    oy = margin / 2 + math.cos(t * 0.09) * margin / 2.2
    return bg.crop((int(ox), int(oy), int(ox) + w, int(oy) + h))

# ---------- TTS ----------
_voice = None
def tts(text):
    """Return float32 mono samples at SR."""
    global _voice
    if _voice is None:
        from piper import PiperVoice
        _voice = PiperVoice.load(VOICE)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        _voice.synthesize_wav(text, wf)
    buf.seek(0)
    with wave.open(buf) as wf:
        a = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
    return a

def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\"'])", text.strip())
    return [p for p in parts if p]

def narrate(sentences, lead=0.35, gap=0.28, tail=0.9):
    """Synthesize sentences; return (audio, cues[(start,end,text)], duration snapped to frames)."""
    clips, cues, t = [], [], lead
    for s in sentences:
        a = tts(s)
        d = len(a) / SR
        cues.append((t, t + d, s)); clips.append((t, a)); t += d + gap
    total = t - gap + tail
    nframes = math.ceil(total * FPS); total = nframes / FPS
    out = np.zeros(int(total * SR) + SR, np.float32)
    for st, a in clips:
        i = int(st * SR); out[i:i + len(a)] += a
    return out[: int(total * SR)], cues, total

def caption_chunks(cues, max_words=6):
    """Split each sentence into short caption chunks timed by character length."""
    out = []
    for st, en, s in cues:
        words = s.split()
        n = max(1, math.ceil(len(words) / max_words))
        size = math.ceil(len(words) / n)
        chunks = [" ".join(words[i:i + size]) for i in range(0, len(words), size)]
        tot = sum(len(c) for c in chunks); t = st
        for c in chunks:
            d = (en - st) * len(c) / tot
            out.append((t, t + d, c)); t += d
    return out

# ---------- music bed ----------
def music_bed(seconds, sr=SR, seed=3):
    """Calm synthesized pad: Am - F - C - G, 4 s per chord, with a soft pulse."""
    t = np.arange(int(seconds * sr)) / sr
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    out = np.zeros_like(t)
    seg = 4.0
    for k in range(int(seconds // seg) + 1):
        notes = chords[k % 4]
        s, e = int(k * seg * sr), int(min(seconds, (k + 1) * seg + 1.0) * sr)
        if s >= len(t): break
        tt = t[s:e] - k * seg
        env = np.minimum(1, tt / 1.2) * np.clip((seg + 1.0 - tt) / 1.4, 0, 1)
        for m in notes + [notes[0] - 12]:
            f = 440 * 2 ** ((m - 69) / 12)
            out[s:e] += env * (np.sin(2 * np.pi * f * tt) * 0.5 + np.sin(2 * np.pi * f * 2.003 * tt) * 0.12)
    pulse = (np.sin(2 * np.pi * 1.0 * t) > 0.97).astype(float)  # tiny ticks each second
    tick = np.convolve(pulse, np.exp(-np.arange(int(0.05 * sr)) / (0.01 * sr)), "same") * np.sin(2 * np.pi * 1800 * t) * 0.05
    out = out / (np.abs(out).max() + 1e-9) * 0.6 + tick
    return out.astype(np.float32)

def write_wav(path, a, sr=SR):
    a = np.clip(a, -1, 1)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((a * 32767).astype(np.int16).tobytes())

def mix_final(video, voice_wav, music_wav, out):
    """Voice cleanup, ducked music, loudness normalisation; video stream copied."""
    fc = ("[1:a]highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,asplit=2[v1][vsc];"
          "[2:a]volume=0.22[m];[m][vsc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[md];"
          "[v1][md]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", voice_wav, "-i", music_wav,
                    "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out], check=True)

class Encoder:
    """Pipe RGBA frames into one x264 file; renamed into place on success."""
    def __init__(self, path, w, h):
        self.path, self.tmp = path, path[:-4] + ".part.mp4"
        self.p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                                   "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                                   "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS), self.tmp], stdin=subprocess.PIPE)
    def write(self, img): self.p.stdin.write(img.tobytes())
    def close(self):
        self.p.stdin.close()
        if self.p.wait() != 0: raise RuntimeError("ffmpeg failed for " + self.path)
        os.replace(self.tmp, self.path)

def concat(files, out):
    lst = out + ".txt"
    open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
