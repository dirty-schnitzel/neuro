# PLAN-movement: Step MV-4c

Moved word for word from `PLAN-movement.md` (lines 397-462 of it) on 2026-12-28. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 2ea6ec87bc53edd119aec22faecf00fac2d1931ae681ff696c085b26292afb79

<!-- moved text below, word for word -->
## Step MV-4c: how a rope wait ends (the user, 2026-12-27; their words: "Decisions in force"; BUILT the same day; every gated row MET, offline and live; CLOSED by the user 2026-12-28)
Counted in the hunts' logs and the careful recording (the manager, the same day):
- *The bot, `20261227_144410_card_hunt_7` (the longest wait not yet x 1.5):* 36 waits, 18 ended in a leap off; 5 of the 18 had a cast within 3 s. Four times it came back up the same rope to wait again, up to three leaps in a row: rope -4 at 573-585 s (the way to 37 foretold 2.2 s, left after 16.3), rope -4 at 786-798 s (0.7 s, 14.3), rope -5 at 141-151 s and 1068-1075 s. *`20261227_171931_card_hunt_4` (x 1.5; the whole hunt, 49.5 minutes of play):* 103 waits, 45 leaps, at most 3 with a cast within 3 s; 17 of the 45 came straight after another leap off the same rope with no cast between, up to four in a row (rope -4 at 2116-2137 s, rope -2 at 2192-2204 s). So the longer wait did not cure it.
- *Why it repeats:* `Mover._leap_off` asks only for the cheapest floor with nobody where it lands, not whether there is anything to shoot; off the rope `ways.hang` is thrown away, so the next climb draws a new longest wait.
- *The user, careful (CF):* 11 leaps off, every one with 1 to 3 casts in the next 3 s. Of the 26 waits that ended at the top 8 were touched and 6 hit; of the six that had waited 3.5 s or more, 3 were hit. They go on up.

| What | Gate |
|---|---|
| tests | each line of the rule in its prompt, each seen failing first; the suite; the 106 hunts 40 of 40 and at most 3 misses of 66; the brain's p50 at or under 0.6 ms on a quiet PC, or no more than 0.02 ms over today's code where that is over |
| the recorded climbs (`tools/brain/mv4b_rope.py`, CF and K3) | no leap without a mob in view to shoot from its landing; no second leap in a row off one rope with no cast between. Reported: contacts, leaps, hanging, beside today's 4.9 / 2.8, 18 / 17, 5.4 / 4.0 % |
| live, the user watching | Beeperz, The Murky Swamp II, roam, `--no-rest`: 3 minutes read for faults, then 20. Gated: no two leaps in a row off one rope with no cast between; MV-4b's live rows, but the exits into a body gone through on purpose at the longest wait are counted apart and reported beside the user's 6 of 27, the others stay at 15 %. Reported: hits a kill and those at a rope's top, EXP, time on ropes |

The change is the user's decision and not on trial: it stays on. Its price in the simulator is measured in MV-4d with the base (its switch on against off; the simulator's ropes are weak: a report).

**BUILT 2026-12-27 (09db9ff1); every offline row MET.** Switch: config `Utility` `rope_through` (off = MV-4b's rule). The rule: mover.py, HOW THE LONGEST WAIT ENDS; the value: where.py, A LEAP OFF A ROPE.

| Offline row | Result |
|---|---|
| tests | **MET.** 21 new (`tests/test_utility_rope_end.py`). They were written before the code but not run on the old code; instead each of 18 pieces of the rule was then broken in turn and a test failed every time. The live chain on rope -4 (2089-2142 s) is one of them: MV-4b's rule leaps again, the new one never |
| the suite | **MET.** One failure with four parts at once (`test_dash_play.py`, a program killed after 2 s), which passes alone 3 of 3. `bot speed` 16.0 ms alone, other sessions computing (15.2-15.3 on 2026-12-27; nothing in perception was changed) |
| the 106 hunts | **MET.** 40 of 40, 66 of 66 (`sim\mv4c_gate.jsonl`) |
| the brain's p50, turn about with 71332778 | **MET.** Line 1 0.527 ms (before 0.532), Ant Tunnel IV 0.655 (0.654) |
| the recorded climbs | **MET.** Every leap had a mob in view that its landing's ground can shoot; no second leap in a row in 40 draws |

The recorded climbs, the style's stops and waits (`mv4b_rope.py play CF`, `play K3`; `mv4b\rope_4c_CF.txt`, `_K3.txt`; MV-4b's rule gives its old numbers again there):

| | contacts | of them gone through on purpose | leaps | hanging, % of play |
|---|---|---|---|---|
| CF, MV-4b's rule | 4.9 | - | 17.7 | 5.4 |
| CF, MV-4c's | 14.8 | 10.6 (12.4 went through) | 0.3 | 4.0 |
| K3, MV-4b's rule | 2.8 | - | 16.9 | 4.0 |
| K3, MV-4c's | 15.3 | 12.9 (14.6 went through) | 0.1 | 3.3 |

- **To expect live: hardly a leap, and more hits at rope tops.** The new rule asked at the 45 leaps of `20261227_171931_card_hunt_4`: 41 had nothing to shoot below, 1 is outweighed (all 42 go through), 3 leap for EXP (877, 875 and 1462 s, 58 EXP each).
- Simulated hunts on the Swamp, 6 of 10 minutes a side, our HP set to 1,254 (`tools/brain/mv4c_ends.py`; structure only, M1): repeats 13 -> 0, leaps 47 -> 7, a cast after 16 of the 47 and after 7 of the 7, gone through 31; touches 388 -> 459, hits 86 -> 117, EXP +2.6 % (chance not judged: MV-4d measures the price).
- **Decided in the build, for the manager to know:** (1) "the mobs that can be shot from the ground" are valued a place at a time, as where.py does: the best place of that ground, not the sum of all. (2) After a leap for EXP with no cast the next one off that rope is refused until a cast, whatever is below: the gate asks for it. (3) After such a leap the bot's way goes to the place it leaped for, not back up. (4) A way to a rest never leaps for EXP: it goes through, by the same HP bound.
- **The HP bound:** the worst touch = the kind's `PADamage` x 1.4 (`touch_most`; docs/game_rules.md B1; our defence is no fact and is left out). For a Ligator 246, so the wait goes on under 48 % of Beeperz's 1,254 HP: 5.1 % of that hunt's looks. The largest hit seen there is 206. The pet drinks at 40 %, so between 40 and 48 % a wait can be long: the longest simulated 12.7 s.

**The live run (for the user).** The second PC: Beeperz on The Murky Swamp II, V-sync off, chat minimized, the minimap open, nothing marked (roam); hands off the Claude window. From this worktree:
1. `C:\Users\Yoav\dev\neuro\.venv\Scripts\python.exe -m neuro play --character Beeperz --no-rest`: 3 minutes, then stop the hunt and leave the program. Read for faults.
2. With no fault, the same again, 20 minutes, recorded.
To look at: at the end of a long wait it goes up into the body in one go, no stop, no turning back. **To read it (the run-analyst):** `tools/brain/mv4c_ends.py log HUNT\log.txt` gives the waits, the endings and `repeats` (the gate: 0; the hunt before: 17 of 45); the log says "goes through" and "leaped off for N EXP"; MV-4b's rows as in its report, the exits after "goes through" counted apart. A fault: `rope_through` off.

**The 3 minutes, 2026-12-27 23:47 (`20261227_234753_card_hunt_2`, 164 s, no frames; read by the run-analyst, `analyst\` in its folder): no fault of the change.** 3 waits, 2 free, 1 gone through, no leap. Gone through (76.18 s, rope -5): one climb with up held, out 0.9 s later, touched 25-45 px under the top, 87 HP of 775, no stop and no turn. Moves 25 of 25 where foretold, ropes 12 of 12; 10 hits (3.7 a minute; 3.4 and 3.9 in the two hunts before), 7 of them landings of our own jumps; `stuck` 0. Late looks 1.87 % (0.37 and 0.96), nearly all in three bursts in which perception slowed too: load on the PC. The brain's p50 0.912 ms (0.852, 0.863); its p90 2.04 (1.48, 1.60), too short a run to judge.
Found, not of this step, nothing built: (1) our tag read falsely at the play area's bottom edge (y 697) for 2.6 s at 113.4 s, the bot still for 4.5 s; 93 of 4,789 looks against 10 of 12,000 and 4 of 9,000 sampled before (the tracker's); (2) after the free exit at 26.96 s the way went on into the mob it had waited for, a hit 0.4 s later; after going through, the first step was through the same mob (MV-4d's); (3) twice a rope climbed and left again for another place with no cast (66.3 and 120.3 s); (4) three ground shots at mob 77 with no reaction, 146-148 s, cause not found.

**CLOSED (the user, 2026-12-28: "accepted, close", asked whether they accept the higher hits for now).** For the manager: the status block, "Decisions in force", and the missed hits (below, Found 2) before MV-4d, which is judged on hits.

**THE LIVE RUN, 2026-12-27 23:52: every gated row MET.** `20261227_235214_card_hunt_3`, 23.2 minutes of the bot's play, recording `20261227_235209_card#0`, code 09db9ff1; ended by the user's F8. The game's chat was open until the user took control and closed it (225.5-228.2 s: the pause is left out of every row); "after" = the 19.4 minutes from there. Read by the run-analyst (`analyst\` in the hunt's folder), the hits on the frames.

| Row | Needed | Whole | After |
|---|---|---|---|
| two leaps in a row off one rope, no cast between | 0 | 0 (1 leap at the end of a wait, 8 off ropes in all) | 0 (7) |
| stops; `stuck` | potions, a Lie Detector, the user; 0 | F8; 0 | F8; 0 |
| moves that end where foretold; ropes caught | 90 %; 80 % | 99.5 % of 207; 70 of 70 | 99.4 % of 178; 58 of 58 |
| already walking at the last kill; still there 1 s after; pauses a minute | 20 % or more; 25 % at most; 5.2 | 66 %; 8.1 % (173 cases); 2.2 | 69 %; 7.3 % (150); 1.9 |
| exits at a rope's top into a body, those gone through on purpose apart | 15 % at most | 1 of 18 = 5.6 % | 0 of 12 |
| gone through on purpose (reported) | - | 14: 12 touched, 8 hit (175-207 HP) | 13: 11, 7 |
| hits (reported; the hunt of 14:44 200-206 an hour, 0.22-0.23 a kill) | - | **112 = 290 an hour, 0.30 a kill** | 85 = 263, 0.27 |
| EXP an hour (reported; 44,500) | - | 47,200 | 48,000 |
| time on ropes (reported; 14.7 % by the same reader) | - | 11.8 % | 11.5 % |

- **How the 32 waits ended:** 17 free, 14 through, 1 leap for 78 EXP with its cast 1.1 s later. Each of the 14 was one movement, 0.58-1.05 s from the line to standing, a cast within 3 s after it. Longest hang 5.4 s; no wait was held on by the HP bound (HP never under 654). With a body at the exit the bot was touched on 13 of 27 climbs, the user on 6 of 27.
- **The hits rose, for MV-4d's "before":** by the logs alone 109 in 1,389 s against 71 in 1,238 s, x 1.37 an hour (z 2.1). 14 of the 112 belong to going through (8 there, 6 in the 3 s after); without them the rise is x 1.26, within chance (z 1.5). 98 of the 112 came in the air. Why the rest rose is not known: one hunt each.
- **Found, nothing built:** (1) the false name tag at the bottom edge (y 697) is THE OPEN CHAT BOX: 46 of 6,750 looks before it was closed, 1 of 34,919 after; that explains the 3-minute run's too. (2) The log missed 3 hits (809.8, 1106.1, 1210.1 s), each within 1.5 s of a Claw Booster cast: `runtime/hits.py` probably takes the fall for the buff's cost; not traced. (3) A round trip with no wait in it: twice (560.4, 998.9 s) it climbed rope -4, changed its mind, leapt to 100 and was on the rope again 3-3.5 s after the first grab: Combat's choice of a place, not the end of a wait.

