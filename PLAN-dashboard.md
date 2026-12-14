# PLAN-dashboard - DRAFT 2026-12-15 (not PROPOSED yet: the user's answers to "Open questions" first)

A UI on the bot PC in the screen pixels the 1366x768 game picture leaves free: the game picture in the monitor's
top-right corner, the bot's controls and views in the L-shaped rest (the user, 2026-12-14; the goal, the
requirements and what was decided: `docs/prompts/dashboard-plan.md`). **Nothing is built in `neuro/` until the
user's OK.** This file: what was measured, the design those numbers led to, the steps with a gate each, the stop
rules, the executors' session prompts.

Words used here. **The L**: the monitor less the game's 1366x768 rectangle - on the FHD monitor a column 554 px
wide left of the game and a strip under it. **The hole**: the game's rectangle. **Local mode**: the game runs on
this PC and its real window sits in the hole. **Card mode**: the game runs on the second PC and its picture comes
from the HDMI capture card; the hole is then a widget of the dashboard. **A tile**: one widget on the board, with
its title strip. **A block**: one named shared-memory area between the bot and the dashboard. **Tier 1 / tier 2**:
the utility brain's two levels - which goal (Potion, Combat ...), and which action of that goal (Combat's shots).

## Decided by the user (2026-12-14 / 15)
- Qt (PySide6), a native window, a separate process from the bot; the dashboard must not move the `bot speed` line.
- Two picture sources: card mode is the main one; local mode is optional, the real window **snapped** into the
  FHD monitor's top-right corner (client at (-1366, 261) on today's layout) and **snapped back on exit**.
- The first version: buttons for every function of the bot and exit, the running log, the utility AI's scoreboard
  at both tiers, a title widget ("NEUROMAPLE" in an open-licence font over Henesys Hunting Ground as 8-bit art).
- The look: an addition to the game's own UI - the quickslot keys' white as the base, buttons in the status bar's
  colours, every colour taken from the game's pixels.
- A customizable layout: a menu of every widget, drag and drop anywhere in the L. Other screen sizes: nice to have.
- **The bot's boxes (mobs, target, throw area, our floor) are wanted, over the game in BOTH modes** (2026-12-15).
  Local mode: a topmost, click-through, non-activating overlay window marked `WDA_EXCLUDEFROMCAPTURE` over the real
  game window. Card mode: drawn on the dashboard's own copy of the picture. Whether they are in the first version
  or the step right after it: open question 3.
- The heat map of the navigation graph is the last step, only after PLAN-utility step 3. The live map is not in
  this plan (PLAN-livemap.md stays its own).
- Claude runs on another monitor and is not a widget. Focus lost to a click is a non-issue in local mode.

## Measured (2026-12-14 / 15)
Scripts: `tools\dash\` (each docstring gives its command). Outputs: `F:\dev\maple-corpus\work\dashboard-plan\`
(`card\`, `ui\`, `snap-game\`, `data\`, `pub\`, `look\`, `title\`, `layout\`, `mock\`); the window measurements'
outputs `F:\dev\maple-corpus\work\side\2026-12-14_dashboard-window\out\` (scripts copied to `tools\dash\window\`);
the overlay's, by the user's side session, `F:\dev\maple-corpus\work\side\2026-12-14_overlay\` (`out\`).
PySide6 6.12.1 lives in a throwaway venv, `F:\dev\maple-corpus\work\dashboard-plan\uivenv` (the repo's has none).
The first batch (the card, the snap, shared memory, Qt against a browser, the tick record's size, the controls) is
in `docs/prompts/dashboard-plan.md`, "Measured before this session"; what this session added:

**M1. The channel between the two processes** (`tools\dash\pub\`: `publisher.py`, `reader.py`, `lifecycle.py`,
`measure.py`; 30 s runs at 30 ticks a second, n = 870 each, snapshots built from `utility_step2b1b_2`'s records).
Named shared memory carries everything; the bot never waits on the dashboard.
- The bot's cost a tick, microseconds, min / p50 / p99 / max: no dashboard watching **62 / 75 / 138 / 273** (of it
  `json.dumps` of the snapshot 56 at p50); a dashboard reading at 30 or 60 a second, the 1366x768 frame copied
  **61 / 305 / 521 / 1,068** (the frame alone 224 at p50). No tick late in any run. A reader hung mid-read, or
  suspended: the bot's cost unchanged, and it stops copying frames ~1 s after the dashboard's heartbeat goes stale.
- The reader's side, 6 runs: 0 torn or repeated frames and snapshots (checked by content), 0 lost or repeated log
  lines up to a reader 1,000 lines behind a 1,024-slot ring (1,500 behind: every lost line counted). Publish to
  read: the poll period + ~0.3 ms (at 60 a second p50 1.3-8 ms). Two 30-a-second loops lock in phase (a constant
  ~27 ms late): the dashboard polls at 60. A button written to the bot's ack seen: 12.6-34.3 ms.
- Windows: a dashboard started first attaches 0.38 s after the bot appears; a killed bot's blocks stay readable
  while a reader holds them, so **a restarted bot must open the old blocks, not create them**
  (`SharedMemory(create=True)` raises); a click made 3 s before the bot's start is skipped (a 2 s rule at the bot's
  first sight of the commands). A non-elevated process can read and WRITE an elevated bot's blocks.
- JSON against pickle against a packed layout for the snapshot: 13 / 7 / 12 microseconds, 1,035 / 1,023 / 880
  bytes - no format is worth it (the brain's log has no fixed layout).
- Where the bot does not poll (so a button gets no answer): a hunt's start 4.5-7 s (the map's recognition, its
  first load 2.6 s, the hunt's setup 3.6 s), F9's mark 1-3.5 s, a Lie Detector clip (until its window has been gone
  5 s; up to 300 s), a hunt's end (0.1 s as a rule; the recorder's and the video's joins wait up to 30 / 120 s), the
  siren's beeps 1.5 s. Inside a hunt the gap is one tick (the reference run's longest 128 ms).
- `tools\perf\bench.py` times brain v2's tick on Ant Tunnel frames: neither the utility brain nor the recorder is in
  it, and its repeats agree within ~5 % - a publisher of 0.5-2 % of a tick cannot be gated on it (gate G1.3).

**M2. What the scoreboard can show** (`tools\dash\data\`: `no_decision.py`, `full_rows_cost.py`, `mock_pack.py`;
the three live runs `utility_step2b1`, `2b1b`, `2b1b_2`, ~17,880 ticks each; the cost on the open-loop replay of
JenkinsJob2's capture, 9,980 ticks, code of 5932bcc).
- "A decision on 72 % of the ticks" (2b1b_2) is true and misleading: 12,617 of the 12,879 Combat choices are the
  single option "wait". A shot or an approach was chosen on **262 ticks, 1.46 %** (2b1: 2.09 %, 2b1b: 0.59 %).
- The 5,011 ticks with no Combat choice: a gesture running, in the air 2,041 and in a swing 1,528; an approach
  under way 1,266; the 0.2-0.3 s block after a decision 148; us not seen 24; other 4. Runs of such ticks: n 204,
  p50 833 ms, p90 1,134 ms, max 3,526 ms (the long ones are approaches). The brain logs no reason: these were
  inferred from `terms.free_at`, `terms.approach`, `terms.walk`.
- Every goal's option rows built on EVERY tick, beside the step: with name, gain, secs, V, habit, target and the
  turn mark **+8.9 microseconds p50 / 27 p99 / 95 max, 421 bytes p50**; with u and p too 14 / 39 / 129, 511 bytes;
  with Combat's per-shot data too (side, turn, the gain before the touch penalty, the touch count, the habit's two
  parts and its cell) **17 / 50 / 307, 767 bytes p50, 2,178 max**. The step itself: p50 0.32 ms, p99 0.53. So the
  widest variant is 0.15 % of the 33.3 ms period at p99, and the tick record grows ~12 %.
- gain, secs, V and habit exist on every tick; u is the same formula on any tick; p is a softmax over that tick's
  options - outside a decision tick u and p mean "if it chose now".
- On tick 12545 three different options are "the best": by V (it sets the goal's G) the backward jump-shot left,
  by u the moving jump-shot right, and the draw took the jump-shot in place right (p 0.23) - **which was never
  played**: the tick's acts are the facing-doubt turn tap. Nothing in the record says a drawn shot was not played.
- The log is sparse: 75 lines in 10 minutes, mostly "stuck" lines. serve's lines between hunts go only to the
  console, into no file.

**M3. The window in local mode** (`tools\dash\window\`; a stand-in window with the game's styles and frame, client
at (-1366, 261), every check on each new dxcam frame and each 4th loop with mss; the real game never touched).
- **One frameless window with a mask that cuts the hole** (and, as well, two windows): **0 differing pixels** of
  the client in every phase - shown, active, inactive, after a click, a child dragged 150 px past the hole's border,
  3 s of repainting at 30 a second. One full window UNDER the game fails at the first click (1,049,087 of 1,049,088
  pixels covered) unless the game is topmost or the dashboard never activates.
- **Popups are the danger.** A QMenu, a tooltip or a combo box opened beside the border lands on the client (up to
  218,152 pixels), and its Windows 11 shadow reaches 39 px left, 16 up, 38 right, 70 down beyond its own rectangle.
  Kept out by moving every popup away from the hole widened by 80 px on its show event AND switching Qt's UI
  effects off (with effects on, a combo's opening animation still drew 3 of 33 frames at the old place).
- **A window that never activates** (`Qt.WindowDoesNotAcceptFocus` = `WS_EX_NOACTIVATE`): 20 of 20 real clicks
  fired, the other window stayed the foreground before and after all 20; the wheel, a child's drag and an in-window
  panel work. An open QMenu or combo popup DOES take the foreground (the bot would pause). Typing cannot reach
  it; switching the flag off, typing, and giving the foreground back worked 10 of 10. Without the flag the game is
  not the foreground for at least the click's hold (51 ms on a 50 ms synthetic hold).
- **The taskbar stays on top of a never-activating window** (92,160 of 92,160 pixels of the bottom 48 rows). A
  normal frameless 1920x1080 window covers it, active or not.
- **Snap back:** an owner process that saves the window's state to a file, snaps, and starts a guard (ctypes only,
  no console, its own process group) that waits on the owner's process handle: restored exactly (rect, style,
  extended style, topmost, corner preference) after a normal exit (7 of 7, 7-11 ms), an exception (5 of 5),
  `taskkill /F` (5 of 5, 61-88 ms), TerminateProcess (5 of 5, 4 ms); owner and guard both killed -> the left-over
  file restored at the next start (3 of 3); the snapped window closed -> the guard ends (3 of 3). A Medium process
  cannot move a High window (error 5): **the dashboard and its guard run elevated, like the game and the bot.**
- **Shadows cross the monitors' shared edge:** a window on the primary monitor near x = 0 that is above the game
  darkens the client's right 48 columns (up to 106 levels). The game's own frame shows 8 px wide on the primary
  monitor's left edge (its window rect ends at x = 8). So the snap makes the game's window **topmost**.

**M4. The layout system** (`tools\dash\layout\`: `proto_docks.py`, `proto_grid.py`, `widgets.py`; offscreen,
QTest, 1920x1080; renders in `...\layout\`).
- **Qt's own docking fails local mode:** with floating switched off a dock can still be dragged to another area,
  but for the whole drag it is a separate top-level window - over the hole on 97 of 113 drag steps. A mask on the
  main window does not cover it.
- Two approaches made 0 top-level windows in every drag: the docks with a title bar of our own that runs the drag
  (166 lines; tabs, splitters and Qt's save / restore for free; every dock stretched to fill its area - a title
  1033x939 px at 3440x1440; it rests on QDockWidget never unplugging), and **a snapping board of our own** (315
  lines; every tile a child of one window, free positions and free space, sizes kept at larger screens; no tabs;
  a layout moved to a SMALLER screen falls back to that size's preset).
- Save and restore identical for both (every rect, hidden tiles too); a widget the saved file does not know starts
  hidden. Cost offscreen (no compositor), every widget at 30 a second and the picture at 58.8: the board 10.5 % of
  one core (8.9 % without the picture), whole-window paint p50 0.46 ms, p99 3.15, max 4.37.

**M5. The palette** (`tools\dash\look\`; 48 frames of 4 captures on 4 maps, 2026-11-21 to 12-10; `look\palette.json`
with every colour's rect, spread and source, `palette_sheet.png`, `hud_strip.png`). Every colour of the status bar
and the quickslot panel is opaque, fixed UI, the same on all 48 frames; the client's own pictures (UI.wz
`StatusBar.img`, exported by `export_statusbar.ps1` into `look\export\` - it was never in `cw-data\export`)
reproduce the frames exactly for 30 of 32 entries. The quickslot "white" is not pure white: the key's face is one
flat **#f8f9fa**. The "EXP yellow" is a yellow-green. A gauge is a flat colour under one shared cover (a white
highlight row at alpha 122, black shading rising to alpha 151 at the bottom).

| Use in the dashboard | Colour | Its source in the game |
|---|---|---|
| base: a tile's face | #f8f9fa | the quickslot key's face (95 % of 12,672 px; export equal) |
| a tile's rim | #798396 | the key's bevel and rim (1 value) |
| the board behind the tiles | #171717 | the gap between the keys (1 value, n 3,744) |
| panel tint, table headers | #eaf1f5 | the small-button tray (rows 714 on; gradient from #b5c2cb) |
| a tile's title strip | #767a7d -> #333b40, then #313a3f | the status row's gloss and slate |
| dark buttons, ink | #1b1b1b | the level plate |
| blue buttons | face #0071c2, top line #79a8d5, bottom #005fad / #00518a | Menu, Short Cut |
| red buttons | face #cb0029, top line #e88ea0, bottom #a50021 / #88001b | Cash Shop |
| gauges | HP #e70a00, MP #009be7 -> #0066d7, EXP #d2e700 -> #9bd400, trough #bdbdbd | the three gauges, middle row |
| accents | orange #ff8811, gold #ffdb00, green #99cc33, cyan #71e6ff, grey #777777 | level digits, button icons, gauge brackets, icon outline, chat row |

**M6. The title's material** (`tools\dash\title\`; `title\fonts_sheet.png`, `combo_sheet.png`,
`maps\maps_sheet.png`). Henesys Hunting Ground I / II / III are maps 10001010 / 11 / 12; **II and III have the same
footholds** (III lacks one rope that reaches no platform): the choice is I or II / III. All 23 platforms as a graph
are a knot at 540 px; a 12-platform pick reads, and so do the map's real ledges and ropes drawn as bars (`footholds`).
The session banner's "Henesys HG1" is 9 platforms of map I in the rows layout (seed 2586), not its real shape. Eight
fonts, all SIL OFL 1.1, every letter of NEUROMAPLE present: Press Start 2P, Silkscreen, Pixelify Sans, Jersey 10
(pixel faces), Bungee, Titan One, Lilita One, Rubik Mono One. Three have reserved names (Press Start 2P, Titan
One, Lilita One): the .ttf ships unchanged or the title ships as a picture.

**M7. The boxes over the real game** (the user's side session, 2026-12-15): the excluded overlay leaves 0 differing
pixels in dxcam / mss / `capture.Screen` grabs on the stand-in and the real game (the control without the
exclusion: 7,488 px); the Qt overlay costs 3.2 % of one core for 30 boxes at 30 a second; dxcam's grab p50 goes
1.1 -> 1.8 ms. On this Windows build (22000) `SetWindowDisplayAffinity` fails silently (error 8) on a per-pixel-alpha
layered window: set it BEFORE adding `WS_EX_LAYERED`, and draw nothing unless `GetWindowDisplayAffinity` reads 0x11.

**M8. What the chosen widgets need: the keys and the recording** (a code lookup on `utility-build` 378be5b,
2026-12-15). A utility hunt always sends through the Motor (`hunt_utility.py:260`). `KeyClock.down` is the keys down
now (key name -> the write's time); `Motor._drain` gives every key-down and key-up as `{t, key, down, late}` - the
real key names, stamped at the write (+ `motor.link_ms` behind the board), written to the hunt's `keys.jsonl` and
returned by `Motor.tick(t)` each tick. The tick record holds none of it: `actions` is the literal `[]`, `held` /
`down` are end-of-tick sets (a 6-24 ms tap is in neither). Roles -> keys: `G.roles_of(prof)`; JenkinsJob2's game
keys: space, q, shift, z, 1, 2, delete, end and the four arrows. The recorder's hook (`KeyLogger`) runs in `record`
and in serve's F5 recording, not in a plain hunt; on the Arduino path the bot's keys reach it without the injected
flag (docs/arduino.md; not run here), so there the hook cannot tell the bot's keys from the user's.
**Recording:** serve's F5 / F6 (`Tape`, record.py:315) records every frame at 60 a second into the bank, during a
hunt or between hunts (manual play), and files itself at F6 - but with `labels: []` always (serve has no
`--label`); the character is the active profile. `neuro record` is its own process and loop (F7 / F8, `--label`,
`--character`), sharing the writer, the hook and the filing with the Tape. Labels exist only as command-line words
and in the bank's folder names (farming 66, traveling 30, exploration 29, thief 10, assassin 9, aoe 9,
backwards-jump-shot 6, clouds 5 ... ; no list in code).

**M9. What the chosen widgets need: the rates** (the same lookup). Live in the bot today: EXP points (the HUD's
digits, a median of 3 reads; `ExpMeter`: the session's total and rate, the last 5 minutes' rate, level-ups by a
fall of the points), the brain's counters `combat.stats` (casts, "casts with no mob in the box", "casts with no
reaction", each shot's count) and `potions` (asked / presses / steps) - all printed only at a hunt's end. **Not
live:** kills (the registry's `mob_died` with `by` us runs in every hunt through the Perceiver and reaches
`brain.step`, but nothing reads or records it; the plans' kill counts were rebuilt after the run from tracks that
turned `dying`, the user's from EXP steps); hits on us (`tools/brain/threat_lib.py` `hp_falls`, a forward scan over
the finished run); the plan's "casts at nothing" (the analyst's `grade.py` / `band.py`: no live mob's body in the
band at the key-down). **Not read at all:** the EXP percentage in brackets, the level number (hand-set in the
profile), the meso count; no Classic World EXP table in the assets (`docs/meowdb.md` 8 has the formula). The
user's reference on the same map (JenkinsJob2, `20261210_001917_1#0`): 6,595 EXP an hour, 30.9 casts a minute,
0.036 hits on us a kill; the bot's `utility_step2b1b_2`: 2,270 an hour. No kills-an-hour figure of the user's on
file. Whether `mob_died` is reliable live is not tested.

**M10. What the chosen widgets need: why no shot** (`tools\dash\data\why_no_shot.py`; the open-loop replay of
JenkinsJob2's capture, 9,980 ticks, a line-for-line copy of `Combat._shots` with a note at every drop point - its
options equal the original's on every tick; outputs `...\data\whyno\`). Every known mob without a shot has an
honest reason at one of ten drop points: not seen / dying (situation.py:540); outside the band - near, far, above,
below, or its centre behind the box's x (s:570-575; the five-way split is a few new comparisons); a nearer mob in
the box is the target; our stars in flight will kill it; a hold not offered to this side; the turn mark; an
approach under way; the punch zone; no room for the hop; no floor behind for the backward shot (combat.py:498-534;
`_punches` and `_room` return a bool today and must return which mob / the distances). **There is no MP reason**
(Combat offers shots whatever the MP is) and **no "other floor" reason** (the band alone decides; the floor is a
flag beside the reason). Cost: the notes +20.8 microseconds a tick at p50 (p99 229; a first run 14.8), the
classing 15.0 (p99 43, max 147), `json.dumps` 8.8 (p99 17.6) - **together about 40-45 microseconds p50 against the
step's 340; 132 bytes a tick p50, 387 p99, 497 max**; known mobs a tick p50 4, max 9. The 28,533 mob-ticks with
no shot: far 40.4 % (half of them on another floor), unseen 21.4 %, above 20.2 % (all on another floor), a nearer
target 6.1 %, near 4.4 %, stars in flight 3.4 %, behind 1.9 %, each other code under 1 %; the turn mark and the
approach cannot appear in an open loop (0). The live run's reasons cannot be rebuilt from its `ticks.jsonl` (no
mob node, HP, speeds, the Motor's times or the turn mark in it).

**The mock-up** of the first version's screen, from the board prototype with a real frame and its tick's real data
(tick 12545 of `utility_step2b1b_2`; `tools\dash\layout\mockup.py`): `...\mock\mockup_1920x1080.png` (with the
boxes), `mockup_1920x1080_noboxes.png`, `mockup_1920x1032.png` (the taskbar kept). All 33 colours in it are
entries of `palette.json` (the script stops otherwise).

## The design

### D1. Two processes, four blocks
The bot publishes; the dashboard reads and writes commands; neither waits on the other, and there is no thread and
no socket in the bot. `neuro/dash/channel.py` (no Qt in it) is the only code both import.

| Block | Writer | Holds |
|---|---|---|
| `state` | the bot | a header - format version, the bot's start number, its process id, a sequence counter, the tick, a time, **the last command number it acted on, a heartbeat, its phase and a "keys up" flag** - and one JSON snapshot a tick (cap 16 KB) |
| `log` | the bot | a ring of the last 1,024 lines (512 bytes each, numbered), every `say` line - serve's between hunts too |
| `frame` | whoever owns the picture | 1366x768 BGR, a sequence counter, the tick, a time; copied only while a dashboard asks for frames |
| `cmd` | the dashboard | a ring of commands (a number, a kind, a time, an argument up to 232 bytes), a "frames wanted" flag, the dashboard's heartbeat |

- One writer a block (the ack lives in `state`'s header, not in `cmd`). A sequence counter around every write (a
  seqlock): the reader retries a torn read. A restarted bot opens the blocks that exist. Commands older than 2 s at
  the bot's first sight are skipped.
- **The snapshot** = the status (map, character, HP / MP / EXP, our place, the mobs tracked, the tick's parts, the
  run time, F10's mode, recording on or off) + `u`, the brain's decision log as it goes into `ticks.jsonl` + from
  step 5 the `draw` list. The dashboard shows what the record holds and nothing else - so **a finished run can be
  replayed into the same blocks** (`tools\dash\replay.py RUN`: its ticks and its video at real time). The replayer
  is how every dashboard step is gated without the game.
- **The decision log grows** (M2: +17 microseconds p50, +767 bytes): `options` = every goal's rows on every tick
  (name, target, gain, secs, V, habit, u, p, and Combat's side / turn / gain before touch / touch / habit parts);
  Combat's `terms` get `turned` (the turn mark's mob ids), `state` (deciding / air / swing / approach / again /
  wait / unseen - the brain says it, the dashboard does not infer it) and `due`; tier 1 gets the margin and the stay
  left. A change of the log only: no decision may change (gate G1.2).
- **Commands:** `hunt`, `stop`, `rec_start`, `rec_stop`, `mark`, `mode` = serve's F7, F8, F5, F6, F9, F10 (a
  `Hotkeys` subclass whose `pressed(name)` is true for a key's edge or one pending command of that name: every
  existing branch of serve works unchanged), and the new `abort` and `quit`. (F12 "note" is `record`'s key, not
  serve's: no button.) The bot polls once a tick in a hunt and every ~30 ms between hunts.
- **Any process of the user can write the blocks** (M1). Accepted, not built against: the same process can already
  press F7 by SendInput; a command can start, stop or abort a hunt and nothing more.

### D2. The dashboard's process: `python -m neuro dash --mode local | card`
Elevated, like the bot. PySide6 (LGPL; a new line in `requirements.txt`, pinned). It attaches to the bot's blocks
whenever they appear and survives the bot's restarts; the bot never imports PySide6 and runs the same without it.
It polls at 60 a second and repaints a widget only on a new sequence number.
- **The board** (from `proto_grid.py`): ONE frameless window; every widget is a child tile with a title strip,
  dragged and resized with the mouse, snapping to an 8 px grid, kept inside the L and out of the hole, stopped by
  the next tile; a drop on another tile's title swaps them. The widget menu is an in-window panel (the Layout
  button): show / hide each. The layout is saved as JSON per L size and restored exactly; a size never seen starts
  from its preset (made by rule: sub-columns of ~540 px, each tile's preferred height, free space left).
- **Why the board and not Qt's docks** (M4): with every tile a child of one masked window nothing of the layout
  can be over the game BY CONSTRUCTION; with docks it holds only as long as a dock never unplugs. Tiles keep their
  sizes on larger screens, and free space stays free for the widgets to come (the heat map, a bot's view). Its
  price: twice the code, no tabs, a layout does not follow to a smaller screen.
- **Local mode's window:** the board's size is the monitor's work area (1920x1032 with the taskbar - M3; open
  question 4), masked to the L, **never activating**: a click on a button leaves the game the foreground window, so
  the bot does not pause. **No popup windows at all** in this mode - no QMenu, no combo box, no tooltip (panels in
  the window instead) - with M3's popup filter and Qt's UI effects off as the second guard. No text entry in the
  first version.
- **Card mode's window:** a normal frameless full-screen window (it covers the taskbar: 1920x1080); the hole is the
  picture widget, drawn from the `frame` block on each new sequence number.
- **The snap (local mode):** at start - restore from a left-over state file, save the game window's state, set
  square corners (`DWMWA_WINDOW_CORNER_PREFERENCE` = DONOTROUND), move it so the client is exactly in the corner
  (the frame's offsets measured at run time), make it topmost, start the guard. On exit, a crash or a kill: the
  guard restores (M3). Once a second the dashboard checks the client's rect: moved -> snapped again, logged and
  counted. The bot finds the window where it is (`capture.Screen`: "1366x768 native (no resize)" was read on the
  snapped game, `docs/prompts/dashboard-plan.md`); start the dashboard before F7.

### D3. The first version's widgets (the mock-up shows them with real data)
- **Controls:** Hunt F7, Stop F8, Record F5, Rec stop F6, Mark F9, Mode F10 (showing its value), Abort, Exit,
  Layout. Drawn like the status bar's big buttons (face, a lighter top line, darker bottom lines, white bold text).
  Each is enabled by the bot's phase; pressed, it stays down until the bot's ack; no ack in 0.5 s -> "no answer".
  **Exit** sends `quit` (serve ends as on Ctrl+C: keys released, a running recording filed), waits up to 2 s for
  the heartbeat to stop, snaps the game back and closes.
- **Status:** the map, the character, the bot's phase, the mode, the run time, the tick's ms, HP and MP as the
  game's own gauges, EXP; and the bot's pulse - "bot ok" (heartbeat under 0.5 s old), "bot busy: <phase>", "bot not
  answering N s" (red), "no bot".
- **Goals (tier 1):** a row a goal - G as a gauge with its number (no option = an empty trough), V, urge, urgent,
  the best option, the goal's own terms in one line, a sparkline of G over the last 10 s; the active goal marked;
  the margin and the stay left.
- **Combat (tier 2):** this tick's options, on every tick - option, target, gain, secs, V, habit, u, p (p also a
  bar). **Three markers**, because they differ (M2): "best V" (sets the goal's G), "top u", "drawn" (kept, greyed,
  with its age, until the next draw). A header line: the tick's state from the brain (deciding / in the air / in a
  swing / approach / wait), the context, rho, **what was played** (the acts sent) and "the drawn shot was not
  played" when so. Outside a decision tick u and p carry the label "if it chose now". Beside the table "Combat
  now": facing, the turn mark, the box, free at, the approach. One line "last shot: <option> at <target>, N s ago",
  since "wait" is the only option most of the time.
- **Log:** the ring's lines, time in grey, wrapped, newest at the bottom, 5,000 kept, the wheel scrolls it.
- **Title:** a picture made once from the chosen font and map art (`tools\dash\title\`), in the palette's colours.

### D4. Abort
What it must do: every key up now, and the bot stops acting.
1. The click writes `abort`. A bot that polls (inside a hunt: within a tick, M1: ack in 13-34 ms) calls
   `motor.release_all()` and `Keyboard.release_all()`, ends the hunt as F8 does, says ABORT in the log, acks.
2. Before each stretch where it does not poll (a hunt's start, its end, a Lie Detector clip, F9's mark) the bot
   releases every key and writes that phase and "keys up" into the header. No ack in 0.5 s and such a phase: the
   button shows "abort queued: the bot is <phase>" - nothing is pressed there, so waiting is safe - and the bot
   honours it at its next poll, before it starts anything. The Lie Detector clip's loop gets a poll, so an abort
   ends the clip in an orderly way.
3. No ack in 0.5 s in any other phase, or **a second press at any time: the dashboard kills the bot's process** (the
   process id from the header). On the Arduino path the board's dead-man lets every key go 1.0 s after the last
   command (measured 1.001-1.008 s, 5 of 5; with the new Motor the heartbeat comes from the hunt loop itself, so a
   hung loop stops it too). On the SendInput path a killed bot leaves keys down: the dashboard sends the key-ups
   itself (the keys `Keyboard.release_all` covers, listed in the snapshot). A kill loses what a hunt had not
   written yet (its video's tail): that is the price of the second press.

### D5. The bot's boxes
The bot says what it believes in FRAME coordinates: the snapshot's `draw` list - a rectangle a tracked mob (its
pose's sprite box), the target, our place and facing, the throw area as the brain's own box at its forecast
`x_cast`, the floor under us (the graph node's extent through the scene camera). The dashboard only draws. The
layers switch on and off from a small panel.
- **Card mode:** on the picture widget, for the frame of the same tick (the frame's and the snapshot's tick agree).
- **Local mode:** a second window exactly over the game's client - topmost above the game, click-through, never
  activating, `WDA_EXCLUDEFROMCAPTURE` by M7's recipe; nothing drawn unless the affinity reads back 0x11 (checked
  at start and once a second); cleared when the snapshot is older than 0.2 s or the game is not where the snap put
  it. The boxes run behind the game by the tick's perception time plus a poll (~40-60 ms: a mob at 38 px a second
  2 px, us walking more) - reported, not hidden.

### D6. Card mode today
Nothing in `neuro/` opens the card yet (PLAN-second-pc P1, P4-P7 and PLAN-card-perception wait for the MS2130; the
measured version of PLAN-card-perception is on `card-plan`, unmerged - this plan depends on neither). The rule: one
program owns the card and writes the `frame` block; the dashboard never opens it. Until the card-mode bot exists a
stand-in owner feeds the block (`tools\dash\card_feed.py`: ffmpeg crops the client at (245, 155) and pipes raw BGR,
`-fps_mode passthrough`, a small `-rtbufsize`: 58.27 a second, ~54 % of one core). For that later bot, noted here
and not built: F7's "the game must be the focused window" does not hold when the keys go to another PC.

## The steps
One executor session each, on branch `dashboard-build` off `utility-build` (the utility brain is not in `dev`), in
its own worktree; `utility-build` is merged in at each step's start. The bot's side stays small: `neuro/dash/
channel.py`, hook lines in `runner.py`, `hunt_utility.py`, `recorder.py`, and the log's new fields in `tiers.py` /
`combat.py`. Reports go under "Step reports" here.

| # | Step | Run as | Needs the game |
|---|---|---|---|
| 1 | The channel and the bot's side: the four blocks, the hooks, the commands, the phases, the grown decision log, the replayer | Opus, high | the last gate rows |
| 2 | The dashboard on the replayer: the board, the look, Controls / Status / Goals / Combat / Log / Title | Opus, high | no |
| 3 | Local mode: the snap and its guard, the masked never-activating window, no popups; live | Opus, high | yes |
| 4 | The abort, both key paths | Opus, medium | no (a key hook) + one live check |
| 5 | The bot's boxes, both modes | Opus, high | yes |
| 6 | Card mode: the picture widget and the stand-in owner | Opus, medium | the card |
| 7 | Other screen sizes (nice to have) | Opus, medium | no |
| 8 | The heat map of the navigation graph - **only after PLAN-utility step 3 is closed** | planned then | - |

Steps 4, 5, 6 and 7 do not depend on each other; 6 can run beside 3. If the boxes belong to the first version
(question 3), the first version is steps 1-5; otherwise 1-4.

**Step 1 - gates.**
- G1.1 The channel's own tests (no game): 0 torn or repeated snapshots and frames in 60 s at 30 / 60 a second; the
  log ring loses 0 lines up to 1,000 behind and counts every lost one beyond; two commands written within one tick
  arrive in order; a bot restart reuses the blocks and the reader sees the new start number; a click 3 s old is
  skipped; the dashboard's heartbeat going stale stops the frame copies within 1.5 s; importing `neuro.runtime`
  imports no PySide6.
- G1.2 No decision changes: the arena gate and the open loop (419 / 443 / 310) equal to the digit; the whole suite
  green (the brain and the hunt loop are touched); the `bot speed` line within 5 % of the same day's run without
  the change.
- G1.3 The cost, as a part of the tick (`timings.parts.publish`) in a live 10-minute hunt: no dashboard p50 <= 0.10
  ms, p99 <= 0.25 ms; frames wanted (a headless reader, 2 of the minutes) p50 <= 0.40 ms, p99 <= 0.80 ms; the late
  ticks' share and the Motor's `late` line no worse than a same-day 5 minutes without the publisher.
- G1.4 Every command from a headless client in a live serve - hunt, stop, record start / stop, mark, mode, abort,
  quit - does what its key does; ack in a hunt p99 <= 60 ms (n >= 30); the phases and "keys up" are right in every
  stretch M1 lists.
- G1.5 The replayer plays `utility_step2b1b_2` into the blocks at real time: a reader gets every tick once, in
  order. The tick record's growth is reported (expected about +12 %).

**Step 2 - gates** (all on the replayer; no game).
- G2.1 The board's self-tests (QTest, offscreen) at 1920x1080, 1920x1032, 2560x1440, 3440x1440, 3840x2160: every
  drag, swap and resize as aimed; no tile ever over the hole or outside the L; **0 top-level windows beside the
  board** at every step of every drag and with the layout panel open; save / restore identical (hidden tiles, a
  widget the file does not know); an unknown size starts from its preset.
- G2.2 The widgets show the record: on 200 sampled ticks of the replayed run a test hook's dump of what Goals,
  Combat and Status show equals `ticks.jsonl` (0 mismatches, the three markers and "played" included); the Log's
  lines equal `log.txt`'s, 0 lost, 0 repeated.
- G2.3 Cost on a real screen, 10 minutes: the dashboard's process <= 10 % of one core at p50 without the picture
  and <= 15 % with it at 58 a second; whole-window paint p99 <= 5 ms.
- G2.4 Every colour of the theme is an entry of the palette file kept in `assets/dash/` with its source (a test);
  the font's licence file is beside the font; `StatusBar.img` is in the client export's script.
- G2.5 By the user's eye: the screen against the approved mock-up.

**Step 3 - gates.**
- G3.1 On the stand-in window (`tools\dash\window\standin.py`) with the REAL dashboard: **0 differing pixels** of
  the client, dxcam and mss - shown, every button clicked, a tile dragged along the hole's border, the layout panel
  open, 60 s of repainting; and the foreground window unchanged by 30 clicks.
- G3.2 Live, a `serve` hunt of 10 minutes with the game snapped: the log says `1366x768 native (no resize)`; 30
  button clicks cause 0 pauses; one map change and back, one minimize and restore: where the client was after each,
  the re-snaps counted; the scene camera's and the tracker's numbers in the range of a same-day stretch without
  the dashboard. A Lie Detector and a device reset cannot be ordered: checked when one comes (an open item).
- G3.3 Snap back on the real game, 3 times each: Exit, an exception, `taskkill /F` of the dashboard - restored
  exactly (rect, style, extended style, topmost, corners); the dashboard and the guard both killed -> restored at
  the next start.

**Step 4 - gates.** Measured with a keyboard hook (the recorder's `KeyLogger`) on a key the bot holds.
- G4.1 The bot polling: click -> every key up <= 0.15 s, 10 of 10; the hunt ended, ABORT in the log.
- G4.2 The bot suspended (a hang): click -> the process gone <= 0.7 s; every key up <= 1.8 s on the Arduino path
  and <= 0.8 s on the SendInput path, 5 of 5 each. A second press in a "keys up" phase kills at once.
- G4.3 In each not-polling stretch of M1 the button reads "abort queued", no key is down, and the bot stops before
  it starts anything (once each; the Lie Detector clip by its test's stand-in).

**Step 5 - gates.**
- G5.1 On the stand-in and on the real game: **0 differing pixels** in `capture.Screen` grabs with the boxes on
  against off (M7's method, 5 minutes); the control without the exclusion differs; with the affinity refused (a
  test switch) nothing is drawn.
- G5.2 The drawn boxes are the record's: 200 sampled ticks of the replayed run, every primitive equal.
- G5.3 The cost: `draw` as a part of the tick p99 <= 0.10 ms; the overlay <= 5 % of one core; the grab's ms and the
  late ticks' share with the overlay up against a same-day stretch without it - reported, and no worse than +1 ms
  on the grab's p50 (M7: +0.7).
- G5.4 By the user's eye in a live hunt, both modes' drawing (card mode on the replayer): the boxes sit on the
  mobs; the lag reported (tick to drawn, p50 / p99).

**Step 6 - gates** (the MS2109; the second PC's chat minimized). The picture shown >= 57 a second over 10 minutes;
0 torn; the frame's age at the paint p50 <= 25 ms, p99 <= 45 ms, and at minute 10 within 5 ms of minute 1 (no
buffering); the dashboard <= 20 % of one core; boxes on the picture from a replayed run.

**Step 7 - gates.** The presets at 2560x1440, 3440x1440, 3840x2160 by the user's eye; a layout saved at a larger
size and opened at a smaller one is cut to fit when every tile keeps its minimum size, else the preset.

**Step 8.** A tile that draws the map's graph (43-59 nodes, 167-248 node pairs on the two farming maps:
`data\graph_stats.json`) with nodes and edges coloured by the score PLAN-utility step 3 gives them, from the
snapshot. Its session starts by reading what step 3 logs; its gates are written then (the colours equal the
record's on sampled ticks; the paint's cost; the user's eye).

## Stop rules
1. A differing pixel in the game's client from anything of ours (G3.1, G5.1): stop with the picture of it.
2. The publisher over its cost gate, or the late ticks' share worse with it: stop with the numbers. No thread, no
   socket and no second process is added to the bot as a way around.
3. A decision changed by the log's new fields (G1.2): stop.
4. A key left down after an abort, or the game's window not restored exactly, in any test: stop.
5. The dashboard never opens the card, the board's COM port or the game's process, and sends the game nothing -
   except the key-ups of D4's kill path on the SendInput path.
6. Nothing is drawn over the real game window but the excluded overlay, and that only with the affinity read back.
7. A click on the dashboard that pauses the bot in local mode (G3.2): stop.
8. No workaround for a missed gate: it is a finding, written down as it is.
9. One live test at a time; before a live run say "hands off the Claude window" (typing there takes the game's
   focus and pauses the bot).
10. Step 8 does not start before PLAN-utility step 3 is closed by the user.

## What this plan does NOT do
- No live map (PLAN-livemap.md). No card reader in `neuro/` and no change to perception. No mouse.
- The dashboard does not start the bot (it attaches to a running `serve`); a "start bot" button with a saved
  command line is easy to add later.
- No text entry (so no note field); no settings editor; no second dashboard at once (one writer of the commands).
- No faster release after a kill on the Arduino path (opening the port and sending the release command after the
  bot is dead would save about half a second: an option, not planned).

## Widget candidates beyond the first version (the user asked 2026-12-15; none planned - question 6)
Each names the problem it would have shown. "Overlay" = a layer of D5's boxes; the rest are tiles. All read the
snapshot; where the record lacks a field today, it says so.
| # | Candidate | What it shows | The problem it would have shown |
|---|---|---|---|
| a | **Why no shot** (overlay) | over every known mob, the reason no shot is offered at it now: other floor, inside the punch zone, out of the band, turned for already, no MP | the dead zone within 87 px, the mobs "ignored" behind us, 391.5 s of 600 waiting with mobs on other floors (needs the reason logged per mob: new) |
| b | **Flag this moment** (a button) | one click writes a numbered mark with the tick into the log and the record | the user watches every live run: "at 554 s it stood beside a Dark Stump" becomes an exact tick for the run-analyst |
| c | **The hands** (a scrolling key roll) | a lane a key: the brain's intent, the Motor's key-down and key-up, a chord's offset, late beats | a turn tap still down at the jump key (the first shot after a turn travels a hop); a chord sent attack key first; "a utility run logs no physical keys" |
| d | **Where the time goes** (a stacked bar, session and last minute) | fighting / approaching / in a gesture / waiting with mobs elsewhere / stuck / paused | the waiting share, which today is found only by the run-analyst after the run |
| e | **The cast tape** | every cast as a mark: hit, dry, at a dying target; the rolling "casts at nothing" share against its limit (0.124) | rows 2 and 3 of the live runs, seen while they happen and not ten minutes later |
| f | **Forecast against truth** (overlay + a small histogram) | a ghost of us at `x_cast` when a shot is decided; the error at the release | `x_cast` carrying a hop's speed past the landing (17-67 px), found only by rebuilding it offline |
| g | **What the bot does not explain** (overlay) | the unexplained-pixel patches (`facts.patches`) and the mobs' evidence (seen share, unseen time, the HP meter's read) | the Delinquent Rudolph the tracker never holds; a pet taken or not taken for a mob; ghosts at the screen's edge |
| h | **The tick's budget** | the tick's parts stacked, a strip of late ticks, the grab's ms | the cloud finder's 15-58 ms once a second; what the overlay or the publisher costs, live |
| i | **Rates against the user's** | EXP an hour, kills a minute, hits on us a kill, casts a kill - beside the same numbers of the user's captures | 0.18-0.63 hits a kill against the user's 0.036: the likeness benchmark as a live number |
| j | **Replay controls** (replayer only) | pause, one tick forward / back, jump to the next cast / hit / flag | reading a finished run by eye with the scoreboard and the boxes in step, in place of frame sheets |
Smaller ones: the potions' lines drawn on the HP / MP gauges and the counts left; the buffs' time left; the facing
as believed with its doubt; the Lie Detector look's last score; the spawn points with the time since each kill.

**The user's choice (2026-12-15), in their words - "here are the widgets we go for ... the rest no":**
- a: "ok". b: "excellent idea". h: "ok".
- c: "I actually thought of this, but a full keyboard with the keys being pressed by the bot lighting up, with a
  side scrolling log of the pressed keys".
- i: "good, exp per hour, kills per hour, mesos per hour (later down the line not now), number of kills, total exp,
  total exp percentage gain of a level... any other suggestions".
- j: "no but a record button to start recording either serve or manual play is cool".
- Not wanted: d, e, f, g and the smaller ones.

## Open questions for the user (the plan becomes PROPOSED when these are answered)
1. **The title's map:** Henesys Hunting Ground I or II / III (II and III are the same shape), and which drawing -
   the real ledges and ropes as bars, a 12-platform pick of the graph, or the banner's emblem
   (`title\maps\maps_sheet.png`).
2. **The title's font** (`title\fonts_sheet.png`, eight candidates; `combo_sheet.png` shows three as whole widgets).
3. **The boxes:** in the first version (steps 1-5) or the step right after it?
4. **The taskbar on the FHD monitor.** A window that never takes the focus cannot cover it, so local mode is
   1920x1032 (the strip 264 px high instead of 312). The other ways: you switch the taskbar off on that monitor in
   Windows, or the window takes the focus and every click pauses the bot for about a second.
5. **The log** is 75 lines in 10 minutes, mostly "stuck" lines. Leave it the bot's own lines, or add the brain's
   events to it (each cast and its result, a goal change, a potion, a hit on us)?
6. **Widgets wanted later,** beyond the first version's: which of the candidates a-j above (or others), and
   whether any belongs in the first version - b costs one command and a log line.
   **Answered 2026-12-15:** a, b, c (as a full keyboard), h, i (as the user's list) and a record button; the rest
   no (the words: under the candidates' table). Still open under it: which of them are in the first version; c's
   log as lanes or as a row of key names; the record button's labels; i's extra rows.
7. The mock-up itself: the arrangement, the colours, anything to change before step 2 takes it as its reference.

## Session prompts
Each is pasted as it is. Every executor: follow the step's gates exactly, stop with numbers when one fails, no
workaround; new measurements of 3 calls or more go to a subagent; end with the `handoff` skill.

**Step 1.** "You are the executor of PLAN-dashboard.md step 1 (the channel and the bot's side). Read the plan's
'Measured' M1-M2 and 'The design' D1 and D4 first, then the prototypes `tools\dash\pub\` and their outputs. Work on
branch `dashboard-build` (off `utility-build`, its own worktree; the main folder's `.venv`). Build
`neuro/dash/channel.py` from the prototype (the four blocks; one writer a block; the ack, heartbeat, process id,
phase and 'keys up' in `state`'s header; the command ring; frames copied only when wanted; a restarted bot reuses
the blocks), the hooks M1 names (`serve`, `until`, `hunt_utility.py` beside `rec.tick`, `Recorder.say`, serve's
`say`), a `Hotkeys` subclass for the commands, `abort` and `quit`, the phases around every stretch that does not
poll, a poll inside the Lie Detector clip's loop; in `tiers.py` / `combat.py` the log's new fields (D1); the
publisher's time as `timings.parts.publish`; `tools\dash\replay.py`. Test first. Gates G1.1-G1.5; G1.3 and G1.4
are live with the user - ask for the game when the rest is green. Stop rules 2, 3, 8, 9."

**Step 2.** "You are the executor of PLAN-dashboard.md step 2 (the dashboard on the replayer). Read M3-M6, D2 and
D3, look at the approved mock-up (`F:\dev\maple-corpus\work\dashboard-plan\mock\`) and the prototypes
`tools\dash\layout\` (`proto_grid.py`, `mockup.py`, `widgets.py`, `theme.json`). Add PySide6 to `requirements.txt`
and install it. Build `neuro/dash/`: the board, the theme (the palette file with its sources into `assets/dash/`,
the chosen font with its licence file, the title's picture), the widgets Controls, Status, Goals, Combat, Log,
Title, and `python -m neuro dash --mode card | local | window` (`window` = a plain window for development). Every
widget reads only the blocks; develop and gate on `tools\dash\replay.py` with `utility_step2b1b_2`. Add
`StatusBar.img` to the client export's script. Gates G2.1-G2.5; for G2.5 show the user a grab of the real screen
beside the mock-up. Stop rules 5, 8."

**Step 3.** "You are the executor of PLAN-dashboard.md step 3 (local mode). Read M3, D2's 'Local mode's window' and
'The snap', and the prototypes `tools\dash\window\` (`snapguard.py`, `snapowner.py`, `q1_share.py`, `standin.py`)
and `tools\dash\snap_game.py`. Build the snap and its guard, the masked never-activating window sized to the
monitor's work area, the no-popup rule with its filter, the once-a-second check of the game's client. Run elevated.
G3.1 on the stand-in first; only when it is 0 ask the user for the live run of G3.2 and G3.3 (say before it: hands
off the Claude window; the dashboard is started before F7). Stop rules 1, 4, 6, 7, 8, 9."

**Step 4.** "You are the executor of PLAN-dashboard.md step 4 (the abort). Read D4 and M1's list of where the bot
does not poll. Build the dashboard's side: the 0.5 s wait, 'abort queued' in a keys-up phase, the kill by the
header's process id on no answer or on a second press, the key-ups by SendInput on that path. Measure with the
recorder's KeyLogger on a held key, the bot suspended to play a hang; both key paths. Gates G4.1-G4.3. Stop rules
4, 5, 8."

**Step 5.** "You are the executor of PLAN-dashboard.md step 5 (the bot's boxes). Read D5, M7 and the working
recipes in `F:\dev\maple-corpus\work\side\2026-12-14_overlay\` (`overlay_qt.py`, `overlay_raw.py`, `out\`). Bot's
side: the `draw` list in the snapshot (frame coordinates: each tracked mob's sprite box, the target, us and our
facing, the brain's own throw box at `x_cast`, the floor's node through the scene camera), timed as a part of the
tick. Dashboard's side: the layers' switches; card mode on the picture widget for the same tick's frame; local mode
the excluded overlay - the affinity set before the layered style, nothing drawn unless it reads back 0x11. Gates
G5.1-G5.4. Stop rules 1, 2, 6, 8, 9."

**Step 6.** "You are the executor of PLAN-dashboard.md step 6 (card mode). Read D6 and `docs/prompts/dashboard-
plan.md`'s card measurements (`tools\dash\card\`). Build the picture widget from the `frame` block and
`tools\dash\card_feed.py` (the stand-in owner of the card: ffmpeg's crop piped as raw BGR into the block). The
gates of step 6 on the MS2109; tell the user the second PC's chat must be minimized. Stop rules 5, 8."

**Step 7.** "You are the executor of PLAN-dashboard.md step 7 (other screen sizes): the presets and the cut-to-fit
rule; its gates."

**The plan manager** (Opus, medium), beside the executors from the review to the last step: CLAUDE.md, "Working with
the user".

## Step reports
(none yet)

## Status
DRAFT 2026-12-15: measured and designed, the mock-up rendered; waiting for the user's answers to the open
questions, then PROPOSED. Nothing built in `neuro/`.
