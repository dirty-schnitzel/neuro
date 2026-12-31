# PLAN-simulator, step 11 (the replacement): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.
Received 2026-12-28 15:35. Before it: step-11-stopped.md, step-11-four-points.md.

Step 11 is finished on `sim-replace`, pushed, HEAD 0177a831, worktree clean. The old simulator is deleted, nothing imports it, and the engine's runs are the same to the last event. **The two agreed gates do not pass cleanly:**
- **The 106 hunts:** met twice, missed once, only by the known hang under a rope's top.
- **One floor:** the agreed row nearly always holds, but the rhythm row, which was always met before, now misses in 17 of 180 runs.

## 1. The two gates on the new engine (07fde337), three repetitions
**The 106 hunts** (`sim_forecast.py NAME --mode gate --rep 0|1|2`; the 12 runs now use Line 1, seeds 4-6 of each repetition):

| | Rep 0 | Rep 1 | Rep 2 |
|---|---|---|---|
| Neuralz on HHG2, 40 of 40 asked | 40 | 40 | **39** |
| The others, 63 of 66 asked | 63 | 63 | 63 |
| Result | MET | MET | **MISSED** |

All 10 misses are the hang I traced before, on the same seeds. There is no room left: the 66 stand exactly on the limit each time. Neuralz' miss is seed 43 on HHG2.

**One floor** (`arena_gate.py`, 20 seeds x 600 s a repetition). References, touches a kill:

| | Old | New | New median |
|---|---|---|---|
| JenkinsJob2 | 0.586 / 0.617 / 0.571 | 0.519 / 0.516 / 0.526 | **0.519** |
| The reference | 0.161 / 0.163 / 0.159 | 0.043 / 0.039 / 0.048 | **0.043** |
| The final state | 0.146 / 0.148 / 0.149 | 0.055 / 0.063 / 0.057 | **0.057** |

The rows, on the new engine (three numbers = the repetitions):

| | JenkinsJob2 | The reference | The final state |
|---|---|---|---|
| Casts at nothing, mean (0.1045 allowed) | 0.043 / 0.042 / 0.046 | 0.059 / 0.054 / 0.060 | 0.067 / 0.073 / 0.061 |
| ... runs over it, of 60 | 0 | 1 (0.108) | 1 (0.107) |
| **Rhythm, runs over 0.03 s, of 60** | 0 | **3** | **14** (worst 0.044) |
| Falls; backward shots off the floor | 0; 0 | 0; 0 | 0; 0 |
| Runs that meet every row, of 20 | 20 / 20 / 20 | 20 / 20 / 17 | 16 / 14 / 15 |
| Reported: early jump keys | 0 / 0 / 1 | 4 / 7 / 5 | 10 / 10 / 6 |
| Reported: longest wait, s | 1.17 / 0.90 / 2.17 | 0.60 / 0.13 / 0.80 | 0.47 / 0.50 / 3.97 |

- **The rhythm row is new to you:** I had not singled it out before. On the old simulator the worst runs were 0.020 to 0.028. I have not traced the cause and changed no limit; it is for PLAN-utility, beside the early keys and the waits. The program's text says that PLAN-utility decides on those two.
- `stuck` is not read there; the text says why. "Casts at nothing" has its tests: a doomed mob in the band, behind us and past the reach, and a dead one.

## 2. Deleted: 64 files
- **Tests, 3:** `test_arena_floors.py`, `todays_world.py`, `sim_step3.json`.
- **Tools, 56:** 31 in `tools/brain`, 25 in `tools/sim`.
- **The old engine, 5 (the sixth file moved nowhere, it is `old_rules.py`, counted in the tools' folder but deleted with the engine):** `arena.py`, `arena_floors.py`, `tests/world/`'s three data files. With `old_rules.py` that makes 64 with one double count avoided: 3 + 56 + 5, `old_rules.py` being the 65th path I list; **the exact list is `s11\files.md` ("GONE", 64).**
- **Your five doubtful ones all went:** no open step and no open item names them. `mv4b_hang` and `world_blows` stand only in closed reports, `world_blows` also in the old plan prompt; the other three nowhere.
- **Not on the list, but gone too:** `w_more.py`, `w_steps.py`, two `c_batch*.sh`; they only served deleted programs.
- **Kept against the list:** the 19 from before, and `c_h1.py`, which `s5_gate.py` and the recording reader need.
- **Lost only their old half:** `b_speed`, `c_windows` (now just the recording reader), `s3_gate`, `s4_gate`, `s11_gate` (now just the same-runs check), `w_tapes`, `b_quiet`, `mv4b_leash`, and one variant each of `s7d_runs` and `s7e_runs`. `mv4b_rope` plays on the new engine.
- **The hooks** are out of `look.py`, `players/brain.py`, `world.py`, `sheet.py`, `tape.py`.

## 3. After it
- **Same runs:** 36 of 36 equal to the last event, key and figure, against the runs from just before the deletion (50,085 events, 40,737 keys).
- **Imports:** a scan of 1,372 Python files finds none of the 58 gone modules (`s11\imports.py`).
- **Suite:** 150 files, 9 at once. 144 green; six had a failure under load. Five are green alone as whole files; of `test_utility_combat.py` I ran only the failed timing test alone, green.
- **The app from this checkout, off screen:** it started and the bot played The Murky Swamp II for 40 s (15 kills); an experiment of two settings, 3 seeds each, ran; one of its runs was filmed (H.264, yuv420p, 1,200 pictures, the same run to its last of 392 events). Play by keys is covered by the app's tests only.
- **Speed, before / after the hooks' removal,** middle of the runs in s of a core: HHG2 22.1 / 22.5, L1 21.8 / 21.6, AT4 25.4 / 25.3. Not slower beyond the spread (up to 1.1 s). Up to 31 % other load on the PC.
- **Bot speed:** tick 16.5 to 18.4 ms with about 22 % other load (PLAN-movement's jobs); 14.6 and 14.9 earlier today on a quiet PC. No code of perception, brain or Motor changed in between.

## 4. The exam's fingerprint
`measures.py` and `hunt.py` are now in it, with a test seen failing first. A kept forecast holds figures read by both, so changing either makes the forecasts anew (about an hour).

## Guards lost
- That the bot is given the same as in the old simulator, look by look: nothing replaces it.
- `stuck` on one floor. The case it was made for, a mob standing on us, is still held by the wait test on seed 1; whole maps keep the row.
- The Buff test allows one buff cast the bot did not recognise as its own.

## The merges
- **Into `sim-build`:** no conflict (tried). Every forecast of the exam is made anew once.
- **Into `movement-build`:** no conflict now.
  - It is being worked on: new tools (`stall_runs.py`, `stall_gap.py`) run there. Run `s11\imports.py` on the merged checkout (its folder is written in the file) for anything that still imports the old simulator.
  - When the hang is mended, the mark "expected to fail" on `test_hung_2_px_under_a_ropes_top_he_gets_off_it` must come off, or the suite turns red by design.
  - A hang found by the 106 hunts now costs the gate: mend it before MV-5's run of them.
- **Into `utility-build`:** no conflict. PLAN-utility needs the new references in "Decisions in force" (line 24) and a word on rhythm, early keys and waits.
- The lines in other plans that name gone files are as in my first report.

## Left
Nothing of this step. `s11\` is down to 6.6 MB; the frozen copy is deleted. None of my processes runs. Two notes: checking the shortened tools wrote `s4\b.json` and the reader's files for hunt 1 in `c\` again, from the same inputs; and at most 9 workers and one small job computed at a time, at idle priority but for the speed runs and a few short checks.
