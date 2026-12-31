# PLAN-simulator, the two faults before the last exam: the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.
Received 2026-12-31 18:15. Afterwards, by the manager, with `neuro play` closed (20:38): the three files it names, nothing skipped, all green; the speed test of Combat 3 of 3 green.

Both faults are mended and committed on `sim-fixes`. Gate rows 1 to 4 are met. Row 5 is not complete: 13 simulator tests skip themselves while `neuro play` is open. **So I have NOT pushed.**

**To finish**
1. When `neuro play` is closed, run in the worktree: `C:\Users\Yoav\dev\neuro\.venv\Scripts\python.exe -m pytest tests/test_sim_lab.py tests/test_sim_film.py tests/test_sim_app.py`
2. If green: `git push origin sim-fixes:sim-fixes`. Name the branch, because its upstream is set to origin/utility-build.

## What was wrong, what changed
**1. Marked hunts, commit 6df5a4fd**
- `neuro/sim/players/record.py`: the brain of dc61b7f7 has no `ways`. The way home's seconds in `away` are now None for such a brain. `late_home`, which rests on them, is None too: not known, rather than "never late".
- `tools/brain/sim_forecast.py`, `misses()`: names a run whose `late_home` is None instead of passing it silently.
- Test in `tests/test_sim_brain.py`.

**2. Endless loop, commit d8345d3a**
- `neuro/sim/world.py`, `_set_out`: `m.hi > m.lo` is now `m.hi - m.lo > END_PX`, as proposed.
- Test in `tests/test_sim_world.py`, for both joints onto floor 159 (from 151 and from 162). It fails by a leg counter and cannot hang.

**Is the proposal the cause, and enough?** Yes to both.
- I read `_next_leg`, `_till`, `_over`, `_inside`, `_go`, and the hop, slide and held phases, and found no other place with this fault.
- Ordinary walks already use END_PX. They can begin many legs at one moment on a floor with no room, but a random stand ends that (65 at most seen).
- `stress.py`: all 178 joints of 63 maps, 1,568 runs of following, walking, hopping and thrown-back mobs. 19 endless before, all on 10005070; 0 after.

## Gate
| Row | Result | Sample and command |
|---|---|---|
| 1 | MET | Each test seen failing before its fix (`Endless` on both joints; the `ways` AttributeError) and passing after |
| 2, small cases | MET | 99 of 200 loop before, 0 of 200 after (`small.py ROOT`) |
| 2, hung hunts | MET | On 06b46687, the code of that day: seed 8 stuck at 125.0 s, seed 3 at 437.4 s. With only the new `world.py` both reach 600 s. Both also reach 600 s on this branch (`one.py ROOT SEED`) |
| 3 | MET | 0 of 48 broken off for each of "marks 1", "marks 2", "marks 3" (12 to 19 of 48 before) |
| 4 | MET | 18 of 18 runs the same before and after: digest, figures and the brain's whole record (without its ms) |
| 5 | **NOT COMPLETE** | All 21 `test_sim_*` files run: 819 passed, 13 skipped, no failure left. Skipped: lab 8, film 4, app 1 |

- **Row 3 command:** `neuro sim exam whole --hunt "marks 1" --hunt "marks 2" --hunt "marks 3" --workers 1 --beside-a-hunt`, 522 s. EXP an hour, forecast median 2,761 [5-95 %: 1,281-4,555]; the live hunts were +72 %, +93 % and +45 % above it. None of the three is a gate hunt. The 29 runs of "marks 1" that were whole on 12-29 are the same now, row for row.
- **Row 4 sample:** `same.py`, which uses s11_gate's six sets, seeds 1-3, 300 s each. Maps 10001011, 10003061, 10003111, 10005063; 24,985 events, 20,644 keys, 108 joint crossings, 9 times off the marks.
- **Row 5, first pass:** three tests failed because `assets\look` was missing (two in `test_sim_maps.py`, one page-drawing test). They pass with the junction.
- **Row 5, in place of the skipped tests:** one small `neuro sim compare --beside-a-hunt` (2 seeds, 60 s) ran through. It does not replace them.
- **Row 5, nine other test files that use the simulator:** 570 passed, 1 failed: `test_utility_combat.py::test_the_brain_with_combat_costs_under_its_line`, a speed limit of 0.6 ms. It does not use the simulator and also fails on the unfixed copy: 0.614 and 0.659 ms there, 0.623 and 0.633 ms here, at idle priority beside a live hunt. Run it again on a quiet PC.

## Different from the brief
- The user was playing hunts nearly the whole time, so I kept to about 2 working processes. The exam's own parent process came on top.
- The two hung hunts no longer prove anything on this branch: the unfixed code also finishes seed 8 here, because the bot has changed since. I therefore used 06b46687.
- I made the junction `assets\look` to the main folder. Its file list is unchanged after the tests.

## What surprised me
- "marks 1", "marks 2" and "marks 3" have the same 48 simulated runs. Their settings differ only in starting EXP and MP potions, so this is one forecast of 48 runs, not three.
- My first stress run found nothing on the old code, because it began within 3 s of game time. The rounding error only matters later in a run, so I moved the start to 5-600 s.

## Found, not mended
- A mob coming from floor 162 meets the joint (x 332) already past the middle of floor 159 (x 335.5). By reading the code, it is put back 3.5 px at once. It does not loop.

## For the full exam
- The three marked forecasts are stored under fingerprint 23af7e317b. The exam reuses them only if no engine file changes; PLAN-utility's 7d changes `gamedata.py`, which is one.
- My scripts, outputs and three code copies (`before`, `hung`, `hung_mended`) are in `F:\dev\maple-corpus\work\simulator-plan\fixes\`; the copies may be deleted. The worktree is clean.
