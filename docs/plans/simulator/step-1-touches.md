# PLAN-simulator, step 1's touches, the check: the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


**1. Answer**
- Probably yes, but by little: about 2 % fewer touches in the new world. My fresh runs give -1.95 % +- 0.90 (z -2.1). That misses the limit I wrote down beforehand (2.5 se), so on their own they do not prove it. Pooled with your gate's runs (-3.9 % +- 1.5) it is about -2.4 % +- 0.8.
- The touch rule itself is the same in both codes. I found three differences around it: two are rules of the mobs' walk, one is the 1/60 s grid. With both walk rules put back and a 5 ms step, the rest is -0.6 % +- 0.9.
- Kills do not differ: +0.6 % +- 0.55. The gate's -1.6 did not repeat.
- Confidence: high that the three differences exist, moderate on how much each contributes.

**2. Method and sample**
- **Same luck in both worlds** (`coupled.py`, `more.py`, `l1.py`): the old `Floors`, its rules unchanged, draws from the new world's `Luck` streams. Both then play the same run until a rule or the step parts them. 262 of 1,440 pairs told the same events to the end.
- **Seeds:** luck seed x 100000 + 9,000,000 + k, not used before; runs of 300 s; seeds 1-40. k 0-5 on all six rows (1,440 pairs), plus k 20-25 on tape L1 (240). The test was written down before each batch (`test_plan.txt`). The first 240 pairs were too wide (+- 2.6 %), so I added a fixed 1,200.
- **Touches, old -> new, k 0-5** (240 pairs a row). The last two columns are a run's min / sd / max.

| Row | Mean | Difference | Old | New |
|---|---|---|---|---|
| tape HHG2 | 10.48 -> 10.54 | +0.05 +- 0.23 | 0/6.9/32 | 0/7.2/38 |
| tape L1 | 13.74 -> 13.04 | -0.70 +- 0.22 | 2/4.9/27 | 3/4.7/33 |
| tape AT4 | 18.90 -> 18.31 | -0.59 +- 0.37 | 3/8.1/58 | 3/7.6/42 |
| player HHG2 | 2.44 -> 2.45 | +0.01 +- 0.11 | 0/2.6/14 | 0/2.9/19 |
| player L1 | 6.08 -> 6.08 | 0.00 +- 0.18 | 1/3.1/17 | 0/2.9/14 |
| player AT4 | 8.95 -> 8.89 | -0.06 +- 0.19 | 0/3.9/22 | 2/3.9/28 |

- Tape L1 alone stood out. Its 240 fresh pairs gave -0.47 +- 0.28; all 480 give -0.59 +- 0.17 (z -3.5).

**3. The code side by side**
- **The same:** body boxes, speeds, floors' ends and heights, start, points and fill (compared by number, `static.py`); 1.5 s safe time after a hit and after a miss; 24 % hits; dying mobs do not touch, newborn ones do at once; the first mob by id; the throw; the counting. The cells have no flying mobs and hops are off. The short cut `_near_at` changed no touch in 72 runs.
- **(a) A walk that ends exactly at the floor's end.** Walk lengths are multiples of 0.1 s, so "0.3 s out, 0.3 s back" ties exactly.
  - The new `_next_leg` tests `t < m.walk_until`, so a tie counts as a walk that is over: 54 % stand.
  - The old world's steps mostly reach the edge first: 15 % stand, otherwise it turns. It did so in 40 of 46 ties on HHG2, 93 of 159 on L1 and 207 of 327 on AT4 (`ties.py`, 10 runs each).
  - The new world has 4 (HHG2), 14 (L1) and 31 (AT4) such ties a run.
  - Treating every tie as the edge gives touches +1.2 % +- 0.6 (z 1.4) at 1/60 s and +1.45 % +- 0.7 (z 2.1) at 5 ms (the latter with (b) put back too). This slightly over-corrects, since the old world is itself mixed.
- **(b) The way a hit mob takes when its hold ends.**
  - Old: `dir` survives the hit, so within 60 px the mob goes on the way it had, also away from us.
  - New: `v` is 0 after the hold, so `_turn` always sends it towards us.
  - It is rare: 17 of 240 releases on the tapes, 0 of 129 with the player.
  - Effect on touches, 200 pairs a row: between -0.06 +- 0.06 and +0.13 +- 0.13 a run, so nothing measurable.
- **(c) The grid misses grazing contacts.**
  - New world at 5 ms against 1/60 s, 1,920 pairs (k 10-17): at the first parting, 261 touches only the 5 ms run had against 50 only the 1/60 s run had. That is about 1.4 % of contacts, far beyond chance.
  - On a fixed path (72 runs, 782 touches, nobody thrown), 13 were lost and 4 gained.
  - Over a whole run the net is smaller, because a missed graze starts no safe time and the next contact counts: -1.4 % +- 0.7 on those seeds, +0.1 % +- 0.6 on the others.

**4. Proposed fix (not applied), `neuro/sim/world.py`**
- (a) In `_next_leg`, under `was == WALK`: `elif m.way and (t < m.walk_until or (m.x >= m.hi - 1e-6 if m.way > 0 else m.x <= m.lo + 1e-6)):`, then the existing edge line. Flying kinds have their own phase and are not affected.
- (b) A new slot `heading`. In `_knock`, before `v` is overwritten and only in phases WALK, HOP and COME: `m.heading = (m.v > 0) - (m.v < 0)`. In `_next_leg`, at HELD -> COME: `m.v = m.heading * m.kind.v`. `_turn` does the rest.
- (c) I would leave the grid. It is the one difference you intended, and which step is nearer the real client is not measured.
- Both fixes change the event digests. They ran as subclasses `Edge`, `Dir` and `Both` in `patched.py`.

**5. What surprised me**
- Comparing totals would hardly have found this. Comparing mob positions on the same luck (`lock.py`, `trace.py`) showed (a) within 80 runs. The coupled old world would also serve as a gate for later steps.
- My first fixed-path replay showed a false loss of 7 %: in the old run a hit throws us out of the box, so the path already contains the old touch. It is discarded (`replay_*.jsonl`).
- `world.py` was changed by the other session (commits 15:49 and 15:54) while I measured. 48 of 48 re-run rows gave the same numbers, so the results stand.

**6. Not determined, and conditions**
- With both rules back, tape L1 still shows -0.37 +- 0.18 (z -2.1, one row of six). I found no further rule there; a small one is not excluded.
- No live hunt or recording was seen by the check in each worker; no graphics card used; idle priority.
- **Two slips:** I had three to four workers instead of two for some minutes around 15:48, and three again briefly later. My workers also ran beside the other session's `s2_gate.py draw --pin`, so any speed it measured then should be taken again.

Everything is in `F:\dev\maple-corpus\work\simulator-plan\s1\touches\`; the tables are `final.txt`, `gfinal.txt` and `fixtab.txt`.
