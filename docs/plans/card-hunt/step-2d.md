# PLAN-card-hunt: Step 2d

Moved word for word from `PLAN-card-hunt.md` (lines 384-418 of it) on 2026-12-22. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: b5d89581023a12a8986032ca14aa4d96de50ac02394fdcfab1da853038cb4889

<!-- moved text below, word for word -->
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
