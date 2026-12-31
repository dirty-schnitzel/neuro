# PLAN-dashboard: Step 1

Moved word for word from `PLAN-dashboard.md` (lines 856-920 of it) on 2026-12-20. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 54033bbc950af7ccdee1b9fedb8ba888f2d3aa2b93ae7dbed507ed901fe8ad13

<!-- moved text below, word for word -->
### Step 1 (2026-12-17..19): DONE on `dashboard-build`, every gate MET (G1.3's late ticks: met on the user's word)
Outputs: `F:\dev\maple-corpus\work\dashboard-plan\step1\` (`base\`, `final\` = the arena gate and the open loop before and
after; `channel.json`; `suite.txt`; `g15_*`; `live\` = the live rows: `live_<part>.json`, `snaps_*`, `lines_*`,
`gate_hunt_beside.txt`). New tools, each docstring its command: `tools\dash\replay.py`, `client.py` (a
headless dashboard), `gate_channel.py` (G1.1), `same_decisions.py` (G1.2), `gate_hunt.py` (G1.3, G1.6 on a finished
hunt), `live_gate.py` (the live rows, played against a running serve).
- **What was built:** `neuro/dash/channel.py` (the blocks), `neuro/dash/link.py` (the bot's side: phases, the offered
  commands, the snapshot - not named in D1), `runtime/hits.py` (a hit on us, live), `LinkedKeys` in `runner.py`, the hooks,
  the log's fields in `tiers.py` / `combat.py`, `profile.News`. `serve --no-dash` = without the channel, for G1.3's
  comparison. The merge of `dashboard-plan` also brought three code commits that are on `dev` (408e1dd, e704ce3, cd181cc:
  `record`'s idle clip, the sound quiz, HUD glyphs), so it was not docs and tools only.
- **G1.1 MET** (60 s each, 30 and 60 looks a second, snapshots p50 2,062 / max 4,506 bytes): 0 torn, 0 repeated, 0 lines
  lost or wrong, every command in order; a reader hung mid-copy: the frames stop ~1.0 s after its last beat, the cost
  unchanged; the ring, the restart, the 3 s old click: `tests/test_dash_channel.py`.
- **G1.2 MET:** base (the merge, before the first change) and final code: the open loop 418 / 442 / 311 and the nine arena
  runs, every file equal to the digit but the clock's figures - and the base equal to `step2b1b\landing\`. The suite: 1,084
  passed, 3 expected failures, 1 unexpected pass, 0 failed. The brain's step p50 +0.04-0.06 ms (0.27-0.33 -> 0.33-0.38).
  `bot speed` 14.7 ms (not a row).
- **G1.5 MET on the third try** (`g15_final.txt`): `utility_step2b1b_2` at real time, 17,890 ticks + the closing snapshot,
  every one once and in order, 0 different from its record, all 660 key events; put p50 0.3 / p99 1.0 / max 1.3 ms behind
  its time. The first two tries missed 1 tick each, always the LAST: the closing snapshot was put right after it and
  overwrote it before a reader at 60 a second looked - the live hunt did the same. Both now leave it one tick's time (the
  keys are up by then). The block holds the last snapshot only: a dashboard that stalls longer than a tick loses one.
  **The record's growth** (G1.3's hunt beside `utility_step2b1b_2`): a tick's record p50 7,126 bytes against 6,570
  (+8.5 %; expected about +12 %), the brain's log in it p50 1,001 against 833.
- **Step 2's run:** `runs\v2\dash_g1\20261218_182251_1` in this worktree (`--video`, 17,647 ticks, 592 s, JenkinsJob2 on
  Perion Street Corner), its snapshots as published `live\snaps_hunt.jsonl`.
- **The live rows (2026-12-18..19, JenkinsJob2, `live_gate.py` parts hunt / file / abort, then by hand):**
  - **G1.3 MET** (`gate_hunt_beside.txt`): publish with no dashboard p50 0.060 / p99 0.085 / max 0.197 ms (n 7,721);
    watching, no picture p50 0.059 / p99 0.087; frames wanted p50 0.263 / p99 0.393 / max 1.750 (n 3,600). Late ticks
    30 of 17,647 = 0.170 % beside the `--no-dash` hunt's 15 of 9,634 = 0.156 % (`runs\v2\dash_g1_nodash\20261219_011816_1`,
    ~320 s) - strictly 0.01 points worse; at the no-dash rate 27.5 are expected and 30 or more come 34 % of the time:
    **the user, 2026-12-19: "G1.3. met".** The Motor: 19 of 480 key events late by 0.5 ms or more (4.0 %) beside 5 of 90
    (5.6 %), p99 0.731 / 0.717 ms. A tick's work p50 21.2 beside 19.3 ms (not a row; the publisher is 0.06 of it, the
    runs differ in fighting: 480 key events against 90).
  - **G1.4 MET:** Hunt, Stop, Mode, Mark (node 54), Record / Rec stop, flag (41 flags, the same 41 in the records and the
    log), abort (every key up, ack 8.2 ms, ABORT in the log), Exit (phase "gone", serve quit); mode, mark, hunt and
    rec_stop given where their key does nothing are dropped and said as their key's. Ack in a hunt n 45, p50 16.4 /
    p99 34.2 / max 34.2 ms. The phases and "keys up" right in every stretch the parts passed (idle, hunt starting,
    hunting, hunt ending, marking a platform, recording, gone).
  - **G1.6 MET** on step 2's run: casts 124 = 124 (hit 89, no reaction 12 = 12, no mob in the box 23 = 23, not judged 0),
    the MP potion asked / pressed / stepped 3 / 3 / 3, HP 0; the record's and the snapshots' keys 480 of 480, each
    once; 17,648 snapshots, 0 missed, 0 different from the record; EXP 0 of 17,647 ticks off ExpMeter's; hits on us 4 =
    `threat_lib.hp_falls` 4, said 4.
  - **G1.7 MET:** filed with `ui-recording` - the button in a hunt (`2026-12-18_1831_ui-recording_bot_0m59s_s00`),
    between hunts (`..._1832_` / `..._1833_ui-recording_traveling`, one recording cut at a map change) and in `neuro
    record` (`2026-12-19_0129_ui-recording_traveling_0m09s_s00`); F5 in the `--no-dash` hunt without it
    (`2026-12-19_0123_bot_0m11s_s00`). `record` beside a `serve` that holds the channel said "another bot program has
    the dashboard's channel: this `record` runs without it"; the blocks stayed serve's (program, pid, start). In `record` alone the first click's ack was 505 ms: with no dashboard
    attached the bot opens the command block once a second (D1), and the client attached just before it; the next 11 ms.
  - **G1.8 MET:** a level up, an unreadable file and the file's own bytes back, each said 0.15-0.76 s after the save, in a
    hunt and between hunts; the header shows the file's state; F7 refused while it is bad, serve alive, the hunt goes on.
    `profiles/JenkinsJob2.toml` restored byte for byte. The throw's reach (Keen Eyes +1 -> `us.throw_px`) and the next
    recording's `session.json` holding the new text are the tests' (`tests/test_profile.py`), not seen live: the live
    recording came after the file was restored.
- **How a command is taken** (not spelled out in D1): one a pass, in order; nobody took it -> dropped and said, so a Stop
  clicked between hunts cannot end the next one; an abort goes before what waits and is acked when the keys are up.
- **Faults found and fixed on the way** (each with its test): (1) a Stop - F8 too - given while a hunt or a recording was
  PAUSED was lost and it went on when the game came back; a click on the dashboard is such a pause. (2) A Lie Detector clip
  ended by anything but the window's going (now the abort; before, its 300 s limit, F8) left the siren sounding for up to
  120 s. After an abort the window still on screen gets no second clip until a look has not seen it.
- **`timings.parts.publish` is the tick before's**: a tick's own cost is not known while its record is written.
- **Not in the record:** the keys sent after the last tick (the release at the end) are in `keys.jsonl` and in the closing
  snapshot only; the replayer adds them.

