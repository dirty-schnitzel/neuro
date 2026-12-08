# Code review: branch `forward-cmd` before it merges into `dev`

Run as: Opus, medium. Work in the branch's worktree, `C:\Users\Yoav\dev\neuro\.claude\worktrees\forward-cmd`
(do not switch the main folder's branch). Delete this file when the review is done and the branch merged.

## The goal
Find the real bugs in `git diff origin/dev...forward-cmd` before the user merges it, with a failing test for each,
and fix the ones the user OKs. The user has used `neuro forward` by hand for hours (2026-12-07 / 08): "it's working
great". So look for what hours of typing do not show: races, a key left down, the keyboard left dead, an exit path.

## What the branch holds
1. `neuro forward --arduino PORT [--arduino-tick MS] [--switch-key NAME]` (a0929a6, c15ca81, 3b05ed8): this PC's
   keyboard types on ANOTHER PC, the one the Leonardo's USB plug is in; no game window, no bot.
   - `neuro/forward.py`: `Forwarder(remote=True)` (no echo recorded, every repeat of a held key swallowed),
     `set_enabled`, `KeyHook.handle` / `take_switch` (the switch key, Print Screen by default, caught in the hook
     and kept from both PCs), `SWITCH_KEYS`, `remote_loop`, `run_remote`. `neuro/__main__.py`: the subcommand.
   - Why the switch is in the hook: the user's Keychron has no Pause (its key sends Win + C, seen with a
     listen-only hook); polling GetAsyncKeyState is gone.
2. `leonardo: a lost link says what kind of loss it was` (71c0f01, written by another session): the commands left
   open with their age, a probe `R` past the lost flag (`Leonardo._probe`, on the heartbeat thread or at `close`),
   a failing read loses the link with its reason, and a race fix (the "answer owed" mark set before the write).
   Its reasoning: `docs/arduino.md`, "A lost link says what kind of loss it was".
3. `forward: every line of neuro forward says the time of day` (`stamped`, the commit after 18671c5).

## Read first
`neuro/forward.py`'s docstring (THE RULE; the remote paragraph), `neuro/leonardo.py`'s docstring, `docs/arduino.md`
(the table at the top, the forwarding section, the lost-link section, "Not checked yet"), `REPORT-arduino-review.md`
(the earlier review: its findings 3 and 5-9 are known and open - do not report them again unless this branch makes
them worse). Tests: `tests/test_forward.py` (the last block is the remote one), `tests/test_leonardo.py`.

## Where to look hardest
- Threads: the hook thread, the reader, the heartbeat (now also probing) and the main loop share `Leonardo.keys` /
  `lock`. Can the probe, a dead-man answer and a forwarded key interleave into a key left down on the other PC,
  or a deadlock (`keys` is taken before `lock`, never after)?
- Every exit of `run_remote`: Ctrl+C while off, the console closed with the mouse (the hook dies with the process),
  a lost link, a failing hook start. Is the user's keyboard on THIS PC ever left swallowed?
- Switching off while keys are held; the switch key pressed while another key is held; a key-up arriving after the
  switch; a key held across a dead-man.
- `--forward-keys` in `serve` (one PC) must be unchanged: `remote=False` paths and the default `switch_vk=None`.

## How
`/code-review` on the branch's diff (`git diff origin/dev...forward-cmd`) is fine as a start; check each finding
yourself. For each real one: the concrete sequence of events, a test that fails on the branch, and the fix. Report
to the user first (short, normal technical English: what, why it matters, the fix); fix only on their word,
test-first, then prove the test catches it (revert the fix, see it fail, restore). Commit on `forward-cmd` and push.

## Done
The user has the findings; the OK'd fixes are in with tests; `pytest tests/test_forward.py tests/test_leonardo.py
tests/test_runner.py tests/test_profile.py` green (107 passed before the review). The whole suite is not needed: no
perception, brain or config change. Then the user merges the PR.

## Leave alone
The firmware, `serve`'s hunt code, the kick plan's branches (`arduino-kick*`, `kick-watch`, `kick-hunt`), and
nothing on a live board without the user at it.
