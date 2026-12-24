# PLAN-damage: Step D-1

Moved word for word from `PLAN-damage.md` (lines 201-248 of it) on 2026-12-21. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: dc1bb658d6db7e9fb66f84ac885135d25ea4cd5f364865de291c3c47bcd31a15

<!-- moved text below, word for word -->
### Step D-1, 2026-12-17: CLOSED - built, two rows MISSED and accepted as measured, committed 0bf444a (`damage\d1\`)
**Built, tests first (each seen failing):** D1 in `tests/arena.py`; D2 in `combat.py` (the touches of `_shots`, the approach's),
`replay_combat.py` (the wide search, refused on an edge; row 5 = the hop check) and `styles/user.brain.json` (tau_s 4, touch_s 4.8
in `fitted.combat.decided`, which later fits keep). `arena_gate.py`: `--procs`, `--beside FILE`, `--cut`.
| Gate row | Result | |
|---|---|---|
| Arena: `stuck`, falls, `early`; the rhythm | 0, 0, 0 on all nine runs; 0.0005-0.021 s | MET |
| Touches a kill under today's brain's, JenkinsJob2 (>= 25 %) | 1.403 -> 1.123 = 20.0 % | **MISSED** |
| ... the reference (>= 15 %) / the final state (>= 25 %) | 0.368 -> 0.272 = 26.1 % / 0.346 -> 0.250 = 27.9 % | MET / MET |
| The `JJ2_RUN` mark off | off: its three tests pass and gate again | MET |
| The `DRY` mark off (the final state, seed 1: casts at nothing <= 0.1045) | 0.118; the mark stays | **MISSED** |
| Fit: no best point on an edge | tau_s 5.1, **price 1.200** of its own, kappa 1.02; the decided 4 / 4.8 is 0.3 under it | MET |
| Open loop, rows 1-3 (>= 414 / 440 / 311) | 416 / 442 / 321, the prototype's own numbers | MET |
| The hop onto a surviving mob (<= 5.2; yours 4, on offer 21) | 5.04 by measurement 3's formula; 5.37 by the brain's own gains (below) | MET, see rho |
| The brain, p50 / p90 (<= 0.5 / 1.5 ms) | at most 0.42 / 0.56 | MET |
Not run at the stop, done in the close (the last bullet): the whole suite, a `bot speed` comparison, the commit. The area's tests pass (`DRY` the one expected failure).
- **Three seeds cannot hold a 25 % line.** Twenty seeds a brain, for diagnosis only (`seeds20.txt`): JenkinsJob2 1.476 -> 1.070 =
  **27.5 %** (95 %: 24-31), the reference 0.347 -> 0.261 = **24.7 %** (18-30), the final state 0.334 -> 0.254 = **24.0 %**
  (20-28). Three seeds drawn from them give JenkinsJob2 17-36 % and miss its line 3 times in 10, the final state's 6 in 10. The
  prototype's own D-1 in the same arena: 31.1 / 29.7 / 25.9 %.
- **The `DRY` mark was lifted on a lucky seed (correction 3).** The final state's casts at nothing are 0.105 before and 0.106 after
  D-1 (20 seeds), over the line on 8 and 10 of 20: D-1 does not touch their cause. D-2 does (the prototype with all four: 0.040).
- **A fault in the fit, older than this plan, fixed:** it replayed with no casts a kill (every mob 2), so it counted the wrong
  survivors: the price came out 0.35. With them 1.200. So today's 0.33 came at least partly from this, not only from the search's edge.
- **The habit table in the file is still the one fitted with that fault.** Refitted (`user.brain.refit.json`): 417 / 442 / **316**, hops
  4.51. Not kept: the gate's numbers stand on the committed table. D-3's `fit` writes the new one, and D-2's line on the kind is 318.
- **Found, not fixed:** after 120 s with no EXP rho is exactly 0, and the brain then prices neither a touch nor a second until the
  next EXP (6 of JenkinsJob2's 129 graded decisions; live after any long lull).
- **Where the build differs from the prototype:** a touch asks for the mob's own body box (not its wider half); a mob does not draw a
  stop while on us; an approach pays up to the walk's own end (the prototype: about 130 px more); a turning ground shot ends
  where its tap has walked us; a jump key in a hit's flight is lost also when still down at the landing.
- **For the user:** (1) D-1 accepted as measured, JenkinsJob2's row by the 20 seeds? The final state is then 24.0 % for 25. (2) The
  `DRY` mark comes off in D-2, not here? (3) The rho-0 fix (a floor, so a touch keeps its price): in D-2, or left? After the answers:
  the whole suite, `bot speed`, the commit, the lines for PLAN-utility.md.
- **ANSWERED by the user 2026-12-17 ("I accept the 3 suggestions"):** (1) D-1 accepted as measured, read on the 20 seeds: JenkinsJob2
  27.5 %, the reference 24.7 %, the final state 24.0 % for its 25. (2) The `DRY` mark stays here and comes off in D-2 (correction 3 was
  the manager's misjudgement: it rested on one seed of the prototype). (3) The rho-0 fix is D-2's.
- **Two changes to D-2 and D-3, the manager's, APPROVED by the user 2026-12-17 ("1. ok 2. ok"):** (a) the habit table is refitted at D-2's START,
  not in D-3: the refit alone moves the open loop's kind row by about -5 (321 -> 316), and in D-3 it would read as a row under D-2's
  that D4 did not cause; (b) D-3's touches-a-kill row is read on 20 seeds: on 3 it fails by chance, as here.
- **The close (2026-12-17): 0bf444a, pushed.** The worktree was equal to `d1.diff`; nothing new was built, and the fit, the open loop and
  the arena gate were not run again. The whole suite: **1,070 passed, 1 expected failure (`DRY`, the final state), 0 failed.**
  **`bot speed`: not slower** - three runs with no other Python process on the machine: tick 15.6 / 14.7 / 14.7 ms (p90 17.1 / 16.3 /
  16.4) beside 16.3, not pinned, no A/B needed. (The suite's own line, 16.5 (18.2), and a fourth run, 15.3, are not counted: another session was or
  may have been computing.) This also settles the 17.1 ms left open at 2b-1b. The bench replays brain v2, so it does not hold D-1's own
  code: that cost is the row "The brain" above. PLAN-utility's B5 and B6 have D-1's lines.
  **The open loop's reference from here: 416 / 442 / 321.**

