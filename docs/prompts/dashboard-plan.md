# Prompt: the dashboard plan session (PLAN-dashboard.md)

Run as: **Fable, high** - a planner session by CLAUDE.md's rules: measure and prototype first, then write
`PLAN-dashboard.md` with a gate per step, stop rules and the executors' session prompts. PROPOSED until the user's
OK; nothing is built in `neuro/`. Worktree `.claude/worktrees/dashboard-plan` (branch `dashboard-plan`, off `dev`;
it has no `.venv`: run the main folder's `.venv\Scripts\python.exe`). Measurements of 3 calls or more go to a
subagent (CLAUDE.md, "Working with the user").

## The goal (the user, 2026-12-14)
A UI on the bot PC that uses the screen pixels the 1366x768 game picture leaves free: the game picture in the
top-right corner, the bot's controls and views in the L-shaped rest. "In the overlay I would add various clickable
bot controls like the F keys, an abort button and visualizations ... and more."

## Requirements (the user's)
1. **Two picture sources.** Main mode: the game runs on the second PC and its picture comes from the HDMI capture
   card, read by the bot directly (never through dxcam). Optional mode, "not the main run mode": the game runs on
   this PC and its real window is **snapped** so its client area sits exactly in the monitor's top-right corner,
   title bar off screen above it, and **snapped back on exit**. Losing focus to a click is a non-issue in that mode.
2. **First version's widgets** (the user: "let's start with"): **buttons for every function of the bot and exit**;
   **the running log**; **the utility AI's scoreboard at both levels** - the goals (Potion / Combat / Rest / Buff...,
   their scores and urgency) and Combat's inner scores (every shot option's terms and score, the chosen one, its
   target). **And a title widget** (the user, 2026-12-14): "NEUROMAPLE" in a cool font, with Henesys Hunting
   Ground's map as 8-bit art underneath - a static picture, not the live map of point 6. The `draw-map` skill already
   draws a map's platform graph as 8-bit art with the platforms in their real places ("8bit", "as on the map"); the
   font must be one we may ship (an open licence, e.g. SIL OFL).
2b. **The look** (the user, 2026-12-14): it should "look like a cool addition to the existing UI" - the game's own.
   **White as the base: the same white as the game's hotkey (quickslot) buttons.** **Colourful buttons drawn from the
   game's menu bar colours:** its black and grey, the MP blue, the HP red, the EXP yellow, and so on. The colours are
   taken from the game's own pixels - a native frame of the bank (the status bar and the quickslots;
   `perception/hud.py` and `perception/slots.py` know where they are) or the client export's UI pictures
   (`C:\Users\Yoav\dev\cw-data\export\`) - never guessed; the palette goes into the plan with each colour's source.
   Show the user a mock-up of the first version's screen (a PNG at 1920x1080 with the game picture in place) before
   the plan is PROPOSED.
3. **Customizable layout:** a menu of every available widget, drag and drop anywhere in the L area (or a similar
   solution that gets the job done).
4. **Several screen sizes, nice to have:** FHD, 4K, 3440x1440. The machine today: DISPLAY1 3440x1440 primary,
   DISPLAY2 1920x1080 to its left (taskbar 48 px); both 100 % scale.
5. **Last step of the plan, to run only after PLAN-utility step 3** (Combat's where, which gives the map a score):
   **a heat map of the navigation graph**, nodes and edges coloured by score.
6. **Not in this plan:** the map / live viewer ("later we will do the map on its own"); PLAN-livemap.md is not merged
   in.

## Decided (the user, 2026-12-14)
- **Qt (PySide6)**, a native window - a new dependency in `requirements.txt`.
- A separate process from the bot: the bot publishes a state snapshot and frames; the dashboard must not move the
  `bot speed` line (A/B on `tools/perf/bench.py` with the publisher in place).
- Focus does not matter (requirement 1).
- **The bot's drawings over the picture** (mob boxes, target, throw area, our floor): the user likes them but they
  are not in the first version. The rule for when they come: **never drawn over the real game window** - in local
  mode dxcam grabs the composited screen, so anything over the game corrupts perception. They go only on the
  dashboard's own copy of the picture (the card panel, or a scaled "bot's view" widget in the L in local mode).

## Measured before this session (2026-12-14; scripts `tools\dash\`, outputs `F:\dev\maple-corpus\work\dashboard-plan\`)
- **The MS2109 card** (`card\`, scripts `tools\dash\card\`): 1920x1080 MJPEG at 58.1-58.3 a second on every path
  (not 60; cause unknown), gaps p50 17.2 ms, max 28.5 ms in 2 min. Best display path: ffmpeg crops the client
  (`crop=1366:768:245:155`) and pipes raw BGR, Python `readinto`: 58.27 a second, ~54 % of one core, no decode in
  Python. The game client sits at (245, 155) in the card frame, 1:1, stable. Traps: cv2 DSHOW falls back to YUY2 at
  10 a second unless opened as `VideoCapture(0, CAP_DSHOW, [FOURCC MJPG, W, H, FPS])` with no later `set()`; a slow
  reader makes ffmpeg buffer (seconds-stale picture) - use `-fps_mode passthrough`, a small `-rtbufsize`. MSMF did not
  open. The MS2109 is a display source only: PLAN-card-perception rules it out for perception. A USB card opens in one
  program at a time: in card mode the bot owns it and shares frames.
- **The snap** (`ui\`, `ui_snap.py`, on a stand-in Win32 window): Windows 11 keeps the exact position on both
  monitors (0 / 2 / 10 s, after a focus change), restore exact. Frame: 8 px left / right / bottom, 31 px title;
  `SetWindowPos(x = Cx - (client.left - window.left), y = Cy - (client.top - window.top))`, offsets measured at run
  time. **Win11's rounded corners change 37 px in the client's bottom corners** - perception compares exact pixels,
  so `DWMWA_WINDOW_CORNER_PREFERENCE = DONOTROUND` is needed. Not topmost, another window's drop shadow fell across it.
- **The snap on the real game window** (`snap-game\`, `tools\dash\snap_game.py`, `snap_game_corners.py`; one run,
  the user's request): the game's frame is the stand-in's (client 8 / 31 / 8 / 8 px inside the window rect);
  `DwmSetWindowAttribute(hwnd, 33, 1)` then `SetWindowPos(x = monRight - 1366 - 8, y = monTop - 31, 1382x807,
  SWP_NOACTIVATE)` put the client exactly at (-1366, 261); held at 0 / 2 / 10 / 30 s, non-topmost and topmost, and
  with the game in front; the game reset neither position nor corners in 60 s. Squaring from our process works on
  the pixels: 18 px per bottom corner (world picture, not HUD) differ rounded vs square. `capture.Screen` on it:
  dxcam on DISPLAY2's output, "1366x768 native (no resize)". Restore exact (rect, style, topmost, corners). Needs High
  integrity. **Not checked:** across a map change, the Lie Detector window, minimize / restore, a device reset, a
  drop shadow on the non-topmost window - a `serve` hunt with the window snapped settles them.
- **Frames between processes** (`ui_shm.py`): shared memory, 1366x768 copy p50 0.18 ms; without a sequence counter
  ~10 % of frames torn, with a seqlock 0.
- **Drawing** (`ui_qt.py`, `ui_web.py`): PySide6 at 30 a second: 1.6 % of one core (p50), paint 0.48 ms; Edge 15-28 %
  plus a 1.2x enlargement unless forced. Qt process ~435 MB RSS (with a 360 MB test frame cache).
- **What the bot can publish** (`data\`, `tick_stats.py`, `graph_stats.py`, `dump_cost.py`): the tick record is
  ~6.6 KB a tick at 30 a second; a compact snapshot of what the dashboard needs ~1 KB. `timings.u` holds every goal's
  G / V / urge / best option on every tick, and Combat's full option list (`choices`: gain / secs / V / habit / u / p,
  chosen, target) only on decision ticks (72 %); writer `neuro\runtime\hunt_utility.py` `timings`, `Recorder.tick`.
  `Tiers.step` (`neuro\brain\utility\tiers.py`) scores every goal's options every tick but keeps only the best's name.
  The turn mark (`Combat.turned`) is not logged. Log: ~7-10 lines a minute (`rec.say`).
- **Controls** (in `utility-build`): serve's hotkeys are polled by `Hotkeys` (`neuro\runtime\runner.py`), checked
  between hunts and once a tick via `until()`; `key_down` can be replaced, so a button can be a shared flag OR-ed in.
  The bot's keys (`config.Keys`): F7 hunt, F8 stop, F5 / F6 record start / stop, F9 mark platform, F10 mode, F12 note;
  Ctrl+C quits serve. **F7 refuses unless the game window on this PC is focused** - wrong in card mode. **Abort:**
  inside the bot `motor.release_all()` + `Keyboard.release_all()`; if the loop hangs, killing the bot process ends the
  Arduino's heartbeat and the board releases every key ~1 s later; on the SendInput path a kill leaves keys down.
  The dashboard cannot open the board's COM port while the bot holds it.

## Left to the session
- The layout system for requirement 3 (Qt docks, a snapping grid, presets per screen size) - prototype it.
- The snapshot's contents and its channel (shared memory + seqlock for frames; the snapshot and the log by the same
  or a socket), the command channel back (buttons), and who owns the card in card mode.
- What the scoreboard shows on the 28 % of ticks without a decision, and whether the full option list and the turn
  mark go into the record (their cost on the tick).
- The abort: what it does in each mode and when the bot does not answer.
- The snap's open cases (above, "Not checked"), snapped back on exit and on a crash (who restores the window if the
  dashboard dies).
- The order of steps; the heat map last, gated on PLAN-utility step 3.

## Answered by the user (2026-12-14)
- **The first target: full screen on the FHD monitor** (DISPLAY2, 1920x1080). Other sizes stay requirement 4's
  nice to have.
- **Claude runs on another monitor** and is not one of the widgets.
- **Local mode snaps to the FHD monitor's top-right corner** (client at (-1366, 261) on today's layout).

## Ask the user, don't fill in
- The title widget: which Henesys Hunting Ground (I, II or III), and the font - show two or three candidates drawn
  with the real title.
- Any widget beyond the first version's three that they already want later.
- The second PC had the game's chat open on 2026-12-14 (the standing rule: minimized) - say it when card footage is
  taken.
