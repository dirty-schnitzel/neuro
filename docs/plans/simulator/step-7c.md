# PLAN-simulator, 7c (the Swamp's two tapes): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


JOB 7c: K3 AND CF ARE IN THE EXAM, REPORTED ONLY. The old rows did not change by a digit. One row is outside 0.90-1.10: CF's mobs in view, 0.87.

**WIRED IN**
- `python -m neuro sim exam` tells both tapes after its own rows, in the first four parts, under "NOT IN THE GATE". No engine rule was changed and nothing was refitted. The fingerprint is still dd96392d60.
- **Source:** casts, tapes, damage numbers and touches were made anew from `track_tag`, with the existing readers and rules. Our place is unknown on 0.6 % (K3) and 1.6 % (CF) of the looks.
- **The character:** level by the HUD. K3 is 34 (1232 / 1021). CF is 34, then 35 from 458.15 s (1254 / 1038; the calculation gives the same). Points by the user's rule. No recorded profile names CF, so I took Beeperz-2026-12-25. NOT FOUND: when he spent level 35's points in CF.
- **Used before** (`recordings.json`):
  - K3: hops, following, which mob a star takes, doomed mobs passed over, floors that hide a mob, our drops, the round that waits on a full map, the tag's holes. Its touches are also already in the old "BZ34" rows.
  - CF: only the tag's holes, as you thought. MV-4b's careful behaviours were measured on it too, but those belong to the brain.

**ROWS** (three repetitions; [95 %], for supply [least-most run])

| | K3 | CF |
|---|---|---|
| Throws, simulated / real | .942 / .941 / .941 [.92-.96], 340 windows, 1,572 kills* | .937 / .942 / .939 [.91-.97], 246 windows, 1,076 kills* |
| Moves, engine / real walks | 1.038 / 1.027 / 1.037 [.99-1.08] | 1.045 / 1.039 / 1.005 [.96-1.10] |
| In view, formula's 16 | .914 / .934 / .933 [.85-1.04]; really 3.95 | **.859 / .869 / .871** [.76-.96]; really 4.20 |
| In view, own census | also 16 (16.1) | 17 (17.3): .910 / .958 / .917 [.83-1.02] |
| Touches at 2-15 s, hit or MISS | .879 / .874 / .881 [.77-.98], 289 recorded* | 1.018 / 1.011 / 1.018 [.88-1.15], 136 recorded* |
| Hits on us, held | 0.89 | 1.02 |

\* Windows overlap, so one kill or touch counts in several.

- **Following: too few to judge.** Only 18 (K3) and 10 (CF) Ligator stretches last 4 s: 56 / 32 / 31 and 26 / 28 / 20 px off after 4 s. K3's are not independent. Jr. Necki has 0 and 2 such stretches.
- **Our mean hit, seen against calculated** (3,097 normal stars): K3 Necki +0.1 %, Ligator -0.5 %; CF at 34 +0.3 / +0.6 %; CF at 35 -1.7 / -1.5 %. Criticals 6.7 % [5.9-7.6], calculated 7.0. By eye, 84 of 84 numbers were read right.
- **The mobs' hits:** 109 of 110 inside the calculated range. The one outside is a 91 given to a Ligator, which is a Necki's number. Chance of a hit on K3: Ligator 72.0 % of 75 (calculated 70.9), Necki 59.5 % of 37 (64.0). All six pairs are inside their intervals.

**QUESTION 1: yes, the calculation is right for both mobs**

| Casts that hit, a kill | K3 | CF at 34 | CF at 35 | Calculated |
|---|---|---|---|---|
| Ligator (853 HP) | 2.96 (n 276) | 2.95 (63) | 2.96 (133) | 2.98 |
| Jr. Necki (272 HP) | 1.06 (220) | 1.04 (47) | 1.04 (100) | 1.00 |

- Necki's 4-5 % excess comes from guessed targets. Without guesses it is 1.005 (K3) and 1.007 (CF).
- **So the live 2.38 against 2.25 is not damage.** Taking out the casts that hit nothing (16.1 % live, 12.5 % simulated) leaves 2.00 against 1.97. About 0.10 of the 0.13 is wasted casts. The user himself needs 2.27 (K3) and 2.34 (CF) casts a kill, wasted ones included.

**QUESTION 2: nothing changed.** All stored values of the old rows equal the reports of 12:33 (damage, throws, supply) and 12:46 (moves). The gate reads as before: K1 .890 and REF .888 in view missed as accepted, the rest met.

**CAUSE OF CF's 0.87** (a scratch diagnosis, 4 to 8 runs a case, not in the exam)
- All of it is Ligators: simulated / real 0.81, Necki 1.01.
- 17 mobs in place of 16 bring +0.06. This is the same gap as K1 and REF.
- The supply test does not let a mob we have hit come along with us, though a Ligator takes three casts. Tying hit mobs to their real ones brings +0.04 on CF and +0.02 on K3.
- With both, CF stands at 0.94. The rest is unexplained.
- `s5_throw.py causes` was run too, though the throws are inside: 549 of 670 casts took the same mob. The largest classes are "killed before" 23, "no cast" 23, "nearer" 20, "tie" 16. With each mob taking the casts it really took, the throws are 0.955 / 0.950.

**FOR YOUR REVIEW OF THE HITS ON THE SWAMP:** with everything held, the engine gives no more hits than the user really took (0.89 and 1.02). Nothing here says the contact rule causes the simulated 4.25 against the live 2.95 hits a minute. K3's 0.88 of the touches is not explained; I did not look into it.

**TESTS:** 6 new functions (7 cases) in `test_sim_true.py`. Each was seen failing by an assertion, through seven planted faults or, for the census test, before the code existed. All 18 `test_sim_*.py` files are green in four parts.

**SLIPS**
- A planted fault left a stale .pyc, which failed one test in the full run. I deleted it, and that file is green.
- The first exam run was on uncommitted code. The committed run (16:00) gives the same numbers.
- During it, another session's three `neuro sim run` jobs may still have been computing. No live program ran at my looks, but I did not look before every small batch.
- `s4_gate.py data` and `s7c_stars.py write` order the keys of `sim_seen.json` differently, so a few old lines moved. The values are equal.

**LEFT:** nothing of the job. The four parts now take 5 to 8 minutes. The live 2.95 hits and the missing Ligators are yours to decide.

**FILES:** report `F:\dev\maple-corpus\work\sim\exam\reports\20261227_160032_53bb6969\exam.txt`; everything else in `F:\dev\maple-corpus\work\simulator-plan\s7c\` (297 MB; `sup.py` is the diagnosis, `n\sheet_K3.png` and `sheet_CF.png` the numbers read by eye). New tools: `s7c_lib.py`, `s7c_stars.py`, `s7c_touch.py` in `C:\Users\Yoav\dev\neuro\.claude\worktrees\sim-build\tools\sim\`.

**COMMITS (pushed to sim-build):** dbaef415 (tools), 53bb6969 (exam, data, tests).
