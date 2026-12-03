#!/usr/bin/env python3
"""Build a narrated 1920x1080 video (stick-figure explainer by default; --style slides for the original slideshow) + 1280x720 thumbnail from script.json.

Usage: python3 build.py script.json --voice voices/en_US-ryan-high.onnx --out out/
Produces out/<slug>.mp4, out/<slug>_thumb.png, out/<slug>_description.txt
"""
import argparse, json, os, subprocess, sys, textwrap, wave
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
BG_TOP, BG_BOT = (10, 17, 36), (2, 4, 10)
CYAN, RED, WHITE, GREY = (0, 200, 235), (230, 40, 50), (255, 255, 255), (150, 158, 172)
HERE = os.path.dirname(os.path.abspath(__file__))


def font_path(weight):
    names = {"bold": ["Inter-Bold.otf", "Inter-Bold.ttf"], "black": ["Inter-Black.otf", "Inter-ExtraBold.otf", "Inter-Bold.otf"],
             "regular": ["Inter-Regular.otf", "Inter-Regular.ttf"], "semibold": ["Inter-SemiBold.otf", "Inter-Bold.otf"]}[weight]
    dirs = [os.path.join(HERE, "fonts"), "/usr/share/fonts/opentype/inter", "/usr/share/fonts/truetype/inter"]
    for d in dirs:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    sys.exit(f"Inter font ({weight}) not found in {dirs}")


def F(weight, size):
    return ImageFont.truetype(font_path(weight), size)


def background(w=W, h=H):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(BG_TOP[i] * (1 - t) + BG_BOT[i] * t) for i in range(3)))
    return img


def wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        test = (cur + " " + w_).strip()
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            lines.append(cur); cur = w_
    if cur:
        lines.append(cur)
    return lines


def frame(caption):
    img = background()
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 22, H], fill=CYAN)  # cyan accent bar
    if caption:
        f = F("regular", 26)
        d.text((110, H - 70), caption, font=f, fill=GREY)
    return img, d


def slide_title(d, title, y=110):
    f = F("bold", 76)
    d.text((110, y), title, font=f, fill=WHITE)
    tw = d.textlength(title, font=f)
    d.rectangle([110, y + 100, 110 + min(tw, 1700), y + 108], fill=RED)  # red underline
    return y + 160


def render_title(s, path):
    img, d = frame(s.get("title_caption", ""))
    tag_f = F("bold", 30)
    tag = s.get("tag", "POLITICS")
    tw = d.textlength(tag, font=tag_f)
    d.rectangle([110, 250, 110 + tw + 40, 300], outline=CYAN, width=3)
    d.text((130, 256), tag, font=tag_f, fill=CYAN)
    f = F("black", 104)
    y = 340
    for line in wrap(d, s["title"], f, 1650):
        d.text((110, y), line, font=f, fill=WHITE); y += 125
    d.rectangle([110, y + 10, 560, y + 20], fill=RED)
    d.text((110, y + 50), s.get("subtitle", ""), font=F("semibold", 48), fill=GREY)
    img.save(path)


def render_bullets(sl, path):
    img, d = frame(sl.get("caption", ""))
    y0 = slide_title(d, sl["title"]) + 70
    for size in range(58, 36, -2):  # shrink until it fits above the caption
        f = F("bold", size)
        lh, gap = int(size * 1.28), int(size * 1.05)
        wrapped = [wrap(d, b, f, 1580) for b in sl["bullets"]]
        total = sum(len(l) * lh for l in wrapped) + gap * (len(wrapped) - 1)
        if y0 + total <= H - 120:
            break
    y = y0 + max(0, (H - 120 - y0 - total) // 3)
    sq = int(size * 0.38)
    for lines in wrapped:
        d.rectangle([115, y + int(size * 0.45), 115 + sq, y + int(size * 0.45) + sq], fill=CYAN)
        for ln in lines:
            d.text((170, y), ln, font=f, fill=WHITE); y += lh
        y += gap
    img.save(path)


def render_debate(db, path):
    img, d = frame(db.get("caption", ""))
    y0 = slide_title(d, db["title"]) + 40
    hf, bf = F("bold", 40), F("bold", 40)
    for x, head, items, col in [(110, db["left_head"], db["left"], CYAN), (1000, db["right_head"], db["right"], RED)]:
        d.rectangle([x, y0, x + 800, y0 + 70], fill=col)
        d.text((x + 24, y0 + 12), head, font=hf, fill=WHITE if col == RED else (5, 10, 25))
        y = y0 + 110
        for it in items:
            for i, ln in enumerate(wrap(d, it, bf, 740)):
                d.text((x + 24, y), ("• " if i == 0 else "   ") + ln, font=bf, fill=WHITE); y += 54
            y += 36
    img.save(path)


def render_closing(c, path):
    img, d = frame(c.get("caption", ""))
    d.text((110, 170), "WHAT DO YOU THINK?", font=F("bold", 44), fill=CYAN)
    d.rectangle([110, 235, 560, 243], fill=RED)
    f = F("black", 84)
    y = 300
    for ln in wrap(d, c["question"], f, 1650):
        d.text((110, y), ln, font=f, fill=WHITE); y += 105
    y += 50
    btn = F("bold", 44)
    for label, col in [("COMMENT BELOW", CYAN), ("SUBSCRIBE", RED)]:
        w_ = d.textlength(label, font=btn) + 70
        d.rounded_rectangle([110, y, 110 + w_, y + 80], radius=14, fill=col)
        d.text((145, y + 14), label, font=btn, fill=WHITE)
        y += 0
        # place second button to the right
        if label == "COMMENT BELOW":
            x2 = 110 + w_ + 40
            w2 = d.textlength("SUBSCRIBE", font=btn) + 70
            d.rounded_rectangle([x2, y, x2 + w2, y + 80], radius=14, fill=RED)
            d.text((x2 + 35, y + 14), "SUBSCRIBE", font=btn, fill=WHITE)
            break
    img.save(path)


def draw_icon(d, kind, cx, cy, s):
    """Simple generic line icons (no seals/logos)."""
    lw = max(6, s // 18)
    if kind == "container":
        d.rounded_rectangle([cx - s, cy - s * 0.55, cx + s, cy + s * 0.55], radius=10, outline=WHITE, width=lw)
        for i in range(1, 6):
            x = cx - s + i * (2 * s / 6)
            d.line([x, cy - s * 0.4, x, cy + s * 0.4], fill=WHITE, width=lw // 2)
        d.ellipse([cx + s * 0.35, cy - s * 1.15, cx + s * 1.05, cy - s * 0.45], fill=RED)
        d.text((cx + s * 0.7, cy - s * 0.8), "%", font=F("black", int(s * 0.5)), fill=WHITE, anchor="mm")
    elif kind == "shield":
        pts = [(cx, cy - s), (cx + s * 0.8, cy - s * 0.6), (cx + s * 0.7, cy + s * 0.3), (cx, cy + s), (cx - s * 0.7, cy + s * 0.3), (cx - s * 0.8, cy - s * 0.6)]
        d.line(pts + [pts[0]], fill=WHITE, width=lw, joint="curve")
        d.line([(cx - s * 0.3, cy), (cx - s * 0.05, cy + s * 0.3), (cx + s * 0.4, cy - s * 0.3)], fill=CYAN, width=lw)
    elif kind == "gavel":
        d.rounded_rectangle([cx - s * 0.8, cy - s * 0.8, cx + s * 0.1, cy - s * 0.3], radius=8, outline=WHITE, width=lw)
        d.line([cx - s * 0.35, cy - s * 0.3, cx + s * 0.6, cy + s * 0.8], fill=WHITE, width=lw)
        d.rectangle([cx - s, cy + s * 0.85, cx + s * 0.2, cy + s], fill=RED)
    else:  # capitol-free generic "ballot"
        d.rectangle([cx - s * 0.8, cy - s * 0.2, cx + s * 0.8, cy + s], outline=WHITE, width=lw)
        d.rectangle([cx - s * 0.5, cy - s, cx + s * 0.5, cy - s * 0.1], outline=CYAN, width=lw)
        d.line([cx - s * 0.5, cy - s * 0.2, cx + s * 0.5, cy - s * 0.2], fill=WHITE, width=lw)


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
    size = 220
    while size > 60:
        f = F("black", size)
        if max(d.textlength(l1, font=f), d.textlength(l2, font=f)) <= 1150:
            break
        size -= 4
    y = 150
    d.text((60, y), l1, font=f, fill=WHITE)
    d.text((60, y + int(size * 1.08)), l2, font=f, fill=RED)
    ybar = y + int(size * 2.2) + 30
    d.rectangle([60, ybar, 420, ybar + 14], fill=CYAN)
    draw_icon(d, s.get("thumb_icon", "ballot"), 1085, 600, 80)
    img.save(path)


def tts(text, voice, wav):
    subprocess.run([sys.executable, "-m", "piper", "-m", voice, "-f", wav, "--sentence-silence", "0.35"],
                   input=text.encode(), check=True, capture_output=True)
    with wave.open(wav) as w:
        return w.getnframes() / w.getframerate()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("--voice", required=True); ap.add_argument("--out", default="out")
    ap.add_argument("--style", choices=["stick", "slides"], default="stick",
                    help="stick = animated stick-figure explainer (default, pipeline/stick.py); slides = original stills")
    a = ap.parse_args()
    if a.style == "stick":
        sys.exit(subprocess.run([sys.executable, os.path.join(HERE, "stick.py"), a.script, "--voice", a.voice,
                                 "--out", a.out]).returncode)
    s = json.load(open(a.script))
    os.makedirs(a.out, exist_ok=True)
    work = os.path.join(a.out, "work"); os.makedirs(work, exist_ok=True)
    items = [("title", s["title_narration"], lambda p: render_title(s, p))]
    for i, sl in enumerate(s["slides"]):
        items.append((f"s{i}", sl["narration"], lambda p, sl=sl: render_bullets(sl, p)))
    items.append(("debate", s["debate"]["narration"], lambda p: render_debate(s["debate"], p)))
    items.append(("closing", s["closing"]["narration"], lambda p: render_closing(s["closing"], p)))
    segs = []
    for name, narr, render in items:
        png, wav, mp4 = (os.path.join(work, name + ext) for ext in (".png", ".wav", ".mp4"))
        render(png)
        dur = tts(narr, a.voice, wav) + 0.9
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", png, "-i", wav, "-af", "apad",
                        "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-r", "30",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", mp4], check=True)
        segs.append(mp4)
    lst = os.path.join(work, "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in segs))
    out = os.path.join(a.out, s["slug"] + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    "-movflags", "+faststart", out], check=True)
    render_thumb(s, os.path.join(a.out, s["slug"] + "_thumb.png"))
    print(out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    main()
