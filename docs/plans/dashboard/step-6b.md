# PLAN-dashboard: Step 6b

Moved word for word from `PLAN-dashboard.md` (lines 868-924 of it) on 2026-12-20. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 072d99518eb91b462560951817d5697224512172af8ab2eddc4d74c47901f317

<!-- moved text below, word for word -->
### Step 6b (2026-12-20): DONE on `dashboard-build` (623c3c5 + the gate tool), every gate MET
Outputs: `F:\dev\maple-corpus\work\dashboard-plan\step6b\` (`merge\` = G1.2 at the start + the suite; `live\serve\` G6b.3 /
G6b.5, `live\nodash_2\` G6b.5's reference, `live\nodash\` its first try (not used: finding 1), `live\record\` +
`live\record_2\` G6b.4; each `arm.json`). Tool, its docstring the command: `tools\dash\card\gate_6b_live.py` (`serve`,
`nodash`, `record`, `report`, `analyse`).
- **What was built:** `live.py`: `Panel` (the buttons once a look and every 30 ms while it waits: Flag, Exit; the rest
  dropped with its line), the phases "starting up" / "waiting for the game window" / "asking the map" / "observing" /
  "siren" (the two new ones appended to `channel.PHASES`), `about` = card, the window's place (`Share.place`, from the
  loop: `about` has one writer), the character, the map; every `say` line of the program and of its runs (`rec.tee`)
  into the ring; a snapshot a look (`link.look_snapshot` / `Link.look`). The look's record grew: `gap_ms`, `keys` (the
  Motor's form [t, key, down]), `down`, `mobs`, `parts.publish` (with a channel). `record.py`: every line into the ring,
  the phases "recording" -> "recording ending" -> "gone", Rec stop and Exit end it, numbers.json's `t0`. `link.py`: the
  reader thread's calls (`watch`, `card`) are not counted in `parts.publish` (`_safe(apart=True)`); `channel.py`: the
  `cmd` block's first open under a lock (two threads call `watch`). The dashboard: D6's buttons by program and phase
  (`serve --card --observe`: Flag while it reads the buttons, `POLLED`; `record --card`: Rec stop while it records;
  Character, Exit), Record with no owner in card mode starts `record --card --no-view --label ui-recording` (it records
  at once and ends itself at Rec stop), Combat and EXP say "observing: no brain" / "recording: no brain". The replayer
  plays a card observe run (`look_snapshot`).
- **G1.2 at the start:** `utility-build` 3525486 merged in (73fbb07, no conflict); `same_decisions.py` against
  `utility-build`'s head: NO DECISION CHANGED (the open loop's four files and the arena's nine runs equal to the digit).
  The suite: 1,297 passed, 0 failed; `bot speed` tick 14.9 ms (p90 16.5). (The suite ran on, modules loaded, while the
  first edits began.)
- **G6b.1 MET** (`tests/test_dash_card_programs.py`, 8 tests on a fake source): the phases in order, `about` with the
  window's place, every line in the ring, a snapshot a look equal to the look's record with the keys as keys.jsonl,
  Flag's line and the look's `flags`, quit within 1 s (numbers.json written), hunt / abort / rec_start dropped with their
  lines, `record --card` ended by rec_stop and by quit with its video closed, the channel taken -> said, runs without.
  Checked to fail with the record's ring line removed.
- **G6b.2 MET** (QTest, `tests/test_dash_board.py`): D6's list by program and phase, no owner, the plain serve as before;
  Record's child command in card and in window mode; the card child gets no rec_start and no quit.
- **G6b.3 MET** (live, Neuralz on Henesys Hunting Ground II, 600 s, by the hole): 200 of 200 sampled looks' Status and
  Tick equal to ticks.jsonl (0 never seen by the dashboard); the Log 14 lines = every line of the owner and of the run's
  log.txt, in order, 0 repeated, 0 lost; the Keys 1,198 of 1,198 events of keys.jsonl, 0 lost, 0 repeated; the lit keys
  right on every sampled look. No Flag was pressed live (the tests hold it).
- **G6b.4 MET** (n 5, two sessions of the dashboard alone): every recording in the bank's `card\` with `ui-recording` and
  Neuralz's profile, 0 dropped; click -> the first recorded frame **0.694 / 0.675 / 0.633 / 0.627 / 0.624 s** (the child
  recording 0.33-0.52 s after the click); every child ended with code 0, none left, the next click recorded again. With
  an owner running Record is not offered (G6b.2's test).
- **G6b.5 MET:** `parts.publish` p50 **0.043** / p99 **0.061** / max 0.231 ms (<= 0.10 / 0.25); looks over 33.3 ms **7 of
  18,000 = 0.039 %** (with the record written 9) against the `--no-dash` reference's **2 of 8,971 = 0.022 %** (<= + 0.5
  point); the dashboard **14.3 %** of one core by its cycles (<= 20). The look's work on Hunting Ground II, not gated:
  p50 / p99 23.6 / 29.5 ms with the dashboard, 22.1 / 28.8 without.
- **G6b.6 MET** (the user: "done"; "rec - shows maplestory; stops - black screen with a message; before rec - black
  screen with a message": with no owner the hole shows its face, as D6 means - the dashboard never opens the card).
- **G6a.7's open question:** no key reached this PC while `neuro forward` ran (the user, 2026-12-20: "no").
- **Found, not fixed:**
  1. **The scene camera after the window's move to the other parity** (PLAN-card-perception's code): in the first
     `--no-dash` try the game window went from (553, 31) to (550, 35) at 18-33 s (the finder: (545, 32), not seen,
     (551, 29), (552, 33), (550, 35); the user moved nothing they know of; the next try began at (550, 35)); the run made
     the other parity's parts and never found the scene camera again: 603 of 7,606 looks with one, 280 s, the minimap
     saying the same map. `live\nodash\` holds its logs (no frames kept).
  2. **The heartbeat in card mode is the reader thread's:** a hung loop still shows "bot ok"; only the commands go
     unanswered ("no answer").
  3. **The hole's face after 0.8 s** (`FACE_S`), D6 says 1 s: left as step 6a set it.
  4. **`--seconds` of `serve --card --observe` counts looks on a known map:** maps with no scene model (10001000,
     10001040 here) add no time, so a run there goes on past its wall time.
  5. **My first tests held 900-1,800 separate 4 MB card frames** (up to ~7 GB): they now repeat three by reference.

