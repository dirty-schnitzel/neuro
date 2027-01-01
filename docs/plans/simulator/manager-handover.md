# PLAN-simulator: the manager's handover

Asked for by the user on 2026-12-27 ("record everything from the session that is important for the rest of the plan execution in detail to a file, then give me a prompt to resume work after clear").
Written 2026-12-27 21:20, last changed 23:46, by the manager that ran steps 1 to 10. The plan itself (`PLAN-simulator.md`, on `sim-build`) stays the one source for decisions, gates and results; this file holds what a new
manager needs beside it: where things stand, what to do next in order, how the work was done, and the traps. Where the two disagree, the plan is right. Update or delete this file when it is overtaken.

## 1. Where it stands
Everything is built, validated and in `dev` (pull request 8, 9d1912db); the last exam is met (the plan, "The last exam"). Nothing runs. Left: the user's word that the plan is closed. New live hunts are worth a blind forecast each (section 6);
the figures to hold a change against: the plan's "Beeperz's Swamp hunt", "The 52-minute Swamp hunt", "7e", "The sitting", "The last exam"; the Swamp's floor figures only as corrected in "Step 11". Compare parts, never only totals.

## 5. What the user decided or said in this session (all in the plan; here so that nothing is asked twice)
1. Unattended, the manager decides; only the critical list goes to them. "good calls, proceed" on how the 10 % and the medians were used.
2. **The 10 % relaxation was used on one row only:** mobs in view on K1 / REF, 0.890 / 0.888 at step 7, 0.874 / 0.873 after 7d (0.90 asked). M2's kills (0.026 under today's, 0.02 allowed) went to the user, who accepted. Keep listing every use to them.
3. "relax the quiet pc rule, we can run if there are sessions in parallel"; later "You can use any (sane) number of agents and have cpu and gpu priority above everything else, speed is important". Applied: up to 20 processes together (replaced on 2026-12-28 by at most 10, at idle priority: the plan, "Decisions in force"); while a hunt or a recording REALLY runs 4 at idle priority. An open `neuro play` limits nothing.
4. The gate's Beeperz row is The Murky Swamp II, not Line 1. "No, leave other players kills": others' kills are never given to the exam; do not propose it again.
5. Marked floors on a big map come out far too low (Ant Tunnel IV: 4,239 against 51,922 live): the simulator has no other players, by their decision. Told to them; the simulator is not to be used there.
6. Told to them on 2026-12-27, for PLAN-movement, no answer yet: MV-5 asks 33,358 EXP an hour on Line 1, where the live hunt with other players brought 29,871, so it may fail because of others; they might move that gate to the Swamp. It is that plan's to decide.
7. JenkinsJob2's stars on 12-11 / 12-12 stay NOT FOUND ("Either Wolbis or Subis, can't remember"). Beeperz is level 35 with Claw Mastery still 11 (3 points not spent), DEX 35 + 2; a new claw and the points come after MV-5: then his profile changes, and forecasts of older hunts need the recorded copy.
8. They test ideas themselves and send footage; they want each hypothesis tested, not believed. Reports to them: short, plain, tables, what it means for them, what waits on them.

## 6. How the work is done here
- **An executor** is started with the Agent tool (general-purpose, `model: opus`, the step's effort), one at a time in `sim-build`; a read-only search beside it is an `opus-dev`. All briefs of this session are in its transcript; two are saved in the folder below (`brief-7e.txt`, `brief-unnoticed.txt`) and are good patterns.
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
- `neuro sim exam whole` takes 1 h 40 min with its 4 workers (15 hunts, 1,056 runs; 2027-01-01). An open `neuro play` keeps it from starting, one opened later makes it wait.
- Every `profiles/**/*.toml` is in the engine's fingerprint: a level-up makes all kept forecasts stale, though it changes none of their figures (the Beeperz hunts read `recorded/Beeperz-2026-12-27`). Commit it before the exam, not after.
- 13 tests of `test_sim_lab`, `_film` and `_app` skip themselves while `neuro play` is open: read the skips (`-rs`), not only the green.
- The PC may go to sleep in a long run at night: a runner asks Windows to stay awake (`SetThreadExecutionState`).

## 8. Cleaning up
Done with PLAN-utility's 7d (2026-12-31 / 2027-01-01): its list, `F:\dev\maple-corpus\work\utility-plan\step7\7d\list.md`. Left: the worktree and branch `sim-plan`, an old copy (the user's word; not from a session started in it). Links (`assets\scene`, `assets\look`) are removed before a worktree or a code copy is.

## 9. Open ends nobody works on
- Line 1's lower edge of the throw's band (8 px too strict). It would settle it: about 40 standing jump-shots there with 50 to 90 ms between jump and attack at a Bubbling 60 to 90 px away; the same at a lone, unhit Ligator.
- A mob's body lies on him longer live (3.1 s a minute against 2.1, 2.6 after 7d) at as many contacts.
- NOT FOUND, named in the reports: both walk keys down on the ground; how flying kinds follow; which hops end on another floor; the EXP a death costs; whether a timed mob takes one of the map's places; what throws him when neither he nor the mob moves. The plain throw is not built (meowdb has its formula, about 72 are on footage).
- JenkinsJob2's throws stay outside (0.86 to 0.88 of the real kills): the one tape of nine that misses; other players do not explain it.
- Faults of the bot found on the way are listed for PLAN-movement in the plan, "What it changes in other plans".

## Last update
2027-01-01 (morning): wrapped up; everything is in `dev`, nothing runs. SAFE TO CLEAR.
