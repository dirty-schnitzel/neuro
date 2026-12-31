# PLAN-damage: Step D-5

Moved word for word from `PLAN-damage.md` (lines 426-555 of it) on 2026-12-21. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 431a5cb569d945c6943e66c3007b36ea3d08e226a65956c71d18bcb2e1fa4fe7

<!-- moved text below, word for word -->
### Step D-5, measured (2026-12-19): STOPPED FOR THE USER before any build - the lip rule passes by one tie-break on thin footage (`damage\d5\`)
Nothing of `neuro/` or `styles/` built. New tools: `damage_d5_parts.py` (the parts, the lip refit, B-D), `damage_d5_cross.py` (part E);
the casts `damage_slope.py build --label d5` (157 casts, 131 judged: 119 hits, 14 overs, 1 hit-trk; left out 16 no MP step, 7 unclear).
- **1. The filing: no fault.** `20261218_001422_1#0` is filed (`maps\Perion Street Corner (10004040)\2026-12-18_0014_thief_star-shape_farming_10m14s_s00`;
  `filing.log` clean; `sessions\` keeps only the session's own files). `corpus.py list` shows maps; the stay is in `list --stays` (row "Rogue lv 15").
- **The parts: the capture is farming on the slopes, not the drill** (`parts\overview.png`, `sheet_A/B/C/E_follow_up/other.png`, `parts.txt`).
  A 24 of 84 asked (A_R 11, A_L 13; no ground shot from the foot or a third, no jump-shot at ~220, almost nothing under the edge; only
  "a third ~100 jump" 8 and "two thirds ~220 ground" 7 hold more than 2); B 18 of 32 (7 with no MP step: 5 key-downs 0.15 s apart);
  C 2 of 20; D 0 of 20; E 5 crossings of 20 (below); other 104.
- **2. The touch tool (D-4's finding 6): FIXED, test first** (`tests/test_damage_hits_purple.py`, 9 tests, 2 seen failing on today's
  behaviour). The cause on the frames: 27.30 s is a MISS drawn behind the map's front mist (its pale half fails G < 90: 738 px uncut), our
  jump took ~85 px more; the baseline's 468.65 MISS followed an unread frame, so no onset fired. The fix: the event sized in the crop
  anchored at its first frame; a violet count (B > R + 30, B - G > 100, B > 150) - MISS when size >= 800 OR violet >= 500 (numbers on us
  210-313, MISSes 677+, our pink criticals 0); one unread frame skipped (<= 0.12 s). Touches: **D-4 12 -> 13 (by eye 13); the baseline
  27 -> 29 (by eye 28: the new 162.92 MISS is real on the frames - the eye count likely missed it); JJ2-ref 12 -> 13.** D-4's 8 criticals stay
  `other`. No event lost or turned from miss / hit. JJ2-ref's three MISSes by an untracked Delinquent Rudolph stay `miss?` (`damage_hits_events.dedupe`, not changed).
- **3. The lip rule (`pen_hm_above`), refit on part A's fit half** (13 casts, 10 hits, 3 overs - one at d 380, out of reach: **2 overs
  inform it, one mob 2 s apart**). The plateau: theta -3..+2 (score 2.000); `fit_grid` takes the first, **-3**; the whole capture's fit half: the same plateau.
  | theta | slope-up overs explained (band alone 2 of 7) | graded (all but A's fit half) | hits lost, all / graded / slope-up |
  |---|---|---|---|
  | -15 (v3) | 7 / 7 | 4 / 4 | 10 / 117, 6 / 107, 10 / 62 |
  | -5 (measurement 7) | 6 / 7 | 3 / 4 | 5 / 117, 2 / 107, 5 / 62 |
  | **-3 (the refit)** | **6 / 7** | **3 / 4 = 75 %: the line** | **1 / 117, 1 / 107, 1 / 62** |
  | 0 (the plateau's middle) | 5 / 7 | 2 / 4 = 50 % | 0 |
  The gate (>= 75 % of the dry casts up the slope, <= 5 % of the hits): **MET at -3 by the letter, MISSED at 0, both equally fitted.** Of the 4
  graded overs one (519.55, d 385) is out of reach and 30.66 (pen -7.2, B2) is explained by no theta of the plateau. The user's hits reach
  pen -2.4 / -3.0 / -3.2 / -4.0 / -4.0; the lip overs start at +2.0. **On the bot's casts (`slope\v3`, `grade_d5lip-3.txt`) -3 explains 28
  of the 50 dry casts up the slope (the band 19; measurement 7's -5: 39), no bot hit lost: the bot's dry casts sit at -5..-3, where the
  user's hits are - one threshold does not separate the two sources.**
- **Parts B, C, D, the band:** B 6 / 6 hits, 0 / 1 over (535.01: two mobs inside); C 1 / 1; D none. Down a slope, the whole capture: 38 / 39
  hits, 3 / 4 dry (measurement 7: 73 / 77, 33 / 42). Under the lower edge: one hit, 543.40, by 4.2 px (measurement 7: 10, 4-19 px).
- **4. Part E** (`cross\crossings.txt`, `sheet_00..04`): 5 slope crossings, all running jumps (128-164 px/s): from above 1 walking, from
  below 3 walking + 1 from still, level 1. Take-off -24..-83 px before the centre (the plan's best: -42). Touched 3 of 5, all from below
  (a hit at 40.02 and 541.23, a MISS at 131.49); clean from above (343.50: +6 px) and level. The 7 flat jumps over a Stump beside them: 4 touched.
  **The one start from still (541.23): stood 3.2 s at -17 px, took a MISS, stepped back 97 px (1.21 s), ran 0.34 s, jumped at -55: hit.**
  **`Combat.arc` beside it:** the body's path right (feet within +-1 px median, landing within 5 px in 9 of 12), but **it forecasts a touch
  for all 12 (-39 to -60 px) and 5 were clean: it holds the mob still, and every crossed mob walked 20-25 px toward us in the jump.** The
  touches came at the landing (every landing within 40 px past the moving mob's centre touched, every one at 50+ did not). No take-off
  clears by arc at walk speed on the flat (best -16) or from below; from above +12 at 40-48 px before the centre (the hand arithmetic
  22 / -6 / -34: the registry's body is 62 px wide, not 54). D-3's own pick from the user's take-off x: forecast to touch in all 12.
- **For the user, before any build:** (a) record part A again as a drill (the ground shots from the foot, a third and under the edge at
  ~220, one mob at a time: about 40 casts, 10 minutes), and E (10 from above, 10 from below, half from still); or (b) build the lip at -3 as
  measured; or (c) no lip rule now. The proposed facts line, for (b): beside `us.throw_band` in `track/facts.py`, `THROW_LIP = (28.0, -3.0, 4.0)`:
  "a mob whose floor is more than [2] px higher than ours is not hit when the line from [0] px above our feet to its body's middle passes
  less than 3 px above the ground of our floor's chain (theta [1]: + = under it); refit on the `star-shape` capture, PLAN-damage D-5" -
  read in `situation.py`'s boxes with `surface`. Part E's finding (arc's still mob) goes to D-6 or 2b-2 on the user's word.
- **Where the step stands (2026-12-19).**
  - *What failed:* not a gate row outright, but the gate's verdict. The lip rule meets it only at -3, the first value of a plateau
    (-3..+2) that the fit cannot split; at the plateau's middle, 0, it misses (2 of 4). The fit rests on 2 dry casts at one mob, the
    grade on 4 (one out of reach). One threshold does not separate the user's hits (pen -2.4..-4.0) from the bot's dry casts (-5..-3):
    on the bot's 50, -3 explains 28. The footage cannot decide it: part A 24 of 84 casts, D 0 of 20, E 5 of 20.
  - *Ruled out:* a filing fault (the stay is filed; `list --stays` shows it); v3's -15 (loses 10 of the 62 hits up a slope) and
    measurement 7's -5 (loses 5 of 62) on the user's casts; the band down a slope (38 / 39 hits); the touch tool's lost MISSes (fixed,
    test first: D-4 13 touches, as by eye); `arc`'s body path as the cause of its touch forecasts (within 1 px at the median: the cause is
    the mob held still).
  - *Next action:* the user's word on (a) / (b) / (c) and on where part E's finding goes. On (a): the new recording, then D-5's steps 1,
    3 and 4 again on it under a new label (`d5b`; nothing under `slope\d5` or `damage\d5` overwritten), the same gate. On (b): step 5's
    build, tests first. On (c): D-5 closed with no lip, D-6 next.

- **From the plan manager, before its session was cleared (2026-12-19; none of it is the user's decision).**
  - *D-5's numbers RE-CHECKED against `damage\d5\` and `slope\d5\`, `slope\v3\` (the manager's helper, 2026-12-19, read-only): they hold* -
    the cast counts, the parts, the lip table's four rows to the cell, the pen values, 28 / 19 / 39 of the bot's 50, part E's 5 crossings
    and 12 forecasts. Corrections to the report above: 131 judged = 134 less 3 "hit mob not live at the moment" (not said); 30.66 is in part
    `other`, not B2; the crossings from below are 2 walking + 1 from still (3, not 4), 1 from above, 1 level; the MISS at 541 s while
    standing is not in `crossings.txt`. **What the report does not say: -3 comes only from the 1-px grid's tie-break. On the 5-px grid
    `lip.txt` has one best value, theta 0, and `damage_slope.py grade --label d5` (the tool the prompt names) wrote theta 0 into
    `slope\d5\fit.json` - at 0 the gate is MISSED (2 of 4).** On the bot's 50 dry casts -3 and 0 explain the same 28; its 31 overs the band
    calls hits spread from pen -26.5 to +13.6 (11 at -4.9..-3.5, 11 at -26.5..-8.8, 9 at +0.5..+13.6): no plateau value reaches most.
    The lip's whole evidence is 4 overs at 2 mobs (119: 489.80, 491.42; 132: 533.14, 535.01 - both of 132's with two live mobs in the band).
  - *Not re-checked either:* the dashboard's merge into this branch (6169503, 2026-12-19). Its message says no decision changed, the open
    loop 428 / 457 / 329 and the arena to the digit, the brain + 0.03-0.04 ms p50. The manager had asked that session for an arena run
    that plays a step away (the move the dashboard's option rows had never seen): whether it was run is in PLAN-dashboard.md, not checked.
  - *On (a), the manager writes the prompt when the capture is filed:* D-5's prompt with the new capture's id, its steps 1, 3 and 4 only
    (the touch tool is fixed), the label `d5b`, the gate unchanged, and the brain's line 0.6 ms. The user records from this worktree, so
    not while the branch is being merged or fast-forwarded. `F12 marks a set` ("Footage asked of the user") is the old utility manager's
    word, not checked in the code.
  - *Why (a) is recommended:* 2 dry casts at one mob fit the threshold; -3 and 0 fit equally and only -3 meets the gate; the bot's dry casts
    (-5..-3) sit where the user's hits are, so (b) would put a number into the facts that the bot's own casts already contradict.
  - *For D-6's prompt, when its gate is OK'd:* the dashboard's log may already record `x_turn`, `x_move`, `x_back` and the turn mark -
    look before adding them to the tick record; live runs now have the dashboard on and D-4 had none (`--no-dash`, or said in the report);
    part E's finding goes in if the user says D-6; D-4's touches are 13 by the fixed tool, so the gate's "9 landings" and "13 touches" stand.
  - *How the user wants this plan run:* each report leads with the decision they must make, with a recommendation; a step's deciding
    numbers are re-checked against its output files before they are explained; `git fetch`, `git log`, `git status` and the newest
    transcripts' times before advising or touching the worktree, because sessions finish mid-conversation.
  - *Outside the plan:* the user's settings file gained read-only allow rules and two extra folders (`C:\Users\Yoav\dev\neuro\runs`,
    `F:\dev\maple-corpus\work`) on 2026-12-18, after an executor asked about ten times; whether that cured it is not known.

### Step D-5, the build (2026-12-20): CLOSED - every row MET but the brain's cost in the arena, ACCEPTED as measured by the user; committed 579592f (`damage\d5\build\`)
- **The build, tests first** (5 new, 4 seen failing on the band alone; the 5th - a mob on our floor's height or lower is never
  refused - cannot fail before it): `THROW_LIP = (28.0, -3.0, 4.0)` and `us.throw_lip` beside `us.throw_band` (`track/facts.py`,
  the sentence of "For the user"); `Graph.outline` (a chain's corners, its crests; footholds join end to end on all 396
  maps); `situation.py`: `lip_pen` (sampled every 2 px as measured - only the samples next to a crest or an end, exact),
  `Situation.set_lip` / `lip`, read in every box (`in_band`); `combat.py`: a jump-shot's offsets (`aims`: 491.42 as a jump-shot
  in place, the span 0.007-0.19 -> 0.03-0.19 - a later key lifts the hand over the edge) and the step's places (`_shot_from`).
  The floor is the graph's node; it gives the measurement's chain surface to 1e-12 px on all 474 of the capture's mob lines.
- **2. Offline (`damage_d5_build.py`, labels d5 and v3, nothing re-built): MET, identical to the measurement cast for cast**
  (0 verdicts and 0 mobs in the band differ). The capture: 6 of the 7 dry casts up the slope explained, 1 of 117 hits lost
  (521.36, pen -2.41). The bot's: 28 of the 50 dry casts up a slope, 106 of 109 hits kept, no other hit of any family lost;
  one tracker-only hit (`hit-trk`, utility_step2 62.47, pen -2.67) is lost by both.
- **3. The references:**
  | Row | Result | |
  |---|---|---|
  | M1b's rows (a subagent; 13 stored files backed up, restored, hash-checked) | identical; the only new event in the five events pickles is the `us.throw_lip` fact, which no row reads | MET |
  | Open loop beside 428 / 457 / 329 (471) | 428 / 457 / 329 (471) | MET |
  | Arena, 20 seeds, touches a kill beside 0.838 / 0.203 / 0.196 | **0.882** / 0.201 / 0.195 | reported |
  | Arena, seeds 1-3: stuck, falls, early, rhythm, casts at nothing | 0, 0, 0, met, <= 0.047 | MET |
  | Arena, 20 seeds: falls | **2** (the reference seed 11, the final state seed 15; D-3: 0) | reported |
  | The brain's p50 <= 0.6 ms | the open loop 0.27-0.51; **the arena: 19 of 60 runs over 0.6** (medians of the runs 0.615 / 0.584 / 0.556) | **MISSED in the arena** |
  | The whole suite; `bot speed` | 1,341 passed; tick 15.3 ms (p90 17.9) beside 14.7 - perception untouched, the bench replays brain v2: the machine | MET |
- **The cost, A/B in the same conditions** (arena seeds 1-5, five runs at once, today's commit in a detached worktree, run
  alternately): today's 0.476 / 0.486 (the slowest run 0.538 / 0.534), the build 0.562 / 0.575 (0.630 / 0.609): **+0.085 ms**.
  The lip with its fact off, the same build and seed: 0.53-0.56 against 0.64-0.65. Cut by the build from +0.23 (its first
  form) to +0.085 without a decision moving (the 5-seed touches identical through every version): the mob floors once a tick,
  a scalar path for the boxes, the crests. What is left, a tick: `set_lip` ~8 us, three box calls ~6 us each, `aims`' call
  ~12 us + the line tests ~20 us (in a third of the ticks: up to 760 lines). On Perion's long floor nearly every tick has a mob
  higher than our floor's low point; on a flat map the lip costs one check a call.
- **The two falls are D-2's hole** (2b-2's list; `fall_ref11.txt`, `fall_final15.txt`): a moving jump-shot chosen 171 / 228 px
  from the floor's end (the margin wants 122 / 165), then the hands' drawn gap walked 0.7 s before the take-off and the hop
  went off the end. The lip only changed the path that led there.
- **JenkinsJob2's touches a kill +0.044 in the arena**: not looked into. The arena's game hits by the band alone (tests/arena.py
  `_in_band`), so a shot the lip refuses up a slope would have hit there - the arena now prices the lip as lost shots.
- **Found, not fixed:** `Graph.surface_y` gives ~-2.5e11 instead of NaN a fraction of a px past a chain's right end (node 54 at
  2543.25; `Situation.surface` and Combat's `_shot_from` / `arc` read it; the lip does not). A Notepad process with ~36 h of CPU
  time on the machine (not touched).
- **For the user:** (a) accept the arena's p50 as measured (the open loop and the cost test stay under 0.6; +0.085 ms on a
  sloped floor) and commit; (b) a further cut first (the in-place offsets are monotone in the rise: one line test a row
  instead of one an offset - not built); (c) move the line. And whether the arena's game should know the lip.
- **ANSWERED by the user 2026-12-20: "(a)" - the arena's p50 accepted as measured; the build COMMITTED and pushed (579592f).**
  D-5 is CLOSED. Not answered: whether the arena's game should know the lip (JenkinsJob2's +0.044 there).

