# PLAN-wide-view: the game at 1920x1080 - a wider view for the bot's where-to-go choices

**Status (2026-12-14): CLOSED - NO 1920 PLAN. The client stretches.** The planner session stopped at measurement 1
(the user's stop condition: "If it stretches: stop and report - no 1920 plan"): the user's lossless screenshots of
today's client at 1366x768 and at 1920x1080, taken at the same spot, show the same view enlarged 1.406 times (the
user, 2026-12-14: "I am under the impression fhd only stretches the game, no added pixels or bigger fov" -
confirmed). Nothing is designed below and nothing was built in `neuro/`; this file is the report: the measurements
made, of which measurement 6 (what the 1366 view hides when the user chooses where to go) stays as input for utility
step 3. The game stays at its native 1366x768 window; PLAN-utility is not amended.

## The user's goal and what is decided (2026-12-14, their words)
"From utility step 3 (Combat: where) on, the bot plays with the game at 1920x1080, so that perception covers a larger
area when the bot chooses where to go. I want to mix old 1366 footage with new 1920 footage where that is possible.
Re-recording gates and maps at 1920 is fine with me where it is needed."
- The order: utility steps 2b-0 .. 2c carry on at 1366 on the existing footage; then `utility-build` merges into
  `dev`, then the 1920 work (a branch off `dev`), then `dev` into `utility-build` and step 3 starts at 1920.
- The 1366 behaviour data stays valid for single-platform combat; step 3's where-to-go choices are what a larger
  view changes.
- The plan amends PLAN-utility as proposed text inside this file; the plan manager applies it on the user's OK.

## Words
- **The view**: the part of the map the game draws. Today 1366x768, of which the play area is y 0..700 and the
  status bar the 68 px below it.
- **Stretches**: the client draws the same 1366x768 view and scales the picture up to the window (bigger pixels,
  not more map). **1:1**: a sprite keeps its pixel size and more of the map is shown.
- **JJ2, REF, M1, M2, M3**: the five reference captures of PLAN-utility's measurement 7 (JenkinsJob2 on Perion Street
  Corner; Beeperz on Line 1 <Area 1>; Beeperz on Ant Tunnel IV twice; Beeperz on The Murky Swamp II).
- **Kept replay**: the Perceiver's facts for every frame of a capture (`F:\dev\maple-corpus\work\<capture>\track\`).

## Measurement 1: does the client draw 1:1 at 1920x1080? - NO: it stretches (confirmed on today's client)
- **The user's screenshots, 2026-12-14 21:50-21:52** (`tools/wide/shot.py one`, lossless, dxcam;
  `F:\dev\maple-corpus\work\wide-view-plan\shots\psc_1366\` and `psc_1920\`, three grabs each, the same spot on Perion
  Street Corner, the same window - handle 0xEF0AD8 - resized from a client area of 1366x768 to 1920x1080). The 1920
  picture shows the same part of the map between the same rocks at both edges; the status bar spans x 400-1520 (at
  1366: 285-1081, x 1.406), the minimap window is about 357 px wide against 254, our character and its name tag are
  enlarged by the same factor and blurred. No more map in either direction.
- The window at 1920x1080: the same style (a caption, a resizable frame), on DISPLAY1; dxcam grabbed it (not black,
  not stale); the focus guard counts it as focused; `Screen.check()` says "size" and `record` refuses it - as they
  should for a stretched picture.
- **The client's own screenshots** (`C:\Nexon\Library\maplestorycw\appdata\Maple_A_*.jpg`, saved at window size; 90
  files: 3440x1440 until 2026-11-01, 2560x1440 until 2026-11-09, 1366x768 since 2026-11-28; none at 1920x1080).
  `Maple_A_261109_072048.jpg` (2560x1440, Ant Tunnel IV) against `Maple_A_261210_195507.jpg` (1366x768): the status
  bar spans x 533-2027 of 2560 = 285-1082 divided by 1.874, where it sits at 1366; the quick slots x 1753-2027 =
  935-1082; the "LEVEL UP" text 330 px wide against 178. The 2560x1440 picture is the 1366x768 layout enlarged 1.87
  times - the same view, not a wider one.
- **HISTORY.md, "TODO (later): game window at native 1366x768 (the user, 2026-11-15)"**: "The user plays at FHD now
  (1920x1080; earlier 2560x1440). The game lays the world out on a 1366x768 logical screen ... and stretches it to
  the window"; the scenery check of that week registered "the same view of the map as FHD".
- **Today's window** (`tools/wide/shot.py`'s `info.json`, 2026-12-14): class `MapleStoryClass`, style 0x14CE0000
  (a caption and a resizable frame), client (8, 31) 1366x768 on DISPLAY1 (3440x1440, primary; DISPLAY2 is
  1366x768). A 1920x1080 window fits on DISPLAY1 with its title bar: "windowed does not fit" does not hold on this PC.
- **Playing stretched and resizing back to 1366x768 loses the exact pixels** (the user's question, 2026-12-14;
  `tools/wide/stretch_loss.py` on those grabs, static HUD art only, the stretched grab resized back four ways, the
  best whole-pixel shift taken; three grabs, identical to the digit). Pixels within +-4 of the native grab (the
  scene model's tolerance) / exactly equal: the status bar's buttons 51-60 % / 38-46 %, its level and name 75-80 % /
  51-62 %, the minimap's title 60-72 % / 54-57 %; native against native: 100 % / 100 %. Flat areas survive, edges
  and text do not (1.406 is no whole factor: the client's upscale mixes neighbours and no downscale takes that
  back). The perception rests on exact pixels (`vote.py`: difference 0 on 98.6 % of a sprite's opaque pixels at
  native); HISTORY's numbers from the weeks it ran that way: sighting scores p50 0.90 against 1.00, weak sightings
  28 % against 7 %. Not measured: a whole factor (2x = 2732x1536 does not fit this monitor).
- **Not asked further:** whether the client has any setting that draws 1:1 at a larger size - the user knows of
  none ("fhd only stretches the game"). If one ever appears, measurements 3 and 4 below are the starting point.

## Measurement 2: the 1920 frame against the 1366 frame - NOT RUN (no 1:1 picture exists)
What it would have had to settle, found by the other measurements: where the 1366 view sits inside a 1920 view (the camera's offset; the
background's centre constants `WOFF, HOFF = 683, 468` in `scene.py:41`, measured at 1366); the status bar's height
and the 11 HUD places of measurement 3; the clamp at the map's edges (at 1366: camera x = the left bound, x + 1366 =
the right, y = the top, y + 768 = the bottom - the whole window, the HUD included; seen on all five captures); what
the client draws on a map narrower than the view (97 of the 241 maps with a scene are narrower than 1920 px, 24
narrower than 1366; 9 of the bank's 43, The Cave of Evil Eye I at 1,710 px among them; v83: pinned to the left / top
bound).

## Measurement 3: every 1366 assumption in the code - DONE (a subagent; 82 rows)
The table: `F:\dev\maple-corpus\work\wide-view-plan\m3\assumptions.md` (+ `.json`, `grep_hits.json`,
`vrbounds.json`); the scripts `tools/wide/m3_grep.py`, `m3_table.py`, `m3_vr.py`. `dev` at e3b675a and the delta on
`origin/utility-build` (4752110).
| Kind | Rows | | What each becomes | Rows |
|---|---|---|---|---|
| a size constant or a buffer | 32 | | derives from W / H once those are a variable | 43 |
| a fixed rectangle or anchor | 12 | | a new place to read off a 1920 frame | 11 |
| a screen-edge rule or a screen <-> map conversion | 23 | | a rule to think again | 15 |
| a cost tied to the pixel count | 4 | | unchanged (map coordinates, or relative to a body) | 13 |
| a file format | 11 | | | |
- **The size is defined 12 times in `neuro/`** (`capture.py:24`, `runtime/video.py:40`, `scene.py:40-41`,
  `perception/vote.py:39`, `meters.py:39`, `world.py:16`, `track/evidence.py:24`, `mobs.py:68`, `players.py:60`,
  `drops.py:56`, `spawns.py:29`; own literals in `cover.py:147`, `livemap.py:89`) **and 31 times in `tools/`**; the
  play height 700 has a hidden second source (`perceiver.py:506` slices by `hud.CHAT_WORLD[3]`).
- **To read off a 1920 frame (11):** `hud.py` `UI_RECTS`, `QUICKSLOT_RECT` / `SLOTS`, `CHAT_WORLD`, `MINIMAP_BOX`,
  `HP_TEXT` / `MP_TEXT` / `NUM_Y` / `EXP_TEXT`; `slots.py:49` (933, 588); `localize.py:27` `SEARCH`; `config`
  `log_rows`; `scene.py`'s `WOFF, HOFF` and the status bar's height; the templates (`assets/*.npy`: valid only if the
  UI is drawn 1:1).
- **Rules to think again (15), the ones that matter:** `capture.normalize` (any other size is shrunk to 1366x768
  today - a 1:1 1920 picture would be squeezed without a word); `game_columns` (assumes 16:9); `Track.offscreen_s`
  and the style's habits (fitted on a 1366 view); `scene.py:562` (6,000 marks: half the density); `PAD 200` (the
  scene is rendered only to the map's bound + 200 px); `state_model.md:83` names the view as 1366x700.
- **Loud on a 1920 frame:** `Screen.check()` = "size" -> every loop pauses for ever; `runner.refuse`;
  `record._native`; `corpus.py:422 / 956 / 1063`. **Silent behind those:** the hotkey reader skips itself
  (`perceiver.py:278`), the video writer pipes the wrong size, a kept replay's bitmaps unpack as garbage
  (`dump.py:52, 86`: `packbits` of (700, 1366), no size stored), the warm-ups compile for 1366.
- **Unchanged:** the client export and `assets/scene` (map coordinates; only `PAD`), brain v2 / v3 and the utility
  brain's distances (map px), `tests/arena.py` (no screen px), the focus guard (compares window handles).
- Tests: 47 files hold literals (`np.zeros((768, 1366, 3))` about 25 times; `test_scene.py` 30, `test_capture*.py` 31).
- Found beside it: `mobs._crosses_edge` uses the window's bottom (768) where every other edge rule uses 700.

## Measurement 4: what mixes - DONE (a subagent; 63 rows)
The table: `...\wide-view-plan\m4\coords.md` (+ `.json`, `sizes.json`, `labels.json`, `cam.json`); the scripts
`tools/wide/m4_bank.py`, `m4_cam.py`, `m4_tables.py`. Opened: all 96 manifest rows and `video.json` files, 64 kept
replays' metadata, every label file.
- **The size is stored** in each stay's `video.json` (`w`, `h`; 96 of 96 say 1366x768) and the mkv header; nowhere
  else (not the manifest, a kept replay's `meta.json`, the labels, the gate's caches, the bench's baseline). No tool
  reads it; filing refuses anything else.
- **Map pixels:** the kept replay's camera `C` (map = screen + C), `me_map`, the mobs' / drops' / players' `x, y`,
  the events, the utility tables (relative map px). **Screen pixels:** the video, `frames.jsonl`'s `cur`, the
  kept replay's `me`, `sx` / `sy`, the two bitmaps (700 x 1366), every raw fact (tags, patches, the fit's feet,
  meters), **all nine label sets L1-L9 and the old `labels.json`** (the camera is not in them: it comes from the kept
  replay's `C` for the same frame number).
- **Shaped by the view although in map pixels:** which mobs exist in a record, a birth "came into view" and its
  time, "out of view", `sp_view`, a drop's `born_view`, a cast's target (it exists only while tracked), the goal
  shares. Pooled fits over both sizes mix content that differs by construction.
- **The labels against a 1920 perception, the ways found (none chosen):** (i) the labelled 1366 frame inside a 1920
  picture whose border is rendered from the scene model (`Scene.expected(C, w, h)` takes a size) - no mobs in the
  border, the 1366 frame's own HUD in the middle, and it needs the 1920 camera offset and background constants; (ii) a
  1366 crop of each new 1920 frame through today's perception, compared in map px - the world part only; (iii) labels
  converted to map px (a building block); (iv) a size-parametrised perception run on the original 1366 frames (tests
  the code, not the layout); (v) new by-eye labels on 1920 frames; (vi) the synthetic sets.
- **Sizes:** video 112 / 381 / 942 MB a minute (min / median / max, 31 full-rate stays), a kept replay 26 / 42 / 62;
  F: has 123.9 GB free = about 165 minutes at 1920x1080 by the pixel ratio (estimated; no 1920 file measured).

## Measurement 5: speed at 1920 - STOPPED before any number (2026-12-14)
Stopped when measurement 1's evidence came in (a GPU prototype, wasted if the client stretches). What exists:
`tools/wide/m5_synth.py` (builds 1920x1080 frames: the scene model's render with a real 1366 frame's play area pasted
in; unreviewed) and two look pictures in `...\wide-view-plan\m5\`. Not resumed: there is no 1920 view to perceive.

## Measurement 6: the view check for step 3 - DONE (a subagent; kept replays, no GPU)
Scripts `tools/wide/m6_lib.py`, `m6_view.py all`, `m6_summary.py`; every decision as a row in
`...\wide-view-plan\m6\<NAME>.json`, `m6_summary.json`, the picture `m6_targets.png`. Definitions: a cast and its
target as `amend_shot.py` (the star's flight line); a visit as `proto_where.py`; a **target switch** = the cast's
target differs from the previous targeted cast's; **moment 1** = the first cast at it; **moment 2** = the start of the
unbroken movement before that cast (never earlier than the previous targeted cast: "clipped" when it reaches it); a
**walk-off** = the end of a visit, its decision = the start of the unbroken run of movement keys that ends at the
leave (at most 10 s back); knock-backs left out (an HP fall within 0.5 s). A mob's feet are tested against the play
area. **The 1920 variants are geometry only** (277 px more on each side; the 312 px more in height all above, all
below, or split; "clamped" = split and moved inside the map's bounds by the 1366 camera's rule - an assumption).

**A. Target switches: where the next target was when the user began to move toward it (moment 2)**
| | switches | clipped / no movement | not yet seen (spawned after) | 0-50 px of an edge | 50-100 | 100-200 | over 200 |
|---|---|---|---|---|---|---|---|
| JJ2 | 144 | 55 / 18 | 20 (10) = 14 % | 9 | 14 | 83 | 15 |
| REF | 1,222 | 986 / 13 | 321 (105) = 26 % | 81 | 142 | 258 | 360 |
| M1 | 188 | 136 / 4 | 24 (19) = 13 % | 1 | 8 | 58 | 95 |
| M2 | 161 | 136 / 1 | 30 (27) = 19 % | 4 | 8 | 38 | 79 |
| M3 | 94 | 44 / 13 | 18 (10) = 19 % | 3 | 7 | 36 | 29 |
- At the cast (moment 1) every target was on screen: |dx| p50 163-236 px, the farthest 325-511; at moment 2 |dx|
  p10 / p50 / p90: JJ2 111 / 247 / 547 (max 907), REF 61 / 333 / 562 (938), M1 47 / 208 / 459, M2 69 / 262 / 469,
  M3 79 / 313 / 521. On our platform node at moment 2: REF 37 %, the others 55-93 %.
- The not-yet-seen targets that had spawned, inside the view at moment 2 (their place taken where the tracker first
  held them, a median 0.6-2.2 s later), 1366 / up / down / split / clamped: JJ2 (13) 2 / 6 / 9 / 7 / 8; **REF (276)
  11 / 144 / 220 / 211 / 214**; M1 (7) 3 / 5 / 6 / 5 / 5; M2 (5) 1 / 4 / 4 / 4 / 4; M3 (9) 0 / 6 / 7 / 7 / 9.

**B. Walk-offs: the destination platform at the decision**
| | n | fully in view, a mob seen | fully, none seen | partly | out of view | the first target there not seen at the decision (spawned after) |
|---|---|---|---|---|---|---|
| JJ2 | 37 | 6 | 5 | 16 | 10 | 16 of 30 (4) |
| REF | 741 | 103 | 52 | 352 | 234 | 338 of 576 (94) |
| M1 | 44 | 23 | 10 | 6 | 5 | 14 of 40 (9) |
| M2 | 58 | 26 | 10 | 21 | 1 | 22 of 47 (20) |
| M3 | 48 | 13 | 12 | 18 | 5 | 15 of 37 (7) |
- The partly / out-of-view destinations that a 1920 view would hold whole (1366 / up / down / split / clamped): JJ2
  (26) 0 / 4 / 4 / 4 / 10; REF (586) 0 / 87 / 102 / 100 / 109; M1 (11) 0 / 2 / 9 / 7 / 8; M2 (22) 0 / 9 / 16 / 15 /
  16; M3 (23) 0 / 11 / 12 / 11 / 13. **Never whole at 1920:** 9 of JJ2's 37 and 339 of REF's 741 destinations are
  floors longer than 1,920 px.
- The destination's spawn points in view, summed over the walk-offs (1366 -> split / down): JJ2 51 of 257 -> 84 /
  115; REF 1,883 of 6,450 -> 3,243 / 3,574.

**C. Over all frames: the share of the map's spawn points in view, p50**
| | 1366 (p10-p90) | up | down | split | clamped | floors at least half in view, 1366 -> split (of) |
|---|---|---|---|---|---|---|
| JJ2 | 0.30 (0.20-0.38) | 0.43 | 0.43 | 0.43 | 0.50 | 7 -> 14 (31) |
| REF | 0.28 (0.16-0.42) | 0.36 | 0.55 | 0.44 | 0.47 | 6 -> 11 (25) |
| M1 | 0.28 | 0.33 | 0.45 | 0.36 | 0.47 | 4 -> 6 (22) |
| M2 | 0.30 | 0.33 | 0.44 | 0.34 | 0.48 | 4 -> 5 |
| M3 | 0.27 | 0.35 | 0.50 | 0.39 | 0.58 | 3 -> 4 (9) |
The farmed nodes' spawn points on Ant Tunnel IV: M1 0.44 -> 0.56 split, 0.71 down, 0.73 clamped; M2 0.68 -> 0.79,
1.0, 1.0.

**D. The maps and the 1366 camera's clamping**
| | map, px | the camera moved over (x, y) | frames clamped in x | in y |
|---|---|---|---|---|
| JJ2 | Perion Street Corner 3,896 x 1,369 | 2,530, 601 | 21 % | 24 % |
| REF | Line 1 <Area 1> 4,050 x 1,330 | 2,684, 470 | 8 % | 15 % (the bottom) |
| M1 | Ant Tunnel IV 3,510 x 2,760 | 1,610, 1,184 | 15 % (left) | 59 % (the top) |
| M2 | Ant Tunnel IV | 718, 376 | 50 % (left) | 85 % (the top) |
| M3 | The Murky Swamp II 2,987 x 1,312 | 1,580, 544 | 26 % (right) | 54 % |
None of the four is narrower than 1920 or lower than 1080. On Ant Tunnel IV the camera sits at the map's top most of
the time: rows added above would show nothing there.

**E. How far the user reacts** (approaches with movement, by the target's place at moment 2: within 100 px of an
edge / further inside / not seen or off screen): JJ2 21 / 82 / 23 (the farthest begun near the edge: 910 px away);
REF 221 / 607 / 381 (940 px; 107 of the near-edge ones at the bottom edge); M1 9 / 149 / 26 (640); M2 11 / 117 / 32
(587); M3 9 / 53 / 19 (813). REF's unclipped approaches alone (n 223): 22 % unseen, 20 % within 100 px of an edge,
34 % over 200 px inside.

**What it says, and its limits**
- At 1366 the user's next target is on screen when they start toward it on 69 % (REF) to 80-86 % (the other four)
  of switches (the rest: not yet seen, or remembered off screen - 3, 60, 2, 2, 1); the walk-offs are
  the blind part: the destination was partly or wholly out of view on 26 of 37 (JJ2), 586 of 741 (REF), 11-23 of
  44-58 (M1-M3), and the first mob shot there had not been seen on 35-59 %.
- A 1920 view would hold most of the unseen-but-spawned targets (REF: 11 -> 211-220 of 276) and raise the spawn
  points in view from 0.27-0.30 to 0.34-0.58; it would not help with mobs that had not spawned (M2: 27 of 30
  "unseen" targets) or with floors longer than the view.
- **Limits:** the user moves almost without a break (73-85 % of moment 2 on REF, M1, M2 are the previous cast), so
  "the start of the approach" is mostly the previous kill and an upper bound on the decision; "the tracker had not
  seen it" is not "invisible" (REF frame 18222: a Bubbling half cut by the right edge, not held; one of three eye
  checks); REF's walk-off decision often hits the 10 s cap; how the game places and clamps a 1920 view is not known.

## What stays, and what the stop means
- **The order is unchanged:** utility 2b-0 .. 2c, then step 3, all at the native 1366x768 window. No step before
  step 3, no amendment of PLAN-utility, no re-recording.
- **For step 3's planner or executor (not scoped here):** measurement 6 is the size of the problem the wider view
  was meant to solve - at a walk-off the destination is partly or wholly out of view on most of JJ2's and REF's
  walk-offs (70 and 79 %) and 25-48 % of M1-M3's, and the first mob shot there was unseen on 35-59 %, a quarter to nine tenths
  of those not spawned yet. The user's own choices were made under the same view, so the open loop grades like
  with like; what the bot can add without a wider view is what it already holds off screen: the map's spawn points
  (`track/spawns.py`) and remembered mobs. Whether step 3 leans on them is its own question.
- **PLAN-card-perception (noted, not scoped):** the HDMI signal should carry the game's native 1366x768 picture
  1:1. A 1920x1080 signal holds the same view enlarged 1.406 times - resampled, never 1:1 - so "a 1920 signal, no
  window to cut out" gains nothing in view and loses the exact-pixel match.
- **Kept on the branch `wide-view-plan`:** this file and `tools/wide/` (`shot.py`: raw lossless grabs and bursts of
  the game window at any size, no input sent, no elevation needed; the measurement scripts `m3_*`, `m4_*`, `m6_*`).
  Outputs: `F:\dev\maple-corpus\work\wide-view-plan\` (`m3`, `m4`, `m6`, `shots`; `shots\test-*` and `m5` are
  deletable). The session's two detached scratch worktrees (`proto1920`, `ub-m6`) are removed: to re-run
  `m6_view.py`, set the environment variable `M6_UB` to a checkout that holds utility-build's `tools/brain/`
  (measured on 4752110).
- **Found beside the measurements, for HANDOFF's open items:** `mobs._crosses_edge` uses the window's bottom (768)
  where every other edge rule uses the play area's (700); a kept replay's `meta.json` and its bitmaps store no frame
  size; M3's kept replay is in `mmask`, not `track`; three kept replays have no bitmaps; dxcam and mss differ by 1
  level on about 100 pixels of a still screen (compare dxcam with dxcam); `capture.py`'s comments describe an older
  dxcam's internals.
