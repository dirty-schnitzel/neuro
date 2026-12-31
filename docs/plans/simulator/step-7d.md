# PLAN-simulator, 7d (the faults found by the hits' review): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


**7d IS CLOSED. No commit is named to freeze.** `sim-build` is at 11d8c109, pushed, clean, and all my processes have ended. A, B, F, G and E are done. C is built but switched off. D was measured and nothing was built.

**WHAT 7e MUST KNOW FIRST**
- **Covers (part C) is off** (`look.py`, `COVERS = False`; the data in `data/mob_holes.json` is by kind now).
  - Throws wasted by the bot's log although a star hit (my count, world events): 4.6 % without Covers, 7.1 % with pooled rates, 6.5 % with rates by kind. Live: 4.5 % (your number).
  - On the final code with Covers off: 4.55 % (15 runs): "no reaction" 3.40, "no mob in the box" 1.15.
  - "No reaction" stands above your live 2.6 even without Covers. So something else overproduces it. My untested guess is `UNREAD`, the 1 meter step in 16 that is never read.
  - By kind and state, live (h7 = the 20-minute Swamp hunt, h52 = the 52-minute one, K3): a Ligator standing alone and just hit is almost never lost, 1 hole in about 24,000 looks. In a stack it begins fewer holes in its hit pose (0.13-0.35 a second against 0.35-0.43) and shorter ones. Tools: `s7d\hitstate.py`, `after.py`, `washit.py`.
- **From the audit I took F4, F6 and F7:** three windows lie over the picture. A new mob is told 0.18 s after its birth (409 births on K3, N5, K1). A mob out of view is told where it was last seen, for 4 s, then comes back under a new number.
- **Left for 7e:** F1 (the lags), F2 (spread of the MP fall), F3, F8 (the pet), F9 (Neuralz's potions), F10, F11, F12 (the hand 25 ms too quick), F13.
- **A tool trap:** two processes building the same `exam.tree_of` tree at once break it. Build it once first.

**A. THE THROW'S SIDE: built.** A hit throws us against our speed less the mob's. Under 20 px/s of difference it throws us away from the mob's middle.

| Throws | New rule | Old rule |
|---|---|---|
| Fit: 8 recordings, 175 | 149 | 119 |
| Check: K2, A1, A2, CLOSE, 142 | **125 (88 %)** | 100 (70 %) |
| The bot's older L1 and HHG2 hunts, 31 | 28 | 21 |
| 52-minute hunt, 146, test written first | **95 %** | 60 % |

- The 20 px/s rests on 9 throws only. A thrown-back mob counts with its slide, a held one as standing, and a rope throws nobody.
- NOT FOUND: what decides when neither moves (13 throws: 7 right by the new rule, 5 by the old).

**B. ONE-WAY JOINTS: built from the map files.** There are 178 joints on 63 maps; 63 floors with spawn points on 45 maps are affected.
- **A dead end beside the joint** (41 joints): seen on the Swamp, K3 + CF 51 over, about 480 turned round. The one "back" was a mob thrown on to the stub.
- **The other floor goes on beside it** (137 joints): thin footage from Perion. Five mobs turned exactly 20 px inside their own floor's end; 21 came from beyond and none went on.
- **Assumed:** two floors that touch with no link at all stay closed.
- A mob that crossed belongs to its new floor. The map's place count is for the whole map, so it does not change.

| | Engine (24 x 10 min) | h7 / K3 / CF | 52-minute hunt |
|---|---|---|---|
| Mobs a 100 px, floor 47 | 0.38 | 0.34 / 0.45 / 0.48 | 0.40 |
| Mobs a 100 px, floor 96 | 0.91 | 0.82 / 0.74 / 0.69 | **0.59** |
| Crossings 83 -> 47 a minute | 1.00 [0.70-1.40] | 0.82 / 0.78 / 0.82 | **0.51** |

- **The two bold values miss the limits I wrote beforehand** (factor 1.5; inside the runs' range). The engine runs used the older bot 4697f881, not that hunt's own. I did not test whether that explains it.
- CF's mobs in view rose from 0.87 to 0.94, K3's from 0.93 to 1.00.

**C. MOBS NOT TOLD: measured.**
- Method: the tracker's record joined with hindsight, plus 48 random holes looked at by eye.
- On the Swamp 4-6 % of all looks are lost: Jr. Necki 13-19 %, Ligator 1.5-1.9 %. Covering them are grass, portal light, us, the pet, other mobs and texts. In 26 covered cells 37-40 % are lost.
- HHG2 loses 1-2 % in the bot's hunts; the pooled rule passed there, the rule by kind failed at one kind of seven, so it is not in the data.
- Effect on contacts with pooled rates: +6 +-4 %.

**D. THE BAND'S EDGE ON LINE 1: not explained, nothing built.**
- With the picture each Bubbling really showed: REF -8.5 [-14.3, 0], K1 -9.0 [-13.5, -3.2], together -8 [-14, -2.5] px (325 casts, about 25 near the edge).
- Ruled out: the picture's phase, our height (within 1 px of the formula), the floor (0 px).

**E. SPEED: done, quiet PC, three times.** Steps a second with the made-up player: 11,900 / 11,300 / 10,900 (HHG2 / Line 1 / AT4), the slowest run 10,605. AT4 with 4 processes 39,753. The keys must be made in this engine; the old ones killed him, so I mended `s10_gate.py`. `docs/sim_env.md` has the figures and the sentence on the hits.

**F. THE MOBS' SPEED: built**, equal to the real tracker to the digit. Brains 0d62275 and 2563dbf play the same runs to the last event (6 of 6). Against the other session's `v_vx`: 99.8 % (HHG2) and 99.4 % (Swamp) of the looks agree; I did not trace the rest one by one.

**G. MERGE** of 8a39f125 = d45ebaa5. The protected files, `neuro/brain` and `neuro/motor` are identical to that commit.

**THE GATE**

| Row | Result |
|---|---|
| (1) A, B with checks | Built; A met; B met on K3 / CF / h7, two misses on the 52-minute hunt |
| (2) Exam parts 1-4 (e6958434) | No met row lost: damage -1.0 to +3.8 %, throws 8 of 9, moves 1.050, N5 1.076. **K1 0.874 and REF 0.873, down from 0.890 / 0.888**, because mobs under the two other windows no longer count as in view. You accepted 0.89, so this is yours again |
| (3) EXP | Hunt a **-1.0 %** (51 runs), Swamp **-5.0 %** (66 runs), not blind. **NOT DONE:** the three repetitions of 48, and hunt 2 (26 runs, not read) |
| (4) Same seed | 180 of 180 all ways; `s6_gate.py b` 10 of 10 |
| (5) Speed | World 0.625 / 0.521 / 0.677 ms; env as above. New 22.4 / 22.9 / 26.8 s against today's 26.7 / 28.2 / 39.9, measured **before F and the merge** |
| (6) Old rules | `s5_old.py` 60 of 60 |

**BEFORE / AFTER, a minute** (10-min runs, paired seeds; change in contacts)

| | Contacts | Hits | Landings by a survivor |
|---|---|---|---|
| Swamp, before | 6.07 | 4.22 | 6.11 |
| + A | 6.85 (+13 +-4 %) | 4.81 | 7.65 |
| + B | 6.48 (+7 +-5 %) | 4.53 | 6.48 |
| A + B | 6.34 (+4 +-4 %) | 4.47 | 7.13 |
| A + B + C (pooled) | 6.70 (+11 +-4 %) | 4.68 | 7.54 |
| Final code, C off (**15 seeds, not 24**) | 6.42 (+2 +-5 %) | 4.57 | 6.91 |
| HHG2, before | 7.86 | 3.55 | 5.90 |
| HHG2, A + B | 7.71 (-2 +-4 %) | 3.55 | 5.88 |

Contacts by situation, Swamp, before / A + B / A + B + C: standing 1.10 / 1.17 / 1.37, travelling 2.04 / 2.23 / 2.12, in place 1.28 / 1.17 / 1.40, from another floor 0.78 / 0.91 / 0.96, rope 0.25 / 0.13 / 0.21, off a rope 0.58 / 0.57 / 0.51. Not made for the final code.

**STILL UNEXPLAINED:** the excess of hits. The engine gives 4.35 a minute (66 runs) against 3.54 live by eye. Nothing here lowers it.

**TESTS:** new ones seen failing by assertion or planted fault, except the two joint tests that first failed for a missing attribute and were then planted. In the last full pass two failed: one in `test_sim_hunt.py` (a 90 s run too short for its limit; now 300 s) and one in `test_sim_lab.py` (I edited a file while it ran). Both files are green alone since. I did not run the full set again on 11d8c109.

**SLIPS**
- I used the 52-minute hunt as C's check before your order, so it is not blind for C. I also saw 45 lines of its log.
- C's limits were read three times: the windows' definition, then the rates by kind, changed in between. H2 was read three times.
- C's first reading of the simulated runs missed its limit (7.9 % lost against 6.1 % live). It passed (5.6 %) after I made the reader drop mobs after 4 s out of view, as the tracker does.
- Beside the live program short scripts sometimes ran next to my two workers. I looked at the process list before most batches, not all.
- d45ebaa5 went out with `test_sim_brain.py` red (mended in e6958434).
- I stopped only processes I had started, one of them picked by command pattern.

**ALSO MENDED:** the app counted a run twice when a line was written during the count (1fcf37bb).

**FOR OTHER PLANS:** `tests/arena_floors.py` forgets by how much a jump key was early (it always says 0). On AT4 the merged brain pressed one jump key 0.77 s before he stood.

**COMMITS:** fffaf112 (A, B), 0d7fc570 (C), 1fcf37bb, 894423c8, cf8b3dd7, 707ebd20 (F), 304ef009 (F4, F6, F7), d45ebaa5 (merge), e6958434, 94654690 (Covers off), cc7ef41f, 11d8c109.

**FILES:** `F:\dev\maple-corpus\work\simulator-plan\s7d\` (659 MB, `runs\` may be deleted); the rules written beforehand are `rules_A.txt`, `rules_C.txt`, `rules_D.txt`, `rules_end.txt`; the holes by eye are `holes_sheet_0.png` and `holes_sheet_1.png`.
