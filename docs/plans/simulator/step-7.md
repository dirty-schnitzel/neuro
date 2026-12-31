# PLAN-simulator, step 7 (the exam): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


STEP 7, THE EXAM: BUILT, ALL READINGS DONE. THE VALIDITY GATE IS NOT MET: 5 rows met, 3 missed, 1 open.
The largest miss, hunt b, is beyond the manager's 10 % and so goes to the user. Nothing was refitted, loosened or mended after a comparison. Full report: `F:\dev\maple-corpus\work\sim\exam\reports\20261227_104304_45a3827b\exam.txt` (and `.json`).

**1. SMALL JOB (bc81be1c).** `live_hunt` counts only a program hidden in both looks with the same process id and start time. Two of its tests were seen failing on the old rule. Beside three threads starting short programs: 0 of 20 looks, against your 37 of 38. It recognised the two live `neuro play` sessions of this morning.

**2. THE MERGE (94a76ec5, 170fea97, no conflicts).**
- `test_window.py` failed 2 of 17 beside other work (its known timing tests); alone all 17 pass. The other merged files' tests pass.
- What the new place reading changes: our place is now known on .990-.997 of all looks (before: .867-.988, by recording).
- look.py still hides the tag on 2.0 % of looks on HHG2 and never on Line 1, which has no hole data. Live hunts a and b, with the old reader, lost it on 3.9 % and 8.3 %.
- `look.py` NOT CHANGED, reported as open: PLAN-tracker gives shares by recording, not by cell of 60 px. `hidden_replay.py` would have to give them by cell.

**3. BUILT.**
- `neuro/sim/exam.py`: `python -m neuro sim exam [damage|throws|moves|supply|whole] [--hunt NAME] [--mine PLAY.jsonl]`.
- `neuro/sim/hunt.py`: one reader for a live and a simulated hunt. On the live hunts it agrees with `sim_exam.py` but for floor visits (largest difference 6.3 %).
- `players/tape.py`: the held, free and lent worlds.
- `data/hunts.json`: what each forecast may know, committed before any run (a350ab23). `data/recordings.json`; `sim_seen.json` moved here from `tests/data`.
- Tools: `exam_tapes.py`, `s7_gate.py`, `s7_meter.py`. `s4_gate`, `s5_throw` and `s5_follow` now call the moved code. Four tapes checked against step 5b's rows: 1,612 of 1,612 identical.
- A hunt plays in this engine with its own brain, Motor, tracker and styles, taken from its commit.
- Cost: parts 1-4 about 4 minutes, all forecasts about an hour, 0.4 GB.

**4. THE GATE.** Engine fingerprint bb437f2fd6; three repetitions, the median judged.

| Row | Result | Three repetitions | |
|---|---|---|---|
| Casts a kill, within 10 % | -1.0 to +3.8 %, 12 kinds | same to 0.4 % | MET |
| Throws, 0.90-1.10 on 8 of 9 | 8 of 9 | below | MET |
| Whole world / real walks | 1.042 | 1.042 / 1.036 / 1.062 | MET |
| Mobs in view, K1 | **0.890** | .890 / .888 / .895 | **MISSED by 1.1 %** |
| Mobs in view, REF | **0.888** | .900 / .883 / .888 | **MISSED by 1.3 %** |
| Mobs in view, N5 | 1.080 | .990 / 1.088 / 1.080 | MET |
| Hunt a, Neuralz HHG2 | live 9,927 / forecast 9,778 = **+1.5 %** | 9,826 / 9,778 / 9,696 | MET |
| Hunt b, Beeperz L1 | live 29,871 / forecast 37,591 = **-20.5 %** | 36,961 / 37,591 / 37,633 | **MISSED** |
| The user's 15 minutes | - | - | OPEN |

- **Throws, simulated / real kills at 15 s:**
  - Beeperz L1: REF .980 / .977 / .980, K1 .977 / .976 / .977.
  - Beeperz AT4: K4 .900 / .901 / .908, M1 .943 / .959 / .964, M2 .953 / .936 / .925.
  - Neuralz HHG2: N5 .975 / .977 / .975, H2 .944 / .948 / .952, H1 .977 / .983 / .980.
  - JJ2 Perion: **.861 / .856 / .875, outside** (as in step 5).
  - Windows: 72-440 a tape. The 95 % intervals are 0.03 wide on REF and K1, up to 0.11 on M2.
- **Moves by tape, medians:** REF 1.084, K1 1.050, K4 1.025, M1 1.029, M2 1.022, N5 1.057, JJ2 .993, H2 1.062, H1 1.074. The engine's walks give a little more than real ones.
- **Following** (step 5's limits: 35 px, 0.80-0.96): 27 / 26 / 34 px after 4 s, to our side .90 / .91 / .90. On recordings never used (83 stretches): 22 / 30 / 43 px, .75 / .58 / .65 against .59 really.
- **Supply:**
  - I judged at the formula's fill (what a forecast knows), fixed in the code before the first run; the gate's text does not say which fill.
  - At each recording's own census: K1 .98-1.00, REF .96-.98, N5 .94-1.00.
  - The plan's .92 and .91 were ten runs. TODAY'S simulator with 60 runs gives .896 and .897, so the engine did not get worse.
- **Evidence T with the 40 MISSes:** 506 of 508 hits inside the limits (step 4: 468 of 470); the chance of a hit inside for 10 of 10 pairs in both readings; 1,371 touches. More than 40 rows were added because that reading also names mobs down to 50 px. The old files are in `t\step4`.

**5. FORECASTS WRITTEN BEFORE THE HUNTS (today's simulator, rule of 2026-12-26; `s7_gate.py written`).**
- Hunt a: 10,140, live -2.1 %, RIGHT (kills +3.2 %).
- Hunt b: 41,413 (the forecast made again on 2563dbf; the noted one was 40,909), live **-27.9 %, WRONG** (kills -23.7 %).

**6. LIVE | NEW ENGINE'S MEDIAN** (* = outside the runs' 5-95 %)

| | hunt 1 | hunt 2 | hunt a | hunt b |
|---|---|---|---|---|
| EXP an hour | 9,556 / 9,318 (+2.5 %) | 8,924 / 8,870 (+0.6 %) | 9,927 / 9,778 | 29,871 / 37,381* |
| kills a minute | 14.0 / 13.4 | 12.3 / 12.6 | 15.0 / 14.0* | 18.8 / 22.3* |
| casts a kill | 2.24 / 2.35 | 2.28 / 2.35 | 2.21 / 2.31 | 1.65 / 1.51* |
| floor changes a minute | 12.0 / 12.5 | 11.1 / 13.2* | 15.6 / 14.1 | 16.5 / 16.9 |
| long-floor changes a minute | 4.3 / 4.5 | 4.8 / 4.7 | 4.6 / 5.9* | 7.5 / 9.3* |
| kills a visit | 2.8 / 2.5 | 2.3 / 2.3 | 2.8 / 2.1* | 1.7 / 1.8 |
| length of a visit, s | 8.1 / 8.3 | 6.2 / 7.8 | 7.0 / 6.1 | 4.0 / 3.7 |
| failed moves in 10 min | 5.0 / 10.0 | 9.2 / 11.7 | 3.4 / 0.7* | 4.5 / 0* |
| walking at the last kill | .30 / .20* | .60 / .32* | .68 / .44* | .66 / .53* |
| still there 1 s later | .10 / .41* | .06 / .19* | .05 / .08 | .06 / .08 |
| pauses a minute | 4.0 / 2.9* | 2.9 / 2.6 | 2.9 / 2.2* | 2.2 / 2.3 |
| hits a minute | 2.6 / 2.9 | 2.6 / 2.6 | 2.4 / 3.2* | .55 / .70 |
| casts that hit nothing, % | 21 / 26* | 25 / 27 | 27 / 25 | 34 / 32 |
| ... no mob in the box, % | 11 / 22* | 17 / 23* | 13 / 20* | 23 / 26* |

- Touches a kill: runs only (.47 / .47 / .51 / .13). A live MISS is in no file of a hunt.
- Hunts 1, 2, a and b have 48, 48, 144 and 144 runs; none of those broke off.
- **Hunt a's 3-minute run** (002916): -1.6 %, one measure outside.
- **The three marks stays: NOT USABLE.** 12 of 48 runs broke off (`'Where' object has no attribute 'ways'`, in `record.py` with the old brain on marks). The user also started them with mobs on both floors, which the forecast did not know.

**Others in hunt b (not the gate; `s7_gate.py others`):** 131 deaths seen that paid us nothing and 33 kills that paid only a part, in every five-minute part. Hunts 1, 2 and a have 1, 3 and 0 such deaths. By five minutes, EXP an hour live | forecast (deaths not ours): 31,368 | 37,296 (23), 30,240 | 37,632 (22), 25,944 | 37,296 (64), 31,500 | 37,636 (22). No stretch was free of them, so how much of the 20.5 % they explain is not known.

**7. A FAULT OF THE ENGINE, found by the exam, NOT mended. It qualifies hunt a's pass.**
- **The mob's HP meter is told star by star** (look.py). On seven kept replays the game settles a cast at once: one step, median 0.05-0.18 s before the hit pose, and nothing before a mob falls (1,418 of 1,430 deaths). The bot in the engine reads a half step, thinks the mob survives, and throws again.
- **Diagnosis only (`s7_meter.py whatif`, 24 seeds a hunt, same seeds):** with the meter as recorded, hunt a's walking at the last kill goes .44 -> .73 (live .68) and no mob in the box 20 -> 12 % (live 13).
- **But EXP rises:** hunt a +7.2 +- 1.0 %, to 10,666 (live then -7 %); hunt b +11.4 +- 1.0 %, to 40,993 (live then -27 %).
- So part of today's EXP agreement on HHG2 is errors cancelling out.

**8. WHAT I WOULD REPAIR FIRST.**
1. The meter: clear evidence, one place, 7-11 % of EXP.
2. Casts at a mob that shows no reaction: live 14 % (a) and 11 % (b), engine about 5 %. This likely pulls the other way; cause not looked into, beyond hunt a's known facing fault (21 throws).
3. Failed moves: 3.4-4.5 in 10 minutes live, 0-0.7 in the engine.
4. The tag's holes for the new reader.

A Line 1 hunt with nobody else there is needed before that row can be judged cleanly.

**9. SPEED, TESTS.**
- Speed gate, 900 s, s of a core, three times, load under 5 %: HHG2 18.5 / 18.6 / 18.7 against today's 23.4 / 23.4 / 23.3; L1 19.2 / 19.3 / 19.4 against 24.8 / 24.9 / 25.0; AT4 21.6 / 21.4 / 21.6 against 34.8 / 34.7 / 35.0. MET.
- The simulator's tests are all green in three parts. Nothing under "not touched before step 11" changed.
- The new exam tests were written after the code; each of 41 planted faults was then seen failing (two only after I sharpened the tests).

**10. NOT AS THE PLAN SAYS.**
- `hunt.py` is a file of its own.
- Hunts 1 and 2 use dc61b7f7: its brain, Motor and styles are identical to the played commit's, and it has the body model the engine needs.
- Hunt 1's fill is the formula's 15, as no earlier census existed.
- Hunts outside the gate got 48 runs, not 144.
- The user's play is compared by one rest rule on both sides: K1 41,438 and REF 38,522 EXP an hour of play (the plan's: 41,697 and 39,060).

**11. SLIPS.**
- Commit 37e41f20 holds only a moved file, so that commit and e2993927 are broken alone; e8b3f20c completes them.
- For some minutes beside the live run I ran tests next to the 2 workers, and briefly more than 4 processes without one.
- One `sed -i` on my own new file.

**12. FOR OTHER PLANS.**
- PLAN-movement: `sim_exam.py` reads a live hunt at a reach of 250 px because no live log states it; Beeperz has 400. His "already walking" is .66, not .63. MV-3's "1 of 10" was read so.

**13. LEFT.**
- The user's row: `--mine`, tested on a made-up log only.
- The Ant Tunnel IV hunts of this morning (094458 to 100117): not read. They are MV-4's and its report is not written. Each needs an entry in `hunts.json`, then `whole`.
- Not read, with reasons in `hunts.json`: the rest test, the limit tests, and three short hunts played with uncommitted code.

**COMMITS (pushed):** bc81be1c, 94a76ec5 (merge), a350ab23, 3b153325, 37e41f20, e2993927, e8b3f20c, 1a349d07, 45a3827b.
