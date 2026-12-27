# PLAN-simulator: the manager's handover

Asked for by the user on 2026-12-27 ("record everything from the session that is important for the rest of the plan execution in detail to a file, then give me a prompt to resume work after clear").
Written 2026-12-27 21:20 by the manager that ran steps 1 to 10. The plan itself (`PLAN-simulator.md`, on `sim-build`) stays the one source for decisions, gates and results; this file holds what a new
manager needs beside it: where things stand, what to do next in order, how the work was done, and the traps. Where the two disagree, the plan is right. Update or delete this file when it is overtaken.

## 1. Where it stands
- Steps 1 to 10, and the repairs 5b, 7b, 7c, 7d, are done and filed (`docs/plans/simulator/step-*.md`). The user can play, watch the bot, compare settings, film and run the exam.
- **The validity gate is met but for one row, the user's own 15 minutes** (the sitting). Blind: Beeperz on The Murky Swamp II, live 44,520 EXP an hour against 46,198 (-3.6 %); a second blind hunt of 52 minutes 44,585 against 46,672 (-4.5 %). Not blind: Neuralz on Henesys Hunting Ground II -1.0 % after 7d.
- **"What are we missing" is answered** (the user's own session, Opus max: `step-7-missing.md`; mine: `step-7-audit.md`, `step-7-henesys-hits.md`, `step-7-wasted-throws.md`, `step-7-close-shots.md`, `step-7-swamp-hits.md`). Hits and contacts agree on the Swamp (6.15 a minute on both sides); Henesys' lack of hits is
  most likely chance; the live bot wastes more throws (11.0 % at nobody against 7.7 %), about half of that because the simulator turned him too easily.
- **The second round, 7e, was running when this was written** (section 2). No commit has been named to freeze for PLAN-movement's MV-4d yet.

## 2. What runs, and what happens to it when this session is cleared
Both are subagents of the manager's session. **Clearing or closing the session may end them, and their reports would be lost;** what they committed or wrote to disk stays. The user asked to stop BEFORE the sitting, so the best moment to clear is after both have reported and this file has its last update
(the end of this file says whether that has happened).
1. **7e's executor** (Opus, high) in `sim-build`. Its brief, word for word: `F:\dev\maple-corpus\work\simulator-plan\manager\brief-7e.txt`. First commit: ef086a42 (the turn). Its commits are one a part, so `git log` shows how far it got.
2. **DONE 2026-12-27 21:45, its result is part 8 of 7e (sent to the executor; not in the saved brief: see `step-7-unnoticed-hits.md`, "THE CHANGE"): the agent on hits the bot does not notice** (`opus-dev`). Brief: `...\manager\brief-unnoticed.txt`; output `...\s7\unnoticed\` (`found.md` first). Early finds: the rate at which a mob's HP meter step is never read (`UNREAD`, one in 16) is about six times too high on the Swamp (0.5 to 1.0 % live; 7b's 6 % counted steps before 0.30 s as
   unread and counted the covered mobs a second time); and at 3 % of the Swamp's casts the meter seems to RISE, because the bot holds another mob's HP, nearly all in stacks. The simulator has neither right.

If they were cut off: look at `git status` and `git log` in `sim-build` and at the two output folders, then start each again with its brief plus "done so far: ...; do not redo it". An uncommitted half of a part is finished or thrown away by the new executor, not by the manager.

## 3. What to do next, in order
1. **Judge 7e.** Its gate stands at the end of its brief. Check yourself before accepting: `git status` clean; the protected files unchanged against `movement-build` 8a39f125 (`git diff --stat 8a39f125 HEAD -- tests/arena.py tests/arena_floors.py tests/world tests/mover_world.py neuro/nav neuro/brain neuro/motor` is empty);
   ALL `tests/test_sim_*.py` and `tests/test_window.py` alone; read the exam's report. Hold its tables against the live figures:

   | The Murky Swamp II, Beeperz | Live (both hunts, 67 min) | Simulated before 7d |
   |---|---|---|
   | EXP an hour | 44,520 / 44,585 | 46,198 / 46,672 |
   | Contacts / hits a minute | 6.15 / 4.02 | 6.15 / 4.31 |
   | Casts a kill | 2.38 / 2.37 | 2.25 |
   | Wasted by the bot's log, % of throws | 15.5 | 12.3 |
   | ... a mob was hit all the same / nobody was hit | 4.5 / 11.0 | 4.6 / 7.7 |
   | ... of these he threw the other way | 2.45 | 0.93 |
   | Failed moves in 10 minutes | 2.9 / 0.2 | 0.5 |

   Henesys Hunting Ground II: 145 hits in seven hunts against about 170 expected; tables in `step-7-henesys-hits.md`. Two misses of 7d on the 52-minute hunt get one more look there (crossings of floors 83 -> 47, mobs on floor 96).
   **Watch for errors that cancel:** 7d's total of wasted throws agreed (15.2 against 15.5 %) while both parts were wrong. Compare the parts, never only the total.
2. **The unnoticed hits: decided, inside 7e** (`UNREAD` 0.007, the covered mobs on again with the falls lost under cover; the bot holding another mob's HP is left out). Judge the two parts apart: "no reaction though hit" live 2.57 +- 0.33 %, "no mob in the box though hit" 1.95 +- 0.28 % of all throws (a lower bound).
3. **Name the commit to freeze for PLAN-movement's MV-4d** (that plan split its step: MV-4c = how a rope wait ends, needs no simulator; MV-4d = fewer hits, waits for us). Write it into the status block's line "Touches other plans" as "mended, freeze <commit>": that plan's manager reads it there. What it may rest on: ranking
   changes of the bot by touches a kill on the Swamp and Line 1; not on marked floors of a big map (point 5 of section 5). Give it also: the new walk key alone 38 to 40 ms before the throw, and the brain should believe a turn only then.
4. **The sitting** (the plan, "The manager's authority"): section 4.
5. **What feels wrong to the user in the sitting** becomes a repair step with a gate, before step 11.
6. **Step 11, the replacement,** only when PLAN-movement's MV-5 is closed or the user says so. Its prompt is in the plan. Add to it: today's rules live in `tools/sim/old_rules.py` (goes with it); `neuro/runtime/door.py` was cut out of `hunt_utility.py` word for word and may conflict in a merge; CLAUDE.md needs lines for
   `neuro sim`, `--settings`, `neuro sim run | compare | film | exam`, `neuro assets look [--all | --parts]`, `neuro/sim/` (with `maps.py`, `app/`, `env.py`); `docs/sim_env.md`; HANDOFF's "No simulator engine now" is out of date (the director's).

## 4. The sitting, about 45 minutes, the user at this PC
Start: in `C:\Users\Yoav\dev\neuro\.claude\worktrees\sim-build`: `C:\Users\Yoav\dev\neuro\.venv\Scripts\python.exe -m neuro sim` (Esc: the menu; `--help`: the keys and the Sticky Keys warning).
1. A lit screen, one minute, nobody plays: three times 20 s with posted keys, at most 1 % of the pictures more than 25 ms apart; the delay from a key to the picture (`tools/sim/s2_gate.py window` is the off-screen form; the lit one has to be run and read by the manager).
2. Look and feel, ten minutes on Ant Tunnel IV and Henesys Hunting Ground II: following after a hit, the moment a mob dies, mobs that take two throws. New since they last looked: the side a hit throws him to, mobs crossing between floors, the turn at the 30 ms step (a late walk key now throws the old way: tell them, or it
   will feel like a fault), Dark Sight's look (made up), the punch.
3. **Fifteen minutes of hunting for EXP: the gate's open row.** Read by `neuro sim exam whole --mine PLAY.jsonl` (plays are logged in `F:\dev\maple-corpus\work\sim\play\`), within 15 % of the user's own recordings, one rest rule on both sides. On Line 1: K1 41,438 and REF 38,522 EXP an hour of play.
   **OPEN QUESTION TO THE USER, asked 2026-12-27, not answered:** play them on The Murky Swamp II instead (recommended: almost no other players on their recordings there). The yardstick by the exam's own rest rule, computed 2026-12-27: K3 58,464 EXP and 1,198 kills an hour of play (28.3 min of play), CF, the careful one, 51,784
   and 1,058 (21.5 min). If they say yes: the map has to be added to "his own hunts on a map" in `neuro/sim/data/recordings.json` (Line 1 alone is there; K3 alone or K3 + CF, decided BEFORE they play), with a test; and the gate's text in the plan changed with their words. `--mine` was tested on a made-up log only.
   They play the character as he was on that recording (K3: level 34).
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
2026-12-27 21:45: the search on unnoticed hits is done and filed; 7e still runs in the manager's session. NOT YET THE MOMENT TO CLEAR.
