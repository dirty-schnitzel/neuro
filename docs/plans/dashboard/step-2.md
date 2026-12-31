# PLAN-dashboard: Step 2

Moved word for word from `PLAN-dashboard.md` (lines 862-913 of it) on 2026-12-20. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: f4cf4ccd156dd88a887817db7b9a09f19cfb0ec11178939f173a776077baa4cc

<!-- moved text below, word for word -->
### Step 2 (2026-12-19..20): DONE on `dashboard-build`; G2.3 missed on two rows, accepted as measured by the user
Outputs: `F:\dev\maple-corpus\work\dashboard-plan\step2\` (`g22_200*.`, `g22_all*` = G2.2; `cost_*.json` = G2.3;
`shot_*` = the grabs; `g26_dash.txt` = the dashboard's own words in G2.6 / G2.7). New tools, each docstring its command:
`tools\dash\gate_board.py` (`shot`, `g22`, `cost`), `tools\dash\make_assets.py`; `tools\dash\replay.py --picture-hz`.
- **What was built:** `neuro/dash/view.py` (what each widget shows, as data, no Qt: the widgets format nothing, so its
  `dump()` is the screen; its docstring holds the three reading rules - the drawn option, "played", the last shot),
  `widgets.py` (the nine of D3, drawn as `mockup.py` draws them), `board.py` (ONE window in the mock-up's fixed layout,
  the `Rim`; `card` / `local` / `window`: the picture widget, the mask, a plain window), `app.py` (`python -m neuro dash`:
  the 60-a-second poll, the buttons by program and phase, down until the ack, "no answer" after 0.5 s; Record's own
  start of `neuro record`; the Character button; Exit). `assets/dash/`: `palette.json` (the look's, with every entry's
  source), `theme.json`, Press Start 2P + `OFL.txt` + `METADATA.pb`, `title.png` (522x244). `export.ps1` exports
  `StatusBar.img` and `StatusBar3.img` (not run: it rewrites `cw-data\export`). **PySide6 is pinned as
  `PySide6-Essentials==6.12.1`** (Qt's core modules; the full `PySide6` adds WebEngine and the add-ons, nothing here
  uses them), installed into the main `.venv`. No snap, guard or focus handling (step 3's), but D1's own "the focus goes
  back to the game" before Record's `rec_start` (`game_to_front`: SetForegroundWindow, nothing sent to the game).
- **The child `record`:** a venv's `python.exe` is a launcher, so the bot's header names the launcher's CHILD: the
  dashboard knows its `record` by the header's process id or that process' parent (`parent_of`, Toolhelp).
- **G2.1 MET** (`tests/test_dash_board.py`, offscreen): every widget's rect equal to the mock-up's in all three modes, in
  the L, no overlaps; no strip, X or grip; 0 top-level windows beside the board after every button was clicked.
- **G2.2 MET on every tick** (`g22_all.json`): a random 200 (`g22_200.json`: 0 mismatches) held 1 tick with acts and none
  of the 5 "drawn shot not played", so the whole hunt was dumped: 17,647 of 17,647 ticks, 0 mismatches (13,458 decision
  ticks, 148 with acts, 5 not played, 445 with key events); the Log 220 of 220 lines in order, 0 repeated, 0 lost; the
  Keys 480 of 480 events, 0 repeated; every press lit its key. Compared with `ticks.jsonl` read and formatted by the gate
  itself, not by `view.py`.
- **G2.3 MISSED on two rows** (the real FHD screen, 10 minutes each, the replayer feeding): no picture (`local`) CPU
  **5.9 %** (<= 10: met), whole-window paint p50 2.50 / **p99 5.24** / max 26.9 ms (<= 5: missed); with the picture at
  58 a second (`card`, 57 a second painted) CPU **22.5 %** (<= 15: missed), paint p50 2.32 / **p99 5.78** / max 54.3 ms.
  The cause: the gate came from M4's offscreen run (paint p50 0.46 ms); our own work per picture is ~0.4 ms (the two
  3 MB copies and the BGR -> ARGB drawing, offscreen), the rest is the real screen's flush - ~2.9 ms of CPU a picture.
  **The user, 2026-12-20: "(a)"** - accepted as measured; the picture's cost goes to the card-mode rewrite (its step 6
  allows 20 %; e.g. the picture through OpenGL), the 5.24 ms p99 stays a finding.
- **G2.4 MET** (tests): every theme colour an entry of `assets/dash/palette.json` with its source; no colour literal in
  the code; the font's licence beside it; `StatusBar.img` in `export.ps1`.
- **G2.5 MET:** the real screen grabbed beside the mock-up (`shot_card_400s_screen_beside_mockup.png`) - **the user,
  2026-12-20: "MATCHED"**. The gear is step 7's; buttons not offered are dimmed.
- **G2.6 MET with n 4** (live, JenkinsJob2, `--mode window` on the ultrawide; the user: "proceed with 4"): one click ->
  recording filed with `ui-recording` and JenkinsJob2's profile text; the child up 0.90-0.98 s after the click, the
  recording started **1.45 / 1.46 / 1.49 / 1.52 s** after it; after each Rec stop the child quit (code 0), no process
  left; with `serve` running no child was started.
- **G2.7 MET** (the user: "all pass"): Notepad on the running bot's own file and on the `--character`'s without a bot;
  orange on a bad file and back.
- **Found, not fixed:** (1) **a bank name collision:** `incoming\20261220_010642_1` was NOT ADDED - its stay's name
  `2026-12-20_0106_ui-recording_traveling_0m01s_s00` (minute + labels + length) is the one `20261220_010635_1` took
  7 s before; it waits in `incoming\` (`tools/data/corpus.py`'s naming, not the dashboard's; nothing touched) - **the
  user, 2026-12-20: not to be fixed** ("lets skip fixing this"). (2) The one recording with `serve` running
  (`2026-12-20_0109_traveling_0m03s_s00`) has no `ui-recording` label: the button's click took the game's focus, serve's
  focus guard refused the start, and the user pressed F5 - **the user, 2026-12-20: not to be fixed, "non issue in card
  mode"** (local mode's focus given back stays step 3's, deferred).
  (3) The game window does not follow a moved dashboard: by design - the snap is step 3's (deferred).
- **Tests:** `tests/test_dash_board.py` 16 + the CLI's and the channel's files: 144 passed. No `bot speed` row (nothing of
  the bot changed but `neuro/__main__.py`'s dispatch to `neuro dash`; the bot imports no PySide6).

