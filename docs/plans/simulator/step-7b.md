# PLAN-simulator, 7b (the repair after the exam): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


REPAIR 7b: A TO D BUILT AND COMMITTED, E TO H READ. GATE: every row met.
- **Hunt a:** live 9,927 EXP an hour, forecast 10,142 = -2.1 % (15 % allowed).
- **Hunt b:** -24.3 % (not judged).
- **Blind hunt:** 5 of your 7 figures inside. Its EXP cannot be compared (part G).
- Nothing was refitted after a comparison, and no EXP was read before A to D were committed.
- **Not blind any more:** I used the files of hunts 1, 2, a and b for B and C. The exam's report now says so.

**A. THE HP METER (2ccb4d6e; `tools/sim/s7b_meter.py`)**
- One step for both stars, counted from when the game takes the key. Distance and swing do not matter.
- Measured on K4, N5, M2 (227 casts): median 0.484 s, quartiles 0.444 / 0.548. At 0-80 px it comes 0.07 s after the hit pose, at 320-450 px 0.37 s before it.
- Checked on nine others (403 casts on seven; K2 and H1 give no step): median 0.504 s, engine 0.498.
- No step on a killing cast: 785 of 794 and 3,741 of 3,752; engine 881 of 881.
- Two casts in the air at one mob each tell their own: 212 and 215 of 220.
- Built in one place (`World._tell`); game_rules F2; today's rule only in `old_rules.py`.

**B. CASTS WITH NO REACTION (f5e9e56f; `s7b_casts.py`, `s7b_band.py`, `s7b_sheet.py`)**

I looked at 48 random live casts and 24 of the user's by eye. No live picture contradicts its class. About half of the user's 24 were labelling errors: the cast had hit. In % of all casts:

| | hunt 1 | hunt 2 | hunt a | hunt b |
|---|---|---|---|---|
| live, no reaction | 9.6 | 7.9 | 14.5 | 11.2 |
| engine before / after B | - / 8.5 | - / 8.2 | 4.9 / 8.9 | 5.1 / 10.1 |
| live: nobody in the band | 2.3 | 3.1 | 2.5 | 2.9 |
| live: hidden by a floor | 2.6 | 1.4 | 3.1 | 1.5 |
| live: its body in that picture was outside | 0.3 | 0 | 0.8 | 1.6 |
| live: faced the wrong way | 0.3 | 0.5 | **4.3** | 0.8 |
| live: reaction not read, or another mob hit | 1.7 | 2.4 | 1.7 | 1.6 |
| live: no reason seen | 1.3 | 0.5 | 1.5 | 1.9 |

The rest: refused casts 0-0.7 %, mobs already dying 0-0.3 %, freshly born 0. Scenery and other players' mobs have no class of their own; a miss drawn by our star was never seen. Built:
1. **The mob's body is that of the picture it stands in,** down to that picture's bottom (v83 has it so). Hit 0-20 px inside the band's upper edge: 35 of 65 by the standing body, 84 of 91 by its picture's.
2. **A mob below us is not hit when a floor crosses the way from our hand (28 px up) to the top of its body** (hay on HHG2, trolley on Line 1).
   - 33 of 36 on eleven recordings. Two halves asked apart give the same two numbers. v83: NOT FOUND.
   - Fresh casts on Perion 4 of 4, the live hunts 44 of 53. The idea came partly from the live hunts, so only Perion is a clean check, and it is small.
3. **One meter step in 16 is never read** (look.py): 6.3 % of 1,182 casts on nine recordings, live 25 of 403.

**C. FAILED MOVES (6e88c954, 31190f28; `s7b_moves.py`)**

14 live failures: 4 a mob's hit, 5 a landing 4-10 px off, 3 ropes missed standing, 1 a rope missed 10 px short, 1 the bot's model of its body wrong. The engine's body was the bot's own model, so it could not fail. Built from eleven recordings:
- a movement key acts at the game's next 30 ms step (3,185 jumps, evenly +-15 ms)
- a drop leaves the floor one step later than a jump (570 drops, 27 ms) and a walk goes on for it
- in a drop with a walk key down we drift 9.1 px/s (n 41, 8.1-10.9; with no key 0.0, n 23)

`nav/body.py` is unchanged. Recorded tapes keep their own key delay. Failures in 10 minutes in the forecasts: a 2.0 (live 3.4), b 1.5 (live 4.5); before 0.67 and 0.

**D. THE NAME TAG (b1d9cb93; `s7b_tag.py`; no GPU job)**
- Five maps: Line 1, Transfer Area, **The Murky Swamp II (both recordings)**, Ant Tunnel IV, HHG2. No place on 0.27-1.59 % of looks. A typical hole is 0.1 s; one in the Swamp lasted 15.6 s.
- The bot in the engine: 0.33 / 0.38 / 0.73 % (Line 1 / HHG2 / Swamp).
- A config with `hidden` gets the new reader; older hunts keep the old one.

**THE GATE**
1. Meter: MET (0.006 s off, 0.05 allowed; 100 %, 98 asked).
2. Parts 1-4: no met row lost.
   - Damage as before.
   - Throws 8 of 9: REF .975, K1 .970, K4 .901, M1 .960, M2 .934, N5 .976, **JJ2 .876 outside**, H2 .935, H1 .972.
   - Moves 1.050 (1.050 / 1.040 / 1.063).
   - Supply unchanged: K1 .890 and REF .888 missed as before, N5 1.080.
3. The same run: 180 of 180 all four ways; `s6_gate b` 10 of 10.
4. World 0.625 / 0.521 / 0.833 ms (0.81 / 0.81 / 0.95). Speed, s of a core over three rounds, engine | today: HHG2 23.1, 22.4, 24.7 | 27.9, 26.5, 30.3; L1 23.2, 26.3, 25.2 | 29.7, 29.6, 32.2; AT4 26.3, 28.4, 25.3 | 41.4, 45.7, 41.5. Load 0.2-0.6.

**F AND H. LIVE | BEFORE | AFTER** (* = outside the runs' 5-95 %; NOT BLIND; all 19 figures: `s7b\before_after.txt`)

| | hunt 1 | hunt 2 | hunt a | hunt b |
|---|---|---|---|---|
| EXP an hour | 9,556 / 9,318 / 9,847 | 8,924 / 8,870 / 9,338 | 9,927 / 9,778 / 10,136 | 29,871 / 37,381* / 39,481* |
| live against forecast | +2.5 -> **-3.0 %** | +0.6 -> **-4.4 %** | +1.5 -> **-2.1 %** | -20.5 -> **-24.3 %** |
| kills a minute | 14.0 / 13.4 / 14.1 | 12.3 / 12.6 / 13.6* | 15.0 / 14.0* / 14.5 | 18.8 / 22.3* / 23.5* |
| casts a kill | 2.24 / 2.35 / 2.13 | 2.28 / 2.35 / 2.16* | 2.21 / 2.31 / 2.15 | 1.65 / 1.51* / 1.33* |
| floor changes a minute | 12.0 / 12.5 / 13.7 | 11.1 / 13.2* / 13.9* | 15.6 / 14.1 / 15.4 | 16.5 / 16.9 / 18.6* |
| long-floor changes | 4.3 / 4.5 / 4.7 | 4.8 / 4.7 / 5.0 | 4.6 / 5.9* / 6.1* | 7.5 / 9.3* / 10.3* |
| kills a visit | 2.8 / 2.5 / 2.7 | 2.3 / 2.3 / 2.4 | 2.8 / 2.1* / 2.1* | 1.7 / 1.8 / 1.7 |
| visit, s | 8.1 / 8.3 / 7.5 | 6.2 / 7.8 / 6.9 | 7.0 / 6.1 / 5.6 | 4.0 / 3.7 / 3.2* |
| failed moves | 5 / 10 / 11 | 9 / 12 / 13 | 3.4 / 0.7* / 2.0 | 4.5 / 0* / 1.5* |
| walking at the last kill | .30 / .20* / .31 | .60 / .32* / .59 | .68 / .44* / .70 | .66 / .53* / .71 |
| still there 1 s later | .10 / .41* / .13 | .06 / .19* / .08 | .05 / .08 / .03 | .06 / .08 / .04 |
| pauses | 4.0 / 2.9* / 3.1* | 2.9 / 2.6 / 2.9 | 2.9 / 2.2* / 2.4 | 2.2 / 2.3 / 2.8* |
| casts that hit nothing, % | 21 / 26* / 21 | 25 / 27 / 23 | 27 / 25 / 22* | 34 / 32 / 22* |
| ... nobody in the box, % | 11 / 22* / 12 | 17 / 23* / 13* | 13 / 20* / 12 | 23 / 26* / 13* |

Of the ten, inside before -> after: 7 -> 9, 7 -> 7, 4 -> 8, 5 -> 3. Repetitions: a 10,142 / 10,192 / 10,082; b 39,481 / 39,649 / 39,439.

**G. THE BLIND READING** (settings committed ecfd03e0; brain 6b4f6a21, two marked floors, level 35, the formula's 33 mobs)

Main hunt, 17.4 min, 96 runs:

| Your seven figures | live | forecast [5-95 %] | |
|---|---|---|---|
| casts a kill | 2.19 | 2.24 [2.02-2.46] | in |
| casts that hit nothing, % | 15.7 | 16.6 [8-26] | in |
| nobody in the box, % | 8.6 | 9.3 [4-17] | in |
| failed moves in 10 minutes | 1.73 | 0 [0-1.15] | **OUT** |
| walking at the last kill | .50 | .46 [.22-.68] | in |
| still there 1 s later | .15 | .10 [0-.30] | in |
| pauses a minute | 2.9 | 5.7 [4.1-6.7] | **OUT** |

- The ranges are wide: a forecast run has only about 29 kills.
- **EXP 51,922 live against 4,239 forecast; 20.8 kills a minute against 1.7.** In the engine a man alone runs his two floors dry after one to two minutes: a dead mob comes back anywhere on the map, and the marks hold 10 of 64 points.
- Live, 16 deaths a minute were seen on those floors. With random points that means about 100 a minute over the whole map, so the 3-10 a minute of others counted before is only what was in view. This is my estimate, not measured.
- Pieces, EXP live / forecast: 52,697 / 27,927; 40,595 / 24,955; 66,180 / 24,373; the whole map for 4.1 min 58,154 / 48,986 (+19 %).

**UNEXPLAINED**
- The engine shows hunt a's facing fault in 0.5 % of casts, live 4.3 %. That is most of what its dry casts still lack.
- Three ropes missed standing: every hold with the rope 11-16 px behind at the key failed (3 of 3). Too few to build on.
- Drops land 8-9 px past the foretold place in the engine, live 6-7 px.
- Hunt a: long-floor changes, kills a visit, and hits a minute (3.5 against 2.35). Hunt 2: kills +11 %.
- Hunt b: how much is other players cannot be told.

**FOR OTHER PLANS**
- PLAN-movement / utility: the brain aims at mobs hidden by a floor and by the standing body (2-3 % of its casts).
- `nav/body.py` lacks the drop's late step and the drift: 4 of 14 failed moves landed off a narrow floor so.
- `hold` counts on ropes already behind us.

**TESTS.** All simulator tests green in parts. Each new rule's test was seen failing by an assertion or a planted fault. Two rows of `test_sim_true.py` were red after your e2e4d72d (the swamp gate and its potions); I changed them (aad1613c). Nothing on the do-not-touch list changed.

**SLIPS**
- The first E run's "moves" was invalid: my new body class began every free window on the map's first floor. The ratio still said 1.008 and "MET"; the absolute 0.08 (normal 0.6) showed it. Mended with a test (e06aa34e) and run again. Commits 6e88c954 to 1 before that one have the fault.
- The drift first made AT4 11 times slower; the world gate caught it (31190f28).
- The main blind forecast was cut from 3 to 2 repetitions before reading. The commit's reason ("two minutes a run") is wrong; it is under one.
- Before the forecast I had seen commit subjects of `movement-build` (a false stop) and the pieces' starting EXP.
- `sed -i` a few times, once on `look.py`; diffs checked.

**LEFT.** The user's 15 minutes; the Swamp hunt (its entry is yours; the tag's holes for that map are in). `exam\trees` and old forecasts may be deleted (1 GB).

**FILES**
- Sheets: `F:\dev\maple-corpus\work\simulator-plan\s7b\sheets\` a_all_0-2, b_all_0-2, tapes_0-2 (.png).
- Reports: `F:\dev\maple-corpus\work\sim\exam\reports\` 20261227_123358 (parts 1-4), 124621 (moves), 131553 (blind), 132539 (whole).

**COMMITS (pushed):** 2ccb4d6e, f5e9e56f, 6e88c954, b1d9cb93, 31190f28, 320951fe, ecfd03e0, e06aa34e, 1f1c475d, aad1613c.
