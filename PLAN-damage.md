# PLAN-damage: taking fewer touches - spacing with a mob that will survive the cast

**Status: PROPOSED 2026-12-17, until the user's OK on "Questions for the user".** Written by the damage plan session
(Fable; worktree `utility-build`, on f8bc50c). Nothing is built in `neuro/` or `tests/`. Its steps run before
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
through. The fit searches a wide grid and refuses a best point on the grid's edge. `tau_s`, `touch_s` as it finds them.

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
  within the reach on that side while a shot is on offer. With no shot on offer and no such place: to the mob's own side.
  Not twice with no cast between.
- *Its value:* the cast's worth, less the walk + the turn + the cycle, less the touches where it ends (+ 1 when it passes
  the mob). *Its habit:* one number beside the most usual shot's 1, fitted (the prototype: 0.3; the graded stretches alone 0.15).
- *Played* as a `Walk` for one of your recorded steps, then the shots choose again; still none on offer: walk on until one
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
| **D-1** | D1 + D2 | **Arena** (3 characters, seeds 1-3, 600 s, beside today's brain in the same world): `stuck` 0, 0 falls by a hop, the rhythm within 0.03 s, early 0; touches a kill at least a quarter under today's brain's on all three (the prototype's D1 + D2 alone: 1.00 / 0.27 / 0.24). **The `JJ2_RUN` mark off.** **Fit:** no best point on an edge. **Open loop:** no row under 414 / 440 / 311 (the prototype: 416 / 442 / 321 - the side row 2 casts under today's until D-2 brings it to 425); the hop onto a surviving mob on JenkinsJob2's middle third: expected <= 1.3 x yours (4 of 23) |
| **D-2** | D3 | **Open loop:** no row under 418 / 448 / 318. **Arena:** casts at nothing <= 0.06 on all nine runs (the prototype 0.011-0.052), **the `DRY` mark off**; `early` 0. **Hands:** PLAN-motor M2's gate again, no row worse; holds' AUC against the pool 0.45-0.55. **Offline:** of the 13 dry casts another offset would have hit (`damage\offset\bot_v3.txt`), >= 10 given a span that holds the mob |
| **D-3** | D4 | **Arena:** no stretch of 0.5 s or more waiting in the dead zone; touches a kill not above D-2's + 0.05. **Offline:** a step on offer at all eleven slope moments of `damage_bot_replay.py`. **Open loop:** rows not under D-2's; a new row "a shot on your side, or a step from that mob"; steps expected on JenkinsJob2's middle third 0.5-2 x yours. **In the swing:** on your 41 steps the walk begins at the swing's end |
| **D-4** | **The live 10 minutes** (JenkinsJob2, Perion Street Corner's bottom platform, video, the user watching), read by the run-analyst with `damage_hits_events.py` | **Touches a kill <= 0.45** (baseline 0.69, yours 0.09); casts with a surviving mob within 30 px <= 8 % (12.7); no wait of 2 s or more beside a mob; step 2's seven rows, rows 2-3 not worse than the baseline's. Reported: hits a kill, steps a minute beside your 2.4, every touch with who closed the gap |
| **D-5** | D5, when the `star-shape` capture is in (before or after D-4) | The lip rule on the capture, its threshold from part A's fitted half, graded on the rest: >= 75 % of the dry casts up the slope explained, <= 5 % of the hits lost; else back to the user with the map of cases. Then M1b's rows, the arena, the open loop |

## Stop rules
PLAN-utility's, and: (1) a gate row missed: stop with the numbers, no workaround. (2) Nothing is tuned on the arena's touches: its
rates are not the game's (1.52 a kill there, 0.69 live). (3) A number that must move to pass a gate goes back to the fit, never
into the code. (4) D-4 worse than the baseline on touches a kill: stop, D-3 is switched off first and measured again.

## Questions for the user
1. **The design, D1-D4: OK to build in this order?**
2. **The arena's rules (D1):** a simulator rule changes on your word. As measured, with "thrown away from the mob" as the
   unsettled part?
3. **D-1 alone costs 2 casts on the open loop's side row** (416 against 418); D-2 wins them back. Accepted for one step?
4. **D-4's line, 0.45 touches a kill:** it is a third off the baseline, not your level. Right for a first step?
5. **On a slope with no shot anywhere else, the step may walk through the mob** (one touch) to shoot back from below. Would you?

## Footage asked of the user
1. **`star-shape`** (D-5; about 170 casts; `record --character JenkinsJob2 --label thief --label star-shape`; one Stump at a
   time, nobody near). A: from the bowl's right-hand slope - its foot, a third up, two thirds up, just under its edge - at a mob
   on the upper flat about 100 and 220 px past the edge, 6 ground shots + 6 jump-shots in place each (96). B: the same at
   the 60 px step further right (32). C: from the edge down at a mob in the bowl, 150-320 px away (20). D: a mob 0-60 px
   lower, 70-150 px away (20). A alone decides the rule.
2. Welcome, blocking nothing: 30 minutes of JenkinsJob2 farming Perion Street Corner (more steps, more close mobs);
   `--label knock-direction`: a mob walking into our back, we into a mob's back, a dozen each, standing still.

## Found, not this plan's
- The bot casts 0.58 s after a hit, you 1.1 s (JenkinsJob2) / 0.7 s: a likeness item for PLAN-utility step 6.
- `tests/arena.py` `report` fails when two gestures planned a cast for the same moment (it sorts the `Play`s).
- The style's jump-shot pool holds chords sent attack key first (6 of 254 at JenkinsJob2's tier): they start no jump.
- 2b-0's reading of the bot's hits took the flying star for a number 13 times (`damage_slope.py` has the stricter rule).

## Lines for PLAN-utility.md, on the user's OK
- **B5:** "tau_s and touch_s come from a wide search, never a point on its edge (PLAN-damage 3)."
- **B6, "Keeping off a mob":** "A touch is priced per surviving mob where the shot's own movement ends (PLAN-damage D2)." New row:
  "**step** away from (or, with no shot anywhere, toward) mob m | a surviving mob within 150 px, a place within 160 px with a shot |
  the cast's worth | the walk + a turn + the cycle". The jump-shots: "drawn to fit the target: the offset, the turn tap (D3)."
- **The step table, "Damage":** D-1 to D-5 with these gates; 2b-2's slope cases are D-5's.

## Session prompts (Opus, high; each ends with the `handoff` skill)
**D-1.** "Work in the `utility-build` worktree. `git status` first: not clean, stop. Read PLAN-damage.md whole, then
`tests/arena.py` and the docstrings of `combat.py`, `replay_combat.py`, `tools/brain/damage_proto.py` (a prototype: read its
rules, do not copy its patches). Build step D-1: D1, then D2, tests first. Run its gate, every row, beside today's brain in the
new arena. A row missed: stop with the numbers. Met: the whole suite, `bot speed`, commit, push, the numbers under the step."
**D-2.** "The same start; D-1 must be closed. Read also PLAN-motor.md E3, E4 and 'Step M2'. Build D3: one array operation for every
shot and side, the old boxes of the jump-shots gone - the brain's ms is a gate row. Run step D-2's gate."
**D-3.** "The same start; D-2 must be closed. Build D4. The recorded steps go into the brain's style file through
`replay_combat.py fit` (fitted stretches only). Run step D-3's gate."
**D-4.** "The same start; D-3 must be closed. Tell the user to keep their hands off this window, then
`neuro run runs\v2\damage_d4 --seconds 600 --brain utility --character JenkinsJob2 --bot-fps 30 --video`. The run-analyst reads it
beside `utility_step2b1b_2`. Report step D-4's rows and every touch."
**D-5.** "The same start; the `star-shape` capture must be in the bank. Grade it with the commands of
`tools/brain/damage_slope.py`'s docstring (refit the threshold: `--fit-from v3` holds -15, not the -5 argued here). Nothing is
built before the user has seen the numbers."

## Commands (repo root, `.venv\Scripts\python`; no game, no GPU)
```powershell
tools\brain\damage_proto.py arena [--on timed ends tap step --tau 4 --touch 4.8] [--world old]   # the arena, today's / the plan's
tools\brain\damage_proto.py open  [--on ... --tau 4 --touch 4.8]     # the open loop's rows
tools\brain\damage_fit.py; tools\brain\damage_onto.py                # the price, the step's habit; the hop onto a mob
tools\brain\damage_bot_replay.py utility_step2b1b_2                  # the run's own decisions made again, the slope moments
tools\brain\damage_hands.py                                          # the fitted draws beside the user's hands
```
