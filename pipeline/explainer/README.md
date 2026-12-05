# Animated explainer format (TED-Ed-style), from Dec 4, 2026

Flat 2D illustrated scenes drawn in code (pycairo): muted earthy palette, paper grain, slow camera push-ins with parallax,
crossfades between shots, characters and props that animate (signing, vote seats filling, turbines spinning, power lines drawing).
No bullet slides: key facts appear as small paper fact cards. Soft piano bed, light whoosh/pop effects, Kokoro voice.
Generic figures only: no likenesses of real politicians, no logos or official seals.

## Build
```
pip install --break-system-packages pycairo kokoro-onnx soundfile numpy
mkdir -p /home/claude/voices/kokoro && cd /home/claude/voices/kokoro
curl -sSL -O https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -sSL -O https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
cd /home/claude/daily-news-videos
# 1) preview stills first (unit:second; 0 = title, 1..n = slides, then debate, closing):
python3 pipeline/explainer/engine.py scripts/DATE.json --out /home/claude/out --preview 0:3,1:6,2:10
# 2) full render (~3 min on 2 cores):
python3 pipeline/explainer/engine.py scripts/DATE.json --out /home/claude/out
```
Outputs `<out>/<slug>.mp4` (1920x1080, 30 fps, -15 LUFS) and `<out>/<slug>_thumb.png` (1280x720).
Per-unit clips and narration are cached in `<out>/work_<slug>/`; delete a unit's `NN_name.mp4` (or pass `--only 3,4`) to re-render it.
Kokoro narration runs ~4:40 for ~650 words; keep scripts at 500–650 words so videos stay under 5 minutes.

## Script additions (on top of the daily schema in scripts/2026-11-26.json)
Every slide gets `shots` (the pictures) and optional `facts` (the cards). Times are **beats**: `0` = first sentence of that
slide's narration starts, `2` = third sentence, `2.5` = halfway through the third sentence. Shot 0 always starts at 0.
```json
"title_shots": [{"type": "capitol", "mood": "dusk", "at": 0}, {"type": "us_map", "mode": "projects", "at": 1, "start": 1}],
"slides": [{ ..., 
  "shots": [{"type": "signing", "at": 0, "clap_at": 0.75}, {"type": "chamber", "at": 1, "house_at": 1, "senate_at": 1.5, "house": [249, 176], "senate": [62, 33]}],
  "facts": [{"text": "Signed Thursday, Dec. 3", "sub": "optional second line", "at": 0, "delay": 1.2, "color": "2f6f73"}],
  "facts_pos": "tl"   // tl | tr | bl | br
}],
"debate": {..., "left_at": 0, "right_at": 1},     // beats where supporters / critics narration begins
"closing": {..., "question_at": 1},
"thumb": {"unit": 1, "t": 5.5}                     // which frame becomes the thumbnail background
```
Fact cards: ≤ 45 characters, sub ≤ 60; at most 3 per slide; every card must restate a fact confirmed by 2+ outlets.
Change shots every 1–2 sentences (roughly every 8–15 s). Preview the busiest moments before rendering.

## Shot library (pipeline/explainer/shots.py) and params
| type | picture | params |
|---|---|---|
| `capitol` | domed legislature exterior | `mood` day/dusk/night, `calendar` ["HEADER","BIG"], `calendar_at` |
| `us_map` | lower-48 map | `mode` "projects" (energy/infrastructure icons pop up) or "grid" (power lines draw between cities), `start` |
| `signing` | ceremony hall, official signs a bill, onlookers | `clap_at`, `bubble_at` (speech bubble: coins + up arrow) |
| `chamber` | House + Senate vote arcs with live counts | `house` [yes,no], `senate` [yes,no], `house_at`, `senate_at` |
| `coalition` | bipartisan handshake, supporters/opponents walk in with signs | `support_at`, `oppose_at`, `label_l`, `label_r` |
| `paperwork` | towering paperwork, flipping calendar, clock | `target_at`, `shrink_at`, `calendar` ["TARGET","2 YRS"] |
| `river_gate` | pipeline, barrier gate lifts over a river | `open_at` |
| `courthouse` | courthouse, lawyer, day counter, gate closes | `count_at`, `days`, `close_at` |
| `permit` | permit stamped APPROVED, then padlocked | `stamp_at`, `lock_at` |
| `both_ways` | split screen pipeline / wind farm, both padlocked | `lock_at` |
| `datacenter` | grid feeding a data center; coins flow back; residents with signs | `pay_at`, `people_at` |
| `wind_farm` | spinning turbines; some stop behind barrier tape | `block_at`, `people_at` |
| `law_building` | agency building, glowing law document, check mark | `doc_at`, `check_at` |
| `debate` | balance scale, supporter/critic figures, point cards (auto from `debate`) | — |
| `closing` | sunrise hilltop, question, comment/subscribe buttons (auto from `closing`) | — |

New stories will need new shots (courts, elections, budgets, borders, military, trade...). Add them to `shots.py` using the
helpers in `art.py` (person, capitol, columns_facade, us_map, calendar, clock, coin, padlock, flag, house, turbine, pylon...)
and register them in `SHOTS`. Keep figures generic and never draw a real politician's likeness.
