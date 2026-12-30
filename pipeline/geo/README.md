# DonBrer GeoPolitics — daily ONE-MAP explainer Short (FORMAT v4, from 2026-12-21)

## FORMAT v4 — READ FIRST (approved by the user 2026-12-20; where it conflicts with anything below, v4 wins)
**Why.** 22 Shorts in a row stopped at 1,008–2,236 views (median ~1,200). Only ~65% of views are "engaged"; 25–32% of the audience was gone
a fifth of the way in (v3 spent ~9 s zooming over dark ocean with no captions); 40–45% of the remaining viewers left during the logo/subscribe outro.
This is the "1K view jail": the test audience does not stay, so the feed stops. Lessons came from five creator videos plus our own analytics.

**The 10-Short test (2026-12-21 to about 2026-12-30).** Keep the format constant so the result means something. Judge on stayed-to-watch (Studio, goal 80%+),
average percentage viewed, subscribers per 1,000 views, and views at 24 h. If the median is still under 2,000 after 10 Shorts,
tell the user and propose a change of visual style or voice (their own recorded voice is an option they have not decided on). Never promise 10k views.

**Script rules**
1. **60–75 seconds, about 150–175 words**, at `--speed 1.15`. Hard limits 55–80 s.
2. **`open` = the paradox in the first 2 seconds, 12–20 words, on the map.** No greeting, no "Look at the map", no scene-setting. The news peg goes in beat 1.
   A stranger with no background must see why it matters. It must be true as stated.
3. **5–6 beats** (`stories`), 1–2 short sentences each, every beat adding something new. Keep one or two history beats with a `year`,
   "But here's the strangest part" at about 50–60%, one attributed both-sides beat and, where it fits, the US stakes.
4. **Something moves every 2–3 seconds:** use `cam2`, `measure`, `pins`, `year` or a card in any beat longer than ~7 s.
5. **`close` = the binary question only, under ~15 words. End there.** No "tell me in the comments", no "subscribe", no thanks, no logo.
   The camera returns to the opening shot so the Short loops. The question and comment prompt go in the description.
6. **Subscribe prompt = the on-screen chip only** (`subscribe_beat`: 1-based index of the twist beat in `stories`). Do not say it aloud.

**Voice (user request 2026-12-29): use Chatterbox from now on, not Kokoro.** `pip install --break-system-packages chatterbox-tts`
(weights download from Hugging Face on first use), then build with `--voice chatterbox --speed 0.92` (the default Chatterbox voice is male;
`--voice chatterbox:/path/ref.wav` clones a reference voice; `CB_EXAG`/`CB_CFG` env vars tune emotion and pacing). On CPU it runs about
6× slower than real time, so the narration takes ~6 min before the ~6 min render. Speed is applied with ffmpeg atempo; pick it so the Short lands at 60–75 s.
Kokoro (`--voice kokoro:...:am_michael --speed 1.15`) is the fallback only if Chatterbox cannot be installed.

**Topics.** The strongest hooks are broad and nearly evergreen, with a news peg from the last 7 days: nuclear sites, hidden or strange bases, submarines and gaps,
"why can't X…", "could X…", US vs Russia. Plain news recaps and stories needing background usually flop, for us and for Great Circle
(19 of its last 40 passed 10k; 11 of 40 stayed under 3k, so misses are normal). Add an angle nobody else has: a document, a number, an odd fact.
The fact, attribution and no-invented-escalation rules below are unchanged. The Dec 12–18 campaign is over; none of its Shorts passed 10k.

**Channel focus.** Only map geopolitics on this channel. The daily Congress explainers are paused during the test.

**JSON** (`pipeline/geo/reference_v4.json` is the reference): `format` "v4", `hook` [2 lines ≤18 chars], `title`, `question`, `subscribe_beat`,
`open` {country, place, lat, lon, zoom, hl, text}, `stories` [5–6 beats, same fields as v3 plus optional `cam2` {lat, lon, zoom}: the camera glides there mid-beat],
`close` {text}. No `intro`/`outro`. In stills check 0 s, 1.5 s, each beat, each `cam2` position, the chip and the last frame.

---
# Background: FORMAT v3 (2026-12-04 to 2026-12-20). Audience, visual grammar, build, editorial and publishing rules still apply.

Daily 9:16 YouTube Short (~90–120 s) on our 3D globe: ONE news-pegged story explained through geography.
Free tools only (Kokoro TTS, numpy/Pillow, ffmpeg). Channel: Don Brer Politics, handle **@DonBrerStudios**.

## Why v3 exists (read this)
- Nov 28–Dec 1 the old "last 24 hours" roundups each got one ~1.2–1.7k-view test batch and never spread
  (≈38% swiped away instantly, ~0.1% shares); from Dec 2 YouTube stopped testing them. 20+ automated channels post the same roundup daily.
- The benchmark is Great Circle (@GreatCircleYT): started Sep 24, 2026, 5.8M views / 13.4k subs in 10 weeks with ONE map-explainer Short a day.
  Their winners (50k–120k): "Could NATO Shut Russia's Baltic Door in Hours?", "Why Russia's Navy Can't Leave Home Without Passing Japan",
  "Why NATO Can't Send Its Navy Into the Black Sea", "Why Russia Has a Town Inside NATO", "Why Israel Won't Give Back the Golan".
  Their losers (1–5k): plain news recaps without a geographic puzzle ("How the US Navy Is Blockading Iran", "Iran Just Deleted Its Missile Limit").
- We copy the FORMULA, never their topics, scripts, maps or wording. Check their recent titles and pick a different angle.

## CAMPAIGN Dec 12–18, 2026: "Russia vs Europe, the war nobody wants" (7 Shorts; goal: first Short past 10k views)
The user asked for 7 Shorts in a row that play on the audience's fear of a wider war between Russia and Europe/NATO (a "World War 3" scenario).
From 2026-12-19, go back to the normal mix of regions and report whether any campaign Short passed 10k views.
- **Topic each day:** Russia vs NATO/EU/Ukraine only: flashpoints (Suwałki Gap, Kaliningrad, Narva, the Baltic Sea cables, the Finnish border, Moldova/Transnistria, the Black Sea, Belarus), drones or missiles landing on NATO soil, sabotage, war plans, troop build-ups, nuclear threats, Article 5.
  Always pegged to news from the last 7 days. Don't repeat a flashpoint within the campaign unless there is a major new development.
- **Tone: tense, high-stakes, ominous.** The question every Short answers is "how could this spiral into a war between Russia and NATO, and how close are we?"
  Titles like "The 40-Mile Gap Where a NATO–Russia War Could Start", "What Happens If a Russian Drone Kills Someone in Poland?", "How Fast Could Russian Tanks Reach…".
  Hooks are short and alarming ("ONE MISTAKE / AND IT'S ARTICLE 5"). Use the pressure of the clock and the map (minutes of missile flight, miles to the border, hours to reinforce), and include the US stakes (US troops in Europe, Article 5 obligations).
- **Fear must come from real facts, never from invention.** This is a hard line, because one debunked claim costs the channel the trust of exactly this audience, and YouTube limits misleading content.
  - Say "World War 3" or "war with NATO" only as the risk or question ("could this be how it starts?"), or when quoting a named official or expert who warned of it. Never state that war is coming or likely in our own voice.
  - Attribute every threat and warning (Rutte, Medvedev, Kremlin, a defence ministry, a think tank). Report Russia's denials. Include the deterrent side in one beat (NATO troops, Article 5, what has kept the peace).
  - No invented scenarios presented as news, no fake numbers, no stock nuclear-blast imagery, no fake "breaking" framing.
- **Closing question** stays genuinely open and on the stakes ("Is NATO ready for this, or is the gap its weak spot?").
- **Description** keeps the factual sentences. Don't add claims that aren't in the video.

## Who is watching (YouTube Studio, last 28 days to 2026-12-12; "All" tab, which is mostly Shorts views)
- **95% male, 76% aged 45+, 57% aged 55+ (65+ is the biggest group at 33.5%).** Under 25 is about 1%.
- **60% United States**, then UK 4.6%, Canada 3.5%, India 3.0%, Australia 2.4%, so about 70% from English-speaking countries.
- **99.5% of watch time is from non-subscribers.** Views come almost entirely from the Shorts feed, so turning viewers into subscribers is the weak spot.
- 79% mobile, 7% tablet, 6.5% TV. 97% watch with no subtitles or CC, so the voice and the burned-in captions carry the story.
- Viewers are active through the US daytime and evening (about 5 AM–9 PM PT). The overnight hours are the quietest.
- Best performer so far: "Why NATO Defends Finland From a Base in Sweden" (2.1k views in 2 days, 41 likes, 8 comments; the others had 0–2 comments).
  It had a paradox anyone can get from two country names, Russia vs NATO, and a simple closing question that people could argue about.

**What this means for every script:**
1. **Pick stories with US stakes or a Russia-vs-the-West angle**, such as US bases, the US Navy, NATO, oil prices, Iran or China vs America.
   When a story is about Asia or the Middle East, show why it matters to America.
2. **Use Cold War and WWII history** for the year-stamp flashbacks (1945, 1962, the Berlin Wall, the Soviet Union). This audience lived through them or grew up on them.
3. **Use American units and reference points:** miles, and comparisons like "about the distance from New York to Washington" or "about as wide as Long Island Sound".
4. **Keep the hook plain**, a paradox understood from two place names ("DEFEND FINLAND / FROM SWEDEN?"). Avoid slang, memes and Gen-Z phrasing.
5. **End with a closing question an older man has an opinion on** ("close enough, or too far?", "should the US…?") and ask for comments in plain words. Comments drove the Finland Short.
6. **Ask for the subscribe in YouTube words, not TikTok words.** The outro ends with "Tell me in the comments, and subscribe for a new map every day." ("follow" is TikTok language).
7. Keep the captions large and high-contrast for older eyes, and don't rush the voice. If the full video runs under 100 s, try `--speed 1.10`.

## What makes it work (apply every day)
1. **One story, one map.** A current news event (last ~1–7 days) that has a GEOGRAPHIC PUZZLE: a chokepoint, strait, gap, enclave, island,
   border river, buffer zone, distance, pipeline, base, "why can't X just…". Russia/NATO, Iran/Gulf, Israel, China/Taiwan/Japan, Arctic do best.
2. **Title = curiosity question or surprising claim**, 40–70 chars, 1–2 flag emojis, no "#shorts", no date:
   "Why…", "How…", "Could…", "What happens if…", "The ___ that ___". Never "The Last 24 Hours…".
3. **Script (~250–300 words, 90–120 s), this exact arc:**
   - 0–5 s cold open: the news peg + the paradox in 1–2 sentences ("Last month, drones sank a ship off a NATO country, and NATO's navies can't sail in to stop them.").
   - "Look at the map. This is ___, and this is ___." Orient the viewer; every beat points at something on screen.
   - The geography with hard numbers: widths, distances, percentages ("just 22 miles wide", "two of every five barrels").
   - 1–2 history flashbacks with a year stamp and a vivid detail (a battle, a treaty, a steel net, a lost fleet).
   - "But here's the strangest part…" twist.
   - Back to today: what each side says, attributed, with the latest development.
   - Close with the binary question that echoes the title ("So, is this gulf Russia's lifeline, or its trap?"), then
     "Tell me in the comments, and subscribe for a new map every day."
4. **Description:** 2–3 factual sentences with the key numbers, blank line, the binary question + "Tell me in the comments 👇",
   blank line, 6–9 hashtags ending with #Geopolitics #Maps #Shorts.
5. **Post once a day, 12:30 AM Pacific** (user moved it back from 5:30 AM on 2026-12-14), category 22 (People & Blogs), on time, never re-uploaded.

## Visual grammar (geo_engine.py)
- Hook card = the title question in 2 lines (`hook`, each ≤ 18 chars). `arcs: false` (no route lines between beats).
- 6–9 beats (`stories`), each a camera position: lat, lon, zoom (2400 region · 4000–6000 country · 8000–12000 strait/city; borders are drawn as crisp vectors),
  `hl` highlighted countries (red = threat/aggressor, blue = target/ally), `place` (red pin label at lat/lon — put the pin ON the thing named).
- Optional per beat: `pins` [[lat, lon, "LABEL"], ...] extra white pins; `measure` [{"a":[lat,lon],"b":[lat,lon],"label":"22 MILES"}] dashed yellow
  distance line (compute the number with haversine, round, say "about"); `year` "1943" big gold stamp for history beats;
  `card` + `sources` lower-third fact card (use for the attributed claims and news facts; skip on pure-geography beats).
- `tagline` "ONE MAP. ONE STORY. EVERY DAY.", outro VO = the binary question + comments/follow line.
- Captions top third, ≤3 words, `*keywords*` red. Voice Kokoro `am_michael` `--speed 1.15`.

## Build
```
sh pipeline/geo/fetch_assets.sh
pip install --break-system-packages kokoro-onnx soundfile numpy
mkdir -p /home/claude/voices/kokoro && cd /home/claude/voices/kokoro
curl -sSL -O https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -sSL -O https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
python3 pipeline/geo/geo_engine.py scripts/geo/DATE.json --voice kokoro:/home/claude/voices/kokoro:am_michael --speed 1.15 --out /home/claude/geo_out
```
Full render ≈ 8 min — run it with nohup in the background and poll (a single Bash call times out at 10 min).
Preview first with `--preview t1,t2,...` (writes prev_*.jpg). Delete `<out>/<slug>_narr.npz` after editing text.
Reference script: pipeline/geo/reference_v3.json. (v1/v2 roundup scripts in scripts/geo/ up to 2026-12-04 are history, not templates.)

## Script JSON (scripts/geo/DATE.json)
date, slug (`DATE-geo`), format "explainer", brand ["DONBRER","GEOPOLITICS"], handle "@DonBrerStudios", tagline, arcs false, hook [2 lines],
title, question, intro (cold open), stories [6–9 beats: country, place, lat, lon, zoom, hl, text (+ optional pins, measure, year, card, sources)], outro.

## Editorial rules
- Every fact confirmed by two reputable outlets (history facts: two reputable sources such as Britannica, BBC, AP, official records).
  Claims by governments, militaries and armed groups are attributed ("Warsaw says", "Russia denies").
- Present both sides' cases on contested questions; the closing question is genuinely open. No invented escalation.
- No outlet footage/screenshots, logos, official seals, photos of real politicians, or other channels' maps/graphics.

## Publish (YouTube via Zapier, connection 02e459c1-e152-8432-b55a-660eeedf01c2 = Don Brer Politics)
title (as above), privacy public, category_id 22, made_for_kids false, notify_subscribers true, default_language/default_audio_language "en",
12–15 tags (places and actors first, then geopolitics, maps, world news), description (as above). Post at 12:30 AM PT; if not ready by then,
post as soon as ready the same day; never post a script older than 36 h, never delete and re-upload.
