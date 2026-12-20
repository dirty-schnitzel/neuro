# PLAN-damage: taking fewer touches - spacing with a mob that will survive the cast
<!-- status: kept by this plan's manager, read by /director (claude_architecture.md, section 10) -->
## Status
- **Plan:** damage - APPROVED 2026-12-17
- **Home:** `utility-build` (`.claude/worktrees/utility-build`)
- **Updated:** 2026-12-21
- **Now:** DONE - D-6 CLOSED by the user 2026-12-21 (2bc27c4; its live run's touch rise mostly the place, by the A/B: "Step D-6, the live run")
- **Running:** nobody
- **Waiting on the user:** 1. Whether D-6's arena (0.863 / 0.210 / 0.202) and open loop (426 / 455 / 330) become 2b-2's references. 2. Whether the arena's game should know the lip (JenkinsJob2's touches a kill there 0.882 against 0.838)
- **Blocked by:** nothing
- **Needs:** nothing
- **Next:** nothing in this plan: PLAN-utility's 2b-2 follows (its prompt in PLAN-utility.md, "Session prompts")
- **Touches other plans:** PLAN-utility (the same brain code and style file; its 2b-2 waits for this plan and holds three of D-4's findings); PLAN-dashboard takes `utility-build` in at each of its steps' start
- **Done:** D-1, D-2, D-3, D-4, D-5, D-6 (reports: still in this file; to `docs/plans/damage/` on the user's word)
<!-- /status -->

## Decisions in force
- **The touch price: `tau_s` 4, `touch_s` 4.8 (price 1.2)**, by the hop check, kept by every later fit (2026-12-17, correction 2 of "yes to all, approved with the three corrections"; "Step D-1").
- **A step's touches-a-kill row in the arena is read on 20 seeds a character**, never on 3 (2026-12-17, "1. ok 2. ok"; "Step D-1").
- **The references:** the open loop 428 / 457 / 329 (a shot or a step: 471); the arena's touches a kill on 20 seeds **0.882 / 0.201 / 0.205** (the user, 2026-12-20, at 2b-1c's close: "take the new arena numbers as the references"; PLAN-utility "Step 2b-1c, the close"; D-3's were 0.838 / 0.203 / 0.196).
- **The live reference is `runs\v2\damage_d4`:** touches a kill 13 of 50 = 0.26 by the touch tool as fixed in D-5 (12 = 0.24 when read; the baseline 29 of 39), JenkinsJob2 at level 15 with Lucky Seven 4, no dashboard (2026-12-18, "close d4"; "Step D-4, the reading", "Step D-5, measured" 2).
- **Passing a mob on a slope is a JUMP, not a walk** (2026-12-17, answer 5; "The user's answers").
- **No walking through a mob inside the 1.50 s; no HP term** ("lets ignore that for now and go for constant rate for simplicity"; "The answers the prompt asked for").
- **D-6's gate is OK'd** (the user, 2026-12-20: "D-6 gate ok, part E into D-6"), **then changed by the user's answers to "Step
  D-6, measured" (2026-12-20: "1. c; 2,3,4 accept your proposals"):** row (E) is out of D-6 (its premise refuted; the crossing's
  forecast stays as it is); (B)'s fix = the turn tap's take-off speed refitted on the user's 60 fps hops, counting the time the key
  is held after the jump key, checked on D-4's jumps, before any code; the approach's distance is drawn BEFORE it is offered and
  the walk priced to it (396.90), 386.80 stays as priced; the landings row reads "of the 7 landings 0-4 px from the step's mob, at
  least 5 no longer chosen or forecast clear of it".
- **D-4's six findings:** 3 and 5 are step D-6; 1, 2 and 4 are on PLAN-utility's 2b-2 list, the casts a kill at Lucky Seven 4 first; 6 is fixed (2026-12-18, "close d4, 3 and 5 become d6").
- **The casts a kill are measured on a rolling window since 2b-1c** (32b2f6e: the 7th smallest of the newest 9; the user accepted its "one too few" trade); the style's table, Lucky Seven 1's, is only the fallback before a kind's first number. D-4 ran before it: D-6's live run differs from D-4 in this too.
- **The slope's facts change only on the user's word**, after they have seen the numbers (D-5's row and prompt).
- **The lip rule is built at -3, with no new footage** (the user, 2026-12-20, after the re-check's numbers: "let's skip it alltogether and go with (b) build the lip at -3"). The slope drill and the `star-shape` parts A-E are no longer asked. The manager had advised recording again (-3 is a tie-break; 4 dry casts at 2 mobs).
- **The brain's cost line is 0.6 ms p50** since the dashboard's merge (the user, 2026-12-19; commit 54891fc): it replaces the 0.5 of "Steps".
- **The lip's cost is accepted as measured** (the user, 2026-12-20, "(a)"): the arena's p50 0.56-0.57 (the median of runs; today's before it 0.48), 19 of 60 runs over 0.6; the open loop 0.27-0.51. The open loop's and the arena's references are unchanged by D-5 but for the arena's touches a kill: 0.882 / 0.201 / 0.195 on 20 seeds ("Step D-5, the build").

**APPROVED by the user 2026-12-17 with three corrections ("The user's answers"); where each step stands: the status
block above.** Written by the damage plan
session (Fable; worktree `utility-build`, on f8bc50c). Its steps run before
PLAN-utility's 2b-2 and step 3. The measurements and the prototype are `tools/brain/damage_*.py`; their outputs
`F:\dev\maple-corpus\work\utility-plan\damage\` (called `damage\` below).

## The goal, in the user's words
- "the bot is not penalizing taken damage in combat: When I play, I try to avoid taking damage from mobs, except when I
  have no choice". The target: "take as few hits as I do on reference recordings".
- "I love the approach of fitting the habit": a behaviour fitted from the recordings, not a hand-set score.
- "all slope work at once, in damage plan". HP: "lets ignore that for now and go for constant rate for simplicity".

## Words
- **Touch:** the game counts a mob's body on ours: a damage number or a "MISS" over us. **Hit:** a touch with damage.
- **Survives:** the mob still needs a cast after the ones in flight and this one.
- **Dead zone:** a mob so close that no shot reaches it: a cast from the ground punches (its centre 11 px behind us to
  87 px in front), the star's band starts 65 px ahead, and a jump lifts the band over a low mob.
- **The band:** where a star hits (`us.throw_band`, PLAN-utility 2b-0). **The offset:** jump key -> attack key, s.
- **The turn tap:** the short press of a walk key that turns us before a jump-shot. **Its lead:** that key -> the jump key.
- **The price:** what one touch takes off an option's utility u (PLAN-utility B5) = `touch_s` / `tau_s`.

## In short
Four changes, each fitted on your play; a fifth, the slopes, waits for your recording.
1. **The arena gets the measured rules of a touch** (its mobs chase us and stop on us; live ones walk on through).
2. **The touch price is refitted and counted where the body really ends.** The old search stopped at its own edge.
   Today's brain hops onto a surviving mob about twice as often as you do; the refit brings it to your rate.
3. **A jump-shot is drawn to fit its target:** the offset by the target's place in the band, the turn tap by the
   distance. Both are your own recorded instances, limited to the ones that fit.
4. **The step:** with a mob too close, walk off about 32 px (your own steps) and shoot back; when a slope gives no shot
   there, walk to the nearest place that has one.
| The prototype in the arena with the measured rules (3 seeds of 600 s each) | Today's brain | All four |
|---|---|---|
| touches a kill: JenkinsJob2 / the reference / the final state | 1.52 / 0.34 / 0.37 | **0.81 / 0.21 / 0.20** |
| casts at nothing (limit 0.1045) | 0.073 / 0.072 / 0.101 | 0.025 / 0.029 / 0.040 |
| waiting beside a mob with no shot, s a run | 0.4 / 3.7 / 5.6 | 0.0 / 0.0 / 0.1 |

The open loop (offline, your own casts): side / offered / kind 418 / 442 / 311 -> **425 / 456 / 326**.
**What it does not promise:** your level. You take about 0.09 touches a kill on JenkinsJob2, the bot 0.69 live. If the arena's
cut carries over, the live run lands near 0.35-0.40. What is left then is measured on that run, not guessed here.

## What was measured
### 1. What a touch does (`damage_hits*.py`; `damage\hits\`; 13 of your captures, 6 bot runs)
- **A touch is counted every 1.50 s at most** (the gaps bunch at 1.499-1.500 s; 28 on JenkinsJob2, 29 on the bot). A
  MISS starts those 1.50 s too. (HeavenClient says 2 s: wrong here.) About one touch in three is a hit (JenkinsJob2: 44
  hits, 87 MISSes).
- **A hit throws us** 75 px sideways (p10-p90 71-76), 19 px up, 0.28 s (standing, no key, n 13; the bot and Beeperz alike).
  A walk key held against it: about 25 px. **Which way is not settled:** away from the mob fits 81 of 117, backwards from our
  facing 97 of 117 (and it fails by eye too). In the air it reverses our speed and can throw us off a ledge (about 25 cases).
- **Acting again:** a walk key at once on landing; a jump key in the flight is lost; an attack key in the flight works.
- **The HUD shows a hit 0.4-0.5 s late.** You lose about 0.9 s of cast rhythm a hit; the bot casts through it.
- **A mob on us walks on:** 70-85 % keep walking, 1-13 % follow; on us a median 0.42-0.47 s.
- **Through a mob inside the 1.50 s:** 9 walks of yours in 135 minutes (a few more in the air).
- Thin: slopes (11 hits, mixed keys), the Delinquent Rudolph (1: a normal knock), a held attack across a hit.
### 2. Touches, you beside the bot
- **JenkinsJob2's reference: 12 touches (4 hits) in about 139 kills = 0.09 a kill. The baseline run
  `utility_step2b1b_2`: 27 (7 hits) in 39 = 0.69.** Touches are three times as many as hits: the live gate reads them.
- **The baseline's 7 hits** (`damage_incidents.py`): 4 by our own hop (one a jump-shot "in place" whose turn tap carried
  it 59 px), 1 by an approach that walked through another mob, 2 by a mob walking onto us while we stood. Over three
  runs, 40 hits: 21 by a hop, 13 by the mob. The tracker saw the mob in every one.
- A surviving mob within 30 / 60 px at a cast: you 1.6 / 1.6-3.9 % (Beeperz 9-10 / 14 %), the baseline 13.4 / 24.6 %.
### 3. The touch price (`damage_touch.py`, `damage_fit.py`, `damage_onto.py`; `damage\touch\`, `damage\fit\`)
- **`touch_s` was riding the edge of its search:** 0.64, 1.28, 2.56 = 0.25, 0.5, 1.0 x 1.6 x 1.6, the farthest its two
  refinements go. `tau_s` 11.56 = 4 x 1.7 x 1.7, the same. The price in use is 0.33.
- **Over a wide grid it is pinned:** tau_s 4, price 0.9 (0.7-1.2 within 1.3 of the best log likelihood, n 1,299); the
  graded stretches' best is 0.7. JenkinsJob2 alone: 1.2 on both its fitted and its graded stretches; Beeperz's
  reference is flat down to 0. Counting a touch by the casts the mob still needs, or by its share of our HP, grades worse
  than one a mob.
- **The hop onto a surviving mob, the check that decides:** on JenkinsJob2 you took it 17 times of 67 on offer (fitted)
  and 4 of 23 (graded). Today's numbers expect 29.4 and 8.0; price 1.2 expects 17.6 and 4.7. **So: tau_s 4, touch_s 4.8
  (price 1.2)**, 0.3 under the best on the fit.
### 4. The offset against the target (`damage_offset*.py`; `damage\offset\`; 2,090 jump-shots)
- At a low mob closer than 130 px only offsets from 0 to about 0.09 s (0.05-0.16) reach it. A free draw of yours reaches it
  64-70 % of the time, the best of your instances 96-99 %.
- **You are early at a close mob** (median 0.037 s) **and late at one 40 px or more above** (0.13-0.17 s), but most of
  the link in the raw data is selection (hits only): on casts every offset would hit, only the mobs above stay different.
- The bot's dry jump-shots at a live mob, two runs: 13 of 45 would have hit with another offset, 11 of them were too
  late. 30 of 45 were inside the band already: mostly mobs up a slope (7).
- An attack key at or after the jump key always jumps; one before it never does (a ground star or a punch, 56 cases).
### 5. The turn tap (`damage_hop.py`; `damage\hop\`)
- The speed at the take-off = the walk force x (the lead - about 0.04 s), on every character.
- **You turn with a short tap at a near mob and a long one at a far mob:** the lead's median from under 100 px to over 200
  px: 0.07 -> 0.12 s (JenkinsJob2), 0.09 -> 0.27 (the November captures), 0.10 -> 0.27 (the reference); the jump travels
  20-50 px against 70-90. The bot draws the tap at random.
### 6. The step away (`damage_spacing*.py`; `damage\spacing\v3\`)
- **JenkinsJob2, 41 (32 fitted, 9 graded): a fixed step.** The key 0.15 s before the body is free, held 0.40 s (0.26-0.70), 32
  px walked (16-86) whatever the mob's distance (rank correlation 0.13); the shot back hits 36 of 41; hit in 0 of 41.
  Beeperz 53: 42 px, 0.37 s.
- **Never with another mob on the side you would step to** (0 of 24, against 21 of 109). Nothing else tells a step from
  the other choices much better than chance (AUC 0.63 at most).
- With a mob in the dead zone you never wait (10 cases): the next cast comes in 0.8 s.
- **The bot waits there:** 18.9 s in 7 stretches (baseline), 35.4 s in 14. Stepping away would have been quicker in 5 of
  the baseline's 6 by a model, a median 3.4 s.
### 7. Slopes (`damage_slope*.py`; `damage\slope\v3\`; 2,334 judged casts)
- **The band holds on slopes.** Down a slope it explains the bot's casts (73 of 77 hits, 33 of 42 dry). It fails on mobs
  **up a slope past its edge**: it calls 31 of the bot's 50 dry casts there hits.
- **A candidate, the lip rule:** such a mob is not hit when the line from our hand (28 px above the feet) to its body's middle
  passes less than 5 px above the slope's edge. It explains 39 of the 50 and costs 1 hit of 109. **Found after the fact,
  on the bot's casts only** (29 mobs; your captures hold 1 such dry cast): the `star-shape` recording decides.
- meowdb's "a line is blocked downward" does not separate hits from dry casts here. The band's lower edge: 10 hits
  4-19 px under it, too few to move it.
- On the slope of x 450-630 a mob below us has no shot from anywhere uphill of it; the places are 64-140 px down the slope.

## The answers the prompt asked for
- **Ruled out, stays so:** a threat key in the habit table; predicting where a mob will be; "never land near a mob" as a
  hard rule; HP terms. **Taken back: "the touch price is no lever"** - that was the cut-off value (3).
- **"Walk on past the mob, then turn and hit it":** the step wins those casts back as a step, not as a shot: it is on offer
  at 11 of the 13 looked at. The open loop's rows do not count it; step D3 adds a row that does.
- **The 541 s under a mob** was the arena's: its mobs stop on us. With the measured rules today's brain is never stuck.
- **The slide after a key-up:** 16 px from a walk (13-20), 1-3 px after a landing. In the facts since f8bc50c.
- **Walking through a mob inside the 1.50 s: refused.** 9 cases in 135 minutes, and the bot learns of a hit 0.4-0.5 s
  late and of a MISS not at all.
- **The close-mob half of "the attack key timed in the jump"** is in (D2), and the same span serves a mob above.
- **Likeness 0:** the price and the step stay, only the habits go. In the arena at 0: 0.62 touches a kill and 150 kills a run
  on JenkinsJob2, against today's 0.91 and 132. PLAN-utility step 6 refits it.

## The design
**D1. The arena's touch** (`tests/arena.py`). A mob whose body holds our feet's x, at our height: a touch, the next one 1.50 s
later at the earliest; one in three a hit (seeded). A hit: 264 px/s away from the mob and 19 px up (a third of it with a
walk key held against it), a planned take-off is dropped, a jump key is lost until we land, an attack key works. A mob we
hit walks on as before; one in ten comes after us, none stops on us. The floor's end holds a thrown body, never a hop.
A walk key moves a body at rest 0.04 s after the jump key's lag. Report `touches`, `dead` (s waiting with no shot and a mob
within 90 px), and `early` without the keys that fall in a knock's flight.

**D2. The price, where the body ends** (`combat.py`, `replay_combat.py`). A touch is counted at the end of the shot's own
movement: a turning jump-shot "in place" ends where its tap carries it; an approach pays for a surviving mob it walks
through. The fit searches a wide grid and refuses a best point on the grid's edge. **The numbers are decided: `tau_s` 4, `touch_s` 4.8
(price 1.2)**, by the hop check of measurement 3; the fit's own best (0.9) is reported beside them.

**D3. The gesture fitted to its target** (`combat.py`, `situation.py`, `library.py`, `motor.py`, the Door).
- *The offset:* a mob is a jump-shot's target when 10 % or more of the offsets in the pool the Motor draws this gesture from bring
  the band onto it (4 px deep where some offset gives that). The span of those offsets goes with the `Play`; the
  Motor draws one of the instances inside it, by the tempo as today. Never under 0.007 s when a span is given.
- *The turn tap:* of the hands' own taps, the shortest ones that end on the fewest surviving mobs; their span of leads goes with
  the `Play`. `x_turn` is read at their middle, by the walk force.
- No new gesture and no new file: the library's instances, limited. A span nobody fits: the free draw, counted.

**D4. The step** (`combat.py`; one option a side, `do` = "step").
- *Offered* standing, for the nearest surviving mob within 150 px (its body's gap): to the side away from it, when a place within
  160 px there has a shot at it (the floor's surface, the band, the punch zone) and the floor goes on. Not with another live mob
  within the reach on that side while a shot is on offer. With no shot on offer and no such place: to the mob's own side, **by a jump over it** (the user, answer 5; the
  `Jump` gesture, moving, the library's own), then the turn and the shot.
  Not twice with no cast between.
- *Its value:* the cast's worth, less the walk + the turn + the cycle, less the touches where it ends (+ 1 for a crossing
  whose arc does not clear the mob's body: from above it can, from below it does not). *Its habit:* one number beside the most usual shot's 1, fitted (the prototype: 0.3; the graded stretches alone 0.15).
- *Played* (but for a crossing) as a `Walk` for one of your recorded steps, then the shots choose again; still none on offer: walk on until one
  is, 160 px at most. The key may go down inside the swing, held through its end, as you do it.
- **Expected:** on JenkinsJob2's graded stretch 6.8 steps against your 7; on Beeperz's three 11.8 against 4 - it steps
  more than you there.

**D5. The slopes** (after the recording). The lip rule or what the footage shows instead, in the facts beside
`us.throw_band`, on the user's word, with M1b's rows again. D3's spans take it in: a later key lifts the hand over the edge.

## Steps (one executor session each: Opus, high; branch `utility-build`)
Every step: tests first and seen failing; its area's tests, then the whole suite; `bot speed`; the brain's p50 <= 0.5 ms and
p90 <= 1.5 (**the prototype is at 0.65: it computes the old boxes too**). The numbers go under the step in this file.
| # | What | Gate |
|---|---|---|
| **D-1** | D1 + D2 | **Arena** (3 characters, seeds 1-3, 600 s, beside today's brain in the same world): `stuck` 0, 0 falls by a hop, the rhythm within 0.03 s, early 0; touches a kill under today's brain's by at least 25 % on JenkinsJob2 and the final state, 15 % on the reference (the prototype's D1 + D2 alone: 1.00 / 0.27 / 0.24 = 34 / 21 / 34 %). **The `JJ2_RUN` and `DRY` marks off.** **Fit:** no best point on an edge. **Open loop:** no row under 414 / 440 / 311 (the prototype: 416 / 442 / 321 - the side row 2 casts under today's until D-2 brings it to 425); the hop onto a surviving mob on JenkinsJob2's middle third: expected <= 1.3 x yours (4 of 23) |
| **D-2** | D3 | **Open loop:** no row under 418 / 448 / 318. **Arena:** casts at nothing <= 0.06 on all nine runs (the prototype 0.011-0.052); `early` 0. **Hands:** PLAN-motor M2's gate again, no row worse; holds' AUC against the pool 0.45-0.55. **Offline:** of the 13 dry casts another offset would have hit (`damage\offset\bot_v3.txt`), >= 10 given a span that holds the mob |
| **D-3** | D4 | **Arena:** no stretch of 0.5 s or more waiting in the dead zone; touches a kill not above D-2's + 0.05, both on 20 seeds a character (the other arena rows on seeds 1-3). **Offline:** a step or a crossing on offer at all eleven slope moments of `damage_bot_replay.py`; reported: each crossing's clearance, beside part E of the footage when it is in. **Open loop:** rows not under those of D-2's brain with the refitted table; a new row "a shot on your side, or a step from that mob"; steps expected on JenkinsJob2's middle third 0.5-2 x yours. **In the swing:** on your 41 steps the walk begins at the swing's end |
| **D-4** | **The live 10 minutes** (JenkinsJob2, Perion Street Corner's bottom platform, video, the user watching), read by the run-analyst with `damage_hits_events.py` | **Touches a kill <= 0.45** (baseline 0.69, yours 0.09; a miss up to 0.55: a second run, the two read together); casts with a surviving mob within 30 px <= 8 % (12.7); no wait of 2 s or more beside a mob; step 2's seven rows, rows 2-3 not worse than the baseline's. Reported: hits a kill, steps a minute beside your 2.4, every touch with who closed the gap |
| **D-5** | D5, when the `star-shape` capture is in (before or after D-4) | The lip rule on the capture, its threshold from part A's fitted half, graded on the rest: >= 75 % of the dry casts up the slope explained, <= 5 % of the hits lost; else back to the user with the map of cases. Then M1b's rows, the arena, the open loop |
| **D-6** | **Added by the user 2026-12-18 ("3 and 5 become d6"), after D-5: D-4's findings 3 and 5.** (3) A turned jump-shot "in place" hops a median 74 px to its side, back onto the mob after a step away (4 of D-4's 13 touches, 5 more landings 0-4 px from it). (5) An approach walks through a surviving mob that is not its target (2 touches), which D2 already prices. Measured first, each by its cause: `x_turn`, `x_move`, `x_back` and the turn mark go into the tick record; D-4's ticks through today's brain again at the 15 turned casts and the 2 approaches. **(E) Added by the user 2026-12-20 ("part E into D-6"): the jump over a mob forecasts the mob standing still** ("Step D-5, measured" 4: `Combat.arc` forecast a touch for all 12 of the user's jumps, 5 were clean; every crossed mob walked 20-25 px toward us in the jump; the touches came at the landing) | **OK'd by the user 2026-12-20 ("D-6 gate ok, part E into D-6"); row (E) is the manager's, added with it.** **(E) Offline, the 12 jumps of `damage\d5\cross\crossings.json`:** the forecast (touch or clean) agrees with what happened on at least 10 of 12 (today 7: all 12 forecast to touch); D-3's eleven slope moments still have a step or a crossing on offer. **Offline, `damage_d4`'s ticks:** the forecast of a turned jump-shot in place within 15 px of where the body landed (a median, n 15); of the 9 landings on or 0-4 px from the mob after a step, at least 7 no longer chosen or forecast clear of it; both approaches priced with the mob they crossed. **Arena, 20 seeds:** touches a kill not above the references' (0.882 / 0.201 / 0.205 since 2b-1c's close; written with D-3's 0.838 / 0.203 / 0.196) + 0.02, 0 falls, the other rows on seeds 1-3. **Open loop:** no row under 428 / 457 / 329. **Hands:** M2's gate, no row worse. Then a live 10 minutes read as D-4's, reported beside it: no line of its own (13 touches are too few for one) |

### Step D-1, 2026-12-17: CLOSED - built, two rows MISSED and accepted as measured, committed 0bf444a (`damage\d1\`)
**Built, tests first (each seen failing):** D1 in `tests/arena.py`; D2 in `combat.py` (the touches of `_shots`, the approach's),
`replay_combat.py` (the wide search, refused on an edge; row 5 = the hop check) and `styles/user.brain.json` (tau_s 4, touch_s 4.8
in `fitted.combat.decided`, which later fits keep). `arena_gate.py`: `--procs`, `--beside FILE`, `--cut`.
| Gate row | Result | |
|---|---|---|
| Arena: `stuck`, falls, `early`; the rhythm | 0, 0, 0 on all nine runs; 0.0005-0.021 s | MET |
| Touches a kill under today's brain's, JenkinsJob2 (>= 25 %) | 1.403 -> 1.123 = 20.0 % | **MISSED** |
| ... the reference (>= 15 %) / the final state (>= 25 %) | 0.368 -> 0.272 = 26.1 % / 0.346 -> 0.250 = 27.9 % | MET / MET |
| The `JJ2_RUN` mark off | off: its three tests pass and gate again | MET |
| The `DRY` mark off (the final state, seed 1: casts at nothing <= 0.1045) | 0.118; the mark stays | **MISSED** |
| Fit: no best point on an edge | tau_s 5.1, **price 1.200** of its own, kappa 1.02; the decided 4 / 4.8 is 0.3 under it | MET |
| Open loop, rows 1-3 (>= 414 / 440 / 311) | 416 / 442 / 321, the prototype's own numbers | MET |
| The hop onto a surviving mob (<= 5.2; yours 4, on offer 21) | 5.04 by measurement 3's formula; 5.37 by the brain's own gains (below) | MET, see rho |
| The brain, p50 / p90 (<= 0.5 / 1.5 ms) | at most 0.42 / 0.56 | MET |
Not run at the stop, done in the close (the last bullet): the whole suite, a `bot speed` comparison, the commit. The area's tests pass (`DRY` the one expected failure).
- **Three seeds cannot hold a 25 % line.** Twenty seeds a brain, for diagnosis only (`seeds20.txt`): JenkinsJob2 1.476 -> 1.070 =
  **27.5 %** (95 %: 24-31), the reference 0.347 -> 0.261 = **24.7 %** (18-30), the final state 0.334 -> 0.254 = **24.0 %**
  (20-28). Three seeds drawn from them give JenkinsJob2 17-36 % and miss its line 3 times in 10, the final state's 6 in 10. The
  prototype's own D-1 in the same arena: 31.1 / 29.7 / 25.9 %.
- **The `DRY` mark was lifted on a lucky seed (correction 3).** The final state's casts at nothing are 0.105 before and 0.106 after
  D-1 (20 seeds), over the line on 8 and 10 of 20: D-1 does not touch their cause. D-2 does (the prototype with all four: 0.040).
- **A fault in the fit, older than this plan, fixed:** it replayed with no casts a kill (every mob 2), so it counted the wrong
  survivors: the price came out 0.35. With them 1.200. So today's 0.33 came at least partly from this, not only from the search's edge.
- **The habit table in the file is still the one fitted with that fault.** Refitted (`user.brain.refit.json`): 417 / 442 / **316**, hops
  4.51. Not kept: the gate's numbers stand on the committed table. D-3's `fit` writes the new one, and D-2's line on the kind is 318.
- **Found, not fixed:** after 120 s with no EXP rho is exactly 0, and the brain then prices neither a touch nor a second until the
  next EXP (6 of JenkinsJob2's 129 graded decisions; live after any long lull).
- **Where the build differs from the prototype:** a touch asks for the mob's own body box (not its wider half); a mob does not draw a
  stop while on us; an approach pays up to the walk's own end (the prototype: about 130 px more); a turning ground shot ends
  where its tap has walked us; a jump key in a hit's flight is lost also when still down at the landing.
- **For the user:** (1) D-1 accepted as measured, JenkinsJob2's row by the 20 seeds? The final state is then 24.0 % for 25. (2) The
  `DRY` mark comes off in D-2, not here? (3) The rho-0 fix (a floor, so a touch keeps its price): in D-2, or left? After the answers:
  the whole suite, `bot speed`, the commit, the lines for PLAN-utility.md.
- **ANSWERED by the user 2026-12-17 ("I accept the 3 suggestions"):** (1) D-1 accepted as measured, read on the 20 seeds: JenkinsJob2
  27.5 %, the reference 24.7 %, the final state 24.0 % for its 25. (2) The `DRY` mark stays here and comes off in D-2 (correction 3 was
  the manager's misjudgement: it rested on one seed of the prototype). (3) The rho-0 fix is D-2's.
- **Two changes to D-2 and D-3, the manager's, APPROVED by the user 2026-12-17 ("1. ok 2. ok"):** (a) the habit table is refitted at D-2's START,
  not in D-3: the refit alone moves the open loop's kind row by about -5 (321 -> 316), and in D-3 it would read as a row under D-2's
  that D4 did not cause; (b) D-3's touches-a-kill row is read on 20 seeds: on 3 it fails by chance, as here.
- **The close (2026-12-17): 0bf444a, pushed.** The worktree was equal to `d1.diff`; nothing new was built, and the fit, the open loop and
  the arena gate were not run again. The whole suite: **1,070 passed, 1 expected failure (`DRY`, the final state), 0 failed.**
  **`bot speed`: not slower** - three runs with no other Python process on the machine: tick 15.6 / 14.7 / 14.7 ms (p90 17.1 / 16.3 /
  16.4) beside 16.3, not pinned, no A/B needed. (The suite's own line, 16.5 (18.2), and a fourth run, 15.3, are not counted: another session was or
  may have been computing.) This also settles the 17.1 ms left open at 2b-1b. The bench replays brain v2, so it does not hold D-1's own
  code: that cost is the row "The brain" above. PLAN-utility's B5 and B6 have D-1's lines.
  **The open loop's reference from here: 416 / 442 / 321.**

### Step D-2, 2026-12-17: DONE, every gate row MET (`damage\d2\`)
**In this order, tests first (each seen failing):** the habit table's refit; the rho-0 fix; D3; the `DRY` mark off.
- **The refit, before any build:** 417 / 442 / 316, as expected; the hop onto a surviving mob 4.51 expected (4.71 by the brain's own
  gains). tau_s 4 / touch_s 4.8 kept; the fit's own best: tau_s 5.1, price 1.200, kappa 1.02.
- **(a) The rho-0 fix: the start value only when the window holds no EXP** (`value.Rho`). Beside it, on the refit:
  | Reading | Side / offered / kind | The hop by the brain's own gains (<= 5.2; yours 4) | Ticks it moves |
  |---|---|---|---|
  | as it was | 417 / 442 / 316 | 4.71 | - |
  | never under the start value | **416** / 442 / 316 | 4.63 | 54 % |
  | **the start value when the window holds no EXP (kept)** | 417 / 442 / 316 | 4.57 | 6 % |
- **D3 as built:** `Combat.aims` (one array operation for every jump-shot and side, over the offsets of the very pool the Motor
  draws from), `Combat.tap` (the turn tap), spans on the `Play` (`off`, `lead`), the library's draw inside them; the old boxes of the
  jump-shots are gone from the Situation. Numbers in config `Utility.off_*`, the fact `game.walk_start_s` (0.04 s).

| Gate row | Result | |
|---|---|---|
| Open loop, rows 1-3 (>= 418 / 448 / 318) | **429 / 457 / 328**; the hop onto a surviving mob 4.36 | MET |
| Arena, nine runs: casts at nothing (<= 0.06) | 0.021-0.048 (D-1: 0.118 on the final state's first seed) | MET |
| ... `early`; also `stuck`, falls, the rhythm | 0; 0, 0, 0.0004-0.021 s | MET |
| The `DRY` mark off | off; no expected failure is left in the suite | MET |
| M2's gate (`m2_grade.py --tag damage_d2`) | REF3, REF6, JJ2-2, M2 PASS; the report is equal to the last run's, line by line | MET |
| The holds' AUC against the pool (0.45-0.55) | jump 0.523 / 0.492 / 0.488, attack 0.513 / 0.522 / 0.516 (`damage_fitted.py hands`) | MET |
| Of the 13 dry casts, a span that holds the mob (>= 10) | **10**, none to spare (`damage_fitted.py dry`; below) | MET |
| The brain, p50 / p90 (<= 0.5 / 1.5 ms) | at most 0.45 / 0.53 | MET |
- **Touches a kill on 20 seeds - D-3 is judged against these:**
  | | D-1 | **D-2** (95 %) | Fewer | Kills a run |
  |---|---|---|---|---|
  | JenkinsJob2 | 1.070 | **0.855** (0.82-0.89) | 20.1 % | 139 -> 146 |
  | the reference | 0.261 | **0.225** (0.22-0.24) | 13.7 % | 359 -> 352 |
  | the final state | 0.254 | **0.199** (0.19-0.21) | 21.9 % | 352 -> 357 |
- **The suite: 1,086 passed, 0 expected failures. `bot speed`: tick 14.7 ms (p90 16.1), not moved** (D-1: 14.7-15.6; the bench replays brain
  v2, so the cost of this step is the row "The brain").
- **How "a span that holds the mob" was read:** the offset at the span's middle lies in a window the flight's record held the mob in. On
  eight of the ten every offset of the span does, on the other two 92 and 94 %; the three misses are moving jump-shots (15-25 %).
- **Where the build differs from the prototype:** every offset of the pool is asked (the prototype: 13 quantiles, so 2 of 13 = 15 % for
  "a tenth"); the pool is the one of the gesture's own context; chords under 0.007 s are left out whole; a turn tap let go before
  the jump key still carries the jump (the walk drag slows it; the prototype: no travel). In the arena the turning jump-shot's
  forecast is now off by a median 0 px (p10 -7, p90 +10; `arena_forecast.py`, seed 1).
- **Found, not fixed:** (1) **one fall in the 60 runs of the 20 seeds** (the final state, seed 4, 245 s; D-1 had none): the hands drew a gap of
  0.70 s with the walk key down, the body walked 140 px before the jump and landed past the floor's end. Not D3's: that one
  instance is in the free pool too; `_room` reads the median gap. (2) **The fit will move the habit table in D-3:** D3 puts more of
  your casts on offer (choices 1,187 -> 1,263), so `replay_combat.py fit` no longer gives this table (a dry run: best tau_s 3.4, price
  0.86; the decided 4 / 4.8 is 1.8 under it). (3) `damage_proto.py` and its tools run only from a copy of 0bf444a now: D-3's eleven
  slope moments (`damage_bot_replay.py`) need the real brain there. (4) A turning GROUND shot's forecast is 20 px too far (a median;
  its tap is still read at the full walk speed).
- **For the user:** D-3's fit (2) - the table refitted on D-2's offers, or D-2's kept and only the step's habit fitted?
- **ANSWERED by the user 2026-12-17: refitted.** At D-3's start, before any build, so that its effect is read apart from the step's: D-3's
  open-loop rows are held against the refit's, the refit's against D-2's gate. tau_s 4 / touch_s 4.8 stay: the fit's own best (3.4,
  price 0.86) is 1.8 better in log likelihood, the hop check decides (measurement 3). Found (1) and (4) go on 2b-2's list.

### Step D-3, 2026-12-17: CLOSED - built, one row MISSED by one cast and accepted as measured (`damage\d3\`)
**1. The refit, before any build:** 429 / 457 / **329**, the hop onto a surviving mob 4.10: no stop. tau_s 4 / touch_s 4.8 kept (the fit's own best
3.4, price 0.86). **But JenkinsJob2's touches a kill rose from 0.855 to 0.906** (20 seeds; the rise 0.002-0.102): the refit alone used up D-3's + 0.05.
| Gate row | Result | |
|---|---|---|
| **Open loop, not under the refit's 429 / 457 / 329** | **428** / 457 / 329 (the cast: below) | **MISSED by 1 of 584** |
| Arena, 20 seeds: no wait of 0.5 s in the dead zone | the longest 0.03 / 0.07 / 0.13 s (the refit 0.97 / 4.3 / 4.27) | MET |
| Arena, 20 seeds: touches a kill (<= 0.905 / 0.275 / 0.249) | **0.838 / 0.203 / 0.196** (95 %: 0.80-0.87, 0.20-0.21, 0.19-0.21) | MET |
| Arena, seeds 1-3: `stuck`, falls, `early`; the rhythm; casts at nothing | 0, 0, 0; 0.002-0.013 s; 0.022-0.047 | MET |
| The eleven slope moments (`damage_step.py moments`) | a step at 4, a jump over the mob at 7 | MET |
| Steps expected, JenkinsJob2's middle third (0.5-2 x yours) | 5.64 against 7 | MET |
| In the swing: the walk begins at the swing's end (`damage_step.py swing`) | all 31 whose key went down inside it and was held past it: -0.002..+0.048 s from it; 9 went down after it, 1 came up before it | MET |
| The brain, p50 / p90 (<= 0.5 / 1.5 ms) | at most 0.499 / 0.86 (ten runs at once), 0.462 / 0.534 (five) | MET, p50 near its line |
| Reported: a shot on your side, or a step from that mob | 471 of 569 (a shot alone 457) | |
| Reported: falls on the 20 seeds | 0 | |
- **The cast:** JenkinsJob2's middle third, 438.87 s; you jump-shot a Stump 113 px away. The hop that lands on it has u -1.40, the step away -1.24,
  the jump-shot in place -1.67. No other cast's side or kind changed. A step chosen is never counted as your side (replay_combat.py).
- **2. Built, tests first (each seen failing):** `Combat._steps`, `_cross`, `arc`, `_step_over`; `Jump.lead` (gestures, Motor, Door);
  `Situation.surface`; config `Utility.step_*`; the arena's `steps`. The step's px is drawn BEFORE it is offered and the floor is asked for
  that draw; a jump's span of leads goes with the `Play`, so the longest one still lands on the floor. `arc` gives answer 5's numbers (22 / -6 / -34).
- **3. The step's habit 0.245** (the prototype 0.3), on the fitted stretches, inside its grid; the shots' table did not move. Its likelihood is flat:
  0.20 is 0.7 under the best and would give 429 / 457 / 329. **Not used: stop rule 3.**
- **Steps in the arena:** 3.0 / 1.5 / 2.0 a minute (yours 2.4), a median 36-38 px (your fitted steps 32), held 0.34-0.37 s.
- **A fault of the build, found on the 20 seeds and fixed, its test first:** at the drawn step's end the `wait` was on offer too; drawn once, it stood us 2.2 s
  under the mob. Now the shots alone choose there, as D4 says. The runs before it: `arena20_wait` (touches 0.857 / 0.206 / 0.199, one fall).
- **How D4 was read:** offered also in a flight about to end (the 0.2 s before the body is free); a step a side, each from the nearest surviving mob behind it;
  the place with a shot is asked from the drawn step's end on; a jump only with the body free and no walk key down, landing past the mob's centre.
- **The jump over a mob does not clear it:** all seven at the slope moments are forecast to touch (-32 to -57 px): the mob was 31-43 px
  away at six and 100 at one, your best take-off is 42 before its centre AND at full speed. In the arena: 1 jump in 60 runs. Part E is not in the bank.
- **Found, not fixed:** (1) the one fall of `arena20_wait` was D-2's: the 0.70 s gap with the walk key down, a moving jump-shot (2b-2's list). (2) One
  jump key 0.05 s before a landing on a slope (1 in 60 runs, on the refit and on `arena20_wait`; traced on the refit): the landing came later than forecast, the hands' gap was 0.016 s.
  (3) 29 of your 73 fitted steps were not on offer at their moment (not looked into). (4) On M2 the rule expects 5.6 steps against your 2.
- **For the user:** the side row accepted as measured (428, as D-1's 416 was), so that D-3 is committed?
- **ANSWERED by the user 2026-12-17: "accept 428 as measured, close and commit D-3".** The close: nothing built after the stop. The whole
  suite: **1,115 passed, 0 expected failures. `bot speed`: tick 14.5 ms (p90 15.7-15.9), not moved** (D-2: 14.7; the bench replays brain v2).
  Found (1) was on 2b-2's list already, (2) is now. **From here the open loop's reference is 428 / 457 / 329 (a shot or a step: 471), the arena's
  touches a kill on 20 seeds 0.838 / 0.203 / 0.196.**

### Step D-4, the run (2026-12-18): MADE by the user, to be read (`runs\v2\damage_d4`)
- **The run:** `neuro run runs\v2\damage_d4 --seconds 600 --brain utility --character JenkinsJob2 --bot-fps 30 --video`, started by the user
  at 11:12; 600 s, no pause, late ticks 0.07 %, tick p50 21.5 ms, the brain p50 / p90 0.405 / 0.578 ms; 173 casts, 28 steps away. The
  69 s run in `runs\v2\scratch` (00:45) ran beside a GPU replay (tick 28.5 ms, late 3.1 %, a pause): not judged.
- **Changed since the baseline:** JenkinsJob2 is level 15 and Lucky Seven level 4 (was 1; 97a1f47): still 8 MP a cast (141 of 141 casts of
  the `star-shape` capture), but more damage, so fewer casts a kill and fewer mobs that survive a cast. The style file's casts a kill
  are still level 1's.
- **The user's observations (2026-12-18):** "Overall very very impressed with the semblance to my own gameplay, the gameplay was much
  safer, much more human, far lesser hits from mobs". (1) "with far away mobs, the bot tends to walk right up to the mob, stop very
  shortly and then start attacking. I would attack the mob with a jump shot on the way to it, whenever I'm in range". (2) "attacking
  after killing a mob - on many occasions I saw stars launched after the mob died - this can happen to me too but it seems to me
  less frequently". Both are measured in D-4's reading; their fixes belong to 2b-2's list unless the numbers say otherwise.

### Step D-4, the reading (2026-12-18): CLOSED by the user - every gate row MET; nothing built, nothing run live
Read by two run-analysts, the baseline's scripts copied into `runs\v2\damage_d4\analyst\` (only `Y_START` 2026 and the run's name
changed; the baseline's folders not touched), the touch tools with `"bot-d4"` added to `damage_hits_lib.BOT`, their outputs in a new
folder `damage\d4\` (nothing under `damage\hits\` written). Reproduced on the baseline first: 39 kills, 27 touches / 7 hits, 17 of 134
within 30 px, row 2's dying-target split, `x_cast`, the account. The session re-checked the 12 touches (`damage\d4\events.txt`) and the
50 kills (ids ever `dying`) itself. Every table: `analyst\d4_tables.txt`; the observations: `analyst\obs\`.
| Gate row | `damage_d4` | The baseline `utility_step2b1b_2` | |
|---|---|---|---|
| **Touches a kill <= 0.45** | **12 of 50 = 0.24** (95 % 0.12-0.42); by eye 13 of 50 = 0.26 (below) | 27 of 39 = 0.69 (by eye 28) | **MET** (the two counts against the kills: p 0.0012) |
| Casts with a surviving mob within 30 px <= 8 % | 12 of 173 = 6.9 % (60 px: 12.7 %) | 17 of 134 = 12.7 % (24.6 %) | MET |
| No wait of 2 s or more beside a mob | none; the longest 0.47 s (25.33 s: a Dark Stump fading in on us). A mob on us 0.5 s, the dead zone 0.0 s | two waits (3.80, 2.17 s); 12.1 s, 4.6 s | MET |
| Step 2's row 1, casts with an MP step >= 95 % | 171 of 173 = 98.8 % | 134 of 136 | MET |
| Row 2, no live body in the band at the key (not worse) | 20 of 173 = 0.116 (the rectangle 0.116); without the 19 casts at a dying target 3 of 154 = 0.019 | 18 of 134 = 0.134 (0.112); 6 of 122 | MET, and under step 2's own 0.124 |
| Row 3, the steady rhythm (not worse) | moving off 0.050 s (n 34), in place 0.004 (n 39) | 0.057 (n 22), 0.010 | MET (moving still over step 2's own 0.04) |
| Rows 4-7 | 0 of 19 ground / held casts with a mob in the punch zone; no profile line; HP never under 411 of 554; MP potions 6 / 6; no key left down | 0 of 14; met | MET |
| Reported: hits a kill; steps a minute | 3 of 50 = 0.06; 28 steps = 2.82 (yours 2.4) | 7 of 39 = 0.18; no step in that brain | |
- **The one MISS left out:** 27.30 s, a real MISS by eye; `damage_hits_purple.py` calls it `other` (654 px of text under its 800: our
  jump cut the crop). The baseline has one too (a fading MISS near 468.8 s). The run's other 8 `other` events are our own critical
  numbers over mobs (pink, new with Lucky Seven 4): rightly left out.
- **Who closed the gap, the 13 by eye** (`d4_touches.txt`; every toucher tracked in the second before, but for the one fading in):
  **our hop 7** - three a turned jump-shot "in place" straight after a step away (27.30, 285.26 a hit, 286.76), four a moving jump-shot
  (392.96 a hit, 398.80, 411.40, 577.90 after a step); **the mob 4** - two spawned on us or 32 px beside us (25.36; 49.80 a hit), one
  walked under our jump (340.90), one onto us after our landing (391.33); **our approach walk 2**, both into a mob that was not the
  target (386.80; 396.90: 2.1 s through Stump 79 on a slope). Two of the 13 on a slope. The baseline's 27: hop 16, the mob 9, walk 2.
- **The steps** (`d4_steps.txt`): 28, the gap at the choice a median 9.5 px (11 with the mob on us), walked a median 44.5 px; all on the
  bottom chain, none into another mob, none twice with no cast between; the next cast a median 0.93 s later, 22 of 27 hit. **No jump over
  a mob was offered on any tick.** **(A) 8 of the 28 were chosen 0.03-0.13 s before their mob died by a star in flight** and then walked
  on 153-160 px (D4's "walk on until a shot is on offer"), the next cast 2.4-81 s later. **(B) A turned jump-shot "in place" hops a
  median 74 px to its side** (n 15, -19..106; not turned: 0, n 53): the turn tap goes down 0.04 s before the jump key and comes up 0.09 s
  after it. After a step that hop goes back at the mob: 4 of the 13 touches, and 5 more landings 0-4 px from it. Whether the brain's
  forecast (`x_turn`) held those 74 px is not in the tick record.
- **`x_cast`** (in place / ground, no turn): n 63, median 0.0, p10 -0.8, p90 +3.9, 3 over 15 px (the baseline 12, min -66.7).
- **The account** (596.4 s; the baseline in brackets): waiting with mobs only on other floors 303 s (392), shooting 170 (133), walking
  59 (42), no mob seen 57 (3.4: two stretches at the top right), a mob on us 0.5 (12.1), the dead zone 0 (4.6). The log's 26 `stuck`
  lines, 7 stretches: only "wait" on offer, every known mob 223-575 px above (120 s on the slope at x 488) - step 3's, as before.
- **Lucky Seven 1 -> 4, the damage's share** (`d4_compare.txt`): casts a kill, the same mix of kinds on both, 4.68 -> 4.02 (-14 %; the
  casts that hit -16 %). Touches a kill = time with a surviving mob within 150 px a kill (2.29 -> 1.33 s, -42 %) x touches a minute of
  that time (18.2 -> 10.8, -41 %): about half of the fall is less time near mobs, half fewer touches while near; the damage accounts
  for a small part of the first half. An estimate, not an A/B. **The style's casts a kill are level 1's** (Stump 3.0, Dark Stump 5.0);
  the run: casts that hit, a kill, 2.56 / 4.06 on average; casts up to the kill at the logged target, a median 2 / 3.
- **How far the two runs compare:** this one started on the y 2026 level, not the basin, and spent 195 s at the upper right (19) and
  52 s in the basin (274); 173 s standing on slopes (38); 18 of its 43 kills cast at were Dark Stumps (7 of 31). Mobs seen 3.3 a tick
  (3.6), at our height 0.51 (0.44); other players on the minimap 1.4 (3.5). No Lie Detector.
- **Observation 1, the far mob: holds in part** (`obs\openings.txt`, `approach_offer.txt`). A first cast after a walk that began
  beyond the reach R: moving in 12 of 17 = 0.71, yours 30 of 43 = 0.70 (JenkinsJob2's reference). The distance at it, of R, p10 / p50 /
  p90: the bot 0.30 / 0.73 / 0.985, **yours 0.54 / 0.82 / 1.03** (the baseline 0.27 / 0.63 / 1.03). The target inside R before the
  cast: 0.70 s / 85 px at the median (yours 0.41 s / 44 px), p90 1.78 s / 248 px (1.12 / 147); the stop before a cast not moving 0.228 s
  (n 5; yours 0.060, n 13). **The cause: the distance drawn for the approach** (`combat.py`, "not yet at the distance drawn for this
  approach": no shot at the approach's target before it). The run's ticks through today's brain again without that hold (the same best
  option on 1,290 of 1,313 approach ticks): a moving jump-shot at the target comes on offer at 1.21-1.25 R on 17 of 23 approaches, the
  hold kept it off 342 of its 469 ticks, and it is the best option by u on 366 of 551. **`approach_R` (n 401) is the wrong pool for a
  far mob:** it holds walks that began inside the reach and mostly Beeperz's - 21 % of it under 0.4 R, 2 of your 43 from far. The
  cases: 333.80-340.41 s (drawn 0.134 R, cast in place 36 px from the Stump after 1.78 s / 248 px inside R; `obs\sheet_a340.png`),
  554.13-557.29, 395.30-398.26.
- **Observation 2, stars after the death: holds** (`obs\dying2.txt`, `surplus_why.txt`). A cast with no live mob left for its star:
  **20 of 173 = 11.6 %** (the target by geometry 10.4 %), the baseline 8.8 % (9.6), **yours 13 of 507 = 2.6 %** on JenkinsJob2's
  reference (Beeperz 5.1-8.8 %). All 22 casts at a target dying at the key or killed by an earlier star were decided before the tracker
  showed it. **Two causes: (a) the gap of about 0.11 s** between the moment the brain stops counting a star in flight (the hit line)
  and the die pose the tracker sees - all 12 of the baseline, about 14 of the 22 here; **(b) the casts a kill of level 1** - 8 here
  (64.97, 77.60, 80.57, 263.30, 309.77, 401.00, 402.93 s and the held cast at 39.73), decided while the star before still counted.
  Your own casts at a dying target mostly had another live mob in the band: the star went on to it.
- **Not known:** a mob's HP meter and the flights at a decision are not in the tick record (so not whether (A)'s steps counted the
  star in flight); your decision moment is a convention (the jump key - 0.3 s); the reference capture is at a lower Lucky Seven.
- **Found, for the user's word on where each goes** (none built; 2b-2's list unless said otherwise): (1) the casts a kill and R of
  the style refitted at Lucky Seven 4 (needs your play at that level: the `star-shape` capture's 141 casts, or new footage);
  (2) the 0.11 s between the flight's counted end and the die pose - the dying-target casts and (A)'s 8 steps; (3) (B), the turned
  jump-shot in place's 74 px after a step; (4) the approach's pool, walks from beyond the reach alone; (5) an approach through a mob
  that is not its target (2 touches); (6) `damage_hits_purple.py`'s MISS cut by our jump, and the critical numbers' colour.
- **ANSWERED by the user 2026-12-18: "close d4, 3 and 5 become d6".** D-4 is closed as met. The plan manager re-checked against the
  output files: 12 of 50 and 27 of 39 (`analyst\d4_gate.txt`), 12 of 173 within 30 px (`close_run.txt` B2), the events 9 MISS + 3 hits
  (`damage\d4\events.txt`), the exposure's arithmetic (`d4_compare.txt`: 89.1 s / 39 and 66.6 s / 50; its "touches a minute of that
  time" divides ALL touches by the time near a mob, 27 and 12, not only the 23 and 10 that fell inside it). **Where the six go:**
  (3) and (5) = a new step D-6, after D-5 (the steps' table; its gate is the manager's proposal, for the user's OK). (1), (2) and (4)
  are on 2b-2's list (PLAN-utility.md, "Steps 2a-2c", dated 2026-12-18), (1) first: it needs the user's farming at Lucky Seven 4 (the
  30 minutes on Perion Street Corner of "Footage asked of the user", line 2). (6) is fixed at D-5's start, test first.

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

## Stop rules
PLAN-utility's, and: (1) a gate row missed: stop with the numbers, no workaround. (2) Nothing is tuned on the arena's touches: its
rates are not the game's (1.52 a kill there, 0.69 live). (3) A number that must move to pass a gate goes back to the fit, never
into the code. (4) D-4 worse than the baseline on touches a kill: stop, D-3 is switched off first and measured again.

## The user's answers (2026-12-17: "yes to all, approved with the three corrections")
1. **D1-D4 in this order: yes.** 2. **The arena's rules as measured: yes**, "thrown away from the mob" its unsettled part.
3. **D-1's 416 on the side row: accepted for that one step.** 4. **D-4's line 0.45: yes, with a second run on a narrow miss**
   (the manager's reading of "narrow": over 0.45, up to 0.55; the two runs are then read together, touches over kills, against
   0.45. Why: at about 39 kills a run, a brain truly at 0.37 misses the line one time in five by chance).
5. **Passing the mob on a slope: by a JUMP, not a walk.** "if coming from above I would jump above it, if coming from below I
   would still attempt to jump and probably touch it and get it". The arithmetic agrees (Jump 100, 150 px/s, a Stump 51 px
   high and 54 wide, the slope 0.667, our feet's x against its body): at the best take-off, 42 px before its centre, a jump
   from above clears it by 22 px, on the flat it misses clearing by 6, from below by 34. In D4.

**The three corrections (the plan manager's, each from the prototype's own outputs; all approved):** (1) D-1's "a quarter
fewer touches" was missed by the prototype on the reference (`e_d1` against `c_base`: 34 / 21 / 34 %): 15 % there. (2) The price:
D2 said "as the fit finds them" (0.9), measurement 3 said 1.2; at 0.9 the hop check expects 5.8 against D-1's limit of 5.2:
1.2 is the decision. (3) The `DRY` mark is strict and the test's run (the final state, seed 1) already passes under D-1's rules
(0.084-0.085 against 0.1045): it comes off in D-1.

## Footage asked of the user (picture, parts A-E: `damage\star_shape_guide_2.png`)
1. **`star-shape`** (`record --character JenkinsJob2 --label thief --label star-shape`, an elevated console, chat minimized: F7 starts, F8
   stops, F12 marks a set; the bank checked afterwards with the `corpus-check` skill; from this worktree: `dev` has no
   JenkinsJob2 profile). One Stump or Dark Stump at a time, each cast its own press, about a second apart. Wanted for D-5; part E checks D-3's jump over.
   - **A** (84 casts; alone decides the lip rule): the bowl's right-hand slope (x 450-630; the left one, -450..-630, is its mirror and
     counts the same), the mob on the upper flat. From a third up, two thirds up and just under the edge: about 100 and about
     220 px past the edge, 6 ground shots + 6 jump-shots in place each. From the foot: 100 px only. **Corrected by the manager:** the
     foot with the mob at 220 was asked too; that is 400 px, a throw reaches 330.
   - **B** (32): the same at a 60 px step further right (x 1440-1530 or 1710-1800), the mob about 100 px past the edge, 4 + 4 a place.
   - **C** (20): from the bowl's edge down at a mob in the bowl, 150-320 px away.
   - **D** (20): a mob 0-60 px lower, 70-150 px away.
   - **E** (20; added for answer 5, split after D-3): getting past a Stump ON the slope, then turn and shoot. From above 10, from below 10; in each, 5
     walking at it from two or more Stump widths away and 5 starting still, right beside it (under one width, 35-45 px: where the bot
     stood at six of D-3's seven jumps, all forecast to touch). In the second five the user does what they would really do, a step back first included.
   - **The drill, simplified on the user's request (2026-12-19: "one side only, just mirror", "less passes for the same hit", "break down
     by where I stand and where the mob is", "I don't mind hurting the quality here a little bit"). **DROPPED 2026-12-20, never recorded: the user chose to build the lip at -3 ("Decisions in force").** It was PROPOSED by the manager;
     it replaces A-E for D-5's second recording.** Label `slope-drill` (`--label thief --label slope-drill`). A set = ONE mob, up to 4 casts
     from one standing spot: 2 ground shots, 2 jump-shots straight up; each its own press, a second apart, a second still before the
     first; only one mob within reach; F12 before a set (the record's note key; whether D-5's tools read it: not checked). Either slope
     counts, the mob's distance is taken as it comes (the tools measure it). Spots 1-4 and C as in the guide picture's panels A and C.
     15 sets, about 60 casts: **mob on the upper flat** from spot 2, 3, 4 - three mobs each (9 sets: the lip, 9 mobs where the first
     capture had 2), from spot 1 one set; **mob on the slope** from the bowl's floor 1 set, from lower on the slope 1 set, from C (the mob
     close under the edge) 2 sets; **mob in the bowl** from C 1 set. Dropped: B (the 60 px step: the lip stays unchecked on a step), D, E
     (the crossings: the forecast's still mob is already shown by 12 jumps; starts from still stay at one case), the flat-on-flat cells,
     slope-down-at-the-bowl (38 / 39 hits in the first capture). The manager's arithmetic from the proposed lip line (not measured): the
     hit / dry flip lies near 67 px below the edge for a mob 100 px past it, 49 px for 220 - between spots 2 and 4.
   - **The drill less what the `star-shape` capture already holds (the user's ask, 2026-12-19; a helper on `damage\d5\parts\parts.json`,
     judged casts on the bowl's two slopes, at most 2 casts of a kind credited a mob; not OK'd): 20 of the 60 are there, 40 missing** =
     ground + jump: spot 2 -> flat 6 + 0; spot 3 -> flat 2 (a third mob) + 5; spot 4 -> flat 4 + 5; spot 1 -> flat 2 + 1; low on the slope
     -> higher on it 2 + 1; C -> the slope under the edge 4 + 4; C -> the bowl 2 + 2; the bowl's floor -> the slope: covered (14 casts at
     7 mobs). Caveats: the capture's jump-shots are farming's (likely moving, not straight up); all but three matched casts are hits, so
     it adds almost no dry casts, which the lip needs most; two of spot 4's three were 7-8 px past the edge.
2. Welcome, blocking nothing: 30 minutes of JenkinsJob2 farming Perion Street Corner (more steps, more close mobs);
   `--label knock-direction`: a mob walking into our back, we into a mob's back, a dozen each, standing still.

## Found, not this plan's
- The bot casts 0.58 s after a hit, you 1.1 s (JenkinsJob2) / 0.7 s: a likeness item for PLAN-utility step 6.
- `tests/arena.py` `report` fails when two gestures planned a cast for the same moment (it sorts the `Play`s).
- The style's jump-shot pool holds chords sent attack key first (6 of 254 at JenkinsJob2's tier): they start no jump.
- 2b-0's reading of the bot's hits took the flying star for a number 13 times (`damage_slope.py` has the stricter rule).

## Lines for PLAN-utility.md (OK'd 2026-12-17; each goes in with the step that builds it)
**In since D-1's close: B5's line and B6's sentence on the touch price; since D-2: B6's jump-shots, B3's window with no EXP; since D-3: B6's "step away" and "jump over" rows.** Left: none but D-5's.
- **B5:** "tau_s and touch_s come from a wide search, never a point on its edge (PLAN-damage 3)."
- **B6, "Keeping off a mob":** "A touch is priced per surviving mob where the shot's own movement ends (PLAN-damage D2)." New row:
  "**step** away from (or, with no shot anywhere, over) mob m | a surviving mob within 150 px, a place within 160 px with a shot |
  the cast's worth | the walk + a turn + the cycle". The jump-shots: "drawn to fit the target: the offset, the turn tap (D3)."
- **The step table, "Damage":** D-1 to D-5 with these gates; 2b-2's slope cases are D-5's.

## Session prompts (Opus, high; each ends with the `handoff` skill)
**D-1 (done; kept for "the same start").** "Work in the `utility-build` worktree. `git status` first: not clean, stop. Read PLAN-damage.md whole, then
`tests/arena.py` and the docstrings of `combat.py`, `replay_combat.py`, `tools/brain/damage_proto.py` (a prototype: read its
rules, do not copy its patches). Build step D-1: D1, then D2, tests first. The touch price is decided (tau_s 4, touch_s
4.8). Run its gate, every row, beside today's brain in the new arena; both expected-failure marks come off here. A row missed: stop with the numbers. Met: the whole suite, `bot speed`, commit, push, the numbers under the step."
**D-2.** "The same start; D-1 must be closed. Read also PLAN-motor.md E3, E4 and 'Step M2'. Build D3: one array operation for every
shot and side, the old boxes of the jump-shots gone - the brain's ms is a gate row. With it, the user's answers under 'Step D-1': FIRST, before any build, refit the habit table (`replay_combat.py fit`;
`damage\d1\user.brain.refit.json` is that refit: 417 / 442 / 316 expected) with tau_s 4 / touch_s 4.8 kept, and report its rows: D-2 starts from them, its
gate's lines unchanged. Then (a) THE RHO-0 FIX, on its own, test first (120 s with no
EXP: a touch and a second keep a price). Two readings, both measured on the open loop and the hop check by the brain's own gains (5.37
today, limit 5.2): Combat never prices under rho's start value (the rule `Rho.price` already holds for an urge), or the start
value only when the window holds no EXP. Keep the one whose rows are not worse, report both. (b) THE `DRY` MARK comes off here. Run step D-2's gate, and the touches a kill on 20 seeds a character: D-3 is judged against them."
**D-3 (done).** "Work in the `utility-build` worktree. `git status` first: not clean, stop. Read PLAN-damage.md whole (D4, the user's answer 5,
'Step D-2' with its end), then `tests/arena.py` and the docstrings of `combat.py`, `replay_combat.py`, `tools/brain/damage_proto.py` (a
prototype: read its rules, do not copy its patches). Tests first, each seen failing.
1. THE REFIT, before any build (the user, 2026-12-17: the shot habits refitted on D-2's offers): `replay_combat.py fit`, tau_s 4 / touch_s 4.8
kept. Report the open loop's rows, the hop check and the touches a kill on 20 seeds beside D-2's (429 / 457 / 328; 4.36; 0.855 / 0.225 /
0.199). A row under D-2's gate (418 / 448 / 318) or the hop over 5.2: stop. The refit's open-loop rows are the ones D4 is judged against.
2. BUILD D4: the step away, and the crossing by a jump over the mob. Both ask the floor for the distance really drawn, never for a
median (D-2's one fall came from that).
3. THE STEP'S HABIT, fitted on the fitted stretches only. The shots' table should not move again: say so if it does.
4. The eleven slope moments: `damage_bot_replay.py` runs only from a copy of 0bf444a, so its moments (`LOOK`) go through the real
brain, in a new tool or that one repaired.
Run step D-3's gate, the touches on 20 seeds (limits 0.905 / 0.275 / 0.249), the falls on the 20 seeds reported. Part E of the footage, when
it is in the bank: each crossing's clearance beside it. A row missed: stop with the numbers, uncommitted. Met: the whole suite, `bot
speed` (14.7 ms), commit, push, the numbers under the step, the lines for PLAN-utility.md, the `handoff` skill."
**D-4.** "Read the live 10 minutes of PLAN-damage.md: THE RUN IS MADE (`runs\v2\damage_d4`, the user, 2026-12-18; 'Step D-4, the run').
Work in the `utility-build` worktree (python: the main folder's). `git status` first: not clean, stop. Nothing is built and nothing is run
live: a tool may learn the new run's name, `neuro/` and `styles/` are not touched. Read PLAN-damage.md ('What was measured' 1-2, D4,
'Step D-3', step D-4's row and 'Step D-4, the run', the stop rules) and PLAN-utility.md '2b-1b, the second live run' (the baseline's tables).
1. READ by the run-analyst, the baseline's scripts (`runs\v2\utility_step2b1b_2\analyst\`) copied into the new run's own `analyst\`, the
baseline's files not touched; kills = the tracker's deaths, as the baseline's 39. The touches: `damage_hits.py`, `damage_hits_purple.py`,
`damage_hits_touch.py`, `damage_hits_events.py` with the run added to `damage_hits_lib.BOT`, into new output files. Beside `utility_step2b1b_2`:
every row of step D-4's gate; step 2's seven rows; every touch with who closed the gap (our hop, our walk, a step, a jump over, the mob) and its
place, slope or flat; every step and every jump over a mob: the mob's distance, where it ended, touched or not, the next cast and whether it hit;
the waits beside a mob; x_cast; the account.
2. LUCKY SEVEN 1 -> 4: casts a kill on both runs, and touches a minute with a surviving mob within 150 px beside touches a kill, so that the
damage's share of the change is seen. The brain's casts a kill (the style file) against the run's.
3. THE USER'S TWO OBSERVATIONS, measured on both runs, and on the user's own captures where a tool already reads them: (1) an approach to a far
mob - the distance at the first cast against R and against the user's (open loop row 4: the user's p10 / p50 / p90 0.26 / 0.68 / 0.95 R), the
stop before it, whether a moving jump-shot was on offer during the walk and why not; (2) casts at a mob dying or dead at the key or killed by a
star in flight, a share of casts, beside the user's own share.
4. THE VERDICT, touches a kill: <= 0.45 met. Over 0.45 up to 0.55: a second run (`damage_d4_2`) on the user's word, the two read together.
Over 0.55: stop with the numbers. Over 0.69: stop rule 4 - D-3 has no switch in the config, so say what switching it off takes and build
nothing. Under 25 kills: say that the run is too thin to judge.
The numbers under the step, the docs committed and pushed, the `handoff` skill."
**D-5.** "Work in the `utility-build` worktree (python: the main folder's `.venv`). `git status` first: not clean, stop. Read PLAN-damage.md
(measurement 7, D5, step D-5's row, 'Step D-3' - the jump over a mob - 'Step D-4, the reading' with its end, 'Footage asked of the user', the
stop rules), `tools/brain/damage_slope.py`'s docstring and `damage_slope_look.py`'s. Nothing of `neuro/` or `styles/` is built before the user has
seen the numbers. Every measurement that will take three or more calls goes to a subagent (Opus or Sonnet, medium), with no expected answer.
1. THE CAPTURE: `20261218_001422_1#0` (JenkinsJob2 at level 15, Lucky Seven 4; 157 presses, 141 with an MP step), its kept replay
`F:\dev\maple-corpus\work\20261218_001422_1#0\track` (36,560 frames, complete), its drawn numbers `damage\slope\20261218_001422_1_0_lines.pkl`
(made already: do not run `damage_slope_look.py` over it). D-4's session did not see it in `corpus.py list`: check its filing first and say what
you find; a filing fault is reported, not repaired by hand. Say which of the parts A-E (`damage\star_shape_guide_2.png`) it holds, by our
place and the mob's at each cast, with a picture sheet of the casts by part; a part missing or thin: say so, the user records more easily.
2. THE TOUCH TOOL (D-4's finding 6), test first: `damage_hits_purple.py` loses a MISS whose text our jump cuts (`damage_d4`, 27.30 s: 654 px
under its 800) and must keep leaving out our own critical numbers over mobs (pink, new at Lucky Seven 4). D-4's and the baseline's counts
again: 13 and 28 by eye are the targets; a count that moves another way is reported.
3. THE LIP RULE: `damage_slope.py build --label <new> --caps 20261218_001422_1#0 --no-default`, then `grade`. The threshold is REFITTED on part
A's fitted half and graded on the rest (`--fit-from v3` holds -15, not the -5 argued in measurement 7; a new label, nothing overwritten).
The gate: >= 75 % of the dry casts up the slope explained, <= 5 % of the hits lost. Missed: stop, back to the user with the map of cases
(`map_dxdy.png`) and what the footage shows instead. Parts B, C and D: the band's rows beside measurement 7's (down a slope, the lower edge).
4. PART E, the jump over a Stump on a slope: each of the user's crossings - the take-off's distance from the mob's centre, the speed, the
clearance, touched or not - beside `Combat.arc`'s forecast for that moment and D-3's (all seven of the bot's forecast to touch, -32 to -57
px; answer 5's arithmetic 22 / -6 / -34). And what the user really did starting still beside it: a step back first, how far.
5. FOR THE USER, before any build: the numbers, the sheet, and the proposed lines of the facts beside `us.throw_band`. On the user's word:
the build, tests first, then M1b's rows, the arena (20 seeds: 0.838 / 0.203 / 0.196) and the open loop (428 / 457 / 329) again, the whole suite,
`bot speed` (14.5 ms), commit, push. The numbers under a new 'Step D-5' in the plan, the `handoff` skill."
**D-5, the build (the user, 2026-12-20: "let's skip it alltogether and go with (b) build the lip at -3"; Opus, high).** "Work in the
`utility-build` worktree (python: the main folder's `.venv`). `git fetch`, `git status` first: not clean, stop. Read PLAN-damage.md: the status
block, 'Decisions in force', 'Step D-5, measured' whole (the manager's re-check at its end included), D-5's row, the stop rules; `tools/brain/
damage_slope.py`'s docstring. No new footage and no refit: the lip is -3, the user's decision, known to rest on 4 dry casts at 2 mobs.
1. THE FACT, test first and seen failing: beside `us.throw_band` in `track/facts.py`, `THROW_LIP = (28.0, -3.0, 4.0)` with the sentence of
'Step D-5, measured' ('For the user'), read in `situation.py`'s boxes with `surface`; a mob on our own floor or lower is never refused by it.
The tests: the capture's lip cases by their numbers (overs at pen +2.0 .. +3.6 refused; the user's hits at -2.4 .. -4.0 kept but the one the
table loses), a mob on the flat, a mob down a slope.
2. OFFLINE, the same casts as the measurement (`damage_slope.py`, labels `d5` and `v3`, nothing overwritten: a new label): through the built
code the user's capture loses at most 1 of its 117 hits and explains 6 of the 7 dry casts up the slope; of the bot's 50 dry casts up a slope
at least 28 are no longer offered and no bot hit is lost (106 of 109 stay). A number that differs from the measurement's: stop, say why.
3. THE REFERENCES AGAIN: M1b's rows identical; the arena on 20 seeds beside 0.838 / 0.203 / 0.196 and its other rows on seeds 1-3; the open
loop beside 428 / 457 / 329 (a row under its reference: stop with the casts that moved - the manager's line, for the user); the brain's p50
<= 0.6 ms; the whole suite; `bot speed` beside 14.7 ms. Then commit, push.
Not in this step: part E's finding (the jump's forecast holds the mob still), the lip on a step (the drill's part B was never recorded).
The numbers under a new 'Step D-5, the build' in the plan; the `handoff` skill."
**D-6 (Opus, high; its gate OK'd by the user 2026-12-20, part E's finding in it).** "Work in the `utility-build` worktree (python: the main
folder's `.venv`). `git fetch`, `git status` first: not clean, stop. Read PLAN-damage.md: the status block, 'Decisions in force', step D-6's
row (the gate, every part), 'Step D-4, the reading' (the steps, (A) and (B), the touches by who closed the gap), 'Step D-5, measured' 4 (part
E) and the manager's re-check at its end, the stop rules; `runs\v2\damage_d4\analyst\d4_tables.txt`, `d4_step_hop.txt`, `d4_turn_taps.txt`,
`obs\`; `damage\d5\cross\crossings.txt`. Tests first, each seen failing. A measurement of three or more calls goes to a subagent with no
expected answer; raw run logs and frames to the `run-analyst`.
1. THE TICK RECORD: `x_turn`, `x_move`, `x_back` and the turn mark. The dashboard's merge already writes `terms.turned` and more into the tick
record: look at what is there before adding anything.
2. MEASURE, before any fix: D-4's ticks through today's brain again at the 15 turned jump-shots in place and at the two approaches (386.80,
396.90 s): what the brain forecast, what it was offered, what happened. And the 12 jumps of `crossings.json` through `Combat.arc`: the
forecast beside what happened, with the mob held still (today) and with the mob walking on as it did. Report it; the cause decides the fix,
and a cause outside D2 / D3 / D4 goes back to the user. The brain is not D-4's any more (the lip rule, 579592f; the casts a kill on a
rolling window, 32b2f6e): say where a replayed decision differs from D-4's for that reason alone.
3. THE FIX, then step D-6's gate, every row: the offline rows, row (E), the arena on 20 seeds against 0.882 / 0.201 / 0.205 + 0.02 with 0
falls and its other rows on seeds 1-3, the open loop not under 428 / 457 / 329, the hands (M2's gate, no row worse); the brain's cost
reported beside D-5's (the arena's p50 0.56-0.57); the whole suite, `bot speed`. A row missed: stop with the numbers, uncommitted. Met:
commit, push.
4. THE LIVE 10 MINUTES, the user's: JenkinsJob2, Perion Street Corner's bottom platform, video, as D-4's; `--no-dash`, or the dashboard on
and said so. Give the user the command and say before it starts: hands off the Claude window during the run. Read by the `run-analyst`
with `damage_hits_events.py` and reported beside D-4 (13 touches of 50 kills): no line of its own. It differs from D-4 in the lip, the casts
a kill and this step's fixes: say so in the report. The numbers under a new 'Step D-6' in the plan; the `handoff` skill."

## Commands (repo root, `.venv\Scripts\python`; no game, no GPU)
```powershell
tools\brain\damage_proto.py arena [--on timed ends tap step --tau 4 --touch 4.8] [--world old]   # the arena, today's / the plan's
tools\brain\damage_proto.py open  [--on ... --tau 4 --touch 4.8]     # the open loop's rows
tools\brain\damage_fit.py; tools\brain\damage_onto.py                # the price, the step's habit; the hop onto a mob
tools\brain\damage_bot_replay.py utility_step2b1b_2                  # the run's own decisions made again, the slope moments
tools\brain\damage_hands.py                                          # the fitted draws beside the user's hands
tools\brain\damage_fitted.py hands | dry                             # D-2's own rows, on the real brain (the lines above: from a copy of 0bf444a)
tools\brain\damage_step.py swing | moments                           # D-3's own rows; the step's habit alone: replay_combat.py step [--dry]
```
