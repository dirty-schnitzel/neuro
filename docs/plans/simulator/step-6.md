# PLAN-simulator, step 6 (results and experiments): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


STEP 6 OF PLAN-SIMULATOR: RESULTS AND EXPERIMENTS WITHOUT A WINDOW. Built and pushed (`sim-build`, last commit 62cbcb43, tree clean). **All four gate rows and the speed gate are met; nothing was loosened.** `git diff` shows nothing under "not touched before step 11".

## First small job (c6aae1ab)
Neuralz-2026-12-19 has `worn` as on 12-22 and Red Potion / Blue Potion, with the user's words as the source. JenkinsJob2's comment now reads "still 15 (the user, 2026-12-26)". The refusal is still tested on JenkinsJob2-2026-12-11 (stars) and on a profile whose gear is taken away.

## What is built
- **`neuro/sim/measures.py`**: 33 figures, plus tables by kind, floor, potion and buff. They come from the world's events and a look 30 times a second. `Run.watch()` switches the looks on; the run stays the same.
- **`neuro/sim/experiment.py`**:
  - at most 4 idle-priority workers; the same command with the same `--name` goes on where it stopped;
  - two settings compared seed by seed, with Student's 95 % interval and the runs needed to show 5 % and 2 %;
  - a row is called DIFFERENT only if it holds with all figures asked at once (Holm). With 33 figures, one or two plain intervals miss 0 by luck.
- **The guard**: with a live hunt on, nothing starts; one that begins later makes the workers wait. `--beside-a-hunt` goes on with 2. A Python whose command line Windows hides counts as a hunt, because the live bot runs as administrator.
- **Results** go to `<corpus>\work\sim\<name>\`: result.json (settings, engine commit, `changed`), runs.jsonl, table.csv, table.png. `--keep` adds each run's folder, now with events.jsonl, looks.jsonl and a digest.
- **`record.py`**: `report()` and `floors()` take kills, casts, touches, hits and dry casts from measures.py.

## Real examples (Neuralz, HHG2, 24 seeds x 300 s)
`python -m neuro sim run HHG2.json --seeds 24 --seconds 300`
```
                          mean  [5-95 %]     sd  runs
kills an hour              836  [768-900]    50    24
EXP an hour         9,904  [8,798-11,218]   954    24
casts a kill        2.324  [2.195-2.482]  0.094    24
```
`python -m neuro sim compare HHG2.json level20.json --seeds 24 --seconds 300`
```
B: NOT THE REAL GAME'S: character.level: 20
              A  [5-95 %]           B  [5-95 %]            B - A  [95 %]          in % of A       runs for 5 %  2 %
kills/h       836  [768-900]        892  [816-982]         +56  [+26, +86]        +6.7 [+3.1, +10.3]   23  144  DIFFERENT
EXP/h         9,904 [8,798-11,218]  10,714 [9,622-11,781]  +809 [+488, +1,130]    +8.2 [+4.9, +11.4]   19  116  DIFFERENT
casts a kill  2.324 [2.195-2.482]   2.093 [1.944-2.235]    -0.231 [-0.284, -0.177] -9.9 [-12.2, -7.6]  10   59  DIFFERENT
```
Shortened here; in full: `s6\ex_run.txt`, `s6\ex_cmp.txt`.

## The gate (`tools/sim/s6_gate.py`; outputs in `simulator-plan\s6\`)
**(a) MET.** `s6_gate.py a`: one 900 s run a cell (4,091 / 3,963 / 5,397 events; L1 with two rests). `s6_count.py` reads only the run's folder and imports nothing of `neuro/sim`. All 33 figures and 4 tables agree on all three runs.
- Tolerance, written before: counts 1 in a million; figures made of looks 1 in 1,000 or 0.01.
- Its floor, last-kill and pause figures use the exam's own code, on our true place.
- My checker first called three L1 tables unequal. It rounded to 5 decimals instead of using that tolerance; I corrected it.

**(b) MET, 10 of 10.** `s6_gate.py b`: ten 600 s runs on three maps (buffs, rests, marks, likeness 0.5, no humanizing, walk-on off). Each was repeated by `neuro sim run <folder>/settings.json` in a new process: same digest of events and keys.

**(c) MET: planted 10 of 10, nothing 10 of 10.** `s6_gate.py c`: 1,200 runs of 600 s in 84 minutes. The rule was committed before the runs (a5810a97).
- **Planted:** more HP for each kind, so that by the damage calculation it takes 10 % more casts (1.085-1.105 by kind). Found = "casts a kill" DIFFERENT and higher, and the whole EXP interval under 0.
- **Nothing:** the picture 0.1 ms later, so every run goes another way with no real effect. Nothing found = no figure DIFFERENT.
- **Sample:** 40 seeds a side; 4 experiments on HHG2, 3 on L1, 3 on AT4. The planted and the nothing experiment of one number share their A runs; experiments of one sort share none.

| | Planted: casts a kill | Planted: EXP an hour | Nothing: EXP an hour |
|---|---|---|---|
| HHG2 | +9.4 to +10.5 % | -5.5, -5.5, -5.9, -5.9 % | -0.6, +0.5, +0.5, +1.5 % |
| L1 | +7.2 to +9.8 % | -2.5, -6.3, -4.7 % | +1.4, -1.9, -0.4 % |
| AT4 | +7.6 to +8.8 % | -2.9, -4.1, -5.2 % | -1.3, +2.0, +0.2 % |

- An EXP interval is about +-2 to 3 %. **The two weakest planted cases were close:** L1 [-4.4, -0.6] and AT4 [-5.2, -0.6]; EXP itself was not DIFFERENT there. For effects under about 5 %, 40 seeds of 600 s is the edge.
- With nothing planted, the plain EXP interval missed 0 once in ten ([-3.7, -0.0]).

**(d) MET.** `s6_gate.py d`: 48 runs of 900 s, 4 workers, turn about, load about 1 %: **262.9 and 246.0 s against sim_forecast.py's 352.2 and 348.9 s**. sim_forecast also films and reads each run; ours with `--keep` (folders, no exam) took 266 s, once.

**Speed gate MET.** `s6_gate.py speed`, seconds of a core for 900 s, load 1-3 %:

| | Today | New | Medians |
|---|---|---|---|
| HHG2 | 23.31, 23.17, 23.31 | 18.52, 18.84, 18.59 | 23.3 -> 18.6 |
| L1 | 24.66, 24.64, 24.83 | 19.31, 19.34, 19.25 | 24.7 -> 19.3 |
| AT4 | 34.84, 34.55, 34.53 | 21.91, 22.14, 21.94 | 34.6 -> 21.9 |

## Tests
- `test_sim_measures.py` (20) and `test_sim_experiment.py` (34) are new. All `test_sim_*` files and `test_profile.py` passed on 57fa06d9; after the last small fix only `test_sim_experiment.py` ran again: green.
- **Most tests were written after the code.** I planted 56 faults; 53 were seen failing. The other three:
  - a digest over only part of the events: not seen, so I added a test, but did not plant that fault again;
  - the guard switched off at the start: its test hangs instead of failing;
  - OpenCV loaded in a worker: my harness could not reach the test's own process.

## Where definitions differ, or the plan is not followed to the letter
- **Rest:** 8 s or more with no key of play, for every player. The exam cuts the bot's goal "rest", with its way there: 53.2 s against our 45.4 on L1.
- **Floors, last kill:** we use the true place, the exam the tracker's. Floor changes a minute: 15.6 against 14.4 (HHG2), 17.8 against 17.1 (L1), equal on AT4.
- **`floors()["grounds"]`** counts the last cast at the mob, measures.py the cast that killed. **The report's buff shares** are the bot's belief, ours the world's.
- **"Casts a kill"** counts only casts that threw stars, as the exam does; punches have a row of their own.
- **Spawn capacity** is taken from the fill in use; **next level** from the EXP missing at the run's end.
- The `Drink` event has two more fields: what there was room for. No rule changed.
- `measures.py` loads the brain's `places.py` for the joined floors, so there is one definition of a floor.

## Slips
- For the first small job I changed the test file with a replacing script, and later two test lines with `sed`.
- While the side check ran I was for short times over 2 processes, and test runs were at normal priority. No live hunt was on at any look.

## For other steps and plans
- **Step 8:** `Settings.changed()` does not list a `fill` that is not the formula's. The tables print the fill, but "every change of the environment is marked" needs a decision, because a census fill is real.
- **Step 5b** will move the touches; `s6_gate.py c` need not run again for that.
- **PLAN-movement:** one false "out of stars" stop in 1,200 runs (HHG2 planted, seed 5151). With marks [16, 58] on HHG2 the hunt nearly dried up (259 events in 600 s); I think the full map's round was waiting for a death elsewhere, not checked further.

## Left
Nothing of the step. `s6\` holds 2.6 GB, of which `corpus\work\sim\d_keep` (at least 1.4 GB) can go.

Commits: c6aae1ab, 7e23fa20, 4c9ccc20, a5810a97, be9a8342, 57fa06d9, 62cbcb43.
