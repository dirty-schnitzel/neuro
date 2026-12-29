# PLAN-simulator, step 11, the four open points: the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.
Received 2026-12-28 14:47. It corrects step-11-stopped.md on the hang. The step is not done.

All four are traced, on `sim-replace`, pushed, HEAD 6886051a. Nothing of the old simulator is deleted; no rule of the engine and nothing in the brain is changed. **One correction to my last report:** I described the rope-top hang wrongly. The tracker itself says "standing", and the 10 px limit is not what hides it; see 4.

## 1. The two readers: each had a fault, both mended, seed 3 is back
**`tools/brain/sim_exam.py` was wrong on stands of 0.15 s** (8da59242).
- It asked `b - a < 0.15` on a grid of 0.05 s, so the last digit decided. About every second stand of exactly four looks was dropped. `neuro/sim/hunt.py` had it right.
- Floor changes a minute, HHG2, 300 s (the world is counted on its own steps):

| Seed | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| The world itself | 15.2 | 15.8 | 20.2 | 14.8 | 12.2 | 13.4 | 13.4 | 12.2 |
| `sim_exam`, before | 14.4 | 14.4 | 17.4 | 13.8 | 11.2 | 13.0 | 12.4 | 11.0 |
| `sim_exam`, mended = `hunt.py` | 14.6 | 14.6 | 18.4 | 13.8 | 11.8 | 13.2 | 12.8 | 11.6 |

- Both still read up to 1.8 under the world: they only have the tracker's late place.

**`neuro/sim/measures.py` was wrong on floors made of two nodes** (f07dba65), and `hunt.py` uses its `visits`.
- It told floors apart by object, not by number. On The Murky Swamp II (three such floors) a walk from node 47 to 83 counted as a floor change. `sim_exam` had that right.
- HHG2 and Line 1 have no such floor; Ant Tunnel IV has one, and its live hunts read the same.

**Tests:** each fault has one, seen failing first. `test_sim_hunt.py` now holds all ten measures within 0.5 %, on seeds 1 to 8 and on one Swamp run, with no allowance.

**Figures already used that change:**

| Swamp | Live 20 min | Live 52 min | Simulated, 40 runs, today's brain |
|---|---|---|---|
| Floor changes a minute | 6.83 -> **5.47** | 7.15 -> **5.18** | **5.5** [4.9-6.2] |
| Between long floors | 2.18 -> **1.40** | 2.22 -> **1.27** | **1.5** [1.1-1.8] |
| Kills a visit | 3.76 -> **5.77** | 3.94 -> **6.83** | **5.59** [4.6-7.6] |
| Length of a visit, s | 11.6 -> **14.8** | 13.0 -> **22.4** | **17.1** [10-31] |

- **Live and simulated still agree;** both sides were read too high alike. The Swamp forecast in PLAN-simulator (6.95 / 2.15 / 4.15) and any Swamp experiment's floor figures are on the old reading.
- `sim_exam`'s live readings move little: hunt 2 10.95 -> 11.08, hunt a 15.33 -> 15.60, hunt b 16.22 -> 16.47, hunt 1 not at all.
- EXP, kills, hits and casts are not touched. The 36 fixed runs are the same to the last event and key; only these four Swamp figures differ.
- **Watch out:** a stored forecast keeps the old figures, and `measures.py` is not in its fingerprint. On this branch the forecasts are made anew anyway, because `record.py` changed.

## 2. The waits beside a mob: the bot's rules, not the engine
Two causes, both in `neuro/brain/utility/combat.py`:
- **"No second step away without a cast between"** (`stepped`, lines 1195 and 2017). The final state, seed 44, 78 to 82 s: he stepped away at 76.2 s and did not throw. A mob was then born 7 px beside him. "Wait" was his only option for 3.97 s, with three touches, all misses. JenkinsJob2, seed 53, 448 to 450 s: the same after a step at 442.4 s, 1.6 s, ended by a hit.
- **Waiting costs nothing in the bot's sums.** JenkinsJob2, seed 49, 251.3 to 253.5 s (2.17 s): three mobs walk through him. Stepping, crossing and approaching were on offer, each priced with one to three touches at 4.8 s; "wait" is worth 0, although a touch came at 252.4 s.

The one-floor definition makes it longer but is not the cause. With the mover on, the longest are 1.57, 0.73 and 0.70 s (60 and 16 runs). See it: `F:\dev\maple-corpus\work\simulator-plan\s11\wait1.py "the final state" 44 2.0`.

## 3. `stuck` on one floor: not the rope; it is my one-floor definition
- Seeds 10 (260 s), 13 (410 s), 18 (93 s), 27 (200 s): all four the same. The long floor has slopes. The one mob in the picture is within his 400 px sideways but 110 to 120 px lower, so no throw reaches it.
- He walks up only to mobs farther than his reach, and going elsewhere is the mover's work, which this definition leaves out.
- With the mover: 0 in 76 runs. So the row `stuck` says nothing on this definition.

## 4. The rope-top hang, for PLAN-movement
**What happens**
- He hangs up to about 2.5 px under the floor at a rope's top. The tracker calls feet within 3 px of a floor "standing" (`neuro/config.py:255` `stand_tol`; 5 px on a slope, line 257).
- The mover (`mover.py:922` `_arrive`) taps the walk key; the body on the rope does not move; the model is drawn back to the picture each look.
- The tracker's rescue needs a walk key held for 0.4 s without moving (`track/us.py` line 56 `STUCK_S`, used near line 291). With a goal this near, the key is never held that long.
- The 10 px flag (`config.py:818`) does not end it either: at 14 px the gap stays at 7.5; at 40 px it reaches 13.9 and is flagged, but he still does not get off.

**When, by how far the goal lies along the floor** (test world, 2.3 px under)

| Goal | Result |
|---|---|
| Up to 10 px | the way is "done" while he still hangs |
| 11 to 45 px | never ends |
| 50 px | got off after 3.1 s |
| 55 px | never in 12 s |
| 60 px and more | gets off (4 seeds each) |

**Shortest reproduction:** `tests/test_utility_mover.py::test_hung_2_px_under_a_ropes_top_he_gets_off_it`, three cases of 12 s, marked as strictly expected to fail (6886051a). The rope's top is at y 300, we hang at 302.3, the tracker says "stand", y 303.

**In a whole run:** `F:\dev\maple-corpus\work\simulator-plan\s11\hang_settings.json` (`neuro sim --bot --settings FILE`): Ant Tunnel IV, seed 42, from 215.7 s to the end. We are at y 148.3; the floor there is at 146.4.

**Can it come live without the floor being taken away? Not seen.**
- 136 runs with no drops, 26.7 simulated hours (Swamp 40 runs, hunts 1 and 2, 48 each): no stretch of 3 s or more, none even of 0.5 s; one of 0.3 s. That puts it under about 0.11 an hour (95 %).
- It is not ruled out: step 3 of this plan met one such hang in 648 runs without drops, with an older brain and engine.
- What brings it on is the up key let go 1 to 2 px too early while he is on the rope again.

At most 9 processes computed for the pools, with one small job beside them; the Python work ran at idle priority, but for one 36-run check at the end. I did not run the whole suite again, only the test files of what changed; those are green.
