# PLAN-card-hunt: a hunt on the second PC - the card's perception, the utility brain and the Motor in one program
<!-- status: kept by this plan's manager, read by /director (claude_architecture.md, section 10) -->
## Status
- **Plan:** card-hunt - APPROVED 2026-12-20 (the user: "yes I approve 1-8 explicitely")
- **Home:** `card-hunt-build` (`.claude/worktrees/card-hunt-build`); `utility-build`'s copy stops at the approval
- **Updated:** 2026-12-22 (the manager: step 2d added)
- **Now:** step 2d (Record, Rec stop and the Lie Detector in `neuro play`) waiting to start, after PLAN-dashboard step 11; steps 1-2c are done and filed
- **Running:** nobody
- **Waiting on the user:** 1. start step 2d's executor once step 11 is done 2. before 2d's live rows: the game's face expressions moved off F5 / F6 3. Neuralz's profile at Lucky Seven 9 committed (uncommitted since 2026-12-21 19:47) 4. step 3 after 2d: 10 minutes, stars and potions, no Control
- **Blocked by:** PLAN-dashboard step 11 (the hole holds the window's place; the scene camera found again by the minimap): its executor works in this worktree, uncommitted - no bot run here until it ends
- **Needs:** step 2d, then step 3: the card free, the board on its port, Neuralz on the y -325 floor, the user 15 minutes each
- **Next:** step 2d (Opus, high), then step 3 (Opus, medium); both in "Session prompts"
- **Touches other plans:** PLAN-dashboard (2c changes its files - stop rule 5's exception - and `card/live.py`: its step 5's card half can go on, 2c is done; 2c's kill at Exit answers its open question 2; its window once measured 3840x2160 for 5 s, cause not known: step-2c.md), PLAN-utility (its live gates run on this program), PLAN-damage (the same brain files), PLAN-motor and PLAN-card-perception (code reused; findings handed over)
- **Done:** steps 1, 2, 2b, 2c (reports: `docs/plans/card-hunt/`)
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
- **One command starts everything (the user, 2026-12-21: "run everything from one command - dashboard, game, keys"; "approved"):**
  `python -m neuro play`, step 2c, C9. Replaces "the user starts the bot program in a console, the dashboard attaches; no
  start button"; the two separate commands keep working.
- **One window, the dashboard (the user, 2026-12-21):** the bot program opens none of its own; a blue **PC View** button opens
  the second PC's whole screen when asked. The dashboard opens filling the FHD monitor; dragging and resizing are PLAN-dashboard
  step 7. **The mouse:** the second PC has its own, connected "for now"; forwarding it "will be added later on" (the user).
- **Step 2b, accepted by the user, 2026-12-21** ("step is complete as far as I'm concerned"): 383 s of play in three hunts in
  place of one of 5 minutes. For step 3: ten minutes on one floor will hold pauses when the floor has no mobs.
  `docs/plans/card-hunt/step-2b.md`.
- **A Lie Detector in a hunt:** every key up, the siren, the hunt ends, and the keyboard is switched to the second PC at
  once so the user answers from this seat; a new hunt is the user's word (the user).
- **Approved by the user, 2026-12-20, by the report's numbers:** 1 the plan as a whole; 2 the keyboard hook on a thread
  inside the bot's process, with the load path's slow call replaced and a key over 250 ms late never forwarded (C1); 3
  `Situation.late` built in step 2 (C5); ~~4 L by twelve jumps in place at each hunt's start (C5)~~ (replaced 2026-12-21, below); 5 where the keyboard
  goes when a hunt ends (C4); 6 a lost board = the program is started again, no reconnect (C6); 7 the host path kept by
  the shared body, no host live run (C8); 8 the two names for the dashboard ("For the dashboard's manager", item 1) -
  "yes I approve 1-8 explicitely".
- **`card-hunt-build` is merged into `utility-build` after step 3 (the user, 2026-12-22: "yes, record the merge into utility-build after step 3"):** PLAN-utility's live gates and PLAN-dashboard step 5's card half need its code.
- **Step 2d, approved by the user 2026-12-22 ("Start the plan"):** Record, Rec stop, F5 / F6 and the Lie Detector clip in `neuro play`, as on the host (C10; the user: "all buttons should work in neuro play just like in the other mode"). It replaces C4's "Recording is not in this program", "Not in this plan"'s recording and item 2's dimmed Record. Late ticks up to 5 % while a recording runs (the user; "if it's really problematic we can drop this"). Mark and Mode (platform mode) unavailable: OK (the user).
- **Step 2d, accepted by the user, 2026-12-22** ("accepted"; the buttons: "everything worked great"): the live recording 92.7 s
  in place of 3 minutes. Character re-reads its file between hunts only at the next hunt (a fix proposed, not built). Step 2d's report.
- **Testing is minimal:** one gate a step, small n; a number is gated only when it decides a design choice.
- **From PLAN-motor, standing:** the board's answer is no proof that a key arrived - the picture is; a key lost: stop and remind the user of the second
  PC's Device Manager setting first.
- **Step 1 (the user, 2026-12-20, "1 and 2, ok"):** Print Screen is swallowed in every state, as in `neuro forward` (no
  Snipping Tool); a key event over 250 ms late at the hook is never forwarded - a late key-down stays this PC's until its
  key-up, a late key-up of a key the board holds for the user still lets go there. `docs/plans/card-hunt/step-1.md`.
- **Found by step 1, for step 2 (C7):** while a map's parts are built (~5 s) the program's loop polls nothing - a board
  lost then is said 5.1 s late; poll once a look as soon as the map is loaded. The first second after a map load has
  1-1.6 % late ticks. `docs/plans/card-hunt/step-1.md`.
- **No jumps at a hunt's start (the user, 2026-12-21: "jumping like that gives you away as a non human"; "just the last
  value + correction is good enough"):** L starts at the last hunt's value and is corrected by the jumps the bot makes in
  play; not from the user's own jumps. Replaces decision 4 and, for a hunt, PLAN-motor's "never a constant". Step 2b, C5b.
- **Step 2, accepted by the user, 2026-12-21:** `x_cast` missed (moving casts 9.4 px against 4; the host 7.1 by the same
  method; what the card adds is not explained - step 3 reports it again); one USB pull in place of three; the HDMI row
  passed; a new start of the program after a USB pull. `docs/plans/card-hunt/step-2.md`.
- **Step 2c, accepted by the user, 2026-12-21** ("Accept what we have"): 88.7 s in place of the 2-minute hunt. The false "out of
  stars" after a Control in a held shot: "Document it, will fix later if I encounter it naturally". `docs/plans/card-hunt/step-2c.md`, "Found".
- **From step 2, for the live rows:** start on the y -325 floor (mobs on it); after the HDMI cable was out, move the game's
  window on the second PC; no F7 in the first seconds (the card's rate is not yet read). `docs/plans/card-hunt/step-2.md`.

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
run folder, as on the host. ~~Recording is not in this program (`rec_start` / `rec_stop` are dropped with a line).~~ Replaced by step 2d (C10, 2026-12-22).

**C5. The card's lateness in the loop.** The loop is M4b's (`motor_card._live`): a frame's time handed on is its arrival
less L; `Motor.lateness` already makes the Motor right (an expectation waits L longer, the tick's own time is counted from
the arrival; the anchors and the predicted landing need nothing - 227 of 227 take-offs in their window, M4b). Each hunt
measures its own L with M4b's twelve jumps in place before the brain's first step (a jump during which our HP fell is
made again); outside 30-110 ms the hunt does not start. At every change of L the tracker's two measured lag facts drop
their cases. **What the brain still needs (measurement 1): `Situation.late`** = L, 0 on the host - added to the free
branch's horizon in the three places named there, the `s.t < s.free_at` tests made against `s.t + late`, and the walk
belief taken from the Motor's keys up to now, not up to the frame. Nothing of L is taken off a reaction (PLAN-motor's
D2 stands: the bot reacts as the user does through the card). Mobs are not forecast (as on the host): reported.
*The twelve jumps are taken out by C5b (step 2b); the rest of C5 stands.*

**C5b. L with no start jumps (step 2b; the user, 2026-12-21).** The brain plays from the hunt's first look.
- **The start value:** the last hunt's final L, kept in a small file outside git so that it outlives the program; 65 ms
  when there is none or it is outside 30-110.
- **The correction:** the bot's own jumps in play. A case = `m5_lag_check.py`'s strict judge (the look before the key seen
  and standing, no swing running, us seen on every look to the take-off, no mob's hit); its value = the first air look's
  ARRIVAL less the key's sent time less the host's 0.038 s, so it does not depend on the L in use. L = a median that holds
  the start value as a few cases (6 in the measurement); an average is pulled off by outliers. L moves by at most 1 ms a
  look, and the times handed on never go back.
- **One place only.** The tracker's `us.takeoff_lag_s` is measured on the moved clock and takes up an error of L by
  itself: a change of L must not be counted there a second time (its cases moved with L, or dropped as today, or the
  host's value held: the executor's choice, proven by the test).
- **What the start jumps also checked stays:** the hunt ends when the median of 12 or more cases is outside 30-110 ms, and
  when two jump keys in a row show no take-off with no HP lost (an open chat box; stop rule 3's reminder).
- `motor-check --card` keeps its part `late`: a measuring tool, not a hunt.
- **Measured (the manager, 2026-12-21; `F:\dev\maple-corpus\work\card-hunt-plan\late\`: scripts, `out.txt`):** today's 21
  hunts read L 55-86 ms by twelve jumps (one jump's sd 12.6 ms, so a median of twelve is good to about 4.4); 65 ms is off
  by 5.5 ms (p50), 21 at most; the last hunt's value by 5.3, 22.6 at most. By measurement 1 (7.2 px for 63 ms) that is
  0.6 px of `x_cast`, 2.4 at most. The one long hunt: twelve jumps said 69.4, its 51 jumps in play 79.4 - why they differ
  is not known (noise, a drift or a bias of jumps in play). Usable jumps: about 10 a minute. The brain's first step came
  17.5-19.3 s after F7; 5 of 35 starts ended in the jumps.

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

**C9. One command, one window (step 2c; the user, 2026-12-21).**
- **`python -m neuro play`** opens the dashboard in card mode, which starts the bot program (`serve OUT --card --arduino PORT
  --brain utility --character NAME --no-view`) as its child with no console, as it starts `record` today. Defaults: COM8, Neuralz,
  the utility brain, `runs\card_hunt`; each an argument. **Two processes stay:** the drawing cannot delay the bot's keys, and a
  crash of one is not the other's. The bot program never imports PySide6.
- **The child's life.** One already running is attached to, never started twice. Its output goes to a file; ended before its channel
  is up (the board or the card busy), its reason is shown in the dashboard's log. Ended later (a USB pull): the Hunt button reads
  "Start" and starts the program again, never a hunt by itself. Exit sends `quit`; not ended after 2 s it is killed (the venv's
  python.exe is a launcher: the kill reaches the program in its child), and the board's dead-man lets every key go in about 1 s.
  The dashboard gone: the bot goes on, F8 and Print Screen work, `neuro play` attaches again.
- **PC View:** a blue button beside Control, lit while its window is open; a new command at the end of `channel.KINDS`, read
  wherever Flag is (observing, waiting for the game window, in a hunt). The window is the bot program's own `Viewer` with the
  card's whole 1920x1080 frame, on the main monitor (3440x1440). Closing it, or a second press, ends the window alone - never the
  program or a hunt (a closed `Viewer` ends the program today: `over()`). It does not move the keyboard; Control does.
- **Win, Tab and Backspace** are forwarded like the other keys (`CODES` has none of the three today), up at every switch.
- **The screen:** the dashboard opens on the monitor of exactly 1920x1080, without one on the main monitor; `--screen` overrides.

**C10. Recording in the card program (step 2d; the user, 2026-12-22).**
- **Record and Rec stop** (and F5 / F6, caught by the hook like F7-F10: never in the game; the user moves the game's face expressions off
  them) work in every state: observing, waiting for the game window, in a hunt, in Control. Rec stop ends the recording only: a hunt
  goes on, Control stays. A recording spans hunts started and stopped, Control on and off, the window lost and found. One at a time.
- **What it writes:** what `record --card` writes (every card frame at 60 a second lossless, `frames.jsonl`, `window.jsonl`, `crc.npy`,
  `session.json`), from the program's own reader by a tap like `record --card`'s `tape()`, into the bank's `card\` folder.
  `keys.jsonl` holds the bot's keys (the Motor's) and the user's (the hook's), each with its owner; the facts list the hunts and
  Control periods inside it. **A recording in which a hunt ran gets the label `bot` by itself** (the user: "ok recommendation taken").
- **The Lie Detector** is always recorded by `neuro play`, in every state, hunting or not (the user: "Lie detector should be always
  recorded by neuro play, at all times even when not hunting"), as serve does: a clip of its own into the bank's lie folder until its
  window is gone, beside the siren and the hunt's stop as today; during a manual recording it goes into that one (serve's rule,
  2026-12-04). Tests only: "It's not live testable so do it with only internal tests".
- **Exit or a lost board while recording:** the recording closed and complete before the program ends.
- **Buttons:** `offered()` gives Record and Rec stop to the card program; every other button of `neuro play` checked against serve
  on the host, a non-working one reported with a fix proposed. Mark and Mode (platform mode) stay unavailable (the user: OK).
- **The risk:** lossless 1920x1080 at 60 a second has never run beside the perception and a hunt: measured first on the stand-ins.

## For the dashboard's manager (the one list; nothing of it is made by this plan but by step 2c, C9)
1. `channel.KINDS` gets `control` (argument `on` / `off`; empty = switch) and `channel.PHASES` gets `control`, both appended.
   Needed before step 2 starts.
2. `about` gets two keys from this program: `keys` = `bot` / `user` / `pc1` (the Control button is lit on `user`) and
   `hunts` = true (this owner can hunt: Hunt, Stop, Mark, Mode, Flag, Abort, Control, Exit are offered; Record and Rec stop
   stay dimmed - offered from step 2d, C10). **Abort is not offered: replaced by the user's decision (PLAN-dashboard, step 10) - the Control button
   sits in Abort's place; the bot's `abort` command stays, tried with `tools/dash/client.py`.**
3. The snapshot in a hunt is the host's (`link.tick`: the status, `u`, the keys, the EXP, the parts) with `timings.arrival`,
   `L` and `age_ms` - **`L` (seconds) and `age_ms` at the snapshot's TOP level: the dashboard reads them there, and
   `link.snapshot` does not carry `timings` through (PLAN-dashboard step 10's report)**; in `observing` and `control` it is step 6b's look snapshot with the user's keys.
4. Abort's second press in card mode: kill only - no key-ups are sent from this PC.
5. **What unblocks what:** step 1 lets the Control button be built and tried outside a hunt; **step 2 unblocks the
   dashboard's step 4 and the card-mode Hunt / Stop / Mark / Mode / Control buttons.**
6. **Changed here on 2026-12-21, asked for by the user** (stop rule 5 does not cover it): Combat, Tick, Status and EXP refresh together
   about 9 times a second, not 30 (`SLOW_S` = 1/9 s in `neuro/dash/app.py`; 1/3 s was too slow for the user); the rest as before.

**From the dashboard's manager, 2026-12-20 (PLAN-dashboard step 10, done and in `utility-build` at cfdc965; its report:
`docs/plans/dashboard/step-10.md`):** item 1 exists - `control` is in `channel.KINDS` and `channel.PHASES`. The dashboard
reads `L` (in seconds) and `age_ms` at the snapshot's TOP level, so step 2 puts them there (item 3). The board has no
Abort button any more (the user: "let's add that Control button instead of Abort, same location"): item 2's list is
Hunt, Stop, Mark, Mode, Flag, Control, Exit, and item 4 is not built; the `abort` command stays and G2 tests it with
`tools/dash/client.py` as written. A stand-in owner for the dashboard's side: `tools/dash/card/standin_hunt.py`.

## The steps (branch `card-hunt-build`; one executor session each; every live gate with the dashboard running)
| # | Builds | The gate | Who, and what it needs |
|---|---|---|---|
| **1** | C1-C3 without a brain: `serve --card --arduino PORT` = observing + the user's keys in one process; `hands.py`, the switch, `board.jsonl`, the program's keys through the hook, the `control` command | **G1.** Tests on a fake serial port: 2,000 random interleavings of the bot's writes, the user's key events and switches - in the board's commands no key goes down while another owner's is down, every switch starts with the all-up. Live: the user plays 5 minutes through it - 0 keys refused, nothing down 2 s after hands off, 30 looks a second, the user's word that it plays as `neuro forward`; Print Screen 10 times with a walk key held - standing within 0.3 s of each "off", the next key typed lands on this PC; F7-F10 pressed while forwarded - each logged, none acts in the game; 3 walks through a portal with a walk key held - no key typed on this PC, the hook's longest wait under 100 ms; the adapter's USB plug pulled 2 times with a walk key held - standing within 1.3 s, the keyboard this PC's, the program says the board is lost | Opus, high. The card, the board, the user 15 minutes |
| **2** | C4-C8: the hunt on the card's loop (`neuro/card/hunt.py`), the shared body, `Situation.late`, L in a hunt, the guard, the Lie Detector's stop, the commands, Abort | **G2.** Tests: the loop on M4b's stand-ins - hunt, Control on and off, Stop, a Lie Detector, the guard false, `abort` - no two owners down in the board's commands, nothing written for 2 s after each stop; the host unchanged (the three checks of C8). Live, a 5-minute hunt started by F7: Control 5 times by Print Screen - 0 overlaps in `board.jsonl`, the hunt goes on after each; with `tools/dash/client.py` in the dashboard's place: `hunt`, `control` on / off, `stop`, and `abort` 3 times with a walk key down - the all-up within 0.07 s of the command, standing 0.5-2.5 s after; the process killed once - moved no more than M4b's bound; the adapter's USB plug pulled 3 times and the HDMI cable once in a hunt - M4b's bounds, the owner `pc1`, nothing pressed after; the logged `x_cast` against where we are seen at the cast, moving casts (n >= 30): median absolute error <= 4 px | Opus, high. The card, the board, the user 30 minutes; item 1 of the dashboard's list |
| **2b** | C5b: a hunt with no start jumps - L from the last hunt's value, corrected by the jumps in play | **G2b.** Tests: the correction on recorded jumps (`lag.json` rec1, 234; the long hunt `20261221_090354_card_hunt_2`, 51) from starts of 55, 66 and 86 ms - after 25 cases p90 of |L - the run's own median| <= 12 ms; on the stand-ins, a true L of 85 ms with a start of 65 - L within 5 ms after 40 cases and `us.takeoff_lag_s` within 10 ms of 0.038 s (not counted twice), no step over 1 ms a look, no time handed on going back; a mob's hit is no case; the two stops of C5b; the last value read, written, and missing; the host unchanged (`same_decisions.py`). Live, a 5-minute hunt by F7 on the y -325 floor, then a second start of 1 minute: no jump before the brain's first step, that step within 2 s of F7; the second hunt starts at the first's final L; that final L within 10 ms of the median of the hunt's own cases (n >= 20, else the hunt is made longer); 0 overlaps, late ticks <= 1 %; the user's word that the start looks natural. Reported: L over the hunt, `x_cast` | Opus, high. The card, the board, the user 15 minutes |
| **2c** | C9: `neuro play`, the bot program as the dashboard's child, PC View, Win / Tab / Backspace, the dashboard on the FHD monitor | **G2c.** Tests: one start gives one bot program; attach; a failed start shown; Exit, and a hung program killed; Start after an end; PC View on / off / closed in a hunt, and the hunt goes on; the three keys down, up and released at a switch; the screen's choice; the host unchanged (`same_decisions.py`). Live: `neuro play` gives a dashboard filling the FHD monitor and no second game window; a 2-minute hunt with PC View opened and closed 3 times - the hunt goes on, 0 overlaps, late ticks <= 1 %; the game closed on the second PC and reopened by the user through PC View, Control and its mouse - the program finds it again with no restart, Win, Tab and Backspace each work there; one USB pull, then Start brings the program back; Exit leaves no neuro process and no key down | Opus, high. The card, the board, the user 15 minutes |
| **2d** | C10: Record, Rec stop, F5 / F6 and the Lie Detector clip in `neuro play`; every button checked against the host | **G2d.** First, on the stand-ins: the encoder and 30 looks a second together - late ticks <= 5 %, else stop with the numbers. Tests: rec_start / rec_stop in each phase; a recording across a hunt's start and stop, Control on and off, the window lost and found - frame numbers contiguous; Exit while recording - complete files; every key in `keys.jsonl` with its owner; the label `bot` when a hunt ran; a Lie Detector on recorded card frames (observing, in a hunt, in Control, in a manual recording) - its clip, or into the running recording, ended when its window is gone (tests only); the host unchanged (`same_decisions.py`). Live, a 3-minute recording from the dashboard (observing, Hunt, Control on and off, Stop, Rec stop): 0 frames dropped by the encoder, late ticks <= 5 % while recording, 0 overlaps in `board.jsonl`, every frame's read-back matches its CRC (`tools/perc/frames.py`), the bot's and the user's keys both in `keys.jsonl`, F5 / F6 work and never reach the game, the user's word that every button works | Opus, high. The card, the board, the user 15 minutes; the face expressions off F5 / F6 |
| **3** | Nothing new: the 10-minute hunt, read by the `run-analyst` | **G3.** One hunt of 600 s on Henesys Hunting Ground II's y -325 floor (step 2: mobs on it), started by the dashboard's Hunt button if it exists by then, else F7: no stop of the program's making (the guard, an error, the tracker, a key without its effect twice in a row), 0 overlaps in `board.jsonl`, nothing down at the end, late ticks <= 1 %, the board's line 0 refused and dead-man 0. A stop of the brain's own (out of stars, HP) is not the program's: the cause is removed and the hunt made once more. **Reported, not gated:** PLAN-utility's live rows of steps 1 and 2 and PLAN-damage D-4's table beside their host values, L, the `x_cast` error, the share of kills judged ours, the lost-tag share, EXP; then the action items | Opus, medium. The card, the board, the user 15 minutes; stars and potions for 10 minutes |

## Stop rules
1. A gate row missed: stop with the numbers. No workaround, no lowered gate.
2. Keys of two owners down together once, in a test or live: stop; no live run until it is explained.
3. A key without its effect in the picture twice in a row: stop; the Device Manager reminder first (PLAN-motor).
4. L by 12 or more jumps in play outside 30-110 ms, or two jump keys in a row with no take-off and no HP lost: the hunt ends
   (C5b; PLAN-motor's rules 11, 12).
5. A change needed in the dashboard's files (`neuro/dash/`: the app, the widgets, the channel's names) or in the card's
   perception: listed for that plan, not made. The exceptions: C1's sort on the load path, which
   changes no value; and step 2c (the user, 2026-12-21): `neuro/dash/`'s `app.py`, `widgets.py`, `view.py` and `channel.py` (one
   command's name added at the end); and step 2d (the user, 2026-12-22): `app.py`'s `offered()` for Record and Rec stop.
6. `same_decisions.py` reports a changed decision on the host, or the hunt's body does not come out of `hunt_utility()`
   mechanically: stop; the fallback (the host's file untouched, the card's loop a copy) is the user's word.
7. Before anything on the real card the executor asks the user that nothing holds it, names what the second PC needs as
   one list, and says where the user's typing goes in each state (Control on: into the game).

## Touches other plans
- **PLAN-dashboard:** the list above. Its step 6b's `Panel` in `card/live.py` is extended, not replaced.
- **PLAN-utility:** `Situation.late` and the walk belief change `situation.py` and `combat.py` (0 on the host: no decision
  changes). Its live gates run on this program from step 3 on. **Handed over, not built here** (measurement 2): the plain
  throw has no window in the events; Lucky Seven hits at 232-271 px where the events' box ends at 200; attack presses with
  no MP step still land a blow; mobs move 4-8 px in L and are not forecast. **From step 2c, not scheduled (the user: "will fix
  later if I encounter it naturally"):** a Control of about 4 s or more inside a held shot leaves the casts not begun on the brain's
  list and can end the hunt with a false "out of stars" (`docs/plans/card-hunt/step-2c.md`, "Found").
- **PLAN-damage:** it changes the same brain files on `utility-build`: `card-hunt-build` merges `utility-build` in at each
  step's start. D-6's run says which path it was made on.
- **PLAN-motor (done):** `CardGuard` and the part `late` are taken from `motor_card.py` / `motor_check.py` as they are;
  `motor-check --card` keeps working, with its twelve jumps.
- **PLAN-card-perception (done):** the open inventory window gives false mobs (54 blows in the recording): after a Control
  with the inventory left open the bot would aim at them - to mask, or the hunt refuses to resume while it is seen.

## Not in this plan
A reconnect to a lost board; the mouse forwarded (later: the user); reactions fitted for the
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
*Since this prompt was written (the manager, 2026-12-21):* this plan's live copy is on `card-hunt-build`; step 1's report is
`docs/plans/card-hunt/step-1.md` and its finding for C7 is in "Decisions in force"; the merge brings PLAN-damage D-6's brain
commits (`same_decisions.py` is run after it, on the merged host); "For the dashboard's manager" items 2-3 carry step 10's
two notes (no Abort button; `L` and `age_ms` at the snapshot's top level); the board is shared with D-6's live run - ask the user that it is free.

**Step 2b (Opus, high).** You are the executor of PLAN-card-hunt.md step 2b on `card-hunt-build`: a hunt no longer jumps
twelve times at its start. Merge `origin/utility-build` in first: it holds PLAN-utility 2b-2's offline pass, brain changes in
files step 2 changed too (`combat.py`, `situation.py`, `hunt_utility.py`; `motor.py`). `same_decisions.py`: the merged host
against `origin/utility-build`, and again at the step's end against the merge. Read the status block, "Decisions in force",
C5, C5b, G2b and stop rules 1-7; `neuro/card/hunt.py` (`Lateness`, `Hunt`), `neuro/track/measure.py` (`us.takeoff_lag_s`),
`tools/brain/m5_lag_check.py` (the strict judge), `F:\dev\maple-corpus\work\card-hunt-plan\late\` (the measurement).
Order: the correction as a part of its own, tested on the recorded jumps; then the hunt on the stand-ins, the start jumps
taken out; then `same_decisions.py`; then the live rows. Before them: ask the user that nothing holds the card or the
board (PLAN-damage D-6's live run uses the same board), give the second PC's list (Neuralz on Henesys Hunting Ground II's
y -325 floor, 1366x768, the minimap open, chat minimized and no chat box open, stars and potions), say where the user's
typing goes. `x_cast` is reported, not worked on. Report G2b's rows with numbers.

**Step 2c (Opus, high).** You are the executor of PLAN-card-hunt.md step 2c (Opus, high), in the worktree .claude/worktrees/card-hunt-build on branch card-hunt-build. The plan's live copy is on this branch. The step: `python -m neuro play` starts everything - the dashboard, and by it the bot program with the card and the board; one window; a PC View button; the dashboard on the 1920x1080 monitor.

First: merge origin/utility-build in if it moved, and run tools/dash/same_decisions.py on the merged host against it.

Read: the status block, "Decisions in force", C1-C4, C9 and G2c, the stop rules (rule 5's exception names the dashboard files you may change). Code: neuro/dash/app.py (start_child, childcare, close, offered, run's --screen), neuro/dash/widgets.py (the buttons), neuro/dash/channel.py (KINDS: append only), neuro/card/live.py (Viewer, Panel, serve_card's over()), neuro/card/hands.py, neuro/forward.py and neuro/leonardo.py (KEYS, CODES), neuro/__main__.py. The dashboard's design, for reference: PLAN-dashboard.md D1, D2, D6.

Mind:
- The dashboard and the bot program stay two processes, and the bot program never imports PySide6.
- The venv's python.exe is a launcher: the bot program runs in its child, so a kill must reach that one.
- PC View is the bot program's own Viewer, opened by a command. Today a closed viewer ends the program (over()): PC View's must not. It is read wherever Flag is: observing, waiting for the game window, in a hunt.
- Win, Tab and Backspace: check that the firmware takes their codes. Every key goes up at a switch, these too.
- `serve --card`, `dash --mode card` and `neuro forward` keep working as today.

Order: tests first; the command and the child's life; the screen; PC View; the three keys; then the live rows. Before anything on the real card: ask the user that nothing holds the card or the board (PLAN-damage D-6's live run uses the same board). Give the second PC's needs as one list: Neuralz on Henesys Hunting Ground II's y -325 floor, 1366x768, the minimap open, chat minimized and no chat box open, stars and potions, its own mouse connected. Say where the user's typing goes in each state (Control on: into the second PC; Alt+Tab and Win too), and that they should not type into the Claude window during a hunt.

Stop rules 1-7. Report G2c's rows with numbers as "Step 2c, the report" at the end of the plan, commit the plan file alone (git commit -- PLAN-card-hunt.md) and push; end with the handoff skill.

**Step 2d (Opus, high).** You are the executor of PLAN-card-hunt.md step 2d on `card-hunt-build`, in the worktree .claude/worktrees/card-hunt-build. First check that PLAN-dashboard step 11's executor has finished (`git status`: no uncommitted work of its own here; else stop and ask the user); merge `origin/utility-build` in if it moved and run `tools/dash/same_decisions.py` on the merged host. Read the status block, "Decisions in force", C1, C4, C9, C10, G2d and stop rules 1-7. Code: `neuro/card/record.py` (`record_card`, `tape()`, `CardVideo`), `neuro/card/live.py` (the program, its commands, the Lie Detector's siren), `neuro/card/hunt.py`, `neuro/card/hands.py` (the hook, the keys it catches), `neuro/runtime/runner.py` (serve: `Tape`, `_lie_clip`, `_lie_taped`, one recording at a time) and `neuro/runtime/record.py` (`record_lie`), `neuro/dash/app.py` (`offered()`). Order: the encoder beside 30 looks a second on the stand-ins (over 5 % late: stop with the numbers); the list of every button in `neuro play` against serve on the host; tests first; the recording; the keys with their owner and the label `bot`; F5 / F6 in the hook; the Lie Detector clip; `offered()`; then the live rows. Before them: ask the user that nothing holds the card or the board and that the face expressions are off F5 / F6; give the second PC's needs as one list (Neuralz on Henesys Hunting Ground II's y -325 floor, 1366x768, the minimap open, chat minimized and no chat box open, stars and potions); say where the user's typing goes in each state. Stop rules 1-7. Report G2d's rows with numbers as "Step 2d, the report" at the end of the plan, commit the plan file alone and push; end with the handoff skill.

**Step 3 (Opus, medium).** You are the executor of PLAN-card-hunt.md step 3 on `card-hunt-build`. Nothing is built. Ask
the user for stars and potions for 10 minutes and that nothing holds the card; `python -m neuro play`; the
user starts the hunt by the Hunt button. Hand the run's folder to the `run-analyst` for G3's rows and the reported table (PLAN-utility's live
rows of steps 1 and 2, PLAN-damage D-4's table with `runs\v2\damage_d4\analyst\`'s method, the host's values beside each).
Write the action items that stand out, each with its evidence, into this file's step report. Stop rules 1-3, 7.
*Since this prompt was written (the manager, 2026-12-21):* ask the user for no Control in the ten minutes - a stop as "out of
stars" just after a Control is the false one of step 2c's report, not the program's end; pauses on a floor with no mobs are the
brain's (PLAN-utility step 3); L starts at the last hunt's value (step 2b): report it over the hunt beside its own jumps' median;
report `x_cast` beside 9.4 / 9.8 px (steps 2, 2b) and the host's 7.1. The keyboard is the second PC's as soon as `neuro play` starts.

## Step 1, the report (2026-12-20; executor, Opus high; `card-hunt-build` 59de2be): G1 MET, every row
Filed 2026-12-20: moved word for word to `docs/plans/card-hunt/step-1.md` (40 lines, sha256 d068371628f2).
G1 MET on every row: 2,000 interleavings, 0 overlaps (the owner check removed: 2,714); live (`runs\card_hunt\g1`):
0 refused, 30.0 looks a second, Print Screen x10 standing in 0.241-0.279 s, F7-F10 0 written, the hook's longest wait
15 ms, the adapter pulled x2 standing in 1.119 / 1.238 s; the user: "yes, it plays as neuro forward". Suite 1,417, tick 14.6 ms.

## Step 2, the report (2026-12-21; executor, Opus high; `card-hunt-build` 959d2aa): G2 MET but for one row, `x_cast` - MISSED (9.4 px against 4) and ACCEPTED by the user
Filed 2026-12-21: moved word for word to `docs/plans/card-hunt/step-2.md` (65 lines, sha256 a16a636da8f4).
G2 met but one row: 0 overlaps in 31,533 commands and 111 switches; a 334 s hunt, Control on / off 7 times; `abort` x3 all-up in
23-28 ms, standing after; the kill 155 px and the USB pull 114 px (the bound 194); the HDMI pull's key-up 23 ms; the host: no
decision changed; late ticks 0.07 %. **`x_cast` 9.4 px against 4: MISSED, accepted by the user.** Suite 1,448, tick 15.0 ms.

## Step 2b, the report (2026-12-21; executor, Opus high; `card-hunt-build` 8e45e59): G2b MET, but the 5-minute hunt was made in shorter pieces - the user: "step is complete as far as I'm concerned"
Filed 2026-12-21: moved word for word to `docs/plans/card-hunt/step-2b.md` (40 lines, sha256 58bbed84a378).
G2b met, the 5 minutes in three hunts (accepted): the brain's first step 0.57-0.60 s after F7 (step 2: 18 s), no jump before it;
L 65.0 -> 66.9 -> 72.8 -> 75.2 ms, each within 6.1 ms of its own jumps' median; 0 overlaps in 4,597 commands; late ticks 9 of 12,399;
the host: no decision changed. `x_cast` 9.8 px (step 2: 9.4). Suite 1,466, tick 15.1 ms. The user: "amazing results".

## Step 2c, the report (2026-12-21; executor, Opus high; `card-hunt-build` 84be29e): G2c MET but for one row, the 2-minute hunt - MISSED (88.7 s) and ACCEPTED by the user
Filed 2026-12-21: moved word for word to `docs/plans/card-hunt/step-2c.md` (54 lines, sha256 8d5058d32887).
G2c met but the 2-minute hunt: the longest 88.7 s, ended by a false "out of stars" after a Control - MISSED, accepted by the user
("Accept what we have"). PC View on / off in a hunt, the game closed and reopened, Win / Tab / Backspace, the USB pull + Start, Exit:
met; 0 overlaps in 4,009 commands, late ticks 5 of 5,590; the host: no decision changed. Suite 1,505, tick 15.0 ms.


## Step 2d, the report (2026-12-22; executor, Opus high; `card-hunt-build` 465325b): G2d MET but for one row, the 3-minute recording - MISSED (92.7 s) and ACCEPTED by the user
**Built** (465325b, pushed): `record.CardTape` - Record / F5 and Rec stop / F6 in every state (observing, waiting for the window,
in a hunt, in Control; read in `Panel._keys` after each state's own keys), one recording at a time, from the program's own reader
(a tap after the dashboard's) into the bank's `card\`: what `record --card` writes, `keys.jsonl` = every key the board was told,
from board.jsonl's tee (`BoardLog.tee`), with its `owner` (bot / user; an all-up, a dead-man or the end lets go of the keys held),
session.json + `hunts`, `controls`, `lie`, `owners`, and `bot` when a hunt ran in it; the program's lines in its log.txt. A Lie
Detector: its own clip into `lie\<date>_card_lie` when nothing records (`corpus.py` reads only `lie\*\lie.json`: left alone),
ended once the looks have not seen it for `lie_gone_s` (5 s) or at `lie_clip_max_s`; Record waits for a clip, Rec stop leaves it;
during the user's recording it goes into that one. Exit / a lost board's Start: `tape.close()` first in serve_card's `finally`.
F5 / F6 in `PROGRAM_VK` / `KINDS` (swallowed while the owner is `user`, as F7-F10). `offered()`: Record wherever the program
polls (+ "asking the map", "hunt ending"), Rec stop while a recording runs. `serve_card(rec_root, lie_root)`: None = no
recording (tests, tools); `main` gives the bank's.

| Row | Measured | |
|---|---|---|
| first: the encoder beside 30 looks (stand-ins: 10 s of `20261222_002159_card`, Henesys Hunting Ground II, real perception, looped; `tools/card_hunt/g2d_encoder.py`, `...\card-hunt-plan\step2d\encoder\rerun\`) | the Pacer's late ticks 1 of 3,599 with the encoder, 1 of 3,599 without (each time the first look); over 33.3 ms 0 / 0 / 1 / 0 looks (A, B, A, B); encoder 0 dropped, queue max 1; ffmpeg +0.65 core, on the P-cores (it inherits the mask) | met |
| tests (`tests/test_card_tape.py`, 13): rec_start / rec_stop in each phase; across hunts, Control, the window lost and found - frames 0.. without a gap; Exit while recording - complete files, back in < 2 s; keys with owner; `bot`; the Lie Detector observing / in a hunt / in Control / in a recording - its clip or the running one, ended when gone | all pass; the `bot` label removed -> 2 fail (restored). The Lie Detector is the look's word set by the test: the bank has no card footage of one | met |
| the host unchanged | `same_decisions.py` against the merge: NO DECISION CHANGED (`...\step2d\same`); the card, dash, record, hunt-utility, Motor-card, forward, leonardo tests: 425 passed | met |
| live: a 3-minute recording from the dashboard (observing, Hunt, Control on / off, Stop, Rec stop) | `20261222_101349_card`: **92.7 s** (two hunts, 12.6 s and 70.9 s, one Control of 12.8 s) | **MISSED: 92.7 s of 180; accepted by the user ("accepted")** |
| 0 frames dropped by the encoder | 0 of 5,562, queue max 1 (the card itself missed 7 frames in it: the program's 37 of 16,110 over 269 s, 1-3 per observing run) | met |
| late ticks <= 5 % while recording | 9 of 7,441 = 0.12 % (every run that touched it; those inside it 6 of 2,534) | met |
| 0 overlaps in board.jsonl | 0 overlaps, 0 stale, 0 without an all-up; 0 refused, 0 dead-man | met |
| every frame's read-back = its CRC | 5,562 of 5,562 and 401 of 401 | met |
| the bot's and the user's keys in keys.jsonl | bot: 54 downs (left, right, shift, space); user: 11 (Control) | met |
| F5 / F6 work and never reach the game | `20261222_101549_card` started by F5, ended by F6 (6.7 s; the owner `user`, the keyboard forwarded): 0 F5 / F6 commands on the board in the whole program | met |
| the user's word that every button works | the user, 2026-12-22: "everything worked great"; the log: Record, Rec stop (dashboard and F5 / F6), Hunt, Stop, Control on / off, Flag, Mode (-> platform), Mark (in auto mode: "marks are for platform mode"), PC View open / closed, Character (Notepad, twice), Exit (0.58 s) | met |

**The buttons against serve on the host:** all of them act; Mark was pressed only in auto mode (said so), not on a node in platform
mode. **Character: not as on the host** - the host re-reads the character file once a second between hunts (its edits said, a
start refused while it does not read); the card program reads it at its start and at each hunt's perceiver, so an edit between
hunts is said only at the next hunt. Proposed, not built: `profile.Watcher` polled from `Panel.look` between hunts, as serve's
`read_again`. **Found:** a look costs ~23 ms on this map (p99 28-29 ms; earlier maps ~10-15 ms): 4-5 ms of room under 33.3 ms;
the program's card missed 37 of 16,110 frames, its beat's farthest frame 68.8 ms off (a stall of the reader once, not looked into).
Outputs: `F:\dev\maple-corpus\work\card-hunt-plan\step2d\` (`encoder\`, `same\`, `suite\`, `live\rec1.json`, `rec2.json`);
`tools/card_hunt/g2d_live.py REC` reads the live rows.
