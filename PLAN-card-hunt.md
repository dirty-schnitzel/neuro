# PLAN-card-hunt: a hunt on the second PC - the card's perception, the utility brain and the Motor in one program
<!-- status: kept by this plan's manager, read by /director (claude_architecture.md, section 10) -->
## Status
- **Plan:** card-hunt - APPROVED 2026-12-20 (the user: "yes I approve 1-8 explicitely")
- **Home:** `utility-build` (`.claude/worktrees/utility-build`); the executors' branch is `card-hunt-build`, cut off `utility-build` AFTER `dashboard-build` is merged into it (the dashboard's manager, when its step 6b is closed)
- **Updated:** 2026-12-20 (the plan session)
- **Now:** approved; step 1 starts once `dashboard-build` is merged into `utility-build` and `card-hunt-build` is cut
- **Running:** nobody
- **Waiting on the user:** step 1's live gate when its executor asks (15 minutes at this PC)
- **Blocked by:** `dashboard-build` merged into `utility-build` (the channel's card side, `neuro/card/share.py`, must be under the branch); the two names of "For the dashboard's manager" before step 2
- **Needs:** steps 1-3: the card free (one owner), the board on its port, the second PC's game on Henesys Hunting Ground II as Neuralz (1366x768, the minimap open, chat minimized), the user at this PC
- **Next:** step 1 (Opus, high), step 2 (Opus, high), step 3 (Opus, medium)
- **Touches other plans:** PLAN-dashboard (the seam: "For the dashboard's manager"), PLAN-utility (`Situation.late`; its live gates run on this program), PLAN-damage (the same brain files), PLAN-motor and PLAN-card-perception (their code reused; findings handed over)
- **Done:** -
<!-- /status -->

## Decisions in force
- **The goal (the user, 2026-12-20):** a 10-minute hunt on one map on the second PC - Neuralz, Henesys Hunting Ground II -
  with the card's perception, the utility brain and the Motor in one program, the keys through the Arduino. PLAN-utility's
  live rows are measured there and reported; they do not gate. Obvious action items are listed.
- **The second PC is the main path; the host path is priority 2:** kept if it costs little, not designed for.
- **Control:** a dashboard button and **Print Screen** (the user: "Yes print screen controls it as well, but the button does
  activate and deactivate it by click too"). On: the bot is paused and the user's keys through the Arduino take over - never
  both. Off: the bot resumes if it was hunting.
- **The command line keeps working by keys the forwarder's hook catches** (the user): one command starts the program; F7
  hunt, F8 stop, F9 mark, F10 mode work with no dashboard. F7-F10 and Print Screen never reach the second PC's game.
- **The user starts the bot program in a console; the dashboard attaches** (the user). No start button is asked of the dashboard.
- **A Lie Detector in a hunt:** every key up, the siren, the hunt ends, and the keyboard is switched to the second PC at
  once so the user answers from this seat; a new hunt is the user's word (the user).
- **Approved by the user, 2026-12-20, by the report's numbers:** 1 the plan as a whole; 2 the keyboard hook on a thread
  inside the bot's process, with the load path's slow call replaced and a key over 250 ms late never forwarded (C1); 3
  `Situation.late` built in step 2 (C5); 4 L by twelve jumps in place at each hunt's start (C5); 5 where the keyboard
  goes when a hunt ends (C4); 6 a lost board = the program is started again, no reconnect (C6); 7 the host path kept by
  the shared body, no host live run (C8); 8 the two names for the dashboard ("For the dashboard's manager", item 1) -
  "yes I approve 1-8 explicitely".
- **Testing is minimal:** one gate a step, small n; a number is gated only when it decides a design choice.
- **From PLAN-motor, standing:** the board's answer is no proof that a key arrived - the picture is; L (the card's
  lateness) is measured by each hunt's own jumps, never a constant; a key lost: stop and remind the user of the second
  PC's Device Manager setting first.

Words used here. **The board**: the Arduino Leonardo, its USB plug in the second PC, its serial port (COM8) on this PC.
**L**: how much later the card shows a key's effect than this PC's own screen grab would (0.046-0.078 s, PLAN-motor
"Phase 2 as it turned out"). **A look**: one frame the bot perceives, 30 a second. **The guard**: the check that keys may
be written ("the card's picture shows the game in its place"; `CardGuard`, built in PLAN-motor M4b). **The owner of the
keys**: who may type on the second PC at this moment - the bot, the user, or nobody (the keyboard is this PC's).

## What was measured (2026-12-20; scripts `tools\card_hunt\`, outputs `F:\dev\maple-corpus\work\card-hunt-plan\`)
1. **The brain's forecasts under L** (`forecast_age.py` -> `forecast\`; the card recording `20261219_002407_card`, 211 of the
   user's attack presses, beside 403 on the host capture `20261210_001917_1#0`). The state the brain holds at a decision is
   80 ms old on the card (63-96) against 16 ms on the host. Where the body is busy the brain already bridges that (it counts
   from the Motor's key times). Where the body is free it does not: `situation.py:613` (`ahead`), `:621-622` (the walk's end
   inside `x_cast`), `:641-646` (`x_off`) and combat.py's `s.t < s.free_at` tests take the frame for "now". Our forecast x at
   the cast, median absolute error of moving cases: **walking 8.8 px, in the air 8.5 px; with the age counted 1.6 / 1.4 px;
   the host 1.9 / 0.7 px**. The y forecast does not depend on the age. With the age counted 16 of 211 cases are still over
   10 px (the host: 0 of 403; not explained), and standing cases get worse (2.9 -> 5.8 px): the walk belief holds only the
   keys up to the frame's time. A mob moves 3.8 px in L (median; Orange Mushroom 7.6, max 20.8) - not forecast on the host
   either. The row "without the age" is a stand-in for the brain's free branch, not a replay of the brain.
2. **PLAN-card-perception step 4's kills, graded again with L** (`kills_*.py` -> `kills\`; the same recording). Frames at
   arrival - 0.0633 s: **28 of 99 whole-EXP kills not ours** (keys + 88.7 ms: 32; nothing moved: 30) - the clock barely
   matters, because the events use the run's own measured take-off lag, which absorbs a constant shift (it reads 0.038 s
   under L: the host's value, a check on L). The 125 blows not judged ours, by cause: **54 false mobs inside the open
   inventory window**, 28 plain throws (`q` has no window in `track/events.py`: 15 of the 21 killing blows judged
   "another"), 16 Lucky Seven hits at 232-271 px (the events' box ends at 200), 9 attack presses with no MP step, 2 behind
   us, 16 not explained. No case needs another player. Sheet: `kills\L0633\sheet.png`.
3. **The keyboard hook inside the perception's process** (`hook_*.py` -> `hook\`; the real `KeyHook` and `Forwarder` over a
   stand-in board, the card perception on the same recording at 60 frames a second, a swallowed F24 injected from a second
   process). Key injected -> the hook entered, p50 / p99 / max: **alone, as `neuro forward` today, 0.06 / 0.13 / 0.32 ms;
   beside the looks 0.07 / 0.38 / 0.64 ms** (1,074 events at 3 presses a second; 10 a second: max 0.69); to the board's
   write 0.89 ms at most. The loop does not move: 30.0 looks a second, the tick's p99 28.9 / 29.5 / 29.7 ms with no keys /
   3 / 10 presses a second. **The one bad stretch is a map's perceiver being built** (6 s at each new map): the interpreter
   is held twice for 550-620 ms by a sort inside numpy's `unique` over rows (read as `neuro/card/fit.py:72`; the calling
   line was not recorded). A key in those windows waits up to 606 ms, Windows stops waiting for the hook after about 300 ms
   and gives the key to this PC, and the hook then forwards it as well: **2 keys doubled in each of 6 builds**. The hook
   stayed installed after all 12. Not determined: the board's lock shared with a running Motor's key clock.
- **Reused, not measured again:** L 46-78 ms between runs, steady inside one (M4b); the guard's stops - the serial cable 3 of
  3, the key-up 2-7 ms after, standing within the dead-man's 1.1-1.2 s; the HDMI cable, the key-up 0.15-0.18 s after the
  first frame without the game (M4b); 30.0 looks a second with 0 late ticks once garbage collection is frozen (M4b); 70 of
  70 judged presses with their effect in the picture (M5).

## The design
**C1. One program, one holder of the port.** `python -m neuro serve --card --arduino PORT --brain utility --character
NAME [--no-view]`. It is today's `serve --card --observe` (the card's reader, the window finder, the perception, the
dashboard's channel from `share.py`) plus one object that owns the keys (`neuro/card/hands.py`): the one `Leonardo`, the
`Forwarder(remote=True)` with its `KeyHook` on a thread, and, in a hunt, the Motor. `neuro forward` is not run beside it
(the port is busy: said, nothing pressed). `serve --card --observe` with `neuro forward` stays as it is. The hook is a
thread of this process, not a child process: beside the looks it costs under 1 ms (measurement 3). For a map's build, two
things: the slow sort is replaced by one that does not hold the interpreter (the kit's arrays equal before and after,
`hook_gil.py` run again), and **a key event that reaches the hook more than 250 ms late is never forwarded** - Windows
has already given it to this PC - so no stall of any cause can double a key.

**C2. The owner of the keys, and the switch.** Three owners: `bot`, `user`, `pc1` (nobody types on the second PC). One
function changes it, under the board's own lock (`Leonardo.keys`, which every write already takes): the leaving owner is
switched off (the Motor's guard turns false and `release_all`; the forwarder's `set_enabled(False)`, which sends the user's
key-ups), then the board's all-up command, then the new owner is switched on. The Motor writes only while the owner is
`bot` (its `focused()` is the guard AND the owner), the forwarder only while it is `user`; both ask under the same lock as
the write, so a key of one cannot be written after the hand-over. Every command the board is told goes into one log with
its owner (`board.jsonl`): "never both" is read from that file. A process that dies takes the hook with it (the keyboard
is this PC's again) and the board's dead-man lets go 1 s later.

**C3. The keys of the program itself.** The hook notes F7-F10 and Print Screen in every state - swallowed while the owner
is `user` (they would be typed on the second PC), let through otherwise. They and the dashboard's commands meet in one
`pressed(name)`, as `LinkedKeys` does on the host. Print Screen = Control: outside a hunt it switches `user` <-> `pc1`
(today's forward switch); in a hunt it pauses the bot and gives the keys to the user, again it gives them back.

**C4. The phases** (the dashboard's names; `control` is new):
- `observing`: the perception looks, nothing of the bot is pressed, the owner is `user` or `pc1`.
- Hunt (F7 / `hunt`): refused with its reason in the log unless the guard holds and the brain can start. The owner at that
  moment is remembered. -> `hunt starting` (the switch to `bot`) -> `hunting`: first L (C5), then the brain.
- Control on (Print Screen / `control`): -> `control`: the switch to `user`; the looks go on with the user's keys handed
  to the tracker, no brain step. Off: the switch to `bot`, `brain.reset()`, the EXP meter's pause closed, -> `hunting`.
- Stop (F8 / `stop`), the brain's own stop, an error: every key up, `hunt ending`, the owner as remembered, `observing`.
- The Lie Detector: every key up, the siren, the hunt ends, the owner is `user`.
- The guard false in a hunt (C6), Abort (C7): the hunt ends with the owner `pc1`.
Mark and Mode work outside a hunt as on the host: Mark adds or removes the graph node we stand on. A hunt writes its own
run folder, as on the host. Recording is not in this program (`rec_start` / `rec_stop` are dropped with a line).

**C5. The card's lateness in the loop.** The loop is M4b's (`motor_card._live`): a frame's time handed on is its arrival
less L; `Motor.lateness` already makes the Motor right (an expectation waits L longer, the tick's own time is counted from
the arrival; the anchors and the predicted landing need nothing - 227 of 227 take-offs in their window, M4b). Each hunt
measures its own L with M4b's twelve jumps in place before the brain's first step (a jump during which our HP fell is
made again); outside 30-110 ms the hunt does not start. At every change of L the tracker's two measured lag facts drop
their cases. **What the brain still needs (measurement 1): `Situation.late`** = L, 0 on the host - added to the free
branch's horizon in the three places named there, the `s.t < s.free_at` tests made against `s.t + late`, and the walk
belief taken from the Motor's keys up to now, not up to the frame. Nothing of L is taken off a reaction (PLAN-motor's
D2 stands: the bot reacts as the user does through the card). Mobs are not forecast (as on the host): reported.

**C6. The guard.** `CardGuard` as built: the board's link alive, the newest frame under 0.1 s old, the card's rate
59.9-60.1, the game window found at its column parity. It replaces "the game is the focused window on this PC" for Hunt
and for every key of the bot. False in a hunt: the key clock writes nothing more and lets go (it asks before every write
and every 0.05 s), the hunt ends with the guard's reason and the alarm, the owner becomes `pc1`, nothing is pressed again
by itself. It does not govern the user's keys (as `neuro forward` today); a lost board gives the keyboard back to this
PC (the forwarder's own rule). A lost board ends the program's use of the keys: it is started again (no reconnect built).
The scene camera lost is not the guard's: keys up and a pause until it is found, as on the host.

**C7. Abort, the bot's side** (PLAN-dashboard D4 on the Arduino path). `abort` is polled once a look: the switch to `pc1`
(every key up, the board's all-up), the hunt ends, the ack. Outside a hunt it does the same switch. No stretch of this
program goes without a poll for longer than a look once the map is loaded (the map loads while `observing`, phase "asking
the map", keys up). The second press is the dashboard's: it kills the process; the dead-man lets go within 1.2 s and
nothing has to be sent from this PC.

**C8. The host path: kept, at a small cost.** The hunt's per-look body (the brain's step, the Door, the log lines, the
snapshot) moves out of `hunt_utility()` into one class that the host's loop and the card's loop both call, so
PLAN-utility's later steps land in both. `Motor.lateness` 0 and `Situation.late` 0 leave the host identical to the
digit (`tools/dash/same_decisions.py`, `tools/brain/m4b_golden.py`, `tests/test_hunt_utility.py`). No host live run is
made in this plan. If the body does not come out mechanically, the host's file is left alone and the card's loop copies
it (stop rule 6).

## For the dashboard's manager (the one list; nothing of it is made by this plan)
1. `channel.KINDS` gets `control` (argument `on` / `off`; empty = switch) and `channel.PHASES` gets `control`, both appended.
   Needed before step 2 starts.
2. `about` gets two keys from this program: `keys` = `bot` / `user` / `pc1` (the Control button is lit on `user`) and
   `hunts` = true (this owner can hunt: Hunt, Stop, Mark, Mode, Flag, Abort, Control, Exit are offered; Record and Rec stop
   stay dimmed).
3. The snapshot in a hunt is the host's (`link.tick`: the status, `u`, the keys, the EXP, the parts) with `timings.arrival`,
   `L` and `age_ms`; in `observing` and `control` it is step 6b's look snapshot with the user's keys.
4. Abort's second press in card mode: kill only - no key-ups are sent from this PC.
5. **What unblocks what:** step 1 lets the Control button be built and tried outside a hunt; **step 2 unblocks the
   dashboard's step 4 and the card-mode Hunt / Stop / Mark / Mode / Control buttons.**

## The steps (branch `card-hunt-build`; one executor session each; every live gate with the dashboard running)
| # | Builds | The gate | Who, and what it needs |
|---|---|---|---|
| **1** | C1-C3 without a brain: `serve --card --arduino PORT` = observing + the user's keys in one process; `hands.py`, the switch, `board.jsonl`, the program's keys through the hook, the `control` command | **G1.** Tests on a fake serial port: 2,000 random interleavings of the bot's writes, the user's key events and switches - in the board's commands no key goes down while another owner's is down, every switch starts with the all-up. Live: the user plays 5 minutes through it - 0 keys refused, nothing down 2 s after hands off, 30 looks a second, the user's word that it plays as `neuro forward`; Print Screen 10 times with a walk key held - standing within 0.3 s of each "off", the next key typed lands on this PC; F7-F10 pressed while forwarded - each logged, none acts in the game; 3 walks through a portal with a walk key held - no key typed on this PC, the hook's longest wait under 100 ms; the adapter's USB plug pulled 2 times with a walk key held - standing within 1.3 s, the keyboard this PC's, the program says the board is lost | Opus, high. The card, the board, the user 15 minutes |
| **2** | C4-C8: the hunt on the card's loop (`neuro/card/hunt.py`), the shared body, `Situation.late`, L in a hunt, the guard, the Lie Detector's stop, the commands, Abort | **G2.** Tests: the loop on M4b's stand-ins - hunt, Control on and off, Stop, a Lie Detector, the guard false, `abort` - no two owners down in the board's commands, nothing written for 2 s after each stop; the host unchanged (the three checks of C8). Live, a 5-minute hunt started by F7: Control 5 times by Print Screen - 0 overlaps in `board.jsonl`, the hunt goes on after each; with `tools/dash/client.py` in the dashboard's place: `hunt`, `control` on / off, `stop`, and `abort` 3 times with a walk key down - the all-up within 0.07 s of the command, standing 0.5-2.5 s after; the process killed once - moved no more than M4b's bound; the adapter's USB plug pulled 3 times and the HDMI cable once in a hunt - M4b's bounds, the owner `pc1`, nothing pressed after; the logged `x_cast` against where we are seen at the cast, moving casts (n >= 30): median absolute error <= 4 px | Opus, high. The card, the board, the user 30 minutes; item 1 of the dashboard's list |
| **3** | Nothing new: the 10-minute hunt, read by the `run-analyst` | **G3.** One hunt of 600 s on Henesys Hunting Ground II's bottom floor, started by the dashboard's Hunt button if it exists by then, else F7: no stop of the program's making (the guard, an error, the tracker, a key without its effect twice in a row), 0 overlaps in `board.jsonl`, nothing down at the end, late ticks <= 1 %, the board's line 0 refused and dead-man 0. A stop of the brain's own (out of stars, HP) is not the program's: the cause is removed and the hunt made once more. **Reported, not gated:** PLAN-utility's live rows of steps 1 and 2 and PLAN-damage D-4's table beside their host values, L, the `x_cast` error, the share of kills judged ours, the lost-tag share, EXP; then the action items | Opus, medium. The card, the board, the user 15 minutes; stars and potions for 10 minutes |

## Stop rules
1. A gate row missed: stop with the numbers. No workaround, no lowered gate.
2. Keys of two owners down together once, in a test or live: stop; no live run until it is explained.
3. A key without its effect in the picture twice in a row: stop; the Device Manager reminder first (PLAN-motor).
4. L outside 30-110 ms, or a jump of its measurement with no take-off: the hunt does not start (PLAN-motor's rules 11, 12).
5. A change needed in the dashboard's files (`neuro/dash/`: the app, the widgets, the channel's names) or in the card's
   perception: listed for that plan, not made. The one exception is C1's sort on the load path, which changes no value.
6. `same_decisions.py` reports a changed decision on the host, or the hunt's body does not come out of `hunt_utility()`
   mechanically: stop; the fallback (the host's file untouched, the card's loop a copy) is the user's word.
7. Before anything on the real card the executor asks the user that nothing holds it, names what the second PC needs as
   one list, and says where the user's typing goes in each state (Control on: into the game).

## Touches other plans
- **PLAN-dashboard:** the list above. Its step 6b's `Panel` in `card/live.py` is extended, not replaced.
- **PLAN-utility:** `Situation.late` and the walk belief change `situation.py` and `combat.py` (0 on the host: no decision
  changes). Its live gates run on this program from step 3 on. **Handed over, not built here** (measurement 2): the plain
  throw has no window in the events; Lucky Seven hits at 232-271 px where the events' box ends at 200; attack presses with
  no MP step still land a blow; mobs move 4-8 px in L and are not forecast.
- **PLAN-damage:** it changes the same brain files on `utility-build`: `card-hunt-build` merges `utility-build` in at each
  step's start. D-6's run says which path it was made on.
- **PLAN-motor (done):** `CardGuard` and the part `late` are taken from `motor_card.py` / `motor_check.py` as they are;
  `motor-check --card` keeps working. **Possible improvement:** L from the user's own forwarded jumps while `observing`,
  in place of the twelve jumps at a hunt's start.
- **PLAN-card-perception (done):** the open inventory window gives false mobs (54 blows in the recording): after a Control
  with the inventory left open the bot would aim at them - to mask, or the hunt refuses to resume while it is seen.

## Not in this plan
Recording from the hunting program; a reconnect to a lost board; a start button on the dashboard; reactions fitted for the
card (PLAN-utility step 6); floors and looking for mobs (PLAN-utility step 3: the hunt stays on the floor it starts on).

## Session prompts (each: `/goal` on its gate; ends with the `handoff` skill; the plan's state goes into this file)
**Step 1 (Opus, high).** You are the executor of PLAN-card-hunt.md step 1, on branch `card-hunt-build` in its own worktree
(cut off `utility-build` after `dashboard-build` was merged in: check `neuro/card/share.py` exists, else stop). Read the
status block, "Decisions in force", "What was measured" 3, C1-C3 and G1; `neuro/forward.py`, `neuro/leonardo.py`, `neuro/card/live.py`,
`neuro/card/keys.py`. Build C1-C3 with no brain and no Motor; tests first. Before the live rows: ask the user that nothing
holds the card, give the second PC's list, say "with the keyboard forwarded your typing goes into the game". Stop rules
1, 2, 5, 7. Report the gate's rows with numbers.

**Step 2 (Opus, high).** You are the executor of PLAN-card-hunt.md step 2 on `card-hunt-build`; merge `utility-build` in
first. Read the status block, "Decisions in force", "What was measured" 1, C4-C8, "For the dashboard's manager" (item 1
must exist in `neuro/dash/channel.py`, else stop) and G2; `neuro/runtime/motor_card.py`, `hunt_utility.py`,
`neuro/brain/utility/situation.py` at the lines measurement 1 names, `tools/card_hunt/forecast_age.py`. Order: the shared
body with the host proven unchanged, then `Situation.late`, then the card's loop on M4b's stand-ins, then the live rows.
Before them: the card free, the second PC's list (Neuralz on Henesys Hunting Ground II's bottom floor, away from the hay
bales at x -84..+20), where the user's typing goes. Stop rules 1-7. Report the gate's rows with numbers.

**Step 3 (Opus, medium).** You are the executor of PLAN-card-hunt.md step 3 on `card-hunt-build`. Nothing is built. Ask
the user for stars and potions for 10 minutes and that nothing holds the card; start the program and the dashboard; the
user starts the hunt. Hand the run's folder to the `run-analyst` for G3's rows and the reported table (PLAN-utility's live
rows of steps 1 and 2, PLAN-damage D-4's table with `runs\v2\damage_d4\analyst\`'s method, the host's values beside each).
Write the action items that stand out, each with its evidence, into this file's step report. Stop rules 1-3, 7.

## Step 1, the report (2026-12-20; executor, Opus high; `card-hunt-build` 59de2be): G1 MET, every row
**Built (C1-C3, no brain, no Motor):** `neuro/card/hands.py` (the board, `Forwarder(remote=True)` and its `KeyHook` on a
thread of the program; `Hands.switch` the one way the owner `bot` / `user` / `pc1` changes, under `Leonardo.keys`: the
leaving owner's keys up, `R`, the new owner; `BotKeys` writes only while the owner is `bot` - step 2's Motor sender;
`board.jsonl` = every command with `by` and `owner`, the switches, the board's news, the program's own lines as `say`;
`check_board`; the program's keys F7-F10 / Print Screen in the hook; `RunKeys` = a run's keys.jsonl straight from the hook).
`serve --card --arduino PORT [--arduino-tick MS]` (`live.py`: `Panel` extended with `hands`, `about.keys` = the owner;
F7-F10 said "no hunt in this program yet"; a run's `numbers.json` gets `t0_perf`). `leonardo.py`: `on_write(op, a, by)`,
`all_up(by)`. `forward.py`: a key event over `LATE_MS` 250 at the hook is never forwarded (a late key-down is this PC's until
its key-up; a late key-up of a key the board holds for the user still lets go there - the user's OK, 2026-12-20); `KeyHook`
gets `program`, `slow`, `events`. `fit.py`: `unique_pairs` (two stable argsorts) for `np.unique(axis=0)`. Nothing under
`neuro/dash/` changed. **The user's OK (2026-12-20, "1 and 2, ok"):** Print Screen is swallowed in every state (as `neuro
forward`: no Snipping Tool), not only while the owner is `user`; the late key-up rule above.
**C1's sort:** the kit of Henesys Hunting Ground II (10001011) old and new - the fit's voter, 865,436 entries, `uk` / `start`
/ `count` / `off` equal (`tools/card_hunt/sort_equal.py`; the drop pass' voter is empty at load in both); `hook_gil.py` run
again (`F:\dev\maple-corpus\work\card-hunt-plan\hook\after_c1\`): the longest stall of another thread 31.7 ms (before: 621
and 554 ms in `_unique1d`), no `unique` among the long C calls; on 1M rows 441 ms held -> 2 ms.
**G1, the tests:** 2,000 random interleavings of the bot's writes, the user's key events and switches
(`tests/test_card_hands.py`): 0 overlaps, 0 keys written by a non-owner, 0 key-downs between a switch and its all-up (> 3,000
switches); the same on three real threads for 1 s. Proven to catch: the owner check removed -> 2,714 overlaps / 8,741 stale;
the all-up removed -> 8,811 key-downs before it. Suite 1,417 passed; `bot speed` tick 14.6 ms (D-3 14.5; not moved).
**G1, live** (2026-12-20, the user, the dashboard running; `runs\card_hunt\g1` in this worktree, read by
`tools/card_hunt/g1.py` -> `g1.json`):
| Row | Number | |
|---|---|---|
| 5 min of play: 0 keys refused | 0 refused, dead-man 0, 1,931 of 1,932 commands answered (the last on the wire at close) | met |
| nothing down 2 s after hands off | nothing down at the last command; longest hold 11.6 s (right), ended by its key-up | met |
| 30 looks a second | run 1, 287 s: 30.0, 1 late tick of 8,605 | met |
| the user's word: plays as `neuro forward` | 772 key events typed, 1,058 repeats swallowed; the user: "yes, it plays as neuro forward" | met |
| Print Screen x10 with a walk key held: standing within 0.3 s | 10 of 10: 0.241-0.279 s (+1 switch with nothing held) | met |
| the next key typed lands on this PC | 71 key events let through while switched off | met |
| F7-F10 while forwarded: each logged, none in the game | 7 presses, 7 lines, 0 written to the board | met |
| 3 portal walks, walk key held: none typed here, hook wait < 100 ms | 6 map changes; the hook's longest wait 15 ms of 1,959 events, 0 of 50 ms or more, 0 late; a walk key down at 2 of the 6 | met |
| the adapter pulled x2, walk key held: standing within 1.3 s, keyboard this PC's, the board said lost | 1.119 s and 1.238 s after the board's last command; "THE BOARD IS LOST" said; the hook 0 ms | met |
| never both (`board.jsonl`, all four sessions) | 0 overlaps / stale / key before the all-up; 25 switches, 420 key-downs | met |
A third pull (`20261220_231815`) came during the map's load (8.1 s; the looks began at 13.2 s): no picture to time it;
the board's own line came 0.06 s after its last command, the keyboard was this PC's at once.
**Found, for step 2 (not fixed):** while a map's parts are built (~5 s) the program's loop polls nothing - that pull's
"THE BOARD IS LOST" came 5.1 s late (C7 asks a poll a look once the map is loaded). The short runs between portals (2-9 s)
had 1-1.6 % late ticks, all in their first second after a map load.
