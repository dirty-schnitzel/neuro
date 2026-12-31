# Session prompt: the bot's rate as a variable, 30 by default (branch `bot-fps`)

Run as: Opus, medium - an executor: follow the steps and gates exactly, stop with numbers when one fails, no
workarounds. Work in a new worktree `.claude\worktrees\bot-fps` (branch `bot-fps` off `dev`; other sessions use the
main folder - do not switch its branch). Link `assets\scene` into the worktree (a junction to the main folder's):
without it the bench and the replays mean nothing. Python is `C:\Users\Yoav\dev\neuro\.venv\Scripts\python.exe`.

## State (2026-12-10, after the first executor session) - read this first
Branch `bot-fps` (288c730, pushed; the worktree and its `assets\scene` link exist). The whole report with every
number: `F:\dev\maple-corpus\work\fps30\REPORT-bot-fps.md`. The re-grade tool: `tools\perc\fps\regrade.py NAME`
(its own folders per run; `--diff OTHER`; ~25 minutes for all 15 kept replays at both rates); the label rows:
`grade_labels.py` with `FPS_GRADE=NAME`. The runs kept: `s0` (before), `s1a`-`s1d`.
- **Step 0: MET.** The main folder's untracked `tools\perc\fps\` is still there (the user deletes it).
- **Step 3: MET** (no game): `--bot-fps`, `runtime/pace.py`, the three loops, `tests/test_pace.py`.
- **Step 1: stopped; the user's answer ("yes" to the session's recommendation, as read - ask if in doubt): the
  anchored tag gate ALONE, without the speed window.** To do: from branch `bot-fps-step1` (28feee3) take the gate
  (`players.py` `_pair` / `_split`: `u = max(0, unseen + dt - tag_gate_s)`, config `tag_gate_s` = 1/60) and
  `tests/test_track_rate.py` without its speed test; the player's vx rule stays as it is (it reads 0 at 30: the
  label rows are better so - the report, step 1, point 4). Its numbers are run `s1d`: no re-grade is needed unless
  the code differs from it. The step's gate at 60 is NOT met by its letter (five captures' player-track counts
  move by one, three L5 rows by 1-3 cases): accepted by that answer. Whole pytest, the `bot speed` line, commit.
  The report's table of the kept rules stands.
- **Step 2: stopped; the user's answer ("yes", as read: look into it).** The camera, our tag and the meters are
  identical on the Perion clouds capture's 8,550 shared frames; the fit holds one sighting more at 60 on frames
  5684-5694 (6 frames), 9304, 9306, 10488 and one more at 30 on 9302, 7622, 16102, 16394 (kept replays
  `fps30\20261123_163821_2#0\r60`, `r30`; `compare\perc_20261123_163821_2_0.json`). To do: find the cause on those
  frames (the clouds' state? the fit's look fed by `world.py`'s tracks?) and report it with pictures of the cases;
  `perception/clouds.py` is changed only on the user's word.
- **Step 4 (live): run by the user 2026-12-10 21:54, STOPPED; causes found** (the report, "Step 4"; the analysis
  `fps30\step4\`): late ticks 37 of 1,907 = 1.94 % and the 142.6 ms gap follow the cloud finder (`clouds.py`, 15-58 ms
  in one tick, once a second; ticks without it: max 30.7-33.5 ms); the recording's 57.4 a second = the Pacer reads
  only dxcam's newest frame (60 frames passed over in 22 s); its uneven gaps = frames.jsonl's `t` is when the loop
  took the frame. Between hunts serve's CPU Lie Detector look (60 ms every 0.3 s) costs 2 frames each. **Closed
  as it is on the user's word** (2026-12-10: "no cloud finder fix for now, no work on dxcam, add a note about it and
  lets move on"): nothing of it is built, no re-run; the note is in HANDOFF.md, Open items. Left: steps 1 and 2 as
  above, then "Done" (ask the user to merge).
- The main folder's untracked `tools\perc\fps\` is still there (checked 2026-12-10 evening: byte-identical to commit
  0073b16): it blocks the merge until the user deletes it.

## The decision (the user, 2026-12-10)
- **The live bot looks 30 times a second.** Today it takes the newest frame as fast as it can: dxcam delivers 60
  (`capture.py:193`), a tick costs ~18 ms, so it runs at ~55 with uneven steps.
- **The rate is a variable:** a config value (default 30) and `--bot-fps N` on `run` and `serve`. Only divisors of
  60 are accepted (60, 30, 20, 15, 12, 10): the game draws 60 frames a second, so every Nth frame is evenly spaced
  and any other rate would alternate short and long gaps. Only 30 is gated; the others are experiments.
- **Recordings stay at 60** (`record`, and `serve`'s F5 / F6 recording).
- **No rule counts frames:** a window, a speed or a timeout is in seconds.
- **The event cases lost at 30 are accepted** (the label set L4: 69 -> 66 of 78): do not try to recover them.

## What it rests on
The measurement of 2026-12-10: the same code fed every frame and every second frame of 14 captures.
`F:\dev\maple-corpus\work\fps30\REPORT.md` is the whole report - read it first; its Part 3 is the list of
frame-counted rules, each with file and line. The data beside it: `<capture>\r60|r30\` (kept replays of today's
build at both rates), `grade\r60|r30\` (the graders' outputs), `compare\`. The scripts: `tools\perc\fps\` - they are
untracked in the main folder (step 0). In short: per-frame perception is bit-identical at 30 (the scene camera, the
fit, the meters); the same 60 run made twice is bit-identical too, so the noise floor is 0 and only the sample size
limits a row; the trackers move a little.

The rows before this work (13 sound captures pooled; "60 on 30" = the 60 run's rows at the 30 run's frames):

| Row | 60 on 30 | 30 |
|---|---|---|
| mobs found | 98.69 % | 98.65 % |
| id kept across a cover | 94.32 % | 93.39 % |
| one id for life | 93.44 % | 92.12 % |
| extra ids | 943 | 1,020 |
| next to its set | 99.44 % | 99.19 % |
| player tracks; back under a new id | 588; 8.5 % | 503; 7.0 % |
| drops; pairs within 3 px | 743; 9 | 743; 10 |

## Steps
**0. The tools.** Make the worktree. Copy `tools\perc\fps\` from the main folder into it, commit it on `bot-fps`,
then delete the main folder's untracked copy (it would block the merge; it is this work's own). Re-run `part2.py`
and `grade_cross.py` on the kept replays as they are, before any change.
*Gate:* the rows above and the report's 60 rows come out exactly (the floor is 0). Not exact -> stop.

**1. The new tracker's rules in seconds** (`neuro/track/` only; from the kept replays, no GPU). Read each item of
the report's Part 3 in the code before changing it - the list came from a code read, not from a test.
- Fix, each with a unit test that fails before and passes after, fed at 60 and at 30:
  - the player tag gate (`players.py`, around 526 and `_split`): a flat 16 px a frame -> a distance for the time
    since the track's last sighting (a tag falling at `tag_vy` stays on its track at 30);
  - the player speed (`players.py`, around 748): 5 sightings back inside 0.03-0.15 s reads vx = 0 at 30 -> a
    window in seconds (a walking player's vx is the same at both rates).
- For every other `neuro/track/` item of Part 3 (the sighting counts in `players.py`, `fade_k` / `fade_rise` /
  `fade_eps` in `mobs.py`, `stand_step` in `graph.py`, the two in `measure.py`): decide by what the number means.
  A length of time becomes seconds; a number of independent looks stays a count. Change one at a time and
  re-grade, so each row's movement has a named cause. The report gets a table: the rule, what it meant, kept or
  changed, the rows before and after.
- Leave alone: `perception/world.py` (PLAN-utility deletes it), the exact-start rule of `track/events.py` (the
  user's word above), `perceiver.py`'s read-twice counts, `drops.py` `bob_min_n`, the `hop_*` values, `scene.py`'s
  camera guess (measured: no effect).

*Gate:* at 60 (all frames) every row of steps 3, 4a, 4b, 5 and 5b is what it was in step 0, or differs by at most
one case with the case named; at 30 no row of the table above is worse than its "30" column, and the two fixed
rules' tests pass. A 60 row worse by more than one case, or a 30 row worse -> stop with the numbers.

**2. Moving scenery at 30** (GPU, one job, not while a speed number is being taken). `dump_rate.py` on
`20261123_163821_2#0` (Perion Street Corner, clouds) at step 1 and step 2, then `compare_perc.py`.
*Gate:* the camera, the fit's sightings and the meters identical on the shared frames, as on the other 14. If not:
stop and report the frames - `perception/clouds.py` (Part 3, "Conditional") is not changed in this session.

**3. The rate.**
- One config value (`bot_fps`, default 30) and `--bot-fps N` on `run` and `serve`; a value that does not divide 60
  is refused at start with the allowed values named.
- One pacing helper that every perceiving loop uses: the hunt loop (`runtime/hunt_v2.py:61`) and `serve`'s observe
  loop (`runtime/runner.py`, the grab around line 375 - check). The intended way, to be proven by the test below:
  dxcam keeps delivering 60, the loop takes frames one at a time, hands EVERY frame to the recording's tap and
  perceives every Nth. On the mss fallback there is no frame clock: pace by time.
- The recording: today a hunt's tap gets only the frames the hunt perceived (`hunt_v2.py:67`). After this it gets
  every frame, whatever the bot's rate. `record` and the recording between hunts are not touched. What rate a
  hunt's own saved frames (`--frames-png`, `--video`) are at after the change: state it in the report, do not
  redesign it.
- The log: the start-up line names the rate; the speed line at a hunt's end gives the rate asked and the rate
  reached, the gap between perceived frames (p50 / p90 / max, ms) and the late ticks (a tick whose work ran past
  its slot, so a frame it should have perceived was passed over).
- Brain v2 runs as it is at whatever rate: do not retune it (PLAN-utility replaces it).

*Gate (no game):* a test with a fake screen that yields numbered frames on a 60-a-second clock and a perceiver
that takes 18 ms: at 30 the loop perceives frames 0, 2, 4, ... with 0 late ticks and the tap receives every frame;
at 60 with the same 18 ms it reports the late ticks instead of hiding them; at 20 it perceives 0, 3, 6, ...; 45 is
refused. `pytest` whole (config, the hunt loop and the tracker changed) green; the `bot speed` line reported and
not slower than before the change (`bench.py`, no re-baseline: a tick's cost does not depend on the rate).

**4. Live, the user's** (ask; the game in front, an elevated console). An observe run - nothing is pressed, the
user plays: `python -m neuro serve runs\fps --observe --bot-fps 30`, two minutes, with a recording (F5) on for one
of them.
*Gate:* the rate reached 30.0, late ticks under 1 %, the gap p50 33.3 ms and max <= 50 ms; the recording at 60 a
second with 0 dropped. Then, on the user's word, the same at 60 and 20 for the comparison - reported, no gate.

## Done
Steps 0-3's gates met and committed on `bot-fps` (pushed), step 4's numbers in the report, the user asked to merge.
Then, docs on `dev`: `.claude/rules/perception.md`'s rate line loses its "until it is built" clause; HANDOFF.md
through the `handoff` skill. PLAN-motor and PLAN-utility are NOT edited here: their amendment session bases both on
30 (every window in seconds, the rate one config value, and a check in the motor's likeness score that the bot's
key times show no 33 ms rhythm).

## Stop rules
1. A gate fails -> stop with the numbers and the cases; no threshold is moved to pass.
2. A kept replay in `work\fps30\` is never overwritten: a new one goes into its own folder.
3. `assets\scene` changed since 2026-12-10 12:47 (`logs\assets.log` holds the fingerprint) -> the kept replays
   are of another build: stop and ask.
