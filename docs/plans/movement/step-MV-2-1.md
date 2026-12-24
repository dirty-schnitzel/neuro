# PLAN-movement: Step MV-2, session 1

Moved word for word from `PLAN-movement.md` (lines 340-394 of it) on 2026-12-24. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: d00b8aacf1312bbb0477c39fd494bd2d680df8503d53bccad4a4dddf4efe64bd

<!-- moved text below, word for word -->
## Step MV-2, session 1 (2026-12-24): BUILT. The body's exam MET, 152 of 156. THE SIMULATOR'S EXAM FAILED as first read, 6 of 10; its cause found (the simulator's camera) and tried on the same run: 7 of 10, the rule's least - COUNTED AS PASSED by the user the same day
Commits on `movement-build`: ad83fe4 (the body), dc89ae3 (the census), 11041ac (the corrections as the arena's default, the exam's tools), dc61b7f (the camera, alone, so that it can be taken out). Outputs: `F:\dev\maple-corpus\work\movement-plan\mv2\` (the tables as printed, `body\`, `camera\`, `onefloor\`, `scripts\`), the runs `...\movement-plan\sim\`. The merge's suite before building: 5 failures, 4 of them of four parts running at once (each passes alone); the fifth, `test_window.py::test_run_wrong_size_pauses...`, fails the same way on `dev` f31b124 and `utility-build` e02e8ed: not the merge's.

**1. The census: the map held fewer mobs.** By N5's method (`tools/brain/mob_census.py`, which reads a hunt's own log too: on hunt 2 the log gives 11.2, the kept replay 11.4). FILL = the census + half the kills between two rounds.

| | census | live mobs in view | kills a minute | fill |
|---|---|---|---|---|
| N5 | 13.6 +- 3.6 | 5.6 | 15.8 | 14.5 (the formula: 15) |
| hunt 2 | 11.4 +- 1.9 | 3.6 | 12.3 | **12.1 -> 12** |
| hunt 1 | 12.0 +- 2.5 | 4.3 | 14.0 | **12.8 -> 13** |

Births equal kills on both (seen / expected 91 / 94 on hunt 2, 78 / 85 on N5): the map sat still at a lower level. **Why: NOT KNOWN.** Ruled out: the tracker (MV-1: every mob seen by eye is tracked), the bot's way of playing (two older hunts of the bot on this map read 13.4 and 16.2), mobs outside the counted stretches (3 %), births lagging. The census reads about 1.2 high on simulated hunts of a known fill (16.2 for 15, 13.3 for 12, 14.3 for 13); 12 and 13 were fixed before any row was seen and are the ones used.

**2. The body model** (`neuro/nav/body.py`, config `Body`, every rule with its line in `docs/game_rules.md`; `tools/nav/replay_body.py`). A stretch between two events is solved, not stepped: the result does not depend on the steps. Nothing was fitted: the numbers are the evidence's (the rope's lower end, 0.5 to 5 px: REF's first half cannot tell them apart, 0.5 kept).
- **ITS OWN EXAM: MET, 152 of 156 = 97.4 % (96 %)** - hunt 2's floor changes and rope tries told BEFORE their key: jumps 82 of 85, drops 31 of 32, rope tries 33 of 33, leap 1, falls 5; without 180-253 s. The same on the user's play: REF 97.6 %, K1 97.7, K2 97.2, K3 99.0, K4 97.2, N5 97.1.
- For session 2's gate, as it stands (REF's second half, K1-K4, N5, H2): floors 3,590 of 3,645 = 98.5 %, ropes 708 of 723 = 97.9 %; false flags a minute 1.14 / 0.63 / 1.48 / 1.84 / 2.55 / 1.79 / 0.30 (K3 and K4 above the prototype's 1.66 and 1.88; the line is 3.0); holes of 0.75 s usable 85-96 % (K4 85.3); the delay within 15 ms after 20 jumps 100 %; the missed ropes 34 of 39, but the lists of K1 and K2 are not the cleaned ones ("G again").

**3. The simulator** (`tests/arena.py`, `tests/arena_floors.py`: their texts say each rule). The body and the keys' real moment on both; the mobs, the late picture through the card, the tracker's own `Place` and the tag's holes on whole maps. The one-floor arena keeps PLAN-damage's mobs. Inputs, no code: the fill (`cap`), the blows a kill (`tests/world/blows.json`, `tools/brain/world_blows.py`: Neuralz's come out as `NEURALZ` to the kill, Beeperz kills Line 1's mob with one cast 1,436 times in 1,455). A hit on a rope does not throw us off.

**4. The tools:** `tools/brain/sim_forecast.py`, `sim_exam.py`, `sim_clocks.py` (tests: `tests/test_sim_exam.py`). They read N5, hunt 1 and hunt 2 to the same digits as `review\final\`; looks whose goal is `rest` are left out. `review\final\` is not to be run on these `tests/`.

**5. MV-1's forecast again, the map filled to 15: MET** - all ten medians inside its ranges, for hunt 2 and hunt 1 (`f_mv1.txt`, `f_mv1off.txt`); the clocks agree (jump +0.001 s, walk +0.002, kill +0.007). This was before the camera; with it that forecast no longer comes out (floor changes 12.9, kills 14.0 a minute), as it was made with the wrong one.

**The exam, section 4's rule unchanged, each hunt with its own fill:**

| | Hunt 2 | First reading (fill 12) | With the camera measured (fill 12) | Hunt 1 | First reading (13) | With the camera (13) |
|---|---|---|---|---|---|---|
| **Already walking at the last kill** | **0.60** | 0.61 [0.55-0.68] | 0.63 [0.55-0.69] | **0.30** | 0.35 [0.28-0.44] | 0.32 [0.22-0.44] |
| Still there 1 s after it | 0.06 | 0.08 [0.05-0.12] | 0.07 [0.04-0.11] | 0.10 | 0.12 [0.06-0.21] | 0.11 [0.06-0.17] |
| Pauses a minute | 2.93 | 2.60 [1.93-3.00] | 2.46 [1.78-3.22] | 4.00 | 2.53 [1.71-3.40] | 2.68 [2.04-3.39] |
| Kills a minute | 12.26 | 15.00 [14.09-15.53] OUT | 13.17 [12.22-13.93] | 13.99 | 15.40 [14.50-16.27] | 13.55 [12.50-14.80] |
| Casts a kill | 2.28 | 2.03 [1.96-2.13] OUT | 2.12 [2.04-2.23] OUT | 2.24 | 2.03 [1.88-2.15] | 2.14 [1.99-2.29] |
| Floor changes a minute | 10.95 | 11.70 [10.22-13.86] | 13.93 [12.36-16.61] OUT | 11.99 | 11.50 [9.54-13.63] | 13.20 [11.21-16.23] |
| Changes between long floors a minute | 4.72 | 4.63 [4.29-5.27] | 5.20 [4.73-5.91] OUT | 4.30 | 4.50 [3.80-5.00] | 5.10 [4.40-6.17] |
| Kills a visit of a long floor | 2.36 | 2.83 [2.39-3.06] OUT | 2.26 [1.83-2.63] | 2.77 | 3.05 [2.52-3.56] | 2.40 [1.87-2.84] |
| Length of such a visit, s | 6.05 | 8.69 [6.57-9.95] OUT | 6.95 [5.23-8.10] | 8.10 | 9.46 [7.33-11.57] | 6.75 [4.81-8.42] |
| Failed moves in 10 minutes | 9.2 | 7.3 [4.0-15.5] | 13.3 [6.9-21.1] | 5.0 | 7.0 [3.0-14.3] | 11.0 [4.0-19.7] |
| **Inside; the verdict** | | **6 of 10: FAILS** | **7 of 10: passes** | | (7 of 10) | (8 of 10) |

- Hunt 2 without the 67 s hang: 6 of 10 at the first reading too.
- **The cause, by section 4 ("looked for first and tried on this same run"): THE SIMULATOR'S CAMERA was made up.** It drew our feet at y 385 of the picture; the game has them at about 547. So the simulated bot saw the floor BELOW its own (the ground from floor 58 on every look; in the game on 2 % of them) and not the one above, and went down to it: 27 % of its standing time on the ground floor, hunt 2 7 %, hunt 1 13 %, the user on N5 23 %. That floor holds a third of the spawn points, all one-blow kinds.
- **The camera, measured** (`tools/nav/camera_rule.py`, `neuro/nav/camera.py`, `docs/game_rules.md` J, question 20 answered): feet wanted at 684, 519 of the window, a 28th of the way every 0.030 s in whole px, held in the map's bounds. Read off REF's first half; on seven captures 0-6 px off the real one in the middle, 5-17 at p90 (the made-up one 90-162 px off in y). None of the ten measures was looked at to make it. **The live mobs in view then agree without being asked to: 3.61 a look, hunt 2's 3.62** (6.2 with the made-up camera at a fill of 15, 4.9 at 12) - most of MV-1's "thinner map" was this.
- *Against counting it as the pass:* the correction was made after the failure was seen, on the run that failed; 7 is the least the rule takes; the bot still changes floors too often in the simulator (13.9 a minute, hunt 2 10.9). *For it:* it is a fact of the game measured on other recordings, and hunt 1, on which nothing was chosen, has 8 of 10. A right simulator passes the rule 92 times in 100.

**6. Combat's one-floor references, recorded again** (20 seeds; old -> new, touches a kill): JenkinsJob2 0.842 -> **0.972**, the reference 0.195 -> **0.216**, the final state 0.188 -> **0.218** (foretold 0.99 / 0.22 / 0.22). Every row met in 59 of 60 runs; the other (the final state, seed 8, 310.26 s): a jump key 13 ms before a landing on a slope, which the game loses (PLAN-damage's known one).

**Not in this session's gate, run because later steps use it - MV-1's gate of 106 runs with the camera in: MISSED by one**, Neuralz on HHG2 39 of 40, the others 63 of 66 (3 misses allowed); the stays on the marks 24 of 24.
- Neuralz, seed 17: the old mover walks to and fro on the small step 108 before its running jump to 127 (371 s in the 15-minute run). The mover's; MV-3 replaces it.
- Beeperz's reference on Ant Tunnel IV, seeds 1 and 3: `drop 313>363` (603 px deep) and `350>148` (1,002 px), which the body refuses: down + jump only onto a floor at most 600 px below. That limit was HeavenClient's (A6), never seen on footage; **the user confirms it (2026-12-24: "No doesnt work")**, so these are faults of the old mover's net, not of the simulator. Four drops of the old mover's net on that map are deeper (also 231>16, 646 px; 313>89, 960 px).
- JenkinsJob2, Ant Tunnel IV, the marks, seed 2: home late (66 s).

**The suite on the final code:** 1,820 tests, 1 failed - `test_run_wrong_size_pauses...`, which fails on `dev` too (above); three more of the card's failed with four parts running at once and pass alone. `bot speed`: a tick 15.2 ms, the merge's 15.2: not moved (nothing the live bot runs was changed: `nav/body.py` and `nav/camera.py` have no caller in it yet).

**Where the step stands.** Built, tested, committed and pushed; both questions ANSWERED by the user, 2026-12-24: (1) the simulator with the camera corrected: "Count as passed" - PLAN-utility's step 5 and MV-2's second session may start; (2) down + jump onto a floor more than 600 px below: "No doesnt work". Nothing of this session is left to run; the status block is the manager's.

