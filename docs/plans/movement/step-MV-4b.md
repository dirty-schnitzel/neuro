# PLAN-movement: Step MV-4b

Moved word for word from `PLAN-movement.md` (lines 380-457 of it) on 2026-12-27. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: b45e97d72612f46b31b924102396d1fac9f36dbb6d44b76a01acc67c3158e322

<!-- moved text below, word for word -->
## Step MV-4b: the careful behaviours (OK'd by the user 2026-12-27; BUILT the same day, part 3's offline row half missed and ACCEPTED by the user; the live run made the same day, every gated row MET)
Why: `docs/plans/movement/careful-recording.md`, `swamp-again.md`, and the live hunts (`step-MV-4.md`, its end). The five parts are in its prompt ("Session prompts"): 1 the false "out of stars" stop, 2 the hits the pet's potion hides, 3 the shot's landing judged where the mob will be, 4 the wait under a rope's top, 5 home after a fall. The gate, set by the manager from the numbers in those reports:

| Part | Gate, offline |
|---|---|
| all | the suite green but for the one old test; the brain's p50 at or under 0.6 ms on a quiet PC, or no more than 0.02 ms over the baseline where that is over; the 106 hunts 40 of 40 and at most 3 misses of 66 |
| 1 | hunt 5's stretch does not stop; 20 of 20 punches excused; with the stars out the hunt still stops, within 15 s of the first cast that throws nothing |
| 2 | on `20261227_100117_card_hunt_5` 74 or more of the 78 hits found and 2 false at most; K4 71 or more of 75 (they were read from the same two numbers: the misses are the live rule's) |
| 3 | on the recorded travelling shots of `20261226_005614_card_hunt_1`: of the 49 real landings under 30 px from a surviving mob 60 % or more seen as a touch at the choice (17-23 today), with no more than a fifth more shots flagged. One-floor arena beside step 0's: touches a kill lower on the three characters together, higher on none beyond chance, kills a minute no more than 3 % lower. The open loop: 0.12 or less on K3, K4 and N5 |
| 4 | the built rule played on the climbs of CF and K3 on the mobs' real tracks: contacts 8 or fewer on CF (27 straight on, the user 11) and 6 or fewer on K3 (25), waiting 7.5 % of play at most; no climb goes on into a mob at the cap; in the 106 hunts no `stuck` and no key down in a hang |
| 5 | simulated on the marks with a throw off them: away 20 s or less (median), never past the user's longest, 29.2 s, but for the way's own seconds |
| live, after the offline rows, the user watching | **Beeperz, The Murky Swamp II, roam: 3 minutes read for faults, then 20 minutes** (the hunt agreed on 2026-12-27). Gated: no stop but by potions, a Lie Detector or the user; `stuck` 0; MV-3's live rows; a climb into a body at a rope's top in 15 % or less of the exits with one there. **Reported:** hits an hour and a kill, the hidden ones in, beside CF's 111 and K3's 180 an hour, by situation; EXP; how often it goes down to the ground floor beside the user's (`swamp-again.md`: that change is decided after it) |

**The build, 2026-12-27 (Opus, high): the five parts are BUILT and committed; every offline row is met BUT ONE HALF of part 3's: 29 % more shots flagged where a fifth was allowed. stopped there; ACCEPTED by the user the same day. The live run is to come.** Outputs: `F:\dev\maple-corpus\work\movement-plan\mv4b\`; each tool's docstring says what it measures.

**Step 0, the baseline on fae8aa5a, 4.8 s a touch.** THE NEW ONE-FLOOR REFERENCES: **0.740 / 0.190 / 0.181** touches a kill (JenkinsJob2, the reference, the final state; 20 seeds; every arena row met). The open loop at 4.8 s: 0.067 / 0.047 / 0.052 on K3 / K4 / N5. `shot_habit.py` `fit` and `grade` keep the style's price (3628a722): a refit gives today's file again. One buff test failed on the baseline too (its 330 s run ended inside a chord at the new price): mended.

| Part (its switch) | Needed | Got |
|---|---|---|
| 1 (none), b101c852 | hunt 5 does not stop; 20 of 20 punches; stars out: 15 s | **MET:** it does not stop; 20 of 20; with the stars out 2.4 s (median), 14.4 at most from 63 moments of the five hunts (the old rule 2.4 and 14.4), 6.0 at most in 48 closed-loop runs |
| 2 (no pet: as before), 35434d65 | 74 of 78 and 2 false; K4 71 of 75 | **MET:** 77 of 78, 0 false (the falls alone: 20); K4 75 of 75; A1 38 of 38 |
| 3 (`touch_ahead_s` 0), f9ed50f4 | 60 % of the landings seen, a fifth more flags | **HALF MISSED:** the built rule in open loop on that hunt's looks: 28 of 46 = **61 %** (before 17), flags 35 -> 45 = **+29 %** |
| 3, one-floor arena | lower together, higher on none beyond chance, kills -3 % at most | **MET, but weak:** touches a kill -1.1 / -3.1 / -3.4 %, each within chance; kills a minute -2.4 / -0.1 / +2.5 % |
| 3, open loop | 0.12 | **MET:** 0.069 / 0.054 / 0.033 |
| 4 (`rope_wait_px` 0), 594d0b8a | contacts 8 on CF, 6 on K3; waiting 7.5 % | **MET:** 4.6 and 2.8 (mean of 40 draws; straight on 27 and 25), hanging 4.8 and 3.3 % of play. With the other recording's stops alone 4.5 and 2.5. Beside it the leaps off, 24 and 23 a recording (the user 11 on CF), another 4.9 and 3.5 % |
| 5 (`leash_own` off), be1b38c7 | 20 s (median), 29.2 at most but for the way | **MET:** 94 throws over the right end, 17.2 s (before 29.1); no leash over 25.2 s; the longest stay 47.7 s: the leash ended it at 15 s, then two moves of the way home failed |
| all: 106 hunts | 40 of 40; 3 misses of 66 | **MET:** 40 of 40, 66 of 66; `stuck` 0, no key down at the end (run on 8d1d77fc; a3748402 after it clears a wait at the leap and after a pause, and gave four simulated hunts to the kill and the touch the same) |
| all: the brain's p50 | 0.6 ms, or +0.02 | **MET** on the very same looks: Ant Tunnel IV roaming 0.632 (0.638 before), its marks 0.539 (0.542) |
| all: the suite | green but for the one | **MET:** 131 files; six timing tests failed under the load of four processes and pass alone, the old `test_window.py` one among them; the card tests again on 4b761afd (the manager's rate guard), three more of those alone. `bot speed` not moved: 20.7 ms, the old code 20.6 in turns (the PC busy: `neuro play` open, another session's exam) |

- **Part 3's miss, for the decision.** No horizon meets both halves with the written 30 px: 0.45 s 25 seen / 42 flagged, 0.6 s 27 / 42, 0.75 s 27 / 43, 0.9 s 28 / 45 (needed 28 / 42 at most). With 20 px at the landing: 22-26 seen, 36-41 flagged. Built is 0.9 s: chosen on four recordings together (landings seen 60 / 72 / 87 / 86 at 0 / 0.6 / 0.9 / 1.2 s, flags 152 / 135 / 148 / 152), not on this hunt. The rest of the 49 is not about the walk: a mob the brain took for dead by this star (5), our own landing elsewhere (3), both together (8). The false flags did not grow: 18 before, 17 now. **ACCEPTED by the user as built (2026-12-27: "Accepted").**
- **Part 1 is stricter than its sentence in one point:** a cast at whose first look 0.15 s after the key we fly in our own jump was thrown from the air and counts as evidence, whoever we land beside. Without it, with the stars out, every jump-shot over the gathering mobs was excused and the stop came after up to 37 s.
- **Part 2: who reads HitWatch.** The log and the dashboard. Rest has its own reader (the HP; the count of the potions in the character's file) and did not see the Meat on `insert`, which is not in the file: the hunt now tells it (`Rest.struck`). What a potion gives = the registry's or the largest rise so far, so the first hidden hits of a hunt can be said late, or with too small a damage.
- **Part 5:** the user's last shot after a fall came 8.9 / 10.0 / 10.6 / 15.3 / 19.2 / 25.2 s after it (K4's falls and A1's), with 2.7 s of the way home left; the bot still has its whole 8 s way ahead then, so the way beyond those 2.7 s counts into the leash (without that: 20.4 s).
- **For PLAN-simulator:** `tests/arena.py` and `arena_floors.py` now hand over each mob's speed (`vx`, as the tracker measures it) in what the tracker reports. No rule of their world changed.
- **The waits in simulated hunts** (`mv4b_hang.py`): the Swamp and Ant Tunnel IV, 20 minutes: 43 waits, 1.3 and 0.9 s at the median, 5.5 at most, 19 ended by a leap off; no key down in a hang but the jump key of the catch coming up; touches 140, without the waits 167, too few hunts to call it a gain.

**The live run (for the user; nothing runs without them).** The game on the second PC: Beeperz on The Murky Swamp II, V-sync off, the chat box minimized, the minimap open; hands off the Claude window. From `C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build`:
1. `C:\Users\Yoav\dev\neuro\.venv\Scripts\python.exe -m neuro play --character Beeperz`, nothing marked (roam). 3 minutes, then stop the hunt and leave the program. The session reads it for faults.
2. With no fault: the same again, 20 minutes, recorded.
To look at while it runs: the stop under a rope's top with a body over it, the leap off when it stays; whether it stands or hesitates more before a jump-shot. A fault goes to one part by its switch (`neuro/config.py`, `Utility`: `touch_ahead_s`, `rope_wait_px`, `leash_own`). The log says each wait (`waited 1.7 s under the top of rope -4: it is free`) and each hidden hit.

**Three short hunts of the user's at 12:26-12:28 on the Swamp ran on this code while this session's suite loaded the PC (44-50 % late looks in the 2nd and the 3rd, 0.4 % in the 1st; the rate guard ended the 3rd). They are no reading of MV-4b.** No session computes while a hunt runs.

**THE LIVE RUN, 2026-12-27: every gated row MET. The user: "Behavior was almost perfect".** 4.1 minutes (`20261227_141204_card_hunt_1`, no fault), then 20.7 (`20261227_144410_card_hunt_7`, recording `20261227_144405_card`; it began 8 minutes after the simulator's forecast was committed). Code 4697f881.

| Row | Needed | The 20 minutes |
|---|---|---|
| stops; `stuck` | potions, a Lie Detector, the user; 0 | F8; 0 |
| moves that end where foretold; ropes caught | 90 %; 80 % | 205 of 211 = 97 %; 77 of 77 |
| already walking at the last kill; still there 1 s after; pauses a minute | 20 % or more; 25 % at most; 5.2 | 61 % (165 cases); 14.5 %; 2.6 |
| exits at a rope's top into a body | 15 % of the exits with one there | 3 of 59 exits; of the 21 where one stood there (3, and 18 waits that ended free) 14 % |
| EXP an hour (reported) | - | 44,500 |
| hits (reported) | CF 111, K3 180 an hour; 0.103 and 0.150 a kill | **69 = 200 an hour, 0.22 a kill: NOT fewer than the user's** (12 of them hidden); 59 in the air, 4 at a rope's top |
| the ground floor (reported) | the user 30-32 % of play | **about a quarter of the time** (our feet at the ground's height on 20 % of the looks, 26 % with the jumps over it; 65 of 264 `go`s went to node 60). The 0 % first written here was an error, corrected by the manager |

- One link failed three times where the forecast said it works: the drop 83>50 (336.0, 370.8, 626.8 s; at 626.8 the tracker had us on 47, x 310). Not looked into.
- The log understates a hit larger than the pet's potion (HP falls by the difference): the count is right, the damage is not.
- **After the hunt, on the user's word ("I would wait just a little bit more for the croc to move"; 18 of its 36 waits ended in a leap off): the longest wait x 1.5** (`rope_cap`, c3114ff5). On the recorded climbs 24 -> 18 and 23 -> 17 leaps, contacts 4.9 and 2.8 (8 and 6 allowed), hanging 5.4 and 4.0 % of play. Only the mover's tests and the simulations ran on it, no hunt.

**Before and after MV-4b in the new simulator (the user's ask; `neuro sim run`, a throwaway merge with `sim-build`, Beeperz on the Swamp, pairs of 10 minutes; M1: structure, no result).** 95 % intervals; tables: `tools/brain/mv4b_pairs.py`, runs `work\sim\mv4b_swamp_sim*`:

| | pairs | EXP an hour | hits a minute | touches a kill |
|---|---|---|---|---|
| after against before | 40 | **-10.7 %** [-12.6, -8.8] | **-26 %** [-31, -21] | -16 % |
| today's with the rope wait off | 25 | +12.1 % | +35 % | +19 % |
| today's with the landing forecast off | 26 | +1.1 % (chance) | +3 % (chance) | +1 % (chance) |
| the longest wait x 1.5, against today's | 40 | +2.0 % [+0.2, +3.8] | +0.4 % (chance) | -3 % (chance) |
| **as it now stands (x 1.5) against before MV-4b** | 40 | **-8.9 %** [-11.2, -6.7] | **-26 %** [-33, -19] | -19 % |

Nearly all of it is the wait under a rope's top: time on ropes 9.4 -> 15.8 %. The user's own careful play paid the same kind of price: EXP -10 %, hits -38 % against K3.

**DECIDED (the user, 2026-12-27): "keep the rope wait, I will continue the Line 1 simulation with manager".** Open, before MV-5: the same comparison on Line 1 <Area 1>, where MV-5's EXP gate is (`mv4b_pairs.py`'s docstring has the recipe, about 15 minutes for two sides). Not run on c3114ff5: the whole suite, the 106 hunts, a live hunt.
**Line 1 <Area 1>, the same comparison (the manager, 2026-12-27; 40 pairs, `work\sim\mv4b_line1_A / C / D`): MV-4b does not cost EXP there beyond chance: -1.3 % [-3.5, +0.8]; hits a minute +3 % (chance).** The rope wait alone (on against off): EXP -2.0 % [-3.8, -0.1], hits -3 % (chance), time on ropes 7.0 -> 7.6 %. So MV-5's EXP gate (0.8 of the user's rate) is not at risk from it; no gain in hits on Line 1 either.

**The gate again on the code as it stands (the manager, 2026-12-27, c3114ff5 and docs after it): MET.** The 106 hunts 40 of 40 and 66 of 66 (`sim\mv4b_head_gate.jsonl`); the suite, 131 files: green, but that the brain's cost line failed beside other work and passes alone twice, and `test_v3_gate.py` fails only behind some older test of its group (`track_events`, `travel`, `camera_back`, `clips` or `identify`; alone it passes); the old `test_window.py` one passed. `bot speed` 15.2 ms (15.3 this morning).
**Every hit of the live hunt, one by one: `docs/plans/movement/swamp-live-hits.md`.** 73 hits; the bot lands beside a mob that lives twice as often as the user's careful play and stays there. **PROPOSED, not OK'd: MV-4c,** one change at a time in the new simulator, kept or dropped: (1) the forecast's target walked on only until our star arrives, with a higher touch price; (2) no Claw Booster beside a mob; (3) backing off from a mob in front, then the shot. **PLAN-simulator's answer (2026-12-27; `docs/plans/simulator/step-7-swamp-hits.md` on `sim-build`):** on the Swamp 3.54 hits a minute live, 4.31 simulated (+22 %; five hunts together 190 against 235, z -2.3; Line 1 agrees). It is the number of contacts, not the share that hurts: about 16 % fewer mobs stand within 60 px of the live bot, WHY is not found; once beside a survivor both are touched equally often. **So usable to RANK changes that avoid landing beside a mob that lives; not its absolute number, nor what a change saves on ways down and ropes.** Two faults of the engine are mended first (the side a hit throws us to; the one-way joints 83 > 47 and 100 > 96): MV-4c waits for that manager's word.

