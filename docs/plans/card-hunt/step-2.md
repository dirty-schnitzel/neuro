# PLAN-card-hunt: Step 2

Moved word for word from `PLAN-card-hunt.md` (lines 244-308 of it) on 2026-12-21. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: a16a636da8f4cad66da4a608e0014ec2161eccb28210f91de562686523162f9c

<!-- moved text below, word for word -->
## Step 2, the report (2026-12-21; executor, Opus high; `card-hunt-build` 959d2aa): G2 MET but for one row, `x_cast` - MISSED (9.4 px against 4) and ACCEPTED by the user
**Built.** `HuntBody` in `neuro/runtime/hunt_utility.py` (the per-look body both loops call; `NotStarted`, `load_style`, `area_of`,
`make_brain`, `attack_holds`; `Expected.pending`). `Situation.late`, `now = t + late` (`situation.py`; ten `free_at` comparisons of
`combat.py` on `now`, the two that judge the frame's own air on `t`). `neuro/card/hunt.py`: `Lateness` (L by twelve jumps), `Hunt`
(the guard, Control, Stop, Abort, the Lie Detector, 3 s of looks after the end in mode AFTER, `numbers.json`), `publish_hunt` (`L`
and `age_ms` at the snapshot's top level). `card/live.py`: F7-F10 and the dashboard's commands start and drive hunts, each command
noted in `board.jsonl`. `serve --card --arduino PORT --brain utility [--likeness] [--area]`. Nothing under `neuro/dash/` or in the
card's perception changed. Tools: `tools/card_hunt/g2_drive.py`, `g2_kill.py`, `g2_live.py`. Commits 2a98c26 (the merge), 3a2b515,
40c09a8, 6cd8d46, d08223d, 36a7b60, 09c9566, 959d2aa.

**G2, the tests**
| Row | Number | |
|---|---|---|
| the loop on M4b's stand-ins (`tests/test_card_hunt.py`, 17 tests) | hunt, Control on / off (also inside L's jumps), Stop, Lie Detector, the guard (board, window), `abort`: no two owners down, nothing of the bot's written for 2 s after each stop | met |
| the host unchanged (C8's three) | `same_decisions.py`, the merged host 2a98c26 against 959d2aa: NO DECISION CHANGED (the open loop and the arena to the digit; `...\card-hunt-plan\step2\same\final`); `m4b_golden` (in `test_motor_card.py`) and `test_hunt_utility.py` pass | met |
| the whole suite | 1,448 tests, run in four parts at once: 1,444 passed; 4 timing tests failed under that load and pass alone. `bot speed`: 15.0 ms earlier in the step (step 1: 14.6); at the end tick 20.0 ms, with the user's program on the GPU | met |

**G2, live** (Neuralz, Henesys Hunting Ground II; `runs\card_hunt\g2` in this worktree, six programs; read by `g2_live.py` ->
`g2_part6.json`)
| Row | Number | |
|---|---|---|
| 5 min by F7, Control x5, the hunt goes on after each | 334 s; on / off 7 times (6 Print Screen, 1 the dashboard's button), the brain's looks back after each | met |
| 0 overlaps in `board.jsonl` | 0 overlaps / stale / key before the all-up in all six files: 31,533 commands, 111 switches | met |
| `client.py`'s commands: hunt, control on / off, stop | acks 32.5 / 3.1 / 31.3 / 28.7 ms, the phases followed | met |
| `abort` x3, a walk key down: all-up <= 0.07 s, standing 0.5-2.5 s after | 27.6 / 27.8 / 22.7 ms; 0.0 px on 60 looks each (the third series; the two before it: below) | met |
| the process killed once: M4b's bound | `left` down; 155 px, the bound 194; then 0.0 px on 179 looks (`g2_kill3.txt`) | met |
| the adapter's USB plug pulled (**once: the user, "lets change to 1 usb pull"; the gate said 3**) | `left` down, in the air; 114 px, the bound 194; the owner `pc1` 0.02 s after the loss; nothing pressed after | met |
| the HDMI cable once | `right` down: its key-up 23 ms after the first frame without the game (the bound 0.5 s), the owner `pc1` 0.64 s after it, nothing pressed after. The place once standing was not seen (no picture) | met; the user: "accept this hdmi test as passed" |
| **`x_cast`, moving casts, median <= 4 px** | **9.4 px** (n 68, p90 40.2, max 63.8). All of the day's hunts: 8.9 (n 84) | **MISSED; the user: "accept the x_cast missed gate"** |

- **`x_cast`:** by shot (all hunts): moving jump-shot 15.3 (n 59), in place 4.5 (n 37); the shot is decided 0.42 s before its cast.
  D-6's host hunt by the same method: 7.1 px (n 71), moving jump-shot 8.5, in place 2.0 - the host misses 4 px too. What the card
  adds is not explained. Step 3 reports the row again.
- **L of the 23 hunts that got one:** 55-86 ms (inside 30-110; the plan expected 46-78; three hunts above 78).
- **Late ticks:** the 5-minute hunt 7 of 10,009 = 0.07 %, the others 0 or 1. A look with the brain and the record p50 24.7 / p99 29.9 ms.
- **The aborts before:** the first nine (three drivers) had the all-up in 4-34 ms but no looks after them (added: d08223d). Then one
  at 0.0 px and one at **19 px**: jump went down 37 ms before the all-up, the jump flew on and landed 0.70 s after the command, still
  from there on; nothing was pressed. An abort in a jump can always read so.

**"A key without its effect": four of the day's five were a mob's hit.** Five hunts ended in L's jumps by "showed no take-off". The
place and the HP around each key: in four (09:48, 10:32 twice, 10:42) a knock-back of 80-90 px began within 0.15 s of the key and the
HP fell 0.2-0.4 s after it - the key came in the air. Such a jump is now made again (959d2aa), a key with no effect and no HP loss
still ends the hunt. **One stays open (09:03:20, the day's first hunt):** no move, no hit. The user's own keys had gone through the
board until 0.04 s before; Return came right after - an open chat box would fit, not confirmed. Not twice in a row (stop rule 3 not
reached). The Device Manager setting was ticked on the three "Logitech USB Input Device" entries of the board and is off since 10:21
(the user); nothing measured here says it mattered.

**Found by the live rows and fixed, each with its test:**
- An abort was acked after the 3 s of looks (3.0 s): now when the keys are up (36a7b60).
- A guard's stop played 1.5 s of beeps before the owner changed, with no poll and no look (the first HDMI pull: the owner `pc1` 2.05 s
  after the first frame without the game; no key was down): the alarm has its own thread (09c9566; the second pull is the row above).
- `g2_live.py` joined the programs' board files: a killed program's last key has no release in its file, and read as 34 overlaps with
  the next one's keys. Each file alone now.

**Found, not fixed:**
- **C7 is not met to the letter:** the longest time between two polls was 83-115 ms in every hunt - in the hunt's start, before its first
  look (no key is down there); the brain's first look after L passes over one or two frames (67-100 ms).
- **After the HDMI cable is back the game's window has black borders on the second PC and the hunt does not start until the window is moved
  (the user: "solved by moving the window anywhere").** Beside it: F7 within the first seconds is refused, the card's rate not yet 59.9-60.1.
- The finder says "the window is not seen" 0.54-0.64 s after the picture goes (three misses at 0.25 s); until then the lost scene camera's
  pause holds the keys up.
- After a USB pull the program must be started again: as decided (item 6); the user again: "I can accept this".
- The brain stands still on a floor with no mob ("stuck", hunts 3-9): it does not change floors (PLAN-utility step 3).

**For step 3:** start on the y -325 floor (mobs on it); Lucky Seven's stars and the HP before it (HP was at 43 % once today).
