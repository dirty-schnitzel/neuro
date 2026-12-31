# PLAN-simulator, step 1 (the world): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


STEP 1 OF PLAN-SIMULATOR: THE WORLD. Built, and gate rows (a) to (d) are all met. One row of (a) was outside its limit at first and passed on the extra seeds the plan prescribes. Branch `sim-build` is pushed and the tree is clean.

## What is built (`neuro/sim/`)
- `rules.py`: formulas and numbers with their line in game_rules.md; it imports nothing of ours.
- `luck.py`: one stream per mob and purpose, seeded by text, so it is the same in every process.
- `settings.py`: all of D2's fields. It round-trips through one JSON file, refuses unknown fields and impossible values by name, and `changed()` lists what is not the real game's.
- `events.py`: birth, cast, target, star, hit, kill, touch, buff, drink, landing, drop, death. "level" comes in step 5.
- `sheet.py`: a character's numbers with the buffs that are running. It refuses a profile that does not throw, with the reason.
- `world.py`: `key`, `run`, `state`, `events`, `reset(seed)`, `us()`, `body_now()`.
- `data/`: the mobs' legs, the casts a kill, and `everybody.json`.
- Added over the prototype: buffs cast in a run, the forced drops, flying mobs as today.
- The two switches, off by default: `mobs.hop` and `star_moments`.
- The world moves only on its grid, at its own events and at our keys. A read in between is answered by a copy of our body, so reading cannot change a run.

## Gate
**(a) The same world: met.**
- Command: `tools/sim/s1_gate.py run MODE CELL WORLD --first 0|2|4`, then `table`. Each repetition is 40 seeds x 2 worlds x 300 s per mode and cell, seeds paired.
- Three repetitions x 30 rows (kills, casts, targets, touches, hits): 1 of 90 rows is beyond 2.5 se. That is about what chance gives (1.1). Judged on the median of three, the largest |z| is 1.81 (L1 tape, touches).
- The one outside: AT4 tape, kills 16.86 -> 15.25 (-1.61 +- 0.63, z -2.55), repetition 1.
  - Repetitions 2 and 3: z +0.09 and -1.09.
  - The prescribed 80 more (`--first 6` and `8`, 160 runs): z +1.17 and +0.46.
  - All 400 runs: 16.13 -> 15.85 (z -0.89).
  - Only 40 tapes exist, so "more seeds" means other worlds for the same tapes.

All repetitions pooled, today -> new (z):

| Mode, cell | Runs | Kills | Casts | Targets | Touches | Hits |
|---|---|---|---|---|---|---|
| tape HHG2 | 240 | 9.64 -> 9.64 (0.0) | 159.4 -> 159.5 (+1.3) | 13.7 -> 14.1 (+0.7) | 10.3 -> 10.1 (-0.4) | 2.41 -> 2.53 (+0.9) |
| tape L1 | 240 | 33.2 -> 33.3 (+0.2) | 156.6 -> 156.7 (+1.1) | 35.5 -> 35.7 (+0.3) | 13.6 -> 12.7 (-1.9) | 3.28 -> 3.17 (-0.8) |
| tape AT4 | 400 | 16.1 -> 15.9 (-0.9) | 215.4 -> 215.5 (+0.7) | 33.4 -> 33.4 (-0.1) | 19.2 -> 18.6 (-1.2) | 4.61 -> 4.50 (-0.8) |
| player HHG2 | 240 | 11.9 -> 11.0 (-1.6) | 31.0 -> 28.5 (-1.5) | 16.3 -> 14.8 (-2.1) | 2.28 -> 2.00 (-1.3) | 0.55 -> 0.51 (-0.6) |
| player L1 | 240 | 21.0 -> 20.1 (-1.4) | 40.3 -> 38.9 (-1.1) | 29.6 -> 28.5 (-1.2) | 6.65 -> 6.33 (-1.3) | 1.45 -> 1.53 (+1.0) |
| player AT4 | 240 | 17.3 -> 17.3 (-0.1) | 49.7 -> 49.4 (-0.2) | 36.8 -> 36.6 (-0.2) | 9.09 -> 8.99 (-0.3) | 2.17 -> 2.23 (+0.3) |

- **Worth watching:** pooled touches are a little lower in all six rows, by 1 to 12 %, and none can be told from noise. The 1/60 s grid does not explain it. With the same luck at 5 ms and at 1/60 s (`s1_grid.py`, 240 runs a mode and cell), touches change by -0.30 +- 0.25 to +0.14 +- 0.15 a run, and no number moves by more than 2.1 se.
- min / sd / max of every row: `simulator-plan\s1\same.json`.

**(b) Speed: met.**
- Command: `s1_gate.py speed --pin --reps 7`, three times on a quiet PC (load 0.6-1.6 %). The keys are the real brain's, pressed at this world.

| ms of a core per simulated second | HHG2 | L1 | AT4 |
|---|---|---|---|
| World, median (the same in all three measurements) | 0.625 | 0.625 | 0.729 |
| min - max over 21 runs | 0.625-0.677 | 0.573-0.677 | 0.677-0.781 |
| Gate | 0.9 | 0.9 | 1.1 |
| State read 30 times a second (not gated) | 1.09-1.15 | 1.20 | 1.88-1.93 |

- Both switches on cost nothing measurable.
- `reset` takes 0.5 / 0.6 / 1.3 ms; the prototype took 0.1 / 0.2 / 0.3. The extra is the mobs' separate streams. It matters only to step 10.

**(c) The same seed, the same run: met.**
- Command: `s1_gate.py repeat`: 20 seeds x 3 cells x 3 settings (default, hop, moments) = 180 runs of 300 s with 367-759 events each, compared by digest.
- Run again 180 of 180; in another process 180 of 180; read 60 times a second 180 of 180; read 47.3 times a second 180 of 180.

**(d) Import tests: met.** Each layer is loaded in a fresh process, and the world also plays 2 s. Nothing loaded of Qt, cv2, torch, `neuro.keyboard`, `leonardo`, `card`, `motor` or `runtime`.

**Beside the gate** (`s1_more.py`, made-up player), what the prototype lacked, against today's: buffs in a run (40 seeds), forced drops (120), flying mobs on map 10005064 (200). No number is beyond 1.9 se. The first 40 drop seeds showed drops at z +2.5; over 120 it is +1.1.

## Tests
- `tests/test_sim_settings.py` and `tests/test_sim_world.py`: 87 passed. The whole suite was not run, as the prompt does not ask for it; no existing file was changed.
- **The tests were not written first.** I wrote the code, then the tests. Afterwards I planted faults (73 in all), and each of the 61 test functions was seen failing on at least one. Four tests were too weak or their fault did nothing; I strengthened three tests and replaced the faults that had no effect.
- Not ported, because they ask for the picture or the brain (step 3): the late picture, the camera, the hidden tag, a death told late, the marks.

## Not as the plan says
1. Two extra files: `events.py`, and a small `sheet.py` now instead of in step 4. The world may not import `track/facts` by D1, so somebody has to read the registry; step 4 extends it.
2. `Character.changes` (level, gear and so on) is refused until step 4. `delays.picture` and `player` are stored, but the world does not read them.
3. `luck.py` has no "draws of a tape" yet. `World(settings, luck=...)` takes a stand-in.
4. A buff's cooldown is kept, and a buff with no action of its own holds the body for one swing. Today's arena crashes on such buffs (Nimble Feet, Recovery). The swing's time is the brain's and the Motor's own assumption, not measured.
5. A buff ends at its own moment, today at the next look (up to 33 ms later).
6. **A slip against stop rule 9:** `neuro play` had been running since 10:23, and I noticed only at 10:36. By then I had run my tests and about 30 s of short jobs beside it. After that everything waited. The first batch was also stopped once for low memory and resumed.

## Faults and questions for later steps
- **For step 2, your decision:** the live profiles `Beeperz` and `JenkinsJob2` have no casts-a-kill entry in today's rules, so every mob takes them 2 casts. In the window Beeperz would need two throws on Line 1, where his recording needs one. Either play `recorded/Beeperz-2026-12-22`, or add one line to `"same as"` in `data/casts_a_kill.json`. I left it, as it would change a rule.
- Today's rule lets mobs with no walk picture (9 kinds, for example King Clang) walk about. Kept; for step 5.
- HP 532, MP 422 and the potions are the same for everybody (`everybody.json`), as today. Step 4 replaces them.
- Nothing found for the other plans.

## Left
Nothing of step 1. For step 3: `OnSim` in `s1_gate.py` already plays the real brain on this world and can serve as a sketch; I did not grade it.

## Commits
dab4c41 (rules, luck, settings, sheet, events), a06e5b8 (world), 5d97c64 and fb3b103 (the gate's tools). Outputs: `F:\dev\maple-corpus\work\simulator-plan\s1\`.
