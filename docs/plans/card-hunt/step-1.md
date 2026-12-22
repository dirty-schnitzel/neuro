# PLAN-card-hunt: Step 1

Moved word for word from `PLAN-card-hunt.md` (lines 219-258 of it) on 2026-12-20. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: d068371628f20058aa5bba2fa629082a76f35fb071493d7d2156929e6bbaf916

<!-- moved text below, word for word -->
## Step 1, the report (2026-12-20; executor, Opus high; `card-hunt-build` 59de2be): G1 MET, every row
**Built (C1-C3, no brain, no Motor):** `neuro/card/hands.py` (the board, `Forwarder(remote=True)` and its `KeyHook` on a
thread of the program; `Hands.switch` the one way the owner `bot` / `user` / `pc1` changes, under `Leonardo.keys`: the
leaving owner's keys up, `R`, the new owner; `BotKeys` writes only while the owner is `bot` - step 2's Motor sender;
`board.jsonl` = every command with `by` and `owner`, the switches, the board's news, the program's own lines as `say`;
`check_board`; the program's keys F7-F10 / Print Screen in the hook; `RunKeys` = a run's keys.jsonl straight from the hook).
`serve --card --arduino PORT [--arduino-tick MS]` (`live.py`: `Panel` extended with `hands`, `about.keys` = the owner;
F7-F10 said "no hunt in this program yet"; a run's `numbers.json` gets `t0_perf`). `leonardo.py`: `on_write(op, a, by)`,
`all_up(by)`. `forward.py`: a key event over `LATE_MS` 250 at the hook is never forwarded (a late key-down is this PC's until
its key-up; a late key-up of a key the board holds for the user still lets go there - the user's OK, 2026-12-20); `KeyHook`
gets `program`, `slow`, `events`. `fit.py`: `unique_pairs` (two stable argsorts) for `np.unique(axis=0)`. Nothing under
`neuro/dash/` changed. **The user's OK (2026-12-20, "1 and 2, ok"):** Print Screen is swallowed in every state (as `neuro
forward`: no Snipping Tool), not only while the owner is `user`; the late key-up rule above.
**C1's sort:** the kit of Henesys Hunting Ground II (10001011) old and new - the fit's voter, 865,436 entries, `uk` / `start`
/ `count` / `off` equal (`tools/card_hunt/sort_equal.py`; the drop pass' voter is empty at load in both); `hook_gil.py` run
again (`F:\dev\maple-corpus\work\card-hunt-plan\hook\after_c1\`): the longest stall of another thread 31.7 ms (before: 621
and 554 ms in `_unique1d`), no `unique` among the long C calls; on 1M rows 441 ms held -> 2 ms.
**G1, the tests:** 2,000 random interleavings of the bot's writes, the user's key events and switches
(`tests/test_card_hands.py`): 0 overlaps, 0 keys written by a non-owner, 0 key-downs between a switch and its all-up (> 3,000
switches); the same on three real threads for 1 s. Proven to catch: the owner check removed -> 2,714 overlaps / 8,741 stale;
the all-up removed -> 8,811 key-downs before it. Suite 1,417 passed; `bot speed` tick 14.6 ms (D-3 14.5; not moved).
**G1, live** (2026-12-20, the user, the dashboard running; `runs\card_hunt\g1` in this worktree, read by
`tools/card_hunt/g1.py` -> `g1.json`):
| Row | Number | |
|---|---|---|
| 5 min of play: 0 keys refused | 0 refused, dead-man 0, 1,931 of 1,932 commands answered (the last on the wire at close) | met |
| nothing down 2 s after hands off | nothing down at the last command; longest hold 11.6 s (right), ended by its key-up | met |
| 30 looks a second | run 1, 287 s: 30.0, 1 late tick of 8,605 | met |
| the user's word: plays as `neuro forward` | 772 key events typed, 1,058 repeats swallowed; the user: "yes, it plays as neuro forward" | met |
| Print Screen x10 with a walk key held: standing within 0.3 s | 10 of 10: 0.241-0.279 s (+1 switch with nothing held) | met |
| the next key typed lands on this PC | 71 key events let through while switched off | met |
| F7-F10 while forwarded: each logged, none in the game | 7 presses, 7 lines, 0 written to the board | met |
| 3 portal walks, walk key held: none typed here, hook wait < 100 ms | 6 map changes; the hook's longest wait 15 ms of 1,959 events, 0 of 50 ms or more, 0 late; a walk key down at 2 of the 6 | met |
| the adapter pulled x2, walk key held: standing within 1.3 s, keyboard this PC's, the board said lost | 1.119 s and 1.238 s after the board's last command; "THE BOARD IS LOST" said; the hook 0 ms | met |
| never both (`board.jsonl`, all four sessions) | 0 overlaps / stale / key before the all-up; 25 switches, 420 key-downs | met |
A third pull (`20261220_231815`) came during the map's load (8.1 s; the looks began at 13.2 s): no picture to time it;
the board's own line came 0.06 s after its last command, the keyboard was this PC's at once.
**Found, for step 2 (not fixed):** while a map's parts are built (~5 s) the program's loop polls nothing - that pull's
"THE BOARD IS LOST" came 5.1 s late (C7 asks a poll a look once the map is loaded). The short runs between portals (2-9 s)
had 1-1.6 % late ticks, all in their first second after a map load.
