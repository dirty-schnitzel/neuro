# PLAN-damage: Step D-6

Moved word for word from `PLAN-damage.md` (lines 556-735 of it) on 2026-12-21. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 3da186e11b06f9177c7e89afa87253bf88dc6cb73be46bf74a193b4efd44d083

<!-- moved text below, word for word -->
### Step D-6, measured (2026-12-20): STOPPED FOR THE USER before any fix - part (E)'s premise refuted, the gate's count is 7 not 9 (`damage\d6\`)
Nothing of the fix built. Two measurements by subagents (Opus, medium), each re-checked against its files by the session.
- **1. The tick record (built, tests first: 2 new tests + 1 widened in `tests/test_dash_log.py`, seen failing).** The turn mark was
  there already (`timings.u.goals.combat.terms.turned`); `x_move` / `x_back` no longer exist in the brain (`aims` replaced them).
  Added: every shot's and move's row (`timings.u.options`) carries `x` (where the game takes its attack key) and `x_end` (where its
  own movement ends = where its touches are counted: a moving jump-shot one hop on from `x_off`, a backward one one hop behind, a
  turning one in place at `Tap.end`, a step at its walk's end, a crossing at its landing); `timings.track` carries `x_off`
  [left, right] and `x_turn`. (`"end"` is a game key in a profile: stop rule 10's test refuses it in the brain's code.)
- **2a. D-4's ticks through today's brain** (`tools/brain/damage_d6_replay.py`, `--variant lip|nolip|both`; `damage\d6\replay\`:
  `tables.txt`, `hop_cause.txt`, `hop_fit*.txt`, `approach_walk.txt`; `d6_replay.txt` is stale). Open loop, the run's us, mobs,
  keys; `approach`, `walk`, `step` and the turn mark injected from the record. Fidelity: the best option = the logged one on
  16,286 of 17,878 ticks (91.1 %; the lip off 92.5 %); the logged choices' option set 98.6 %, their top-p option 98.6 %; the tap
  span the brain fits = D-4's logged `act.lead` at all 15 turned casts. **The lip and the rolling casts a kill explain none of the
  25 decisions** (the lip moves 176.34's p 0.504 -> 0.565 only; the rolling window cannot act in a replay - `track/measure.py` is
  not run and D-4 logged no `hits.*` fact: both used the style's table).
  - **(B) The turned jump-shot "in place" (n 15, a walk key down at the jump key): `x_end` - the landing, toward the side: median
    -57 px (-95..+33), 2 of 15 within 15 px** (28.76, 51.61: both hops of 4-17 px). The brain forecast a hop of 0-35 px; the body
    hopped a median 74. **Cause (D3's `Combat.tap`): the take-off speed = 1400 px/s^2 x (lead - 0.04 s), nothing after the jump
    key** - for the drawn leads 0.001-0.069 s, 0-14 px/s; the run's jumps reached 105-149 px/s from those leads in 6 of the 10
    measured cleanly. On 36 standing jumps with the key down at the jump key: tap's formula mean |error| 48.9 px/s, "the walk
    speed" 25.1, a refit `min(147, v_key + 4050 x max(0, lead + 0.005))` 16.3 (in-sample; leave-one-out on the 22 leads < 0.12 s
    29-32, max 118). The 4 near-zero hops all had the body still sliding away at the key (`v_key` -30..-94 px/s), but 341.53 and
    408.64 (-59, -88) still reached 105-121. **The user's own hops (`damage\hop\hop.json`, leads < 0.1 s, n 69): the key let go
    < 0.08 s after the take-off -> a median hop 9-20 px; held 0.08 s or more -> 67-78 (n 19).** Both contradict "nothing after the
    jump key counts"; the 30-a-second ticks cannot separate the time after the key from the speed at it (60 fps footage can).
  - **The landings after a step: 7, not 9** (the next cast within 3 s of a step, the step's mob's body gap <= 4 px at its landing):
    27.25, 50.50, 284.80, 286.25, 341.61 in place, 558.70, 577.40 moving; 4 of them are the touches 27.30, 285.26, 286.76, 577.90 -
    "4 touches + 5 more landings" counted 2 twice; no rule tried gives an 8th. Today's brain: still the top option at 4 of 7
    (27.25 p 0.99 with a touch forecast - the backward shot's habit 0.004 outweighs it; 50.50, 286.25, 341.61 p 1.0, no touch
    forecast); 3 of 7 forecast to touch (558.70, 577.40 - a replay limit: no HP meters, so the target "survives"; live it carried
    none).
  - **(5) The approaches.** 386.80: the approach to Dark Stump 75 WAS priced with Stump 74 (1 touch) and won - its only rival was
    `wait`. 396.90: at the choice (395.30) the approach was priced at the user's median distance - a 114 px walk, short of Stump 79,
    0 touches; the distance drawn after the choice, 0.163 R, made it 283 px, through Stump 79; a kept approach is not chosen again.
    **Cause (D2): the approach is priced at a median and drawn after the choice** (the step away draws first: D4).
- **2b. Part (E), the 12 jumps of `crossings.json`** (`tools/brain/damage_d6_arc.py jumps | walks`; `damage\d6\arc\`). Agreement
  with what happened (7 touched, 5 clean): **the mob frozen (today) 7 of 12; moved as it really moved 7; our real feet + the real
  mob 8; every forecast a brain could make (its tracked speed over 0.25 / 0.5 s, the kind's `mob.<kind>.speed` 37.5 px/s toward
  its facing, at the decision or the key) 7.** The forecasts follow the mob well (within ~4 px of the real motion at the far
  edge); **what fails is `_cross`'s touch rule:** BODY (our feet under the body's top anywhere in its +-31 px) fires on 11-12 of 12
  under every model, LAND (the landing within 31 + `touch_px` 20 = 51 px) on 9-12. The touches come 0.02-0.08 s before the
  landing frame, in the descent through the body's far half. A descriptive scan (not a fit): "feet under the top within w px of the
  centre", no LAND - the moved mob 10 of 12 at w 21-24, the frozen one 11 at w 0-5 (every mob walked ~21 px toward us: the shift
  and a narrower box cannot be told apart here); the touched far edges reach +21, the clean start at +24. Stump walks (79 tracks,
  9,442 moments, H 0.6 s): frozen |error| p50 22 px; the tracked speed p50 1.7 (p90 17.6, -66..+63); a moving mob keeps walking 80 %,
  turns 6 %, stops 14 %. The Situation holds neither a mob's `vx` nor its facing (the tracker's `Mob` record has both).
  Also: 204.35 took off INSIDE a Stump with no touch 1.07 s after a MISS on us, 541.23 was touched 1.67 s after one - a time we
  cannot be hit again after a touch, not modelled (v83: 2 s, `docs/game_rules.md` B3; two cases, not measured).
- **Where the step stands (2026-12-20).**
  - *What failed:* nothing built yet; the measurement refutes row (E)'s premise (the mob held still is not why `arc` misses: 7 of
    12 whatever the mob does) and row (B)'s count (7 landings, not 9).
  - *Ruled out:* the lip and the rolling casts a kill as causes of any replayed decision; the arc's body path (its feet within ~4 px
    of the real-motion case); the mob's motion as (E)'s cause.
  - *Next action:* the user's word on (E), on (B)'s fix and on the gate's count (the report of 2026-12-20).
- **Found, not this step's:** at 27.25 the habit (the backward shot's 0.004) outweighs a forecast touch at p 0.99; the time we cannot
  be hit after a touch (above).
- **ANSWERED by the user 2026-12-20: "1. c; 2,3,4 accept your proposals; proceed"** ("Decisions in force").

### Step D-6, the build (2026-12-20): STOPPED FOR THE USER - two rows MISSED, the build uncommitted (`damage\d6\gate\`)
- **The approach, built, tests first** (`test_an_approach_is_priced_with_the_distance_it_will_walk`, seen failing): `Combat.shoot` is
  drawn when an approach is first priced, kept on every tick until one begins (`take`), then drawn again; the row carries its
  `touch` and `x_end`. `_r50` (the median it was priced at) is gone. The arena's draws change order: the final state's seed-1 run
  now holds one early jump key, 0.0233 s before a landing (the line 0.0217): 262.59 s, a moving jump-shot anchored "free" after a
  jump-shot in place whose walk key (down 261.65) carried it - D-3's "a jump key before a landing" (1 of 60 runs then), on seed 1
  now. Read again with the whole build.
- **The turn tap's hop, measured** (a subagent; `tools/brain/damage_d6_hop.py extract | fit | check`, `damage\d6\hop\`): the game's
  rule (`docs/game_rules.md` 112-114, RU: a direction held as we jump adds 80 % of the walk speed, capped; A4 and HeavenClient's
  `Physics.cpp` 73-74 / `PlayerStates.cpp` 211-219: no air control - the user's 1,215 jumps: -0.4 px/s from the air's first half
  to its second). The model: on the ground the tap pushes at the walk force from its down + 0.04 s while it is down (the drag
  when up); at the jump's moment `tau` after the jump key a tap still down (the away key up) adds 0.8 x W, capped at W; the air
  keeps it. One number fitted, `tau` = 0.0225 s, on the user's 60 fps standing jumps (JJ2, M1, M2, M3, REF; n 495; leave one
  capture out: 0.0225 every time, 0.025 without REF; held-out |v_air error| means 20.2-30.0 px/s; kappa free -> 0.95, 24.9 ->
  24.5 only: RU's 0.8 kept). The user's: v_air mean |error| 24.9 (today's formula 33.4), the hop's median 10.0 px (13.5). D-4's
  36 bot jumps, nothing refitted: 24.0 (48.9), 6.6 px (18.4). **The 15 turned casts, the model with the real keys: median
  |error| 21.9 px (signed +1.6, 1.1-80.4), 6 of 15 within 15 px (today's 55.1, 4)** - 4 short bot taps after a step (28.74,
  44.84, 51.56, 287.39: leads 0.001-0.043 s, held 0.074-0.138 s past the jump key) got NO kick; the user has 1 such jump in 495,
  and it kicked. The user's own turn: still walking away at the tap, the away key let go -0.05..+0.01 s about the jump key - the
  kick cancels the slide, the body lands 5-20 px from the take-off. Not determined: the kick's condition for the bot's short taps
  (a drill of turn taps after a step at leads 0.02-0.12 s would settle it); the air time to the floor we land on (0.50-0.67 s
  against `us.air_s` 0.563).
- **The tap, built, tests first** (`test_the_turn_taps_hop_is_the_ground_speed_at_the_jumps_moment_and_the_kick`, hand numbers;
  `test_a_shot_that_must_turn...`, `test_the_turn_tap_is_the_shortest_ones...` rewritten to the rule: all three and the approach's
  seen failing on d77a2ce in a throwaway worktree): `hop_of(v0, lead, up, f, cap)` in closed form (no time loop: the brain's
  cost) and `Combat.tap` on it - the tap's `up` after the jump key counts; `v0` = our tracked speed toward the side when a walk
  key away from it is down (let go first), else 0. Facts `game.jump_kick` 0.8 (RU) and `game.kick_s` 0.0225 (D-6) in
  `track/facts.py`. `game.walk_start_s` kept (the fit: 0 or 0.04 the same).
- **The gate, first read** (two subagents; outputs kept in `damage\d6\gate\pre_slide\`, `gate\replay\pre_slide\`): (B) median
  |error| 28.5 px MISSED, (L) 4 of 7 MISSED, (A) MET; the arena's touches a kill 0.862 / 0.206 / 0.193 MET, a FALL (the final
  state seed 20, 190.18 s: a turning jump-shot in place, its tap held 0.43 s past the jump key, 113 px from the floor's end) and
  an early jump key on seeds 1-3 (the reference seed 2, 0.032 s); the open loop 428 / 457 / 330 MET; the hands MET; the cost
  0.577 / 0.551 / 0.555 ms. **Its cause in the build (mine, not the model's): the slide was read at the decision**, the walk key
  away still down (-120..-150 px/s), while the Motor lets that key go first and presses the tap the hands' reaction later (D-4:
  the away key up 0.15-0.37 s before the jump key) - all five large (B) misses. **Fixed, test first**
  (`test_the_slide_of_a_walk_key_let_go_for_the_turn_is_read_at_the_taps_down`, seen failing): the slide less the walk drag over
  the hands' reaction (less half a tick, as the Situation's own) - on the bot's keys it is ~0 at the tap.
- **The gate, read again on the fixed build (2026-12-20):**
  | Row | Result | Line | |
  |---|---|---|---|
  | (B) a turned jump-shot in place's `x_end` - the landing, D-4's 15 (`gate\replay\gate.txt`) | median \|error\| **21.6 px** (n 13: two now not offered - 26.08 wait, 28.76 wait), signed +11.5, -64..+106; 3 within 15 px. D-4's own drawn taps through the model: 21.9 (6 of 15) | 15 | **MISSED** |
  | (L) of the 7 landings after a step, no longer chosen or forecast to touch | **5 of 7** (27.25, 50.50 touch; 284.80, 558.70, 577.40 not chosen; 286.25, 341.61 still top, no touch) | >= 5 | MET |
  | (A) both approaches priced with the mob they crossed | 384.73: touch 1 (Stump 74; won against `wait` alone); 395.30 with D-4's draw 0.163 injected: touch 1, V -6.55, p 0.053 (the median draw: 0, the walk short of it) | both | MET |
  | Arena, 20 seeds, touches a kill (`gate\arena20b.txt`) | **0.863 / 0.210 / 0.202** (seeds' range in `arena20b`) | 0.902 / 0.221 / 0.225 | MET |
  | Arena, 20 seeds: falls | **0** of 60 runs | 0 | MET |
  | Arena, seeds 1-3: stuck, falls, early, rhythm, casts at nothing | 0, 0, **0** (all 60 runs: 0), met, <= 0.054 | | MET |
  | Open loop (`gate\open_b`) | **426 / 455 / 330** (a shot or a step 471) | not under 428 / 457 / 329 | **MISSED by 2 casts in rows 1-2** |
  | Hands: M2's gate (`gate\m2\run_damage_d6.md`) | byte-identical to D-2's (it never calls Combat) | no row worse | MET |
  | Hands: the fitted holds' AUC (`gate\fitted\hands.txt`) | jh / ah 0.515 / 0.521, 0.491 / 0.509, 0.466 / 0.500 | 0.45-0.55 | MET |
  | The brain's cost, arena p50 (seeds 1-5 alone, `arena5b_alone.txt`) | medians 0.572 / 0.568 / 0.588 ms, 4 of 15 over 0.6 (before the slide fix 0.574 / 0.544 / 0.560, 0 of 15; D-5 0.56-0.57 accepted) | 0.6 | reported |
  - **The open loop's 4 moved casts** (`open_b` against `open`): M2 52.23 (in place left -> step right), REF_P6 3356.30 (in place
    left -> step right), 3383.31 (in place right -> step left), 3391.87 (in place right -> moving right) - the user turning in
    place while still walking away. The brain now forecasts ITS OWN Motor's turn there (the away key let go first, the slide gone
    by the tap: the kick gives a full hop onto the mob) and steps instead; the user keeps walking until the tap and the kick only
    cancels the slide (the hop measurement's "what surprised me"). Read at the decision, the slide gave 428 / 457 but (L) 4 of 7,
    a fall and an early key.
  - **(B)'s miss is the model's own limit, not the brain's choice:** D-4's own taps through `hop_of` give 21.9 px - 4 short taps
    after a step (28.74, 44.84, 51.56, 287.39) got no kick with the key held 0.074-0.138 s past the jump key; 44.85 and 50.50 had
    near-identical keys and hopped 6 and 97 px (`gate\replay\bimodal.txt`; the attack key before the jump's moment in 3 of the 4
    short hops, but 51.61's at +0.049 s: not determined).
  - The open loop's tool also prints its own absolute lines (83 % / 90 %), MISSED as ever: not this gate's.
- **Where the step stands (2026-12-20): STOPPED FOR THE USER, the build uncommitted** (the approach's draw, `hop_of` and the tap,
  the slide at the tap's down, the two facts; tests). *What failed:* (B) 21.6 px against 15; the open loop's rows 1-2, 2 casts
  each under. *Ruled out:* the tap span drawn as (B)'s cause (the real taps give 21.9 too); the slide (fixed); the lip and the
  rolling casts a kill. *Next action:* the user's word (the report of 2026-12-20, evening).
- **ANSWERED by the user 2026-12-20: "yes" - both misses ACCEPTED as measured; the build COMMITTED and pushed.** For PLAN-motor's
  list: the Motor's turn like the user's (the walk key away kept down until the turn tap, so the kick cancels the slide - the
  open loop's 4 moved casts); for a drill when wanted: the bot's turn taps after a step at leads 0.02-0.12 s and the attack key
  at 0-50 ms after the jump key (what decides the kick on short taps). NEXT: the live 10 minutes (`runs\v2\damage_d6`).

### Step D-6, the live run (2026-12-21): MADE by the user, READ, the step CLOSED (`runs\v2\damage_d6`)
- **The run:** `neuro run runs\v2\damage_d6 --seconds 600 --brain utility --character JenkinsJob2 --bot-fps 30 --video` (from the
  worktree, on 2bc27c4; `run` opens no dashboard channel - `--no-dash` is `serve`'s only: as D-4). **340.8 s: STOPPED, MP 4 under
  one cast and no MP potion left** (2 in the slots). 105 casts (moving 51, in place 45, ground 4, backward 2, hold 1), 17 steps
  away, 11 `stuck` lines; 4,597 EXP an hour; the brain p50 / p90 0.519 / 0.797 ms; late ticks 0.49 %. The user: "run looked
  great, a massive improvement over last serve"; read for the gate (the user, 2026-12-21: "proceed with this footage").
- **The reading (the run-analyst; `runs\v2\damage_d6\analyst\d6_tables.txt`, the events `damage\d6\live\`; re-checked against
  `d6_tables.txt` and `d6_touch_forecast.txt` by the session): WORSE THAN D-4 ON TOUCHES.** The game was unfocused 136.93-176.91 s
  (the foreground window 'EXECUTOR-dmg', no ticks): 285.5 s active, so "D-4 first" = D-4 to 298.53 s, the same active length.
  | Row | D-4 whole | D-4 first | D-6 |
  |---|---|---|---|
  | Touches a kill (kills = ids ever dying) | 13 / 50 = 0.26 | 5 / 28 = 0.18 | **18 / 31 = 0.58** (0.34-0.92; all 18 real by eye; p 0.010 against D-4 first, 0.020 against D-4 whole) |
  | Hits a kill | 0.06 | 0.07 | 0.03 (1 HP fall, 554 -> 512; 17 of the 18 are MISSes) |
  | Casts with a surviving mob within 30 px | 6.9 % | 4.8 % | **20.4 %** (8 of 21 at Stump 26) |
  | Waits >= 2 s beside a mob | 0 | 0 | 0 (the longest 0.57 s) |
  | Step 2's rows 1-7 | met | met | met (row 2 0.095; the rhythm moving 0.031, in place 0.026) |
  | Steps a minute | 2.82 | 3.78 | 3.57 (the user's 2.4) |
  - **Who closed the gap (by eye): our hop 12, the mob 4, a spawn 1, our approach walk 1.** 6 of the hops were MOVING jump-shots
    the chosen option itself forecast to touch, drawn at p 0.11-0.65 (14.79, 26.02, 39.42, 215.56, 279.09, 304.09; at 14.79,
    26.02, 215.56, 279.09 a clean jump-shot in place was on offer at p 0.44-0.74); 3 moving ones with no touch forecast; 2 turned
    in place whose hop the model missed (51.16 after a step: forecast -4, real +57; 218.16: +17 against +89). Stump 26 alone, on
    the slope at the upper right (x 1616-1782), made 6 touches in 197.4-218.2 s while we shot Dark Stumps above it.
  - **D-6's items:** (1) the turned in-place `x_end` (n 17): signed median +0.1 px, median |error| 20.6, 7 within 15 px (D-4 live
    -57 signed, 2 of 15; the offline gate 21.6) - the bias is gone; the 8 large errors: the game kicked taps let go up to 0.04 s
    BEFORE the jump key and not those let go 0.065 s or more before - against `hop_of`'s rule (down at 0.0225 s after it); (2) after
    a step: 4 landings 0-4 px from the step's mob of 14, 1 touch (D-4: 7 landings, 4 touches of 28 steps); (3) approaches: 3 walked
    through a mob not their target, 2 touched (195.86: priced with no touch, its target walked 66 px away during the walk - `x_end`
    holds the target still); (4) the 11 `stuck` lines = 4 stretches, only `wait` on offer, every known mob 295-542 px above (step 3's,
    as D-4's; 78 s on the slope at x 552). Also D-4's (A): steps chosen 0.03-0.1 s before their mob died, then 156-160 px walked.
  - **Comparability:** more mobs at our height (0.87 a tick against 0.54), 104 s on slopes (40), little at the upper right (28 s
    against 158); exposure a kill 2.05 s (1.30), touches a minute of it 17.0 (6.6); casts a kill unchanged (Stump 3.20 / 3.08, Dark
    Stump 5.29 / 5.33); other players 1.68 / 1.40; late ticks 0.49 % (0.07), the brain p50 0.519 ms (0.405).
  - **Not determined:** whether the rise is the build or the place - nothing of the reading separates them.
- **Where the step stood (2026-12-21): STOPPED FOR THE USER** (stop rule 4's spirit). The user: "(a)" - the offline A/B.
- **The A/B (a subagent; `damage\d6\ab\`: `ab.py before|after|after_drawn|live`, `report.txt`, `turned.txt`): THE PLACE, mostly.**
  `damage_d6`'s 8,550 ticks in open loop through d77a2ce's brain (BEFORE: D-5's + 2b-1c's, `gate\replay\before_src`, byte-checked)
  and 2bc27c4's (AFTER). Fidelity: the top-p option = the live one on 90.0 % / 89.7 % of ticks; AFTER's rows against the live
  ones: `touch` 94.4 %, `x_end` median 0.15 px. **At 17 of the 18 touches BEFORE draws the same option at the same p (+-0.05) with
  the same top option; of the 173 decisions the two brains' top option differs at 3-5.** The mass on options forecast to touch
  0.192 / 0.217 (live 0.164); kinds chosen alike (in place 68 / 69, moving 41 / 38, approach 40 / 42). **The build's share, 3 of 18
  at most:** 197.39 (the approach priced at the distance drawn: clean for where its target stood, p 0.18 -> 0.47; the target
  walked 66 px away and the walk followed it into Stump 26 - no forecast moves a target); 51.16 and 218.16 maybe (AFTER handed the
  hands a LONG tap, lead 0.127 s, let go before the jump key and forecast to hop ~0; the game kicked it: 44-78 px; BEFORE would have
  handed a short one, its hop forecast 47-95 px short too). The live keys say the game kicks a tap let go up to 0.04 s BEFORE the
  jump key and not one let go 0.065 s or more before (the run-analyst, item 1) - against `game.kick_s` 0.0225 s AFTER it, fitted on
  the user's keyboard: on the bot's key path the kick's moment reads earlier. The place: 0.87 mobs at our height a tick (D-4 0.51),
  exposure 2.05 s a kill (1.30), 104 s on slopes, Stump 26's 6 touches in 21 s.
- **CLOSED by the user 2026-12-21 ("close D-6 as it is").** The build stays as committed (2bc27c4). Placed on PLAN-utility's 2b-2
  list (dated 2026-12-21): the jump's kick on the bot's own key path; an approach whose target walks away; the Motor's turn is not
  the user's (for PLAN-motor). **PLAN-damage is DONE: D-1 to D-6.** Not answered: whether the arena's game should know the lip;
  whether D-6's arena (0.863 / 0.210 / 0.202) and open loop (426 / 455 / 330) become the references.

