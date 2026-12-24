# Plan session: movement for the most EXP an hour, passing as human (Fable, max)

A full rework of PLAN-utility's step 3 (where to go) and of the movement code under it (how to get there), on Beeperz.
You measure and prototype first, then write PLAN-movement.md: PROPOSED until the user's OK, nothing built in `neuro/`.

## The requirements (the user, 2026-12-21)
1. EXP/HOUR is the goal: "the movement should strive to maximize exp/hour within the motor and humanization limits".
2. Very efficient: "it should emulate a very skilled player".
3. HARD: passing as human - "the bot should not be discernable from a human by the movement".
4. "mistakes or non optimal moves are okay, humans are not perfect".
5. The user's footage may be used freely, but "being EXACTLY like me is not a requirement, just a guideline as an
   example human".
6. Two modes with one philosophy:
   - ROAM: the best path for as much EXP as possible on the whole map, unrestricted.
   - PLATFORM: the same, restricted to the platforms the user marks.
7. The character is Beeperz, and live runs on him are possible (this lifts "Beeperz is only recorded: no live runs",
   PLAN-motor, 2026-12-08).

So: 3 is the limit, 1 is what is maximised inside it. Agreement with the user's own choices is information, never a
gate; PLAN-utility step 3's gate (the user's next platform on >= 50 %) falls away.

## Where to work
A new branch `movement-plan` off `utility-build`, in its own worktree (no .venv there: run the main folder's
`.venv\Scripts\python.exe`). PLAN-utility.md's live copy is on `utility-build`. Never read a plan whole.

## Read
- PLAN-utility.md: the status block, "Decisions in force", Words, measurements 5-7, B1-B6, B11-B13, B16, step 3's row
  and prompt, the "For step 3" line under "Step 2b-2, the offline pass", the stop rules.
- PLAN-motor.md: E3, E4, E5 (the likeness score), E7. REWORKS.md: the recipe and "2. Execution".
  docs/state_model.md: sections 1-2. docs/game_rules.md: movement, ropes, spawning. .claude/rules/brain.md.
- Code: brain/travel.py, brain/moves.py, nav/navmap.py, nav/sim.py, track/graph.py, spawns.py, players.py, facts.py,
  motor/gestures.py, brain/utility/ (tiers.py, situation.py, value.py; combat.py's docstring), runtime/goto.py,
  brain/v2/targeting.py and trips.py, brain/v3/goals.py (HuntArea), tests/arena.py, tools/nav/sim_tour.py,
  tools/brain/proto_where.py and likeness.py.

## What is known (check a number before the design rests on it)
- PLAN-motor leaves the logic of travel.py and moves.py as it is, and step 3 reuses both unchanged: no plan has looked
  at how good or how human the movement is. PLAN-motor's likeness score judges the keys, not the path.
- moves.py and nav/sim.py hold fixed numbers from the spearman's time: walk and climb 125 px/s, a jump tap of 0.17 s.
  Beeperz's walk was measured at 150.6 px/s without Haste; the final state has Speed 140 and Jump 120. The facts
  registry calculates these per character.
- Beeperz now: assassin, level 33-34, Steel Titans, reach 400 px, Haste 1 and Claw Booster 1. Haste changes his walk,
  climb and jump while it runs (100 s): links' seconds, take-off points and which jumps reach must follow the facts
  registry during a trip, not only at its start.
- Buffs are PLAN-utility's step 5: until then the bot plays without Haste and Claw Booster. Every comparison with the
  user's EXP an hour says which buffs were up.
- Old results: the last `goto` test 11 of 11 trips, 45 of 56 moves right first try (runs/g4); a later v2 hunt 103
  trips, none failed or stuck. The user: v2's navigation "was pretty good" with the spearman. HISTORY.md also has
  freezes at ladder tops and at floor ends.
- The tracker's graph has its own nodes but takes navmap's links. docs/state_model.md leaves correct drop and fall
  links and per-move costs to "the brain rework": decide whether that is here.
- PLAN-utility's rule (B3, B6: EXP less priced time, two platforms ahead) was never graded in that form.
- The user leaves the floor at its end rather than shorten the gap: 330 of 799 such landings on the reference are on
  another floor. Combat's floor-end rules were made for one-platform play.
- Platforms can already be marked (serve's F9 / F10, `--area`, graph node ids).
- PLAN-utility stop rule 9: the arena's EXP is never reported as a result. It has no calibrated respawn.
- Combat's live gates ran on JenkinsJob2 only: the plan's first live step on Beeperz also shows Combat on him for the
  first time.
- Carried from step 2: a shot in a hop to another floor, a shot from a rope, the repeat cast at a mob a star in flight
  will kill, the turn made in the last 0.3 s before a cast.

## Ask the user first, all together, before measuring
1. (Answered, the user 2026-12-22: platform mode is tested on Ant Tunnel IV, roam on Line 1 <Area 1>.) Which
   platforms of Ant Tunnel IV does platform mode's live gate mark?
2. (Answered, the user 2026-12-22: "The ant tunnel and line 1 recordings can be considered a skilled player - a more
   skilled player perhaps makes less mistakes and is slightly more efficient and faster". So the user's Ant Tunnel IV
   and Line 1 play is the skilled baseline; "very skilled" = the same play with fewer mistakes, slightly more efficient
   and faster - not a different style.) What do you see bots do that gives them away?
3. (Partly answered, the user 2026-12-22: "I target clusters of nearby mobs that will yield lots of exp, if there are
   none I travel to a known platform where there should be" - a seen cluster first, else a platform known to hold
   mobs; measure both against the captures.) When do you wait for a respawn instead of moving on?
4. (Mostly answered, the user 2026-12-22, platform mode:) it may cross unmarked platforms on its way, and it shoots
   mobs it meets on the way. When the marked platforms are empty it stays: it waits, or does human-like idle actions
   such as jumping in place or walking - it does not leave for unmarked platforms. Still open: which mode is the
   default when nothing is marked?
5. (Answered, the user 2026-12-22:) the utility brain does not move between platforms at all yet. Brain v2's tells:
   missing ropes again and again; walking straight to the next place the instant a kill ends; no jumping while
   travelling; "overall very fast methodic behavior". The utility brain's Combat partly fixed these; the movement
   between platforms must avoid them too - the bot's own tells for test H, and its design.

More Beeperz footage can be asked for. Ask early, once, and exactly: the map, the minutes, the label and what it will
settle. Keep one recording out of every fit, for grading. Already suggested to the user: 20-30 minutes on Line 1
<Area 1> on another day than the reference, and 15-20 minutes on Ant Tunnel IV (its two captures are from November,
with the slower claw Meba). Check the bank for them first.

## Measure (existing captures and their kept replays, no game)
Beeperz, each read with its own recorded state (`profiles/recorded/`; the three of November have the slower claw Meba):
`20261210_103325_2#0` (Line 1 <Area 1>, 80.9 min, a single sitting), `20261126_200826_2#0` and `20261126_202434_4#0`
(Ant Tunnel IV, 7.6 and 6.5 min), `20261127_235920_1#2` (The Murky Swamp II, 7.3 min). The spearman's
`20261121_000219_2#0` (Line 1, 30.6 min) serves for the map and its respawns, not as an example of movement.

- **A. Where the EXP goes:** split the user's time into shooting, travelling with and without shots, waiting, detours
  and recovery. Which losses are the largest, and so what better movement could win at most.
- **B. How mobs come back:** where, how soon, how many at once (meowdb: 5 s cooldown, map capacity), checked on the
  kept replays. Any route for the most EXP rests on this.
- **C. A way to compare movement policies by EXP an hour offline:** the arena or the sim with B's respawn. Prove it
  first: the user's own route played in it must give about the EXP an hour they really had, on a capture it was not
  fitted on, and the error is stated. If it cannot be proven, say so and say what decides instead (live A/B runs, how
  long).
- **D. Policies in it:** the nearest platform, v2's cost in seconds over all tracked mobs, B3's rule one and two
  ahead, a planned circuit, a longer look ahead with respawns - each in roam and in platform mode, the user's play
  beside them.
- **E. How moves are made,** user against today's bot on the same links (walk, jump, drop, fall, grab, climb, leave a
  rope): seconds, take-off points, stops, corrections, failures, shots on the way. Then the fastest a hand can do each
  within the Motor's limits.
- **F. The graph:** links the user takes that it lacks, links it offers that do not work, how far its seconds are off.
- **G. REWORKS.md's idea:** predict our position each tick from the keys held and compare it with the tracker. How
  soon does it catch a missed rope, a knockback or a dropped key, against today's timeouts?
- **H. What tells a bot's movement from a human's** (requirement 3). Propose the test before the design: features of
  the path and its timing (repeated routes and take-off points, reaction times, hesitations, corrections, exactness,
  reactions to things a human could not have seen), a classifier on held-out stretches, and its floor from the user
  against themselves on other days. One person is a small sample: check whether the other players the tracker follows
  can serve as more humans (positions only, no names). The test must not punish "skilled but not like the user".

Say so if the data refutes an idea, the user's included. Fit on one capture, grade on another.

## The plan must decide, each with its evidence
- The policy for roam and for platform mode: one algorithm with a restriction, or a reason for two. The wait, the
  sweep of a long floor, coming back after being thrown off the marked platforms.
- What the bot may know: only what a player could see or remember, or everything the tracker holds.
- Movement: correct moves.py and travel.py, or replace them; what is kept by name.
- How movement and Combat share the body: shooting while travelling, when a trip may change (never in the air), after
  a knockback, the floor-end rules once floors can be changed.
- Where human variation comes from: varied routes, take-offs and pauses at the least cost in EXP. Whether mistakes
  need adding on purpose or happen enough by themselves. What the likeness dial means for movement.
- What human limits cost in EXP an hour: the best policy without them beside the chosen one.
- Whether links, move costs and the sim are corrected here, and how much of it.
- What the brain asks of the Motor: which gestures exist, which are missing.

## Constraints
- Everything is an option scored inside the two tiers; no second brain. The keys go through the Motor. The input is
  the tracker's state, not world.py.
- No number of one character, Beeperz included, in code or gates: the facts registry, a measured value or the style
  file. In the arena the design also runs with JenkinsJob2's and the final state's facts.
- No fixed timings, no left-right-left-right, only input a real hand could make.
- The brain's p50 stays at or under 0.6 ms a tick, the bot looks 30 times a second; a slower planner may run beside
  the tick if the tick never waits for it.
- goto and brain v2 keep working until PLAN-utility's step 7.
- Loot, buffs and rests are steps 4 and 5: design the seam they need (a rope to rest on, a sweep of drops), not them.

## Output: PLAN-movement.md
- A status block and "Decisions in force" as claude_architecture.md section 10 has them; the measurements with method,
  sample size and spread; the design; stop rules; the questions left for the user, each with a recommendation.
- Steps of one executor session each (Opus), with a gate, an effort and a prompt. The first step already gives a bot
  that farms several platforms live in both modes; the later steps make it better.
- Gates, live on Beeperz: "works on any character" (0 deaths, 0 stuck, platform mode keeps to its platforms by the
  user's answer 4, route seconds against the graph's); EXP an hour, by C's method and live, with how long a run must
  be to show a difference and the other players in view reported; passing as human, by H's test AND by the user's eye
  on clips they are not told the source of. The last is pass or fail.
- What it replaces in PLAN-utility (step 3's row, B6's hop and wait, step 3's prompt) and what steps 4 and 5 need from
  it. Do not edit PLAN-utility.md: its manager does that after the user's OK.

## How to work
Each measurement that needs 3 or more calls goes to a subagent (Opus or Sonnet, medium), the known ones in parallel;
reports come back as text, scripts stay in `tools/nav/` or `tools/brain/`, outputs in
`F:\dev\maple-corpus\work\movement-plan\`. One GPU job at a time. Show the user A, D and H before writing the design.
Commit and push on the branch, no Claude attribution. End with the `handoff` skill.
