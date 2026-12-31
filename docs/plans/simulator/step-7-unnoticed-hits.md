# PLAN-simulator, hits the bot does not notice: the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


**ANSWER**
- `UNREAD` = 0.062 is wrong: the true rate is 0.5-1 %. It alone makes 2.25 of the simulator's 3.35 points of "no reaction though hit". Live, not one of the 109 such throws has that cause.
- Live, those throws come from mobs covered or lost, and from the bot holding another mob's HP.
- With `UNREAD` 0.007 and the covers mended, the simulator gives 3.01 + 2.30 % against live 2.57 ±0.33 + 1.95 ±0.28. Both parts are within 2 se, but both sit above live.
- I am sure of `UNREAD` and of what the covers lack, less sure of the last half point.

**BOTH PARTS BY CAUSE** (% of all throws. Live: 2,408 throws. Simulated: 24 runs of 600 s, bot 4697f881, engine 78de72ba, which has no turn rule yet.)

| | Live (n) | As it is | UNREAD + covers |
|---|---|---|---|
| **No reaction, though hit** | **2.57 (62)** | **3.35** | **3.03** |
| lost from the star on, no fall told (all Jr. Necki) | 0.83 (20) | 0.01 | 0.71 |
| not told at the key, the bot watched another | 0.66 (16) | 0.08 | 1.03 |
| the meter's step ROSE: the bot held another mob's HP | 0.42 (10) | 0 | 0 |
| it reacted, but off the box, late or not taken for it | 0.50 (12) | 1.00 | 0.98 |
| told all through, step never read | **0 (0)** | **2.25** | 0.31 |
| no record of the struck mob | 0.17 (4) | 0.01 | 0 |
| **No mob in the box, though hit** | **1.95 (47)** | **1.33** | **2.30** |
| not told at the key (all Jr. Necki) | 0.62 (15) | 0.06 | 1.01 |
| told, at the box's edge, or our own place not told | 1.29 (31) | 1.28 | 1.29 |
| no record of the struck mob | 0.04 (1) | 0 | 0 |

Live 4.5 is a lower bound. The number reader found a number on 286 of 300 control hits, 8 more throws show a reaction without a number, and 11 have our place unknown. I noticed this only after the runs.

**UNREAD** (a mob in its hit pose at the star's time that lives; is its meter's step read before the next cast's could come?)

| Source | Casts | Nothing read | Told all through |
|---|---|---|---|
| Swamp, both hunts | 935 | 1.0 ±0.3 % | 4 of 868 |
| Henesys 1, 2, a + Ant Tunnel IV | 675 | 2.5 ±0.6 % | 6 of 582 |
| The user's nine recordings | 1,416 | 2.5 ±0.4 % | 24 of 1,302 |

- 0.007 = 18 of 2,524 casts told all through, without JJ2. JJ2 alone has 7-8 %, unexplained.
- **Where 6 % came from:** `s7b_meter.py unread` ignores steps before 0.30 s, and 2.5-3.5 % come at 0.20-0.30 s. It also kept casts whose mob was not told; there 5-20 % are unread. So yes, partly counted twice.
- **Kind and earlier hits:** on the Swamp only the Ligator can be judged. Hit before 0.6 %, first hit 1.4 %: no clear difference.
- **The false HP:** at 29 of the 935 the step is a rise (0.09 -> 0.54). About 20 are real, mostly in stacks; about 9 are misreadings. I checked six on pictures (`eye_rise.png`): the struck Ligator was fresh.

**THE COVERS' RULE**
1. **7d's rates by kind stand.** Holes begun a second, 20-minute / 52-minute hunt: Necki in grass 0.61 / 0.74, on another mob 0.83 / 0.93, alone 0.16 / 0.17; Ligator on another 0.35 / 0.43, alone 0.008 / 0.005. Mean lengths 0.87 / 0.90, 0.16 / 0.20 and 0.17 / 0.26 s (Necki), 0.17 / 0.17 s (Ligator on another). Henesys misses at one kind of seven, so it stays unbuilt.
2. **A mob just thrown at needs no rule of its own.** Until the star arrives it is covered as often as any other.
3. **Missing: a mob that falls while covered.** `look.py` tells the fall; live it mostly stays unseen in the grass (31 of 43 and 17 of 25 never told again).
4. **Missing: a Jr. Necki's fall itself gets lost.** 28 of 253 falls (52 min) and 13 of 112 (20 min), grass about 20 %, elsewhere 7.5 %. All other kinds 9 of about 2,120.
- Check on the simulated bot (`lost.py`), Neckis thrown at: not told at the key 10.3 % (live 10.7 / 10.1), lost with no fall told 13.4 (15.9 / 13.0), lost and back 9.8 (7.9 / 9.1).

**TRIALS** (24 paired seeds; ± = 1 se)

| | No reaction | No mob in the box | Contacts a min | Hits | Kills |
|---|---|---|---|---|---|
| As it is | 3.36 ±0.24 | 1.33 ±0.12 | 6.35 | 4.45 | 15.7 |
| UNREAD 0.010 | 1.43 ±0.15 | 1.32 ±0.11 | 6.33 | 4.41 | 15.8 |
| Covers mended, UNREAD old | 4.86 ±0.24 | 2.52 ±0.14 | 6.26 | 4.34 | 15.9 |
| 7d's covers as built + 0.007 | 2.40 ±0.19 | 2.32 ±0.15 | 6.35 | 4.48 | 15.8 |
| **Covers mended + 0.007** | **3.01 ±0.25** | **2.30 ±0.15** | 6.48 | 4.57 | 15.7 |
| ... + the false HP | 3.52 ±0.22 | 2.78 ±0.17 | 6.12 | 4.33 | 15.7 |

- 7d's covers unmended fit "no reaction" best, but they tell falls the footage does not show.
- With the false HP both parts miss my written limit (2.4 and 2.5 se).
- 52-minute hunt's bot, as it is -> all three: 3.34 + 1.34 -> 3.31 + 2.41. Its kills fell by 0.9 ±0.3 a minute at 21 seeds; the 20-minute bot's did not move.
- Henesys, 13 pairs, UNREAD + false HP: "no reaction" 3.06 -> 0.77. I have no live figure there to hold it against.

**THE CHANGE (not applied; working code in `variants.py`: `Covers2`, `v_read7`, `v_false`)**
- `look.py`: `UNREAD = 0.007`, `COVERS = True`.
- `Covers.of`: a mob in state "dying" with a hole open stays in it, hidden or forgotten; its fall is told only if the hole ends first.
- `Covers.of`: a Jr. Necki (18) told until its fall is lost for good with chance 0.20 in a covered cell, 0.075 elsewhere, and dropped after a time from `Covers2.DROPS`.
- I would leave the false HP out for now: it is real, but its rate is poorly known.

**NOT DETERMINED**
- Why the simulated bot twice as often watches a mob other than the one struck (1.0 against 0.5 %). This is most of what is left over.
- The false HP's rate: 0.147 ±0.025 a second beside a mob with a meter. It gives rises at 1.3 % of struck casts, live about 2.1; tracks that change mobs while one is hidden are not counted.
- The rest of the 52-minute hunt's kept replay: it was stopped half way, so I used the live logs.

**WHAT SURPRISED ME**
- 7d's "covers make far too many" was mostly `UNREAD` on top of them.
- The false HP makes the live bot take a fresh Ligator for one with 10 % left. That is a tracker fault for the movement plan.

**SLIPS**
- `UNREAD` was read a second time after I had seen the cases; the recordings were the check.
- The false-HP rule missed its first check. I tried two higher rates and dropped them.
- For about two minutes six workers ran instead of three.
- I stopped my queue by a name pattern (`q.sh`). It ended seven bash processes; by their parents they look like mine, not proven.
- Clock times in `rules.txt` were guessed at first; that is noted there.

**FILES:** `F:\dev\maple-corpus\work\simulator-plan\s7\unnoticed\` - `rules.txt`, `found.md`; `u2.py` (UNREAD), `p1live.py` + `p1.py` (causes), `vis.py`, `falls.py`, `rate.py`, `lost.py` (covers), `truth.py` (trials), `simrun.py`; pictures `eye_rise.png`, `eye_lost.png`. No graphics card used; `runs*\` and `trees\` may be deleted.
