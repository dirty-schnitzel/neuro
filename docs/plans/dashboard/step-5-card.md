# PLAN-dashboard: Step 5, the card half

Moved word for word from `PLAN-dashboard.md` (lines 1004-1075 of it) on 2026-12-28. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: fbb93bfed88e0e8ebb243a48f40909078275963cd53b125bc2d5e02aced700ea

<!-- moved text below, word for word -->
### Step 5, the card half (2026-12-24..28): DONE on `dashboard-build` (6c269e7, 8a1a86f, d766ddd; pushed); G5.2, G5.4, G5.5, G5.6 MET; G5.3 missed live (0.197 ms p99), accepted as measured by the user ("accept G5.3 as measured", 2026-12-28)
Base: `movement-build` b69b2ba merged in (e316fec, no conflict). Outputs: `F:\dev\maple-corpus\work\dashboard-plan\step5c\`
(`base\`, `new\`, `same.txt` G5.6; `g52.json`; `delay_1\`, `delay_2\` + their `.txt` G5.5's two runs; `suite\`). Tool, its docstring
the commands: `tools\dash\gate_boxes.py` (`g52`, `delay`, `read`).
- **What was built.** The bot's side: `neuro/dash/draw.py`, `timings.draw` of every look = the mobs' boxes (the client's own
  `lt` / `rb` of the pose each was last seen in, as the approved mock-up's; seen / remembered / dying), us and the side we
  believe we face, the target (Combat's last choice's mob, until the next choice), the throw area (the star's band from
  `x_cast` at our floor's height, to the side faced), the place it is heading for (the end of the way under way; in an
  approach the place picked), the floor under us; whole px of the game's picture. `link.py` puts the same list into the
  snapshot (+ `arrival`, and `t0` = the run's t = 0 on perf_counter). Hook lines: `hunt_utility.py` 1, `hunt.py` 2 (Control's
  looks; `t0`), `live.py` 2, each with its import. A failure of it is said once and ends nothing. The dashboard's side:
  `boxes.py` (the list and the layers that are on -> shapes -> triangles), `overlay.py` (the GPU pass, inside `view.Flip`'s
  `show` before its Present: one optional argument there), `hole.py` (the picture's thread draws the last boxes on the
  newest picture and waits for nothing; none on a picture where the window is not seen, none from a snapshot older than
  0.2 s). The look is mockup14's: white mobs with their number, yellow target, cyan us, blue throw area, green floor; new:
  the heading in the theme's orange, off the picture a mark at the edge on its side; a remembered mob dashed, a dying one grey.
- **The switches (the user, 2026-12-25; the words: "Step 5, the card half" in "The steps"):** the Overlay button between Rec
  stop and Mark, `gauge.exp_fill_right`'s #6f9a00; its list opens upwards beside the title's map picture, over no button; a
  press anywhere else closes it; every layer off at the board's opening, the button lit while one is on. What is switched on
  stays on from hunt to hunt until the dashboard closes. Two places for a row of switches were shown first
  (`step5c\place\`); both dropped.
- **The replayer:** `replay.py RUN --card STAY` plays a card hunt with its recorded picture in the card form (the two clocks
  matched by the keys both hold; a look's snapshot when it came live). `add_draw.py` gives a hunt recorded before this step
  its list, from its record.
- **G5.2 MET** on `movement-build`'s `20261224_172032_card_hunt_2` (its list by `add_draw.py`: the run is older than the step)
  with its recording `20261224_172030_card`, 17-59 s, the climb and the drop between nodes 16 and 58 in it: 200 of 200 looks,
  every shape equal to the record both ways; the same looks through the GPU pass, read back: 7,053 points, 0 wrong (a list 3
  px off: 20 of 20 looks caught). To be repeated on the live run, whose list is the bot's own.
- **G5.3, offline:** the list 0.017 / 0.059 / 0.682 ms (p50 / p99 / max, 3,613 looks; <= 0.10 at p99), the record +3.2 %, a
  snapshot at most 5.1 KB of 16. The live number: with G5.4's run.
- **The trail (G5.4's number, on the replay):** a look's frame -> its boxes on the screen 48.8 / 74.8 / 87.8 ms (p50 / p99 /
  max, 1,236 looks; the test hook's extra work in it), without the hook 45.7 / 60.4 ms: the look's own ~27 ms, the
  dashboard's 16 ms poll, the wait for the next picture. A walking character's boxes are ~7 px behind.
- **G5.5 MET (2026-12-25 01:08, `delay_2`; no other session computing, the drawing code as in the first run):** 5 x 36 s an
  arm, in turn, 10,650 frames an arm; every layer off -> on: p50 3.96 -> 2.55 ms (<= +0.5), p99 9.00 -> 9.00 (<= +1), passed over
  1 -> 1. Up to Present's return 1.19 / 4.59 -> 1.21 / 4.57 ms p50 / p99; the dashboard 13.4 -> 14.2 % of one core. The boxes do
  not make the picture faster: the off arm's p50 ran from 2.8 to 5.1 ms between its rounds (Windows' putting the screen
  together), the on arm's from 2.46 to 2.63.
- **G5.5, first run (00:06, `delay_1`), MISSED on two rows, its condition not given:** the same command,
  10,650 frames an arm; every layer off -> on: p50 3.42 -> 4.14 ms (+0.72; <= +0.5), p99 15.43 -> 15.94 (+0.50; <= +1), passed
  over 22 -> 40 (no more). Another session's jobs ran beside it (a whole pytest, 3 simulator processes), so the GPU was not
  alone; the off arm's own p50 ran from 2.5 to 4.7 ms between its rounds, the desktop was updated 88-150 times a second (step
  6a: 63-74). Measured apart, up to Present's return (a hidden window, 680 frames an arm): off 1.32 / 8.58, on 1.34 / 7.58 ms
  p50 / p99; the pass itself 0.038 ms. The process' thread switch interval (5 against 0.5 ms) made no difference: left as it is.
- **G5.6 MET:** `same_decisions.py` against b69b2ba: NO DECISION CHANGED (the open loop's five files, the arena's nine runs).
  The whole suite in four parts side by side: green but for `test_window.py`'s moved and resized window (15 of 16 ticks late
  under that load); alone 3 of 3 green, and b69b2ba fails the first of them too (1 of 3, side by side). `bot speed` 17.9 ms a
  tick under that load: not comparable, no perception or brain code changed.
- **The live run (2026-12-28 19:16, Beeperz on Line 1 Area 1, `neuro play`; the hunt `runs\card_hunt\20261228_191646_card_hunt_1`,
  its recording `maps\Line 1 Area 1 (10003061)\2026-12-28_1916_ui-recording_bot_1m05s_s00`; the dashboard's `live_measure.json`,
  638 s):** the user: "overall pretty good tracking is accurate and fast". **G5.4 MET:** a look's frame -> its boxes on the screen
  34.8 / 52.4 / 145 ms (p50 / p99 / max, 12,338 looks); the dashboard 9.2 % of one core. **G5.2 MET on the live list** (replayed
  with its recording, 3-58 s): 200 of 200 looks equal, 0 of 4,378 points wrong. **G5.3 MISSED live, accepted as measured (the user, 2026-12-28):** `parts.draw` 0.045 / 0.197 /
  0.577 ms (<= 0.10 at p99; offline on the Neuralz hunt 0.014 / 0.042); 58 of 1,891 looks over 0.1 ms, with no more mobs than the
  others (3.8 against 3.7); the same look's `publish` 0.066 / 0.145 (G6b.5's live: 0.061 at p99) - the tail of a process with the
  card reader's and the Motor's threads, by wall clock. The record +3.3 %.
- **The user's two fixes after the live run (2026-12-28; built by an agent, d766ddd):** "the throw area is always pinned to floor,
  it should jump with me dynamically"; "the throw area should appear shortly when shooting stars, even when not in hunt mode ...
  a few hundred milliseconds <0.5 sec I guess, maybe refine it later". Now: the band from our feet on the look (not `x_cast` and
  the floor), drawn only for `Events.throw_show_s` (0.4 s) after a throw - an attack key-down, with a brain also a held re-cast
  (`Situation.casts`) - in every mode, the hunt's always-on band gone (the executor's reading of "even"). Live before it: 443 of
  469 air looks with the band at the floor. Tests: the jump, the time, the held re-cast, no brain; each shown to fail on the old
  code. On the Neuralz replay: 306 looks with a throw, 259 in the air, all at our feet; `parts.draw` p99 0.042 ms. Not seen live
  yet; then the user, 2026-12-28: "the overlay is spot on, step complete". `gate_boxes.py read` checked a box's bottom at the feet: Line 1's mobs' boxes end 10-17 px above them (the client's `rb`);
  fixed, 0 mob boxes wrong on both runs.
- **Left (before the live run, kept):** the live run: `neuro play --measure F:\dev\maple-corpus\work\dashboard-plan\step5c\live_measure.json`, Neuralz, ~5 minutes with a recording (Record), the Overlay's layers on; the user's eye (G5.4);
  then `gate_boxes.py read RUN --measure FILE` (G5.3, G5.4's trail, the list against the record's other fields) and `g52 RUN
  --card STAY`.
- **Found, not fixed:** `paths_common.py`'s background recording (`20261219_002302_card`) had been filed away: gate_6a's
  `delay` and `picture` could not start; now `20261219_002407_card`. On the picture of the replayer without `--card`, and in
  local mode, no boxes are drawn (Qt paints that picture).

