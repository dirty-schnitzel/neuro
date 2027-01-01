# PLAN-utility: Step 7

Moved word for word from `PLAN-utility.md` (lines 1349-1514 of it) on 2027-01-01. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: d9b2d5986d031e4a64ed145022a60913f3e0053d621052e8d49a67038399447b

<!-- moved text below, word for word -->
## Step 7 (written again 2026-12-30 by a review session): the switch - APPROVED by the user the same day ("Approved")
It replaces the text of 2026-11-29. **The aim:** one brain, the old bot gone, nothing the new bot needs lost.
**The user's answers (2026-12-30):** `run` and `serve` without the card stay on this PC as the fallback, always with this brain ("Keep both"); "delete everything on
dev and main" means their replacement by pull requests ("Replace by pull request"); the commands `goto` and `livemap` are deleted ("Delete both").

### What the review measured (on 619fc6b2; b3ceb45d, the maps that leave the GPU, came after it)
The whole cut was made in a scratch copy outside the repo - 26 old items deleted, the seams mended in about 20 places - and held against today's code. Scripts and outputs:
`F:\dev\maple-corpus\work\utility-plan\step7\` (`noworld.py` the replay, `compare.py`, `speed.py`, `simdig.py` the simulated hunts, `cutit.py` the trial cut: every seam, a sketch, not the code to commit).
| Question | Answer |
|---|---|
| Does the new bot see the same without `world.py`? | **Yes, in every look.** Five card stays of 30 s with their own keys (Swamp II, Ant Tunnel IV, Line 1, Henesys Hunting Ground II, The Burnt Land I): 4,501 looks, 0 differences in us, the mob and player records, all events, spawn points, facts, the fit, drops, HP meters, the camera, the hotkeys. The same code played twice is identical too (checked on the Swamp and Ant Tunnel IV), so a difference would be real |
| Does it play the same? | **Yes, to the last key.** Three simulated hunts of 300 s (Beeperz on the Swamp and Ant Tunnel IV, Neuralz on Henesys Hunting Ground II): the same digest over every event and key, about 10 s a hunt |
| What does a look cost without it? | **0.5 to 0.8 ms less on average,** the whole look, paired, each look's fastest of three rounds, 540 looks a map: Swamp -0.71 ms (p50 16.7 -> 15.9), The Burnt Land I -0.76 (23.2 -> 22.5), Henesys Hunting Ground II -0.52 (17.9 -> 17.4). The slowest looks (p99) do not change: it does not cure the late looks of The Burnt Land I |
| What does the live bot lose? | Nothing it reads. Of `world.py`'s output it used the camera alone, which is the scene camera's own number passed on |
| Which tests break at the seams? | 26 of those run: `test_runner` 9, `test_dash_serve` 6, `test_record` 3, `test_card_fit` 2, `test_fit_path` 2, and 1 each in `test_motor`, `test_fit`, `test_mapascii`, `test_profile`. The whole suite was not run on the copy |

### Found, and not in the old text
1. **`obs.mobs` in a hunt's record is `world.py`'s, and the simulator's exam reads it** (`neuro/sim/hunt.py`), as do dozens of tools. So the field stays, in the same layout, filled
   from the tracker's confirmed records. By the exam's own rule the mobs a look come out at 0.96 to 0.99 of today's on its four maps, and 1.07 on The Burnt Land I. Stored hunts do not change.
2. **`tools/perf/bench.py` builds brain v2, and every replay tool and four test files stand on its rig.** It is changed first, or nothing can be measured afterwards.
3. **The bench's baseline is of 2026-11-16: 18.4 ms.** Today is 14.9, so its test would let the bot get 10 ms slower. It is taken anew before the cut and after it.
4. **`tools/perc/replay/gate.py` compares `world.py`'s tracks, on this PC's footage of November.** The bot plays through the card: the gate becomes the card replay above.
5. **`serve` and `run` take options that do nothing with this brain:** `--attack`, `--basic-attack`, `--jump`, `--hp-stop`, `--weapon`, `--attack-speed` (its keys come from the profile). They go.
6. **The default character is the spearman, whom this brain cannot play:** his weapon throws nothing. A hunt with him must be refused in one sentence that names the branch `spearman-old-bot`.
7. **`fit.py`'s look at lost tracks (`look`, `hints`, `seen`, `hit`) and `sighting.py` serve `world.py` alone.** One thing in them is needed: a fit mob's box, which the drops read.
8. **The plain attack while out of MP goes with brain v2.** This brain ends the hunt safely instead (step 5b), as decided.
9. **Of dev's 48 commits only four files are not in `utility-build` by content:** HANDOFF.md, HISTORY.md, `docs/challenge-server-bans.md`, `docs/prompts/damage-plan.md`.
10. **The pull requests must be merge commits, never squashed:** the exam plays each stored hunt with that hunt's own commit (six of them in `neuro/sim/data/hunts.json`), and the plans name hundreds.
11. **README.md is the public front page and describes the old bot** (brain v2, the KeyDriver, `livemap`): written again before `main` gets the code.

### The list: old code by file
**Moved (7a):**
| From | What | To | Used by |
|---|---|---|---|
| `brain/reach.py` | `Box`, `body`, `boxes_vs`, `stance_ms`, `plain_stances`, the weapon's boxes, the swing's length | `track/reach.py` | `track/facts.py`, `track/events.py`; `proto_events.py`, `replay_swing.py` |
| `brain/moves.py` | `DRAG` = 800 | `track/facts.py` | the registry's `game.drag` |
| `runtime/hunt_v2.py` | `speed_line` | `runtime/pace.py` | `hunt_utility.py`, `motor_card.py`, `motor_check.py` |
| `perception/fit.py` `hit` | the box of a fit mob | `Fitter.box` | the drop pass |
| `perception/world.py` | `obs.mobs`' rows; `obs.cam` | the tracker's `Mob` (`state.py`); the scene camera | the record, the exam, the tools |
| `tests/test_brain_v2.py` | its tests of the moved functions (the boxes, `stance_ms`, `body`) | a test file of `track/reach.py` | - |

**Deleted (7b), 24 files of `neuro/`, 3,799 lines:** `brain/brain_v2.py`, `moves.py`, `reach.py`, `travel.py`, `brain/v2/` (8 files), `brain/v3/` (5), `runtime/hunt_v2.py`, `runtime/keys.py`,
`runtime/goto.py`, `perception/world.py`, `perception/sighting.py`, `nav/selfstate.py`, `livemap.py`. With them: `motor/__init__.py`'s `make_driver`; `Fitter.look`, `hints`, `seen`, `hit`;
`runner.py`'s old branch, `describe_platform` and the loading of `Cover`; in config `Combat`, `Motor.use`, `Utility.use`, `Track.shadow`.
**Deleted tests, 11 files, 1,858 lines:** `old_sim.py`, `test_brain_v2.py`, `test_travel.py`, `test_v3_area.py`, `test_v3_gate.py`, `test_v3_model.py`, `test_v3_planner.py`, `test_keys.py`, `test_world.py`,
`test_world_look.py`, `test_selfstate.py`; and `test_mapascii.py`'s one test of `livemap`, `test_fit.py`'s and `test_card_fit.py`'s of the look.
**Tests that change:** `test_runner.py`, `test_dash_serve.py`, `test_record.py`, `test_motor.py` play brain v2's loop: they play `hunt_utility` instead, none is dropped without its counterpart named.
`test_fit_path.py`, `test_perf.py`, `test_card_perceiver.py`, `test_hidden_tag.py`, `test_pet_look.py` (the rig); `test_hunt_limit.py`, `test_hunt_utility.py`, `test_dash_play.py`, `test_profile.py` (the options).
| Tool | What happens |
|---|---|
| `combat/agree.py`, `nav/sim_tour.py`, `v3/gate.py`, `brain/keydriver_timing.py` | deleted: they measure the old bot alone |
| `perf/bench.py`, `perc/replay/gate.py`, `run.py`, `compare.py`, `camera_back.py`, `perc/track/dump.py`, `perc/card/cardperc.py`, `cardspeed.py`, `perc/ld/ld_speed.py`, `loot/bench_drops.py`, `drops_replay.py`, `nav/replay_links.py` | on the new rig |
| `hw/motor_bench.py`, `brain/resynth.py` | lose `--driver old`; `m2_gate.py`'s KeyDriver rows are read from its stored streams |
| `brain/mv_h_lib.py`, `perc/fps/renumber.py`, `perc/track/replay_players.py` | lose their branch on `selfstate.py` |
| `readme/make_images.py` | loses the `livemap` picture |

**Commands:** `run`, `serve`, `watch`, `record`, `motor-check`, `forward`, `play`, `dash`, `sim`, `assets` stay. `goto`, `livemap`, `--brain`, `--motor` and the six dead options go. `serve --card --arduino PORT` hunts; with `--observe` it only looks and forwards.
**Kept though it looks old:** `perception/drops.py` and `track/drops.py` (step 4, Loot), `nav/navmap.py` (the graph is built on it), `runtime/motor_check.py` and `motor_card.py` (the card's hunt uses their guard and view), config `Safety` (`motor-check`), `profiles/JenkinsJob.toml` (old recordings are read with its keys), `mapascii.py`.
**Left to 7d:** `cover.py` with its 764 pictures in `assets/mcw` (12.9 MB): its builder is in `gamedata.py`, one of the files the exam's stored forecasts are stamped with.

### The parts
**7a, the new bot uses nothing old; nothing is deleted but options.** One commit each, in this order, each proven before the next:
1. The measuring tools, on the unchanged bot: the bench's rig without brain v2, its tick = the Perceiver with keys + this brain's step; the card replay as `tools/perc/replay/card_same.py` (from `noworld.py`); the "before" replays and digests stored; the baseline taken anew.
2. The moves of the first three rows of the table. Proof: K.
3. The Perceiver without `world.py`; `obs.mobs` and `obs.cam` from their new places. Proof: P, S, K.
4. The command line: this brain and the Motor always; the dead options gone; the spearman refused; `play` no longer passes `--brain`. Proof: the tests.
5. The old loop's tests on the new loop.

**7b, the deletion, by the list.** One commit for `neuro/` and its tests, one for the tools, one for the texts: CLAUDE.md's code map and commands, `.claude/rules/brain.md` (it sends the reader to `v2/combat.py`), `perception.md`, `nav.md`, `docs/game_rules.md`'s lines "Ours: `tests/old_sim.py`", `docs/arduino.md`, README.md. Proof: K, P, the whole suite.
**7c, live and the merge.** `dev` is merged into `utility-build` (HANDOFF.md: dev's text; HISTORY.md: both sides' blocks), the suite, the user's 5 minutes live, a pull request into `dev`, then one from `dev` into `main`: both as merge commits, both merged by the user.
**7d, the clean-up,** from a list the user approves line by line. It starts with `cover.py` and its pictures, the scripts of the first weeks in `tools\` itself (`hunt.py` to `hunt6.py` and their like), config fields nobody reads, `navmap.py`'s routes. **Not to be deleted unread:** `clear-r3` (code that is on no other branch), `card-hunt-build`, `wide-view-plan` and `dashboard-plan` (documents). A worktree's junctions (`assets\scene`, `assets\look`, `runs`) are taken away before the worktree.

### The gates
| Row | How | Pass |
|---|---|---|
| **K** the same keys | 12 simulated hunts of 300 s: Beeperz, Neuralz, JenkinsJob2 on the Swamp, Ant Tunnel IV, Line 1, Henesys Hunting Ground II, three with rests; before against after; never on map 10005070 (the simulator's endless loop) | 12 of 12 digests equal |
| **P** the same sight | `card_same.py` on the review's five stays, one stretch where the camera is lost, one stretch of this PC's own capture | 0 looks differ |
| **S** a look's cost | quiet PC, one job at a time, three rounds in turns, paired, on the Swamp, The Burnt Land I, Henesys Hunting Ground II | the mean below today's on all three (the review: -0.71, -0.76, -0.52 ms); this replaces "p50 not above today's + 0.3 ms" |
| **B** the bench and the brain | `bench.py` before and after; the brain's test | not slower than the new "before"; p50 0.6 ms at most |
| **T** the tests | the area's own after each commit; the whole suite once at the end of 7a and of 7b, in four parts beside each other | green but for the known `test_window.py` one; the tests that are run alone, alone |
| **N** nothing old | 7a: the programs' modules imported with the old ones blocked; 7b: a search for their names in `neuro/`, `tests/`, `tools/`, `.claude/`, CLAUDE.md, README.md | nothing found |
| **L** live (7c) | Beeperz, The Murky Swamp II, `neuro play`, a program started fresh, 5 minutes, the user watching; no recording: the log answers | no death, no key left down, no stop the user did not ask for; a look's work p50 at most 23.5 ms (23.1 and 23.4 on 2026-12-29 and 30), late looks at most 0.1 % (0.01 and 0.03); the user: it plays as before |

EXP and kills of the 5 minutes are reported, not judged. `run` and `serve` on this PC have no live row (live tests run through the card): the tests alone stand for them.

### Stop rules of this step (with the plan's own)
1. One key or one look differs: stop with the first differing event or look. No "explained" difference, no lowered gate.
2. A look is not cheaper on one of the three maps: stop with the parts' times.
3. Something outside the list turns out to use old code: stop and add it to the list with the manager.
4. A test of the old loop has no counterpart on the new one: the user is asked before it is deleted.
5. Another session has changes in this worktree that are in no commit: wait for them. Nothing heavy runs beside a live hunt.

**The way back:** a tag `before-switch` on the commit 7a starts from, pushed. Every commit can be taken back alone; after the merges, by reverting the merge commit. `spearman-old-bot` (02d3ea32) holds both bots as they were on 2026-12-30.
**Owed by others:** `neuro sim exam whole` (PLAN-simulator; about an hour) runs once, after 7d has changed `gamedata.py`, not before.

### 7a, the report (2026-12-31): DONE, every row of the gate MET
Branch `switch-build`, pushed: e6127e67 (the bench on this brain, `card_same.py`), 8460494d (the moves), 153f83b8 (the Perceiver without `world.py`), 2bbe3f01 (the command line), 55d61d89 (the old loop's tests).
The tag `before-switch` = 27e4793b. No file was deleted. The manager checked the stored outputs. They are in `F:\dev\maple-corpus\work\utility-plan\step7\7a\`; the "before" copy is its `before\`.
| Row | Result |
|---|---|
| **K** | 12 of 12 simulated hunts equal, on parts 2, 3 and the end. Rests came in the three set up for them. JenkinsJob2 has 0 kills on two of the maps: those two test little of the shooting |
| **P** | 0 of 5,574 looks differ over 7 stays. The camera lost: `20261222_002425_card#0` + `#2`, 34 looks without it; this PC's capture: `20261210_103325_2#0`, 300-330 s |
| **S** | a look's mean, paired: Swamp II 16.87 -> 16.19 ms (-0.68), The Burnt Land I 22.48 -> 21.80 (-0.69), Henesys Hunting Ground II 17.77 -> 17.24 (-0.53). The Burnt Land I's p99 does not move (40.7 -> 40.8), as the review said |
| **B** | the bench's tick p50 15.66 -> 14.53 ms (six rounds in turns); the brain's own test 0.560-0.590 -> 0.558-0.562 ms, 12 of 12 under 0.6 on a quiet PC. Beside other jobs it reads 0.61-0.76: load |
| **T** | the whole suite on 55d61d89: 169 files, 3,829 passed, 0 failed; `test_window.py`'s known failure passes on a quiet PC |
| **N** | 158 modules import with the 14 old ones blocked, and 170 tests run so |

- **`obs.mobs`** is the tracker's confirmed records on every look; the mobs a look are 0.964 to 0.993 of before on the exam's four maps, 1.071 on The Burnt Land I (the review: 0.96 to 0.99, 1.07).
- **The old loop's tests:** none is dropped; `tests_old_loop.md` in the outputs has them one by one. Only `test_fit_path`'s half about the looks at lost tracks has no counterpart: that look is on 7b's list.
- **Settled by the executor:** a hunt is refused to every character whose weapon has no measured throw, not only the spearman; `--observe` with a hunt's options is refused; the record's `platform` is a graph node now, no navmap id.
- **Outside the list, plain seams, mended:** `tools/perc/track/hidden_replay.py`, `neuro/dash/view.py`'s part names.
- **For 7b:** the source texts in `track/facts.py` still name `brain/reach.py` and travel in the `fact` events that P digests: P runs first, then the texts change in both copies and P runs again. The bench's baseline is taken anew after the cut. `utility-build` is not merged before K: its `Utility.rope_wait_px` 20 -> 0 changes every digest.
- **A slip:** the executor's jobs ran beside the user's hunts of 2026-12-30/31 from about 23:59 to 00:07 (stop rule 5); since then every job starts through a guard that waits for hunts.

### 7b, the report (2026-12-31): DONE, every row of the gate MET
Pushed: d42ade31 (`neuro/` and its tests), 5c304944 (the tools), 0bbb6157 (the facts' source texts), faa72cc3 (the documents), 848d1fa8 (the bench's baseline), a91094a3 (a mend), ddd0fce3 (a README word).
Outputs: `F:\dev\maple-corpus\work\utility-plan\step7\7b\`. Deleted: 24 files of `neuro/` (3,729 lines), 11 test files (1,836), 4 tools (435): the list's; the lines short of its counts went in 7a. The exam's fingerprint is unchanged.
| Row | Result |
|---|---|
| **K** | 12 of 12 equal, on the deletion (d42ade31) and on 848d1fa8 |
| **P** | 0 of 5,574 looks differ on the deletion; 0 again with the facts' texts changed in both copies. `p\texts_seen_compare.txt` shows 1 look: the old code against itself with those texts changed, the proof that P sees such a change |
| **S** | a look's mean, paired: Swamp II -0.69 ms, The Burnt Land I -0.61, Henesys Hunting Ground II -0.47 |
| **B** | the bench's tick p50 15.74 -> 14.67 ms; the brain's test 0.558-0.571 ms, 6 of 6. The new baseline: 14.38 ms (15.59) |
| **T** | the whole suite on 848d1fa8, 159 files: 3,707 passed, 5 failed, one cause (`neuro/sim/app/setup.py` named config `Combat` as text), mended in a91094a3; 11 of the simulator's test files passed after it. The whole suite runs again in 7c |
| **N** | 158 modules import, 0 broken imports in 1,448 files; the names left are present files of the same name or history on purpose |

- **The deleted tests** and their counterparts: `tests_deleted.md` in the outputs. One is not named by the list: `test_motor_style`'s of `resynth.py --driver old`, the option the list takes away. No test stores a whole hunt's keys any more: row K did it by hand.
- **The KeyDriver's streams** (14 stretches, seeds 1-9) were stored before it went: `F:\dev\maple-corpus\work\motor\m2\streams\keydriver\`.
- **A slip:** the stored `M2_bot_s1.jsonl` and its ticks in `work\motor\m2\streams` were overwritten by a trial of `resynth.py`; no copy.
- **A test that fails by chance, 1 of 80 runs on the old code and on the new:** `test_hunt_utility`'s `test_the_loop_drinks_under_the_line...`. Not touched.
- **For 7d's list:** `tests/fixtures/v3_gate.json`, `docs/img/livemap.txt`, the fit's opacity floor (always 0 now), `mapascii.py`'s `marked`, `perc/replay/gate.py`, config `Safety.mp_potion_at`, `Nav.spawn_home` and `Utility.run_swings`, `tools/combat/probe` and `compare.py` (old runs only), `make_images.py` (its default run fails, before the cut too), the README's pictures (they show the first bot).

### 7c, the report (2026-12-31): merged and played live, row L MET; the two pull requests wait for the user
- **The merge** (d5737286, fc07c6fe): `utility-build` and `dev` into `switch-build`; only HANDOFF.md (dev's text) and HISTORY.md (both sides' blocks) conflicted. After it: K 12 of 12 equal against `utility-build`'s own code with
  `rope_wait_px` 0; 158 modules import with the old ones blocked; the suite 3,711 passed, 1 failed (`test_window.py`'s wrong-size test, beside other jobs; 3 of 3 alone). What came later from both branches is documents only. Outputs: `...\step7\7c\`.
- **Row L, live** (`runs\card_hunt\20261231_173013_card_hunt_1`; Beeperz, The Murky Swamp II, `neuro play` started fresh from `switch-build`, rests on, 5.1 minutes, no recording): a look's work p50 22.2 ms (at most 23.5), p90 25.8; late looks 3 of 9,255 = 0.03 % (at most 0.1);
  no death, stopped by the user's F8, 1,266 key events and every key up at the end. The user: **"all was good"**. Reported, not judged: 5,079 EXP = 59,873 an hour; 188 casts.
- **7d's list is APPROVED (the user, 2026-12-31: "approved", to "the clean-up list as recommended"):** `...\step7\7d\final.md` (about 90 GB; `list.md` each item's check, `answers.md` the managers' conditions). Nothing is deleted before the switch is in `dev`.
- **The simulator's two fixes before the exam** (the endless loop; `neuro/sim/players/record.py:203`, which broke 19 of 48 runs of the last exam): "I'm handling this with simulator manager" (the user, 2026-12-31). 7d's executor does not touch them; the exam runs after both and after 7d's change of `gamedata.py`.

### 7c, closed (2026-12-31)
Pull request 6 (`utility-build` -> `dev`, 1273837d) and 7 (`dev` -> `main`, d2d31599), both merge commits, merged by the manager on the user's word ("you merge"; "yes"). `main`, `dev` and the checked code were the same files; the six commits of `hunts.json` are in all three.

### 7d, the report (2027-01-01): the clean-up, done but for the branches
The list the user approved: `F:\dev\maple-corpus\work\utility-plan\step7\7d\final.md` (`list.md` each item's check, `answers.md` the managers' conditions and every decision, `deleted.txt` what went and when, `saved\` what was kept of it).
- **Code, tools, texts** (f192f228 to d9745a3f, 10ca22b3, 91748877): `cover.py` with 764 pictures, `geometry.py`, unread functions and five config fields, the fit's opacity floor, `perc/replay/gate.py`, the first weeks' tools, 39 scripts nothing names, `PLAN-v3.md`, three used-up prompts. With it the simulator's two fixes (`sim-fixes`) and the user's Beeperz level-up (082a3103: level 38, Claw Mastery 20, Critical Throw 3, LUK 167).
| Row | Result (9ec331a3 against d9745a3f) |
|---|---|
| **K, P** | 12 of 12 hunts equal; 0 of 5,574 looks differ |
| **B** | the bench's tick 14.79 -> 14.52 ms; the brain's test 0.549-0.578 ms |
| **T** | the whole suite, 158 files: 3,709 passed, 2 failed: `test_replay` named the deleted `geometry.py` (mended), one of `test_card_hunt` under load (25 of 25 alone) |
| **The exam** | MET in every gate row on 91748877 (MANAGER-simulator): hunt a +0.2 %, the Swamp -3.2 %, the user's own 15 minutes +6.1 %; 1,056 runs, none broke off (`docs/plans/simulator/last-exam.txt`) |
| **After the deletions** | 88 test files that read `runs`, `work` or `assets`: 2,258 passed, 1 failed under load (25 of 25 alone, three times); 156 modules import; the recording bank the same files and bytes |

- **Disk:** about 75 GB deleted; free on C: 302.7 -> 348.3 GB, on F: 68.2 -> 95.4. Stayed against the list's numbers: 37 run folders that a text names, seven code copies git does not hold, `labels_before_try2`, `clear_end_runs.py`.
- **Worktrees:** ten removed; their `runs` are in `runs\_from_deleted_worktrees\`. `card-hunt-build` still stands (a program is in it; its runs are moved, its commit is merged). Left: the main folder, `switch-build`, `utility-build`, `movement-build`, `dashboard-build`.
- **Open:** 42 branches here and on origin (`7d\rest.sh`, waits for the user's yes: the permission check); `movement-plan\review\time-spent` (open in a program); `sim-plan` while the simulator manager's session runs in it; item 77, the movement manager's temporary folder; `simulator-plan\fixes\{before,hung,hung_mended}` (on no list).
- **For step 4 (Loot):** six tools in `tools/loot` read picture files that are gone; `tools/data/unpack.py` writes them again from the bank. Three recordings in `F:\dev\maple-corpus\card` are to be filed into the bank (item 44). New README pictures: item 7.
- **A lesson:** text that names a module or a config part as a string is not found by a search for imports (`sim/app/setup.py` in 7b, `test_replay` here); the whole suite found both.

### 7d, closed (2027-01-01): step 7 is FINISHED
- Pull request 8 (`utility-build` -> `dev`, 9d1912db, a merge commit) and the deletion of the 42 branches, here and on origin: on the user's word ("allowed"). Every branch's last commit: `7d\branches_deleted.txt`. The six commits of `hunts.json` are in `dev` and `main`.
- **Branches left:** `main`, `dev`, `utility-build`, `switch-build`, `movement-build`, `dashboard-build`, `tracker-build`, `spearman-old-bot`, `card-hunt-build`, `clear-r3`, `wide-view-plan`, `bot-fps-step1`, `sim-plan`; the tag `before-switch`.
- **`main` is one pull request behind `dev`** (number 8's content).
- **Left over, each needs somebody:** `card-hunt-build` (worktree and branch: a program is in its folder); `movement-plan\review\time-spent` (held by a python process left over since 2026-12-23 13:58, as its times suggest); `sim-plan`; item 77; `simulator-plan\fixes\{before,hung,hung_mended}`.

