# PLAN-simulator, step 4 (the character): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


STEP 4 OF PLAN-SIMULATOR: THE CHARACTER. Built. Gate rows (a), (b) and (d) are met, (c) is reported, the speed gate is met, and the first job reached its aim. Nothing was loosened or refitted. `sim-build` is pushed and the tree is clean; my last commit is 0cdfae1f. Outputs are in `simulator-plan\s4\`.

## First job: the touches (6c873618)
While a mob is near, a contact is looked for every 5 ms (`rules.CONTACT_S`), as in today's simulator. Everything else stays on the 1/60 s grid.

`s3_gate.py runs CELL new --rep 0|1|2`, then `a`, on step 3's seeds against today's stored runs (120 runs a cell and engine, z in brackets):

| | Kills | Casts | Targets | Touches | Hits |
|---|---|---|---|---|---|
| HHG2 | 72.9 -> 73.6 (+1.0) | +0.7 | +0.5 | 42.0 -> 42.8 (+0.9) | +0.4 |
| L1 | 118.3 -> 120.1 (+1.8) | +1.2 | +2.1 | 18.6 -> 17.9 (-1.2) | -0.4 |
| AT4 | 97.1 -> 96.6 (-0.4) | -0.3 | +0.2 | 50.1 -> 49.1 (-1.0) | -0.7 |

- **Three cells together:** touches 110.8 -> 109.9 a run, z -0.6 (it was -3.9). None of the 45 rows of single repetitions is beyond 2.5 se.
- **Cost** (`s1_gate.py speed --pin`): 0.625 / 0.573 / 0.885 ms a simulated second (limits 0.9 / 0.9 / 1.1).
- **Same seed** (`s1_gate.py repeat`): 180 of 180, all four ways. The stored digests are made anew.
- Step 3's earlier runs are in `s3\before_contacts`.

## What is built
- **`assets/mcw/equips.json`** (379 KB, numbers and names): 4,014 equips, 11 stars, 50 potions. It comes from the new `export_equips.ps1` and `assets build`. A full rebuild gave every other asset byte for byte, apart from `manifest.json` and `changes.txt`; I kept the old `changes.txt`.
- **Profiles:** `level` in `[character]`, and new tables `[points]`, `[gear]`, `[potions]`, `[look]`. All old values were compared and are unchanged. Files without the tables load as before.
- **`sheet.py` and `rules.py`:** everything is calculated with meowdb's formulas. That covers two stars a cast (each its own damage, critical and hit or MISS), `fixedDamage`, death at the second star, touch chance and damage, HP and MP, potions by their items, and stars as stacks.
- **`Character.changes` works** for level, points, weapon, gear, stars, skills and potions.
- **Removed:** `casts_a_kill.json`, `everybody.json`, `looks.json`.
- **Picture checked by eye:** `s4\numbers_AT4.png` shows 179 in red and a critical 220 over it.

**The old rules are kept as a stand-in, not a second path.** `tools/sim/old_rules.py` is a character object given to `World(settings, sheet=...)`. In 45 runs it gave the same events as the engine before step 4 (43 exactly, 2 differing in the last float digit). It reads `tests/world/blows.json`, so it goes with step 11. To hold the engine against today's: `s3_gate.py runs CELL old`, then `a old`.

## Gate
**(a) `s4_gate.py a`; also `tests/test_sim_sheet.py` on `tests/data/sim_seen.json`** (7,180 stars, 3,222 kills). November is read with the damage table from before the patch.
- **Mean hit, 17 kinds with 50 hits or more:** all within 4 %, from -1.8 to +2.7 %.
  - Beeperz: REF -0.7 and -1.8, K1 -0.5, K4 -0.4 and +0.6, November -1.8 to +0.3.
  - JenkinsJob2: +0.8 to +1.7.
  - Neuralz: +0.3 to +2.7.
- **Criticals, seen [95 % interval] / calculated:**
  - Beeperz 7.0 % [6.4-7.7] / 7.0.
  - JenkinsJob2 5.1 % [3.7-6.9] / 5.0.
  - Neuralz 4.3 % [2.9-6.3] / 5.0.
- **Casts a kill, 12 kinds with 30 kills or more:** -1.0 to +3.8 % (gate 10 %). Not gated: JenkinsJob2's Red Snail, 22 kills, +17 %.

**(b) `s4_gate.py b`**
- **Damage of a hit:** 468 of 470 hits (99.6 %) are inside the calculated least and most, over 23 pairs.
- **Chance of a hit:** 10 of 10 pairs with 30 touches or more are inside their interval. The nearest to its edge is Beeperz at 34 against kind 19: 55.7 % [48-63], calculated 48.4.
- **HP and MP:** exact at all five levels.

**What the graded numbers rest on:** meowdb's formulas, the user's points and gear, the client's numbers. The planner chose two things while looking at these same recordings: rounding to the nearest whole number, and Claw Mastery's `x` as Attack Power. The stars were named by likelihood first and confirmed by the user afterwards.

**(c) `s4_gate.py runs`, then `c`:** 24 seeds x 300 s a cell. Change against the old rules, +- 1 se:

| | Kills/h | EXP/h | Touches a kill | Hits a kill | Casts a kill | HP lost a minute |
|---|---|---|---|---|---|---|
| HHG2, old | 899 | 10,469 | 0.597 | 0.150 | 2.13 | 49 |
| damage only | +0.7 +- 2.3 % | +2.2 +- 2.3 | -9.3 +- 4.4 | -7.6 | -2.8 | -3 |
| touches only | -1.6 | -0.1 | -5.6 | +69 | +0.4 | +146 |
| both | +2.6 | +4.2 +- 2.4 | -9.5 +- 3.7 | +64 | -5.2 +- 1.5 | +156 |
| L1, old | 1,458 | 40,824 | 0.145 | 0.034 | 1.25 | 57 |
| damage only | +0.2 +- 2.0 | +0.2 | -4.1 | -1.5 | -3.7 +- 1.3 | -1 |
| touches only | +1.4 | +1.4 | -1.7 | -1.0 | -0.5 | -20 |
| both | +0.7 | +0.7 +- 1.6 | +1.1 | +4.1 | -1.8 | -17 |
| AT4, old | 1,151 | 48,905 | 0.506 | 0.126 | 2.20 | 320 |
| damage only | +3.0 +- 2.2 | +3.1 | +3.9 | +3.2 | -0.6 | +6 |
| touches only | -0.6 | -0.5 | -3.0 | +105 | +0.1 | +85 |
| both | +0.8 | +0.8 +- 2.2 | -0.7 | +109 | -0.2 | +91 |

- Kills and EXP move by less than 2 se everywhere. What changes is how often a touch hurts.
- Nobody died. The sd, least and most of each row are printed by `s4_gate.py c` (mean, sd, min and max also in `s4\c.json`).

**(d) Tests:** 15 cases of "this change moves these numbers and no others", plus which way each moves.

**Speed, `s4_gate.py speed`:** seconds of a core for 900 s, turn about, load at most 6 %.

| | Today | New | Medians |
|---|---|---|---|
| HHG2 | 23.34, 23.28, 23.33 | 18.70, 18.66, 18.42 | 23.3 -> 18.7 |
| L1 | 24.70, 24.67, 24.83 | 19.11, 19.17, 19.08 | 24.7 -> 19.1 |
| AT4 | 34.67, 34.53, 34.69 | 22.28, 22.23, 22.12 | 34.7 -> 22.2 |

**Earlier gates again, with the calculated character:**
- The world alone costs 0.833 / 0.521 / 0.781 ms; HHG2 was measured at a load of 20-80 %.
- The same seed repeats 180 of 180.
- Step 2's six frames give the identical result file.

## Tests
- **Whole suite once, in parts:** 136 files, 2,455 passed, 2 failed.
- Both failures are in `test_window.py`, a live-runner timing test, while the PC was loaded. It then passed 17 of 17 four times alone. One of the two also failed on the copy without step 4's changes under the same load.
- `bot speed`: tick 17.0 ms (step 3: 19.7).
- After the suite I changed only the `Release` event (its star id became required) and `s2_gate.py`. I re-ran the world, sheet and draw tests: green.
- **Seen failing:** the tests for contacts, equips and profiles were seen failing first, except the profile ones, which I never ran before their code. Most sheet and world tests came after the code, so I planted 46 faults in copies: 43 were seen at once, three only after I sharpened a test.

## Not as the plan says
1. `level` sits in `[character]`. `[potions]` is an extra table.
2. `World` and `Run` take an optional ready-made sheet (the stand-in's seam).
3. A passive the file does not name gets the level the client asks for before another skill he has, and is marked. This gives Neuralz Nimble Body 3.
4. Stars that miss are calculated. The formula foretells no miss against any recorded kind, so misses and the level gap rest on meowdb's word only.
5. The last stack of stars never ends until step 5. 200 potions a key is a setting, not a game rule.
6. The HHG2 cell plays the live Neuralz, who is now level 15; the recording is level 14.
7. I added what was checked to `docs/game_rules.md` (B1, F4, I).

## NOT FOUND, written in the files
- **JenkinsJob2 12-11 and 12-12:** which stars; how he looked.
- **Neuralz 12-19:** what he wore, which potions, how he looked.
- **Beeperz 11-26:** how he looked. His Claw Mastery stays "?" because existing values may not change; the user says 8.
- **JenkinsJob2 now:** his level since 12-18 (15 is used).
- **Beeperz's +200 MP item:** Blue Potion or Salad (the same number).
- The simulator refuses the first two until the changes say what is missing.

## Slips
- For a while I ran test files beside four batch workers, so more than four processes.
- A first round of planted faults shared one copy between workers. I threw it away and repeated it with a copy each.
- I made one docstring edit, the profile tables and some added tests with small scripts instead of the editor.
- I first wrote Beeperz's LUK at level 33 as 148; it is 152. That wrong value was in one comment of commit 1a5df92f and is corrected in c45dc252.
- `s2_gate.py` was broken by my change until 0cdfae1f.

## For later steps
- **Step 5:** stars running out; HP and MP coming back. On AT4 he now loses about 610 HP a minute.
- **Step 8:** only the three characters' own items have pictures. Other gear counts but is not drawn, and is listed in `look_of(...)["not shown"]`; `export_look.ps1 -Ids` adds pictures. What he cannot wear yet is in `sheet.marks` and in `simulated.json`.

## Left
Nothing of step 4.

## Commits
6c873618, af965ea9, 1a5df92f, c45dc252, 502c0bbb, b2642cc4, 1775a804, 0cdfae1f
