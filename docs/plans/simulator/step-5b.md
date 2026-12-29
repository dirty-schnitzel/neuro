# PLAN-simulator, step 5b (the contact rule): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


**STEP 5b: every gate row is met, nothing refitted.** Two things came out differently from what was expected: a free run has only 6-11 % fewer touches (the report expected about a fifth), and tape M2 is still low at 0.81.

**BUILT**
- `neuro/sim`: `DOOMED_S = 0.10` and `UNDER_PX = 50`. A mob whose HP are gone by the stars in the air touches nobody from 0.10 s before the killing cast's first star (`World._spare`).
- Your sketch was right except that it would have changed today's rules. `old_rules.OldWorld` therefore keeps its 20 px, and its dying mobs still touch.
- The top edge is unchanged and named as open in `game_rules.md`.
- `s5_throw.py`: only a mob the tracker sees alive at that moment can touch.
- `tools/sim/s5b_gate.py` (`touches`, `kills`, `chance`) is new.
- `t_scan.py` looks 62 px under a mob's feet instead of 32. `t_hits.py`, which decides whose a text was, had the same 32 and got the same correction; without it the MISSes from below have no mob. It also has `--more` and `--to`.
- `docs/game_rules.md` B1 and B3: everything you listed.

**GATE**

(a) MET. `s5_throw.py run --first 0|10|20 --tag _b0|_b10|_b20`, then `s5b_gate.py touches`. Eight tapes, 2 seeds a repetition, touches at 2-15 s; [95 %] by 60 s blocks. The same count on step 5's saved windows gives 1.45.

| | Median | Three repetitions |
|---|---|---|
| All eight, of 2,630 | **0.999** | 0.999 [0.94-1.05], 1.004 [0.95-1.06], 0.992 [0.94-1.05] |
| Check: K1 K4 M2 JJ2 H2, of 1,754 | **0.994** | 0.994 [0.93-1.06], 0.998 [0.94-1.06], 0.991 [0.92-1.06] |
| REF, M1, N5, of 876 | 1.009 | 1.009, 1.016, 0.995 |

Tape medians: REF 0.985, M1 0.945, N5 1.154, K1 1.064, K4 1.026, M2 0.808, JJ2 1.037 (54 touches only), H2 0.958. N5 and M2 are outside 0.90-1.10, both with wide intervals (0.85-1.52 and 0.56-1.27, first repetition).

(b) MET. `s1_gate.py repeat --seeds 30`: 180 of 180 all four ways. The default of 20 seeds now gives only 120 runs, because step 5 took one mode out.

(c) MET. `s5_gate.py world`, 7 repetitions, PC quiet (load 0.01), no hunt. Median [min-max] in ms:
- HHG2 0.521 [0.469-0.573], limit 0.81
- L1 0.469 [0.469-0.521], limit 0.81
- AT4 0.625 [0.573-0.677], limit 0.95
- Step 5's 0.573 / 0.625 / 0.781 were taken at load 0.4, so this is not a gain.

(d) Reported. `s5_rows.py`, da8e8043 against 21521351, 36 paired seeds x 600 s; change in % +- 1 standard error. No deaths, stops or errors.

| | HHG2 | L1 | AT4 |
|---|---|---|---|
| Kills an hour | 854 -> 837 (-2.0 +- 1.0) | 1,326 -> 1,315 (-0.8 +- 1.2) | 1,076 -> 1,082 (+0.5 +- 1.2) |
| EXP an hour | 9,981 -> 9,768 (-2.1 +- 0.8) | 37,120 -> 36,820 (-0.8 +- 1.2) | 45,770 -> 46,020 (+0.6 +- 1.2) |
| Touches a kill | 0.508 -> 0.478 (-6.1 +- 2.9) | 0.156 -> 0.139 (-11.0 +- 3.3) | 0.558 -> 0.505 (-9.4 +- 2.6) |
| Hits a minute | 3.32 -> 3.14 (-5.4 +- 4.4) | 0.84 -> 0.74 (-11.3 +- 4.1) | 5.18 -> 4.74 (-8.4 +- 2.4) |
| HP lost a minute | 108 -> 104 (-3.9 +- 5.8) | 46.7 -> 41.5 (-11.1 +- 4.1) | 616 -> 566 (-8.1 +- 2.5) |

Pooled EXP -0.8 % [-2.0, +0.4]. HHG2's -2.1 % is 2.6 standard errors. I did not look into its cause, nor into why touches fall less than expected.

(e) Step 5's gate (a), kills at 15 s, three repetitions, with step 5's own on the same seeds in brackets:
- REF 0.980 / 0.977 / 0.980 (0.980 / 0.979 / 0.982)
- K1 0.977 / 0.976 / 0.977 (0.976 x 3)
- K4 0.900 / 0.901 / 0.908 (0.899 / 0.900 / 0.909)
- M1 0.943 / 0.959 / 0.964 (0.945 / 0.960 / 0.965)
- M2 0.953 / 0.936 / 0.925 (0.954 / 0.935 / 0.921)
- N5 0.975 / 0.977 / 0.975 (0.980 / 0.980 / 0.979)
- JJ2 0.861 / 0.856 / 0.875 (0.862 / 0.856 / 0.875)
- H2 0.944 / 0.948 / 0.952 (0.944 / 0.948 / 0.951)
- H1 0.977 / 0.983 / 0.980 (0.977 / 0.987 / 0.978)

Step 5's known miss, "none more than 0.02 worse than today's", stands as it was (M2's median 0.936 against 0.958).

Step 5's (b): to our side 0.90, 31 px after 4 s, met (`s5_follow.py grade`; `fresh` not run). Step 5's (c): `stars.json` identical, but that check uses only the star formula, which 5b does not touch.

Old rules: `s5_old.py`, 60 of 60 runs with the same events.

**WHY THOSE KILLS MOVE BY UP TO 0.005**
- A touch changes nothing in the held test. But an unseen mob goes on from where it was last looked at, and the looks for a touch are such looks.
- With the looks made the same for both rules (`s5b\kills_why.py`; N5, M1, M2, K1; 591 windows, one seed), kills and casts are identical in every window, while touches fall from 799 to 553.

**HIT CHANCES** (`t_hits.py --more`, `s5b_gate.py chance`; % that hit [95 %])

| Pair | Step 4 | With the 40 | Calculated |
|---|---|---|---|
| BZ33 Bubbling | 27.8 (115) | 24.7 [18-32] (146) | 25.0 |
| BZ34 Bubbling | 28.6 (105) | 25.9 [19-34] (139) | 24.3 |
| BZ34 Stirge | 60.9 (138) | 60.9 [53-69] (138) | 59.1 |
| BZ34 Horny M. | 55.7 (149) | 53.0 [45-60] (168) | 48.4 |
| BZ34 Zombie M. | 60.6 (94) | 58.8 [49-68] (102) | 56.6 |
| BZ34 Ligator | 72.1 (61) | 70.8 [59-80] (72) | 70.9 |
| JJ14 Red Snail | 15.2 (33) | 15.2 [7-31] (33) | 10.2 |
| JJ14 Stump | 11.9 (134) | 11.9 [7-19] (134) | 10.2 |
| JJ14 Dark Stump | 58.9 (129) | 58.9 [50-67] (129) | 61.1 |
| JJ15 Stump | 3.3 (30) | 3.3 [1-17] (30) | 10.2 |

- All ten are inside their interval. Beeperz's excess over the calculation falls from +8.4 % (z 2.1) to **+4.1 % (z 1.1)**.
- **That is not the whole answer.** Step 4 also leaves out hits whose number was not read. With those counted too it is +6.7 % (z 1.8).
- In the other direction, K2 and A2 were never re-read from below, so some of their MISSes may still be missing.
- `t/hits.json` and `tests/data/sim_seen.json` are untouched, so step 4's test still rests on the old counts.

**TESTS**
- All of `tests/test_sim_*.py` were green, in four parts, before the first commit. After the last commit, which only corrects a test, I re-ran `test_sim_world.py` and `test_sim_held.py`: green.
- New: the body's height and top edge (6 cases), the dying mob (3), stars that all miss, the old rules, and the held tape (3, `tests/test_sim_held.py`).
- Seen failing before the code: 50 px, the dying mob (2 of 3 cases), the old rules' 20 px, and two of the held tests. The other guards failed with planted faults. One of those showed that the "all miss" test could not fail; it is corrected (052ce243).

**NOT AS ASKED**
- In the held test a mob that died on the tape leaves the touches only, not the window. Taken out completely, our kills that come later than the tape's would be lost, which is a reason other than touches.
- A mob killed by a **punch** still touches until it falls: you wrote stars, and there is no evidence for punches (NOT FOUND in B1).

**SLIPS**
- For some minutes five processes ran instead of four (`t_hits.py` and the tables beside the runs).
- I did not look for a live hunt before every batch, e.g. not before the tests. Every look I made found none.

**LEFT, for you to decide**
- Whether step 4's stored counts should take the 40 MISSes.
- M2's 0.81, unexplained.
- The two snapshots `s5b_before` and `s5b_after` no longer have their `assets` link; it must be put back before they are run again.

**COMMITS** (pushed to `sim-build`): ec2c7ed2, 21521351, c238796a, 052ce243. Outputs: `F:\dev\maple-corpus\work\simulator-plan\s5b\`, windows in `s5\throw\win_*_b0|_b10|_b20.jsonl`, rows in `s5\rows\s5b_*`.
