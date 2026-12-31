# PLAN-card-hunt: Step 2c

Moved word for word from `PLAN-card-hunt.md` (lines 345-398 of it) on 2026-12-21. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 8d5058d328878ceca8c4671a41162eef1c0db7ff91835f6fbb41f4ad07267a74

<!-- moved text below, word for word -->
## Step 2c, the report (2026-12-21; executor, Opus high; `card-hunt-build` 84be29e): G2c MET but for one row, the 2-minute hunt - MISSED (88.7 s) and ACCEPTED by the user
**Built.** `python -m neuro play` (`dash/app.py` `play`, `Program`): the dashboard on the 1920x1080 monitor, the bot program as its child
with no console, its output in `OUT\<date_time>_program.log`; attach, Start, Exit with the kill as C9 says. **A lost board does not
end the program** (step 2's rule), so it says `board: "lost"` in `about`; Start then sends `quit` and starts a new one. PC View:
`pc_view` at the end of `channel.KINDS`, `card/live.PcView`, a blue button beside Control; Control's place is unchanged, Flag, Mode
and Character are narrower. An Exit in a hunt skips the 3 s of looks after it (the dashboard's 2 s would have cut the run's files).
**Win, Tab and Backspace needed no code in the key path:** `forward.KEYS` had them with codes the firmware takes; only
`leonardo.CODES`, the bot's own names, has not. The dashboard's keyboard picture now names Win as the key log does. Fixed on the way:
a second card window in one process would have run the first one's freed window procedure (`card/view.py`: a class a window, let go
of at its end). No merge: `utility-build` had not moved.

**G2c, the tests** (`tests/test_dash_play.py`, real child processes through the venv's launcher; `test_card_pcview.py`; `test_card_hands.py`)
| Row | Number | |
|---|---|---|
| one start one program; attach; a failed start shown (port busy, an error at the start, the card gone); Start after an end and after a lost board | asserted; Start sends no hunt | met |
| Exit, a hung program killed | by itself under 2 s; the hung one killed at 2 s, the launcher's child too | met |
| PC View on / off / its X, observing, waiting for the window, in a hunt | the hunt goes on, no switch of the keys' owner | met |
| the three keys down, up, and up at a switch; the screen's choice; the bot program imports no PySide6 | asserted | met |
| the host unchanged | `same_decisions.py` against step 2b's end: NO DECISION CHANGED (`...\card-hunt-plan\step2c\same`) | met |
| the suite | 1,505 tests in six parts at once; 2 real-time tests of `test_window.py` failed under that load (90-94 % late ticks) and pass alone. `bot speed` 15.0 ms (step 2b: 15.1) | met |

**G2c, live** (Neuralz; `runs\card_hunt\20261221_12*`; read by `tools/card_hunt/g2c_live.py` -> `...\card-hunt-plan\step2c\`)
| Row | Number | |
|---|---|---|
| the dashboard fills the FHD monitor, no second game window | 1920x1080 at (-1920, 261), four starts; one odd moment, below | met |
| PC View opened and closed 3 times in a hunt | closed 4 times (once by its X), opened 3; the hunt went on 51 s after the last; the longest gap between looks within 1 s of any of them 33.7 ms | met |
| a 2-minute hunt | the longest was 88.7 s: a false "out of stars" after Control, below; five hunts, 171 s together | **MISSED, accepted by the user** ("Accept what we have") |
| 0 overlaps; late ticks <= 1 % | 0 in 4,009 commands; 5 of 5,590, the worst hunt 0.21 % | met |
| the game closed and reopened | not seen for 53 s, found at another place, observing again with no restart, a hunt after it | met |
| Win, Tab, Backspace on the second PC | typed by the board, down and up: Win 7, Tab 5 (with Alt too), Backspace 5; the user: "win, tab, backspace works" | met |
| one USB pull, then Start | said at once, the owner `pc1`; Start brought the program back, no hunt by itself | met |
| Exit | no neuro process, no key down, all four times | met |

**Stopped by stop rule 1** (a gate row missed: stop with the numbers): the 2-minute hunt, 88.7 s against 120. The gate was not lowered
and nothing was worked around; the user was asked - make the hunt again, or accept - and accepted. Every other row is met.

A real failed start came first: the second PC had crashed, so the board gave no answer; the program ended with its reason, twice,
and the user saw it in the dashboard's log. The user: "it worked flawlessly", "nothing looked odd", "PC View is exactly as requested,
great"; and a test of their own: the whole second PC restarted with the dashboard open - with the game on a map again "it snapped
right in".

**Found, not fixed.**
- **Control during a held shot can end the hunt with a false "out of stars" (since step 2; the brain's / the Motor's files, so not
  this step's).** Hunt `20261221_123301_card_hunt_1`: the attack key went down at 83.55 s for a held shot planned to about 89 s;
  Control let go of it at 84.44; the planned casts of 85.05-88.80 stayed on the brain's list, and at Control off (89.20) five of them
  "gave no MP step": STOPPED. Any Control of about 4 s or more inside a held shot does it. The casts not begun must be taken back
  when Control releases the keys. **The user: "Document it, will fix later if I encounter it naturally"** - not scheduled. Until
  then a hunt that stops as "out of stars" just after a Control is this; for step 3: best no Control in the ten minutes.
- At 12:28:07 the dashboard's window measured 3840x2160 at (0, 0) for 5 s, then was back in its place by itself. The cause is not
  known (asked, not answered; the user saw nothing odd).
- F7 pressed while the program waits for the game window is kept: a hunt would start when the window is found (read in the code, not
  tried). The log's "the dashboard's" before "hunt (F7)" can be the press before's.
- As before, the keyboard goes to the second PC as soon as the program starts - with `neuro play` that is every start and every Start.

