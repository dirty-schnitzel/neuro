# PLAN-movement: Step MV-1

Moved word for word from `PLAN-movement.md` (lines 333-465 of it) on 2026-12-24. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: fa9071bc0f5a0a4d285850dcc490b26f9a7e7d918cddb5a5e4c914fa60314efe

<!-- moved text below, word for word -->
## Step MV-1 (2026-12-23): BUILT; the tests and the one-floor references MET; the arena MISSED in 5 of 480 runs, all JenkinsJob2's - ACCEPTED by the user the same day; the repairs and the live run to come
Commits on `movement-build`: ac56efe (the `[pet]` table), 8ba8110 (the step), 7cbae26, 10fd97e, 3e9385e, f9fc0cd (faults found by the gate's own runs), 1b256fb (the arena's). Outputs: `F:\dev\maple-corpus\work\movement-plan\mv1\`.
- **Built as the row says:** `brain/utility/places.py`, `where.py`, `way.py` (the adapter, deleted in MV-3), `go` and `linger` in Combat, the marks as a fence, the log's rows; each file's docstring is its logic end to end. `styles/user.brain.json` holds the choice's habit fitted on K1 + K3 (426 journeys, 1.063 a second of travel): seen 1.71 s, number 0.59, onward 0.09, fresh -0.38 - R's own, reproduced. `moves.py`, `travel.py`, `navmap.py` are not changed.
- **Decided while building (not in V1-V7's letter; none is a map's or a character's number):** (1) any shot on offer: the old list competes as before; with none, `where.py` gives ONE answer - approach, go or linger. (2) Nothing is asked or acted on in the air; it is asked again when the mobs in view change, each 0.5 s, and at the end of a way or a shot. (3) The place we are going to keeps counting the mob it was chosen for while that mob is remembered out of the picture, until we stand at its point: else two mobs at the picture's two edges send us back and forth. (4) No point within 24 px of us is gone to: the old mover calls up to 22 px short "close enough". A run-up it leaves standing short starts from where it stands, once. (5) In roam a stand of 10 s with a mob known is `stuck`, by choice or not; only the marks excuse one. (6) With no picture of the map (the open loop, one floor) nothing of this is asked, so Combat's references stay to the digit.
- **Faults of the build that its own gate runs found, each fixed with a test seen failing first:** (a) short walks to one point over and over (`stuck`, platform mode on Line 1); (b) a remembered mob was dropped only when its whole ground was in one picture, which Line 1's 3,490 px floors never are: 15 expected on a place that held 1 (K1: found / expected 0.08; now N5 0.69, K1 0.66, K3 1.02 over the user's arrivals); (c) a stand of 528 s hidden from the `stuck` count (5); (d) "never left" counted the point we stood at: with no shot on offer there it forbade every other place and offered none (90 s on one spot, Ant Tunnel IV, the final state's facts, seed 8). It holds now only while another point of our floor can still shoot the mob.
- **The arena was wrong too, in `tests/arena_floors.py` only:** a hit threw us out of the map at its sides, at a wall's line and up a steep slope (`docs/game_rules.md` A9 has the sides); the client's 25 px stubs stopped flights the user makes (F on N5); a ledge the client stores twice had a number the tracker never gives.
- **The tests' row: MET** (96 new ones, every point of the row). The whole suite on f9fc0cd: 1,713 passed, 0 failed (four parts at once, then the loop-timing files `test_window.py` and `test_runner.py` alone: beside other work they fail). **`bot speed`: not moved** - turn about on the free machine, four times each: before the step (ac56efe) 15.7-16.3 ms a tick, now 15.6-16.0; the 14.8 of 2026-12-21 is not reached by either today.
- **The one-floor references: MET, to the digit** (20 seeds): touches a kill 0.848 / 0.195 / 0.189, falls 0, early jump keys 0, `stuck` 1 of 60 (JenkinsJob2, seed 16); Combat's open loop 426 / 455 / 325, a shot or a step 471.
- **The arena's row, 4 characters x 3 maps x 20 seeds x 10 minutes, each mode:**

  | character | map | roam: floors with a kill, least-most | kills a run | casts a kill | platform mode: forced drops | times off the marks | the longest way home, s | dry lines |
  |---|---|---|---|---|---|---|---|---|
  | Neuralz | Henesys Hunting Ground II | 11-17 | 167-195 | 2.2 | 41 | 72 | 15.1 | 23 |
  | Neuralz | Line 1 | 8-15 | 116-154 | 2.7 | 142 | 616 | 9.6 | 108 |
  | Neuralz | Ant Tunnel IV | 16-20 | 111-165 | 2.4 | 19 | 0 | 0 | 25 |
  | JenkinsJob2 | Henesys Hunting Ground II | 11-16 | 137-158 | 3.0 | 40 | 57 | 17.6 | 21 |
  | JenkinsJob2 | Line 1 | 2-7 | 29-53 | 10.0 | 157 | 611 | 14.5 | 114 |
  | JenkinsJob2 | Ant Tunnel IV | 6-11 | 23-43 | 13.6 | 75 | 44 | 69.2 | 63 |
  | the reference | Henesys Hunting Ground II | 15-23 | 329-377 | 1.2 | 23 | 33 | 12.2 | 22 |
  | the reference | Line 1 | 10-16 | 178-209 | 2.5 | 164 | 675 | 7.5 | 90 |
  | the reference | Ant Tunnel IV | 14-20 | 124-150 | 3.4 | 13 | 1 | 3.1 | 24 |
  | the final state | Henesys Hunting Ground II | 15-23 | 316-376 | 1.2 | 23 | 34 | 12.7 | 21 |
  | the final state | Line 1 | 8-18 | 188-214 | 2.4 | 160 | 665 | 17.5 | 70 |
  | the final state | Ant Tunnel IV | 15-19 | 122-152 | 3.5 | 12 | 2 | 21.7 | 21 |

  - **0 `stuck`, 0 falls out of the map, 0 `go` or approach to an unmarked place in 480 runs; the dry-marks line printed on every map. Neuralz, the live character, passes all 120 of its runs.**
  - **The 5 misses, all JenkinsJob2's (10 to 14 casts a kill on these two maps):** (i) roam, Line 1, seeds 7, 11, 12: kills from 2 floors where 3 are asked. No fault of the choice found: 29-46 kills a run, 48-60 `go`s to another floor in each, never still for more than 0.3 s; the mobs die on its two longest floors. (ii) platform mode, Ant Tunnel IV, seeds 9 and 10: home after 69.2 and 64.8 s where about 60 are allowed (the leash 42 / 39 + the way 6 + 15). The leash ended the shooting on time; then the old mover missed the rope exit `-5>313`, landed one floor lower and went round, with mobs hitting it on the way. MV-2 and MV-3 replace that mover.
  - A link that failed twice in one ten-minute run: Neuralz on Henesys Hunting Ground II in 6 of 20 roam runs, one link each (counted; stop rule M6 starts with MV-3).
- **The brain's cost:** alone on the machine, one floor: about +0.015 ms a tick beside ac56efe (medians of 0.51-0.71 before, 0.53-0.69 now). In the gate, four runs at a time: Neuralz 0.58 ms in roam, 0.35 in platform mode; the other three 0.61 / 0.34-0.48, a hair over the 0.6 line under that load; p99 1.4 ms.
- **The open loop, information only** - the floor of the user's next cast named first / among the first two, beside R's own policy on the same moments:

| | journeys (n) | R | cast ends (n) | R | the user stays, it goes | R |
|---|---|---|---|---|---|---|
| K1 | 52.9 / 67.0 (306) | 49.7 / 63.7 | 60.1 / 73.7 (577) | 58.5 / 67.1 (617) | 20.1 % | 30.9 |
| K2 | 44.3 / 59.2 (255) | 61.2 / 71.8 | 79.1 / 87.7 (860) | 72.6 / 81.7 (923) | 3.2 | 17.2 |
| K3 | 65.3 / 86.8 (121) | 68.6 / 85.1 | 88.2 / 90.7 (1,067) | 89.9 / 91.1 (1,184) | 9.0 | 8.3 |
| K4 | 75.2 / 80.5 (149) | 71.8 / 79.2 | 79.8 / 85.5 (992) | 84.7 / 88.1 (933) | 14.8 | 11.7 |
| K4, 194 + 231 marked | 83.7 / 87.6 (129) | - | 84.9 / 97.3 (929) | 89.5 / 93.1 (926) | 10.4 | 7.1 |
| N5 | 50.0 / 76.0 (50) | 58.0 / 68.0 | 86.3 / 90.5 (315) | 88.9 / 91.1 (315) | 6.1 | 6.1 |

  R ranks only the floors the user casts from; ours ranks every place, so a small step between two long floors is often named before the long floor (N5: 14 of the 25 journeys it names wrong). K2's flying mobs: not looked into. Measured again on the final code: the same numbers.
- **The pet's table (ac56efe):** `neuro/profile.py` reads `[pet]`; Beeperz drinks both potions, HP 40 %, MP 10 %. The recorded copy of 2026-12-22 has "?" for both: measured, the thresholds differ between its four recordings (about 70 / 30, then 60 / 10), so the plan's 40 / 10 would be false for K1-K4. Nothing reads the table yet.
- **Decided (the user, 2026-12-23: "Recommendation accepted"):** the live line "every time on a small step ends on a long floor within the way's seconds + 5 s" is counted from the last cast made on the step (from the arrival, if none was made): V3 lets a small step be a place to shoot from, and the line is there to find us stranded. Counted from the arrival, 17 of 54 stays in the arena (Neuralz, 2 seeds) and 3 of the user's own 24 on N5 miss it; from the last cast, 1 of 54 and 2 of 24.
- **The live rows: NOT RUN.** They come with the repairs and the forecast (the amendment, sections 3, 4, 8 and 9). The line on small steps above is reported, no longer a gate: the user's own play would pass it in 6-25 % of 15-minute runs.

### MV-1's rest (2026-12-24): the four repairs BUILT, the forecast MADE and inside the amendment's; one row missed as written - Combat's one-floor references moved with the Motor's repair - ACCEPTED by the user the same day; the live run to come
Commits on `movement-build`: 93f5f06 (the Motor), bf5b1c3 (the run-up), e2a547a (the marks), 0c6ce22 (the walk through the last kill), and `tools/play/clips.py` for the blind clips. Outputs: `F:\dev\maple-corpus\work\movement-plan\mv1\rest\`; the forecast's rows `...\review\final\forecast_built_*.jsonl`. Every repair's tests were seen failing on the code before it.

- **The Motor's three walk-key faults (PLAN-motor is DONE and has no manager: this is their record).** All three are in `neuro/motor/motor.py` since 2026-12-10. The rule now, in its docstring: a held walk key has ONE press that stays down.
  1. *A moving gesture inside a turn's drawn gap* (`_schedule`): the brain had swapped the walk keys, the new key's down was still to come, and the gesture pressed the key itself, earlier. Two presses stayed open; letting the key go closed one of them only. Now the gesture's press takes the place of the waiting one.
  2. *A moving gesture asked while its walk key is down for a tap* (`play`; a turn's tap): the tap's key-up came as planned and the key was in nobody's held set, so the walk ended there. Now that press stays down and the key is held.
  3. *A moving gesture taken back before any of its keys went out* (`cancel`): its walk key's press was dropped and the key stayed in the held set, so nothing pressed it again. Now it is pressed for the hold.
- **The run-up:** config `Utility.run_up_px_s` = 40, with the reason beside it; `way.py`'s `_Travel` gives each running jump and running rope grab its own run-up. `moves.py`, `travel.py` and `navmap.py` are not changed.
- **The walk through the last kill:** config `Utility.walk_on`, on; `--no-walk-on` turns it off on `neuro play`, `serve` and `run`. The program's log says it under the character's line ("the walk through the last kill: on" / "OFF (--no-walk-on)"), each hunt's log in the brain's line. Its distances are seconds of the character's own walk (0.1, 0.4 and 1.0 s; the prototype's 15, 60 and 150 px at Neuralz's 150 px/s). Combat's docstring has the rule, and that Where is asked while the last star flies.
- **The marks:** a jump-shot - moving, backward, turning - whose hop comes down on an unmarked floor is not offered. **Wider than the prototype:** a jump straight up under a low unmarked step comes down on that step, so it is not offered either. Not covered, not looked into: the jump OVER a mob (`_cross`), which checks our own floor's end only.
- **The two-marks test** in `tests/test_arena_floors.py` runs on seed 3 on 10001011 (22 s into it the bot is off its marks); its rows are the same.

**MISSED AS WRITTEN: "Combat's one-floor references stay to the digit".** 20 seeds, `arena_gate.py`: touches a kill **0.842 / 0.195 / 0.188** where the reference is 0.848 / 0.195 / 0.189. Falls 0, every row of that gate met (`stuck` 0 of 60; before the repair 1 of 60).
- *Which change:* the code before the repairs (8979186) gives 0.848 / 0.195 / 0.189 on the same day; the Motor's commit alone gives 0.842 / 0.195 / 0.188; the other three repairs change nothing.
- *Where* (`onefloor_diverge.txt`, by `diverge.py` beside it): 56 of the 60 runs are the same to the last key. The other 4 (JenkinsJob2 seeds 16 and 20, the final state seeds 10 and 15) each hold ONE moment in which fault 1 happens, and their first differing key comes 1.1-1.9 s after it. No run differs without such a moment.
- *Why the amendment expected no change:* its check was 5 seeds of 300 s, in which the fault never happens (`review\w3-executor\of_built.txt`). The reviewers' own build of the four repairs (`review\w3-executor\copy`), run through these 60 runs, gives the same keys as this one, 60 of 60 to the last (`onefloor_proto.txt`).
- **ACCEPTED (the user, 2026-12-24: "accept"):** the repair stays and 0.842 / 0.195 / 0.188 are the references until MV-2's first session records them again. Nothing was changed to make the row pass.

**The forecast** (`forecast.py --name built`, 2026-12-24; median [5-95 %] of 48 runs; the amendment's own numbers were the prototypes'):

| | Hunt 2, built | the amendment | Hunt 1 (`--no-walk-on`), built | the amendment | The user on N5 |
|---|---|---|---|---|---|
| **Already walking at the last kill** | **0.62** [0.56-0.70] | 0.63 [0.57-0.71] | **0.36** [0.28-0.47] | 0.36 [0.28-0.47] | 0.57 |
| Still there 1 s after it | 0.07 [0.04-0.11] | 0.07 [0.04-0.10] | 0.13 [0.05-0.20] | 0.13 [0.05-0.20] | 0.01 |
| Pauses a minute | 2.76 [2.13-3.56] | 2.7 [2.1-3.6] | 2.60 [1.80-3.36] | 2.6 [1.8-3.4] | 3.1 |
| Kills a minute | 16.23 [15.40-17.04] | 16.0 [15.2-17.2] | 15.90 [14.90-17.07] | 15.9 [14.9-17.1] | 18.7 |
| Casts a kill | 2.00 [1.91-2.07] | 2.03 [1.93-2.12] | 2.02 [1.91-2.13] | 2.02 [1.91-2.13] | 1.97 |
| Floor changes a minute | 10.60 [9.09-11.87] | 10.5 [9.2-12.1] | 11.30 [8.80-13.60] | 11.3 [8.8-13.6] | 8.9 |
| Changes between long floors a minute | 4.00 [3.69-4.53] | 4.0 [3.7-4.4] | 4.10 [3.64-4.60] | 4.1 [3.6-4.6] | 4.4 |
| Kills a visit of a long floor | 3.55 [3.06-3.93] | 3.6 [3.1-3.8] | 3.35 [2.80-3.99] | 3.4 [2.8-4.0] | 4.0 |
| Length of such a visit, s | 10.31 [8.58-12.53] | 10.2 [8.5-12.0] | 9.84 [7.51-12.76] | 9.8 [7.5-12.8] | 10.7 |
| Failed moves in 10 minutes | 6.00 [2.67-11.10] | 6 [2-11] | 6.00 [1.00-11.00] | 6 [1-11] | - |

- Already walking at more than half of the last kills: 48 of 48 runs of hunt 2 (the lowest 0.51), 1 of 48 of hunt 1 (the highest 0.54). The live rows on hunt 2's runs: 0 deaths, 0 `stuck`, no key down at the end, kills from all 5 long floors, 48 of 48; one link fails 5 times at most (the row: 8), the longest stay on a small step after its last cast 12.7 s (the row: 30). A link that failed twice, three or more of them in a run: 13 of the 48 runs (the prototypes 8; counted).
- **The simulator's gate (106 runs): MET.** Neuralz on HHG2 40 of 40; the other characters and maps 65 of 66 (3 misses allowed). The miss is the prototypes' own: the final state, Ant Tunnel IV, the marks, seed 1, home late (70.9 s).
- **The stays on the marks:** 24 of 24 pass; off the marks 0.42 times a stay (the prototypes 0.58), the longest way home 6.0 s, kills a minute 7.5 (7.3).
- **The whole suite:** 1,732 passed, 0 failed (four parts at once, then `test_window.py` and `test_runner.py` alone).
- **`bot speed` and the brain's time a look:** not moved. Alone on the machine, turn about with the code before the repairs (8979186): a tick 15.6 / 15.1 / 16.0 ms before, 15.1 / 15.6 / 16.3 now; the brain's p50 on HHG2 in roam 0.57 and 0.62 ms before, 0.58 and 0.61 now (the line: 0.6), on the marks 0.56 and 0.59 before, 0.55 now (its first reading); p99 1.2-1.9 ms on both.
- **The live run:** below. Its reading: `clocks.py --forecast built <hunt 2>` first, then `exam.py read <hunt 2> --off <hunt 1> --forecast built`; the clips with `tools/play/clips.py cut` (tried on two old recordings: the colours, the covering and the key's file are right).

### MV-1's live run (2026-12-24): all five hunts READ. The repair shows; platform mode MET; the simulator FAILS its exam by the rule as written, 5 of 10; a thinner map explains the kill rate, not proven as the whole cause; one live row missed by a lost name tag
Neuralz, Henesys Hunting Ground II, `neuro play`, likeness 1, the user watching. Hunt 1 (`--no-walk-on`) `runs\card_hunt\20261224_092642_card_hunt_1`, 10.0 min; hunt 2 `20261224_094234_card_hunt_2`, 15.3 min, recorded: bank `2026-12-24_0942_bot_15m22s_s00`. Outputs `...\mv1\rest\` (`live_clocks.txt`, `live_exam.txt`, `live_exam_no_hole.txt`, `thin*.txt`, pictures).

**What the user saw.** Hunt 1: "Wow, that is seriously impressive for step 1, I could barely tell the differnce with a human, we are 100% in the right direction"; "No other players, nothing went wrong"; "Some incidents of getting stuck a little bit when landing on boxes and platforms by mistake, this is out of the scope of this session I will refine it later, plan continues". Hunt 2: "Name tag got lost due to a ladder, mark this section for later investigation and fix (outside the scope of this session)"; "No other players, nothing went wrong except that".

- **The clocks agree** (`clocks.py --forecast built`): the jump -0.002 s, the walk -0.007, the kill seen -0.001 (the line: 0.05).

| | Hunt 2 | the forecast | Hunt 2 without the hang | Hunt 1 | the forecast |
|---|---|---|---|---|---|
| **Already walking at the last kill** | **0.60** | 0.62 [0.56-0.70] | 0.61 | **0.30** | 0.36 [0.28-0.47] |
| Still there 1 s after it | 0.06 | 0.07 [0.04-0.11] | 0.05 | 0.10 | 0.13 [0.05-0.20] |
| Pauses a minute | 2.93 | 2.76 [2.13-3.56] | 3.00 | 4.00 | 2.60 [1.80-3.36] |
| Kills a minute | 12.26 OUT | 16.23 [15.40-17.04] | 13.24 | 13.99 | 15.90 [14.90-17.07] |
| Casts a kill | 2.28 OUT | 2.00 [1.91-2.07] | 2.28 | 2.24 | 2.02 [1.91-2.13] |
| Floor changes a minute | 10.95 | 10.60 [9.09-11.87] | 11.89 | 11.99 | 11.30 [8.80-13.60] |
| Changes between long floors a minute | 4.72 OUT | 4.00 [3.69-4.53] | 5.10 | 4.30 | 4.10 [3.64-4.60] |
| Kills a visit of a long floor | 2.36 OUT | 3.55 [3.06-3.93] | 2.36 | 2.77 | 3.35 [2.80-3.99] |
| Length of such a visit, s | 6.05 OUT | 10.31 [8.58-12.53] | 6.35 | 8.10 | 9.84 [7.51-12.76] |
| Failed moves in 10 minutes | 9.2 | 6.0 [2.7-11.1] | 9.9 | 5.0 | 6.0 [1.0-11.0] |

- **The walk through the last kill does in the game what it does in the simulator:** 0.60 with it, 0.30 without (94 and 70 last kills; the user on N5 0.57).
- **The simulator's verdict by section 4's rule: FAILS** - the change shows, but 5 of 10 inside where 7 are needed (4 of 10 with the hang cut out). One other player passed through once (in the picture at 40-45 s, gone at 53 s): the map counts as ours, as the user says, so the easier rule is not used.
- **The cause, looked for on this same run: the map held fewer mobs than on N5 - it explains the kill rate; as the whole cause it is NOT PROVEN.** Live mobs in view a look: 3.6 (hunt 2), 4.4 (hunt 1); the simulator 6.3 [5.98-6.64 a run]; N5's own count 2 / 6 / 9 (p10 / 50 / 90).
  - *Not the bot's eyes:* on 12 frames spread over hunt 2 every mob seen by eye is tracked (`mobs_0..2.jpg`).
  - *Hunt 2's hang shows it by itself:* 67 s with nobody killing, the two top floors in view (a third of the map's births, so about 5 of 15 mobs): one mob, the same count throughout.
  - *Tried:* the simulator with a capacity of 9 instead of 15 - the capacity whose mobs in view match hunt 2's (3.74), which is none of the ten measures - 12 runs of 15 minutes: hunt 2 without the hang then has **8 of 10** inside (4 before). Outside: casts a kill, the length of a visit (6.35 s; 6.57-8.74).
  - *Checked on hunt 1, on which it was not chosen* (capacity 10 and 11, whose mobs in view match hunt 1's: 4.31 and 4.52; 8 runs of 10 minutes each, the repair off): kills a minute comes inside (14.3 and 14.4; hunt 1 13.99), but of the ten 5 and 7 are inside, against 6 with the full map. No confirmation. (8 runs give narrower ranges than the forecast's 48, so the counts are not quite like for like.)
  - *Casts a kill is explained by half:* this map's kills were of tougher kinds (one-blow mobs 20 % of hunt 2's kills and 27 % of hunt 1's; the simulator 34 %, N5 37 %): 1.86 blows a kill by the mix against 1.71. The rest is casts that hit nothing.
  - *Not known:* why the map held fewer mobs. The capacity's formula gives 15 for this map and N5's census 13.6. For MV-2's first session: the census on this recording.
- **The live rows, hunt 2 (roam):** no death, 0 `stuck`, no key down at the end, no stop but the user's; kills from all 5 long floors; one link failed 3 times at most (the row: 8). **MISSED: "no stay on a small step over 30 s after its last cast" - 71.6 s**, all of it the lost name tag; without that stretch the longest is 6.1 s. Hunt 1: 7.9 s, one link once.
- **THE LOST NAME TAG, marked for later (the user: outside this session):** hunt 2, 181.35-248.5 s = the recording's 183.5-250.6 s, frames 11006 to about 15035; `lost_tag.jpg`. The bot hung on the ladder at the right end of floor 132 (x about 1068, y -804), its name tag drawn over the rungs: the bot had no place of ours in 2,014 looks running, although the minimap's dot was there in every look sampled. With no place of ours the brain gives no options, `stuck` does not count (we are not seen), and the walk key stayed down. The user freed it with Print Screen. The tracker's (stop rule M7). A second loss, 2.1 s, at 455.3 s at the same end of the floor (x 1037, y -808).
- **The fourteen clips are cut:** `F:\dev\maple-corpus\work\movement-plan\mv1\clips\` (7 of hunt 2 without 180-253 s of the recording, 7 of N5), the key in `KEY_do_not_open.json`. The user labels them in a few days (`clips.py score DIR ANSWERS.txt`).
- **By section 4 a failed exam with the cause not found brings live tests back into MV-3 and MV-4 (44 minutes more): put off by the user to MV-2's first session** ("Where the step stands", below).
- **Platform mode, three stays of 2 minutes (marks: nodes 16 and 58): MET, 3 of 3.** The user started each with mobs on both floors.

  | | `20261224_103211_card_hunt_3` | `20261224_103554_card_hunt_4` | `20261224_172032_card_hunt_2` | the forecast |
  |---|---|---|---|---|
  | `go` to an unmarked place | 0 of 18 | 0 of 22 | 0 of 11 | 0 |
  | Approaches chosen, on an unmarked floor | 0 of 11 | 0 of 49 | 0 of 20 | 0 |
  | Times off the marks, s until home | 0 | 1 (3.5) | 1 (4.7) | 0.42 a stay, 6.0 the longest |
  | Kills a minute | 10.5 | 12.7 | 9.9 | 7.5 |
  | No live mob in view on the marks, share of the time / standing still in it | 42 % / 69 % | 28 % / 72 % | 54 % / 94 % | - |

  No `stuck`, no death, all ended by F8. Both times off the marks were on the small step 34, on the way from 16 to 58. "The marks are dry" printed once in each, after 73-116 s. Standing in the empty time is MV-4's subject (the user on K4 41 %). A hunt of 37 s at 17:19 with no marks is not one of them.
- **Found, for PLAN-card-hunt (nothing changed): the capture card sped up by itself to 62.65 frames a second**, at about 10:18 between two hunts, and the guard refused five hunts, rightly. The same fault as on 2026-12-17 (61.3; PLAN-second-pc.md); later programs read 60.00. The program's own fault: it reads the rate once at its start, never says that it changed, and its refusal does not name the remedy (replug the card's USB cable). Proposed: `card_rate` about once a second in `card/live.py`'s loop, also while the game window is not seen, with a line, the dashboard's phase and a beep; the remedy in `motor_card.py`'s refusal; the limits 59.9-60.1 stay. Scripts: `F:\dev\maple-corpus\work\side\2026-12-24_card_rate\`. All five hunts here ran at 60.0; the recording `20261224_102446_card` did not and must not be used for timing.

**Where the step stands (2026-12-24, evening).** Everything of MV-1 is built, run and read; code and plan are pushed. **Both open points DECIDED (the user, 2026-12-24: "decisions both accepted, simulator not passed until mv-2"):** (1) the missed live row, the 71.6 s on a small step, is accepted as the lost name tag's (the tracker's), not the mover's; (2) the simulator counts as NOT PASSED until MV-2's first session has taken the census of the mobs on hunt 2's recording, corrected the map's fill and read hunts 1 and 2 again; the 44 live minutes are decided then. Until it passes, no later step rests on it. Nothing of MV-1 is left to run; closing it and the status block are the manager's. Next: MV-2's first session, beside it the user's labels of the fourteen clips in a few days (no gate). That session gets from here hunt 2's recording for the body's exam, the census of its mobs, and `...\mv1\rest\thin.py`. Two faults for later, by the user's word outside this session: the name tag lost on the ladder; short stalls after landing on boxes and platforms by mistake.

