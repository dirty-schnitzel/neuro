# PLAN-damage: taking fewer touches - spacing with a mob that will survive the cast
<!-- status: kept by this plan's manager, read by /director (claude_architecture.md, section 10) -->
## Status
- **Plan:** damage - APPROVED 2026-12-17
- **Home:** `utility-build` (`.claude/worktrees/utility-build`)
- **Updated:** 2026-12-21, at the manager's wrap-up
- **Now:** DONE - D-1 to D-6 closed (D-6 by the user 2026-12-21, 2bc27c4); the step reports filed
- **Running:** nobody
- **Waiting on the user:** nothing
- **Blocked by:** nothing
- **Needs:** nothing
- **Next:** nothing in this plan: PLAN-utility's 2b-2 follows, its first item "the arena's game knows the lip" (its prompt in PLAN-utility.md, "Session prompts")
- **Touches other plans:** PLAN-utility's 2b-2 takes this plan's references and three of D-6's and three of D-4's findings (its list)
- **Done:** D-1, D-2, D-3, D-4, D-5, D-6 (reports: `docs/plans/damage/step-D-1.md` .. `step-D-6.md`, filed 2026-12-21)
<!-- /status -->

## Decisions in force
- **The touch price: `tau_s` 4, `touch_s` 4.8 (price 1.2)**, by the hop check, kept by every later fit (2026-12-17, correction 2 of "yes to all, approved with the three corrections"; "Step D-1").
- **A step's touches-a-kill row in the arena is read on 20 seeds a character**, never on 3 (2026-12-17, "1. ok 2. ok"; "Step D-1").
- **The references are D-6's: the arena's touches a kill on 20 seeds 0.863 / 0.210 / 0.202, the open loop 426 / 455 / 330 (a shot or a step: 471)** (the user, 2026-12-21: "2. yes"). They are taken again once the arena's game knows the lip (next line). Before them: 0.882 / 0.201 / 0.205 and 428 / 457 / 329 (2b-1c's close), 0.838 / 0.203 / 0.196 (D-3).
- **The arena's game is to know the lip rule** (the user, 2026-12-21: "1. yes"; the manager's advice, the arena's code not read): a small item, first on PLAN-utility's 2b-2 list. Until then the brain refuses shots the arena's game would let hit.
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
Filed 2026-12-21: moved word for word to `docs/plans/damage/step-D-1.md` (48 lines, sha256 dc1bb658d6db).
The gate: the arena's `stuck`, falls and `early` 0 on all nine runs; two rows MISSED and accepted as measured (one: JenkinsJob2's touches a kill 1.403 -> 1.123 = 20.0 % against 25 %); the touch price `tau_s` 4, `touch_s` 4.8 decided.

### Step D-2, 2026-12-17: DONE, every gate row MET (`damage\d2\`)
Filed 2026-12-21: moved word for word to `docs/plans/damage/step-D-2.md` (50 lines, sha256 e8563b742c6e).
The gate: every row MET. The habit table refitted first (417 / 442 / 316), the rho-0 fix, D3; committed fa17630; the suite 1,086 passed, `bot speed` 14.7 ms.

### Step D-3, 2026-12-17: CLOSED - built, one row MISSED by one cast and accepted as measured (`damage\d3\`)
Filed 2026-12-21: moved word for word to `docs/plans/damage/step-D-3.md` (38 lines, sha256 08332b33a3a2).
The gate: the open loop 428 / 457 / 329 (MISSED by 1 cast of 584 against the refit's 429, accepted); the arena on 20 seeds 0.838 / 0.203 / 0.196, no wait of 0.5 s in the dead zone; committed f2527d5; the suite 1,115 passed, `bot speed` 14.5 ms.

### Step D-4, the run and the reading (2026-12-18): CLOSED by the user - every gate row MET; nothing built (`runs\v2\damage_d4`)
Filed 2026-12-21: moved word for word to `docs/plans/damage/step-D-4.md` (89 lines, sha256 5336d897ba10).
The report holds "the run" and "the reading". The gate: touches a kill 13 of 50 = 0.26 by the touch tool as fixed in D-5 (12 = 0.24 when read; the line 0.45, the baseline 29 of 39); casts with a surviving mob within 30 px 6.9 % (8); 2.82 steps away a minute (the user's 2.4). Its six findings: "Decisions in force".

### Step D-5, measured and the build (2026-12-19, 2026-12-20): CLOSED - the lip at -3 on the user's word, committed 579592f (`damage\d5\`)
Filed 2026-12-21: moved word for word to `docs/plans/damage/step-D-5.md` (130 lines, sha256 431a5cb569d9).
The report holds "measured" (with the manager's re-check and its notes on how the user wants a plan run) and "the build". The lip `THROW_LIP = (28.0, -3.0, 4.0)`: a tie-break on 4 dry casts at 2 mobs, built on the user's word; the touch tool fixed; the arena after it 0.882 / 0.201 / 0.195, its brain p50 0.56-0.57 ms accepted as measured.

### Step D-6, measured, the build, the live run (2026-12-20, 2026-12-21): CLOSED by the user "close D-6 as it is", committed 2bc27c4 (`damage\d6\`, `runs\v2\damage_d6`)
Filed 2026-12-21: moved word for word to `docs/plans/damage/step-D-6.md` (180 lines, sha256 3da186e11b06).
The report holds "measured", "the build" and "the live run". The arena 0.863 / 0.210 / 0.202, the open loop 426 / 455 / 330 (two gate rows MISSED, closed as it is). Live: 18 touches of 31 kills = 0.58 against D-4's 0.26; the A/B of the two brains on the run's ticks: the same option at 17 of the 18 touches - mostly the place (more mobs at our height, 104 s on slopes). **No live run shows this build at D-4's touch rate: 2b-2's first runs will.** Three findings on PLAN-utility's 2b-2 list (2026-12-21).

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
