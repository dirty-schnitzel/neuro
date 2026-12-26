# PLAN-simulator, step 2 (the window you can play): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


STEP 2 OF PLAN-SIMULATOR: THE WINDOW YOU CAN PLAY. Built. Gate rows (b), (c) and (d) are met. In row (a) the pixel numbers are met on all six frames, but by the letter it is missed on one body: 48 of 49 stand at offset 0, one mob is 1 px off. That one is your decision. Branch `sim-build` is pushed, the tree is clean, last commit 5c31654.

## What is built
- **Your small job:** `"same as"` for Beeperz and JenkinsJob2, with a test seen failing first (76e0056).
- **`neuro/sim/draw/`**
  - `build.py`: export -> `assets/look`.
  - `figure.py`: a character put together from the client's parts.
  - `show.py`: the camera, and what is on show from the events. The picture of a moment is the same at any picture rate, which step 9 needs.
  - `art.py`, `paint.py`: QPainter on a QImage; the word SIMULATION is always drawn last.
- **`neuro/sim/players/keys.py`:** the user's keys from the profile.
- **`neuro/sim/app/`:** menu, session with its log, window. The log holds the settings, every key at its exact time and every event; played again it gives the same events (tested).
- **Commands:** `python -m neuro sim`; `python -m neuro assets look` (after `tools/cwdata/export_look.ps1`; 10 s, 14 MB, not in git).
- **For the user:** how to start and play, with the Sticky Keys warning, is `python -m neuro sim --help`.
- **World additions, all told, no rule changed:**
  - events `act`, `release`, `back`; the place in `star` and `touch`
  - in State, what we and each mob do and since when, which way a mob looks, our last hit, buff cooldowns
  - a switch `again_s`, off by default: a death in the window, 5 s, then the first floor with everything full (the user's accepted answer)
  - Check: 40 runs give the old events exactly, and so do step 1's three stored runs with the brain's keys.

## Gate
**(a) Six frames.** `tools/sim/s2_gate.py choose`, then `compare`. The rule for the three new frames was committed (dc2e65e) before any was looked at: one a map, the middle cast with a target, 0.60 s after its key, three mobs or more in view.

| Frame | Median | Off by more than 24 (gate 2.5 %) | Bodies at offset 0 |
|---|---|---|---|
| L1 K1 cast 177 / 131 / 176 (used before) | 0 / 0 / 0 | 0.88 / 1.36 / 0.94 % | 9/9, 12/12, 8/8 |
| L1 K1 cast 358, new | 0 | 0.91 % | 6/6 |
| AT4 K4 cast 525, new | 0 | 1.85 % | 3/4 |
| HHG2 N5 cast 174, new | 0 | 1.29 % | 10/10 |

- **The miss:** AT4, mob 558, walking up a slope, best fit (0, -1). The replay stores whole pixels. At any x between -697 and -696 the floor's line is at -14.6 to -15.3, so the true row can be the one above the stored one. I take it for the replay's rounding, not our drawing. A coin and a drop also cover part of it.
- **The table is not the first run.** I changed three things after seeing results:
  1. *Our feet.* The first run had Neuralz 2 px off sideways. The prototype's "1 px left and up" came from how Beeperz's name tag was cut out. Feet now stand on the floor's line, under the middle of the name plate. This was checked on 48 frames and 3 crops outside the gate (`s2_place.py`).
  2. *The card's filter.* K1's window began at an odd desktop column (511, in its `frames.jsonl`). The prototype took 0, and that alone made its median of 3 levels.
  3. *HHG2's clouds* were one row off; they now use the rounding `neuro/scene.py` had already measured.
- **Fresh check:** six more frames by the same rule at a quarter and three quarters of each capture, chosen after change 1. Median 0 on all, 0.58-1.96 %, 55 of 56 bodies at 0; the other is 88 % covered and fits at 0 on what is free. Changes 2 and 3 came after I had seen these too.
- **Fitted on the frame, not in the replay:** the poses and the clouds' place, as in the prototype. Another player (AT4), the pet and drops count as differences.
- **Sheets for the user** in `F:\dev\maple-corpus\work\simulator-plan\s2\`: `sheet.png` (the six: game, ours, difference), `sheet_more.png`, each at full size as `sheet_<n>.png`.

**(b) Drawing: met.** `s2_gate.py draw --pin`, three times on a quiet PC, 1,200 pictures a map, 40 mobs and 10 numbers:

| | L1 | AT4 | HHG2 | Gate |
|---|---|---|---|---|
| p50 ms | 1.44-1.45 | 1.87-1.89 | 1.61-1.66 | 2.5 |
| p99 ms | 2.01-2.11 | 2.41-2.64 | 2.08-2.42 | 8 |
| max ms | 3.6 | 7.5 | 3.9 | |

As played p50 is 1.2-1.7. No torch and no OpenGL is loaded.

**(c) Window off screen: met.** `s2_gate.py window --pin`, three times, 3,600 pictures a map at 60 a second, 288 posted keys, the menu open on 360 pictures: p50 1.6-2.1, p99 2.8-3.9, max 5.4 ms. 0 of 32,400 over 12 ms.

**(d) Met, as tests:** SIMULATION in every picture (played, menu, paused, warning, dead); `python -m neuro sim` in a fresh process loads no `neuro.keyboard`, `leonardo`, `card`, `motor`, `runtime`, `forward` or serial; `profiles/` unchanged after every menu item.

**World speed again** (step 1 (b), three measurements, load about 11 %, not fully quiet): 0.68-0.73 / 0.68-0.73 / 0.78-0.89 ms (gate 0.9 / 0.9 / 1.1). Step 1 had 0.625 / 0.625 / 0.729; part of the rise is the additions, part the load.

## Tests
- The simulator's four files: 161 passed. With gamedata, forward and dash_play: 232 passed. The whole suite was not run.
- Tests were written before the code. Most first failed only because the modules did not exist, so I planted about 85 faults in copies of the tree. Every new test function was seen failing on an assertion; 8 faults were missed at first, and I strengthened those tests.

## Not as the plan says
- **No numbers over mobs we hit:** the world calculates no damage until step 4, so none is made up. The picture draws them as soon as `Star.number` is set. Hits on us and MISS are shown. The user saw numbers in the prototype.
- **Also missing against the prototype:** the punch and the plain throw. Dark Sight and the plain throw say so when pressed.
- **Until step 4:** looks and stars are in `data/looks.json`. HP 532 and MP 422 are everybody's.
- **`draw/` loads OpenCV** to read pictures.
- Never shown on a lit screen: how evenly pictures arrive is for the sitting.

## Slips
- One of my commands left an empty file `runs\.x` in the main folder; I removed it at once.
- I looked for a bot before the export, the measurements and several times between, but not right before each batch of planted faults. None was running at any look.
- I made many edits with small checked replace scripts, which CLAUDE.md advises against.

## For others
- **The tracker:** its place of us depends on how the name tag was cut: x is +0.5 px (Beeperz), -0.5 (Neuralz), -1 (JenkinsJob2) off; y is 1, 1 and 2 px under the floor's line.
- **Step 8:** backgrounds of types 5-7, added ones (Ellinia) and animated ones are drawn still and plain. Other maps need `assets look <id>`.
- **Step 9:** use `Show` and `Painter` as the window does.
- **CLAUDE.md** needs lines for `neuro sim` and `assets look`; `assets/README.md` has them.

## Left
Your decision on row (a)'s one mob. Nothing else of step 2.

## Commits
76e0056, 2c625b0, b6e0dc9, bff8804, dc2e65e, 3a56da8, 20ae653, 6125aa0, dc887c6, 4dc6f84, 5437bc2, 5c31654
