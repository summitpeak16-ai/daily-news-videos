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
| `coalition` | bipartisan handshake, supporters/opponents walk in with signs | `support_at`, `oppose_at`, `label_l`, `label_r`, `plain` (true = suited lawmakers, no hats/signs) |
| `paperwork` | towering paperwork, flipping calendar, clock | `target_at`, `shrink_at`, `calendar` ["TARGET","2 YRS"] |
| `river_gate` | pipeline, barrier gate lifts over a river | `open_at` |
| `courthouse` | courthouse, lawyer, day counter, gate closes | `count_at`, `days` (0 = no counter), `close_at`, `calendar` ["HEADER","BIG"] + `calendar_at` |
| `permit` | permit stamped APPROVED, then padlocked | `stamp_at`, `lock_at` |
| `both_ways` | split screen pipeline / wind farm, both padlocked | `lock_at` |
| `datacenter` | grid feeding a data center; coins flow back; residents with signs | `pay_at`, `people_at` |
| `wind_farm` | spinning turbines; some stop behind barrier tape | `block_at`, `people_at` |
| `law_building` | agency building, glowing law document, check mark | `doc_at`, `check_at`, `doc_title` (default "THE LAW") |
| `world_map` | world map; camera glides `view` → `view_to` ([lon, lat, px per degree], e.g. [-40, 44, 9] for the Atlantic) | `highlight` [{iso:[ISO3...], color, at}], `arrows` [{from:[lon,lat], to, at, color, bend}], `pins` [{text, lonlat, at}] |
| `timeline` | year line with nodes popping in (2–6) | `nodes` [{year, label, at}], `y` (line height, default 470; ~620 clears top-left fact cards), `pad` (end margins, default 200; ~340 for long labels) |
| `assembly` | 1700s–1800s hall, delegates at a table; one speaks, one signs with a quill | `speak_at`, `sign_at`, `hats` wig/tricorn/top/none |
| `army` | two armies march in with banners; smoke at the clash | `left`/`right` {color, hat (tricorn/shako/helmet), flag}, `clash_at` |
| `ships` | sailing ships cross the sea | `count`, `sail`, `flag`, `direction` 1/-1, `coast` |
| `throne` | throne room, generic crowned ruler, bowing courtiers, decree | `bow_at`, `decree_at` |
| `crowd` | town-square crowd raising fists/signs | `raise_at`, `period` old/modern, `signs`, `mood` |
| `document` | parchment titled e.g. "THE STAMP ACT", quill writing, wax seal | `title`, `seal_at`, `seal_text`, `x` |
| `courtroom` | courtroom interior: robed judge at a raised bench (generic scales emblem, flags), defense table left, prosecution right | `gavel_at`, `asks` ["LEFT","RIGHT"] + `asks_at` (speech bubbles), `verdict` "6 MONTHS" + `verdict_at` (+ `verdict_head`, `verdict_x`), `podium_at` (defendant walks to the lectern), `zoom` + `focus` [x,y] |
| `diary_email` | night home office: diary fills with notes beside a laptop; envelopes fly to a house; hooded hacker intercepts | `send_at`, `stamp_at` (CLASSIFIED), `hack_at`, `book_at` + `book` (title), `house_label` |
| `base_gate` | military base entrance: stone sign, guard booth, waving flag, barracks, soldiers walking | `sign` (e.g. "FORT HOOD"), `mood` day/dusk, `open_at` (barrier lifts, jeep drives in), `halfstaff` |
| `formation` | parade-ground infographic: n soldiers in dress uniform pop in, grouped with colored markers (no weapons drawn) | `n`, `count_at`, `groups` [[4,"LIVE ROUNDS","brick"],...] + `groups_at`, `heading` |
| `memorial` | dusk memorial wall: candles light one by one, flag lowers to half-staff, mourners with heads bowed | `n` (candles), `light_at`, `lower_at` |
| `livestream` | big screen with blinking LIVE badge + camera; figures from both parties object; CANCELED stamp | `label`, `outcry_at`, `cancel_at`, `stamp` |
| `court_ladder` | three court buildings climbing as steps; a case folder hops up; a stamp lands on each level | `levels` ["FEDERAL JUDGE","APPEALS COURT","SUPREME COURT"], `stamps` [{text, at, color}] |
| `statements` | split screen: official at a flag-flanked podium vs lawyer on courthouse steps, quote bubbles | `left`/`right` text, `left_at`/`right_at`, `left_head`/`right_head`, `drop` (px; lowers heads + bubbles below top fact cards) |
| `torch_pass` | sunset stage: grey-haired leader hands a flaming torch to the first of a line of younger figures; embers drift | `pass_at`, `label_l`, `label_r` |
| `announcement` | outdoor press event: city skyline with a generic tall tower, plain podium, speaker gesturing, family clapping behind, press cameras flashing | `flash_at`, `quote` + `quote_at` (speech bubble) |
| `secret_ballot` | closed-door vote: lawmakers drop slips into a ballot box; paper tally board counts up two bars | `tally_at`, `counts` [a, b], `labels` ["A","B"] |
| `senate_majority` | 100-seat arc: `base` seats fill, then `gain` seats flip one by one with a gold flash; big counter + "+N" badge | `base`, `gain`, `flip_at`, `label` |
| `three_reasons` | corkboard with three numbered paper cards popping in, each with an icon (family, clock, torch, flag, lock, privacy, badge, ?) | `cards` [{label, icon, at}] |
| `open_seat` | empty chamber chair + desk under a spotlight with a nameplate and pulsing "?"; hopefuls walk in and line up with "?" bubbles | `label`, `queue_at`, `n` |
| `shutdown` | federal building at night, clock ticking to midnight; windows go dark, CLOSED sign swings down, workers carry boxes out | `close_at`, `clock_label`, `calendar` ["SATURDAY","DEC 12"] + `calendar_at`, `essential_at` + `essential` (uniformed worker who stays, tag e.g. "NO PAY"), `stay_open` (true = lights never go out) |
| `two_bills` | rival funding plans on a desk: binders drop onto a teetering "SENATE PLAN" stack vs a slim "HOUSE PLAN" folder | `mode` both/senate/house, `blocks` [{label, at}], `slim`, `slim_at`, `slim_tag`, `tabs` [{label, at}], `label_l`/`label_r`, `quote` + `quote_at` |
| `farm` | crop rows, red barn + silo, tractor driving across; grocery bag, calendar and fuel pump pop in | `bag_at` + `bag` (default "SNAP"), `calendar` + `calendar_at`, `pump_at` + `pump` (default "E15") |
| `justices` | high-court bench: nine generic robed justices before a drape, lawyer at the lectern; the asker raises a hand | `asks` [{text, seat 0-8, at}] (bubbles, each fades when the next starts), `reply` + `reply_at`, `label` |
| `two_forms` | voter registration forms on a desk: FEDERAL FORM (pen ticks "I swear I am a U.S. citizen") vs STATE FORM (birth certificate clipped on, PROOF OF CITIZENSHIP tag) | `mode` both/federal/state, `x` (single-form position), `check_at`, `attach_at`, `doc`, `stamp` + `stamp_at`, `label_l`/`label_r` |
| `voter_rolls` | voter-roll ledger: magnifier scans rows, flagged rows struck out in red; QUIET PERIOD band + padlock drops, "DAYS BEFORE / 90" calendar | `scan_at`, `strike_at`, `quiet_at`, `quiet_label`, `days`, `cal_head`, `x`, `cal_x` |
| `vote_threshold` | paper tally board: YES / NO bars rise with ticking counters, optional dashed "60 NEEDED" line, PASSED/FAILED stamp | `yes`, `no`, `seats` (100; 435 for the House), `need` (0 = no line), `count_at`, `stamp` + `stamp_at`, `stamp_color` (teal/brick...), `stamp_y`, `label`, `x`, `need_side` ("right" moves the tag) |
| `funding_pipe` | war-funding pipeline: coins flow from a domed legislature along a pipe that forks to OFFENSIVE OPERATIONS (target) and DEFENSE (shield); a valve shuts the offensive branch (red X); supply crates stack up | `valve_at`, `crates_at`, `top`, `bottom`, `crates` (default "MUNITIONS") |
| `package_split` | year-end package of binders tied with a ribbon; ribbon snaps, binders fly one by one into a tray; the kept binder slides to a flagged door with a tag | `blocks` (labels, bottom first), `keep` (label kept; "" = none), `split_at`, `keep_at`, `keep_tag`, `later` (tray label; "" hides tray), `door` ("" hides door), `tag`, `tied` |
| `bridge` | stopgap as a rope bridge over a gorge: planks drop in, rails draw, banner swings up; a columned office on a wagon rolls across; calendars on both cliffs | `left`/`right` ["HEADER","BIG"] (default FUNDING ENDS/DEC 12, NEW DEADLINE/MAR 19), `label` (banner, "" hides), `build_at`, `cross_at`, `wobble`, `wagon` (false hides the parked wagon) |
| `senate_hold` | chamber interior: a lawmaker rises with a red HOLD sign while a wall clock races; a topic card (sun/moon) pops; sign lowers and a HOLD LIFTED badge appears | `hold_at`, `sign`, `topic` + `topic_at`, `lift_at`, `lift_label`, `clock_label` |
| `streak` | paper board: n tiles pop in with checks while a counter climbs ("65 YEARS IN A ROW"); a final "THIS YEAR ?" tile drops in, optional red crack | `n`, `count_at`, `label`, `heading`, `doubt_at`, `last`, `crack_at` |
| `defense_binder` | thick binder on a desk ("DEFENSE BILL"): price tag swings down, coloured tabs slide out; splits into HOUSE / SENATE versions with red sparks; sticky note slaps on; optional second binder tied on with a red ribbon | `title`, `sub`, `tag` + `tag_at`, `tabs` + `tabs_at`, `split_at`, `left`/`right`, `note` + `note_at`, `pair` + `pair_at` + `pair_tag`, `x` |
| `listening_post` | foreign-intelligence collection: callers abroad and at home, signal waves cross the sea, a swaying dish antenna catches them, envelopes drop into a COLLECTED box | `american_at` (+ `tag`), `warrant_at` (+ `warrant`), `abroad`, `home`, `box` |
| `crossroads` | road forks under two signposts (optional calendars); a wagon carrying a binder rolls up to the fork, a "?" pulses; optionally heads down one branch | `left`/`right`, `left_cal`/`right_cal`, `cargo`, `roll_at`, `ask_at`, `go` + `go_at` |
| `resort` | golf resort hosting a summit: palms, arched clubhouse with banner, generic two-colour flags hoist, putting green; optional fence + guard booth, barrier lifts and a motorcade drives in; paper notes slap on | `mood` day/dusk/night, `banner`, `flags_at`, `checkpoint_at`, `arrive_at`, `notes` [{text, head, color, at}] |
| `summit_table` | summit room: long table, delegates sit down one by one under a banner and generic flags; counter ticks up top-right; empty seats get red tags; optional video screen ("BY VIDEO") behind a seat | `n`, `fill_at`, `count` (0 hides) + `count_at` + `count_label`, `empty` [{seat, label, at}], `screen` {seat, label, at}, `banner` |
| `state_dinner` | candlelit dinner for two generic leaders, waiter walks in; they reach across and shake hands; scroll unrolls; calendar with pulsing "?" | `shake_at`, `label`, `doc` + `doc_at`, `cal` ["HEADER","BIG"] + `cal_at`, `ask` |
| `classroom` | public-school classroom: window, chalkboard, teacher, pupils at desks; a Ten Commandments poster slides onto the wall | `poster_at` (99 = bare wall), `size_at` + `size` ["16 IN","20 IN"], `donate_at` + `donate` (box), `strike_at` + `strike` (stamp, poster falls), `chalk`, `calendar` + `calendar_at` + `cal_x`, `zoom` |
| `states_map` | lower-48 map; named states light up with labels | `states` [{name, text, label, color, at, dx, dy}], `view`/`view_to` [lon, lat, zoom] |
| `legal_blocks` | precedent as stone blocks: a ruling rests on a legal test; a rope hauls the test away, the ruling teeters; robed judges disagree | `top`/`base` ["BIG","small"], `base_at`, `top_at`, `pull_at` + `pull` (stamp), `left`/`right` + `left_at`/`right_at`, `left_head`/`right_head` |
| `court_order` | one-page court order on a desk: case rows stamped one by one with gavel taps, form lines typed in | `title`, `rows` [{text, at}], `stamp` + `stamp_at`, `notes` [{label, text, at}], `x` |
| `enroll_laptop` | insurance sign-up site on a big laptop with a shopper: plan cards pop in; identity window with spinning steps; or page goes offline / shows ENROLLED | `site`, `check_at` + `window` + `steps` [{text, at}] (max 4) + `tick`, `clock_at`, `offline_at` + `offline`, `done_at` + `done`, `x` |
| `deadline_shift` | old calendar page is struck out and an arrow slides to a new one (1-2 rows) | `rows` [{from: ["DEC","15"], to: ["DEC","22"], label, at}], `x` |
| `id_gate` | queue of applicants walks through an ID-check arch; queue stops and a clock appears; or (review mode, `flag_at`) the queue waits while blank forms fly into a bin as a counter climbs | `sign`, `slow_at`, `flag_at`, `bin`, `count`, `count_label` |
| `headcount` | paper board of small figures (one per million); some fade to dashed outlines while a counter falls | `n`, `lost`, `drop_at`, `a`, `b`, `about` (final text, e.g. "~20"), `unit`, `note`, `heading` |
| `premium_bars` | coin-filled price bars drawn to scale rise with % tags; a discount ticket tears in two | `bars` [{label, v, tag, at}], `heading`, `ticket_at`, `credit_at`, `credit`, `credit_sub`, `x` |
| `balance_pans` | big balance scale: two labelled weights (e.g. cost vs. coverage) drop on the pans, scale settles level | `left`/`right` ["BIG","small"], `left_at`/`right_at`, `heading`, `heading_x` |
| `veto_stamp` | night office desk: clock runs toward midnight, a hand stamp slams VETOED on a bill | `title`, `sub`, `stamp` + `stamp_at`, `from_min`/`to_min` (minutes before midnight), `calendar` + `calendar_at`, `x` |
| `override_path` | vetoed bill on a cart waits under a "?" before HOUSE and SENATE stations with 2/3 rings, then a LAW scroll (no outcome shown) | `house_at`, `senate_at`, `law_at`, `roll_at` |
| `file_vault` | records room: pages stream onto a stack as a counter climbs; a page gets black redaction bars; padlocks on boxes | `count`, `count_text`, `count_label`, `count_at`, `count_x`/`count_y` (counter box position), `redact_at`, `sealed_at` |
| `comply_or_court` | new law on a desk ("NOW LAW" ribbon), magnifier reviews it, then each part strip flies to a WILL COMPLY tray (check) or a COURT CHALLENGE folder (gavel taps); generic, never says which provisions | `title`, `parts` (max 5), `court` (indices sent to court), `law_at`, `review_at`, `sort_at`, `left`/`right`, `law_label` |
| `right_to_sue` | labelled figures with folders walk up to a courthouse | `who` [{label (\n ok), at}] (max 3) |
| `records_counter` | records counter: clerk slides a labelled folder to each recipient | `who` [{label, folder, at}] (max 2) |
| `cost_shift` | who pays for food aid: coins arc from a columned FEDERAL building into a grocery bag; error-rate gauge needle swings past a threshold; a domed STATE capitol starts paying too (tag); a DELAYED stamp lands on the state with an optional calendar | `bag`, `gauge_at` (+ `threshold` 6, `limit` 15, `needle`, `line` "6%", `gauge`), `shift_at` + `tag`, `pause_at` + `pause` + `calendar` ["UNTIL OCT","2029"], `left`/`right` |
| `beef_label` | grocery meat case with generic beef packages; shopper with cart walks in; a COUNTRY OF ORIGIN label slaps onto a big package (globe spins, lines fill), magnifier sweeps and a check appears (no country or brand named) | `sign`, `label_at` + `label`, `check_at`, `stamp` + `stamp_at` |
| `stadium` | college football stadium: bobbing crowd in the stands, light towers, players jogging, ball arcing; scoreboard; optional signing table with "?" | `mood` night/day, `board` ["HEADER","BIG"] + `board_at`, `doc_at` + `doc` (tag, default "AWAITING SIGNATURE"; players fade out) |
| `cap_jar` | spending cap as a glass jar: coin layers fill from the bottom with side labels, a CAP lid drops on, total tag below | `layers` [{label, v (share of height), color, at}], `lid_at` + `lid`, `total_at` + `total` ["BIG","small"], `x` |
| `rule_shield` | national rulebook on a lectern: coloured tabs slide out; a gold shield rises beside it and LAWSUIT folders bounce off | `book` (\n ok), `tabs` + `tabs_at`, `shield_at` + `shield` (label), `suits_at` + `suit` |
| `eligibility` | five YEAR tiles fill one by one; an athlete with a duffel walks from SCHOOL A to SCHOOL B along a dashed arc with a tag | `n`, `years_at`, `years` (heading), `transfer_at`, `tag` |
| `roster_board` | locker room roster board of jersey cards; globe badges + dashed "20% MAX" bracket; or sport-name cards with a padlock dropping on | `n` or `teams` [labels], `badges` [indices] + `badge_at`, `cap_at` + `cap_label`, `lock_at` + `lock_tag`, `heading` |
| `coach_buyout` | sideline coach (cap, clipboard) beside a giant BUYOUT check whose amount bar shrinks; CAPPED stamp | `check_at`, `cap_at` + `cap` (label), `stamp_at` + `stamp` |
| `debate` | balance scale, supporter/critic figures, point cards (auto from `debate`) | — |
| `closing` | sunrise hilltop, question, comment/subscribe buttons (auto from `closing`) | — |

New stories will need new shots (courts, elections, budgets, borders, military, trade...). Add them to `shots.py` using the
helpers in `art.py` (person, capitol, columns_facade, us_map, calendar, clock, coin, padlock, flag, house, turbine, pylon...)
and register them in `SHOTS`. Keep figures generic and never draw a real politician's likeness.

## History mode (the daily long video since Dec 5, 2026)
The daily long video is a **history explainer** (the Shorts are separate and unchanged). Reference script:
`scripts/history/example-american-independence.json` (rendered: `videos/history/history-why-colonies-declared-independence.mp4`).
- One historical question per video, phrased the way people search ("Why did…", "How did…", "What caused…"). US history and world
  history that explains today's politics work best (revolutions, wars, empires, presidents, the Constitution, landmark laws and
  court cases, the Cold War). Check `scripts/history/LOG.md` and never repeat a topic.
- `tag` "HISTORY", `title_caption` "History Explained  |  <short topic>", `slug` "history-<topic>", closing `"style": "history"`.
- Facts: every date, number and claim confirmed by two reputable sources (Britannica, National Archives, Library of Congress,
  National Park Service, Smithsonian, U.S. Office of the Historian, BBC History, History.com, university/museum sites).
- Contested history: present the main interpretations historians hold, attributed, in the debate unit (`"title": "Bigger Questions"`,
  heads like "IDEAS AND RIGHTS" / "MONEY AND POWER"). Treat atrocities, slavery and colonialism factually and soberly.
- Historical people appear only as generic figures (crown, wig, coat), never as portraits or likenesses.
- 480–620 words; open with a cold question and a surprising fact; end on a two-sided question for the comments.
- Log every video in `scripts/history/LOG.md`.
