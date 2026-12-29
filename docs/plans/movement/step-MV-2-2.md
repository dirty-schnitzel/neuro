# PLAN-movement: Step MV-2, session 2

Moved word for word from `PLAN-movement.md` (lines 347-402 of it) on 2026-12-24. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 350b809db5a3ab71b6a62029f440468f461afd81bd5ab0b1b3d9c6013ffccc4c

<!-- moved text below, word for word -->
## Step MV-2, session 2 (2026-12-24): BUILT. Every row of the gate MET but one: Line 1's description of the take-off does not cover Ant Tunnel IV - STOPPED for the planner, as the row says
Built: `neuro/nav/links.py` (tests `tests/test_links.py`), `tools/nav/replay_links.py` (tests `tests/test_replay_links.py`), `styles/user.move.json` (the hand's seconds), two fields in config `Body` in a block of their own, one measured rule in `docs/game_rules.md` A6. `body.py` is unchanged but for those two names in its list. Nothing in `neuro/` calls `links.py` yet (MV-3 does). Outputs: `F:\dev\maple-corpus\work\movement-plan\mv2s2\` (`pool.txt` the tables, `one_description.txt`, `ways.txt`, a JSON a capture with every missing and wrong case).

**THE QUESTION FOR THE PLANNER: how is the take-off described?** The row can be read two ways, and they give two answers:
- **The description MV-3 will fit - on REF and K1, that is on Line 1 (M8) - does not cover Ant Tunnel IV:** 0.22 of the window off for ropes, 0.28 for jumps up, 0.20 for leaps (K4, M1 and M2 alike: not one evening's). The Swamp and Henesys Hunting Ground II are within 0.15. Read so, the row is missed; this session stopped on this reading.
- **Some one description of all four maps exists:** the middle between the maps' extremes is at most 0.14 off any of them (ropes 0.11). But it is fitted on K4 and N5, on which MV-3 grades the take-off's spread, which M8 forbids.

| p10 / p50 / p90, 0 = the window's end reached first, 1 = the far one (n) | Line 1 | Ant Tunnel IV | Murky Swamp II | HHG2 | Line 1's off by at most |
|---|---|---|---|---|---|
| a rope jumped at | 0.36 / 0.62 / 0.86 (567) | 0.13 / 0.48 / 0.79 (172) | 0.35 / 0.60 / 0.83 (77) | 0.28 / 0.49 / 0.87 (14) | **0.22** Ant, 0.03, 0.14 |
| ... the same in px before the window's far end | 12 / 32 / 53 | 17 / 37 / 60 | 13 / 33 / 54 | 10 / 37 / 53 | 0.10 of the window, 0.02, 0.07 |
| a jump up | 0.11 / 0.34 / 0.79 (317) | 0.39 / 0.51 / 0.81 (20) | - | 0.12 / 0.39 / 0.69 (43) | **0.28** Ant, 0.10 |
| a jump off or across | 0.19 / 0.62 / 0.89 (122) | 0.26 / 0.55 / 0.77 (19) | 0.34 / 0.75 / 0.89 (26) | 3 cases | 0.12, 0.15 |
| a drop | 0.11 / 0.52 / 0.87 (387) | 0.16 / 0.49 / 0.79 (96) | 0.18 / 0.56 / 0.84 (19) | 0.15 / 0.50 / 0.78 (16) | 0.08, 0.07, 0.09 |
| a leap | 0.12 / 0.51 / 0.92 (160) | 0.06 / 0.42 / 0.72 (45) | 9 cases | 2 cases | **0.20** Ant |

What the units did settle: the Swamp's and Line 1's ropes, 78 and 58 px in the evidence, are one description in the window (0.60 and 0.62). What the numbers suggest, not built: **a rope is described by the px before the window's far end** (its last good point: the user jumps as late as a rope allows, and Ant Tunnel IV's window is shorter at its near side, 71 px against 84); jumps up are not (their windows are 46 to 216 px wide). The jump up on Ant Tunnel IV rests on 20 cases, the leap on 45. The spread of a percentile there is 0.03 (ropes, bootstrap).

**The gate** (the amendment, section 8), pooled over REF's second half, K1, N5, K2, H2 (MV-1's run without 180-253 s), K3, K4, JJ2, each with its own recorded facts; by capture in that order:

| Row | Needed | Pooled | By capture |
|---|---|---|---|
| The user's moves that have a link | 96 % | **97.6 %** (3,067 of 3,144) MET | 98.8 / 98.4 / 96.8 / 96.4 / 98.0 / 98.0 / 98.2 / 87.5 |
| The take-off inside its window | 95 % | **96.7 %** (2,022 of 2,091; 95.7 with no slack) MET | 98.3 / 97.8 / 96.6 / 95.4 / 98.1 / 96.0 / 97.8 / 80.9 |
| The ground of drops | 97 % | **99.1 %** (440) MET | 99.1 / 99.1 / 100 / 98.6 / 100 / 100 / 100 / 4 of 5 |
| ... of falls | 95 % | **98.4 %** (245) MET | 98.9 / 100 / 100 / 98.1 / 7 of 8 / 8 of 8 / 0 of 1 / 100 |
| ... of running jumps | 93 % | **95.5 %** (581) MET | 97.9 / 97.3 / 100 / 91.5 / 96.2 / 100 / 94.7 / 82.6 |
| Price, jumps, drops, falls: median error | 0.03 s | **0.010 s** (1,260; p90 0.028) MET | 0.010 / 0.009 / 0.012 / 0.012 / 0.013 / 0.011 / 0.008 / 0.016 |
| Price, ropes, the three new kinds among them | 0.10 s | **0.021 s** (793; p90 0.257) MET | 0.016 / 0.019 / 0.024 / 0.021 / 0.028 / 0.046 / 0.050 / 0.021 |
| Real rope misses called "miss" or "unsure" | 27 of 31 | **28 of 31** MET | K1 5 of 6, K2 11 of 12, K3 1 of 1, K4 9 of 10, N5 2 of 2 |
| Real catches called so | 8 % at most | **4.3 %** (31 of 723) MET | session 1's captures |
| Floors, ropes told 2 frames after the take-off | 96 % each | **98.5 / 97.9 %** MET | session 1; `body.py` not changed |
| False flags, dead keys, throws, the delay, holes | the step's row | MET | session 1's report, not run again |
| A way between all grounds with spawn points | all | **none missing** MET | five maps, Neuralz, JJ2, Beeperz with and without Haste, the final state |
| A rebuild | 5 s | **1.7 s at most** MET | Line 1 1.7, Ant Tunnel IV 1.4, Transfer Area 1.2, HHG2 0.7, the Swamp 0.4 |
| The tick's p99 while it runs | does not move | **39.5 -> 39.9 and 39.9 -> 40.5 ms** in two runs, as much as between the runs: MET | 836 ticks a side in turn, one rebuild after another without a pause; the median 16.4 -> 17.6 ms |
| One description of the take-off | within 0.15 | **0.22 on Ant Tunnel IV: MISSED** | above |

**How it was counted.** The moves are the first wave's steps with mv_f2_graph's corrections; "has a link" is its rule (kind and side, within 8 px of the window). "Inside" allows what a recording cannot tell, one pixel and one frame's walk (3.5 px), fixed before the numbers were seen. A step between two nodes of ONE ground is no move and is left out (70 on K3, 9 on JJ2); so is a throw by a mob (7). **JJ2 is low because of a rule of this plan:** half of Perion Street Corner's ropes (16 of 28) have no floor at their top, the user hangs on them in passing, and no link goes there (8 of its 13 missing moves; one more on N5's rope -8). Most of the others are two moves merged by a hole in the track. K2's jumps are the weakest (91.5 %): its two crossing ramps.

**The missed ropes' lists of K1 and K2 cleaned** (read off `G2\sheet_missed_K1.png`, `_K2.png`; `replay_body.NOT_REAL`): K1 476.46 and 1028.15 and K2 1630.61 were caught and left by a leap at once, K2 1130.00 was a mob's hit. What is left is "G again"'s 6 and 12. Two of those are arguable (K1 526.85, K2 957.86); both stay in and both count against the model (without them 28 of 29).

**The price, by kind** (median / p90 of the error, signed median): a jump 0.011 / 0.028, a drop 0.009 / 0.022, a fall 0.013 / 0.057, a rope up 0.017 / 0.095 (580); **taken standing 0.056 (5 cases), left by a jump 0.040 / 0.401, -0.006 (131), taken downwards 0.193 / 0.347, +0.092 (77): alone this last kind would miss 0.10 s.** On the way down the user first lets go of `down` (a leap is refused with it held) and takes 0.09 to 0.63 s for it: the constant 0.29 s is REF's median of 12. By the distance a rope is jumped at from: under 70 px 0.014, signed -0.002; 70-85 px 0.025, -0.004 (was -0.16 s); beyond 0.050, 0.000 (was -0.35 s). The slowest tenth: ropes 0.127 / 1.219 (the user stops climbing), the others 0.010 / 0.027.

**What is not as V9 has it, and why:**
- **The key's delay is no part of a link's price.** V9's constants hold it (a jump 0.121 s). The walk and the climb go on while the next key is under way, so a way of five links would count it five times (a rope left by a jump came out 0.09 s too dear). The constants are now without it, REF's first half: a jump 0.023, a drop 0.058, a fall 0.049, a rope caught 0.020, a leap 0.052, taken standing -0.019 (2 cases), down with its letting go 0.288; whoever uses `Table.secs` adds the run's own delay once.
- **A rebuild runs in a child process, a worker thread only waits for it.** The same build in a thread moved the tick's p99 from 39.2 to 62.0 ms (Python's lock).
- **No drop within 22 px of a rope that begins at our floor:** `down` takes the rope there. The user's play confirms it: within 18 px the rope 85 times of 86, beyond it a drop 17 of 18 (now in `docs/game_rules.md` A6).
- **A landing that slides off the floor's end** (0.44 of the speed is left: 2.7 px) is in the window but not in `sure`, the part a take-off may be planned in; so is a rope 15-25 px behind the flight (V8's "unsure").

**For MV-3:** `Net.find / fly / price`, `Table.secs(node, x)` (25-75 us) and `Table.way`, `Nets.follow(motion)` each tick; a link has its window at the full walk, `stand` its twin from a stand, `sure` the part to draw in. The table takes off 5 px inside `sure` at least; it knows no description of the take-off yet. A higher jump is slower up stairs (each hop 0.15 s longer in the air): on Henesys Hunting Ground II the final state needs 10.5 s for a way of fifteen hops that Neuralz does in 8.7.

**Tests:** 58 new ones, all green; each named fault of V9 has its own, seen first in the old net on the same made-up map (Ant Tunnel IV's four deep drops too). The flight is held against `body.Body` on 500 random take-offs a map, five maps, with and without Haste. The whole suite, run in parts beside the Rest session's simulator: 11 of the real-time tests failed under that load; alone 9 pass, and the two of `test_window.py` (`..._moved_window_...`, `..._wrong_size_...`) pass and fail by turns, on the commit before this one as well. `bot speed`: a tick 15.5 ms (session 1: 15.2), not moved - nothing the live bot runs was changed.

**Where the step stands.** Built, tested, committed and pushed. Open: the planner's word on the take-off's units (above); nothing of this session is left to run. The status block is the manager's.

