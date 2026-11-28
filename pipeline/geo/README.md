# DonBrer GeoPolitics — "The Last 24 Hours in Geopolitics" Short

Daily 9:16 YouTube Short (~85–95 s) on a flying 3D globe. Free tools only (Piper TTS, numpy/Pillow, ffmpeg).
Reference format: Motion Media's daily geopolitics roundups (e.g. youtube.com/shorts/nSJkadw-PXo) — we replicate the
format and pacing with original graphics; we never copy their footage, logos, scripts or branding.

## Build
```
sh pipeline/geo/fetch_assets.sh                      # NASA Blue Marble + Natural Earth borders -> assets/ (≈5 s)
curl -sSL -o /home/claude/voices/en_GB-alan-medium.onnx      https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium/en_GB-alan-medium.onnx
curl -sSL -o /home/claude/voices/en_GB-alan-medium.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium/en_GB-alan-medium.onnx.json
python3 pipeline/geo/geo_engine.py scripts/geo/DATE.json --voice /home/claude/voices/en_GB-alan-medium.onnx --out /home/claude/geo_out
# preview stills first: add --preview 1,3,12,40,70,88  (writes prev_*.jpg, no video)
```
Output: `<out>/<slug>.mp4` (≈45 MB, 1080x1920, -14 LUFS). Render ≈5–6 min. Delete `<out>/<slug>_narr.npz` after editing the script text.

## Style (do not drift from this)
- **0–3 s hook:** globe zooms in from space; title "THE LAST **24 HOURS** / IN GEOPOLITICS" ("24 HOURS" red); VO: "Here's what happened in the last *twenty four hours* in geopolitics."
- **10 stories, 10 different countries**, ~8 s each, ordered as a geographic route (e.g. USA → UK → Baltics → Russia → Ukraine → Israel → Gulf → Iran → China → Japan). Priority regions: Middle East / Iran war, USA, Europe vs Russia (Baltics, Russian border, NATO), Israel, China/Taiwan, Japan.
- Each story: camera flies along a red great-circle route; country highlighted (red = aggressor/source of threat, blue = target/ally); red pin + label pill (PLACE · DETAIL); news card lower-centre (COUNTRY · SOURCE A · SOURCE B + our own one-line headline).
- **Captions** top third, Inter Black, ≤3 words, keywords red (mark them with `*asterisks*` in the script).
- **Voice** en_GB-alan-medium, `--speed 0.8` (fast, urgent, serious). Music: dark drone + low kick; whooshes on flights; soft pop when cards land. Never add high-pitched ticks/beeps.
- **Outro:** globe pulls back; DONBRER / GEOPOLITICS (red) logo; follow card with @DonBrerGeoPolitics clicking to "Following"; VO: "Follow *DonBrer GeoPolitics* for your daily geopolitical update."

## Script JSON (scripts/geo/DATE.json) — see 2026-11-28.json
Top level: date, slug (`DATE-geo-24h`), brand ["DONBRER","GEOPOLITICS"], handle, intro, outro, stories[10].
Story: country (caps), place (caps label), lat, lon (pin + camera target), zoom (globe radius px: 1500 continent, 2400–2600 region, 3200–3400 small country),
hl [[ADM0_A3, "red"|"blue"], ...], card (≤90 chars, our words), sources ("Outlet · Outlet"), text (1–2 sentences, 20–28 words, `*keywords*`).
Total narration ≈230–260 words → ~90 s.

## Editorial rules
- Stories from the last ~24–36 hours. Every fact confirmed by **two reputable outlets**; claims by governments/militaries/armed groups are attributed ("Russia says", "the Houthis claim").
- Urgent tone is fine; never state escalation that didn't happen (no fake "WW3 has begun"). Titles may use questions/threat lists only if each item is real.
- No outlet footage/screenshots, logos, official seals, or photos of real politicians. Optional b-roll only from public-domain/open-licence sources (DVIDS, Wikimedia Commons) with credit.

## Publish (YouTube via Zapier)
upload_video: title `The Last 24 Hours in Geopolitics: <3–4 biggest hooks> #shorts` (≤100 chars), privacy public, category 25,
made_for_kids false, notify_subscribers true, default_language/default_audio_language "en", 15–20 tags (geopolitics, world news,
last 24 hours, + story keywords), description = one flag-emoji line per story + "Every story is confirmed by at least two reputable outlets." + SOURCES + follow line + #geopolitics #worldnews #news.
