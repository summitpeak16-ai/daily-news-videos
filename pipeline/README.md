# Daily news video pipeline

Three renderers, all free (Piper TTS + Pillow + ffmpeg):

| Script | Output | Use |
|---|---|---|
| `premium.py` | `<out>/<slug>_premium.mp4` (1920x1080) + `<out>/<slug>_chapters.txt` | Main daily video: kinetic hook, animated bullets synced to narration, optional animated timeline, split-screen debate, burnt-in captions, progress bar, music bed ducked under voice, loudness-normalised. |
| `shorts.py` | `<out>/<slug>_short.mp4` (1080x1920, ~45 s) | Vertical Short: story-style segment bar, one animated fact card per beat, word-by-word highlighted captions. |
| `build.py` | `<out>/<slug>.mp4` + `<out>/<slug>_thumb.png` | Daily entry point. **Default `--style stick`** runs `stick.py`; `--style slides` gives the original static slideshow. |
| `stick.py` | `<out>/<slug>.mp4` + `<out>/<slug>_thumb.png` + `<out>/work/<scene>.png` keyframes | Animated stick-figure explainer from the same daily schema: a narrator walks in and points at bullets as they appear on a whiteboard, cyan/red podium figures for the debate, animated comment/subscribe close. `--suffix _stick` for re-renders of past videos. |

Run each as `python3 pipeline/<script>.py scripts/DATE.json --voice /home/claude/voices/en_US-ryan-high.onnx --out /home/claude/out`.
`common.py` holds shared helpers. Full reference script: `scripts/2026-11-27.premium.json`.

## Script fields added for premium/shorts (on top of the daily schema)

```json
"hook": {
  "line1": "A SECOND JUDGE",          // white, huge; keep each line <= ~16 characters
  "line2": "JUST BLOCKED IT.",        // red
  "sub": "Trump's newest birthright citizenship order",
  "narration": "1-2 punchy sentences that state the news."
},
"title_narration": "Short line: 'This is your daily political briefing. Here is what ...'",  // the hook already states the news

"timeline": {                          // OPTIONAL - only for a real, confirmed sequence of dated events
  "after_slide": 1,                    // inserted after this slide index (0-based)
  "title": "How We Got Here",
  "caption": "Sources: ...",
  "narration": "3-4 sentences walking through the sequence.",
  "nodes": [["2025", "First order", "Broad limits on citizenship"], ["JUNE 2026", "Supreme Court", "Strikes first order down"]]
                                       // 3-5 nodes; [date label (short, caps), label (2-3 words), description (<= 4 words)]
},

"short": {"beats": [                   // 5-6 beats, about 45 seconds total
  {"kicker": "BREAKING DOWN", "big": "BLOCKED", "color": "red",      // color: red | white | cyan
   "sub": "One-line context, <= 90 characters",
   "narration": "One or two sentences spoken during this card."}
  // last beat: kicker "YOUR TURN", big "?", color "cyan", the closing question, then "Comment below, and follow for a daily briefing."
]}
```

Rules of thumb: `big` is 1-3 words (a number, verdict or name) and is auto-fitted; bullets stay <= ~90 characters;
every fact in hook/timeline/short must come from the fact-checked slides (2+ reputable outlets).
