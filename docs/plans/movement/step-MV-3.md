# PLAN-movement: Step MV-3

Moved word for word from `PLAN-movement.md` (lines 354-477 of it) on 2026-12-26. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 23e8c3cf7b4d9912aa4f7b440ffbc6fc9d60d614cc3a141d82feb12372a554f4

<!-- moved text below, word for word -->
## Step MV-3 (2026-12-25, live 2026-12-26): BUILT. Every row of the gate MET, tests, simulator and live; one live fault (the facing) found and mended
Built: `neuro/brain/utility/mover.py` (`Ways`: the links' table in the brain; `Mover`: one way), `model.py` (our body beside the tracker), the Motor's new gestures (`Grab`, `Drop`, `Leap`, `Hops`; the anchor `("at", t)`; `draft` / `commit` / `drop`; `hold(keys, at=)`) and the three rules of `motor.Expect` (this section is their record). Deleted: `way.py`, `rest.Hang`, config `run_up_px_s`. New switch: `--body-logs` (the body model only logs). Outputs: `F:\dev\maple-corpus\work\movement-plan\mv3\`; the forecasts `...\sim\mv3_*`. All on `movement-build`, pushed.

**How a move is made.** On every look the body model takes our body with all our keys, sent and planned, and runs it on to the moment a key pressed now takes effect; the mover acts from there. The take-off is drawn from the user's own, the gesture is drafted with nothing pressed, and the model is run on exactly the keys that would be pressed. A miss, another floor or "unsure" is dropped and drawn again; until its first key is out it is asked again on every look. A move that fails is kept with the track foretold and the track seen.

**The gate, before the live run** (the amendment, section 8):

| Row | Needed | Got |
|---|---|---|
| Every kind of link landed, the body as measured (5,561 links: five maps, four characters, one try each) | 98 % each kind | **MET**: jumps 99.8, leaps 99.5, drops 99.5, ropes jumped at 100, falls 99.9, ropes taken standing / downwards / out at the top 100, off a rope's low end 98.7 |
| ... the body varied (`tests/mover_world.py` `Vary`) | jumps, drops, falls 95 %; ropes 90 % | **98.9 %; 99.6 %**: MET |
| ... with a recorded flight's own error on each flight | reported | 96.3 % and 97.9 % (jumps 95.0, the lowest). The errors: N5's 364 landings, p50 2, p90 14, p99 67 px |
| `stuck` | 0 | **0** in the links, the 24 hunts below, the 106 of MV-1's gate and the 192 of the forecasts: MET |
| New against old on Line 1, 24 hunts of 15 minutes a side: ropes missed | 10 % at most, fewer than the old | **4 of 1,890 = 0.2 %**; old 237 of 1,474 = 16.1 %; by chance 2e-83: MET |
| ... links that fail twice, a hunt; the most failures of one | 1.5; 8 | **0; 1**; old 3.6; 226: MET |
| ... the walk changes side within 1 s of a last kill | fewer than the old | **19.2 %** of 3,918; old 38.1 % of 3,857 (the user 8-24 % by recording): MET |
| ... drops begun from a stand | 40 % at most | **39.8 %** of 2,169; old 99.1 % (the user 18-31 %): MET, barely - the day's last four builds gave 35.7, 37.1, 37.1 and 39.8 |
| The take-offs' spread, of the user's, the median over the links | 0.8 | **ropes 0.90, jumps 1.27** (four links each): MET. By link 0.77-1.07 and 0.69-1.78; three of the four jump links rest on 6 to 8 take-offs of the user's |
| MV-1's simulator gate again (106 hunts) | 40 of 40; 3 misses of 66 at most | **40 of 40; 66 of 66**: MET |
| The brain's look, p50 | 0.6 ms | **0.58-0.60** in eight readings, the old 0.55-0.59 beside it: MET, with nothing to spare |
| Tests | all | 127 files, every test passed: 124 files in the run of the whole suite (four files at a time), 3 whose timing tests failed there passed run alone (`test_window.py`, `test_runner.py`, `test_dash_play.py`) |

Reported: `bot speed` 15.6-16.9 ms a tick, the old code in turn with it 15.6: not moved. One take-off and the next on a link: lag-1 correlation -0.05 (ropes), -0.30 (jumps, 17-25 take-offs a link). Drops from a stand on the other maps: 38 % roaming Ant Tunnel IV, 45 % on its marks. The rests with the new mover (`rest_sim.py test`, nine hunts of 10 minutes on three maps): 52 of 52 still hangs at the first try, no HP lost, moved at most 0 px.

The links, the spread and the rests were run on b987984, everything else on the final code, 645e477; between them is only fault 4's rule, which acts when our tag is hidden for over a second with no way under way.

**How it was counted.** *Links:* `tools/nav/sim_links.py`, the mover alone with the real Motor, the user's hands and the real tracker's place from a late picture; a link counts when the first move made comes down on the ground, or is caught on the rope, that it names. Left out, and by no way counted on (`Link.counts`): links that slide off their landing, and the 4 of 5,565 with no certain part. *New against old:* `tools/brain/sim_movers.py`, one program on both checkouts, the old side at 0c63b37; the moves are read from our own body and keys, not from either mover's log. *Spread:* `tools/nav/takeoff_spread.py`, the links where the user has 6 take-offs or more on K4 and Q8's two, none fitted on; HHG2 has no such link on both sides.

**Q8's two recordings: the clean test of the rope's unit.** A1 (`20261225_092856_card#0`, 32 ropes) and A2 (`20261225_094537_card#0`, 43), profile `Beeperz-2026-12-25`, kept replays made. REF and K1's distance back from the window's last good point is 0.072 / 0.195 / 0.328 s of walk (p10 / p50 / p90); A1 is off by 0.14 of the window at most, A2 by 0.07, K4 by 0.09. As a share of the window the same three are off by 0.14, 0.10 and 0.21. The unit holds. All of these were played at nearly one speed: whether it grows with the speed is still not known.

**What `motor.Expect` now holds (the record):**
1. A jump key jumps again at a landing only when it has been down `rejump_s` = 0.4 s there; pressed in the air and let go, or shorter, it is no jump.
2. A jump key that goes down in a swing is lost, but for the swing's last 20 ms. A jump at a told moment is pressed `Motor.swing_end_s` = 0.04 s after the swing's end at the least.
3. On a rope no cast begins (`expect.rope`, set by the hunt from the tracker).

With them `flight`: the air time the mover foretold for its own jump stands in place of the character's level jump. Cancelling a gesture gives back the held keys as they were.

**FOUND BY THE FORECAST, NOT BY THE GATE'S ROWS (six faults, mended, each with a test seen failing).** The rows were met before; 192 hunts of 15 and 20 minutes and a count nobody had asked for showed these:
1. *Standing still on a small step* (1 of 144 hunts on HHG2, 10 s). A way could end anywhere from its point on toward the mob; for a mob on another height the star reaches that deep only far out, so it ended where there was no shot and was asked for again on every look. Now only as far as every step has the shot (`Where._as_good`).
2. *Up and down one rope, two or three times a second, once for 104 s* (10 of 48 hunts on Line 1 had a chain of 6 turns or more). `forecast` in `nav/body.py` began with the doubt of a flight already over: a rope caught with a doubt made every leap after it "unsure", and all were thrown away. A doubt now ends with its flight. MV-2's rows on the recordings are the same as before: real misses told 28 of 31, H2's own exam 152 of 156.
3. *The same, shorter:* a leap with no certain height was offered (HHG2, -1 > 61, a window of 15 px) - no way counts on such a link now; a drop that took the rope beside it from a stand counted as under way for 1.5 s - over after 0.2 s; a leap drawn below the place just caught - drawn on ahead of the climb.
4. *500 s without a key* (1 of 192): our tag hidden after a shot's hop, no way under way, and only a way knew what to do then. Combat now walks back out the way we came after 1.2-1.9 s, and the other way when that does not help (`Combat._hidden`).

`tools/brain/sim_exam.py` counts the turns between up and down now, so the live run is read for them:

| Turns within 0.6 s of each other | the user (REF, K1-K4, N5) | the bot |
|---|---|---|
| up / down, the longest chain | 1 | HHG2 2; Line 1 4 (1 or 2 in 46 of 48 hunts) |
| up / down, an hour | 0-14 (Line 1: 7 and 8) | HHG2 2-4; **Line 1 37** (165 at first) |
| left / right, the longest chain | 4-7 | 4-7 |
| left / right, an hour | 300-567 (N5 300; Line 1 359 and 379) | HHG2 325; **Line 1 624** |

**Decided while building** (each has its test; the reasons are in the module's text): the certain part of a window is cut by 0.03 s of walk at each end for every kind but a rope jumped at (without it `hold` landed 94.4 %; with it on ropes too, their spread was 0.70); a way off our ground and back, or through a rope, is taken only when it saves 1 s; the standing point is kept with its place (`where.py`: most of the fall in the changes of side); a place reached for a mob that the picture no longer shows is let go; a rope that hangs over another's top is left by a leap; up stays down 0.1 s past the computed exit and no shot takes over while we still hang; a landing at a floor's open end is drawn again, after three draws taken all the same.

**Found in MV-2's code and mended, each test seen failing:** `links.py` took a flight that lands nowhere for a rope caught at infinity (none of the five maps had one); falls that slide off their landing were in the table. `body.py` is quicker with the same results (120 random runs: at most 4e-11 px apart).

**Found, not mended:**
- **Left / right on Line 1: 624 turns an hour against the user's 360-380.** Not looked into; no row covers it. It bears on Beeperz's run and MV-5's clips, not on Neuralz's.
- **In the simulator the bot nearly never misses a rope (0.1-0.2 %); the user misses 2-13 %.** The plan plays no miss on purpose; the live run shows what the real picture adds.
- Two tests depend on the machine's state, on the old commit too: `test_window.py` (its last lines below) and `test_dash_play.py`'s hung program.
- A walk key tapped for 20 ms while the other one is still down turns nobody: 1 of 1,285 simulated throws.

**THE LIVE RUN, 2026-12-26: EVERY LIVE ROW MET.** Neuralz on Henesys Hunting Ground II, 14.9 minutes at 0d62275 (`runs\card_hunt\20261226_005614_card_hunt_1`, recording `20261226_005612_card#0`), and Beeperz on Line 1, 20.1 minutes at 2563dbf (`20261226_104311_card_hunt_3`, `20261226_104310_card#0`). The user on the first: "wow, amazing amazing amazing, the result is far above my expectations overall I am blown away by the similarity to my gameplay"; on the second: "bot behavior was OK", "Amazing results". Beeperz on the user's word ("we are officially ready for Beeperz testing").

| Row (pooled where both have it) | Needed | Neuralz | Beeperz | Pooled |
|---|---|---|---|---|
| Deaths; `stuck`; anything pressed after the end | 0 | 0; 0; 0 | 0; 0; 0 | MET |
| Kills from the long floors (HHG2 only) | 4 of 5 | 5 of 5 | - | MET |
| The most failures of one link | 8 in 15 min | 1 | 2 | MET |
| The longest stay on a small step after its last cast, s | 30 | 6.1 | 6.8 | MET |
| Moves that end on the ground told before the key | 90 % | 97.8 % of 226 | 97.9 % of 437 | **97.9 %** MET |
| Ropes caught, of tries from the air | 80 % of 40 or more | 30 of 31 | 87 of 90 | **117 of 121 = 96.7 %** MET |
| Already walking at the last kill | 20 % | 0.68 | 0.63 | MET |
| Still there 1 s after it | 25 % at most | 0.05 | 0.08 | MET |
| Pauses a minute | 5.2 at most | 2.9 | 2.2 | MET |

Stop rule M6: two links failed twice in Beeperz's hunt (`drop 273>276`: down on 275 both times; `hold 244>-16`: no take-off both times), three are a stop. By kind the weakest is a rope taken standing: 25 of 28. Drops from a stand 35 % and 21 %. Up / down turned round: Neuralz 0, Beeperz 39 an hour, never more than 2 running (the user 7-8, 1). **Left / right within 0.6 s: Neuralz 332 an hour (the user on N5 300), Beeperz 852 (the user on Line 1 359-379; the simulator 624)** - for MV-4 and MV-5's clips.

**The facing: a fault the user saw ("3+ times where the bot had the wrong facing and thrown a few stars at the air") - mended before Beeperz's hunt (2563dbf).** `motor.Expect` took a walk key for a turn when it was planned: also one taken back before it was sent, and one down only inside a swing, which the game ignores (`docs/game_rules.md` A5). By the keys really sent, 21 throws of the 480 judged in Neuralz's hunt faced away: none hit, 20 with no reaction (the others: 350 of 459 hit). The belief is now worked out from the presses as they are, against the swings. Simulated: 17 of 1,248 throws the wrong way before, 1 of 1,285 after; Beeperz live: 6 of 534, 3 of them hits (the reader's edge cases). The arena had counted these (`wrong_way`) all along and no row asked for it. This replaces `Expect`'s old rule, "the facing follows the walk keys planned".

**The simulator against the live runs: it FAILS as an exam.** Neuralz: the clocks agree, the census says fill 14.2; inside 5 of 10 beside fill 13, 6 of 10 beside 15 (7 needed): fewer changes between long floors (4.6 a minute against 5.8-6.3), longer visits, 3.4 failed moves in 10 minutes against 0.7, more pauses. Beeperz: 1 of 10. That map filled with other players (the user), which the simulator does not have: 24.5 kills a minute in minutes 2-4 (the forecast 24.65), 15-22 after, while the mobs seen dying stayed at 20-38 a minute. The facing fault was in both, in 1.4 % of the simulator's throws and 4.4 % of the live ones. How much of the rest is the simulator's is not looked into: for the simulator's own plan.

**The card's lateness goes by the character's game, not by the map or the cable.** Beeperz's first hunts were stopped by the 110 ms limit (medians 105, 113, 122 ms; Neuralz 47-72 in every hunt with 6 jumps or more; Beeperz 100-112 on HHG2 on 2026-12-22, and about 50 ms on all his card recordings). **V-sync was on in his game's settings (the user); off, it is 60 ms.** The limit is unchanged. K1-K4, A1 and A2 were recorded with it on; their clocks are measured one by one, so nothing read from them changes. The chat box opened by itself in one try: minimize it before a hunt.

**PLAN-utility step 5's two (for its manager).** `--rest-test`, 8.3 minutes at 0d62275: 5 rests, each still at the first try after 1.4-5.1 s, ended by its length, no key in it; three ways given up for a mob in reach, as meant; the user moved us once by hand: the name tag hidden by a ladder ("known issue I will fix later"). `--limit 2 --exit-game`: the limit came at 120.9 s and the last rest began; then "out of stars" (true: the user) ended the hunt as not planned: the siren, and a key of the user's 26 s into it called the exit off, as built. **The exit from the game: SEEN, the same day on Beeperz (the user: "exit game just passed on Beeperz"; `20261226_114012_card_hunt_1`, `--limit 2 --exit-game`, at 2563dbf's code):** the limit at 121.7 s, the last rest still on its rope at 147.3 s and over after 17.5 s, then Esc 164.8, Up 165.1, Enter 165.5, Enter 166.3, the game's window gone at 173.6 s; no siren, no key left down.

**THE FORECAST OF THE LIVE RUNS** (48 simulated hunts each; the median and the range that holds 90 % of them). Neuralz's fill is an input: the run's own census (`tools/brain/mob_census.py`) says which of the three it is read against (hunts 1 and 2 had 13 and 12):

| | Neuralz, fill 13 | fill 12 | fill 15 | Beeperz, Line 1, 20 min |
|---|---|---|---|---|
| kills a minute | **14.53** [13.53-15.51] | **14.43** [13.58-15.80] | **15.37** [14.33-16.20] | **24.35** [23.12-25.67] |
| casts a kill | **2.13** [2.04-2.26] | **2.14** [2.03-2.24] | **2.12** [2.04-2.21] | **1.28** [1.24-1.32] |
| floor changes a minute | **15.30** [13.22-17.02] | **14.17** [12.85-16.11] | **14.33** [12.53-15.87] | **18.48** [17.35-19.85] |
| changes between long floors a minute | **6.27** [5.67-6.93] | **6.30** [5.76-7.11] | **5.80** [5.09-6.73] | **10.48** [9.77-11.33] |
| kills a visit of a long floor | **2.12** [1.82-2.37] | **2.10** [1.81-2.37] | **2.34** [2.02-2.76] | **1.78** [1.60-1.94] |
| length of such a visit, s | **5.69** [4.38-6.70] | **5.43** [4.59-7.08] | **6.11** [4.92-7.86] | **3.05** [2.67-3.55] |
| failed moves in 10 minutes | **0.67** [0.00-1.33] | **0.67** [0.00-1.33] | **0.67** [0.00-1.33] | **0.00** [0.00-1.00] |
| already walking at the last kill | **0.73** [0.66-0.80] | **0.75** [0.67-0.80] | **0.73** [0.68-0.79] | **0.73** [0.68-0.77] |
| still there 1 s after it | **0.03** [0.00-0.06] | **0.02** [0.00-0.06] | **0.03** [0.01-0.06] | **0.04** [0.02-0.07] |
| pauses a minute | **2.07** [1.58-2.71] | **2.14** [1.60-2.58] | **2.20** [1.64-2.73] | **2.38** [1.95-2.80] |
| moves that end on the ground foretold | **0.996** [0.991-1.000] | **0.996** [0.991-1.000] | **0.996** [0.991-1.000] | **1.000** [0.996-1.000] |
| ropes caught, of tries from the air | **1.000** [1.000-1.000] | **1.000** [1.000-1.000] | **1.000** [1.000-1.000] | **1.000** [1.000-1.000] |
| rope tries | **39** [31-46] | **40** [32-48] | **36** [29-45] | **100** [88-113] |
| moves | **251** [221-274] | **240** [220-266] | **229** [206-262] | **456** [424-490] |
| the body model's flags a minute | **1.83** [1.40-2.33] | **1.96** [1.38-2.62] | **2.13** [1.72-2.71] | **0.70** [0.50-0.98] |
| up / down turned round, the longest chain | **1** [0-1] | **1** [0-1] | **0** [0-1] | **2** [1-2] |
| ... turns an hour | **4** [0-12] | **4** [0-8] | **0** [0-8] | **39** [15-59] |

Beeperz's forecast was computed again on 2563dbf (the facing mended), begun before his hunt: kills a minute 24.65 [23.54-25.63], already walking 0.72, pauses 2.30; the others as in the column to within its range. It is the one his hunt was read against.

Rows of the gate the forecast expects to hold: kills from 5 of 5 long floors in 144 of the 144 hunts on HHG2; no death, no `stuck`; the most failures of one link 2 at most; the longest stay on small steps 7.1 s.

**The live run: what the user was given.** Neuralz on Henesys Hunting Ground II with potions and stars for 45 minutes; every `neuro play` that still runs closed with its Exit button. In `C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build`, `$py = "C:\Users\Yoav\dev\neuro\.venv\Scripts\python.exe"`:
1. `& $py -m neuro play --character Neuralz --no-rest --body-logs`. The log must say `character: Neuralz`, `ONLY LOGS (--body-logs)` and `OFF (--no-rest)`, and must not say `attached to`. F7; F8 after 3 minutes; Exit.
2. `& $py -m neuro play --character Neuralz --no-rest`. F5 (the recording), F7; F8 after 15 minutes; F6; Exit. This is the gated hunt.
3. PLAN-utility step 5's two: `& $py -m neuro play --character Neuralz --rest-test`, F7, F8 after 8 minutes, Exit; then `& $py -m neuro play --character Neuralz --limit 2 --exit-game`, F7, about 3 minutes: it ends by itself, out of the game.
4. The user's word: Beeperz on Line 1 <Area 1>, roam, 20 minutes, `--character Beeperz --no-rest`, recorded; without it Neuralz 15 minutes more.

A Lie Detector ends the hunt and the keyboard then types into the game: answer it, do not press Print Screen, then F7 again. Nothing is typed into this PC's Claude window while a hunt runs, and nothing else computes on this PC.

**How it is read:** `tools/brain/sim_clocks.py --forecast mv3_fillNN <hunt>` first (STOP at 0.05 s or more), then `mob_census.py` for the fill, then `sim_exam.py read <hunt> --forecast mv3_fillNN`; the moves that failed with both tracks (stop rule M6: three links failing twice in one run is a stop).

**Where the step stands:** done, for its manager to close. Left to others: the extra round of blind clips (the manager; both hunts are in the bank), left / right on Line 1 (MV-4). On the final code, 2563dbf: the 106 hunts again 40 of 40 and 66 of 66; the suite, 124 of 127 files in one run and two more run alone (`test_runner.py`, the brain's cost in `test_utility_combat.py`); **`test_window.py` fails 1 or 2 of its 17 tests, and the same ones at 0c63b37 run in turn with it (three rounds): the GPU stays at its idle clock and a look takes 82 ms. It passed alone on 2026-12-25; not this step's, not mended.**

