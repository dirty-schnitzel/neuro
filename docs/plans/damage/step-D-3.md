# PLAN-damage: Step D-3

Moved word for word from `PLAN-damage.md` (lines 299-336 of it) on 2026-12-21. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 08332b33a3a23ee9ea47cfa781330b19e2c30284959482d52249a4ab4ae042d1

<!-- moved text below, word for word -->
### Step D-3, 2026-12-17: CLOSED - built, one row MISSED by one cast and accepted as measured (`damage\d3\`)
**1. The refit, before any build:** 429 / 457 / **329**, the hop onto a surviving mob 4.10: no stop. tau_s 4 / touch_s 4.8 kept (the fit's own best
3.4, price 0.86). **But JenkinsJob2's touches a kill rose from 0.855 to 0.906** (20 seeds; the rise 0.002-0.102): the refit alone used up D-3's + 0.05.
| Gate row | Result | |
|---|---|---|
| **Open loop, not under the refit's 429 / 457 / 329** | **428** / 457 / 329 (the cast: below) | **MISSED by 1 of 584** |
| Arena, 20 seeds: no wait of 0.5 s in the dead zone | the longest 0.03 / 0.07 / 0.13 s (the refit 0.97 / 4.3 / 4.27) | MET |
| Arena, 20 seeds: touches a kill (<= 0.905 / 0.275 / 0.249) | **0.838 / 0.203 / 0.196** (95 %: 0.80-0.87, 0.20-0.21, 0.19-0.21) | MET |
| Arena, seeds 1-3: `stuck`, falls, `early`; the rhythm; casts at nothing | 0, 0, 0; 0.002-0.013 s; 0.022-0.047 | MET |
| The eleven slope moments (`damage_step.py moments`) | a step at 4, a jump over the mob at 7 | MET |
| Steps expected, JenkinsJob2's middle third (0.5-2 x yours) | 5.64 against 7 | MET |
| In the swing: the walk begins at the swing's end (`damage_step.py swing`) | all 31 whose key went down inside it and was held past it: -0.002..+0.048 s from it; 9 went down after it, 1 came up before it | MET |
| The brain, p50 / p90 (<= 0.5 / 1.5 ms) | at most 0.499 / 0.86 (ten runs at once), 0.462 / 0.534 (five) | MET, p50 near its line |
| Reported: a shot on your side, or a step from that mob | 471 of 569 (a shot alone 457) | |
| Reported: falls on the 20 seeds | 0 | |
- **The cast:** JenkinsJob2's middle third, 438.87 s; you jump-shot a Stump 113 px away. The hop that lands on it has u -1.40, the step away -1.24,
  the jump-shot in place -1.67. No other cast's side or kind changed. A step chosen is never counted as your side (replay_combat.py).
- **2. Built, tests first (each seen failing):** `Combat._steps`, `_cross`, `arc`, `_step_over`; `Jump.lead` (gestures, Motor, Door);
  `Situation.surface`; config `Utility.step_*`; the arena's `steps`. The step's px is drawn BEFORE it is offered and the floor is asked for
  that draw; a jump's span of leads goes with the `Play`, so the longest one still lands on the floor. `arc` gives answer 5's numbers (22 / -6 / -34).
- **3. The step's habit 0.245** (the prototype 0.3), on the fitted stretches, inside its grid; the shots' table did not move. Its likelihood is flat:
  0.20 is 0.7 under the best and would give 429 / 457 / 329. **Not used: stop rule 3.**
- **Steps in the arena:** 3.0 / 1.5 / 2.0 a minute (yours 2.4), a median 36-38 px (your fitted steps 32), held 0.34-0.37 s.
- **A fault of the build, found on the 20 seeds and fixed, its test first:** at the drawn step's end the `wait` was on offer too; drawn once, it stood us 2.2 s
  under the mob. Now the shots alone choose there, as D4 says. The runs before it: `arena20_wait` (touches 0.857 / 0.206 / 0.199, one fall).
- **How D4 was read:** offered also in a flight about to end (the 0.2 s before the body is free); a step a side, each from the nearest surviving mob behind it;
  the place with a shot is asked from the drawn step's end on; a jump only with the body free and no walk key down, landing past the mob's centre.
- **The jump over a mob does not clear it:** all seven at the slope moments are forecast to touch (-32 to -57 px): the mob was 31-43 px
  away at six and 100 at one, your best take-off is 42 before its centre AND at full speed. In the arena: 1 jump in 60 runs. Part E is not in the bank.
- **Found, not fixed:** (1) the one fall of `arena20_wait` was D-2's: the 0.70 s gap with the walk key down, a moving jump-shot (2b-2's list). (2) One
  jump key 0.05 s before a landing on a slope (1 in 60 runs, on the refit and on `arena20_wait`; traced on the refit): the landing came later than forecast, the hands' gap was 0.016 s.
  (3) 29 of your 73 fitted steps were not on offer at their moment (not looked into). (4) On M2 the rule expects 5.6 steps against your 2.
- **For the user:** the side row accepted as measured (428, as D-1's 416 was), so that D-3 is committed?
- **ANSWERED by the user 2026-12-17: "accept 428 as measured, close and commit D-3".** The close: nothing built after the stop. The whole
  suite: **1,115 passed, 0 expected failures. `bot speed`: tick 14.5 ms (p90 15.7-15.9), not moved** (D-2: 14.7; the bench replays brain v2).
  Found (1) was on 2b-2's list already, (2) is now. **From here the open loop's reference is 428 / 457 / 329 (a shot or a step: 471), the arena's
  touches a kill on 20 seeds 0.838 / 0.203 / 0.196.**

