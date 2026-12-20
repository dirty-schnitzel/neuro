# PLAN-damage: Step D-2

Moved word for word from `PLAN-damage.md` (lines 249-298 of it) on 2026-12-21. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: e8563b742c6ea4befcab21c46a777320c235d2f8df3e0e50aaae4cc68a818909

<!-- moved text below, word for word -->
### Step D-2, 2026-12-17: DONE, every gate row MET (`damage\d2\`)
**In this order, tests first (each seen failing):** the habit table's refit; the rho-0 fix; D3; the `DRY` mark off.
- **The refit, before any build:** 417 / 442 / 316, as expected; the hop onto a surviving mob 4.51 expected (4.71 by the brain's own
  gains). tau_s 4 / touch_s 4.8 kept; the fit's own best: tau_s 5.1, price 1.200, kappa 1.02.
- **(a) The rho-0 fix: the start value only when the window holds no EXP** (`value.Rho`). Beside it, on the refit:
  | Reading | Side / offered / kind | The hop by the brain's own gains (<= 5.2; yours 4) | Ticks it moves |
  |---|---|---|---|
  | as it was | 417 / 442 / 316 | 4.71 | - |
  | never under the start value | **416** / 442 / 316 | 4.63 | 54 % |
  | **the start value when the window holds no EXP (kept)** | 417 / 442 / 316 | 4.57 | 6 % |
- **D3 as built:** `Combat.aims` (one array operation for every jump-shot and side, over the offsets of the very pool the Motor
  draws from), `Combat.tap` (the turn tap), spans on the `Play` (`off`, `lead`), the library's draw inside them; the old boxes of the
  jump-shots are gone from the Situation. Numbers in config `Utility.off_*`, the fact `game.walk_start_s` (0.04 s).

| Gate row | Result | |
|---|---|---|
| Open loop, rows 1-3 (>= 418 / 448 / 318) | **429 / 457 / 328**; the hop onto a surviving mob 4.36 | MET |
| Arena, nine runs: casts at nothing (<= 0.06) | 0.021-0.048 (D-1: 0.118 on the final state's first seed) | MET |
| ... `early`; also `stuck`, falls, the rhythm | 0; 0, 0, 0.0004-0.021 s | MET |
| The `DRY` mark off | off; no expected failure is left in the suite | MET |
| M2's gate (`m2_grade.py --tag damage_d2`) | REF3, REF6, JJ2-2, M2 PASS; the report is equal to the last run's, line by line | MET |
| The holds' AUC against the pool (0.45-0.55) | jump 0.523 / 0.492 / 0.488, attack 0.513 / 0.522 / 0.516 (`damage_fitted.py hands`) | MET |
| Of the 13 dry casts, a span that holds the mob (>= 10) | **10**, none to spare (`damage_fitted.py dry`; below) | MET |
| The brain, p50 / p90 (<= 0.5 / 1.5 ms) | at most 0.45 / 0.53 | MET |
- **Touches a kill on 20 seeds - D-3 is judged against these:**
  | | D-1 | **D-2** (95 %) | Fewer | Kills a run |
  |---|---|---|---|---|
  | JenkinsJob2 | 1.070 | **0.855** (0.82-0.89) | 20.1 % | 139 -> 146 |
  | the reference | 0.261 | **0.225** (0.22-0.24) | 13.7 % | 359 -> 352 |
  | the final state | 0.254 | **0.199** (0.19-0.21) | 21.9 % | 352 -> 357 |
- **The suite: 1,086 passed, 0 expected failures. `bot speed`: tick 14.7 ms (p90 16.1), not moved** (D-1: 14.7-15.6; the bench replays brain
  v2, so the cost of this step is the row "The brain").
- **How "a span that holds the mob" was read:** the offset at the span's middle lies in a window the flight's record held the mob in. On
  eight of the ten every offset of the span does, on the other two 92 and 94 %; the three misses are moving jump-shots (15-25 %).
- **Where the build differs from the prototype:** every offset of the pool is asked (the prototype: 13 quantiles, so 2 of 13 = 15 % for
  "a tenth"); the pool is the one of the gesture's own context; chords under 0.007 s are left out whole; a turn tap let go before
  the jump key still carries the jump (the walk drag slows it; the prototype: no travel). In the arena the turning jump-shot's
  forecast is now off by a median 0 px (p10 -7, p90 +10; `arena_forecast.py`, seed 1).
- **Found, not fixed:** (1) **one fall in the 60 runs of the 20 seeds** (the final state, seed 4, 245 s; D-1 had none): the hands drew a gap of
  0.70 s with the walk key down, the body walked 140 px before the jump and landed past the floor's end. Not D3's: that one
  instance is in the free pool too; `_room` reads the median gap. (2) **The fit will move the habit table in D-3:** D3 puts more of
  your casts on offer (choices 1,187 -> 1,263), so `replay_combat.py fit` no longer gives this table (a dry run: best tau_s 3.4, price
  0.86; the decided 4 / 4.8 is 1.8 under it). (3) `damage_proto.py` and its tools run only from a copy of 0bf444a now: D-3's eleven
  slope moments (`damage_bot_replay.py`) need the real brain there. (4) A turning GROUND shot's forecast is 20 px too far (a median;
  its tap is still read at the full walk speed).
- **For the user:** D-3's fit (2) - the table refitted on D-2's offers, or D-2's kept and only the step's habit fitted?
- **ANSWERED by the user 2026-12-17: refitted.** At D-3's start, before any build, so that its effect is read apart from the step's: D-3's
  open-loop rows are held against the refit's, the refit's against D-2's gate. tau_s 4 / touch_s 4.8 stay: the fit's own best (3.4,
  price 0.86) is 1.8 better in log likelihood, the hop check decides (measurement 3). Found (1) and (4) go on 2b-2's list.

