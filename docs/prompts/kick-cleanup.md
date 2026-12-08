# Clean-up: delete the kick work, every worktree, the kick data

Run as: Opus, medium, in the MAIN folder `C:\Users\Yoav\dev\neuro` (on `dev`), never from a worktree. The user's
words (2026-12-08): "delete the 4 kick branches, and all the worktrees, and created assets related to kick, and kick
related plans". Delete this file at the end.

## What goes
1. **Branches, local and on origin:** `arduino-kick`, `arduino-kick-plan`, `kick-hunt`, `kick-watch`.
   Unmerged commits are lost with them: write their tips into the final report so a SHA can still be revived
   for a while (`git branch NAME SHA`): arduino-kick 747dde3, arduino-kick-plan c674882, kick-hunt b903729,
   kick-watch 613b13b (check them again with `git rev-parse` before deleting).
2. **Every worktree under `.claude/worktrees/`:** `arduino-kick`, `arduino-kick-plan`, `kick-hunt`, `kick-watch`,
   `forward-cmd`, `tmp-assassin-brain`. The branches `forward-cmd` (merged into `dev`) and `tmp-assassin-brain`
   are not in the user's list: ask before deleting those two branches; their worktrees go.
3. **Kick data on F:** `F:\dev\maple-corpus\kicks\` (the recorded kicks, kicks.jsonl) and
   `F:\dev\maple-corpus\work\arduino-kick\` (2.2 GB: step1, survey, guard_logs). Look for more: `runs\` folders of
   the kick hunts (in the worktrees and the main folder), anything named kick under the corpus.
4. **The kick plan in `dev`'s docs:** PLAN-arduino-kick.md lives only on the branches (it goes with them). In `dev`:
   HANDOFF.md's kick lines (the order table's kick row, "Kick recording", the kick plan's branches, "Merge
   `kick-watch`", D7 mentions) - rewrite them out; HISTORY.md gets them word for word (the `handoff` skill's rule).
   `git grep -il kick` also hits game data (`assets/mcw/...`, `docs/game_rules.md`): those are the game's word, not
   this work - leave them.

## Order, and what to check first
1. **Nothing may be running from a worktree.** Check the processes (`Get-CimInstance Win32_Process`, the command
   lines): on 2026-12-08 `neuro forward --arduino COM8` was running (PID 7664, since 10:12) and a Claude daemon had
   been started from `kick-hunt`. Other Claude sessions may be open in the worktrees. Ask the user to stop each one;
   never kill a process yourself.
2. **The `assets\scene` junctions** in `kick-hunt`, `kick-watch`, `tmp-assassin-brain` point at the main folder's
   `assets\scene`. Remove each junction FIRST, by itself (`cmd /c rmdir <worktree>\assets\scene`, no `/s`), and check
   that `C:\Users\Yoav\dev\neuro\assets\scene` is still whole. A recursive delete through a junction wipes the main
   folder's scene model.
3. `git worktree remove <path>` for each (each had 0 uncommitted files on 2026-12-08: check again with `git status
   --short --ignored`; ignored `runs\` output = ask), then `git worktree prune`; `.claude/worktrees/` ends empty.
4. Delete the branches: `git branch -D` + `git push origin --delete`.
5. Delete the F: folders (a list with their sizes to the user before, in the same message as step 1's ask).
6. HANDOFF.md / HISTORY.md on `dev`, delete this prompt file, commit + push on `dev` (docs only, no pytest).

## Done
`git worktree list` shows only the main folder; `git branch -a | grep -i kick` is empty; the F: kick folders are
gone; HANDOFF.md names no kick work (under 150 lines). Report: what was deleted, the four SHAs, what was kept.
