# PLAN-simulator: the manager's handover

Asked for by the user on 2026-12-27 ("record everything from the session that is important for the rest of the plan execution in detail to a file, then give me a prompt to resume work after clear").
Written 2026-12-27 21:20, last changed 23:46, by the manager that ran steps 1 to 10. The plan itself (`PLAN-simulator.md`, on `sim-build`) stays the one source for decisions, gates and results; this file holds what a new
manager needs beside it: where things stand, what to do next in order, how the work was done, and the traps. Where the two disagree, the plan is right. Update or delete this file when it is overtaken.

## 1. Where it stands
- Steps 1 to 10, and the repairs 5b and 7b to 7e, are done and filed (`docs/plans/simulator/step-*.md`). The user can play, watch the bot, compare settings, film and run the exam.
- **The validity gate is met but for one row, the user's own 15 minutes** (the sitting). Blind: Beeperz on The Murky Swamp II, live 44,520 EXP an hour against 46,198 (-3.6 %); a second blind hunt of 52 minutes 44,585 against 46,672 (-4.5 %). Not blind, on the last code (7e): Neuralz on Henesys Hunting Ground II +0.2 %, the Swamp -3.2 and -2.6 %.
- **"What are we missing" is answered** (the user's own session, Opus max: `step-7-missing.md`; mine: `step-7-audit.md`, `step-7-henesys-hits.md`, `step-7-wasted-throws.md`, `step-7-close-shots.md`, `step-7-swamp-hits.md`). Hits and contacts agree on the Swamp (6.15 a minute on both sides); Henesys' lack of hits is
  most likely chance; the live bot wastes more throws (11.0 % at nobody against 7.7 %), about half of that because the simulator turned him too easily.
- **The second round, 7e, is done; the commit to freeze for PLAN-movement's MV-4d is 3f59cf4a** and stands in the status block. Its report: `step-7e.md`; what still differs from the game is listed in the plan's entry "7e".
- **What is left (2026-12-28, evening): only the merges of `sim-build` into the other branches, on the user's word.** Step 11 is done, the old simulator is gone from `sim-build`; sections 3 and 4 are history.

## 2. What runs
Nothing. No subagent of the last manager's session is running; every report is filed, everything is committed and pushed.

## 3. What to do next, in order
1. **The sitting,** when the user says so: section 4. Prepare it first (the points marked "before").
2. **What feels wrong to the user in the sitting** becomes one repair step with a gate, before step 11. If it changes a rule of the engine: 3f59cf4a stays the commit MV-4d froze; say in the status block that a newer one exists and what differs.
3. **Read the gate's last row** (their 15 minutes) and write it into the plan. If it misses by more than 10 % of the gate, it goes to them with the numbers; what the plan says of the validity gate ("Decisions in force": PLAN-movement's M1 and PLAN-utility's rule 9 stay in force until it is met AND the user says so) is then theirs to
   decide: ask them for that word when the row is met.
4. **Step 11, the replacement,** only when PLAN-movement's MV-5 is closed or the user says so. Its prompt is in the plan. Add to it: today's rules live in `tools/sim/old_rules.py` (goes with it); `neuro/runtime/door.py` was cut out of `hunt_utility.py` word for word and may conflict in a merge; CLAUDE.md needs lines for
   `neuro sim`, `--settings`, `neuro sim run | compare | film | exam`, `neuro assets look [--all | --parts]`, `neuro/sim/` (with `maps.py`, `app/`, `env.py`); `docs/sim_env.md`; HANDOFF's "No simulator engine now" is out of date (the director's).
5. New live hunts of the bot (MV-4c, MV-4d, MV-5) are worth a blind forecast each (section 6): all hunts read so far have been used and are blind no more. Line 1 and Ant Tunnel IV's marked floors are no fair tests (other players).
The live figures to hold any later change against are in the plan's entries "Beeperz's Swamp hunt", "The 52-minute Swamp hunt" and "7e". Compare parts, never only totals: twice a total agreed through two errors.

## 4. The sitting, about 45 minutes, the user at this PC
Start: in `C:\Users\Yoav\dev\neuro\.claude\worktrees\sim-build`: `C:\Users\Yoav\dev\neuro\.venv\Scripts\python.exe -m neuro sim` (Esc: the menu; `--help`: the keys and the Sticky Keys warning).
0. BEFORE: no hunt running; the numbers of `git log -1` and the tests; start the app once yourself off screen (`QT_QPA_PLATFORM=offscreen`) to see that it opens; the pet, the turn and Dark Sight are new to them.
   DONE 2026-12-28 00:30: the code is 3f59cf4a's (only documents since), its 21 test files green; the app opens off screen on the Swamp, Ant Tunnel IV and Henesys in 0.3 to 0.5 s, Beeperz 34, nothing marked as changed; Sticky Keys' shortcut is off.
   To do at its start: the user closes the simulator's window open since 2026-12-27 16:43 (514c6e6c, code before 7e); no hunt and no MV-4d job on this PC.
   Their practice in that window, read by `--mine`: 6.8 min of play in bursts, 31,721 EXP an hour, -42.5 %. No reading of the gate (old code, under 10 min of play), but tell them before the fifteen minutes: play without long rests, as on a recording.
1. The program: `F:\dev\maple-corpus\work\simulator-plan\manager\lit.py --lit`, from `sim-build` (without `--lit` it only tries itself, off screen); its result: `...\simulator-plan\sitting\lit.json`. The 20 minutes with keys in that old window, on this lit screen: 0.013 % of the gaps over 25 ms.
   A lit screen, one minute, nobody plays: three times 20 s with posted keys, at most 1 % of the pictures more than 25 ms apart; the delay from a key to the picture (`tools/sim/s2_gate.py window` is the off-screen form; the lit one has to be run and read by the manager).
2. Look and feel, ten minutes on Ant Tunnel IV and Henesys Hunting Ground II: following after a hit, the moment a mob dies, mobs that take two throws. New since they last looked: the side a hit throws him to, mobs crossing between floors, the turn at the 30 ms step (a late walk key now throws the old way: tell them, or it
   will feel like a fault), Dark Sight's look (made up), the punch, the pet drinking 0.4 s after a touch, jump and throw pressed together.
3. **Fifteen minutes of hunting for EXP: the gate's open row.** Read by `neuro sim exam whole --mine PLAY.jsonl` (plays are logged in `F:\dev\maple-corpus\work\sim\play\`), within 15 % of the user's own recordings, one rest rule on both sides. On Line 1: K1 41,438 and REF 38,522 EXP an hour of play.
   **ANSWERED 2026-12-27: on The Murky Swamp II** ("Yes murky swamp II"). The yardstick, fixed before they play: the mean of K3 (58,464 EXP and 1,198 kills an hour of play, 28.3 min) and CF, the careful one (51,784 and 1,058, 21.5 min) = 55,124; within 15 % = 46,900 to 63,400. Beeperz at level 34 (menu: character, level 34;
   Claw Mastery 11), as he was on both. The map is in the exam since 41f8a66c, and
   `--mine` was tried on a real log of theirs. On CF he became 35 at 458 s; level 34 is his profile's own number, so the output marks nothing.
4. The menu (another claw, another level), one experiment of two settings, one video: twenty minutes. Ask also: does the figures' plate at the right of a film cover too much?
Things they said that belong here: on Line 1 they felt the simulator misses late jump-shots; 7d confirms the band's lower edge there is 8 px [2.5, 14] too strict, cause not found, nothing changed.

## 5. What the user decided or said in this session (all in the plan; here so that nothing is asked twice)
1. Unattended, the manager decides; only the critical list goes to them. "good calls, proceed" on how the 10 % and the medians were used.
2. **The 10 % relaxation was used on one row only:** mobs in view on K1 / REF, 0.890 / 0.888 at step 7, 0.874 / 0.873 after 7d (0.90 asked). M2's kills (0.026 under today's, 0.02 allowed) went to the user, who accepted. Keep listing every use to them.
3. "relax the quiet pc rule, we can run if there are sessions in parallel"; later "You can use any (sane) number of agents and have cpu and gpu priority above everything else, speed is important". Applied: up to 20 processes together; while a hunt or a recording REALLY runs 4 at idle priority. An open `neuro play` limits nothing.
4. The gate's Beeperz row is The Murky Swamp II, not Line 1. "No, leave other players kills": others' kills are never given to the exam; do not propose it again.
5. Marked floors on a big map come out far too low (Ant Tunnel IV: 4,239 against 51,922 live): the simulator has no other players, by their decision. Told to them; the simulator is not to be used there.
6. Told to them on 2026-12-27, for PLAN-movement, no answer yet: MV-5 asks 33,358 EXP an hour on Line 1, where the live hunt with other players brought 29,871, so it may fail because of others; they might move that gate to the Swamp. It is that plan's to decide.
7. JenkinsJob2's stars on 12-11 / 12-12 stay NOT FOUND ("Either Wolbis or Subis, can't remember"). Beeperz is level 35 with Claw Mastery still 11 (3 points not spent), DEX 35 + 2; a new claw and the points come after MV-5: then his profile changes, and forecasts of older hunts need the recorded copy.
8. They test ideas themselves and send footage; they want each hypothesis tested, not believed. Reports to them: short, plain, tables, what it means for them, what waits on them.

## 6. How the work is done here
- **An executor** is started with the Agent tool (general-purpose, `model: opus`, the step's effort), one at a time in `sim-build`; a read-only search beside it is an `opus-dev`. All briefs of this session are in its transcript; two are saved (section 2) and are good patterns.
- **Its report is filed word for word** with `manager\hand.py TRANSCRIPT.jsonl DEST TITLE START MARK` (the transcript is `C:\Users\Yoav\.claude\projects\<project>\<session>\subagents\agent-<id>.jsonl`); then the step's entry and the status block with `manager\plan.py SPEC.json` (it refuses a status block over 2,000 characters and
  a lost heading). Folder: `F:\dev\maple-corpus\work\simulator-plan\manager\`.
- **Commits:** the plan file and the reports alone, by name; an executor commits in the same worktree at the same time, so look at `git log` after each commit.
- **A blind forecast of a coming hunt** (done twice, 40 to 60 minutes with 2 workers, much faster now): get the settings, not the results (command line, level by the HUD's HP, EXP, potions, the code's commit); add the hunt to `neuro/sim/data/hunts.json` ("WRITTEN ... BEFORE"); run ALL `tests/test_sim_*.py`; commit; `neuro sim
  exam whole --hunt NAME`; write the figures into the plan; only then the go. A frozen engine for a hunt: `git worktree add --detach F:\...\engine_<why> <commit>` and `manager\fc.py`.
- **Hits of a live hunt** are counted by the bot's newer counter (`HitWatch`, with the pet's hidden ones): `manager\recount3.py`; other players' kills: `tools/sim/s7_gate.py others` (`manager\oth4.py` for one hunt).
- **Messages to other sessions** are held when the permission modes differ; the user then has to approve or carry them over. PLAN-movement's manager reads our status block instead: keep "Touches other plans" true.

## 7. Traps met, so that they are not met again
- A replaced paragraph once took the plan's "Stop rules" with it (no blank line after an insert): read the diff of every plan commit, not only its numbers.
- `exam.tree_of` breaks when two processes build the same tree; build it once first.
- `Held(need=True)` counts a cast as 1 HP: no mob is thrown back or shows its hit body; never use it for geometry.
- Hits come in chains: a run's count varies 1.8 times as much as plain counting says. Judge by the runs' own scatter.
- One live hunt of 20 minutes says little about hits (3.5 a minute, then 4.2 on the same map and code).
- Two counts that share throws must not be added (1 of 11, not 1 of 17).
- After a commit that touches `hunts.json` run every `test_sim_*` file, not only `test_sim_exam.py`.

## 8. Cleaning up, when space or order asks for it (F: had 69 GB free on 2026-12-27)
- `F:\dev\maple-corpus\work\simulator-plan\s7\engine_before_7d` is a git worktree (detached at 02b62361): `git worktree remove` it, do not just delete the folder; the forecast of the 52-minute hunt was made with it.
- `s5\snaps\r0_step4` holds a link to `assets`: take the link away before that folder is deleted. (`s5b_before` and `s5b_after` have lost theirs already; it must be put back before they are run.)
- May go: `s6\corpus\work\sim\d_keep` (1.4 GB), `runs\` in `s7\swamp_hits`, `s7\missing`, `s7\wasted`, `s7\hhg2_hits`, `s7d`; `s7\close_shots\new` (most of 4.5 GB); old folders in `F:\dev\maple-corpus\work\sim\exam\trees` and `forecasts` (not the ones the plan names: `swamp_dd96392d60`, `swamp_52_min_c21dba0ae1`).
- The worktree `sim-plan` holds an old copy of the plan; nothing is written there any more.

## 9. Open ends nobody works on
- Line 1's lower edge of the throw's band (8 px too strict). It would settle it: about 40 standing jump-shots there with 50 to 90 ms between jump and attack at a Bubbling 60 to 90 px away; the same at a lone, unhit Ligator.
- A mob's body lies on him longer live (3.1 s a minute against 2.1, 2.6 after 7d) at as many contacts.
- NOT FOUND, named in the reports: both walk keys down on the ground; how flying kinds follow; which hops end on another floor; the EXP a death costs; whether a timed mob takes one of the map's places; what throws him when neither he nor the mob moves. The plain throw is not built (meowdb has its formula, about 72 are on footage).
- JenkinsJob2's throws stay outside (0.86 to 0.88 of the real kills): the one tape of nine that misses; other players do not explain it.
- Faults of the bot found on the way are listed for PLAN-movement in the plan, "What it changes in other plans".

## Last update
2026-12-28 15:39: step 11 done and merged into `sim-build`; at most 10 Python processes at once (the user). Before that, 2026-12-28 10:59: the sitting done, 8b done, nothing runs. Before that, 2026-12-28 00:40: the sitting is prepared (section 4, "DONE"), not started. F: has 46 GB free. Before that, 2026-12-27 23:46: 7e judged and filed, 3f59cf4a named for MV-4d, no job runs; the simulator's tests all green on that code (the manager's own run). SAFE TO CLEAR.
