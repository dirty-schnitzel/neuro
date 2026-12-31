# PLAN-dashboard: Step 6a

Moved word for word from `PLAN-dashboard.md` (lines 865-932 of it) on 2026-12-20. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.
Edited once, 2026-12-21, on the user's word: the path of a deleted output folder removed, the sha256 renewed.

sha256: 64e54a7a24d704b8b013dc24a1dc983fd91929666a57a47a91b19efdcb7147f4

<!-- moved text below, word for word -->
### Step 6a (2026-12-20): DONE on `dashboard-build` (c7a2cec + the gate tools); G6a.3 missed on two rows, accepted as measured by the user
Outputs: `F:\dev\maple-corpus\work\dashboard-plan\step6a\` (`channel.json` G6a.1; `picture.json` + `picture_x34*_*.png`
G6a.2, earlier tries in `picture_try1..3\`; `delay.json` G6a.3, the first try in `delay_try1\`; `live\<arm>\arm.json`
G6a.4-G6a.6, `live\g6a8\g6a8.json` + `hole_*.png` / `column_*.png` G6a.8, its first run in `live\g6a8_1\`).
Tools, each docstring its command: `tools\dash\card\gate_6a.py` (`channel`, `picture`,
`delay`), `tools\dash\card\gate_6a_live.py` (`serve_dash`, `serve_own`, `record_dash`, `record_own`, `g6a8`).
- **What was built:** `channel.py`: the `frame` block's card form (the length word = the form: `F_BGR` / `F_CARD`, +
  `F_CORNER`; tick = the card frame's number, time = its arrival, a / b = the window's x / y; the block keeps its size),
  the named event `<prefix>.frame.event` set after every write (not the block's own name: events and mappings share one
  name space), `Publisher.card`, `Publisher.watch` (the heartbeat and "frames wanted" without the commands; `poll` calls
  it), `Reader.frame` BGR only, `Frames` (the picture thread's reader). `neuro/card/share.py`: `Share` = the owners'
  channel; its `tap` is the card reader's FIRST tap in `record.py` and `live.py` (the header: program, phase "recording" /
  "observing" - a new phase, keys up, `about` card); the window not seen = the corner's cut (1920-1366, 0); `record` gets
  `--no-dash`. `view.Flip`: size, texture width, the column's parity (a constant buffer, `set_par`), tearing with a
  fallback; the card window's own use unchanged. The dashboard: `hole.py` (`Presenter`: the swap chain made on the GUI
  thread, presented from a thread woken by the event, highest priority), `board.py` (`GpuHole` the native child, `Face`
  the reason; step 2's `Picture` for a BGR block), `app.py` (the hole's face each tick; the Status' words when the corner
  is cut; `pid_alive` so a killed owner is "gone" before its beat is 1 s old; `FACE_S` = 0.8 s, so that G6a.8's "within
  1 s" holds - D6 says "for 1 s"; the hidden `--stop FILE`). Nothing of perception changed.
- **G1.2 at the start:** `utility-build` merged in (14 commits, tools and plans only); `same_decisions.py`: NO DECISION
  CHANGED (the open loop's four files and the arena's nine runs equal to the digit).
- **G6a.1 MET** (60.9 s, two processes): 3,653 frames read, 60.02 a second, 0 torn, 0 repeated, 0 passed over; the
  copies stopped 0.999 s after the dashboard's last beat; the tap 0.11 / 0.14 / 0.24 / 0.32 ms copying (min / p50 / p99
  / max), 0.00 / 0.01 ms with the dashboard hung; frames again after the hang.
- **G6a.2 MET**, twice in a row: 0 differing pixels at x 348 and x 349. The first tries differed only in the hole's
  right 49 columns, by a smooth shade down to 0.66 at the monitor's edge: the drop shadow of a window of the main
  monitor (a terminal at x -7) lying over the FHD monitor's right edge. The data path was checked apart (the block's cut
  = the recorded frame byte for byte); the reference window is now placed so that its game window lies on the hole's own
  screen pixels.
- **G6a.3 MISSED on two rows; the user, 2026-12-20: "accepted"** (as measured). With the FHD monitor cleared of the
  main monitor's windows: p50 **2.32** / p99 **8.12** / max 15.87 ms (<= 4 / 8), 59.99 a second, **3 passed over** (0),
  minutes 1-3 p50 2.32 / 2.30 / 2.34 (p99 4.84 / 4.84 / 9.27); the dashboard 8.8 % of one core. The prototype `p2b` back
  to back: 2.48 / 12.01 / 29.04 ms, 9 passed over - worse than the build; on D6's day 2.26 / 5.58, 0. The machine's
  desktop updated 63-74 times a second (D6's day: 60). Before the windows were moved: 3.94 / 11.75 ms, 4 passed over,
  110 updates a second (the prototype 2.53 / 10.45, 3).
- **G6a.4 MET; the tick's p99 row accepted as met by the user** ("no accept this as met"). `serve --card --observe
  --no-view --character Neuralz` with the dashboard, 604 s (two runs: Henesys Hunting Ground II, then III): arrival ->
  Present returned 1.12 / **1.80** ms p50 / p99 (<= 2.5 / 6), 59.99 a second, 10 of 36,270 passed over = 0.03 % (<= 0.1),
  minute 10 1.10 against minute 1 1.13; the copy 0.16 / 0.38 / **0.83** / 1.45 ms (p99 <= 1.0). The owner's loop against
  its own window (600 s): tick p99 **28.99 / 28.57** against 26.03 (<= +2: 0.5-1.0 ms over), looks over 33.3 ms 0.02 /
  0.031 % against 0 % (<= +0.5 point), the card's missing frames during the looks 1 / 1 against 1. The two runs' play
  differed: 1,184 key events by the hole, 22 by the own window.
- **G6a.5 MET** (`record --card --no-view` with the dashboard, 300 s): 0 of 17,972 dropped by the video, 0 missing on
  the beat (farthest 0.71 ms), the read-back 17,972 of 17,972 byte for byte; the picture 1.39 / 3.76 ms, 60.0 a second,
  0 passed over, minute 5 1.36 against minute 1 1.39; the copy 0.22 / 0.33 ms p50 / p99.
- **G6a.6 MET:** the dashboard 7.1 % (serve) / 10.9 % (record) / 8.8 % (the synthetic source) of one core (<= 12); the
  owner with the copy against its own window: `serve` 181 % against 206 %, `record` 18.1 % against 26.2 %.
- **G6a.7:** forward's refused keys **0** (1,184 key events by the hole, none refused); the user: "hole play was great,
  felt just like card". Whether a key reached this PC was asked and not answered. `tools\hw\delay.py keys` (reported, not
  gated) was not run.
- **G6a.8 MET:** 49 changes of the window's place, both parities (244, 284, 288 ... and 547, 551 ...), each picture at
  its new place 0.001-0.018 s after the owner saw it; the hotkey bar on its column at rest at an even x ((244, 150):
  difference 6.08 at shift 0 against 49 at +-1) and at an odd one ((547, 14): the same); not seen -> the corner's cut and
  the Status' "the game window is not seen: the hole shows the card's top-right corner" (`column_036_status.png` in
  `g6a8_1\`); the owner killed -> the plain face in 0.87 / 0.90 s; started again -> the picture back in 0.55 s, the
  dashboard not restarted, its bar on the right column.
- **The suite:** green (exit 0, before the commit); `bot speed` tick 16.7 ms (step 1: 14.7) - no perception or brain
  code changed; the machine was busy that day.
- **Found, not fixed:**
  - **The FHD monitor's right edge:** windows of the main monitor (a terminal at x -7, Chrome at -8) lie over the hole's
    right edge. Their drop shadow is drawn over the hole when they are above the dashboard, and their redraws made the
    desktop update 110-148 times a second, against 60. It concerns the user's play by the hole too.
  - **Step 6b's buttons:** in `serve --card --observe` the buttons still offer Record, Flag and Abort as for a serve.
  - **The second PC's window:** at the first try the cut held the window's own title bar - the client was not 1366x768
    (fixed by the user), and the minimap was closed.
  - **The runner's first run** loaded the default profile instead of `--character` (`gate_6a_live.py` now does
    `set_active`; that run is set aside in `live\serve_dash_wrong_character\`).

