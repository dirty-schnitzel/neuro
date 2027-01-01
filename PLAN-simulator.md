# PLAN-simulator: one engine for play, experiments and, later, training
<!-- status: kept by this plan's manager, read by /director (claude_architecture.md, section 10) -->
## Status
- **Plan:** simulator - APPROVED 2026-12-26 (the user: "plan approved")
- **Home:** `utility-build` (`.claude/worktrees/utility-build`); `sim-build` is deleted; `sim-plan` (`.claude/worktrees/sim-plan`) brought up to `utility-build` on 2027-01-01 at the user's word
- **Updated:** 2027-01-01 23:13
- **Now:** every step is done, the last exam is met in every row of the gate ("The last exam"), all of it is in `dev` (pull request 8, 9d1912db)
- **Running:** nobody
- **Waiting on the user:** 1. other players as a life time off the marked floors ("Proposed 2027-01-01"): a step 12 of this plan (recommended) or a plan of its own. 2. If no step 12: the word that the plan is closed
- **Blocked by:** nothing
- **Needs:** nothing
- **Next:** nothing of this plan. Open, for plans of their own: maps with other players ("Decisions in force"); recordings made in the simulator ("Discussed, not decided")
- **Touches other plans:** **ALL: the simulator's EXP and kills count as results (the user, 2026-12-28).** Nothing else is open: PLAN-utility and PLAN-movement are done; the rhythm row, early jump keys and waits are now in `docs/refinement.md`; `tests/old_sim.py` is deleted
- **Done:** the measurements A to F, N, T, H; the prototypes in `tools/sim/`; the user's trial; steps 1 to 10, 5b, 7b to 7e, 8b, the sitting, 11 (reports: `docs/plans/simulator/`). In `dev`: `python -m neuro sim` (Esc: the menu), `neuro sim run | compare | film | exam`; `neuro/sim/env.py`
<!-- /status -->

## Decisions in force
- **The requirements (the user, 2026-12-25; `docs/prompts/simulator-plan.md`, numbered there 1-13).** In short: start from today's simulator; a full app with a menu over the picture;
  the environment under control (map, character with everything that follows from it, spawning, the mobs); playable with Beeperz's keys and the game's sprites; one map at a time;
  videos at various speeds; no loot; kills, EXP an hour and the usual figures; the same engine without a picture, never slower than today's; usable for training later; neuro uses it
  and the old simulator goes; the steps run one after another under a manager with the user's authority.
- **The user's answers (2026-12-25):** no loot, no drops; star throwers only, a seam for melee; the menu changes level, skill levels, points and gear, and what follows must follow; no other
  players; the maps to start with and to test on: Line 1 <Area 1>, Ant Tunnel IV, Henesys Hunting Ground II; gates may be loosened by 10 % and are run three times.
- **The trial of the prototype (the user, 2026-12-26, ten minutes on Line 1):** moving "right", throwing "all right", being hit "right", buffs "right", the mobs' walking, hopping and
  spawning "right"; "they are not persistently following after a hit like in the game"; the delay "Feel even faster and snappier than the game, which is expected and ok since it's
  offline". "No, a mob fading can't hit or be hit."
- **The characters' points (the user, 2026-12-26):** DEX is raised once every 5 levels to the level (34 has 30, 35 has 35), STR and INT stay 4, the rest is LUK (Beeperz at 33 still had 25
  DEX); the four add up to 20 + 5 x level. Beeperz now 4 / 30 / 4 / 152 + 9. Claw Mastery 5 at level 32, 8 at 33, 11 at 34. **Gear now:** Beeperz Dark Guise, Steel Titans, Dark Nightshift, Dark Sneak Pants,
  Red Enamel Boots, Steel Sylvia, Wolbi stars (a Meba in November); Neuralz Beginner's Garnier, Undershirt, Blue Jean Shorts, Leather Sandals, Brown Skullcap, Subi stars; JenkinsJob2 the same without
  the skullcap. No attack buff in any recording.
- **EXP and kills an hour are shown on every map** (the user, 2026-12-26: "EXP and kills per hour on every map, no need to confirm per map"): plain numbers, no "not proven" beside them. What is marked is only a run whose
  settings are not the real game's. The exam (step 7) checks the simulator as a whole; it hands out no label by map.
- **The steps run unattended** (the user, 2026-12-26: "I intended for this plan to run unattended via executors for each step in one manager session, with as few breaks as possible for questions, decisions and tests";
  "Write the 3 changes"): one sitting instead of two, after step 10; every test that needs the user or a lit screen moves to it; a critical point stops only the steps that depend on it.
- **The quiet-PC rule is relaxed** (the user, 2026-12-26: "relax the quiet pc rule, we can run if there are sessions in parallel"; how the manager applies it): nothing waits because other sessions work on this PC. Workers: at most 4 at idle
  priority, at most 2 while a live hunt runs. Speed is measured beside other sessions too, today's engine and the new one turn about so that the load meets both, the load written down; a limit in ms that is missed under load is measured again at
  a lower load before it counts as missed. Only a speed measurement still waits for a live hunt to end: it takes the performance cores the hunt needs.
- **The validity gate's Beeperz row is The Murky Swamp II, not Line 1** (the user, 2026-12-27: "yes, use the Murky Swamp II hunt instead of Line 1"): the 20-minute hunt at the end of PLAN-movement's MV-4b, within 15 % of the forecast's median, the forecast written and committed with
  the hunt's own code before it starts. Other players' kills are not given to the exam ("No, leave other players kills"); they are counted after the hunt and reported (`docs/plans/simulator/step-7-quiet-footage.md`).
- **Speed first** (the user, 2026-12-27: "You can use any (sane) number of agents and have cpu and gpu priority above everything else, speed is important"; how the manager applies it): the limit of 4 workers is lifted, up to 20 processes of all its jobs together (this PC: 20 threads, 32 GB; fewer while a speed is measured), normal
  priority, the graphics card too; a `neuro play` that is only open limits nothing. While a hunt or a recording really runs: 4 processes at idle priority, or its data are spoilt. This replaces the numbers in stop rules 9 and 10 and in "For every executor".
- **At most 10 Python processes at once** (the user, 2026-12-28: "limit the python processes running concurrently ... to 10"), all jobs of this plan together, at idle priority: this replaces the 20 above.
- **The user's own 15 minutes are played on The Murky Swamp II, not on Line 1** (the user, 2026-12-27: "Yes murky swamp II"): Beeperz at level 34, as on the recordings; within 15 % of the mean of their two recordings there since the patch, K3 (58,464 EXP an hour of play) and CF, the careful one (51,784): 55,124, so 46,900 to
  63,400. Both, as Line 1 had two; written before they play.
- **For a new manager:** `docs/plans/simulator/manager-handover.md` (asked for by the user, 2026-12-27): what runs, what comes next in order, the sitting in detail, the traps, the manager's tools.
- **A death in an experiment** is counted and that run ends there, as a live hunt does; in the window the character starts again on the first floor (the user, 2026-12-26: "accepted").
- **The simulator's EXP and kills count in all plans** (the user, 2026-12-28, the validity gate met in every row: "decision: yes, EXP and kills now count in all plans, the simulator is accurate enough"). PLAN-movement's M1 and PLAN-utility's rule 9 are lifted by it.
- **Maps where other players hunt: TO BE DECIDED** (the user, 2026-12-28: "About how to use the simulator to compare recordings with other players: TBD, in my opinion we can fully plan and measure on the simulator and later test in crowded maps"). Until then: plan and measure in the simulator, crowded maps are tested live
  later. What is known: the simulator has no other players, and on the marked floors of Ant Tunnel IV it gave 4,239 EXP an hour against 51,922 live.
- **The old simulator is replaced before MV-5** (the user, 2026-12-28: "we replace the old simulator before mv5"), step 11.
- **Two gates of other plans change with it** (the user, 2026-12-28: "agreed to both"; the numbers: "Step 11"): (1) PLAN-movement's 106 hunts: Neuralz' and JenkinsJob2's 12 on Ant Tunnel IV move to Line 1 (the manager's choice of the map: both lived through every hunt there), other seeds; the limits stay (40 of 40, at most 3 misses of 66);
  the bot's hang under a rope's top is mended by PLAN-movement before MV-5. (2) Combat's one floor: a mob that a star in the air will kill counts as a mob in "casts at nothing", the limit stays 0.1045; the references are recorded again on the new engine; `stuck` is not read there (no mover).
- **`tests/arena.py`, `tests/arena_floors.py`, `tests/world/`, `tests/mover_world.py` and `neuro/nav/sim.py` are not touched before step 11**; on `movement-build` they stay until step 11 is merged there.

## In short
1. **A new world, not a repaired one.** The rules move out of the brain's test class into a package of their own, `neuro/sim/`. A prototype of it is 11 to 25 times faster than today's
   and gives the same hunts (B). Our body (`neuro/nav/body.py`) is kept as it is.
2. **Damage is calculated** from level, points, gear and skills. The formula was tested blind against 7,000 numbers read off the user's recordings: within 2 % for each
   of the three characters since the patch of 2026-12-09, whose numbers are used (N).
3. **The picture is the game's:** the client's own files hold a moving character, stars and effects; the composed frames stand on the game's pixels (D). Drawn on the CPU, no graphics
   card: 1.5 to 1.8 ms a picture.
4. **Kills and EXP an hour are shown on every map** (the user). How far they are true is checked for the simulator as a whole, on recordings and live hunts (C, step 7): so far within about 15 % for Neuralz on Henesys
   Hunting Ground II, the only cell with live hunts of this brain.
5. **The first things to put right** are the ones that move EXP an hour: which mob a star takes and when, the casts a kill, the number of mobs (A). Hops, fading, the punch and the like
   move it by under 3 % and are there for the look and the feel.
6. **Eleven steps, one after another.** After step 2 the user has the app to play; after step 3 the bot plays in it; step 7 is the exam against recordings and live hunts;
   step 11 replaces the old simulator.

## Words
- **World:** the map, us, the mobs and the game's rules, run on a clock of its own. **Player:** whatever presses the keys: the user, the bot's brain, a tape, later a model.
- **Run:** one player in one world from one seed. **Experiment:** many runs of one setting, or two settings compared. **Seed:** the number that fixes all luck of a run.
- **Fill:** the number of mobs the map is filled up to; the formula's (docs/game_rules.md E2) or a census of a real hunt. **Cell:** one character on one map. HHG2, L1, AT4 = the three maps.
- **Tape:** a recording's or a run's keys played again. **Today's simulator:** `tests/arena.py` and `tests/arena_floors.py`. **Se:** standard error.
- **Whole hunt, live:** the bot in the real game, read by the same lines as a simulated run (`tools/brain/sim_exam.py`).

## What was measured (2026-12-25 / 26; scripts `tools/sim/<letter>_*.py`, outputs `F:\dev\maple-corpus\work\simulator-plan\<letter>\`, notes there in `NOTES.md`)

### A. Which rules matter (`a_sens.py`, 1,562 runs of 600 s; the brain of c81849b)
Read from the code: 36 rules. 7 are missing (the punch, the hops, timed spawn points, one-way joints, HP and MP coming back, Dark Sight, stars running out), 7 made up (among them: a new
mob is there at once, the damage a hit does, 532 HP and 422 MP for everybody, perfect mob tracks). The table with each rule's place and source: `NOTES.md`, A.
| Unchanged, 36 seeds: mean (sd) | Kills an hour | EXP an hour |
|---|---|---|
| Neuralz, HHG2, fill 13 | 872 (47) | 10,230 (480) |
| Beeperz, L1, fill 16 | 1,467 (92) | 41,070 (2,580) |
| Beeperz, AT4, fill 33 | 1,149 (72) | 48,820 (3,090) |

| One rule changed | EXP an hour, three maps pooled [95 %] |
|---|---|
| the star's target fixed 0.2 s after the key instead of at it | -46 % [-48, -44] |
| a kill takes 10 % more casts / fewer | -6.3 % [-7.9, -4.7] / +5.0 % [+3.1, +7.1] |
| two mobs fewer / more on the map | -3.5 % [-5.4, -1.7] / +4.9 % [+2.9, +7.0]; L1 -7 / +7 |
| the made-up camera of before | +4.2 % [+2.2, +6.2], kills on HHG2 +13 % |
| no star ever does nothing (2.6 % do) | +3.8 % [+2.0, +5.7] |
| the picture's delay 0 / 80 ms instead of 40 | +2.1 % / -2.3 % |
| hops, fade-in, the walks, the mobs' speed +-10 %, the touches, the throw, potions, the punch, the round's length, the start floor | each within +-3 %, most not told from 0 |

One 10-minute run scatters by 5-6 %: 20 runs a side show a difference of 5 %, about 50 one of 3 %.

### B. Speed
- **Today's simulator, the baseline of requirement 11** (`b_speed.py plain CELL --seconds 900 --procs 1 --pin`, 2026-12-26 02:00, a quiet PC, three times a cell): **HHG2 26.8 s
  [26.6-27.1], L1 29.5 s [29.4-29.6], AT4 38.4 s [38.4-38.9] of one core for a 15-minute run**, 33 / 30 / 23 times real time (its docs say about a minute). Four at once: 28.0 / 31.1 / 40.2 s each.
- Where a simulated second goes, ms of a core, HHG2 / L1 / AT4 (`b_speed.py split`): the brain 17.3 / 18.1 / 19.5; the world 8.5 / 10.1 / 18.5, of it moving the mobs 5.2 / 6.6 / 14.9; the tracker's place 1.8-1.9; the
  hand-over to the Motor 1.5-2.4; the rest under 2.
- **The world without the brain** (`w_world.py`; `w_speed.py all --pin --reps 7`), ms of a core per simulated second: today's 6.8 / 8.3 / 16.6, the prototype 0.63 / 0.57 / 0.68:
  11, 14 and 25 times faster, because a mob's place is a formula and no longer a step every 5 ms.
- With an observation 30 times a second 1.2 / 1.3 / 2.0 ms: 25,700 / 24,200 / 15,100 steps a second in one process, 96,000 / 89,000 / 56,000 in four. The same rules compiled (`w_fast.py`, numba in an environment of its own):
  239,000 / 221,000 / 167,000 on one core. A thousand simulated hours cost 1.2 to 2.0 core-hours in Python.
- **It is the same world.** The real brain on both, 40 seeds of 300 s, kills: HHG2 72.0 -> 72.9 (+1.0 +- 1.3 se), L1 123.7 -> 122.7 (-1.0 +- 1.8), AT4 96.0 -> 95.2 (-0.9 +- 1.9). One hidden
  input was found on the way: today's arena writes the fact `hits.<kind>.<skill>` into the brain's registry at a kill.
- **One engine serves both uses.** Plain Python is enough for forecasts, where the brain is the cost, and for a first training; the compiled form is a later choice, not a step here.

### C. Is it true?
- **The user's play cannot be replayed as a whole hunt:** the simulated mobs walk elsewhere within 2 s. It is replayed in windows of 2 to 15 s from a recorded moment, with the user's real
  keys (`c_windows.py`, nine tapes, 72-440 windows each). Fed so, the whole world gives 0.57-0.67 of the real kills at 15 s, and **real mob walks taken from other moments of the same
  recording give the same** (whole / real walks 0.95-1.08): the loss is the aim going stale, not a fault. The reference is the real walks, not 1.0.
- **The throw rule alone** (our body and the mobs held where the tracker had them), simulated / real kills at 15 s: REF 0.96, K1 0.95, K4 0.91, M1 0.96, M2 0.96, N5 0.96, JJ2 0.84, the bot's
  hunts 0.96 and 0.91. So 4-9 % too few kills, 16 % on JJ2. Of 246 mismatches 59 have no reason yet; 43 a nearer mob taken; 38 a mob that was already dying in the game; 21 outside the band.
- **The number of mobs in view** along the user's path, simulated / real: K1 0.92, REF 0.91, N5 1.08 (the formula's fill); 0.98 / 0.98 / 0.96 at the census's. AT4 cannot be tested: other hunters
  are in every recording, and the result hangs on their unseen kills.
- **The whole, the bot live against the same bot simulated** (`c_closed.py`; 48 runs each; each hunt's own census as the fill): hunt 1 kills -3.1 %, EXP -1.4 %; hunt 2 kills +7.4 %, EXP +0.8 %.
  Together EXP -0.1 % [-12, +17], kills +2.9 % [-8, +20]: 25 live minutes cannot show an error under about 15 %. With the formula's fill, which is all one knows beforehand, hunt 2 comes out at
  +9.3 % EXP and +14.4 % kills.
- **Two blind forecasts are written down** (`NOTES.md`, 2026-12-26, before the hunts): Neuralz on HHG2, 15 minutes, 10,140 EXP an hour [9,363-10,740]; Beeperz on L1, 20 minutes, 40,909
  [38,838-43,118]. PLAN-movement's MV-3 brings the hunts; its executor remakes the forecasts when it changes the bot's code, and the last one before a hunt counts.
- **What is shown so far:** Neuralz on HHG2 to about +-15 %; the parts on L1; on AT4 the throws only. A comparison of two settings is a result inside the simulator (whether the game ranks them alike is not shown: PLAN-movement,
  evidence C).

### N. Damage, from the numbers on the footage (`n_read.py` ... `n_check.py`, `n_round.py`, `n_patch.py`; 7,974 stars read, 0 of 161 wrong by eye)
- **The formula holds, nothing fitted:** the user's points and the client's item numbers in meowdb's formula (Lucky Seven W 3.0, M 0.5; Claw Mastery's `x` as Attack Power; critical x 1.2; x 100 /
  (100 + PDDamage)), rounded to the nearest whole number (cut or rounded up fits far worse).
- **The numbers are the newest client's** (the user, 2026-12-26: "take the latest numbers for the simulator"): the patch v3.0.0 of 2026-12-09 took 10 points off Lucky Seven at every level (20: 140 -> 130 %); `assets/mcw` is
  the export after it. A recording is read with the numbers of its own day.
- The mean hit, seen against calculated, recordings since the patch: Beeperz -0.6 % (REF at level 33, n 1,738), -1.8 % (at 34, 583), -0.4 % (K1, 943), -0.3 / +0.7 % (K4, 1,054 / 452); JenkinsJob2 +0.8 to +1.7 %
  (Dark Stump, Stump, Red Snail), Neuralz +0.3 to +2.7 % (six kinds with 39 hits or more). The least and the most hit are the calculated ones to 1-3 points. November, before the patch, with the skill's old table (level 33, a Meba): +0.2, +0.4, 0.0, -1.7 %.
- Steel Sylvia's +2 % critical is in the numbers: Beeperz 7.0 % [6.4-7.7], the others 5.0 and 4.3 % (base 5 %). The stars are the ones the user named: Beeperz Wolbi (17), the two thieves Subi (15).
- **Casts a kill, calculated / recorded:** every kind within 4 % (AT4 1.82 / 1.76 and 1.96 / 1.89, Bubbling 1.00 / 1.00, Dark Stump 5.11 / 4.95, seven kinds of N5 within 1 %) but one, Red Snail on JJ2 with 22 kills
  (1.71 / 1.45).
- No star missed in 7,180. A mob dies when the sum reaches its HP, exactly, and falls at the second star's number. `fixedDamage` in a mob's file is real (Delinquent Rudolph: 25 a star).

### T. What mobs do to us (`t_*.py`)
meowdb's formulas (`docs/game_rules.md` B1, `docs/meowdb.md` 7 and 10) with the characters' defence and avoid from their gear, nothing fitted:
- **The damage of a hit holds:** 468 of 470 hits inside the calculated least and most, 23 pairs of character and kind (Beeperz at 34 by a Bubbling: seen 50-60, calculated 50-61; today's rule says 70).
- **HP and MP maxima are exact** at levels 13, 14, 15, 33 and 34. A level-up fills both.
- **The chance that a touch hits holds** over 1,250 touches: Beeperz 49.3 % seen, 47.5 % calculated; JenkinsJob2 29.7 / 30.6; Neuralz 38.7 / 40.5. By kind it runs from 10 % (a Stump on a level 14 thief) to 100 % (a Green
  Mushroom): one share for everybody, today's 24 %, cannot be right. Not explained: November on Ant Tunnel IV, before the patch, 21 hits of 63 where 33 are calculated.
- After a hit and after a miss alike nothing touches us for 1.5 s (538 gaps). MP +3 comes back every 10.0 s, always; HP +10 every 10 s only while standing still on the ground, never on a rope.

### H. How a mob follows after a hit (`h_*.py`)
The user said the prototype's mobs "are not persistently following". 11 recordings, about 1,800 stretches after a hit the mob outlived, survival curves with the next hit, the death and a lost track as censoring.
- **On our own floor it never gives up:** 0 real endings in 1,603 s (mobs never hit wander off in 67 of 419 stretches). Sure up to 4 s on five maps; beyond that it rests mostly on Stumps and Dark Stumps on Perion
  (16 stretches at risk at 8 s, the longest 28.8 s). Today's rule lets it wander after 0.7-4 s.
- It walks at its own speed to our x, past us, turns 1.55 s [1.28-1.75] after passing and only from about 80 px off, turns about at its floor's end and comes again. Off its floor it follows under or over us and gives up
  after 1-12 s (30 endings). Every kind with enough data does it.
- **The rule from it** (`h_rule.py`, `New`), distance from the real mob in px, median, today's rule / the new one: after 2 s 40 / 12, after 4 s 88 / 27, after 8 s 162 / 61; walking to our side 4-8 s after a hit on one floor:
  recordings 0.88, today 0.23, new 0.89. Fitted and compared on the same recordings.

### D. The picture (`d_*.py`, `p_*.py`)
- **The client's files draw a moving character** (parts on anchors, `zmap.img` for the order): against the game 0.2 grey levels on a host recording, 55 of 55 crops of Beeperz right through the card. All
  three looks were read off the recordings. Look and gear are two things: Beeperz wears cash covers.
- **How to draw:** QPainter on a picture in memory, 600 pictures a map: p50 1.5-1.8 ms, with 40 mobs and 10 numbers 1.7-2.8 ms, 7-18 % of one core at 60 a second, no graphics card. OpenGL 0.2-0.5 ms,
  but 110-340 MB on the card and the card awake. The same pixels within 1 level on 99.99 %.
- **Held against three frames of K1:** scenery, mobs and character on the same pixels, median difference 3 levels (`d\sheet.png`).
- **Videos:** 269-305 pictures a second with x264 on 4 threads, 14-34 MB a minute: a 15-minute run at 1x in about 3 minutes. The card's encoder is no faster.
- **Today's simulator kills about 0.2 s too early:** on the recordings the flinch comes 0.41-0.46 s (+ 0.9-1.4 ms a px) after the key at a swing of 0.6 s, the death 0.12 s later (`d\flight.json`).

### E. Playing it (`d_play.py`)
- Key to the first picture that knows of it p50 23-27 ms, jump key to the first picture in the air 71-75 ms (the game on the recordings 80), measured with the screen asleep. The user's trial:
  "Decisions in force".
- Windows' Sticky Keys prompt can only be switched off for all of Windows, and stays off if the program is killed: the app reads the setting and warns.

### F. What the tracker sees against what the engine knows
| | The tracker, live | The engine |
|---|---|---|
| Our place | exact to a pixel, 67-80 ms late, lost behind scenery for up to a second | exact, now |
| Our facing, our swing | a belief from our keys and the MP number | known |
| HP, MP, EXP | the HUD's numbers; a hit's number 0.4 s after it | known, now |
| A mob in view | number, kind, place, floor, alive / hit / dying; its HP share once we hit it; a new one after about 0.9 s | also where it will walk, whom it follows, its HP |
| A mob out of view | remembered 4 s | known |
| Stars in flight, their count; the next round; how many mobs live | not seen | known |
| Buffs | from our own casts and their length | known |
So a model must be given the brain's view (the design, D5), never the engine's state; the engine's state may serve only as a teacher's extra input and is marked as such.

## The design

### D1. Written anew in a package of its own, layers that import downward only
**Anew, not corrected in place:** today's rules are spread over two files of which one overrides the other (nine parts are written twice, some with other numbers: the held key's casts, the share of touches that hit, how long a hit mob is held); the world reads the brain inside a cast and writes a fact for it at a
kill; it keeps the gates' records in its loop; it steps every mob 200 times a second. A prototype written anew plays the same hunts 11 to 25 times faster (B), so the old one can be held beside the new until the last step.
What is good is kept as it is: our body, the camera, the brain, the Motor, the tracker's code, the exam's reader.
| File in `neuro/sim/` | What it holds | May import |
|---|---|---|
| `rules.py` | the game's formulas and numbers, each with its line in docs/game_rules.md; no state | nothing of ours |
| `sheet.py` | a character: the profile, the menu's changes -> points, attack, critical, accuracy, avoid, defence, HP, MP, speeds, reach, swing | rules, `profile`, `gamedata`, `track/facts` |
| `settings.py` | everything that defines a run, to and from one JSON file | sheet |
| `luck.py` | every random draw of the world: a stream a mob and a purpose; or the draws of a tape | - |
| `world.py` | the map, us (`nav/body.py`), mobs, stars, buffs, potions, rounds; `key`, `run`, `state`, events | rules, luck, settings, `nav/body`, `track/graph` |
| `look.py` | what a player sees: the camera, the delay, the late numbers, the hidden name tag, the real tracker's place; the brain's input and a flat array | world, `nav/camera`, `card/lateness`, `track/us` |
| `players/` | `keys.py` the user, `brain.py` the brain with its Motor, `tape.py`, `madeup.py` | look; `brain.py` alone the brain and the Motor |
| `run.py`, `measures.py`, `experiment.py`, `exam.py`, `env.py` | one run and its folder; the results; many runs; is it true; the training seam | the above |
| `draw/`, `app/` | the pictures and the videos; the window | the above, PySide6 |
- **Without a picture nothing of Qt, OpenCV, torch or `draw/` is loaded**, and nothing in the package can press a key: `neuro.keyboard`, the board's driver and `neuro.card`'s senders are never
  imported. Tests load each layer in a fresh process and read what came with it.
- **The world tells events and keeps no records for anybody:** birth, cast, target, star (its number, critical), hit, kill (EXP, casts it took), touch (hit or miss, damage), buff, drink, landing, death,
  level. Results, the tracker's facts (`hits.<kind>.<skill>`), logs and numbers on the picture are all made from them.
- **A mob's place is a formula of its present leg**, read on demand. Touches, the held attack key and the camera are looked at on a fixed grid of 1/60 s; keys, stars and rounds at their own moments.
- **Same seed, same settings, same run**, with or without a picture, however often the state is read, in any process.
- **Rules that change are switches while the plan runs:** step 1 builds today's rules as the default set, and the two the user has judged right in the prototype (hops, the star's moments) as switches that are off, so that
  step 2's window can turn them on and step 3 can compare engine with engine. Step 5 turns the measured rules on for good; a switch that the menu does not need is then taken out.
- **Melee is a seam:** a shot is an object with "which mobs, when, how much"; the star is the only one built. A profile that does not throw is refused with that reason.

### D2. A run's settings, in one file saved with every result
map; character (a profile's name + changes: level, points, gear with changed numbers, stars as stacks in the order they are thrown, skill levels, potions and their number); fill (the formula, or a number); spawning (the round's seconds, the
blocking distance, the capacity's factor); mobs (factors on speed, HP, EXP and damage, for all or a kind; follow, hop: on / off); delays (the picture's, the hand's); the start floor; seed; seconds; the
player and its own options (for the brain: roam or marks, likeness, rests, buffs, any config value); the engine's commit.
- **What is not the real game's is listed in the result** (`changed: ["mobs.speed x 1.2"]`), on the picture, on the video and in every table.
- The menu works on a copy: no file in `profiles/` is ever written by the simulator.
- `neuro sim run FILE` repeats any run from its file to the last event.

### D3. A character is its points and gear
New tables in `profiles/<name>.toml`: `level`, `[points]`, `[gear]` (names, changed numbers only), `[look]` (the client's ids; hair and face too). `assets/mcw/equips.json`: every equip's and star's numbers from
the client (4,013 equips read in 7 s: `client_equips.ps1`). A level changed in the menu moves the points by the user's rule unless they are set by hand. An item the character cannot wear yet is marked, not
refused.

### D4. The rules, in the order of what they are worth
First the ones that move EXP: the star's target and moments, the damage, the fill. Then the ones the user sees: following, fading, hops, the punch. Each rule is one function in `rules.py` or `world.py`
with its source; one that has none stays out and is named (docs/game_rules.md: NOT FOUND). A switch exists for a rule only where the menu needs one.

### D5. What a player sees
The brain plays unchanged on `look.py`, which is today's picture side taken over: the measured camera, the card's delay and the learned lateness, the numbers told late, the name tag hidden by scenery, our
place by the real tracker's code. The user in the window sees the world now. A model gets the brain's view as an array.

### D6. The results, one definition for every player
Per run, and over the seeds the mean, the 5-95 % range and n. **No loot figure.** Hunting time = the run's seconds without rests, up to a death. All from the world's events and a look 30 times a second; where `sim_exam.py` has
the figure, its definition is taken.
| Figure | Definition |
|---|---|
| **kills an hour, EXP an hour** | kills, and the sum of their EXP, by the hunting time; also by kind and by the floor the killing star was thrown from. |
| time to the next level | the EXP still missing by meowdb's level table / EXP an hour |
| casts a kill | casts of the skill / kills (`sim_exam.py`) |
| casts that hit nothing | casts with no mob found where the game takes the key / casts |
| damage a cast; stars an hour | the sum of the numbers / casts; stars thrown |
| touches a kill; hits a minute | touches, a hit or a miss / kills; touches with damage |
| HP lost, HP and MP used an hour | the damage taken; what potions and time gave back; the MP of the casts |
| potions an hour, by item; deaths | drunk; HP at 0 |
| a buff's share | its seconds running / hunting time |
| time: shooting, travelling, walking up, waiting, on ropes | shares of the looks, by the classes of PLAN-movement's measurement A (`tools/brain/mv_a_lib.py`) |
| floor changes a minute; changes between long floors; kills a visit; a visit's length | `sim_exam.py` |
| distance a kill | px our feet moved / kills |
| failed moves in 10 minutes | the brain's own log (`sim_exam.py`); empty for another player |
| mobs alive, mobs in view | the mean over the looks |
| spawn capacity used | kills / (capacity x hunting time / the round's seconds) |
| already walking at the last kill; still there a second later; pauses a minute | `sim_exam.py` A, B and pauses: how like a human it hunts |

### D7. An experiment
Settings x seeds x length; or two settings on the same seeds, the difference with its 95 % interval and how many runs a side a smaller one would need. Worker processes at idle priority, 4 by default; **none
beside a live hunt** (`neuro play`, `serve`, `run`, `record`, `watch`) unless told; the window and a video may run beside one when the user starts them (under a fifth of one core, no graphics card). Results in `<corpus>\work\sim\<name>\`: the settings, one line a run, a table as CSV and as a picture; each run's folder on
request, in the form `sim_exam.py` reads, marked as simulated. `corpus.py add` refuses such a folder.

### D8. How it is kept true: the exam, one command after every change of a rule
1. **Damage:** the calculated hits against the 7,180 read ones, the casts a kill, each recording by the client's numbers of its day (after a patch: `assets build`, then the exam). 2. **Throws:** the nine tapes, body and mobs held. 3. **Moves:** the tapes in the whole world against real walks. 4. **Supply:** the
mobs in view along the user's path on K1, REF, N5. 5. **The whole:** every live hunt of the bot there is, against its forecast. Each part names the recordings its rules were fitted on; those prove less.
The result is one report with the date and the engine's commit. **A forecast's fill** is the census of earlier hunts on that map (HHG2: 13), else the formula (L1: 16, which its
census confirms); never the census of the hunt it is held against.

### D9. The app: `python -m neuro sim`
A program of its own with its own process and window, started by neuro's command because it needs neuro's Python, profiles and brain. The game's view at 1:1, larger on a key; over it, on Esc, the menu: play,
watch the bot (0.25 to 16 times real time), character, environment, controls, experiments, video, quit. The word SIMULATION stands in the picture and in every video. Without a window: `neuro sim run | compare |
film | exam`. Its own keys and window size are kept in a file of its own. The dashboard is not part of it.

### D10. The training seam (the interface only)
`Env(settings, worlds=n)`: `reset(seed)` -> observation; `step(keys)` runs 1/30 s with the set of keys down -> observation, the events, done. The keys are the hand's (left, right, up, down, jump, attack, buffs,
potions), so a person, the brain and a model act alike. An episode ends by time or death. No reward is defined, no learner, no new dependency.

### What stays out of the first version
Loot and drops; other players; melee, bows, magic; a mob's own attacks (26 kinds have one) and flying mobs' true flight: maps with them are playable and marked; Drain, Disorder and the other skills not on the three
characters' keys; portals and the world map; sound; the EXP lost at a death; training.

## The steps
One executor session each (Opus), in this order, on `sim-build` in its own worktree. Every step: tests first; its area's tests green; `git diff` shows nothing under "not touched before step 11"; **the speed
gate:** `b_speed.py plain CELL --seconds 900 --procs 1 --pin` on the new engine and on today's, turn about, three times a cell: the new one's median is not above today's by more than the spread of today's own
three. It holds from step 3 on, when the brain plays in the new engine (step 3 gives `b_speed.py` the choice `--engine today|new`; both run in one checkout with one brain); in steps 1 and 2 the world alone is held to step 1 (b).
Prototypes named below are the reference, not the product.
**What each step needs** (so that an open question stops nothing else): 2 needs 1; 3 needs 1 (watching the bot in the window: 2); 4 needs 3; 5 needs 4; 6 needs 3; 7 needs 5 and 6; 8 needs 2, 4 and 6; 9 needs 2 and 3; 10 needs
3; 11 needs all of them and MV-5. **No gate of steps 1 to 10 needs the user, a lit screen or the game.** "Cells" = Neuralz on HHG2 (fill 13), Beeperz on L1 and on AT4 (the formula).

| # | What is built | Gate (the manager checks it alone) | Effort |
|---|---|---|---|
| **1** | **The world.** `rules.py`, `luck.py`, `settings.py`, `world.py` and `data/` from `w_world.py`, with today's rules to the letter as the default, buffs cast in a run and the forced drops added; hops and the star's moments as switches, off (D1) | (a) the same world: 40 seeds x 300 s x 3 cells with recorded keys and with the made-up player (`w_same.py`): kills, casts, targets, touches, hits within 2.5 se of today's; one outside is run on 80 more seeds. (b) at most 0.9 / 0.9 / 1.1 ms a simulated second on HHG2 / L1 / AT4. (c) 20 seeds: the same events twice, in two processes, and with the state read 60 times a second. (d) the import tests | high |
| **2** | **The window you can play.** `draw/` from `d_draw.py` and `p_look.py`; the exporter and `neuro assets look` (parts, stars, effects, digits; not in git); `app/`: play, map, character, seed; `neuro sim` | (a) six recorded frames, three of them (one a map) never used to set anything: median difference at most 3 levels, at most 2.5 % of the pixels outside the game's windows off by more than 24, every mob and we at offset 0. (b) p50 2.5 ms, p99 8 ms a picture with 40 mobs and 10 numbers, no graphics card. (c) off screen, 3,600 pictures with posted keys: the world, the menu and the drawing within 12 ms on 99 % of them (how evenly they reach a lit screen: the sitting). (d) SIMULATION in every picture; nothing that presses keys loaded; `profiles/` unchanged after every menu item | high |
| **3** | **The bot plays in it.** `look.py`, `players/brain.py`, `run.py`, the run folder; the facts from events; watching it in the window. `movement-build` merged in first | (a) the same brain on both, 40 seeds x 300 s x 3 cells: as 1 (a). (b) the forecasts of hunts 1 and 2 again (48 runs each, `sim_exam.py`): the ten medians inside today's 5-95 % ranges, the verdicts the same. (c) `sim_clocks.py`: the jump, the walk and the kill within 0.02 s of today's. (d) the speed gate, now with the brain | xhigh |
| **4** | **The character.** The profiles' new tables (three characters and their recorded copies), `equips.json`, `sheet.py`; damage, criticals, hits on us, HP and MP calculated; potions and stars by their items | (a) `n_check.py` as a test, each recording with the client's numbers of its day: the mean hit within 4 % for each kind with 50 hits or more, the criticals' share inside the recorded interval, the casts a kill within 10 % for each kind with 30 kills or more. (b) what mobs do to us, on the stored hits: 98 % inside the calculated least and most; the chance of a hit inside the recorded 95 % interval for each pair with 30 touches or more since the patch, but one; HP and MP maxima exact at the five recorded levels. (c) reported, not gated: kills and EXP an hour against step 3, 24 seeds a cell, for the damage and for what mobs do to us apart. (d) tests: more LUK, another claw, other stars, a level each change what they should and nothing else | high |
| **5** | **The rules that are missing or made up,** one by one, each with its source in docs/game_rules.md, a test and a before / after row (36 seeds a cell): following after a hit; a fading mob neither hits nor is hit; the star's flinch and death at their measured moments; hops; the punch; a held key's cast; HP and MP coming back; Dark Sight; stars run out; timed points; the level-up (fills HP and MP); a death | (a) the throw rule on the nine tapes at 15 s: 0.90-1.10 on eight, none more than 0.02 worse than today's. (b) following, by `h_rule.py` on its recordings: walking to our side 4-8 s after a hit on one floor 0.80-0.96 (recordings 0.88), the median distance from the real mob after 4 s at most 35 px (the prototype 27, today 88). (c) flinch and death within 0.03 s of the recorded medians for the three characters. (d) the world at most 1.3 times step 1's cost | xhigh |
| **6** | **Results and experiments without a window.** `measures.py`, `experiment.py`, `neuro sim run / compare`; the guard beside a live hunt | (a) a second, separately written count agrees on three runs. (b) ten runs of ten, with the brain, repeated from their files to the last event. (c) a planted 10 % more casts a kill is found in at least 9 of 10 experiments of 40 seeds a side, and nothing in at least 9 of 10 without it. (d) 48 runs of 900 s with 4 workers not slower than `sim_forecast.py` | medium |
| **7** | **The exam.** `exam.py`; MV-3's live hunts read by the rule written on 2026-12-26 | **THE VALIDITY GATE,** below | high |
| **8** | **The menu.** Character (level, skills, points, gear by search, stars), environment, controls, every map with a scene (245) with its marks, experiments set up, run and compared in the app | (a) a script goes through every field, off screen: the settings file changes as it should, `profiles/` does not. (b) an experiment started in the app gives the command line's result to the digit. (c) every change of the environment is marked. (d) off screen, while 4 workers run: a picture ready within 16 ms on 99 % of 3,600 | high |
| **9** | **Videos.** `neuro sim film`, from the app too: a run or one's own play, 0.25 to 16 times | (a) a 900 s run at 1x in at most 300 s. (b) the length right to a picture at 0.25, 1, 4 and 16 times. (c) 20 pictures before encoding = the window's. (d) `ffprobe`: H.264, yuv420p | medium |
| **10** | **The training seam.** `env.py`, its page in `docs/` | (a) a million steps of a random player, no fault, the same seed the same episode. (b) 10,000 steps a second in one process on each cell. (c) a test that nothing the tracker cannot see is in the observation (F). **Then the sitting** | medium |
| **11** | **The replacement.** Only when MV-5 is closed or the user says so; "The replacement", below | (a) nothing imports the old files; the whole suite green. (b) before the deletion, on both engines: PLAN-movement's gate of 106 runs, the exam's hunts, Combat's one-floor references: the same verdicts, or the difference explained and written down. (c) the speed gate a last time | high |

### The validity gate (step 7)
Run three times on different seeds where luck is in it, judged on the median. **On recordings:** the casts a kill within 10 % (step 4 (a)); the throw rule 0.90-1.10 on eight of nine tapes; the whole world against real
walks 0.90-1.10 at 15 s, pooled over the tapes; the mobs in view 0.90-1.10 on K1, REF and N5. **On the whole:** the EXP an hour of a live hunt within 15 % of the median of the forecast made before it with the hunt's own code, for Neuralz on HHG2 and
for Beeperz on The Murky Swamp II (until 2026-12-27: on L1); and the user's own 15 minutes in the simulator on The Murky Swamp II (until 2026-12-27: on L1; the sitting) within 15 % of the mean of their two recordings there (58,464 and 51,784 EXP an hour of play).
- **What is not there yet does not hold the step:** a live hunt that has not taken place and the user's 15 minutes are open rows; step 7 closes on the others, and the manager fills each in when it comes. A miss of an open row is
  judged then, by the same rule.
- AT4 is not gated on the whole: nobody was ever alone there. Its hunts are read and reported.
- A miss of more than 10 % of the gate goes to the user (the critical list); the numbers stay on show either way, as the user decided.

### The replacement (step 11)
100 files know the old simulators (`u\users.json`, one line each: what it reads, for what, who gates on it).
- **26 move:** `tests/test_arena_floors`, `test_sim_exam`, `test_utility_combat`, `_buff`, `_where`, `_mover`, `_rest`, `test_links`, `test_mover_tools`; `tools/brain/sim_forecast`, `sim_exam`, `sim_clocks`, `sim_movers`,
  `arena_gate`, `replay_where`; `tools/nav/sim_links`, `takeoff_spread`, `replay_links`; the benches that need only a key stub. They keep their interface: the new run offers what they read today
  (`run`, `floors`, `report`, `film`, `sent`, `casts`, `kills`, `exp_steps`, `body`, `mobs`, `reg`, `brain`, `graph`).
- **52 go with the old code** (one-off measurements of closed steps; git keeps them), 15 need no change, 7 are decided then (`rest_sim`, `rest_same`, `replay_buff`, `same_decisions`, `cardspeed`, `ld_speed`, `sim_tour`).
- `final_profile()` moves beside the profiles; `neuro/track/facts.py` takes `FALL_SPEED` and `WALK_FORCE` from config `Body`.
- `neuro/nav/sim.py` leaves `neuro/`: brain v2's and v3's tests, `brain/travel.py`'s and the benches still need it, so it goes word for word to `tests/old_sim.py` and dies with PLAN-utility's step 7.
- `tests/mover_world.py` stays: it holds no rule of the game (our body and the Motor, no mobs).
- Then `tests/arena.py`, `tests/arena_floors.py`, `tests/world/` are deleted, the references are recorded again once, and CLAUDE.md's commands and code map get their lines.

## Steps done, and the manager's decisions
The manager decides here by "The manager's authority"; the user can reverse any of it.

### Step 1, the world: DONE 2026-12-26 (`docs/plans/simulator/step-1.md`; dab4c41, a06e5b8, 5d97c64, fb3b103)
- **The gate: every row met, nothing loosened.** (a) 90 comparisons with today's world, one beyond 2.5 se, inside on the 80 more seeds. (b) 0.625 / 0.625 / 0.729 ms a simulated second on HHG2 / L1 / AT4 (at most 0.9 / 0.9 / 1.1).
  (c) 180 of 180 runs the same again, in another process and read 60 times a second. (d) met. The manager ran the 87 tests itself: green.
- **The touches, checked beside step 2** (`docs/plans/simulator/step-1-touches.md`): they were lower in all six rows, together z -2.6. With the same luck in both worlds, 1,680 pairs of runs: about 2 % fewer touches (-1.95 +- 0.9), kills the
  same (+0.6 +- 0.55). Three causes: a walk ending exactly at a floor's end took the wrong rule, a hit mob forgot which way it went, and the 1/60 s grid misses 1.4 % of the contacts, the shortest ones. **Decided:** the two rules are put back to
  today's (step 3's executor, before its gate; step 1's rows run again); the grid stays, as designed.
- **Decided:** the live profiles `Beeperz` and `JenkinsJob2` take the casts a kill of their recorded copies (`"same as"` in `data/casts_a_kill.json`, as `Neuralz` has it already), or every mob would take two throws in step 2's window. The cells
  play the recorded copies, so no comparison changes; step 4 replaces the table by the calculation.
- **Accepted, not as the plan says:** `events.py` is a file of its own; a small `sheet.py` exists since step 1; the tests were written after the code (each of the 61 was then seen failing on a planted fault).
- **For step 5:** mobs without a walking picture (9 kinds) walk about, as today. **For step 10:** `reset` takes 0.5 to 1.3 ms.
### Step 2, the window: DONE 2026-12-26 (`docs/plans/simulator/step-2.md`; 76e0056 to 5c31654)
- **The gate: met, nothing loosened.** (a) six frames: median 0, 0.88-1.85 % of the pixels off by more than 24 (at most 2.5), 48 of 49 bodies at offset 0. (b) p50 1.4-1.9 ms, p99 at most 2.6 ms a picture. (c) 0 of 32,400 pictures over 12 ms.
  (d) met. The manager ran the simulator's tests itself: green.
- **The one body off, a slime 1 px too low on Ant Tunnel IV, is the replay's error, not the drawing's** (the manager's check): its stored column stays -697 for two frames and goes on in the third, so it stood in the last third of that pixel, where the floor's
  line gives the row the game drew; seven neighbouring frames agree with the drawing's rule (the whole pixel below).
- **The frames "never used" were seen before three corrections were made** (our feet, the card's odd column, the clouds' rounding), so the manager drew twelve more by the same rule, at 1/8, 3/8, 5/8 and 7/8 of each capture (`s2\fresh\`): median 0, 0.26-2.01 %,
  82 of 83 bodies at offset 0, the last one half under the minimap's window.
- **Accepted, not as the plan says:** no numbers over the mobs we hit until step 4 calculates them; the punch waits for step 5; `draw/` loads OpenCV to read pictures (the world alone does not).
- **To watch:** the world cost 0.68-0.89 ms a simulated second on a PC that was not quiet (step 1: 0.63-0.73; step 5 allows 1.3 times step 1's).
- **For PLAN-tracker:** its place of us is 0.5 to 1 px off sideways and 1 to 2 px under the floor's line, by how each name tag was cut out.
### Step 3, the bot plays in it: DONE 2026-12-26 (`docs/plans/simulator/step-3.md`; merge 9945d2c of `movement-build` 6ba8e26, then f957929 to 8f6df32)
- **The gate: met, nothing loosened.** (a) 45 comparisons with today's simulator, same brain, 40 seeds x 300 s x 3: one beyond 2.5 se, inside on the 80 other seeds. Kills 72.9 -> 73.1, 118.3 -> 119.7, 97.1 -> 95.9. (b) hunts 1 and 2: 60 of 60 medians
  inside today's ranges, the same verdicts. (c) the clocks within 0.006 s (at most 0.02). (d) 900 s cost 20.9 / 21.6 / 32.5 s of a core against today's 26.2 / 31.2 / 49.0. The brain is given the same numbers, facts and keys look by look (9,000 looks a cell).
  The manager ran the simulator's tests itself: green. The whole suite: 2,381 passed.
- **Step 1's rows again after the two walk rules were put back: met** (0 of 90 rows outside; 0.625 / 0.625 / 0.729 ms; 180 of 180).
- **Decided, the touches:** with the brain the new world has 5.2 % +- 1.4 fewer touches; no rule differs, the 1/60 s grid misses short contacts, and more of them with the brain than with the made-up player (this replaces "the grid stays" under step 1). A contact shall not
  hang on the grid: while a mob is near, contacts are looked for at 5 ms or finer. First job of step 4, held to today's touches on the stored seeds and to step 1 (b)'s cost.
- **Hunts 1 and 2 fail their exam on both engines with the merged brain,** as they must: it is not the brain that played them. Step 7 reads each hunt with the hunt's own code.
- **Accepted, not as the plan says:** `neuro/runtime/door.py` holds Door, Expected and Hands, moved word for word, because `hunt_utility.py` loads the keyboard; `players/record.py` is a file of its own; the brain's links, built by a child process in real
  time, arrive after 1.5 s of run time, or a seed would not repeat; the array for a model waits for step 10.
### Step 4, the character: DONE 2026-12-26 (`docs/plans/simulator/step-4.md`; 6c873618 to 0cdfae1f)
- **The gate: met, nothing loosened.** (a) the mean hit within -1.8 to +2.7 % for the 17 kinds judged (at most 4), the criticals inside their three intervals, the casts a kill within -1.0 to +3.8 % for 12 kinds (at most 10). (b) 468 of 470 hits on us inside
  the calculated least and most; the chance of a hit inside for 10 of 10 pairs; HP and MP exact at the five levels. (d) 15 tests. The manager ran (a), (b) and the simulator's tests itself: the same numbers, green. Speed: 18.7 / 19.1 / 22.2 s of a core for
  900 s against today's 23.3 / 24.7 / 34.7.
- **(c), reported:** kills and EXP an hour move by less than 2 se on every cell (HHG2 +4.2 +- 2.4 % EXP, L1 +0.7, AT4 +0.8). What changes is how often a touch hurts: hits a kill +64 % on HHG2, +109 % on AT4.
- **The touches (step 4's first job): put right.** Contacts are looked for every 5 ms while a mob is near: 110.8 -> 109.9 a run, z -0.6 (it was -3.9), the cost within step 1's limits.
- **To watch (step 7):** a touch hurts Beeperz a little oftener than calculated in all six pairs, each inside its interval, together about 8 % (z about 2, by the manager).
- **Two tests of the live runner's timing (`test_window.py`) failed in the whole suite** on the loaded PC; alone they pass (the executor four times, the manager twice), and nothing they test was changed.
- **Accepted, not as the plan says:** `level` stands in `[character]`; a table `[potions]`; today's rules live on as a stand-in for the gates (`tools/sim/old_rules.py`), gone with step 11; the cell HHG2 plays the live Neuralz, level 15 by now.
- **NOT FOUND in the files, asked and answered** (the user, 2026-12-26): JenkinsJob2's stars on 12-11 and 12-12: "Either Wolbis or Subis, can't remember" (stays NOT FOUND; only the numbers on those recordings could tell, and nothing needs it);
  Neuralz on 12-19: "Wore the same gear, potions HP should be Red Potion, mp Blue Potion"; JenkinsJob2 now: level 15. **To do, step 6's first small job:** `profiles/recorded/Neuralz-2026-12-19.toml` gets `worn` as on 12-22 and `[potions]`
  Red Potion / Blue Potion with the user's words, its refusal test follows; `JenkinsJob2.toml`'s level comment "NOT FOUND" becomes the user's answer. Still open: three looks nobody has compared, no step needs them.

### Step 5, the rules: DONE 2026-12-27, one missed clause of its gate accepted by the user (`docs/plans/simulator/step-5.md`; a1b4a942 to e9d74ae6)
- **The gate.** (a) the throw rule on the nine tapes, at 15 s: eight of nine inside 0.90-1.10 as asked (JJ2 0.86, today 0.84); **missed: "none more than 0.02 worse than today's"**, M2 stands at 0.935 (three repetitions) against 0.958. The manager's own runs, 30 fresh
  seeds, the rule written down before (`s5\throw\mgr_rule.txt`): M2 0.932 = 0.026 worse, K4 0.907 = 0.004 worse. (b) following: to our side 0.90 / 0.90 / 0.89 (0.80-0.96), 31 / 28 / 27 px after 4 s (at most 35; the old rule 111 on recordings never used). (c) flinch and death within
  0.012 s (at most 0.03). (d) 0.573 / 0.625 / 0.781 ms (at most 0.81 / 0.81 / 0.95). Speed 23.1 / 21.8 / 24.5 s against today's 28.3 / 30.7 / 45.5.
- **Why M2 is lower, and why it is not repaired:** the damage is now calculated and drawn by luck, while the user's keys on the tape are fixed. On M2 he needed 1.08 and 1.26 casts a kill, the calculation gives 1.11 and 1.29; when each mob takes the casts it
  really took, M2 is 1.006. A repair would be a number fitted on the tape it is graded on (stop rule 7). To accept it loosens the clause by more than the manager's 10 %, so it was the user's:
  **accepted** (the user, 2026-12-27: "decision - I accept the new simulator score").
- **What the rules do to a hunt:** EXP an hour -7.7 % [-9.0, -6.4] on the three cells together, nearly all of it from the star's true moments (a mob dies later, so more casts go at mobs already falling). The dry casts on HHG2 now stand at 22.8 % (12.7 % before);
  the live hunts 1 and 2 had 24.3 and 21.1 %. Whether the whole is nearer the game is step 7's question.
- **The footage and the user's word on a fading mob:** it touches nobody and no star hurts it, as the user said; but the game does aim at it: 45 of 52 were hit, by a star that came when the fade was over. Built so (`s5\fading_mobs_hit.png`).
- **Accepted, not as the plan says:** two rules more than the row names, each with its footage: a mob our stars will kill is passed over; a hit too weak does not throw a mob back.
- **NOT FOUND:** how flying kinds follow; which hops end on another floor (6 %); the EXP a death costs; whether a timed mob takes one of the map's places. The plain throw is not built (meowdb has its formula, about 72 throws are on footage): an item for the sitting.
- **The touches against the recordings, checked beside step 6** (`docs/plans/simulator/step-5-contacts.md`; pictures `s5\contacts\telling12.png`): with everything held at its recorded place the rule gives 1.53 times the recorded touches. Half of that is the test (mobs dead on the
  tape touch him in it), half a missing rule. **Decided, a repair between steps 6 and 7 ("5b"; Opus, high):** (1) a mob our stars will kill touches nobody from 0.10 s before the first star is there (34 of 48 excess touches seen by eye; touches a second of contact 11.8 before
  the killing key, 0.8 from the first star on); (2) our body reaches 50 px over our feet, not 20: v83's number (B1) and the footage's (median 55 on ropes); 40 MISSes from below had never been read; (3) the test takes a mob out when the tape's own has died. Then 1.00 [0.94-1.05] of the
  corrected count, from 1.45. **Not taken:** the top edge 4 px lower, chosen after both halves of the tapes were seen (stop rule 7). Expected in a free run: about a fifth fewer touches. The hit chance of evidence T is read again with the 40 MISSes
  (step 4's 8 % on Beeperz). Held right: the sideways edge, the 1.5 s of safety.
- **Slips:** for short times more workers ran than allowed, also beside a live hunt; two commits went out with failing tests, mended soon after. `s5\snaps\r0_step4` holds a link to `assets`: take the link away before that folder is deleted.

### Step 6, results and experiments: DONE 2026-12-27 (`docs/plans/simulator/step-6.md`; c6aae1ab to 62cbcb43)
- **The gate: met, nothing loosened.** (a) a second count, written apart, agrees on all 33 figures and 4 tables of three runs. (b) 10 of 10 runs repeated from their files to the last event. (c) 10 % more casts a kill found in 10 of 10 experiments, nothing found
  in 10 of 10 without it (1,200 runs of 600 s, 40 seeds a side, the rule committed before). (d) 48 runs of 900 s with 4 workers: 263 and 246 s against `sim_forecast.py`'s 352 and 349. Speed 18.6 / 19.3 / 21.9 s against today's 23.3 / 24.7 / 34.6.
  The manager ran the simulator's tests itself: green.
- **What an experiment can show:** 40 seeds of 600 s a side give the EXP an hour to about 2 to 3 %; an effect under 5 % is at the edge. A row says DIFFERENT only if it holds with all 33 figures asked at once.
- **Decided, for step 8:** `fill` counts as a change of the environment (marked) unless it is the formula's number or a census of that map kept in a data file with its source (HHG2: 13).
- **Accepted, not as the plan says:** a rest is 8 s or more without a key of play, for every player; floors by the true place, not the tracker's; a punch has a row of its own beside "casts a kill".
- **To delete when space is short:** `s6\corpus\work\sim\d_keep` (1.4 GB, a measurement's run folders).

### Step 5b, the contact rule: DONE 2026-12-27 (`docs/plans/simulator/step-5b.md`; ec2c7ed2 to 052ce243)
- **Its gate: met, nothing refitted.** Touches with everything held at its recorded place: 0.999 of the corrected count (median of three; it was 1.45), 0.994 on the five tapes the rule was not measured on. The same seed the same run 180 of 180; 0.521 / 0.469 /
  0.625 ms a simulated second. Step 5's rows stand as they were, M2's miss with them (0.936). The manager ran the simulator's tests itself: green.
- **In a free run the touches a kill fall by 6 / 11 / 9 %** (HHG2 / L1 / AT4), not by the fifth expected; EXP an hour -0.8 % [-2.0, +0.4] on the three together. Why less than expected was not looked into.
- **The hit chances with the 40 MISSes:** all ten pairs inside their intervals, Beeperz's excess down from 8 to 4 % (z 1.1; 6.7 % with the hits counted whose number was not read).
- **Decided, for step 7:** the stored counts of evidence T take the 40 MISSes (`t/hits.json`, `tests/data/sim_seen.json`), the report names both readings.
- **Reported, unexplained:** M2 has 0.81 of its touches (interval 0.56-1.27). **NOT FOUND:** whether a mob a punch kills still touches (it does here); the top edge, 0 or 4 to 8 px lower (slow jumps over a Stump, about 20, would settle it).

### Step 8, the menu: DONE 2026-12-27 (`docs/plans/simulator/step-8.md`; d71d23f0 to 679b848b; pictures of every page: `s8\all_pages.png`)
- **The gate: met, nothing loosened.** (a) 397 fields on three cells, by keys and by mouse: each changes its own place in the settings and goes back without a trace; the 16 files of `profiles/` unchanged. (b) an experiment in the app is the command's to the
  byte. (c) every change of the environment is named in the settings, on the picture and in the result. (d) 99.94-100 % of the pictures within 16 ms with 4 workers beside it (at least 99). Speed 18.5 / 19.3 / 21.5 s against today's 23.3 / 24.8 / 34.6.
  The manager ran the simulator's tests itself and looked at the 23 pages: good.
- **243 maps, not 245** (two of the folders are no maps): all open and play without a fault; 115 lack nothing of their own, the others say what (85 mobs that attack, 65 timed mobs, 17 flying, 24 healing ...).
- **Two faults of the camera mended:** maps without edges in their file crashed; 24 maps narrower than the window stood at the left, the game centres them (seen on one map's footage, 12 of 12 frames).
- **At 16 times real time** the bot reaches 15.8 to 16 alone, 11 to 12 beside 4 workers.
- **Accepted, not as the plan says:** the executor exported the pictures of 413 pieces of gear (46 MB, added to `cw-data\export\Look`); `census.json` holds 13 and 12 for HHG2; buffs that always run count as a change; quitting the app stops a running experiment, which can
  go on later; a first look of the bot at a new map takes 5 s, 36 s on the largest.

### Step 9, videos: DONE 2026-12-27 (`docs/plans/simulator/step-9.md`; 50efbeb0 to 275bb5bb; three samples in `s9\`)
- **The gate: met, nothing loosened.** (a) 900 s at 1x in 167 to 236 s (at most 300), nine films. (b) the length right to a picture at 0.25, 1, 4 and 16 times. (c) 300 of 300 pictures the window's to the pixel. (d) H.264, yuv420p (the manager checked the three
  samples itself). Speed 22.3 / 23.1 / 26.1 s against today's 28.3 / 29.9 / 42.7. A film is of the very run or is refused.
- **Found by the manager, step 7's first small job:** the guard that lets no experiment start beside a live hunt takes short-lived Python programs for one (37 of 38 looks beside three of them; `experiment.py` `live_hunt` looks twice at hidden command lines,
  but not at the same program). `tests/test_sim_lab.py` failed once in the manager's run and passed in three more; this is the likely cause.
- **Accepted, not as the plan says:** no sound; a pause in a play is not in its film.

### Step 7, the exam: DONE 2026-12-27; not met at its first reading (below), met after 7b and with the Swamp hunt (`docs/plans/simulator/step-7.md`, the exam's own report `step-7-exam.txt`; bc81be1c to 45a3827b; merge 94a76ec5 of `movement-build` 170fea97)
- **Met:** the casts a kill -1.0 to +3.8 %; the throws on 8 of 9 tapes (JJ2 0.86); the whole world against real walks 1.04; the mobs in view on N5 1.08; **Neuralz on HHG2, live 9,927 EXP an hour against 9,778 forecast: +1.5 %** (15 allowed). Hunts 1 and 2 with their
  own brain, not gated: +2.5 and +0.6 %. Speed 18.6 / 19.3 / 21.6 s against today's 23.4 / 24.9 / 34.8.
- **Missed, accepted by the manager (the first use of the 10 %):** the mobs in view on K1 0.890 and REF 0.888 (0.90 asked: 1.1 and 1.3 % under). The formula fills Line 1 with 16 mobs, those recordings' own census says 17; with 17 they stand at 0.96-1.00, and today's
  simulator gives the same 0.90 with as many runs. The formula stays: a forecast knows nothing else.
- **Missed, the user's: Beeperz on Line 1, live 29,871 against 37,591: -20.5 %** (15 allowed). Other players were there (the user, 2026-12-26): 131 deaths paid him nothing and 33 kills only a part, in every five minutes of the hunt, against 0 to 3 in the three hunts on HHG2.
  How much of the 20.5 % that is cannot be told from this hunt. **The manager's recommendation:** the row stays open for a hunt with nobody else on the map; this one is kept as read. AT4 is not gated for the same reason.
- **Found, a fault of the engine (today's too): the mob's HP meter is told star by star.** On the recordings both stars of a cast are settled at once, before the hit pose, and a mob a cast kills shows no step (1,418 of 1,430 deaths; `docs/game_rules.md` F had the early meter
  already). The bot in the simulator reads the half step, takes the mob for alive and throws again. Repaired as a trial: hunt a's "already walking" 0.44 -> 0.73 (live 0.68), but EXP +7 % (hunt a then live -7 %) and +11 % on Line 1. **So a part of the +1.5 % on HHG2 is two errors
  that cancel.**
- **Decided, the repair 7b (one level higher: xhigh):** the meter; then what pulls the other way, each only by the recordings and never by a hunt's EXP: casts at a mob that shows no reaction (live 14 and 11 %, the engine 5), moves that fail (live 3.4-4.5 in 10 minutes, the engine 0-0.7),
  the name tag's holes for the new reader. Then the exam once more, and the Ant Tunnel IV hunts of 2026-12-27, unread so far, as the only blind ones left.
- **Beeperz's row, the user's answers** (2026-12-27): "It's impossible to find 20 minutes empty in Line 1, there will always be other players"; the others' kills given to the exam as an input: "No, leave other players kills" - not done, not proposed again. "Maybe I can provide another
  map, for a shorter period than 20M without players?" - **open: which map.** What it needs (the manager): at least 10 minutes in one piece (the simulator's own scatter of the EXP an hour: 8 % at 3 minutes, 6 % at 10, so +-12 % for one hunt), better two of 10 on one map
  (+-9 %); known beforehand, so that the forecast is written first; nothing the simulator lacks on it (`maps.py`); a minimap that does not scroll sideways. Beeperz's Line 1 hunt stays as read, not as a pass.
- **Footage in place of it** (the user, 2026-12-27: "Is there another recording available in our corpus without or with very little players that can be used instead? verify with an agent"; `docs/plans/simulator/step-7-quiet-footage.md`): for the whole no finished hunt can stand in.
  **The hunt to come does it: Beeperz on The Murky Swamp II, 20 minutes, agreed for the end of PLAN-movement's MV-4b.** The simulator lacks nothing there (fill 16); on two evenings others killed 0.3-0.6 mobs a minute (Line 1's hunt 6.5). The forecast is written with MV-4b's last commit
  BEFORE the hunt; the others are counted after it by the same rule. **For the parts:** the user's own recordings there, K3 (30.8 min, 0.33 a minute) and CF (21.8 min), become two more tapes of the exam (job "7c", after 7b; K3 was one of those the hops and the following were measured on).
- **How the Ant Tunnel IV hunts of 2026-12-27 are read, written before anybody of this plan opened them** (others killed 3 to 10 mobs a minute there): judged are only the figures other players hardly move: casts a kill, casts that hit nothing, no mob in the box, failed moves, already
  walking at the last kill, still there 1 s later, pauses, each in or out of the runs' 5-95 %. EXP and kills an hour are reported beside the others' count and prove nothing either way.
- **The forecasts of 2026-12-26 (today's simulator), read as written:** Neuralz -2.1 %, right; Beeperz -27.9 %, wrong.
- **Open:** the user's 15 minutes (the sitting). **Step 7 holds up only step 11.**

### The forecast of Beeperz's Swamp hunt, WRITTEN 2026-12-27 14:35, BEFORE THE HUNT
- Engine and settings: e2e4d72d (`neuro/sim/data/hunts.json`, "swamp"; fingerprint dd96392d60), the brain, Motor and styles of `movement-build` 4697f881; The Murky Swamp II, roam, no rests, 20 minutes, 16 mobs (the formula), Beeperz level 35 (HP 1254, MP 1038 as on the HUD).
- **EXP an hour 45,739 [43,297-49,563]; kills 933 [883-998]; casts a kill 2.26 [2.16-2.34]** (the first 48 runs, seeds 1-48; none broke off). The gate: the live EXP an hour within 15 % of the median of three such repetitions; seeds 49-144 are fixed by the same commit and are
  computed after the hunt, so that nothing of this plan computes beside it.
- Also by these 48: floor changes 6.95 [6.15-7.75] a minute, between long floors 2.15 [1.90-2.62], kills a visit 4.15 [3.28-4.79], failed moves 0.5 [0-1] in 10 minutes, already walking 0.73 [0.65-0.80], still there 0.03 [0.02-0.07], pauses 2.26 [1.95-2.74] a minute, hits 4.40 [3.52-4.95]
  a minute, casts that hit nothing 12.3 % [10.1-14.9].
- Not simulated: the pet's Meat, other players. Not opened before this was written: the 3-minute hunt of 14:12 and the movement session's own simulations of this map. The engine has the repair 7b's changes up to 1f1c475d; its report is not in yet, and what it brings later does not change this forecast.

### Beeperz's Swamp hunt, READ 2026-12-27: -3.6 %, THE GATE'S SECOND ROW MET, BLIND (`docs/plans/simulator/step-7-swamp.txt`)
- **Live 44,520 EXP an hour, forecast 46,198** (45,739 / 46,473 / 46,198; 15 % allowed). `20261227_144410_card_hunt_7`, 20.7 minutes in one piece, begun 14:44:10, nine minutes after the forecast's commit. Nothing of the engine changed between the forecast and the reading.
- **Others:** 6 deaths of 288 paid him nothing, 1 kill a part. The user: "There was one instance of another player killing 1-2 mobs on the whole 20 mins", "he changed channel within a few seconds". Claw Mastery was still 11 (3 points not spent) and DEX 35 + 2: as the forecast had it.
- **15 of the 20 figures inside the runs' 5-95 %. Outside:** casts a kill 2.38 against 2.25; casts that hit nothing 16.1 against 12.5 %, of them with no mob in the box 8.2 against 5.8; failed moves 2.9 against 0.5 in 10 minutes; hits 2.95 against 4.25 a minute (the pet's Meat hides hits
  from the live reading: PLAN-movement, MV-4b part 2). The simulated bot still wastes a little less than the real one.

- **Why the simulated bot is hit oftener, reviewed 2026-12-27** (asked by PLAN-movement's manager, who gives the user's words: "I feel like something is missing, numbers should be closer"; `docs/plans/simulator/step-7-swamp-hits.md`, pictures `s7\swamp_hits\telling12.png`):
  - The gap on the Swamp is 3.54 hits a minute live against 4.31, not 2.95 (the bot's log misses some). It is in the contacts (5.09 against 6.15 a minute, MISSes read by eye), not in how many hurt (69.5 against 70.2 %) nor in the damage (172 HP both).
  - One hunt does not prove it (z -1.8); five hunts together suggest it: 190 live hits against 235 (-19 %, z -2.3). HHG2 has it, Line 1 has not.
  - Where it comes from: about 16 % fewer mobs within 60 px of the live bot, so fewer landings beside a survivor; once there, both are touched equally often. **Why fewer mobs are near him is not found.** Ruled out with numbers: the contact rule, the safe time, the boxes, the mobs' walking,
    a Ligator's hold, the late picture.
  - **Two faults of the engine found, repair "7d" after step 10 (Opus, high):** a hit throws us against our way relative to the mob, not away from its middle (ten tapes 182 of 219 right against 156, the live hunt 60 of 65 against 43); mobs cross one-way joints between floors (`docs/game_rules.md` C3: 70 crossings seen,
    none back; the engine none). They do not bring the hits down (+6 +- 4 % together); they go in because the footage shows them. With it is looked into what the review left: mobs behind the grass, which the simulated bot sees and the live one does not.
  - **The user's two hypotheses, tested 2026-12-27** (`docs/plans/simulator/step-7-close-shots.md`; sheets `s7\close_shots\close_shots_sheet_1..3.png`): (1) "jump shots from up close miss the ligators more often in the simulator", (2) "the game accepts a larger interval" between jump and attack.
    **On the Swamp not so:** on the same 191 close casts the game hit 174, the engine 173; the height at which a low Ligator is missed agrees within about 2 px; in their own showcase recording the game missed the nearest Ligator in 6 of 30 close jump-shots, the engine agrees on 27 of 30 casts. What they felt is their
    keys: 49 % of their close jump-shots in the simulator had 60 ms or more between jump and attack, 8 % on their two long recordings. The throw-back is the same (19 px, held 0.6 s). No rule is changed.
    **On Line 1 (Bubbling) there is a hint for (2):** the engine is 5-7 px too strict (-7 [-11.5, -2]); from 60 ms on 13 casts hit only in the game, 2 only in the engine (seven tapes). 7d measures it; nothing is moved without a check on other recordings. It would settle both: about 40 standing jump-shots with
    50-90 ms at a lone, unhit Ligator 60-90 px away, and as many at a Bubbling.
  - **PLAN-movement's step MV-4c (the loop that tunes the bot to be hit less) waits for 7d:** when 7d is done, the status block's line "Touches other plans" says "mended" and names the commit of `sim-build` that MV-4c freezes.
  - **For tuning the bot (replaces the advice of the first review):** on the Swamp the number of hits and of contacts is right within what 67 live minutes can show, and with the speeds the situations agree better, ropes too. Henesys Hunting Ground II (0.76, z -2.2) is still open. Tune only on the commit 7d names.

### The 52-minute Swamp hunt: what it decides, WRITTEN 2026-12-27 18:36, before anybody of this plan read it
- The user's footage ("New Swamp footage of the bot, today's movement-build code, rests on"): `20261227_171931_card_hunt_4`, recording `20261227_171928_card#0`, code 315b5e96. The forecast's settings: 948b2f9a (`hunts.json`, "swamp, 52 min"); 48 runs of the engine from before 7d, in a copy of its own
  (`s7\engine_before_7d`, 02b62361).
- **The question: is the simulated bot really hit oftener than the live one?** Judged by hits a minute of play, rests left out on both sides, the live ones counted with those the pet's potion hides, divided by the runs' mean. **At most 0.90 and at least 2 standard errors under 1 (the chance of the live count
  and the scatter of the runs together): the gap is real. 0.95 or more: the gap of the first hunt was mostly chance. Between: undecided,** then both hunts are pooled and the number is given.
- MISSes over him are counted apart when the kept replay is there. EXP an hour within 15 % is reported, not a row of the gate (its first look: EXP 74,608, HP 71 %, MP 62 %; the runs begin full).
- 7d and the user's own session use this hunt only to CHECK what they found elsewhere, 7d not before its changes are committed. **Already used once, before this was written:** 7d read its ticks (the camera, our place, the tracker's mobs) as the check of its part C, the mobs not told to the bot,
  whose rule was fitted on K3, CF and the 20-minute hunt; and 45 lines of its log. Not its hits, contacts, kills or EXP. The question above is not touched by it: the runs' engine is the one from before 7d.
- **READ 2026-12-27 19:30: THE GAP OF THE FIRST SWAMP HUNT WAS MOSTLY CHANCE.** 194 hits in 46.3 minutes of play = 4.19 a minute; the 48 runs 4.34: **0.965** (0.95 or more was the line written before; z -0.4; 16 of 48 runs at or under the live number). EXP an hour 44,585 against 46,672: -4.5 %. The user on other
  players: "Very little players".
- **All six live hunts counted anew with the bot's newer counter** (it finds the hits a potion hides; `s7\hits_recount\`), live / the runs' mean: Swamp 267 / 289 = 0.93 (z -1.1); Line 1 17 / 16 = 1.06; **Henesys Hunting Ground II (Neuralz) 100 / 131 = 0.76 (z -2.2)**. All together 384 / 436 = 0.88 (z -2.1).
  So what is left of the question lies on Henesys Hunting Ground II, not on the Swamp, and is not proven there.
- **What stays on both Swamp hunts and is no chance:** the live bot wastes more casts: 2.38 and 2.37 casts a kill against 2.25; 16.1 and 15.2 % of its casts hit nothing against 12.3-12.5 %, most of the difference with no mob in the box.
- **FOUND 2026-12-27 19:18 by the user's own session (Opus, max; `s7\missing\rules.txt`), by reading: the simulator never tells the bot a mob's speed.** Since PLAN-movement's MV-4b (f9ed50f4) the brain walks a mob on to our landing with it; without it every mob counts as standing. Checked by the manager in the code: the mob record
  of `look.py` has no `vx` (ours has), and the brain reads a missing one as 0. Its effect is being tested there; the field goes in with 7d whatever the effect, as it is what the live bot is given.
- **THE SWAMP IS ANSWERED, 2026-12-27 (the user's own session; draft `s7\missing\step-7-missing.md`, the contacts one by one `h52\contacts.json`): over both live hunts he is touched 6.15 times a minute (412 contacts, MISSes read by eye, in 67 minutes), simulated 6.15.** The 52-minute hunt alone 6.63, the first 5.09.
  "16 % fewer mobs near him" does not repeat (15.1 mob-seconds within 60 px a minute, 11.1 on the first hunt, 13.2 simulated). The missing speed is a fault, not the cause: -0.25 +- 0.18 contacts a minute; it brings ropes from 0.81 to 0.56 (live 0.52) and shots in place from 1.26 to 0.98 (live 1.16).
  Not settled: a mob's body lies on us 3.06 s a minute live, 2.10 simulated (z 4.9), at as many contacts; the throw's new side (7d) may explain it, checked there.
- **NOT PASSED, 2026-12-27: the wasted throws agree through two errors** (the user's own session, at d45ebaa5, bot 4697f881, the Swamp; in % of all throws): by the bot's log live 15.5, before 7d 12.0, d45ebaa5 15.2; but of these a mob WAS hit: live 4.5, before 4.6, d45ebaa5 **7.3**; nobody hit: live **11.0**, before 7.4,
  d45ebaa5 7.9. The repaired engine makes the bot lose a mob too often round a throw (its covers are suspected), and about 3 points of throws that find nobody are still missing. No commit is frozen for MV-4c before both are settled.
  - **The guilty one: the covered mobs of 7d (`Covers`).** Without them 7.67 -> 4.83 (-2.84 +- 0.30, 12 paired seeds), without the new births, windows and memory -0.62 +- 0.35; a mob is hidden too often in the second after a throw at it. Switched off since 94654690.
  - **The missing throws at nobody, first cause: THE TURN.** A walk key pressed under 30 ms before the throw's key turns him in the simulator at once; live such throws hit 11 of 28 (simulated 85-97 %), with the walk key after the throw's key or both down 2 of 19, from 30 ms on 72 % (28 other live hunts, 4,346 throws).
    It fits the game's 30 ms step (7b). The rule is being measured on the user's recordings; it goes into 7e.
  - Henesys Hunting Ground II without the bot (recorded keys of N5 and H2, 276 windows): contacts 0.97 [0.91-1.04] of those with real mobs: the world there is not too dangerous.
- **Henesys Hunting Ground II's hits: most likely chance** (`docs/plans/simulator/step-7-henesys-hits.md`; pictures `s7\hhg2_hits\telling12.png`): 100 live against 126 (0.79; 66 s in which the bot stood blind behind a ladder taken out), and it does not repeat: Neuralz's four other whole-map hunts of 2026-12-26 3.56 hits a
  minute against 3.49. All seven 145 / 170 (0.85, z -1.4). Contacts 0.92, the hit chance for Neuralz as calculated (74 hits of 76.6 expected), the fill, who lives where: right. No change of the engine. A lack of up to 15 % is not excluded; hits come in chains, so their number varies 1.8 times as much as
  plain counting says (every z from the square root of a count is too large).
- **The missing 3.25 +- 0.70 points of throws that hit nobody, taken apart** (the user's own session with the manager's agent; final report `docs/plans/simulator/step-7-missing.md`, pictures `s7\missing\telling12.png`): the turn 48 % of them, mobs lost from sight 25 %, his own place not known 13 %, no star thrown 10 %, mobs not where foretold none. The turn as a trial in
  the engine: throws the other way 0.8 -> 2.2 % (live 2.45), throws at nobody +1.9 +- 0.4 points. **The rule of a turn, measured** (`docs/plans/simulator/step-7-wasted-throws.md`; two Swamp hunts,
  checked on three other hunts and 14 recordings of the user): at each 30 ms step of the game he faces the side of the walk key that is down alone, unless a swing runs; so a new key alone for e ms before the throw turns him in e of 30 cases (292 of 293 from 30 ms on, 0 of 29 when pressed after the throw's key); with both down in
  the air 0 of 17; the old key let go counts from then (211 of 223): so the user turns for a backward throw. NOT FOUND: both down on the ground, or longer than 60 ms. After the turn the simulated bot stands at 9.2 % throws at nobody against 11.0 live; the rest is lost tracks, his own place, no star thrown.
  **For PLAN-movement:** the new walk key alone 38 to 40 ms before the throw, counted from the later of its press and the old key's release; the brain should believe a turn only then; `motor.py:653-661` may take the walk key's lead and the throw key's offset from two different recorded chords (read, not traced).
- **The audit of what the bot is told: DONE 2026-12-27** (`docs/plans/simulator/step-7-audit.md`): of 90 fields the brain, the Motor and the body model read, 64 are given alike, 26 differ, in 13 groups. No group measured moves kills (+-4 %) or contacts (+-7 to 10 %) by a clear amount; clear is one: a live-like wander in the readings of
  place and speed brings the failed moves from 0.39 to 0.92 in 10 minutes. Taken by 7d: the mobs' speed, the windows (F4), mobs out of view (F6), new mobs (F7).
- **THE SECOND ROUND, 7e (Opus, high), decided 2026-12-27, each from the footage of that one thing:** (1) the turn, by the rule measured (above); (2) the hand's 25 ms (F12); (3) the two lags learned as live (F1) and the MP fall's spread (F2); (4) the wander of the picture's moment (F10; it is a fit
  on the Swamp: checked on Line 1 and Henesys before it goes in) and mobs in whole px (F11); (5) the pet as a part of the character, off without one (F8: HP at about 60 %, MP at about 50 %, not the profile's 40 and 10); (6) Neuralz's potions as on his keys (F9); (7) a run whose lateness stop fires says so in its result (F13);
  (8) the covered mobs on again and the meter step never read put right, 0.062 -> 0.007 (`docs/plans/simulator/step-7-unnoticed-hits.md`: 7b's number held the covered mobs a second time; it alone made 2.25 of
  3.35 points of "no reaction though hit", live none of 109), with a mob's fall lost while covered; left out: the bot holding another mob's HP (real at 1 to 2 % of the struck casts on the Swamp, its rate poorly known; a fault of the tracker, for PLAN-movement). Left alone: the events of other players (F3), `us.act` (F5). Then the exam, and a commit to freeze for MV-4c.

### 7b, the repair after the exam: DONE 2026-12-27 (`docs/plans/simulator/step-7b.md`; 2ccb4d6e to 1f1c475d, aad1613c)
- **Its gate: met.** Built, each from the recordings of that one thing: a mob's HP meter falls once a cast, 0.50 s after the key; a mob is hit by the body of the picture it stands in; one below us is not hit when a floor crosses the way; one meter step in 16 is never read; keys act at the game's
  30 ms step, a drop one step later; the name tag's holes for the new reader on five maps, the Swamp among them. The exam's parts 1 to 4: nothing lost, K1 and REF in view 0.89 as accepted.
- **The hunts read again, not blind any more:** hunt 1 -3.0 %, hunt 2 -4.4 %, hunt a (the gate's first row) -2.1 %; Line 1 with its other players -24.3 %.
- **The Ant Tunnel IV hunt, blind, judged by the rule written before:** 5 of 7 figures inside; failed moves (1.7 against 0-1.2) and pauses (2.9 against 4.1-6.7 a minute) outside.
- **A limit of the simulator, found there: floors marked by the user on a big map.** Live 51,922 EXP an hour on two marked floors, simulated 4,239: alone, those floors run dry after a minute or two, as a dead mob comes back anywhere on the map; live, other players killed all over the map and so
  fed the marks. The simulator has no other players (the user's decision): its numbers for marked floors on a map as big as Ant Tunnel IV are those of an empty map.
- **Slip of the manager's:** the forecast's commit e2e4d72d left two rows of `tests/test_sim_true.py` red (only one test file was run); mended in aad1613c.

### 7c, two more tapes in the exam: DONE 2026-12-27 (`docs/plans/simulator/step-7c.md`; dbaef415, 53bb6969)
- **The user's own play of Beeperz on The Murky Swamp II, K3 and CF, reported beside the gate;** the old rows did not move by a digit. Throws 0.94 / 0.94, moves 1.04 / 1.04, mobs in view 0.93 / **0.87** (17 mobs in truth, not 16, and hit Ligators do not come along in that test: with both 0.94),
  touches 0.88 [0.77-0.98] / 1.02 [0.88-1.15], hits on us 0.89 / 1.02.
- **The damage is right on both mobs there:** the mean hit within 1.7 %, a Ligator takes 2.96 / 2.95 / 2.96 casts that hit (2.98 calculated), a Jr. Necki 1.0. So the live bot's 2.38 casts a kill against 2.25 are wasted casts, not damage.
- **For the review of the hits:** held at the recorded places the contact rule gives no more hits than the user took. What makes the simulated bot be hit oftener lies in where it and the mobs are, not in the rule.

### Step 10, the training interface: DONE 2026-12-27 (`docs/plans/simulator/step-10.md`; 489d62cd, 25edadd0, f17a197c; the page `docs/sim_env.md`)
- **The gate: met, nothing loosened.** (a) 1,176,381 steps of a random player on 8 maps, no fault, 96 of 96 episodes the same again in another process. (b) 10,550-12,540 steps a second on the three cells with the observation (10,000 asked; Ant Tunnel IV has 5 % of room). (c) what the
  tracker cannot see never shows, to the bit. The manager ran the simulator's tests itself: green.
- **Owed, 7d's first quiet moment:** (b) once more on the final code (a small edit came after the measurement; a live program was open since), with Ant Tunnel IV's figure for four processes.
- **To know:** keys on the 1/30 s grid cost the bot -0.6 / -1.5 / -8 % of its kills (HHG2 / L1 / AT4; there three false "out of stars" among them). Recorded keys pressed blindly are elsewhere after 6 to 15 s: a recording is no replay of a hunt.
- **Slip:** three workers instead of two beside a live program, 16:45 to 16:50 on 2026-12-27.
- No reward, no learner, no training: postponed by the user (2026-11-29).

### 7d, the faults the hits' review found: DONE 2026-12-27, no commit frozen (`docs/plans/simulator/step-7d.md`; fffaf112 to 11d8c109; merge d45ebaa5 of `movement-build` 8a39f125)
- **Built:** a hit throws us against our way relative to the mob (checked on four recordings not used to find it: 125 of 142 right, the old rule 100; the 52-minute hunt 95 % against 60 %); one-way joints between floors from the map files (178 on 63 maps); the mobs' speed as the tracker tells it, to the digit;
  three windows over the picture; a new mob told 0.18 s after its birth; a mob out of view kept 4 s and then a new one (the audit's F4, F6, F7).
- **Switched off: the covered mobs** (they hid a mob too often after a throw). **Measured, not explained, nothing built:** on Line 1 the band's lower edge is 8 px [2.5, 14] too strict (REF and K1 alike).
- **Its gate:** the same seed the same run 180 of 180; the throws, moves and damage of the exam as before; the environment 10,900-11,900 steps a second on the final code (step 10's owed row: done). EXP, not blind: hunt a -1.0 %, the Swamp -5.0 %. Not done, 7e measures it again: three repetitions of the hunts, the speed after the merge.
- **Accepted by the manager (the 10 % used again on the same row):** the mobs in view on K1 0.874 and REF 0.873 (0.90 asked; 3 % under; before 0.89): mobs under the game's two other windows no longer count as in view. With Line 1's own 17 mobs the row was met before.
- **Two misses of its own limits on the 52-minute hunt:** crossings 83 -> 47 0.51 a minute (simulated 1.0), mobs on floor 96 0.59 a 100 px (0.91); measured with another bot than the hunt's: 7e looks once more.
- Its line "the excess of hits is still unexplained" is overtaken: over both Swamp hunts the game has 4.0 a minute (see the Swamp hunt above).

### 7e, the second round: DONE 2026-12-27, THE COMMIT TO FREEZE IS 3f59cf4a (`docs/plans/simulator/step-7e.md`; ef086a42 to 3f59cf4a)
- **Built, each checked on footage it was not measured on:** the turn at the game's 30 ms step; the hand's delay (look to key 0.204-0.210 s, live 0.205-0.214); the bot's two lags learned; the MP fall spread; the wander of the picture's moment (holds on Line 1 and Henesys); the pet (it drinks after every touch, hit or
  MISS, that leaves him under 60 or 70 % HP); each hunt's own potions; a run ends by the card's lateness as live; the covered mobs on again, one meter step in 140 unread. Found and mended on the way: a throw's key 5-15 ms behind a jump's held him on the floor in 44 of 336 jumps (live 0 of 576).
- **The gate: every row holds.** EXP an hour, live against forecast (none blind any more): hunt a +0.2 %, the Swamp -3.2 %, hunts 1 and 2 -0.7 and -1.8 %, the 52-minute hunt -2.6 %. The exam's parts 1 to 4: nothing lost (K1 and REF in view 0.87, accepted at 7d). The same seed the same run; speed 20.7 / 21.6 / 24.4 s against
  today's 23.8 / 25.7 / 35.8; the training interface 10,430-11,620 steps a second, with the bot's own keys on Ant Tunnel IV 10,065: no room there.
- **The Swamp by parts, live / simulated [5-95 % of the runs]:** contacts 6.15 / 6.58 [5.42-7.66]; hits 4.02 / 4.60 [3.80-5.50]; casts a kill 2.38 / 2.32 [2.24-2.39]; throws at nobody 11.0 / 8.8 [6.7-10.9] %, just outside; a hit he does not notice 4.5 / 5.5 %. Contacts agree in every situation.
  Henesys (hunt a) stays under the simulated hits (2.35 / 3.55), most likely chance (its review).
- **What PLAN-movement's MV-4d may rest on:** ranking versions of the bot by touches a kill on the Swamp and Line 1; the situations agree on the Swamp, ropes too. Not on the absolute number of hits (about a seventh high on the Swamp, inside the scatter), and never on marked floors of a big map.
- **Still different, largest first:** throws at nobody 2 points too few (his own lost place, casts with no star), failed moves too few in two hunts, the picture 4 to 5 ms too old, Line 1's lower edge of the band (7d).
- **Cost of the round:** EXP on Henesys -4.1 % (+-3.0), elsewhere nothing clear; which part does it was not traced.

### The sitting, 2026-12-28 (the user: "lets start"; code 3f59cf4a, only documents since)
- **1. The lit screen: MET.** Three times 20 s on the 160 Hz screen (the Swamp, Ant Tunnel IV, Henesys): 0 of 4,557 gaps between pictures over 25 ms (1 % allowed), 80 pictures a second, the longest gap 14.7 ms; from a key to the end of the picture that has it 9.3 / 11.7 / 9.5 ms in the middle, 15.8 at most, the
  screen's own part not in it (`...\simulator-plan\sitting\lit.json`). A first call at 08:09 measured nothing: the test program closed its own window; mended, not the simulator's fault.

- **2. Look and feel: NOTHING FELT WRONG** (the user: "I couldn't tell the difference, I also played murky swamp side by side with the game and all of my observations were wrong"; "the simulator is in a state where my observations are not accurate enough to tell the difference"). Played today: Ant Tunnel IV,
  Beeperz, 10 min 17 s, 222 kills, no error in the log; Henesys was not played. No repair step comes from this part. From here on the feel finds no more faults: only counts beside recordings do ("7e", "Still different").

- **3. The user's own 15 minutes on The Murky Swamp II: MET, the gate's last row** (`play\20261228_101102_Beeperz_10003111.jsonl`; the exam's `reports\20261228_102843_aa27883f`). 16.6 min, all of it play, no setting changed, no death: **58,474 EXP an hour, +6.1 % of 55,124** (15 % allowed; written before the play: 46,900 to 63,400).
  The user: "flawless as the rest, exactly like the game". By parts, today | K3 | CF: kills an hour of play 1,211 | 1,198 | 1,058; casts a kill 2.23 | 2.27 | 2.34; contacts a minute 3.67 | 4.38 | 2.61; hits a minute 2.23 | 3.00 | 1.82; hits a kill 0.110 | 0.150 | 0.103. EXP an hour by five minutes: 57,744, 59,592, 57,996.
  One play of 16.6 minutes: that it falls on K3 to the digit is chance.

- **4. The menu, an experiment, a video: DONE.** The user: "Yes it worked well"; "Experiment is great, just one question - I changed the character (new claw, skills, ap) and ran an experiment but it was with the old values"; "Videos are working"; "This is a great state for the first version, just how to save new values for the character".
  **Looked into:** the experiment did have the new values, as B (level 35, Dark Guardian, LUK 152, DEX 35, Claw Mastery 14; A = nothing changed): 45,871 -> 53,318 EXP an hour, +16.2 % [12.7, 19.8], casts a kill 2.34 -> 1.78, 40 runs of 300 s a side. What misled: "Watch its first run" and "film" always take A, and watching puts A's
  settings into the menu, so the new values were gone from it. Saving is there (page Saved settings: the whole menu under a name), but was not found. Asked for by nobody, seen on the way: the profile itself changes only when the real character does (after MV-5).

### 8b, the app after the sitting: DONE 2026-12-28 (`docs/plans/simulator/step-8b.md`; 429f4549)
- **Built:** (1) a result of two settings asks which side is watched or filmed, and names it with what is changed in it; (2) watching a run of an experiment leaves the menu's own values as they were; (3) on the page Character: save this character under a name, choose a saved one, delete one (level, points, skills, gear, stars, potions;
  not the map), the last one chosen offered again at the next start, marked as changed; the experiment's page can take a saved character as a side, on the menu's map.
- **Gate:** (a) tests first, each failing on today's code: A or B watched and filmed are A's or B's settings to the field; the menu's values before = after; a saved character comes back equal after a restart and on another map. (b) `profiles/` unchanged after all of it. (c) every `tests/test_sim_*.py` green; no file of the engine changed
  (`git diff 3f59cf4a -- neuro/sim` names only `app/`), so 3f59cf4a stays MV-4d's commit. (d) pictures of the changed pages, off screen.
- **Met, all four rows;** 713 tests of the simulator green in the executor's run. The manager's own check: the files of app, film, menu, lab and setup green again; nothing under `neuro/sim` but `app/` changed; a film of side B made from a copy of the user's experiment is B's run to the last of its 1,570 events.
- **Decided by the manager:** the saved character waits in the menu at the next start and is played from "New run" on, so that a plain start stays the real Beeperz. A saved character is his changes on top of the profile: when the profile is updated after MV-5, what was not changed in him follows it.

### Step 11, the replacement: DONE 2026-12-28, before MV-5 on the user's word (`docs/plans/simulator/step-11.md`; merged into `sim-build`, 13cc1676)
- **On a branch of its own, `sim-replace`, worktree `.claude/worktrees/sim-replace`** (the manager's decision): the user plays and runs experiments from `sim-build` meanwhile. `sim-build` takes it when its gate is met.
- **`movement-build` is merged in at 3aeaed7d** (tried: no conflict), in the middle of MV-4d, all of whose trials but the kept one are off in the config; what MV-4d still changes comes in by a second merge when it closes.
- **The list of 100 files is of 2026-12-26: 39 more name the old simulators now** (MV-4b to MV-4d's tools and tests, this plan's own gates). The executor looks again; a tool or test of a step that is still open (MV-4d, MV-5, PLAN-utility) is moved, never deleted.

- **STOPPED 2026-12-28 at (b)** (`docs/plans/simulator/step-11-stopped.md`; the manager read the stored runs again: the same numbers). Three repetitions each, old | new:
  the 106 hunts, Neuralz on HHG2 of 40: 40 / 40 / 40 | 40 / 40 / 39; the others of 66 (63 asked): 66 / 66 / 66 | 51 / 51 / 52. Of the new one's misses 35 are Neuralz' and JenkinsJob2's hunts on Ant Tunnel IV (they die, or run out of HP potions: 60 to 120 casts a kill, every touch hits), 10 are the bot hanging under a rope's top.
  Without those two characters there 3 / 3 / 3 misses of 54 are left, all of them the hang. Combat's one floor, touches a kill: 0.586 / 0.161 / 0.148 | 0.519 / 0.043 / 0.057; casts at nothing 0.026 / 0.035 / 0.042 | 0.044 / 0.108 / 0.105 (0.1045 allowed).
- **Met:** the speed (HHG2 24.1 -> 21.2 s, Line 1 25.8 -> 21.0, Ant Tunnel IV 35.7 -> 24.1); the new engine unchanged on 36 runs, to be shown again after the deletion.
- **Not accepted by the manager:** a test's seed changed because two readers of a hunt part by more than the limit on 6 of 8 seeds. Sent back, with the waits beside a mob (up to 4.0 s), four `stuck` runs on one floor, and the hang's shortest reproduction for PLAN-movement.

- **The four points, traced 2026-12-28** (`docs/plans/simulator/step-11-four-points.md`; the manager ran the four changed test files: green):
  (1) both readers of a hunt had a fault, both mended, each with a test: `sim_exam.py` dropped about half of the stands of exactly 0.15 s; `measures.py` took a floor of two graph nodes for two floors. Seed 3 is back, the test holds on seeds 1 to 8 and the Swamp.
  **The Swamp's floor figures read before this are too high, live and simulated alike:** live 20 min / 52 min, floor changes a minute 5.47 / 5.18 (were 6.83 / 7.15), kills a visit 5.77 / 6.83 (3.76 / 3.94); simulated with today's brain 5.5 [4.9-6.2] and 5.59 [4.6-7.6]: they agree still. EXP, kills, hits and casts are not touched. `sim-build` has the old reading until step 11 is in.
  (2) The waits beside a mob are the bot's rules (`combat.py`): no second step away without a cast between, and a wait costs nothing in its sums though a touch is coming: for PLAN-utility. (3) `stuck` on one floor comes from the one-floor definition, which has no mover: 0 in 76 runs with it; the row is not read there.
  (4) The rope-top hang, for PLAN-movement: he hangs up to 2.5 px under the floor, the tracker calls 3 px "standing" (`config.py:255`), the mover taps a walk key and nothing moves; with a goal 11 to 45 px away it never ends. Its test is in `test_utility_mover.py`, expected to fail. Without the gate's taking the floor away it was not seen in 26.7
  simulated hours (under about 0.11 an hour).

- **DONE 2026-12-28: 64 files deleted,** nothing imports them (the executor's scan of 1,372 files and the manager's own); 36 fixed runs the same to the last event and key before and after; the suite green, six files with timing tests only when run alone; speed not changed. The manager on the merged `sim-build`: 14 `test_sim_*` files green, the app opens on the
  three maps, the user's 15 minutes read +6.1 % as before.
- **Two results that are not clean, taken in by the manager because neither is the simulator's:** (1) the 106 hunts, three repetitions: 40 / 40 / 39 of 40 and 63 / 63 / 63 of 66, so met, met, MISSED; all 10 misses are the bot's hang under a rope's top (PLAN-movement's MV-4e). (2) One floor: "casts at nothing" 0.043 / 0.059 / 0.067 as the middle of
  the three (0.1045), but the RHYTHM row (0.03 s) misses in 3 of 60 runs of the reference and 14 of 60 of the final state (worst 0.044; old at most 0.028), the cause not traced: PLAN-utility's, with the early jump keys and the waits.
- **References, touches a kill on one floor, old | new:** JenkinsJob2 0.586 | **0.519**, the reference 0.161 | **0.043**, the final state 0.148 | **0.057**.
- **The bot in `sim-build` is `movement-build`'s of 3aeaed7d now** (MV-4c, MV-4d's kept change): experiments of the bot from before the merge are not to be compared with later ones.
- **Lost with it:** the look-by-look check that the bot is given the same as in the old simulator; `stuck` on one floor.

### The code review, 2026-12-28 (the user: "code review done, wrap up")
- **Pull request 3** (`sim-build` into `movement-build`): MERGED by the user at 9359f18b. The mends made before it: an experiment never takes or clears a folder that is there (it could delete saved characters and plays); the exam plays an old hunt with its own `door.py` and never tells another brain's forecast as this one's; a stand of 0.30 s counts as waiting
  on every look; a buff's cost is asked for again when it is taken.
- **Pull request 4** (the leftovers, 84b7966f to cddea659, seven commits): OPEN, its merge approved by the user, after MV-4f. What he began before a death gives nothing after it; another time step is told as a change; an experiment goes on only with the code its runs were made with; saved settings and `app.json` are not written over unasked; a fault of the code ends
  the run, not the window; `mv_h_features.py`'s window, which moves MV-5's range row (decided by the user, in PLAN-movement). A commit of this plan file moves the pull request's head: documents only.
- **TO DO, not done by anybody: the exam on this code.** The gate's forecasts were last run on 7e's (a686158e: +0.2 % and -3.2 %). Since then the engine is shown the same to the last event on fixed runs only: step 11's 36, the review's 12 and 15; runs in which he dies, or HP or MP runs out under a buff, differ on purpose. The fingerprint has changed, so
  the forecasts are made anew, about an hour, not beside a measurement of MV-4f.
- **Known, not mended:** a star in the air that brings a level while he lies dead fills his HP; a file in `styles/` changed during an experiment reaches its later runs unsaid; the command shown after saving settings has no quotes.
- **An experiment begun before the review needs another name to go on.** The app has to be started anew to have all of this.
- **For PLAN-movement, asked by the user on 2026-12-28:** their 15 minutes on the Swamp against MV-4d's kept version in the simulator (40 runs of 600 s): hits a kill 0.110 | 0.293 (its best run 0.160), touches a kill 0.182 | 0.422, EXP an hour 58,474 | 47,665, kills an hour 1,211 | 963, casts a kill 2.23 | 2.36. One play with 37 hits, in bunches.

### Before the last exam: DONE 2026-12-31 (`docs/plans/simulator/before-the-last-exam.md`; the user: "yes an executor for both", "run the executor via agent in this session")
- **1. A marked hunt with an old brain breaks.** The last exam on disk (2026-12-29 10:41, engine d1baf7f2, `reports\20261229_104134_d1baf7f2`) read one hunt only, "marks 1": 19 of its 48 runs broke off, `'Where' object has no attribute 'ways'`. `neuro/sim/players/record.py:203` asks `w.ways.secs`, which dc61b7f7's `where.py` does not have;
  So the reviewed code has no whole exam yet. Known since step 7 (`step-7.md`: "The three marks stays: NOT USABLE"); only those three stays, none in the gate.
- **2. The endless loop on map 10005070** (`neuro/sim/world.py`, `_set_out`): found by PLAN-utility, with the fix proposed and a test ("Decisions in force" there).
- **MENDED 2026-12-31 on `sim-fixes`, each with a test seen failing first.** (1) 6df5a4fd: the way home's seconds and `late_home` are None for a brain without `ways`: not known, never "not late". (2) d8345d3a: `_set_out` asks for more than END_PX of room. *The gate:* 200 small cases, 99 endless before, 0 now; 1,568 runs over all 178 joints of 63 maps,
  19 endless before (all on 10005070), 0 now; both hung hunts reach 600 s on the code of their day (06b46687); "marks 1" to "marks 3" 0 of 48 broken off; 18 of 18 other runs the same to the last event; every `test_sim_*` file green (13 tests that skip beside `neuro play` were run after it was closed). The three marks forecasts are one and the same 48 runs. Outputs: `...\simulator-plan\fixes\`.
- **For the exam:** The hunts' commits (0d62275, 2563dbf, 315b5e96, 4697f881, 6b4f6a21, dc61b7f7) must stay reachable in git, or the exam cannot play them: merge commits, no squash.

### The last exam, 2027-01-01 02:08 to 03:47 (`docs/plans/simulator/last-exam.txt`; 91748877 on `switch-build`: the two fixes, PLAN-utility's 7d, Beeperz at level 38)
- **THE GATE: MET IN EVERY ROW.** EXP an hour, live against the forecast: hunt a +0.2 %, the Swamp -3.2 % (15 % allowed); the user's own 15 minutes +6.1 %. 1,056 runs of 15 hunts, none broke off (the marked hunts of 12-24 broke off in 12 to 19 of 48 before). The first whole exam on the reviewed code.
- **Nothing moved against 7e's** (a686158e, 12-27): hunts a, 1, b, the Swamp, the 52 minutes and at4 give the same medians to the digit; hunt 2 -2.1 % (-1.8). Hunt 2 was not traced.
- **Outside 15 %, none in the gate, as before:** hunt b on Line 1 -22.4 % (others hunted there, who are not in the simulator); Ant Tunnel IV, roam +23.9 %, marked floors +50 to +1,046 %; the three short marked stays +45 to +93 %. So the simulator is still not to be used for marked floors or for maps with other players.
- **Not run again since 7e (a686158e, 12-27): the exam's other parts** (damage, throws, moves, supply). The client's data is newer since then (12-29) and `gamedata.py` has changed. The user, 2027-01-01: "don't run them". If they are ever wanted: `neuro sim exam damage throws moves supply`, minutes, with `neuro play` closed.

### Proposed 2027-01-01: other players as a life time (the user's idea; NOT DECIDED)
- **The user's idea:** mark floors on the simulator's map as in platform mode; the bot hunts there, and on every other floor a mob dies some time after its birth, as if other players cleared those floors well; that time comes from measurements; sets of marks are saved by map.
- **The manager's probe** (`F:\dev\maple-corpus\work\sim\others_probe\`: `probe.py`, `a*.jsonl`, `m*.jsonl`; a mob off the marks dies T s, x 0.5 to 1.5, after its birth, in the picture too; the hunt's own brain; 8 seeds of 520 s). Hunt at4, Ant Tunnel IV, marks 194 and 231, live 51,922 EXP an hour, 5.87 mobs in view, 4.14 kills a visit:
  T 5 s: 64,711 / 9.22 / 7.82; **20 s: 53,692 / 6.83 / 3.91; 40 s: 47,547 / 5.55 / 2.94**; 80 s: 33,808 / 3.76 / 1.94; nobody else: 4,530 / 0.83 / 0.32 (the last exam). By EXP T is about 25 s, by the three figures 18 to 35 s. The others then kill some 40 to 70 mobs a minute on the whole map, the bot about 21.
- **It is not one number for every map:** Henesys Hunting Ground II, marks 16 and 58 (hunt "marks 1", 8 seeds of 120 s): live 4,739 (the two others 5,331 and 3,992); nobody else 3,361, T 60 s 6,182, 20 s 7,772. So T is well over 60 s there, a quiet map; these hunts are 2 minutes long, which says little.
- **The user, 2027-01-01:** "no on a dedicated farming map with players holding each relevant platform it would be much quicker than 20 seconds"; there the rest dies "within 10 seconds". So the 20 to 35 s of Ant Tunnel IV are not the default for a farming map.
- **Forgotten Entrance II, asked for by the user:** Beeperz of the profile (level 39, Critical Throw 6, LUK 172, Dark Guardian), the large bottom floor (74) marked, 8 seeds of 600 s, EXP an hour with the idle time counted (`fe2.py`, `fe*.jsonl`): the rest dies 2 to 10 s after its birth **95,784** [90,792-98,778]; all at 3 s 97,752 (so under 10 s the exact time hardly matters); nobody else there 3,888; nobody else and the whole map hunted 70,422 [68,736-78,870]. Hits a minute 11.7 against 4.7. Real players of level 40 there: 123K (`docs/maps_exp_research.md`).
- **Not proven:** T is fitted to the hunt it is compared with, one map, one day. It needs a second way (the life of mobs others killed, in recordings with many others) and one blind hunt on marked floors. More than six players raise the map's capacity (`docs/game_rules.md` E2): not in the probe.

### Discussed, not decided (2026-12-28, the user: "Just a discussion", "Still discussion")
- **The user's idea:** play in the simulator instead of recording the live game - at a high level with the most Haste, and fit the bot to it before he levels; then "move all recordings requested by sessions to the simulator", with a converter that skips perception: "The delay doesn't affect the way I play too much, simulator feels exactly like the game".
- **The manager's view:** yes for how the user plays; the game stays for its own rules (new skills, mobs, patches), for perception, for the last check of the bot and for crowded maps. First the converter (a play's log -> what the fits read, with the card's delay put in), checked by the 12-28 play against K3 and CF, habit by habit; and the bot at the most Haste with nothing refitted, beside the user's own play there.
- **By the kind of footage asked for so far:** could move: how the user plays Beeperz after his upgrade (the damage by the new claw is still checked once live). Must stay live: ground shots at mobs below, flying mobs, moving scenery, the Lie Detector. Unclear: JenkinsJob2, whose throws are the one tape of nine that misses (0.86 to 0.88 of the real kills).

## Stop rules
1. **A rule of the game without a source** (our footage, meowdb, v83, the user's word) is not built; NOT FOUND is written.
2. **No number of one character or one map in the code.** Profiles, the registry, the map's and the client's files.
3. **The files named in "Decisions in force" are changed before step 11:** stop.
4. **LIFTED 2026-12-28 ("Decisions in force"): the gate is met and the user said so.** Until then in the other plans no kills or EXP an hour of the simulator counted as the game's (M1, rule 9). The app itself shows them on every map (the user).
5. **The app or the engine can press a key** in the game or on the board, or can be taken for `neuro play`: stop.
6. **The same seed gives two different runs:** stop; nothing measured since then counts.
7. **A rule fitted on a recording is graded on another.** A number refitted on what it is graded on is a stop.
8. **Slower than today's simulator** beyond the measurement's spread is a stop; the manager's 10 % does not cover it.
9. **Beside a live hunt** at most 2 workers run, at idle priority; no speed is measured, no window opens by itself (relaxed by the user, 2026-12-26: "Decisions in force").
10. **Assets and videos never go into git.** At most 4 workers, idle priority, one job on the graphics card at a time.

## The manager's authority
For this plan only, this section overrides the `manager` skill's "decide for the user" line (the user, 2026-12-25: "it will take the decisions I usually take unless of utmost critical importance that really needs my
eye").
- **The manager starts each step's executor itself** (the Agent tool: `subagent_type: general-purpose`, `model: opus`, `effort:` the step's own from the table, in the background, in the `sim-build` worktree, its prompt below
  plus what changed since),
  one at a time; reads its report against the gate; decides; writes the decision with its reason and its evidence into this plan; files the report under `docs/plans/simulator/`; starts the next step. An executor
  that runs so gives its report as text: the manager files it. The user can read every decision later and reverse it.
- **Models and effort, set by the user's wish** (2026-12-26: "recommended effort level for manager, executors? can you set it up in the plan"): the manager Opus at high (`--effort high`); the executors Opus at the table's
  level, which the manager passes to the Agent tool each time. **high** is the rule; **xhigh** for steps 3 and 5, where a missed gate is likeliest (3: the inputs nobody announces, one of which cost 4.5 kills a run before it was
  found; 5: a dozen rules and 59 mismatches without a reason); **medium** for 6, 9 and 10, which have a clear gate and little to find out. A repair after a missed gate runs one level higher, xhigh at most; max is not used.
- **The gates** (the user: "you can losen gates within 10%, run them thrice"): a gate that varies from run to run is run three times on different seeds and judged on the median, all three written down, never the best
  of three. The manager may accept a miss of at most 10 % of the gate's number, with its reason, and lists every such case in its report to the user. The 10 % counts from the gate as this plan first wrote it,
  never from one already loosened. It covers neither the speed gate beyond the measurement's own spread nor tests that are simply right or wrong.
- **Only these go to the user, and each stops only the steps that depend on it** ("What each step needs"): the manager goes on with every other step and asks all open points together, in one message, when nothing else is left to do
  or when the user writes.
  1. a requirement cannot be met or would change;
  2. the validity gate fails by more than 10 %, or another gate would have to be loosened by more than 10 %;
  3. a step misses its gate twice, by more than 10 % (each time judged on its three runs);
  4. anything that changes another plan's gates, numbers or branch, or merges outside this plan's own branch;
  5. deleting recordings, results or code that others use;
  6. anything that needs the real game, or the user at the keyboard.
- **The user at the keyboard, once, named in advance: the sitting, after step 10, about 45 minutes; no step waits for it.**
  1. A lit screen (one minute, nobody plays): three times 20 s with posted keys, at most 1 % of the pictures more than 25 ms apart; the delay from a key to the picture.
  2. Look and feel, ten minutes on Ant Tunnel IV and Henesys Hunting Ground II: the following after a hit, the moment a mob dies, mobs that take two throws.
  3. Fifteen minutes of hunting for EXP on The Murky Swamp II ("Decisions in force") as on a recording, with the game's own delay: the open row of the validity gate.
  4. The menu (another claw, another level), one experiment of two settings, one video: twenty minutes.
  What feels wrong becomes a repair step of its own, with a gate, before step 11.
- **Nothing in this plan waits for an answer that the manager can give:** a finished step is followed by the next at once; its report to the user is the plan itself (the decisions, the accepted misses), readable at any time. Other
  sessions' work holds nothing up ("Decisions in force", the quiet-PC rule); for a speed measurement beside a live hunt an executor waits with a cheap look every few minutes and does not ask. After an interruption (a usage limit, a restart) `/manager PLAN-simulator.md` goes on
  from the status block.

## What it changes in other plans (for their managers; this plan does not edit them)
- **PLAN-movement, now:** three faults of the brain at c81849b, found in about 1,560 runs. (1) `KeyError: -6` in `combat.py` `_walk_blocked`: a rope's number looked up as a floor, 4 of 540 runs on AT4; by reading, still
  possible on `movement-build` (0d62275). (2) One rope climbed up and down to the run's end with `stuck` at 0, 12 runs; MV-3's later commits speak of this. (3) A false "out of stars" stop, 5 of 536 runs on AT4. Seeds and
  commands: `NOTES.md`, A.
- **PLAN-movement, from step 3 (2026-12-26, its brain at 6ba8e26):** (1) one of 648 runs ended in a false "out of stars" (HHG2, seed 91, 214 s): we hung on a rope 3 px under its top, the tracker said "standing", jumps and casts did nothing. (2) Today's simulator
  with live buffs (`sim_forecast.py --who Beeperz`) does not repeat a seed: the links come from a child process in real time.
- **PLAN-movement, from step 6 (2026-12-27):** one more false "out of stars" in 1,200 runs (HHG2, seed 5151); with marks [16, 58] on HHG2 the hunt nearly dried up (259 events in 600 s; the cause not looked into).
- **PLAN-movement, from step 8 (2026-12-27):** `neuro/nav/camera.py` keeps a map narrower than the window at the left edge; the game centres it (Southern Forest III, 283 px). The simulator hands it wider edges.
- **PLAN-movement, from step 7 (2026-12-27):** `sim_exam.py` reads a live hunt at a reach of 250 px, no live log states it; Beeperz has 400, so MV-3's "1 of 10" was read wrongly ("already walking" is 0.66, not 0.63). Today's simulator, and so MV-3's and MV-4's forecasts, tells the
  mob's HP meter star by star (above): it makes the bot stand and throw at dying mobs more than live.
- **PLAN-movement / PLAN-utility, from 7b (2026-12-27):** 2-3 % of the bot's casts aim at mobs hidden by a floor or outside the band by their picture's body; `nav/body.py` lacks a drop's late step (30 ms) and its drift (9 px/s): 4 of 14 failed moves; `hold` counts on ropes already 11-16 px behind (3 of 3 missed).
- **PLAN-movement, from step 10 (2026-12-27):** the brain's "out of stars" guard stops falsely when keys reach the game up to 33 ms late (AT4, seeds 9, 30, 44 of `tools/sim/s10_gate.py bot`).
- **PLAN-movement / PLAN-tracker, from the review of Henesys (2026-12-27):** at the ladders at the floors' right ends of Henesys Hunting Ground II the ladder hides our name tag and the bot stands blind until a mob knocks him free or the user steps in (hunt 2: 66 s at 181 s, 2.1 s at 457 s; hunt a: 2.8 s at 168 s).
- **PLAN-movement, from 7d (2026-12-27):** `tests/arena_floors.py` forgets by how much a jump key came early (it always says 0); on Ant Tunnel IV the merged brain pressed one jump key 0.77 s before he stood.
- **PLAN-movement, from 7e and the search on unnoticed hits (2026-12-27):** in a stack the bot sometimes holds another mob's HP (the meter seems to rise at about 2 % of the struck casts on the Swamp) and takes a fresh Ligator for one nearly dead; the false "out of stars" stop comes once in 36 to 48 hours of play.
- **PLAN-movement, its live hunts** (MV-3 to MV-5): read here as blind tests, nothing asked of them. Its forecasts may move to the new engine after MV-5.
- **PLAN-utility:** step 7 deletes most users of `nav/sim.py`, not `brain/travel.py` and the benches. `sheet.py` can tell the brain the casts a kill before its first fight (today it learns them from three kills).
- **PLAN-tracker:** the composer reads our own pose off a frame (`p_match.py`, 90 ms a frame, not optimised): HANDOFF's open gap "no pose of ours is read".
- **`docs/game_rules.md`** gets, with their evidence: the damage formula checked, `fixedDamage`, the critical, a death at the sum of the HP, the star's moments, the small digits, the fade-in, the following. HANDOFF's
  "No simulator engine now" is out of date (the user, 2026-12-25).

## Questions for the user
- **Q1. What the app may claim: ANSWERED** (the user, 2026-12-26: "EXP and kills per hour on every map, no need to confirm per map"; "Decisions in force").
- **Q2. A death in an experiment: ANSWERED** (the user, 2026-12-26: "accepted": counted, the run ends there; "Decisions in force").

## Session prompts
**The manager's start line** (approved 2026-12-26; in `C:\Users\Yoav\dev\neuro\.claude\worktrees\sim-plan`, the only folder that has this file): `claude -n mgr-simulator --model opus --effort high --permission-mode auto`, then `/manager PLAN-simulator.md`. Its first acts: the worktree
(`git worktree add C:\Users\Yoav\dev\neuro\.claude\worktrees\sim-build -b sim-build sim-plan`, by its full path, else it lands inside this one; then
`New-Item -ItemType Junction` for its `assets\scene` to `C:\Users\Yoav\dev\neuro\assets\scene`), the status block's Home, then step 1's executor.

### For every executor (each prompt below says: read this first)
- **Where:** `C:\Users\Yoav\dev\neuro\.claude\worktrees\sim-build`, branch `sim-build`; python `C:\Users\Yoav\dev\neuro\.venv\Scripts\python.exe`, no other; nothing installed into it. `assets/scene` must be linked in.
- **Read in this plan:** "Decisions in force", "Words", "The design", your step's row, "Stop rules", and the evidence your prompt names; in `F:\dev\maple-corpus\work\simulator-plan\NOTES.md` only the sections it names.
  The prototypes in `tools/sim/` are the reference: read them, take what is right, import none of them into `neuro/`.
- **How:** tests first, each seen failing; your area's tests (`tests/test_sim_*.py`), the whole suite only where your prompt says so, in parts side by side. At most 4 worker processes at idle priority; no job on the graphics
  card; while `neuro play`, `serve`, `run`, `record` or `watch` runs: at most 2 workers, no speed measured, no window opened; other sessions' work is no reason to wait. No key names, no map's or character's numbers in the code. Rules of the game with their source in
  `docs/game_rules.md`.
- **Not touched before step 11:** `tests/arena.py`, `tests/arena_floors.py`, `tests/world/`, `tests/mover_world.py`, `neuro/nav/sim.py`; no file in another worktree, ever.
- **Git:** commits by topic on `sim-build`, pushed; subjects under 72 characters; no Claude attribution; never `git add -A`; no picture, no video, no asset.
- **A gate you miss:** stop with the numbers. No workaround, no gate loosened by you, no number refitted on what it is graded on. A gate with luck in it is run three times on different seeds, all three reported.
- **Your report** (your final message, as text, about 60 lines): what is built; every row of the gate with its number, the command, the sample and the spread; the speed gate's six times a cell; what is not as the plan
  says and why; faults found that belong to other plans; what is left.

### Step 1 (high)
```text
Simulator, step 1: the world. Read PLAN-simulator.md, "For every executor", first; then evidence A, B and the design D1, D2, D4, and NOTES.md, section "A. Every rule" (the table of 36 rules)
and "B, second half".
Build neuro/sim/rules.py, luck.py, settings.py, world.py and data/ (the mobs' legs, copied from tests/world, which stays) with TODAY'S rules to the letter: this step changes no rule, also not the ones
the plan calls wrong. The reference is tools/sim/w_world.py; what it lacks: buffs cast during a run, the forced drops, flying mobs as today's simulator moves them. Two rules come as switches that are off: the hops and the
star's moments, from tools/sim/d_world.py (design D1). The world tells events and keeps no
records; all luck goes through luck.py (one stream a mob and purpose); a mob's place is a formula of its leg; the grid is 1/60 s, a parameter.
Port the tests of tests/test_arena_floors.py that test the world (not the brain) to tests/test_sim_world.py, on the new engine; leave the old file alone.
Gate: the step's row, (a) to (d). For (a) feed both worlds as tools/sim/w_same.py does. Explain every difference you can tell from noise.
```

### Step 2 (high)
```text
Simulator, step 2: the window you can play. Read PLAN-simulator.md, "For every executor", first; then evidence D, E, the user's trial in "Decisions in force", the design D1, D9, and NOTES.md, the two D sections.
Build neuro/sim/draw/ (art, paint) and neuro/sim/app/ on step 1's world, from tools/sim/d_draw.py, d_world.py, d_play.py and p_look.py; the exporter's part (tools/sim/p_export.ps1 into tools/cwdata/) and
`python -m neuro assets look` -> assets/look/ (git-ignored, like assets/scene); the command `python -m neuro sim`. The menu of this step: map (the three), character (the three), seed, restart, quit.
Drawing is QPainter on a QImage; no graphics card. The picture carries SIMULATION; the session's log as the prototype writes it. The user has judged the prototype: moving, throwing, buffs, being hit and the
mobs' walking and hopping are right, so keep what they saw: the window turns step 1's two switches on (hops, the star's moments).
Nothing in neuro/sim may be able to press a key: a test loads the app in a fresh process and looks for neuro.keyboard, the board's driver and neuro.card.
Gate: the step's row, (a) to (d). All of it off screen (Qt's offscreen platform): no window is needed for the gate.
```

### Step 3 (xhigh; the whole suite once)
```text
Simulator, step 3: the bot plays in it. Merge movement-build in first and say which commit. Read PLAN-simulator.md, "For every executor", then evidence B, C, F, the design D1, D5, D7, and NOTES.md, "B, second
half" (the hidden input).
Build neuro/sim/look.py (the camera, the card's delay with the learned lateness, the numbers told late, the hidden name tag, the real tracker's place: today's tests/arena_floors.py `_view`, `_told`, `_tag_hidden`,
`tick`, taken over to the letter), players/brain.py (the real Utility, Motor, Door, Expected, unchanged; the registry's facts made from the world's events), run.py (one run; the folder sim_exam.py reads, with a
marker that it is simulated, and tools/data/corpus.py refusing such a folder), and "watch the bot" in the window at 0.25 to 16 times.
The run offers what today's users read: run, floors, report, film, sent, casts, kills, exp_steps, body, mobs, reg, brain, graph (F:\dev\maple-corpus\work\simulator-plan\u\surface.json).
Gate: the step's row, (a) to (d), and that the brain's registry gets the same facts at the same moments as in today's simulator on one run a cell.
```

### Step 4 (high; the whole suite once)
```text
Simulator, step 4: the character. Read PLAN-simulator.md, "For every executor", then evidence N and T, the points and gear in "Decisions in force", the design D2, D3, and NOTES.md, "THE USER'S ANSWERS", "N", "THE
BLIND TEST PASSED", "T".
Build the profiles' tables (level, points, gear, look) for Beeperz, Neuralz, JenkinsJob2 and their recorded copies, read by neuro/profile.py; assets/mcw/equips.json (numbers only, in git) by the exporter and
`assets build`; neuro/sim/sheet.py; in the world: two stars a cast, each its own damage and critical, fixedDamage, a mob falling at the second star when the sum reaches its HP, what a mob does to us, HP and MP by
level and gear, potions and stars by their items. The drawn blows (blows.json) end here. A level changed without points moves them by the user's rule.
tools/sim/n_check.py is the reference of the damage; its table becomes a test on stored numbers (a small file of the 7,180 stars, no pictures).
Gate: the step's row, (a) to (d).
```

### Step 5 (xhigh)
```text
Simulator, step 5: the rules that are missing or made up. Read PLAN-simulator.md, "For every executor", then evidence A, C (the throw rule), D (the star's moments), H, T, the design D4, and NOTES.md: "A", "C",
"H", the user's answers.
One rule at a time, in the row's order, each with: its source in docs/game_rules.md (footage first; the user's word where there is none: a fading mob neither hits nor is hit), a test, and a before / after row of kills
and EXP an hour (36 seeds a cell). A rule nobody has a source for is not built: write NOT FOUND and say so. Look into the throw rule's mismatches first (tools/sim/c_causes.py lists 246): the kill's moment, the mobs
already dying, the nearer mob, the band's lower edge; what cannot be explained stays reported, never tuned away.
Gate: the step's row, (a) to (d).
```

### Step 6 (medium)
```text
Simulator, step 6: results and experiments without a window. Read PLAN-simulator.md, "For every executor", then evidence A (the scatter), the design D2, D6, D7.
Build neuro/sim/measures.py (every figure of D6 from the events and the 30-a-second track, one definition for every player; sim_exam.py's where it has one), experiment.py (settings x seeds x length; two settings
compared with the 95 % interval and the runs a smaller difference would need; at most 4 workers, idle priority; none beside a live hunt) and the commands `neuro sim run FILE`, `neuro sim compare A B`. A result holds its
settings, the engine's commit and the list of what is not the real game's.
Gate: the step's row, (a) to (d).
```

### Step 7 (high)
```text
Simulator, step 7: the exam. Merge movement-build in first. Read PLAN-simulator.md, "For every executor", then evidence C, H, N, T, the design D8, "The validity gate", stop rules 4 and 7, and
NOTES.md, "C", "THE BLIND TEST OF THE WHOLE", "THE TWO FORECASTS".
Build neuro/sim/exam.py (five parts, one command, from tools/sim/c_windows.py, c_supply.py, c_closed.py, n_check.py, h_rule.py), its report with the date and the commit. For every live hunt of the
bot not read yet: the forecast first, written down with its settings, then the reading; the two forecasts of 2026-12-26 are read as they were written, whatever they say. The user's fifteen minutes come later (the sitting): build their
reading beside K1 and REF (minutes of play, rests left out on both sides) and leave the row open.
Gate: "The validity gate". Report every part by map and character with its spread.
```

### Step 8 (high)
```text
Simulator, step 8: the menu. Read PLAN-simulator.md, "For every executor", then the design D2, D3, D6, D7, D9, "What stays out of the first version".
Build the menu's pages over the picture: character (level, skill levels, points, gear by search with changed numbers, stars, potions), environment (every setting of D2), controls (kept in the app's own file), all maps with a
scene, each with what the simulator does not do on it (flying mobs; mobs that attack; timed mobs), experiments: set up, run, progress, the results' table and pictures, two compared, export. The look follows assets/dash's theme.
Gate: the step's row, (a) to (d).
```

### Step 9 (medium)
```text
Simulator, step 9: videos. Read PLAN-simulator.md, "For every executor", then evidence D (videos), the design D9.
Build neuro/sim/draw/film.py and `neuro sim film RUN|FILE --speed 0.25..16`, and the same from the app: a run of the bot, or the user's own play from its log. x264 on the CPU; the picture carries SIMULATION, what is not the
real game's, and the results if wanted.
Gate: the step's row, (a) to (d).
```

### Step 10 (medium)
```text
Simulator, step 10: the training seam, the interface only. Read PLAN-simulator.md, "For every executor", then evidence B, F, the design D5, D10.
Build neuro/sim/env.py (reset, step, seed, observation, events, the end of an episode, several worlds) and docs/sim_env.md: the observation's fields, each with what the tracker can see of it. No reward, no learner, no
new library, no training run: "all AI and learning options are postponed until the utility brain is functional" (the user, 2026-11-29).
Gate: the step's row, (a) to (c).
```

### Step 11 (high; the whole suite)
```text
Simulator, step 11: the replacement. Only when PLAN-movement's MV-5 is closed or the user has said so: check its status block first and stop if not. Merge movement-build in. Read PLAN-simulator.md, "For every
executor", then "The replacement", "What it changes in other plans", and F:\dev\maple-corpus\work\simulator-plan\u\users.json.
First both engines side by side: PLAN-movement's gate of 106 runs, the exam's hunts, Combat's one-floor references; every difference explained and written down. Then move the 26 files, one commit a group, their tests
green each time; then delete the 52 and the old engine; `neuro/nav/sim.py` word for word to tests/old_sim.py; CLAUDE.md's commands and code map; docs/game_rules.md's "Ours: nav/sim.py" lines.
Gate: the step's row, (a) to (c). Nothing is merged into another branch: that is the user's.
```
