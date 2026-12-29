# Plan session: the simulator - one engine for play, experiments and, later, training (Fable, max)

You review the simulator we have, measure and prototype, then write PLAN-simulator.md: PROPOSED until the user's OK,
nothing built in `neuro/`. The user cancelled the rule "no simulator engine now" on 2026-12-25: "I want to cancel my rule
about not working on the simulator. Now is the time to start planning". Older texts that still say otherwise (HANDOFF.md
"Parked", HISTORY.md, docstrings) are out of date on this point.

## The requirements (the user, 2026-12-25)
1. **Start from what exists:** "review the existing simulator in this branch, it was already improved and maybe can be
   improved even further".
2. **Training later:** it "should also be able to be used to train AI models down the line".
3. **A full app:** "with UI, visualization and control over the experiments, and recording videos of them".
4. **Control over the environment:** choose the map; change the character "and all of its skill gameplay mobility should
   come with it"; change the spawn rate; change the mobs' speeds and attributes; "and more, basically controlling the
   environment".
5. **Playable:** "openable, playable with default keybinds (take beeperz keys) and the game sprites".
6. **One map at a time:** the world map is not rebuilt, "the simulator opens per map".
7. **Videos** of experiments, "at various speeds".
8. **UI:** "an overlay with menu to change controls, maps, character and run experiments".
9. **No loot:** "no loot or drops for start, loot later down the line after re evaluation". No loot figure in the results either.
10. **Results:** kills, EXP an hour and the things simulators usually track: "compile a good starting list".
11. **The same engine without visualization,** for light, fast experiments: "it can't be slower than today's simulator".
12. **How it is built:** "the steps will be executed one after another by a manager session - it will take the decisions I
    usually take unless of utmost critical importance that really needs my eye".
13. **It replaces our old simulator:** "it will be used by neuro, not necessarily the same app. I mean it will replace our old
    simulator". So neuro's tests, forecasts and gates run on the new engine at the end of this plan, and the old one is gone.
    The replacement is steps of this plan with gates of their own. The app may be a program of its own.

## Where to work
Branch `sim-plan` off `movement-build`, in its own worktree. It has no `.venv` (run the main folder's
`.venv\Scripts\python.exe`) and needs `assets/scene` linked in from the main folder. PLAN-movement's step MV-3 is running in
`movement-build`: do not touch that worktree. Never read a plan whole.

## Read
- The simulator: `tests/arena.py` (one floor), `tests/arena_floors.py` (a whole map), their docstrings first; `tests/world/`;
  `neuro/nav/body.py`, `links.py`, `camera.py`; `nav/sim.py` (the old one: who still uses it?); on `movement-build`,
  `tests/mover_world.py` (MV-3's, being written).
- Its tools: `tools/brain/sim_forecast.py`, `sim_exam.py`, `sim_clocks.py`, `mob_census.py`, `world_blows.py`.
- `docs/plans/movement/step-MV-2-1.md` whole: how the simulator was corrected, its exam, its weak spots.
- PLAN-movement.md: the status block, "Decisions in force", the stop rules, "The amendment of 2026-12-23" sections 4, 8 and
  9, evidence "C" (comparing policies offline: NOT PROVEN) and "B again" (how mobs come back).
- `docs/game_rules.md`; `docs/state_model.md` (the state a tracker, an engine and a model share); `.claude/rules/gamedata.md`.
- For the picture: `neuro/scene.py`, PLAN-livemap.md section 2 and `tools/livemap/proto.py` (the map and the mobs drawn from
  the client's assets), `assets/README.md`. For the app: `neuro/dash/` (PySide6; its lessons are in PLAN-dashboard.md).
- `neuro/profile.py`, `neuro/track/facts.py`, `profiles/`: what a character is.

## What is known (check a number before the design rests on it)
- Today's simulator is a test fixture under `tests/`. It runs the real brain and Motor on a fake clock in a world of measured
  rules: our body, spawn rounds, the mobs' walks, blows a kill, touches, the game's camera, the card's delay. About 40
  files import it.
- Its docs give about a minute for a 15-minute run with the brain in. How much of that is the world and how much the brain
  has not been written down.
- It passed its exam on 2026-12-24 at the least the rule takes: 7 of 10 measures of one live hunt (8 of 10 on a second).
  Known weak: too many floor changes (13.9 a minute, live 10.9); casts a kill too low; the map's fill is an input taken from
  a census, and why a real map holds fewer mobs than the formula is NOT KNOWN; no other players.
- **Its EXP and kills an hour have never been shown to match the game's.** PLAN-movement's M1 and PLAN-utility's rule 9
  forbid reporting them as results. Requirement 10 needs exactly these numbers.
- The assets hold 396 maps, 243 of them with mobs, and 245 rendered scenes; mobs have their sprites, HP, EXP, speed and
  damage. The player has one fixed sprite (`tools/livemap/player.png`): whether the client export holds enough for a moving
  character, the stars and the skills' effects is to be checked.
- Characters with a profile: Beeperz, Neuralz and JenkinsJob2 throw stars; JenkinsJob is a spearman, whose attack the
  simulator does not have.

## Answered by the user (2026-12-25) - do not ask again
1. **Loot:** none for the start, no drops and no loot in the results; looked at again later.
2. **Characters:** "star throwers" - Beeperz, Neuralz, JenkinsJob2. Leave a seam for melee, build none.
3. **What the menu changes on a character:** "level, skill levels, attribute points, gear". What follows from them (walk, jump,
   reach, attack speed, buffs, damage, accuracy, HP and MP) must follow in the simulator.
4. **Other players:** none.
5. **The maps to start with and to test validity on:** Line 1 <Area 1>, Ant Tunnel IV, Henesys Hunting Ground II.
6. **The manager's critical list:** accepted, with "you can losen gates within 10%, run them thrice".

**What answer 3 costs:** today a character's blows a kill are DRAWN from its own recordings (`tests/world/blows.json`), so a
change of gear or points would change nothing. The engine has to calculate damage and misses. Known: the formulas in
`docs/game_rules.md` F4 and `docs/meowdb.md` (claw: LUK / STR + DEX, mastery, accuracy against the mob's avoid), the mobs' defence and
avoid in the assets. Missing: the equipment's own numbers (`assets/mcw/weapons.json` has no weapon attack; its `attack` field is an
action's number - look in the client data under `C:\Users\Yoav\dev\cw-data`), and the characters' attribute points and gear, which
`profiles/Beeperz.toml` does not hold. **Ask the user for those once,** for all three characters, as a short form to fill in.
Test: the calculated blows a kill beside the recorded ones, by character and kind of mob.

Anything else the session needs from the user is asked in one message, before measuring.

## Measure and prototype (kept data and the simulator; no game)
- **A. Review of today's simulator.** Every rule in it: measured, taken from v83 or meowdb, or made up; what is missing;
  what is written twice; what ties it to `tests/`, to the brain and to star throwers. Rank the gaps by how much each moves
  kills and EXP an hour.
- **B. Speed.** The world's cost and the brain's cost per simulated second, one run and many at once, on a quiet PC. This is
  the baseline of requirement 11, so state the exact command. Then what a world without the brain could reach, since
  training needs that number, and whether one engine can serve both.
- **C. Is it true?** Does the simulator give the EXP and kills an hour of recordings and live hunts nothing was fitted on?
  Give the error by map and character, with its spread, on the three maps of answer 5. If the user's own play is needed as the policy, say how it is
  replayed. The outcome decides what the app may claim: an absolute number, a comparison between two settings, or neither.
- **D. The picture.** A prototype window on one map: scene, mobs, player, stars, camera, at 60 frames a second; its CPU and GPU
  cost; video written faster and slower than real time. Compare the graphics choices by numbers, PySide6 first since
  it is already here.
- **E. Playing it.** Beeperz's keys from his profile, the delay from key to picture, and what the user must feel to call it
  right. Prepare a five-minute trial and ask the user to play it.
- **F. The training seam.** The interface only: reset, step, seed, observation, action, end of an episode, many worlds at once.
  Compare what the tracker can really see with what the engine knows.

## The plan must decide, each with its evidence
- Where the engine lives (a package under `neuro/`, not `tests/`) and how today's users move to it: correct in place or
  rewrite, with the old and the new one compared run by run before the old one is deleted.
- **When it may replace today's simulator.** PLAN-movement's MV-3, MV-4 and MV-5 are gated on the one in `tests/`. Their
  numbers must not move under them.
- **The replacement (requirement 13), step by step.** The proposal to check and complete:
  - everything that uses `tests/arena.py`, `tests/arena_floors.py` or `nav/sim.py` today is listed (about 40 files), and each is moved to
    the new engine or named as no longer needed;
  - the real brain and Motor play in it unchanged, with the characters from `profiles/` and the facts registry; a character edited in
    the menu is a copy, the real profile is never overwritten;
  - a simulated run still writes the run folder that `sim_exam.py` and `sim_forecast.py` read. It is marked as simulated and never filed
    among the real recordings;
  - old and new run side by side on the same seeds and settings until every difference is explained; the references other plans
    rest on (Combat's one-floor numbers, the exam) are recorded again once;
  - then the old files are deleted, and CLAUDE.md's commands and code map get their lines;
  - whether the app is a separate program or a `python -m neuro` command is this session's to decide. The dashboard is not part of it.
- The layers and what each may import: rules, world, policy (user, brain, a later model), observation, renderer, app. Without
  visualization nothing of Qt or of the renderer is loaded.
- The environment's settings in one place, saved with every result: map, character, fill, spawn rate, the mobs' speed, HP, EXP and
  damage, the delays, the seed. Any run can be repeated from its file. A changed setting is marked as no longer the real
  game's.
- The starting list of results, each with its definition, reusing `sim_exam.py`'s where they exist. At least consider: kills,
  EXP an hour, casts a kill, hits taken, HP and MP used, potions, deaths, time shooting / moving / waiting, floor changes, kills
  by floor and kind, failed moves, distance, the spawn capacity used; each with its spread over the seeds.
- What an experiment is: settings x seeds x length, a comparison of two, where it runs and how it is shown and exported.
- How the simulator is kept true: an exam repeated after every change of a rule, on recordings not fitted on.
- What stays out of the first version.

## Constraints
- A rule of the game comes from our footage, then meowdb, then v83 (`docs/game_rules.md`), with its source. NOT FOUND is
  written, not filled with a guess.
- No number of one character or one map in the code: profiles, the facts registry, the map's files.
- The same seed and settings give the same run, with or without the picture.
- No game keys in code. The app never sends a key to the real game or the key board, and cannot be mistaken for `neuro play`.
- M1 and rule 9 stay in force for the other plans until this plan's validity gate (C) is met and the user says so.
- "All AI and learning options are postponed until the utility brain is functional" (the user, 2026-11-29) still holds: plan
  the seam (F), no training step.
- It must not slow a live hunt: say what may run beside one.
- Assets and videos stay on this PC and out of git.

## The manager's authority (requirement 12)
The plan has a section of this name, and it overrides the `manager` skill's "decide for the user" line for this plan only.
The manager starts each step's executor itself, reads its report against the gate, decides, writes the decision with its reason
and its evidence into the plan, and starts the next step. The user can read every decision later and reverse it.
**The gates (the user: "you can losen gates within 10%, run them thrice"), read so:** a gate that varies from run to run is run
three times on different seeds and judged on the median, all three written down - never the best of three. The manager may
accept a miss of at most 10 % of the gate's number, with its reason, and lists every such case in its report to the user. The
10 % is counted from the gate as the plan first wrote it, never from one already loosened. It does not cover requirement 11 (not slower than
today's simulator) beyond the spread of the measurement itself, nor tests that are simply right or wrong.
**The critical list (accepted by the user) - only these stop and wait for them:**
- a requirement above cannot be met or would change;
- the validity gate (C) fails by more than 10 %, or another gate would have to be loosened by more than 10 %;
- a step misses its gate twice, by more than 10 % (each time judged on its three runs);
- anything that changes another plan's gates, numbers or branch, or merges outside this plan's own branch;
- deleting recordings, results or code that others use;
- anything that needs the real game, or the user at the keyboard.

The user's trials (does it feel right, does it look right) are gathered into as few sittings as possible, and the plan names them
in advance. Work goes on beside them where it can.

## Output: PLAN-simulator.md
- The status block and "Decisions in force" as claude_architecture.md section 10 has them; the measurements with method, sample
  size and spread; the design; stop rules; the questions left for the user, each with a recommendation.
- Steps that run ONE AFTER ANOTHER, each one executor session (Opus) with its effort, a gate the manager can check alone
  from numbers, tests or a picture, and a prompt that stands on its own. An order in which the user has something to open
  and play early. Every step keeps the speed gate.
- The manager's section with the critical list, and the start line for the manager's session.
- What it changes in other plans, listed for their managers; do not edit those plans.

## How to work
A measurement of three calls or more goes to a subagent (Opus or Sonnet, medium): the question, the data, what is ruled out,
no expected answer; the report as text with method, sample, spread and "what surprised me". At most 4 worker processes at once,
idle priority, one GPU job at a time: MV-3 is working on this PC, so take B's speed numbers when it is quiet. Scripts in
`tools/sim/`, outputs in `F:\dev\maple-corpus\work\simulator-plan\`. Show the user A, B and C before writing the design. Commit and
push on `sim-plan`, no Claude attribution. End with the `handoff` skill.
