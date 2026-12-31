# PLAN-simulator, 7e (the second round: the turn, the hand, the lags, the pet, the covered mobs): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


**7e IS DONE. FREEZE 3f59cf4a** (`sim-build`, pushed, clean). Everything was measured on a686158e; after it only the speed table in `docs/sim_env.md` changed. Parts 1 to 8 are built, 9 is read, every gate row holds. The Swamp's wasted throws agree in total, not in their two parts.

**THE PARTS** (each test seen failing before the change or by a planted fault, except that 9e900a14 (6) is data only)
1. **Turn** (ef086a42). Keys alone for 0 / 10 / 20 / 30 ms turn 0 / 10 / 20 / 30 of 30 throws. The bot is told the last walk key, as the live tracker does. A5 names what is not seen. In env.py, `attack` in the same step as a new walk key goes the old way.
2. **Hand** (4c8702a9). Look to first key, median: 0.204 / 0.210 / 0.205 s (Swamp / Line 1 / HHG2); live 0.214 / 0.212 / 0.205.
3. **Lags and MP fall** (0cac3bd0). Lags 0.037-0.040 and 0.138-0.143 s; live 0.038-0.042 and 0.128-0.144.
   - The MP goes 0 to 0.22 s after the take, evenly. Fitted on M1, M2, M3, JJ2 (1,123 casts); checked on REF, N5, K1-K4 (5,807).
4. **Wander and whole px** (5fc85ead): built. Limits written before: 6 px/s on the walk speeds, 1.2 ms on the sd of jump key to first air look.

   | | Live | With | Without |
   |---|---|---|---|
   | Line 1, walk 1-99 %, px/s | 130-178 | 134-177 | 136-165 |
   | Line 1, sd ms | 14.5 | 14.4 | 13.0 |
   | HHG2, walk | 125-167 | 130-164 | 132-150 |
   | HHG2, sd | 14.4 | 14.0 | 13.2 |

5. **Pet** (71fb1b6b). One potion after every touch, hit OR MISS, that leaves him under the share: 188 of 188 under 60 %, 0 of 88 over it (52-minute hunt).
   - The share was 70 % in the earlier Beeperz hunts (Line 1, AT4, the 20-minute Swamp hunt).
   - MP comes 0.30-0.63 s after a cast that leaves him under 50 %.
   - The profile's hp = 40 / mp = 10 are unchanged; `seen` is a new field beside them. Live code reads the 40 / 10 as facts, and whether there is a pet at all.
6. **Potions** (9e900a14). Neuralz's profile now has Red Potion and Lemon, true since 2026-12-26 00:56. `hunts.json` has each hunt's own from its hotkeys, also the pet's share and Beeperz's keys. **No hunt is blind any more.**
7. **Lateness stop** (aa63e463). The run ends, says why, and is counted apart.
   - **It exposed an engine fault, mended outside your list (048a8d62).** A throw's key 5-15 ms behind a jump's held him on the floor in 44 of 336 jumps; live 0 of 576. The first wander runs stopped so in 4 of 12.
   - Since then no lateness stop in any exam run.
8. **Covers and UNREAD 0.007** (0b22350f), as you wrote. The covers do not enter the exam's parts 1-4.
   - Mobs in view: K1 0.874, REF 0.873, N5 1.076 as before; K3 0.996, CF 0.936.
9. **The 52-minute hunt with its own bot** explains most of it, not all (14 runs).
   - Floor 96: 0.87 [0.54-1.07] against 0.59, now inside the limits.
   - Crossings 83 -> 47: 1.00 -> 0.74 [0.58-1.05] against 0.51, still just outside.

**`--mine` on the Swamp** (41f8a66c), with a test. Your log prints: 47.2 min, 6.8 of play, 31,721 EXP an hour; K3 58,464, CF 51,784; -42.5 % of 55,124.
- **He was not 34 on all of CF:** he became 35 at 458 s. Level 34 is his file's own, so nothing is marked; 35 is told "as he was on CF".

**THE GATE**

| Row | Result |
|---|---|
| Exam 1-4 | no met row lost: damage -1.0 to +3.8 %, throws 8 of 9, moves 1.049; K1 and REF missed as they stood |
| EXP, hunt a / Swamp | **+0.2 % / -3.2 %** (three repetitions each) |
| Same seed | every way the same, 20 seeds a cell (the tool now counts 120 runs); `s6_gate b` 10 of 10 |
| World, ms | 0.573 / 0.573 / 0.781 |
| Speed, new / today's, s | 20.7 / 23.8, 21.6 / 25.7, 24.4 / 35.8 (AT4 two rounds, not three) |
| env, steps a second | 11,620 / 11,121 / 10,431; with the bot's keys 10,746 / 11,791 / **10,065** (AT4 has no room; slowest run 9,953) |
| Old rules | 60 of 60 |

**B. THE OTHER HUNTS**, EXP live against forecast: 1 -0.7 %, 2 -1.8 %, 52 min -2.6 %, b -22.4 % (other players), at4 not comparable (marked floors).
- In hunt 1, 10 of 48 runs ended early for want of HP potions: he had 7.

**C. THE HUNTS' OWN BOTS** (mean [5-95 % of the runs]; Swamp = 24 runs of the 20-minute hunt; live = both hunts; HHG2 = hunt a; OUT = live lies outside)

| | Swamp, live | Simulated | HHG2, live | Simulated |
|---|---|---|---|---|
| Contacts a min | 6.15 | 6.58 [5.42-7.66] | 6.66 | 7.84 [6.28-9.14] |
| Hits | 4.02 | 4.60 [3.80-5.50] | 2.35 | 3.55 [2.81-4.72] **OUT** |
| Wasted by the log, % | 15.5 | 14.3 [12.2-16.7] | 27.3 | 21.8 [18.8-25.7] **OUT** |
| - no reaction, though hit | 2.57 | 3.11 [2.03-4.25] | - | 1.19 |
| - no mob in the box, though hit | 1.95 | 2.41 [1.69-3.34] | - | 2.50 |
| - nobody hit | 11.0 | 8.8 [6.7-10.9] **OUT, just** | - | 18.1 |
| The other way, % | 2.45 | 1.8 [0.6-3.5] | - | 1.1 |
| Casts a kill | 2.38 / 2.37 | 2.32 [2.24-2.39] | 2.21 | 2.16 [2.07-2.25] |
| Failed moves, 10 min | 2.9 (20-min hunt) | 0.48 [0-1.4] **OUT** | 3.36 | 2.0 [0.1-3.2] **OUT** |

- 52-minute hunt: failed moves 0.22 live, 0.51 [0.19-0.90], inside. Wasted 15.2 live, 14.7, inside; its parts 3.16 / 2.56 / 8.96.
- With both live hunts together the Swamp's hits are about 1.5 sd over live, its contacts 0.8. The share of rest in the 52-minute runs is estimated.

Contacts by situation, a minute (live Swamp = both hunts, HHG2 = hunts 2 + a):

| | Swamp, live | Simulated | HHG2, live | Simulated |
|---|---|---|---|---|
| Standing, walking | 1.09 | 1.24 [0.85-1.55] | 1.41 | 1.33 [0.75-1.72] |
| Travelling shot | 2.40 | 2.57 [1.97-3.14] | 2.59 | 3.46 [2.77-4.19] **OUT** |
| In place | 1.16 | 1.05 [0.75-1.54] | 0.72 | 1.05 [0.62-1.53] |
| From another floor | 0.96 | 0.98 [0.75-1.10] | 1.21 | 0.99 [0.60-1.51] |
| Ropes and their tops | 0.52 | 0.56 | 0.59 | 0.73 |

**D. BEFORE -> AFTER THE ROUND** (24 paired seeds x 600 s, today's brain; change +-95 %)

| | HHG2 | Line 1 | AT4 | Swamp |
|---|---|---|---|---|
| Kills a min | 14.85 -> 14.01 (**-0.84 +-0.50**) | 22.23 -> 21.95 (+-0.66) | 17.59 -> 17.45 (+-0.56) | 15.65 -> 15.54 (+-0.42) |
| EXP | **-4.1 % (+-3.0)** | -1.3 (+-3.0) | -0.7 (+-3.2) | -0.4 (+-2.6) |
| Wasted, % | 19.9 -> 18.8 (+-1.4) | 20.7 -> 22.4 (**+1.7 +-1.2**) | 14.8 -> 14.3 (+-1.2) | 12.6 -> 15.9 (**+3.3 +-1.3**) |
| Nobody hit, % | +0.7 +-1.5 | +1.1 +-1.2 | **+1.4 +-1.0** | **+1.2 +-1.0** |
| Contacts | +0.39 +-0.57 | +0.07 +-0.27 | +0.10 +-0.59 | +0.55 +-0.58 |
| Hits | +0.12 +-0.29 | +0.06 +-0.09 | +0.15 +-0.32 | +0.40 +-0.42 |
| **Turn alone:** kills | -0.30 +-0.34 | +0.12 +-0.52 | -0.20 +-0.38 | +0.08 +-0.50 |
| EXP an hour | -188 +-205 | +203 +-875 | -496 +-970 | +195 +-1,424 |
| wasted, % | +0.9 +-1.2 | **+1.7 +-1.3** | +0.6 +-0.9 | **+1.4 +-1.2** |
| the other way, % | **+0.6** | **+0.9** | **+1.1** | **+1.4** |
| contacts | -0.02 +-0.24 | +0.23 +-0.26 | -0.06 +-0.57 | +0.33 +-0.43 |
| hits | +0.02 +-0.16 | +0.06 +-0.08 | -0.02 +-0.34 | +0.23 +-0.31 |

I did not trace which part costs HHG2 its 4 %.

**WHAT STILL DIFFERS, largest first**
- **Throws at nobody on the Swamp: 2 points too few, and about 1 too many hits he does not notice.** The total agrees partly by these two. Known part of the lack: our own lost place and casts with no star.
- **Hits: over live on both maps.** HHG2's lack is most likely chance (your review); travelling shots carry it.
- **Failed moves too few** in the 20-minute hunt and hunt a, cause unknown.
- **The picture is 4-5 ms too old** (jump key to first air look 64-66 ms, live 60-61). Seen, not touched.
- A dead covered mob vanishes with its body; live the tracker can hold it for seconds.

**TESTS.** Whole suite: 2,905, six failed under load; all six pass alone (`test_v3_gate` is the known one). `test_window.py` 17 passed. `bot speed` 19.9 ms, taken under that load, so it says nothing.

**SLIPS**
- 5fc85ead and 0b22350f were pushed with five tests of `test_sim_brain.py` red; mended in aef59101.
- I widened a rounding allowance in `test_sim_hunt.py` by one floor visit: the test's run is another one now.
- The wander's check ran twice, before and after the jump fix; its limits did not move and held both times.
- About a minute of tests and `s5_old.py` ran just as a `neuro play` opened at 23:43. I stopped my last speed pair then.

**FOR OTHER PLANS** (movement): the false "out of stars" stop came once in 36-48 h of play on HHG2, Line 1 and the Swamp.

**FOR THE SITTING:** turning just before a throw; the pet's potion 0.4 s after a touch; jump and throw pressed together.

**COMMITS:** ef086a42, 4c8702a9, 0cac3bd0, aa63e463, 71fb1b6b, 9e900a14, 048a8d62, 5fc85ead, 0b22350f, aef59101, 41f8a66c, a686158e, 3f59cf4a. Tools: `tools/sim/s7e_check.py`, `s7e_runs.py`. Output: `F:\dev\maple-corpus\work\simulator-plan\s7e\` (`runs\` and `before\` may be deleted).
