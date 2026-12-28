# PLAN-dashboard - APPROVED 2026-12-16 (the mock-up `mockup14_1920x1080.png`; the widgets may still change)

<!-- status: kept by this plan's manager, read by /director (claude_architecture.md, section 10) -->
## Status
- **Plan:** dashboard - APPROVED 2026-12-16
- **Home:** `dashboard-build` (`.claude/worktrees/dashboard-build`)
- **Updated:** 2026-12-28 19:10
- **Now:** step 12 (no test on the real channel, a refused channel is said, PC View and Control before the bot) waiting to start; step 5's card half BUILT, G5.2, G5.5, G5.6 met, its live run (G5.4, G5.3's live number) open
- **Running:** nobody
- **Waiting on the user:** 1. start step 12's executor 2. after it, one live run for G12.4 and G5.4 (about 5 minutes of a hunt), and the moment of the merge into `movement-build` 3. a hunt PAUSED, not ended, while the window is not seen (recommended; "Questions for the user", 3) 4. a hung bot: should Exit or a second Stop kill it
- **Blocked by:** nothing; the live run shares the capture card and the second PC with `movement-build`'s sessions, and their test runs block the dashboard until step 12's part A is in
- **Needs:** step 12: nothing for A-C; for the live run the card, the second PC and the user's eye
- **Next:** step 7 (the edit mode; Opus, medium; "Session prompts"), then 8, then 9 after PLAN-movement's steps (they replaced PLAN-utility step 3); steps 3, 4 and step 5's local half are not built now
- **Touches other plans:** step 5 is built on `movement-build` and merged back there: hook lines in `neuro/card/hunt.py`, `live.py`, `neuro/runtime/hunt_utility.py`, which PLAN-utility's step 5 (Rest, `rest-build`) edits too, and new fields in the tick record; live runs publish to the channel unless `--no-dash`
- **Done:** steps 1, 2, 6a, 6b = the first version, 10, and 11 (2026-12-22) (reports: `docs/plans/dashboard/`)
<!-- /status -->

## Decisions in force
- **Widgets:** a change asked before step 2 is one more mock-up round (`mockup.py`, next number, D3 brought to match); one asked during step 2 is G2.5's (2026-12-16, "I approve the plan, subject to widget changes").
- **The brain's cost line is 0.6 ms p50** (`test_the_brain_with_combat_costs_under_its_line`; the damage plan's 0.5 is read against the merge's figures): the dashboard's log adds 0.03-0.04 ms - "I accept 0.5ms if it's the cost of running the dashboard" (2026-12-19; "Step 1, merged into `utility-build`").
- **Every live run publishes to the channel; `serve --no-dash` runs without it** - a run compared to one made before 2026-12-19 says which (2026-12-19; "Step 1, merged into `utility-build`").
- **Card mode comes first; local mode (step 3 and step 5's local half) is deferred** (the user, 2026-12-19: "(c) card is here and utility-build has card record and display capablities, motor M4 and M5 are on the way for full card neuro serve support"). Its design is D6 and its order "The order" in "The steps", both APPROVED 2026-12-20 ("all proposed decisions accepted"): the first version is steps 1, 2, 6a and 6b; the user plays by the picture in the hole; the owner runs with `--no-view`; no Hunt / Stop / Mark / Mode / Abort in card mode before PLAN-motor M4-M5.
- **The hunt on the second PC is its own plan** (the user, 2026-12-20: "running served via arduino + card was not part of the plan" - PLAN-motor is DONE without it): D6's "When M4-M5 exist" reads "when that plan's `serve --card` hunts". The seam: that plan owns the bot program (phases, commands, snapshot, guard) and builds to D1 and D6 as they are; this plan owns what is drawn and clicked. The dashboard is the main way to run it, the command line is kept.
- **The Control button takes Abort's place on the board, orange** (the user, 2026-12-20: "let's add that Control button instead of Abort, same location (what was abort anyways), orange color"; its meaning, the same day: "when pressed the bot is paused and arduino keys take over, never both at the same time. When toggled off the bot resumes play if it was active"). No Abort button on the board in any mode, so step 4 (the abort's dashboard side, D4) is not built until the user asks for it; the bot's `abort` command stays in the channel (PLAN-card-hunt C7 tests it with `tools/dash/client.py`). No mock-up round: the place is Abort's. Built by step 10.
- **The order from here: step 5's card half -> 7 -> 8 -> 9** (the user, 2026-12-21: "yeah 5card-7-8-9 is the order"). It replaces "The order" of "The steps" from step 5 on: step 4 is not in it (the Control decision above), step 3 and step 5's local half stay deferred, step 9 still waits for PLAN-utility step 3.
- **The hole holds the game window's last found place** (step 11, 2026-12-22): `source.Window.held` = the last place, `where` = seen now (the looks and the hunt's guard read that one). A lost scene camera is found again by the minimap, only by a sure match. G11.1's 58 frames off (a drag, the quickslot panel's slide) accepted as measured (the user: "accept"; `docs/plans/dashboard/step-11.md`).
- **Step 5's card half (the user, 2026-12-24: "1. ok 2. yes 3. only floor off 4. now"):** the picture is never held back for its boxes, they trail it a little; one layer more than D5's, the place the bot is heading for; one green Overlay button between Rec stop and Mark opens upwards into the layers' switches, all off at the board's opening (2026-12-25, in place of "only floor off"; the words: "Step 5, the card half"); it starts now, beside the sessions in `movement-build` and `rest-build`. Its base is `movement-build` (all of `utility-build` and the brain that changes floors), not `utility-build`, and it is merged back there by the manager, at a moment the user names.
- **Each dashboard step starts by merging `utility-build` in** ("The steps"; step 5: `movement-build`, the line above); the brain's decisions stay those of its base, checked by `tools/dash/same_decisions.py` (G1.2's method). **A step that changes the bot's side (step 5, what step 4 adds there) is merged back into `utility-build` when it is done**, by the manager as on 2026-12-19: merged in `dashboard-build`, no decision changed against `utility-build`'s head, the suite, then `utility-build` fast-forwarded (the user, 2026-12-19: "accepted your proposal to merge into utility build"). Steps 2, 3, 6-8 live in `neuro/dash/` and need no merge back in a hurry.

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
  (asked at both tiers; since 2026-12-15 Combat's alone, the other goals later), a title widget ("NEUROMAPLE" in an open-licence font over Henesys Hunting Ground as 8-bit art).
- The look: an addition to the game's own UI - the quickslot keys' white as the base, buttons in the status bar's
  colours, every colour taken from the game's pixels.
- A customizable layout: a menu of every widget, drag and drop anywhere in the L. Other screen sizes: nice to have.
- **The bot's boxes (mobs, target, throw area, our floor) are wanted, over the game in BOTH modes** (2026-12-15):
  the "step right after" the first version. Local mode: a topmost, click-through, non-activating overlay window
  marked `WDA_EXCLUDEFROMCAPTURE` over the real game window. Card mode: drawn on the dashboard's own copy.
- **The answers of 2026-12-15, second round** (the words: "The user's answers"): the first version = what the bot
  already knows, no new reader and no perception change; local mode full screen over the taskbar, a click may take
  the game's focus; borderless widgets; the edit mode behind a settings button is a later step; "why no shot" is a
  possibility after the first release.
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
| dark marks (not the board: it is the base white since 2026-12-15) | #171717 | the gap between the keys (1 value, n 3,744) |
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

**The mock-up, fourteenth round** (2026-12-15, the user's changes; `tools\dash\layout\mockup.py`, its added data
`tools\dash\data\mock_extra.py`; a real frame and its tick's real data, tick 12545 of `utility_step2b1b_2`):
`...\mock\mockup14_1920x1080.png` = the first version; `mockup14_1920x1080_boxes.png` = with step 5's boxes. The gear
is drawn for step 7. All 33 colours are entries of `palette.json` (the script stops otherwise). The earlier rounds:
`mockup_1920x1080.png`, `mockup2_...` to `mockup13_...`; the fonts: `title\fonts_with_map.png`.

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
- **The decision log grows** (M2, Combat's part of it: under +17 microseconds p50 and +767 bytes, which were every
  goal's): `options` = Combat's rows on every tick (name, target, gain, secs, V, habit, u, p, side, turn, gain before
  touch, touch, habit parts); Combat's `terms` get `turned` (the turn mark's mob ids), `state` (deciding / air /
  swing / approach / again / wait / unseen - the brain says it, the dashboard does not infer it) and `due`. A change
  of the log only: no decision may change (gate G1.2). The other goals' rows come with their widget, later.
- **The snapshot also carries** (M8, M9; nothing new is computed): the Motor's key-downs and key-ups since the last
  tick and the keys down now - they go into the tick record too, which closes "a utility run logs no physical keys";
  `ExpMeter`'s total, session rate and last-5-minutes rate; the tick's parts and the gap to the tick before.
- **The brain's events go into the log** (the user, question 5), as lines of the bot's own `say`, so `log.txt` has
  them: each cast (the shot, its target) and its result as the brain already judges it (`combat.py:381`: a reaction
  or none), the active goal's changes, a potion and its step, a hit on us (a fall of the HP still there 0.5 s later:
  `threat_lib.hp_falls`' rule as a forward scan). About 15 lines a minute on `utility_step2b1b_2` (90 in 428 s).
- **`neuro record` gets the channel as well** (the user: "record through both serve and neuro record"): the `state`
  header, the log and the commands, no snapshot of a brain. Its `hotkeys` argument takes the same subclass. The
  header names the program. One writer a block: a second program started beside a running one says so and runs
  without the channel. A recording started by the button gets the label **`ui-recording`** (beside `record`'s own
  `--label` words); one started by its key is as today.
- **Record with neither program running** (the user: "start neuro record and record"): the dashboard starts `python -m
  neuro record` as a child (no console window; its lines come through the log block), with the dashboard's own
  `--character`; the button reads "starting" until the child's heartbeat; then the focus goes back to the game and
  `rec_start` is written - one click. After Rec stop and the filing's start the dashboard quits the child it
  started, so that a `serve` started later finds the blocks free; its Exit does the same. It never quits a `record`
  the user started, except by Exit.
- **The character's file, edited while the bot runs** (the user: "a button to edit the live character file, e.g. after
  leveling up and spending points in keen eyes"; the file is `profiles/<character>.toml`). In a hunt this exists: the
  Perceiver's `profile.Watcher` looks once a second, the facts, the brain and the Motor's keys take the new profile
  (hunt_utility.py:310), and a file that does not read keeps the last good one. **What is missing** (read in the code
  of 378be5b, not run): nothing tells the user about an unreadable file (`Watcher.error` is read nowhere); between
  hunts the file is looked at only at the next F7, through `active()`, which raises on a bad file; serve's
  recordings store the profile's text as it was at serve's START (`facts`, runner.py:562, :574). To build: serve
  looks once a second between hunts too; every re-read says what changed ("character file read: Keen Eyes 9 -> 10")
  or why not ("character file NOT read: <the reason>; the last good one stays"); F7 with an unreadable file is
  refused with that reason; a recording stores the text as it is when the recording starts. The header carries the
  file's path and its state.
- **Commands:** `hunt`, `stop`, `rec_start`, `rec_stop`, `mark`, `mode` = serve's F7, F8, F5, F6, F9, F10 (in
  `record`: `rec_start`, `rec_stop` = its F7, F8), through a `Hotkeys` subclass whose `pressed(name)` is true for a
  key's edge or one pending command of that name, so every existing branch works unchanged; and the new `flag`,
  `abort` and `quit`. **`flag`** writes a numbered line into the log ("FLAG 3") and the same number into that tick's
  record: the moment the user saw, findable. (F12 "note" is `record`'s key, not serve's: no button.) The bot polls once a tick in a hunt and every ~30 ms between hunts.
- **Any process of the user can write the blocks** (M1). Accepted, not built against: the same process can already
  press F7 by SendInput; a command can start, stop or abort a hunt and nothing more.

### D2. The dashboard's process: `python -m neuro dash --mode local | card`
Elevated, like the bot. PySide6 (LGPL; a new line in `requirements.txt`, pinned). It attaches to the bot's blocks
whenever they appear and survives the bot's restarts; the bot never imports PySide6 and runs the same without it.
It polls at 60 a second and repaints a widget only on a new sequence number.
- **The board** (from `proto_grid.py`): ONE frameless window; every widget is a child tile with a title strip,
  dragged and resized with the mouse, snapping to an 8 px grid, kept inside the L and out of the hole, stopped by
  the next tile; a drop on another tile's title swaps them - **all of this only in the edit mode (step 7)**. The
  layout is saved as JSON per L size and restored exactly; a size never seen starts from its preset.
- **Borderless, and locked by default** (the user): outside the edit mode a tile has no title strip, no X, no rim and
  no grip, and **no line between tiles**: the board itself is the base white, only white space separates them.
  **The white part is drawn as one raised quickslot key**: the key's flat grey rim (#798396, `qs.key_face_bevel_bottom`)
  with the key's edges made deeper (the key's: 1 px on top, 2 at the sides, 4 at the bottom) - 1 px on top, 3 px at the
  sides, 8 px at the bottom, the last 2 of them a dark foot (#434d5c) - and a white face with round corners
  (`Rim` in `mockup.py`). The game's border is the same rim: 3 px on its left (a side), 1 px below it (a top), beside its
  pixels and never on them (its top and right are the monitor's own edges). In local mode the game's window brings 1 px of grey frame and a soft
  shadow of its own there (seen on the stand-in's grabs): step 3 tries to give that pixel the rim's grey
  (`DWMWA_BORDER_COLOR`, not tried yet; restored with the rest of the snap), else it stays. **The first version has one fixed
  layout, the mock-up's, and no settings button.** Step 7 adds the gear in the bottom-right corner: in the edit mode
  the tiles get their strips, can be dragged, resized and deleted, and an in-window panel lists the pool of widgets
  to add; leaving it locks and saves.
- **Why the board and not Qt's docks** (M4): with every tile a child of one masked window nothing of the layout
  can be over the game BY CONSTRUCTION; with docks it holds only as long as a dock never unplugs. Tiles keep their
  sizes on larger screens, and free space stays free for the widgets to come (the heat map, a bot's view). Its
  price: twice the code, no tabs, a layout does not follow to a smaller screen.
- **Local mode's window:** a normal frameless 1920x1080 window, masked to the L, above the taskbar (M3: it covers it
  active or not). It takes the focus when clicked, and the user accepts that; **the dashboard gives the foreground
  back to the game at the click's release, before it writes the command** - `hunt`, `rec_start` and `record`'s start
  are refused while the game is not the focused window (runner.py, record.py:348, :556). **`abort` is the exception:
  written at the press, before anything else.** The bot pauses for that
  moment (keys up, then `window.wait_back`'s looks, ~0.2 s each), and a running recording gets a gap of that length.
  **No popup windows** in this mode - no QMenu, combo box or tooltip (they land on the client, M3) - with M3's popup
  filter and Qt's UI effects off as the second guard. No text entry.
- **Card mode's window:** a normal frameless full-screen window (it covers the taskbar: 1920x1080); the hole is the
  picture widget, drawn from the `frame` block on each new sequence number. A click here cannot touch the game's
  focus: the game is on the other PC. What is left is the bot's own check that the game is focused on THIS PC (D6).
- **The snap (local mode):** at start - restore from a left-over state file, save the game window's state, set
  square corners (`DWMWA_WINDOW_CORNER_PREFERENCE` = DONOTROUND), move it so the client is exactly in the corner
  (the frame's offsets measured at run time), make it topmost, start the guard. On exit, a crash or a kill: the
  guard restores (M3). Once a second the dashboard checks the client's rect: moved -> snapped again, logged and
  counted. The bot finds the window where it is (`capture.Screen`: "1366x768 native (no resize)" was read on the
  snapped game, `docs/prompts/dashboard-plan.md`); start the dashboard before F7.

### D3. The first version's widgets (the mock-up shows them with real data)
- **Controls:** two rows - Hunt F7, Stop F8, Record F5, Rec stop F6, Mark F9; then Flag, Mode F10 (showing its value),
  Character, and at the bottom right **Abort and Exit**. Abort and Exit are red, Hunt is the
  EXP yellow (#d2e700, dark text), all the others blue (the user).
  Drawn like the status bar's big buttons (face, a lighter top line, darker bottom lines, white bold text). Each is
  enabled by the program's kind and phase (with `record` running: Record, Rec stop, Exit); pressed, it stays down
  until the ack; no ack in 0.5 s -> "no answer". **Exit** sends `quit` (serve ends as on Ctrl+C: keys released, a
  running recording filed), waits up to 2 s for the heartbeat to stop, snaps the game back and closes.
- **The Character button** opens the character's file in Notepad - the path from the bot's header (the folder the bot
  runs from), without a bot the `--character`'s. Saving is all the user does: the bot reads it within about a second
  and the log says what changed. The button is orange while the file does not read
  (red is Abort's and Exit's). In local mode Notepad opens on the
  other monitor, at least 80 px from the game's picture, and **keeps the focus**: a running hunt pauses until the game is
  clicked again (it reads the file when it goes on). In card mode the hunt goes on while the file is edited.
- **Status:** the map, the character, the bot's phase, the mode, the run time, the tick's ms, the mobs tracked; and
  the bot's pulse - "bot ok" (heartbeat under 0.5 s old), "bot busy: <phase>", "bot not answering N s" (red), "no
  bot". No HP / MP / EXP bars (the user: "redundant and viewable from the game").
- **No goals tile** (the user: "remove the potion and other goals completely for now, to be added later"): the other
  goals' scoreboard (G, V, urge, urgent, the margin) joins the pool later; its drawing is in the second round.
- **Combat (tier 2):** this tick's options, on every tick - option, target, gain, secs, V, habit, u, p (p also a
  bar). **Three markers**, because they can differ (M2): "best V" (sets the goal's G) = a blue cell under that V, "top u" = an
  orange cell under that u, "drawn" = the yellow bar and the bold row (kept, greyed, with its age, until the next
  draw); the colours' key is one line under the table. Colours and not labels, because in 12,701 of the 12,883 choices
  of `utility_step2b1b_2` (98.6 %) one option holds all three, and a row had room for one label. A header line: the tick's state from the brain (deciding / in the air / in a
  swing / approach / wait), the context, rho, **what was played** (the acts sent) and "the drawn shot was not
  played" when so. Outside a decision tick u and p carry the label "if it chose now". Beside the table "Combat
  now": the goal's G, facing, the turn mark, the box, free at, the approach. One line "last shot: <option> at <target>, N s ago",
  since "wait" is the only option most of the time.
- **EXP:** an hour over the session, an hour over the last 5 minutes, the total.
- **Keyboard:** a plain keyboard without the number pad, no bindings on it; the keys the bot holds are lit (the
  Motor's sends, so it works with the keys going to another PC). A tap shorter than a repaint is lit for one repaint.
- **Keys:** right beside the keyboard, small: the presses one above the other, newest at the bottom - the key, how
  long it was held ("down" while it is).
- **Tick:** this tick's parts as one stacked bar against the 33.3 ms period with their numbers, and the last 300
  ticks with the late ones marked (a gap over 40 ms), their count and the longest.
- **Log:** the ring's lines (the bot's own and the brain's events), time in grey, wrapped, newest at the bottom, 5,000 kept, the wheel scrolls it.
- **Title:** a picture made once: NEUROMAPLE in Press Start 2P, the EXP yellow with black borders, over the banner's 8-bit map (9 platforms of Henesys Hunting
  Ground I, `title\maps\hg1_banner_rows_9p_s2586_nodrophide.txt`) (`tools\dash\title\`), in the palette's colours.

**Where they sit** (the user, rounds three to fourteen): the column, from the top - Title, Controls, Status, EXP, the
Tick; the bottom row from the left - Combat, the Keyboard (450x192, in the row's middle height) with the Keys to its right, the Log. Free
space is fine: nothing is stretched to fill the screen. Spacing "more or less even": the content starts 28 px from the
screen's edges, the column's gaps are equal to the eye (43 px), the bottom row's are 28 px (`arrange` in `mockup.py`).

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

### D5. The bot's boxes (step 5, right after the first version)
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

### D6. Card mode (the card-mode plan session; APPROVED 2026-12-20, the user: "all proposed decisions accepted")
The user plays the second PC's game by the picture in the hole (the user, 2026-12-20: "In the dashboard's hole"; today
the card's own 1920x1080 window on the FHD monitor), so the hole's picture must be as fresh as that window's. Only
the game's 1366x768 is shown (the user: "I want only the maplestory screen to be viewable in the dash hole").
Measured for this section (2026-12-20; tools `tools\dash\card\cut_cost*.py`, `paths_*.py`, `real_*.py`; outputs
`F:\dev\maple-corpus\work\dashboard-plan\card-first\cut_cost\`, `paths\`, `real\`):

| From a frame's arrival to the composed desktop (a 60-a-second source with the frame's number drawn in it, read off the FHD monitor by desktop duplication; 11,290 frames a row) | p50 / p99 / max ms | passed over |
|---|---|---|
| the card's own window (`view.Flip`), today | 2.82 / 5.23 / 13.3 | 0 |
| the dashboard as step 2 built it: BGR in the block, Qt paints it | 14.33 / 25.39 / 30.08; 7 % of the desktops held two frames (a tear) | 69 |
| the card's bytes in the block, drawn on the GPU in the dashboard's 60-a-second poll | 11.31 / 18.56 / 26.39 | 79 |
| the same, the dashboard woken by an event the owner sets | **2.26 / 5.58 / 11.57** | 0 |
| the owner's own window placed in the hole beside a masked dashboard | 2.06 / 5.47 / 16.85 (with a boxes overlay over it: p99 10) | 0 |

On the real card (`serve --card --observe` 300 s, `record --card` 180 s; each against the same program with its own
window, back to back; the game window at (551, 12), an odd column): the copy into the block 0.16 / 0.25 / 0.68 / 1.34
ms a frame (min / p50 / p99 / max, n 17,928); arrival -> the dashboard's Present returned 0.64 / 1.31 / 3.56 / 13.95
ms, 60.01 a second, 0 passed over, minute 5 as minute 1 (the own window: 0.39 / 1.15 / 3.47 / 13.07); the owner's
loop no worse (looks over 33.3 ms 163 against 363 with its own window, the card's missing frames 1 against 3 -
that run had the wrong character's profile, so its ticks are not a normal run's: G6a.4 measures it again); under
`record` 0 frames dropped in both, the picture 2.84 / 5.39 ms p50 / p99 because the copy ran after the video's tap.
CPU by `QueryProcessCycleTime` (`time.process_time`, G2.3's method, read 0.06 % where the cycles gave 31.7 %, and
26.2 % where they gave 21.8 %): the dashboard with the GPU picture and idle widgets 8.9-10.3 % of one core; with
step 2's replayer and no picture 9.7 %, with the Qt picture 21.8 %; the owner 148 % with the copy against 160 % with
its own window (`serve`), 17.8 against 26.9 % (`record`).

- **The owner** is whichever card program runs - `record --card`, `serve --card --observe`, later PLAN-motor M4's
  `serve --card` with the Motor - one at a time (the card opens once; the channel's one-writer mutex). In card mode
  it runs with `--no-view`: no window of its own (that window costs it 9-12 % of a core). The dashboard never opens
  the card (stop rule 5). Each owner opens the channel as `serve` and `record` do (D1).
- **The `frame` block in card mode carries the card's own bytes**, which amends D1's row for this mode: the game
  window's YUYV cut from the even column at or left of its x (768 x 1368 x 2 = 2,101,248 bytes; the block keeps its
  size, a word of its header says which form it holds, BGR stays the replayer's and local mode's), the card frame's
  number as its tick, the frame's ARRIVAL as its time, the window's place. Written by a tap on the card reader's
  thread - the FIRST tap, before `record`'s video - on every frame while a dashboard asks for frames; then a named
  event is set. The owner waits for nothing. Why not BGR: cv2's conversion costs 27-31 % of a core in the owner (its
  20 threads spin; one thread: 3-4 %, and the setting is the whole process', perception's too) and its colours are
  not the card model's (5-6 levels off on average); the model's own BGR costs 1.4 ms on the GPU or 69 ms on the CPU.
- **The picture widget in card mode** is a native child window of the board in the hole with a 1366x768 flip swap
  chain: `neuro/card/view.py`'s `Flip` and shader, given the texture's size and the column's parity; a thread woken
  by the event copies the cut under the seqlock and presents. Step 2's Qt `Picture` stays for the replayer and for
  the boxes (below). The game window not seen: the cut is the frame's top-right 1366x768 (where the user keeps the
  game's window on the second PC, 2026-12-20) and the Status says so. No fresh frame for 1 s: a plain face with the
  reason (no owner, the owner gone).
- **The boxes (step 5's card half)** are drawn by Qt on step 2's `Picture`, as D5 says for the frame of the same
  tick: the dashboard keeps the last 8 cuts by frame number, and with a layer on it shows the cut whose number the
  snapshot names, converted in its own process (0.16 ms), with that look's `draw` list - 30 pictures a second, older
  by the look's time, said on the layers' panel. With every layer off the hole is the fast picture again.
- **The buttons until PLAN-motor M4-M5** (no program presses a key in card mode). `serve --card --observe` (phase
  "observing", `about` says card): Flag, Character, Exit; Hunt, Stop, Mark, Mode, Abort, Record and Rec stop are
  dimmed. It publishes a snapshot a look - the Status, the Tick, the user's own keys as `neuro forward` writes them
  (the Keyboard and the Keys show the user's hand); Combat and EXP stay empty ("observing: no brain"). `record --card`
  (it records from its start): Rec stop and Exit, both end the recording and the program. With no owner running,
  Record starts `python -m neuro record --card --no-view` as the dashboard's child (D1's rule; the label
  `ui-recording`) and Rec stop ends it. Exit sends `quit`: with no window to close it is how an owner is ended,
  beside Ctrl+C.
- **When M4-M5 exist:** Hunt, Stop, Mark, Mode, Flag and Abort are offered as D1 and D4 say. They are then the bot's
  only controls - while the keys are forwarded this PC's F7-F10 reach no program here. F7's "the game is the focused
  window on this PC" is not asked in card mode: the dashboard gives no focus back (a click cannot touch the second
  PC), and Hunt is accepted or refused by M4's own guard ("the card's picture shows the game in its place"), the
  reason said in the log. Abort is D4 on the Arduino path alone.
- **One elevation** for the dashboard, the owner and `neuro forward`: a keyboard hook of a lower one sees no key
  while a higher one's window is in front, and the dashboard is in front whenever it was clicked (G6a.7).

## The steps
One executor session each, on branch `dashboard-build` off `utility-build` (the utility brain is not in `dev`), in
its own worktree; `utility-build` is merged in at each step's start. The bot's side stays small: `neuro/dash/
channel.py`, hook lines in `runner.py`, `hunt_utility.py`, `recorder.py`, and the log's new fields in `tiers.py` /
`combat.py`. Reports go under "Step reports" here.

| # | Step | Run as | Needs the game |
|---|---|---|---|
| 1 | The channel and the bot's side (`serve` and `record`): the four blocks, the hooks, the commands, the phases, the grown decision log, the keys, the events, the replayer | Opus, high | the last gate rows |
| 2 | The dashboard on the replayer: the fixed layout, the look, the nine widgets of D3, Record's own start of `neuro record` | Opus, high | G2.6 only |
| 3 | Local mode: the snap and its guard, the masked full-screen window, the focus given back, no popups; live | Opus, high | yes |
| 4 | The abort, both key paths | Opus, medium | no (a key hook) + one live check |
| 5 | The bot's boxes, both modes | Opus, high | yes |
| 6a | Card mode, the picture: the block's card form and its event, the owners' copy, the GPU picture widget (D6) | Opus, high | the card |
| 6b | Card mode, the programs: the channel's hooks in `record --card` and `serve --card --observe`, their buttons, Record's own start of `record --card` (D6) | Opus, high | the card |
| 7 | The edit mode: the settings button, unlocked tiles, delete, the pool of widgets | Opus, medium | no |
| 8 | Other screen sizes (nice to have) | Opus, medium | no |
| 9 | The heat map of the navigation graph - **only after PLAN-utility step 3 is closed** | planned then | - |

**The order (APPROVED 2026-12-20; card mode first, the user, 2026-12-19): 1, 2 (done) -> 6a ->
6b -> 5's card half -> 4 -> 7 -> 8 -> 9.** Step 3 and step 5's local half (the excluded overlay, G5.1, G5.3's overlay
and grab rows) are deferred with local mode.
- **The first version is steps 1, 2, 6a and 6b:** the dashboard in card mode on the user's own play - the picture
  they play by, `serve --card --observe` watched (the Status, the Tick, their own keys, the log, Flag) and `record
  --card` started and stopped by the button. It needs nothing of another plan: PLAN-card-perception is closed and
  its code is in `utility-build`.
- **Step 5's card half comes right after** (the user's "step right after" holds): the `draw` list of `serve --card
  --observe`'s looks (the tracked mobs, us and our facing, the floor) on the dashboard's copy (D6); its gates are
  G5.2, G5.3's `draw` row and G5.4's card row on a live observe. The target and the throw area are drawn when a
  brain runs in card mode (M4): the same list, no new step.
- **Step 4 waits for PLAN-motor M4** (the Motor on the second PC): until a bot presses keys in card mode Abort is
  dimmed there. It is then D4 with G4.1-G4.3 on the Arduino path; G4.2's SendInput row is local mode's, deferred.
  With it the bot's buttons in card mode are checked (Hunt, Stop, Mark, Mode: G1.4's list on M4's `serve`).
- Steps 7 and 8 do not depend on 4 or 5; 8 needs 7.

**Step 1 - gates.**
- G1.1 The channel's own tests (no game): 0 torn or repeated snapshots and frames in 60 s at 30 / 60 a second; the
  log ring loses 0 lines up to 1,000 behind and counts every lost one beyond; two commands written within one tick
  arrive in order; a bot restart reuses the blocks and the reader sees the new start number; a click 3 s old is
  skipped; the dashboard's heartbeat going stale stops the frame copies within 1.5 s; importing `neuro.runtime`
  imports no PySide6.
- G1.2 No decision changes: the arena gate and the open loop equal to the digit to the base's own - the base is
  `utility-build` 8d56e1e, the landing fix committed (f8bc50c): the open loop 418 / 442 / 311, the arena as
  PLAN-utility's "2b-1b, the forecast at the landing, the fix" measured it (`...\utility-plan\step2b1b\landing\arena\`),
  both run again on the base before the first change; the whole suite green (the brain and the hunt loop are
  touched). No `bot speed` row (the user, 2026-12-17): `bench.py` times brain v2, not the utility brain, so it cannot
  see this step - the cost is G1.3's, live. The line is still reported.
- G1.3 The cost, as a part of the tick (`timings.parts.publish`) in a live 10-minute hunt: no dashboard p50 <= 0.10
  ms, p99 <= 0.25 ms; frames wanted (a headless reader, 2 of the minutes) p50 <= 0.40 ms, p99 <= 0.80 ms; the late
  ticks' share and the Motor's `late` line no worse than a same-day 5 minutes without the publisher.
- G1.4 Every command from a headless client in a live serve - hunt, stop, record start / stop, mark, mode, abort,
  quit, flag - does what its key does (a flag: its line and its tick's field); ack in a hunt p99 <= 60 ms (n >= 30); the phases and "keys up" are right in every
  stretch M1 lists.
- G1.5 The replayer plays `utility_step2b1b_2` into the blocks at real time: a reader gets every tick once, in
  order. The tick record's growth is reported (expected about +12 %). G1.3's hunt is recorded with `--video` and replayed the
  same way: it has the new fields, so it is **step 2's run** (an older run shows empty places for them).
- G1.6 The new lines and fields are right, on G1.3's hunt: the cast, "no reaction" and potion events equal in number
  to the hunt's own end lines (`combat {...}`, `potions {...}`); the hits on us equal `threat_lib.hp_falls` on the
  finished run; the snapshots' key events equal `keys.jsonl`, every one once; the EXP figures equal `ExpMeter`'s.
- G1.7 A recording by the button in `serve` (in a hunt and between hunts) and in `neuro record`: filed in the bank
  with the label `ui-recording`; one by the key without it. `record` beside a running `serve`: no block written.
- G1.8 The character's file (a test copy, then once live): a saved level is taken in a hunt within 2 s and between
  hunts within 2 s, with a line naming the change; Keen Eyes one level up changes the throw's reach fact
  (`us.throw_px`) as the profile rule says; an unreadable file: its reason in the log, the last good one kept, F7
  refused, serve alive; the next recording's `session.json` holds the new text.

**Step 2 - gates** (on the replayer, no game, but for G2.6).
- G2.1 The board at 1920x1080 (QTest, offscreen): the fixed layout as the mock-up's; no tile over the hole or outside
  the L; no strip, X or grip; **0 top-level windows beside the board** after every button was clicked.
- G2.2 The widgets show the record: on 200 sampled ticks of G1.3's hunt, replayed, a test hook's dump of what
  Combat, Status, EXP and Tick show equals `ticks.jsonl` (0 mismatches, the three markers and "played" included);
  the Log's lines equal `log.txt`'s and the Keys' rows `keys.jsonl`'s, 0 lost, 0 repeated; every press lit its key.
- G2.3 Cost on a real screen, 10 minutes: the dashboard's process <= 10 % of one core at p50 without the picture
  and <= 15 % with it at 58 a second; whole-window paint p99 <= 5 ms.
- G2.4 Every colour of the theme is an entry of the palette file kept in `assets/dash/` with its source (a test);
  the font's licence file is beside the font; `StatusBar.img` is in the client export's script.
- G2.5 By the user's eye: the screen against the approved mock-up.
- G2.6 Record with nothing running, on the real game: one click -> a recording filed with `ui-recording` and the
  character given; click to recording started, reported (n >= 5); after Rec stop no child process is left; with a
  `serve` or a `record` running no child is started.
- G2.7 The Character button opens the running bot's own file, and the `--character`'s without a bot; the button turns
  orange on a bad file and back on a good one.

**Step 3 - gates.**
- G3.1 On the stand-in window (`tools\dash\window\standin.py`) with the REAL dashboard: **0 differing pixels** of
  the client, dxcam and mss - shown, every button clicked, the game in front, the dashboard in front, every button
  clicked again, 60 s of repainting; the taskbar covered; the stand-in the foreground window again <= 0.2 s after
  the release of each of 30 clicks, and before the command is written.
- G3.2 Live, a `serve` hunt of 10 minutes with the game snapped: the log says `1366x768 native (no resize)`; 30
  button clicks: the hunt goes on after each without the user touching the game, each pause reported (p50 / max),
  none over 2 s; Hunt and Record by the button accepted at the first click; one map change and back, one minimize and restore: where the client was after each,
  the re-snaps counted; the scene camera's and the tracker's numbers in the range of a same-day stretch without
  the dashboard. A Lie Detector and a device reset cannot be ordered: checked when one comes (an open item).
- G3.4 The Character button in a live hunt: Notepad on the other monitor, 0 differing pixels of the client while it is
  open; a save, a click on the game: the hunt goes on with the new value.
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

**Step 5, the card half - what is built now (the user's answers of 2026-12-24; `neuro play`; the local half - the overlay,
G5.1, G5.3's overlay and grab rows - stays deferred).**
- The layers: the mobs, us and our facing, the target, the throw area (the brain's own box at its forecast `x_cast`), the
  place the bot is heading for (off the screen: a mark at the edge on its side), the floor. In `observing` and `control` no
  brain decides: no target, throw area or heading.
- **The switches (the user, 2026-12-25; replaces "every layer is on but the floor"):** "One switch 'Overlay' that expands into
  all the switchable options, clicking it opens a drop down with the toggleable fields, turning them all off means overlay is
  off. default all off during hunt. It's a button between Rec Stop and Mark, the drop down opening is up towards Neuromaple
  logo, so it doesn't occlude other buttons. Color green but darker shade than hunt".
- The boxes are drawn on the newest picture and are cleared, not frozen, while the game window is not seen and when the
  snapshot is older than 0.2 s (D5).
- G5.2 200 sampled looks of a recorded hunt with a change of floor, replayed: every primitive drawn equals the record's.
- G5.3 The `draw` list's part of a look p99 <= 0.10 ms; the tick record's growth reported.
- G5.4 By the user's eye in a live hunt in `neuro play` (Neuralz, about 5 minutes): the boxes sit on the mobs; the lag from
  the look's frame to the boxes on the screen, p50 / p99, reported.
- G5.5 (the manager's, 2026-12-24) The picture is not slower for its boxes: G6a.3's meter with every layer on against every
  layer off, the same day - arrival to the desktop p50 no more than +0.5 ms, p99 +1 ms, no more frames passed over.
- G5.6 No decision changed against `movement-build`'s commit that was merged in (G1.2's method); the dashboard's, the
  channel's, the card's and the utility brain's tests green.

**Step 6a - gates (APPROVED 2026-12-20)** (the MS2130; the second PC's game windowed 1366x768, chat minimized; every
CPU figure by `QueryProcessCycleTime`, as `tools\dash\card\paths_run.py` takes it; the limits are set from D6's
measured rows).
- G6a.1 The channel (tests, no card): the card form - 0 torn or repeated frames in 60 s at 60 a second with the
  reader in another process; the form's word, the frame's number, its arrival and the window's place arrive as
  written; a BGR writer (the replayer) still shows through the same block; the event wakes the reader; the copies
  stop within 1.5 s of the dashboard's last beat, and the owner's copy takes no longer with a hung dashboard.
- G6a.2 The picture is the card window's (no card, a recorded card frame, the window at an even and at an odd
  column): the hole's pixels grabbed off the screen against `view.Flip`'s own window of the same frame - 0 differing.
- G6a.3 The delay to the screen (the synthetic source and the desktop meter of `paths_*.py`, 3 minutes): 60 pictures
  a second, 0 passed over; arrival -> the composed desktop p50 <= 4 ms, p99 <= 8 ms (measured 2.26 / 5.58), minute 3
  within 1 ms of minute 1.
- G6a.4 On the card, `serve --card --observe --no-view --character <the one on screen>` with the dashboard, 10
  minutes of the user's play, and the same day 10 minutes with its own window and no dashboard: arrival -> Present
  returned p50 <= 2.5 ms, p99 <= 6 ms (measured 1.31 / 3.56); >= 59.9 pictures a second, <= 0.1 % passed over;
  minute 10 within 1 ms of minute 1; the copy p99 <= 1.0 ms (0.68). The owner's loop against the own-window run: the
  tick's p99 <= its + 2 ms, the looks over 33.3 ms <= its share + 0.5 point, the card's missing frames during the
  looks <= its + 3.
- G6a.5 `record --card --no-view` with the dashboard, 5 minutes: 0 frames dropped by the video, 0 missing on the
  card's beat, the read-back check as `record`'s own; the picture's rows as G6a.4 (measured with the copy after the
  video's tap: 2.84 / 5.39; it goes first).
- G6a.6 CPU: the dashboard with the picture and idle widgets <= 12 % of one core (8.9-10.3); the owner with the copy
  <= the same program's with its own window.
- G6a.7 The user's play, 2 minutes by the hole's picture with the dashboard the window in front, the keys through
  `neuro forward`: its count of refused keys 0, no key typed into this PC, and the user's word against the card's
  own window. Reported beside it, not gated: `tools\hw\delay.py keys` through the hole and through the card's
  window, back to back (PLAN-second-pc P4's method).
- G6a.8 The game window dragged on the second PC to the other column parity, covered, uncovered: the picture right
  again <= 0.5 s after the hotkey bar is seen (no shifted column: G6a.2's check on a grab); not seen -> the corner's
  cut and the Status' words. The owner killed: the hole says so within 1 s; started again: the picture is back
  without a restart of the dashboard.

**Step 6b - gates (APPROVED 2026-12-20).**
- G6b.1 The owners' side (tests on a fake source, `frames=`): the program, the phase and `about` right in every
  stretch of both programs (waiting for the game window, the map asked, observing, the siren; recording, ending);
  `quit` ends `serve --card --observe` as the closing of its window does (the run's files closed, `numbers.json`
  written) and `record --card` with its video closed; `rec_stop` the same for `record`; `flag`: its line and the
  look's field; every other command dropped with its line. The channel taken by another program: the owner says so
  and runs without it.
- G6b.2 The buttons offered (QTest): D6's list for each program and phase, and with no owner.
- G6b.3 The widgets show the record, on a live `serve --card --observe` of 10 minutes with G2.2's dump hook on: on
  200 sampled looks the Status' and the Tick's dump equals `ticks.jsonl`; the Log's lines equal `log.txt`'s; the
  Keys' rows equal `keys.jsonl`'s, 0 lost, 0 repeated, every press lit its key.
- G6b.4 Record with no owner running, on the card: one click -> a recording in the bank's `card\` folder with
  `ui-recording` in its `session.json`; click to the first recorded frame, reported (n >= 5); after Rec stop no
  child is left and the card is free (the next click records again); with an owner running no child is started.
- G6b.5 The cost: the channel's part of a look (`parts.publish`) p50 <= 0.10 ms, p99 <= 0.25 ms (G1.3's); the looks
  over 33.3 ms <= the share of the same day's 5 minutes with `--no-dash` + 0.5 point; the dashboard on that live run
  <= 20 % of one core (measured apart: 9.7 the widgets, 8.9 the picture).
- G6b.6 By the user's eye: an observe session and a recording run from the dashboard alone.

**Step 7 - gates** (QTest, offscreen, 1920x1080; then by the user's eye). The gear opens and closes the edit mode;
outside it nothing can be moved. In it: every drag, swap, resize, delete and add from the pool as aimed; no tile ever
over the hole or outside the L; 0 top-level windows beside the board at every step of every drag and with the pool
open; save / restore identical (hidden tiles, a widget the file does not know). On the stand-in: 0 differing pixels
while a tile is dragged along the hole's border.

**Step 8 - gates.** The presets at 2560x1440, 3440x1440, 3840x2160 by the user's eye, step 7's checks at each; a
layout saved at a larger size and opened at a smaller one is cut to fit when every tile keeps its minimum size, else
the preset.

**Step 9.** A tile that draws the map's graph (43-59 nodes, 167-248 node pairs on the two farming maps:
`data\graph_stats.json`) with nodes and edges coloured by the score PLAN-utility step 3 gives them, from the
snapshot. Its session starts by reading what step 3 logs; its gates are written then (the colours equal the
record's on sampled ticks; the paint's cost; the user's eye).

**Step 10 - the card hunt's seam and the Control button (the user, 2026-12-20; PLAN-card-hunt, "For the dashboard's
manager"; Opus, medium; no game).** Builds: `control` appended to `channel.KINDS` (argument `on` / `off`, empty = switch)
and to `channel.PHASES`; the dashboard reads `about`'s `keys` (`bot` / `user` / `pc1`) and `hunts`; with `hunts` true it
offers Hunt, Stop, Mark, Mode, Flag, Control, Character and Exit by the phase, Record and Rec stop dimmed; the Control
button where Abort was, in the theme's orange, down and lit while `keys` is `user`, sending `control` with an empty
argument; the Abort button gone from the board in every mode; in the phase `control` Combat and EXP say that the user
plays; a hunt's snapshot with `timings.arrival`, `L` and `age_ms` is shown as the host's (the Status shows L).
- G10.1 Tests: the old names keep their numbers (a header and a command written by step 6b's code read the same) and a
  run recorded before this step replays as before; QTest - the offers for each program, phase and `about` (step 6b's
  lists unchanged but for Abort), no Abort button on the board, one click on Control = one `control` command with an
  empty argument, lit on `user` and not on `bot` / `pc1`, 0 top-level windows beside the board; the suite's dashboard
  and channel tests green.
- G10.2 By the user's eye on the real board with a stand-in owner (a script that publishes `about` with `hunts` and
  switches `keys` at each `control` it reads): the button's place, its orange beside the Character button's bad-file
  orange, its lit state. The real program's rows are PLAN-card-hunt's G2 and G3.

**Step 11 - the hole holds the game window; the scene camera comes back (proposed 2026-12-21 by the manager for the
user's two bugs, "Reported by the user, 2026-12-21"; the user the same day: "give prompt for 1 and 2" - taken as its
go-ahead, part B's perception change with it; Opus, high; first in the order).** It runs in
`.claude/worktrees/card-hunt-build` (the card hunt's code is only there until that branch is merged into
`utility-build`), one session at a time in that folder. Part B changes perception, which "What this plan does NOT do"
rules out: it is in this step on the user's bug report and needs their OK with the step.
- **Part A, the hold.** The window finder keeps its last found place and says apart whether the bar is seen NOW. The
  hole and the cut use the held place; the corner cut stays only for before the first find. A window found at another
  place replaces the held one. Perception and the hunt's guard read "seen now" and behave as today (what a hunt does
  while the window is not seen is the user's open question, "Questions for the user", 3).
- **Part B, the camera.** After a loss the scene camera is found again wherever the game's camera now is on the same
  map (the seed: the executor's design, measured first).
- **G11.1 (A):** tests on a fake source - found, lost, found at the same and at another place; and the user's recording
  (`record --card`: Esc, a game window, the Cash Shop, a portal out and back) replayed: after the first find 0 frames
  where the hole's place is not the window's; a moved window followed <= 0.5 s after its bar is seen (G6a.8's line);
  the looks and the guard's stops equal to today's on that recording.
- **G11.2 (B):** test first on `20261118_232410_1#11` (today: 22 s blind after a 6.4 s hole) and on a spliced case as
  `123550_card_4`'s (a loss, the camera 700 px away at its end): back <= 2 s after the picture is back (a map entry
  takes ~1 s today; the figure reported with its spread); on the user's recording back <= 2 s after each loss;
  `tools/perc/replay/gate.py`: the same tracks before and after; the whole suite; the `bot speed` line not moved.
- **Its prompt:** "You are the executor of PLAN-dashboard.md step 11 (the plan's live copy: `dashboard-build`; read its
  status block, 'Reported by the user, 2026-12-21' whole, and step 11 with G11.1-G11.2). Work in
  `.claude/worktrees/card-hunt-build`; `git status` first - another session may have just worked there. Test first, part
  A then part B, a commit each, pushed when its gate is green. The recording is in the bank's `card\` folder (the
  manager names it). Read `neuro/card/source.py` (`Window`), `share.py`, `live.py`, `hunt.py`, `motor_card.py`'s guard
  and the dashboard's picture widget for A; `neuro/scene.py` (`SceneCamera`, `locate`), `perception/perceiver.py`
  around the seed and `perception/world.py`'s `cam` for B. Stop with numbers when a gate row fails: no workaround. Do
  not change what the guard or the loops do while the window is not seen. Write the step's report into
  PLAN-dashboard.md on `dashboard-build` (that file alone), under 'Step reports'."

**Step 12 - the channel is the bot's alone, and the picture's buttons do not wait for the bot (the user, 2026-12-28; the fix
session's prompt given on their "ok proceed"; Opus, high; before step 5's live run).** "Reported by the user, 2026-12-28".
- **A. No test on the real channel:** `test_profile.py`'s `record` start gets a stand-in; a guard in `tests/conftest.py` makes
  any test that takes a name of `channel.PREFIX` fail with its own name. A commit of its own: it goes to `movement-build` first.
- **B. A refused channel is said:** the bot program started by `neuro play` and refused the channel ends at once, before it
  opens the card or the board, naming the process that holds it; the hole and the log show that, not "is starting".
- **C. PC View and Control do not wait for the bot:** offered as soon as the card and the board are open, and through the
  loading, "asking the map" and the warm-up looks. Both stay the bot program's (it holds the card and the board): with no such
  program they stay dimmed, and the hole says why.
- **G12.1** The guard proved: with A's stand-in taken out the test fails by its name; the whole suite green, in parallel parts.
- **G12.2** A stand-in process holds the channel: `neuro play` shows its number and command within 2 s of the start, the card
  and the board are free, and Start works once the holder is gone.
- **G12.3** Tests on the fake card, no game window in it: from the card's opening through the map's loading and warm-up, no
  stretch in which the two buttons are not offered or a click waits over 0.3 s; how long each stretch is today is measured first.
- **G12.4** By the user, on the second PC's sign-in screen: the picture, PC View, Control on and off, with no game running.

## Stop rules
1. A differing pixel in the game's client from anything of ours (G3.1, G5.1): stop with the picture of it.
2. The publisher over its cost gate, or the late ticks' share worse with it: stop with the numbers. No thread, no
   socket and no second process is added to the bot as a way around.
3. A decision changed by the log's new fields (G1.2): stop.
4. A key left down after an abort, or the game's window not restored exactly, in any test: stop.
5. The dashboard never opens the card, the board's COM port or the game's process, and sends the game nothing -
   except the key-ups of D4's kill path on the SendInput path.
6. Nothing is drawn over the real game window but the excluded overlay, and that only with the affinity read back.
7. A click on the dashboard after which the game does not get its focus back by itself (G3.1, G3.2): stop.
8. No workaround for a missed gate: it is a finding, written down as it is.
9. One live test at a time; before a live run say "hands off the Claude window" (typing there takes the game's
   focus and pauses the bot).
10. Step 9 does not start before PLAN-utility step 3 is closed by the user.

## What this plan does NOT do
- No live map (PLAN-livemap.md). No card reader in `neuro/` and no change to perception. No mouse.
- The dashboard does not start the bot (it attaches to a running `serve`; only `neuro record` is started by it); a "start bot" button with a saved
  command line is easy to add later.
- No new reader and no new counter for the rates (the user: "no perception changes"): no kills, no level percentage,
  no mesos, no hits a kill - to rethink after the first version, from M9.
- No text entry (so no note field); no settings editor of our own (the character's file opens in Notepad); no second dashboard at once (one writer of the commands).
- No faster release after a kill on the Arduino path (opening the port and sending the release command after the
  bot is dead would save about half a second: an option, not planned).

## Widget candidates (asked 2026-12-15; b, c, h, i are in the first version, a after the first release, the rest no)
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

**a, "why no shot", is a possibility after the first release** (the user, 2026-12-15: "let's drop it from the plan and
add it as p2 possiblity after initial release"). Its reasons and cost are measured (M10); it needs step 5's boxes. The
table's row a predates M10: "no MP" and "other floor" are not reasons the brain has.

## The user's answers (2026-12-15)
1. **The title's map:** "start with just our original 8 bit drawing" - the session banner's (the drawing pasted is
   `hg1_banner_rows_9p_s2586_nodrophide.txt`, the same character for character).
2. **The font:** "lets start with press start 2p in exp yellow inside, black borders / hg1 banner rows 9p logo below".
   Drawn so in the mock-up: the fill #d2e700 (the EXP gauge's left end), the border #000000.
3. **The boxes:** "step right after".
4. **The taskbar:** "fullscreen, taskbar hidden. loss of focus focus on maple when running on host is approved, it's a
   non issue with capture card right?" - right: D2, card mode's window.
5. **The log:** "add brain events".
6. **The widgets:** the choice under the candidates' table, then: the rates "lets just add the existing tracked exp per
   hour and total exp only, no readers or perception changes at first stage", "lets drop the hud reader for now"; the
   key log "just a scrolling log of the keys one above the other"; the keyboard "no need to show the bindings just a
   plain keyboard that reflects the presses"; the record button "record through both serve and neuro record, add the
   generic label ui-recording for now"; the split "lets drop why no shot for now, drop the rates that require
   perception changes and start with what we have".
7. **The mock-up:** "Good work with the mockup, I like it. One requested change is to remove the widget window borders
   (that have X), make them borderless and add a settings button on the bottom right to edit the widgets - edit mode
   widgets are unlocked, deletable and you can choose which widgets from a pool of available widgets - this doesn't
   have to be present at the first prototype and can be done at a later step".

   The third round's words: "remoe the hp/mp/exp bar it's redundant and viewable from the game"; "lets remove the
   potion and other goals completely for now, to be added later start with only combat utility tracking"; "pressed
   keys scroll should be adjacent (to the right) of the keyboard itself, and smaller"; "bottom right is the bot log,
   next to it the combat scoreboard, and then ticks"; "you don't have to fully fill the screen, its okay to leave some
   white space if there aren't enough widgets at the moment". The fourth round's: "completely remove the black lines
   between widgets, more or less even spacing between widgets". -> `mockup14_1920x1080.png`.
   The fifth round's: "a button to edit the live character file ... manually opens the json file with notepad to be
   edited, it should be with the other buttons, after saving serve is updated"; "abort and exit should be the bottom
   right buttons in the buttons bar". The sixth's: "change button colors: abort, exit red - the rest blue"; the seventh's: "hunt in exp yellow"; the eighth's: "add a black border just around the game window itself"; the ninth's: "switch keyboard and tick locations"; the tenth's: "switch between keyboard and combat scoreboard"; the eleventh's: "enlarge the keyboard a little bit at the expense of the scoreboard, and center it on the y axis"; the twelfth's: "add a grey shadow along the borders of the white part, similarly to the bottom of each hotkey key", "change the black border along the game to match it too"; the thirteenth's: "do the raised look", and on the markers as colours: "I accept your suggestion"; the fourteenth's: "doesn't look raised enough, can you make it look slightly more raised?". -> `mockup14_1920x1080.png`.
8. **Record with neither program running:** "start neuro record and record" (D1).

## Session prompts
Each is pasted as it is. Every executor: follow the step's gates exactly, stop with numbers when one fails, no
workaround; new measurements of 3 calls or more go to a subagent; end with the `handoff` skill.

**Step 1.** "You are the executor of PLAN-dashboard.md step 1 (the channel and the bot's side). Read the plan's
'Measured' M1-M2, M8-M9 and 'The design' D1 and D4 first, then the prototypes `tools\dash\pub\` and their outputs. Work on
branch `dashboard-build`, worktree `C:\Users\Yoav\dev\neuro\.claude\worktrees\dashboard-build` (made by the plan
manager off `utility-build` 8d56e1e, the landing fix committed; `assets\scene` linked in; no upstream - push with
`git push -u origin dashboard-build`; the main folder's `.venv`); merge
`dashboard-plan` into it first (this plan, the prototypes `tools\dash\`; docs and tools only). Before the first change
run the arena gate and the open loop on that base: G1.2's reference. Build
`neuro/dash/channel.py` from the prototype (the four blocks; one writer a block; the ack, heartbeat, process id,
phase and 'keys up' in `state`'s header; the command ring; frames copied only when wanted; a restarted bot reuses
the blocks; `serve` and `record` both, the header naming the program), the hooks M1 names (`serve`, `until`, `hunt_utility.py` beside `rec.tick`, `Recorder.say`, serve's
`say`), a `Hotkeys` subclass for the commands, `flag`, `abort` and `quit`, the label
`ui-recording`, the Motor's key events, ExpMeter's figures, the character file's re-read in and between hunts (D1), the brain's events as log lines, the phases around every stretch that does not
poll, a poll inside the Lie Detector clip's loop; in `tiers.py` / `combat.py` the log's new fields (D1); the
publisher's time as `timings.parts.publish`; `tools\dash\replay.py`. Test first. Gates G1.1-G1.8; G1.3, G1.4 and G1.6-G1.8
are live with the user - ask for the game when the rest is green. Stop rules 2, 3, 8, 9."

**Step 2.** "You are the executor of PLAN-dashboard.md step 2 (the dashboard on the replayer). Read M3-M6, D2 and
D3, look at the approved mock-up (`F:\dev\maple-corpus\work\dashboard-plan\mock\`) and the prototypes
`tools\dash\layout\` (`mockup.py` first - `mockup14_1920x1080.png` is the reference - `proto_grid.py`, `widgets.py`,
`theme.json`). Add PySide6 to `requirements.txt`
and install it. Build `neuro/dash/`: the board, the theme (the palette file with its sources into `assets/dash/`,
the chosen font with its licence file, the title's picture), D3's nine widgets in the mock-up's fixed layout
(borderless, no edit mode: step 7's), and `python -m neuro dash --mode card | local | window` (`window` = a plain window for development). Every
widget reads only the blocks; develop and gate on `tools\dash\replay.py` with the hunt of step 1's
gate G1.3 (its folder: step 1's report). Add
`StatusBar.img` to the client export's script. Build Record's start of `neuro record` (D1) and the Character button (D3). Gates G2.1-G2.7; G2.6 needs the game; for G2.5 show the user a grab of the real screen
beside the mock-up. Stop rules 5, 8."

*The manager's additions to step 2 (2026-12-19), given with the prompt:* the worktree `.claude/worktrees/dashboard-build`
(python: the main folder's `.venv`; `git status` first, not clean: stop); merge `utility-build` in first if it has moved
since 54891fc (2026-12-19: only plan files moved); read "Step 1" and "Step 1, merged into `utility-build`" too; PySide6
pinned at 6.12.1 (the prototypes' version), installed into the main `.venv` (shared: it only adds a package); card mode comes first and local mode is deferred (the user, 2026-12-19), so the picture source and the window's mode stay apart from the widgets and the
board, and no snap, guard or focus handling is built (step 3's); step 2's run is `runs\v2\dash_g1\20261218_182251_1`;
test first; G2.6 live: "hands off the Claude window" first; commit and push on green; at the end the `handoff` skill
(the step's state into this plan, not HANDOFF.md).

**Step 3.** "You are the executor of PLAN-dashboard.md step 3 (local mode). Read M3, D2's 'Local mode's window' and
'The snap', and the prototypes `tools\dash\window\` (`snapguard.py`, `snapowner.py`, `q1_share.py`, `standin.py`)
and `tools\dash\snap_game.py`. Build the snap and its guard, the masked full-screen window over the
taskbar, the foreground given back to the game before the command is written, the no-popup rule with its filter, the once-a-second check of the game's client. Run elevated.
G3.1 on the stand-in first; only when it is 0 ask the user for the live run of G3.2-G3.4 (say before it: hands
off the Claude window; the dashboard is started before F7). Stop rules 1, 4, 6, 7, 8, 9."

**Step 4.** "You are the executor of PLAN-dashboard.md step 4 (the abort). Read D4 and M1's list of where the bot
does not poll. Build the dashboard's side: the 0.5 s wait, 'abort queued' in a keys-up phase, the kill by the
header's process id on no answer or on a second press, the key-ups by SendInput on that path. Measure with the
recorder's KeyLogger on a held key, the bot suspended to play a hang; both key paths. Gates G4.1-G4.3. Stop rules
4, 5, 8."

**Step 5, the card half** (written again 2026-12-24; the local half gets its own when local mode comes). "You are the
executor of PLAN-dashboard.md step 5, the card half: the bot's boxes on the picture in `neuro play`. Work in
`.claude/worktrees/dashboard-build` (branch `dashboard-build`, the plan's home). Read the status block, 'Decisions in force',
D5, D6's picture part, and 'Step 5, the card half' with gates G5.2-G5.6; not the plan whole. First `git fetch` and merge
`origin/movement-build` in (a test merge had no conflict on 2026-12-24); note its commit, it is G5.6's base, and run G1.2's two
tools on it before your first change. Two other sessions work in `movement-build` and `rest-build`; the second has uncommitted
edits in `neuro/card/hunt.py`, `neuro/card/live.py` and `neuro/runtime/hunt_utility.py`. So the bot's side is a new file in
`neuro/dash/` and as few hook lines in those three as it takes; never touch the other worktrees.
What was seen on 2026-12-24 (check it): the snapshot is made in `neuro/dash/link.py` (`snapshot`, `look_snapshot`) from the
same values as the tick record - keep that, a finished run must replay the same boxes. The record's `timings.track` has us,
`x_cast` and the mobs' map places, `obs.scene_cam` the camera, the chosen option its target's id, and Combat's `terms.where`
the picked place; no sprite box, no throw box and no floor extent was seen in it. The hole is a native child window drawn by
the GPU on its own thread (`neuro/dash/hole.py`, `Presenter`), which Qt cannot paint over: the boxes go into that pass, and
the picture never waits for them. `tools/dash/replay.py` plays a run in; the hunt
`.claude\worktrees\movement-build\runs\card_hunt\20261224_172032_card_hunt_2` (read only) has the new brain's fields.
Before you build the switches, show the user a picture of the board with their place on it. The boxes' colours come from the
board's palette file. Test first. G5.2, G5.3, G5.5 and G5.6 come before the live run. G5.4 needs the user, the capture card and
the second PC, which the other sessions use too: ask the user for the moment, and say 'hands off the Claude window'. One GPU
job at a time while you measure speed. A gate missed: stop with the numbers, no workaround (stop rules 2, 3, 5, 8, 9). Commit and push on
`dashboard-build`; the merge into `movement-build` is the manager's. The report goes under 'Step reports'."

**Step 6a.** "You are the executor of PLAN-dashboard.md step 6a (card mode, the picture). Read
the status block, 'Decisions in force', D1's table, D2's 'Card mode's window', D6 and step 6a's gates; then
`neuro/card/source.py`, `view.py`, `record.py`, `live.py`, `neuro/dash/channel.py`, `board.py`, `app.py`, and the
prototypes that were measured: `tools\dash\card\paths_common.py` (`CutFlip`, `RawBlock`, the synthetic source, the
desktop meter), `paths_dash.py`, `real_owner.py`, `real_dash.py` (their numbers: D6). Worktree
`.claude/worktrees/dashboard-build`, the main folder's `.venv`; `git status` first; merge `utility-build` in. Build,
test first: the `frame` block's card form and its event in `channel.py`; the owners' copy as the card reader's first
tap, in a file of `neuro/card/` both `record --card` and `serve --card --observe` use, with the channel opened and
polled there (the header, the heartbeat, 'frames wanted' - the log, the commands and the snapshot are step 6b's);
`view.Flip` given the texture's size and the column's parity; the dashboard's picture in card mode as a native child
window presented from a thread the event wakes, step 2's `Picture` kept for a BGR block; the corner's cut when the
game window is not seen, the plain face when no frame comes. Nothing else of `neuro/card/` changes: no line of
perception. G6a.1-G6a.3 need no card. Before G6a.4-G6a.8 ask the user that nothing holds the card, that the second
PC shows the game on a map, chat minimized, which character is on screen, and that the dashboard, the owner and
`neuro forward` run at one elevation; one owner of the card at a time. Stop rules 5, 8, 9."

**Step 6b.** "You are the executor of PLAN-dashboard.md step 6b (card mode, the programs).
Read the status block, 'Decisions in force', D1, D3's Controls, D6, 'Step 2' and step 6a's report under 'Step
reports', and step 6b's gates; then `neuro/dash/link.py`, `app.py`, `neuro/card/live.py`, `record.py`, `keys.py` and
how `runner.py` and `runtime/record.py` use the link. Same worktree; merge `utility-build` in. Build, test first:
the link in `serve --card --observe` (the phases, `about` with the card and the window's place, every `say` line, a
snapshot a look with the user's forwarded keys in the Motor's form, `flag`, `quit`) and in `record --card` (the
phase, the log, `rec_stop`, `quit`); the dashboard's offers for both and with no owner; Record's own start of
`record --card --no-view` in card mode with the label `ui-recording`; Combat's and EXP's words when no brain runs.
G6b.1 and G6b.2 need no card; for the rest ask the user as step 6a does. Stop rules 2, 5, 8, 9."

**Step 7.** "You are the executor of PLAN-dashboard.md step 7 (the edit mode). Read M3-M4, D2's board and
`tools\dash\layout\proto_grid.py` (drag, snap, swap, save / restore are in it). Build the settings button, the edit
mode and the pool of widgets. The gates of step 7. Stop rules 1, 8."

**Step 8.** "You are the executor of PLAN-dashboard.md step 8 (other screen sizes): the presets and the cut-to-fit
rule; its gates."

**Step 12.** "You are the executor of PLAN-dashboard.md step 12. Work in `.claude/worktrees/dashboard-build` (the plan's home).
Read the status block, 'Decisions in force', 'Reported by the user, 2026-12-28' and step 12 with G12.1-G12.4; not the plan whole.
First `git fetch` and merge `origin/movement-build` in (over 400 commits; the user's bot runs from there). On 2026-12-28 the
one conflict was an import line of `neuro/runtime/hunt_utility.py`: keep `drawing_of` and that branch's shorter `tiers` import;
another conflict in the brain or the simulator: stop and say so. After it, step 5's G5.6 on the new base. Part A first, a commit of its own on top of `origin/movement-build` alone if it
applies there (branch `dash-test-channel`, pushed), so that branch can take it before the rest. Then B, then C, each test first.
Code: `neuro/dash/channel.py` (`owner`, `Taken`, the header's pid), `link.py` (`open_link`), `neuro/card/live.py`
(`serve_card`'s start, `Panel`), `neuro/dash/app.py` (`face_reason`, `offered`, `POLLED`, `programcare`). For C measure first how
long each stretch without a poll lasts. The board's keys are handled by one thread today: if C needs a second thread to touch the
board, stop and put the design to the user. Never end a process you did not start; before a long test run look for a running
`neuro play` and wait for it. A gate missed: stop with the numbers. G12.4 needs the user: ask for the moment. Commit and push on
`dashboard-build`; the report goes under 'Step reports'."

**The plan manager** (Opus, medium), beside the executors from the review to the last step: CLAUDE.md, "Working with
the user".

**Step 10.** "You are the executor of PLAN-dashboard.md step 10 (the card hunt's seam and the Control button). Read the
status block, 'Decisions in force', D1's commands and phases, D3's Controls, D6's buttons, step 10's paragraph and gates
in 'The steps', `docs/plans/dashboard/step-6b.md`, and in PLAN-card-hunt.md its 'Decisions in force' (Control), C2-C4
and 'For the dashboard's manager'; then `neuro/dash/channel.py`, `link.py`, `app.py`, `board.py`, `widgets.py`,
`tools/dash/client.py` and `tests/test_dash_board.py`. Worktree `.claude/worktrees/dashboard-build`, the main folder's
`.venv`; `git status` first; merge `utility-build` in. Test first. Change nothing under `neuro/card/` and nothing of
the bot's side beyond the two appended names. Every colour is an entry of the palette (G2.4's test). Stop rules 5, 8."

## Step reports

### Step 1 (2026-12-17..19): DONE on `dashboard-build`, every gate MET (G1.3's late ticks: met on the user's word)
Filed 2026-12-20: moved word for word to `docs/plans/dashboard/step-1.md` (65 lines, sha256 54033bbc950a).
G1.1-G1.6 MET (G1.3's late ticks on the user's word). The publisher costs 0.03-0.04 ms of the brain's tick.

### Step 1, merged into `utility-build` (2026-12-19, the plan manager; the user: "merge now")
Filed 2026-12-20: moved word for word to `docs/plans/dashboard/step-1-merge.md` (23 lines, sha256 0105300196e2).

### Step 2 (2026-12-19..20): DONE on `dashboard-build`; G2.3 missed on two rows, accepted as measured by the user
Filed 2026-12-20: moved word for word to `docs/plans/dashboard/step-2.md` (52 lines, sha256 f4cf4ccd156d).
G2.3 MISSED on two rows, accepted as measured: the Qt picture 22.5 % of one core at 57 pictures a second (<= 15), the paint's p99 over 5 ms; G2.6 with n 4 on the user's word; the rest MET. Its two findings are not to be fixed (the user).

### Step 6a (2026-12-20): DONE on `dashboard-build` (c7a2cec + the gate tools); G6a.3 missed on two rows, accepted as measured by the user
Filed 2026-12-20: moved word for word to `docs/plans/dashboard/step-6a.md` (68 lines, sha256 64e54a7a24d7).
G6a.3 MISSED on two rows, "accepted": 2.32 / 8.12 ms p50 / p99 to the screen (<= 4 / 8), 3 frames passed over (0); G6a.4's tick p99 accepted as met; the rest MET. Open from it: windows of the main monitor over the FHD monitor's right edge shade the hole and raise the desktop's update rate; the hole's face comes after 0.8 s (D6: 1 s).

### Step 6b (2026-12-20): DONE on `dashboard-build` (623c3c5 + the gate tool), every gate MET
Filed 2026-12-20: moved word for word to `docs/plans/dashboard/step-6b.md` (57 lines, sha256 072d99518eb9).
Every gate MET: 200 of 200 looks equal to the record, 1,198 of 1,198 keys, Record's click to the first frame 0.62-0.69 s (n 5), `parts.publish` 0.043 / 0.061 ms p50 / p99, the dashboard 14.3 % of one core. Found, not fixed: the scene camera never came back after the game window moved to the other column parity (PLAN-card-perception's code; 280 s of a run); the heartbeat in card mode is the reader thread's, so a hung loop still reads "bot ok"; `--seconds` counts looks on a known map only.

### Step 10 (2026-12-20): DONE on `dashboard-build` (7fbad78), every gate MET
Filed 2026-12-20: moved word for word to `docs/plans/dashboard/step-10.md` (26 lines, sha256 ca786444d5d7).
G10.1 and G10.2 MET (the user: "Bravo G10.2 full pass"): 88 tests, older runs replay equal (17,648 of 17,648 and 18,001 of 18,001 snapshots). Control sits at Abort's place; no Abort button in any mode. For PLAN-card-hunt step 2: the dashboard reads `L` (seconds) and `age_ms` at the snapshot's top level.

### Step 11 (2026-12-21..22): DONE on `card-hunt-build` (a6a4e58, 0052ac5, 29ddbc7, 581af2d; pushed); G11.2 MET, G11.1 missed on one row, accepted as measured by the user ("accept", 2026-12-22)
Filed 2026-12-24: moved word for word to `docs/plans/dashboard/step-11.md` (36 lines, sha256 25b3f9d01da6).
G11.2 MET (48 of 48 spliced losses back, 0.00 / 0.03 / 1.00 s min / p50 / max; before: 0 of 48). G11.1 MISSED on one row, accepted: 58 of 15,396
frames with the hole off the window (51 in a drag, 7 below). Found, not fixed: the quickslot panel collapsed or expanded is taken for a moved
window (the hole 20 px off for 0.75 s).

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

## Questions for the user
**2. A hung bot (not asked yet):** with the Abort button gone the board has Stop, Control and Exit, and none of them
kills a bot that does not answer; in card mode the heartbeat is the reader thread's, so a hung loop still reads "bot ok"
(step 6b's finding 2). Whether Exit, or a second press of Stop, should kill a bot that gives no ack - the user's word.
**3. A hunt while the game window is not seen (asked 2026-12-21, not answered):** today the guard ends the hunt after
0.5-0.75 s without the hotkey bar - a menu, the Cash Shop, a portal's fade - also under Control, where the user's own
rule is "when toggled off the bot resumes play if it was active" (hunt `151649` was ended so at 135.6 s). The manager
recommends: every key up and the hunt PAUSED while the window is not seen, going on when it is seen again; never ended
by it under Control. It is PLAN-card-hunt's guard: on a yes it is a note to that plan's manager.

## Reported by the user, 2026-12-21 (live, the card hunt's program with the dashboard; "2 bugs that are actually breaking")
1. **The hole loses the game window.** "Any menu opened in the game (even pressing esc) breaks the scene camera and then
   the game snaps back to it's original location on pc2's screen. cash shop completely changes the map and it breaks the
   same way - once the window is 'snapped' (copied) to the hole, it should stay there. The phenomenon also appears while
   going through a portal - the map snaps and snaps back quickly." The requirement is the user's sentence: once found
   and shown, the window stays in the hole.
2. **The scene never found again** - once, after a loss as in 1, "even though the map was clearly visible. After restart
   it worked". Beside it: step 6b's finding (the scene camera never came back after the window moved to the other column
   parity, 280 s) and HANDOFF's (never back after a 6.4 s hole in a recording).
- The same day's hunt `card-hunt-build\runs\card_hunt\20261221_151649_card_hunt_1` ended at 135.6 s, under Control, with
  "stopped by the guard: the game window is not seen in the card's picture" (PLAN-card-hunt's guard).
- **Found (the manager's helper, 2026-12-21, on `card-hunt-build` fe2bc7f; code read, the day's logs and ticks; its
  script and output `F:\dev\maple-corpus\work\side\2026-12-21_window-loss\cam_gap.py`, `cam_gap.json`; the day's runs
  kept no frames, so which pixels an Esc menu changes is NOT determined):**
  - The window finder (`neuro/card/source.py`, the `Window` thread, a look every 0.25 s) matches only the hotkey bar's
    panel pixels (90 % of them within 3 of brightness). After 3 misses running (0.5-0.75 s) and an empty whole-frame
    search its place becomes None at once: no last place is kept (`source.py:210-225`).
  - With no place, the hole gets the card frame's fixed top-right corner, `CORNER` = (554, 0), with `seen=False`
    (`share.py:52-56`; the dashboard only adds a status note, `app.py:349-352`). The window was at (550, 35) that day:
    4 px and 35 px off the corner - that is the "snap back". The observe loop and the hunt loop take no look
    (`live.py:699-707`, `hunt.py:309-311`), and the hunt's guard ends the hunt (`motor_card.py:143-144`,
    `hunt.py:290-297`) - also while the user holds the keys under Control (hunt `151649`: Control on from 40.4 s, ended
    by the guard at 135.6 s).
  - The Cash Shop has no HUD, a portal's fade darkens the bar: both lose the bar. The day's 7 window losses lasted
    0.26-53.0 s; each scene camera loss began 0.6-0.7 s before the window's (the 3 misses).
  - **Bug 2's cause:** the scene camera searches within 48 px of its last camera and of its seed, and the seed is
    `world.cam.C`, which is never reset (`perceiver.py:394-396`, `world.py:91-96`, `scene.py:648`); the minimap's seed
    is used only before the first find. So it comes back only when the game's camera returns to within about 48 px of
    where it was lost. `123550_card_4`: never back in 13 s of looks, the minimap's camera 700-760 px off the stale
    one; `151919_card_2`: back after 29.0 s, once it was near. Only a new Perceiver recovers it (a restart, a new hunt
    - F7 does it -, a parity change). The host's path shares the code: HANDOFF's "never came back after a 6.4 s hole"
    (`20261118_232410_1#11`) fits it. Step 6b's parity finding likely no longer applies (a parity change now builds a
    new Perceiver; not tested).
- **The fix: step 11, PROPOSED** ("The steps", its end).
- A third report of the same message is not this plan's: the hunt `20261221_152037_card_hunt_2` stopped at 16 s with "3
  casts running cost 10 MP, not the profile's 8" - PLAN-utility's rule (B12, "The profile against what is seen"). Found:
  every MP fall of the day's hunts before 15:17 was 9 (n 70; taken for the profile's 8 by the check's +1), then
  Neuralz levelled up (MP max 414 -> 431) and every fall was 10 (n 23); `profiles/Neuralz.toml` says Lucky Seven level 3
  (8 MP; the client's table: 9 MP = levels 5-7, 10 MP = levels 8-9). **No fix (the user, 2026-12-21: "bug 3 is the
  skill level right, no need to fix it, we can rely on the character toml to be updated").**

- **Found 2026-12-21, not fixed (the user: "my bad ... we are good"):** a character file the parser refuses ends the card
  program (`neuro play`, run `20261221_193928_program.log`: `ProfileError` out of `live.py:549`, `maps.perceiver`, exit
  code 1; the file had `level = "3"`, a quoted number). On the host, G1.8 keeps `serve` alive with the reason in the log
  and the last good file; the card program has no such catch. PLAN-card-hunt's code: a fix on the user's word.

## Reported by the user, 2026-12-28 (`neuro play`, the second PC on its Windows sign-in screen, ffplay showing it)
"when I open dash - no picture the bot program is starting"; "PC View and Control can't be clicked before bot initializes - they
should be independant".
- **Cause, proved:** three starts (18:54:00, 18:54:30, 18:54:57) opened the card and logged "another bot program has the dashboard's
  channel: this `serve` runs without it". The lock `neuro.dash.v1.bot` was held by process 11988, a pytest run of the movement
  session (since 18:48:58). In it `tests/test_profile.py::test_a_command_checks_only_the_roles_it_uses` calls `main(["record", ...])`
  with `record` faked and the channel real (line 313): the link opens and is never closed, so the lock stays until pytest ends. The
  test is of 2026-11-29 (56094a6b) and in every branch; it has taken the channel since step 1 put the link into `main`. Run alone
  under a guard: 1 take. Two starts of 2026-12-25 (00:26, 00:27) logged the same line; their holder is not known.
- **The dashboard hid it:** a program without the channel cannot be seen by it, so the hole said "is starting".
- **The buttons:** dimmed for the same reason. Without the fault they come with "waiting for the game window" (0.6-3.5 s after the
  start in these logs; no game needed), and are dimmed again while the map is asked and loaded (read in the code, not timed).
- The fix: step 12.

## The manager's notes (2026-12-21, before its session was cleared)
- D3's Controls, D4, D6's buttons and the mock-up still show Abort: the decision in force ("The Control button takes
  Abort's place") overrides them; they are brought to match when a later step touches them.
- The merge of step 10 into `utility-build` (cfdc965) was made without the arena and the open loop run again:
  `utility-build` had not moved since the step's own merge and the step changed only `neuro/dash/`, its tests and tools.
  The merge before it (dfe7de5): NO DECISION CHANGED on 6 files, the suite 1,397 passed
  (`F:\dev\maple-corpus\work\dashboard-plan\merge-20261220\`). Step 6b's report says "1,297 passed"; its own
  `step6b\merge\suite.txt` shows 1,369.
- The worktree `.claude/worktrees/dashboard-plan` (branch `dashboard-plan`) holds the plan's copy of 2026-12-17 and
  nothing newer: deletable on the user's word. A manager of this plan starts in `.claude/worktrees/dashboard-build`.
- `card-hunt-build`'s worktree was cut by this manager (2026-12-20) with `assets/scene` linked in as a junction.
- The user about quick plans (2026-12-20, said of PLAN-card-hunt): short plans, one gate a step, no repeated edge-case
  series ("minimal but effective").
