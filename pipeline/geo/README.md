# DonBrer GeoPolitics — daily "last 24 hours" world-news Short (FORMAT v2, from 2026-12-04)

Daily 9:16 YouTube Short (~80–90 s) on a flying 3D globe. Free tools only (Kokoro TTS, numpy/Pillow, ffmpeg).
Channel: Don Brer Politics — handle **@DonBrerStudios** (never write @DonBrerGeoPolitics; that handle does not exist).

## Why v2 exists (read this)
From Dec 2, 2026 new Shorts got ZERO feed distribution (0 views, never tested) while Nov 28–Dec 1 got 1.2–1.7k each.
The format was a fixed template with a robotic TTS voice and the generic title "The Last 24 Hours in Geopolitics",
which 20–25 other (mostly automated) channels post every day. YouTube's inauthentic / mass-produced content signals
target exactly that. v2 therefore: natural voice, a unique hook every day, fewer stories, an original closing "take",
a specific headline title, and never re-uploading or posting late. Do not drift back to v1.

## Build
```
sh pipeline/geo/fetch_assets.sh                      # NASA Blue Marble + Natural Earth borders -> assets/ (≈5 s)
pip install --break-system-packages kokoro-onnx soundfile numpy
mkdir -p /home/claude/voices/kokoro && cd /home/claude/voices/kokoro
curl -sSL -O https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -sSL -O https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
python3 pipeline/geo/geo_engine.py scripts/geo/DATE.json --voice kokoro:/home/claude/voices/kokoro:am_michael --speed 1.25 --out /home/claude/geo_out
# preview stills first: add --preview 1,4,<story starts+2.5>,<take start+1>,<last second>  (writes prev_*.jpg, no video)
```
Output: `<out>/<slug>.mp4` (1080x1920, -14 LUFS). Render ≈5–6 min. Delete `<out>/<slug>_narr.npz` after editing the script text.
Fallback only if Kokoro cannot be installed: Piper en_GB-alan-medium, `--speed 0.8` (say so in the report).

## Style
- **0–3 s hook (new every day):** globe zooms in; the title card shows TODAY'S biggest story as a 2-line hook (`hook`: [white line, red line],
  each ≤ 18 characters, e.g. ["RUSSIA ARMING", "IRAN'S MISSILES?"]). VO `intro` = ONE punchy sentence (≤ 20 words) stating that story,
  then "Here's the last 24 hours." Never open with "Here's what happened in the last twenty four hours in geopolitics."
- **8 stories, 8 different countries**, ~9 s each, geographic route. The hook story is one of them, told with a NEW detail.
  Priority regions: Middle East / Iran war, USA, Europe vs Russia (Baltics, NATO), Israel, China/Taiwan, Japan.
- Each story: camera flies along a red great-circle route; country highlighted (red = aggressor/source of threat, blue = target/ally);
  red pin + label pill (PLACE · DETAIL); news card lower-centre (COUNTRY · SOURCE A · SOURCE B + our own one-line headline).
- **Take (new):** after the last story, `take` = one original sentence (18–28 words) connecting today's stories — analysis, not opinion on
  parties or people; must follow from the sourced facts (e.g. "The thread tying today together: Russia's war is spilling outward…").
- **Captions** top third, ≤3 words, keywords red (`*asterisks*`).
- **Voice** Kokoro `am_michael`, `--speed 1.25`. Music: dark drone + low kick; whooshes on flights; soft pop when cards land.
- **Outro:** DONBRER / GEOPOLITICS logo; follow card with handle `@DonBrerStudios`; VO "Follow *DonBrer GeoPolitics* so you never miss a day."
- Vary wording every day: never reuse yesterday's hook, take or story phrasing.

## Script JSON (scripts/geo/DATE.json) — see pipeline/geo/reference_v2.json
Top level: date, slug (`DATE-geo-24h`), brand ["DONBRER","GEOPOLITICS"], handle "@DonBrerStudios", hook [2 lines], intro, take, outro, stories[8].
Story: country (caps), place (caps label), lat, lon, zoom (1500 continent, 2400–2600 region, 3200–3400 small country),
hl [[ADM0_A3, "red"|"blue"], ...], card (≤90 chars, our words), sources ("Outlet · Outlet"), text (1–2 sentences, 18–24 words, `*keywords*`).
Total narration ≈190–210 words → ~80–90 s. If over 95 s, cut words (do not exceed --speed 1.3).

## Editorial rules
- Stories from the last ~24–36 hours. Every fact confirmed by **two reputable outlets**; claims by governments/militaries/armed groups are attributed.
- Urgent tone is fine; never state escalation that didn't happen. Hooks/titles may be questions only if the underlying report is real.
- No outlet footage/screenshots, logos, official seals, or photos of real politicians.

## Publish (YouTube via Zapier) — ON TIME ONLY
- Post at 12:30 AM PT. If the run fails or is late, post it as soon as it is ready THE SAME NIGHT; if it would go out after 6:00 AM PT,
  do not post it at all (stale news on a crowded topic gets no distribution). NEVER delete and re-upload a Short.
- title: the specific hook headline, ≤ 70 chars, 1 emoji, ending " #shorts" (e.g. "Is Russia Helping Iran Build ICBMs? 🚀 Rubio Warns War Could Spread #shorts").
  Do NOT start with "The Last 24 Hours in Geopolitics".
- privacy public, category 25, made_for_kids false, notify_subscribers true, default_language/default_audio_language "en",
  15 tags (specific story keywords first, then geopolitics, world news, news today).
- description: line 1 = the hook story in one sentence + "Plus 7 more stories from the last 24 hours:", blank line, one flag-emoji line per story,
  blank line, a comment question, blank line, "Every story is confirmed by at least two reputable outlets.", SOURCES line,
  blank line, "Subscribe to @DonBrerStudios for the world in 90 seconds, every day.", blank line, 4–5 specific hashtags (#geopolitics #worldnews + topics).
