# Refinement: making the bot that works play better (a standing area, no plan)

The user, 2026-12-29: "good work, let's transition you into a permanent area of the project for future refinement". It goes on where PLAN-movement.md ended: small changes to a bot that already plays, one at a time, each
proven in the simulator, seen live by the user, kept or thrown away. A change too big for one round (a new goal, a new map kind, perception) becomes a plan of its own.

**Since 2026-12-30 all combat and movement refining is here, none in PLAN-utility.md, and it is of lower priority (the user: "movement and combat have been refined to a good state via the movement plan and are now lower priority until something comes up").** A round starts when the user brings something.

**To start or go on:** a session on the current bot's branch (the last section says which) reads this file, then the last rounds of the log. The user brings what they saw live, an idea, or "find the next"; a wish is enough.

## The loop, one change a round (the user's order of 2026-12-29, with what it taught)
1. **Measure first, on stored hunts:** what is lost, in seconds a kill or in how it looks, bot against the user's own play. Half of the ideas ended here, at no cost.
2. **Write the change and what it should bring into the log BEFORE it runs,** with the bar.
3. **Build it behind a switch, off;** tests first; switched off, a hunt is the same to the last event.
4. **Test:** 40 pairs on the Swamp, seeds 1-40, against the best version. EXP up: 40 pairs on seeds never used, and Line 1. A small effect (under 2 %) needs 160 new seeds, fixed beforehand and read once: 40 pairs show +-1.4 %, 160 +-0.7 %.
5. **A reviewer agent sees the code and the numbers, no opinion,** before anything is kept. They found a real fault in every round that was kept but one.
6. **Kept when** EXP on the new seeds is higher beyond chance, touches a kill are not higher beyond chance, Line 1 is not more than 2 % lower. A repair (no EXP hoped for): its own bar, written first. A near miss that brings the bot closer to the user's play is put to the user.
7. **The user watches it live;** their word turns the switch on and merges it.

**Asked of the user only:** a change that could look less human; one that wins EXP and costs touches; a merge; a live hunt. **What binds:** answers from the user's own times, never faster; the open loop of the shots 0.12 or less on K3, K4, N5; pauses 5.2 a minute at most; the brain's p50 0.6 ms; no map and no character by name in code; the wait under a rope's top is off since 2026-12-31 (the user; `rope_wait_px` 0, on = 20). The new claw judges.

## The tools (`tools/brain/`)
| What | Command |
|---|---|
| hunts of a version, a frozen copy of a commit | `clear_runs.py run ARM 1-40 --side COMMIT --profile Beeperz [--map 10003061] [--tune part.switch=true ...]` |
| two versions compared | `clear_runs.py pairs A B --profile Beeperz [--seeds 601-640]`: read its first line too, the hunts that STOPPED |
| where the seconds go, bot against user | `clear_parts.py --bot HUNT --user CF K3` |
| the 106 hunts for faults | `sim_forecast.py NAME --mode gate --procs 8` |
| a floor's choice in a fast model (sign and rough order only) | `clear_floor_model.py` |
Two `run`s begun in the same second on a new commit get in each other's way: start the second 30 s later. At most 8 workers, one light process beside them, nothing beside a live hunt (a `ticks.jsonl` of any worktree being written) or a card recording.

## What is open
| Idea | What is known |
|---|---|
| Fewer quick turns (one within 0.6 s of the last) | the bot 5.5-5.9 a minute, the user 3.7-4.5; all turns 23.4 against 17.6; most have nothing to do with a step away |
| A step back as a hop, turned in the air, as the user does in 23 of 62 | for looks; round 2's builder |
| A hold that goes on while its mob lives | for looks; the cause is known, 0.15 % of the time |
| Fewer moments with a mob too close for a shot | the bot gets into them three times as often; MV-4d's twelve changes brought little |
| A jump key just before a landing | on a slope 7 in 4,465 jumps (PLAN-damage D-3); on flat ground up to 19 ms early, the landing known only to half a frame: three ways out in `docs/plans/utility/step-2b-2-offline.md`, item 2 |
| Waits beside a mob (from PLAN-utility) | no second step away without a cast between (`stepped`), so a mob born beside us after a step leaves only "wait"; and "wait" costs nothing in the sums though a touch is coming. Up to 4.0 s on one floor, 1.57 at most with the mover. Also when pinned at a floor's very end with a mob behind. Reproduction: PLAN-simulator's `step-11-four-points.md`, 2 (branch `sim-build`) |
| The rhythm on one floor (from PLAN-utility) | over its 0.03 s in 3 of 60 simulated runs of the reference and 14 of 60 of the final state (worst 0.044), measured 2026-12-28 on the bot of 3aeaed7d; the cause not traced |
| A stand after a moving jump-shot begun while a potion key is down (from PLAN-utility) | it jumps without its walk key and Combat believes the key down: 10 s still, once, in the old arena (JenkinsJob2, seed 16, 2026-12-21). Not looked for on today's bot: do that first |
| The Buff goal gives its key 0.5 s to go down, a landing can take as long (from PLAN-utility) | the log then says "never went down" and "a cast nobody asked for" (the simulator, 2026-12-28) |
| A held key's second cast after the arrow changed; the side kept on a rope; an arrow dropped in a knock-back | the cases the wrong-way shots' repair does not cover |
| `utility.walk_on_joined`, built, off (pull request 5's review) | the walk through the last kill over a joined floor's seam: 128 of 1,465 ways on the Swamp; `Combat._walk_blocked` still stops 35 of them. Needs its round |
| `utility.where_forget_old`, built, off (the same) | mobs lost and seen again under new ids pile up in the memory (live, 16 minutes: 5 -> 69 remembered). Needs its round; the floor's choice rests on that memory |
| The "out of stars" stop of 2026-12-31 (`20261231_222059_card_hunt_5`, 423.80 s): right or false? | The user took it for a false alarm, then: "I think I checked the stars but not sure, we'll see if it happens again". The records speak for a real one: four jump-shots in a row cost no MP (597 throughout, no potion, buff or misread HUD), where 5 of about 4,600 others that evening did; the true case of 2026-12-26 looks the same. Nothing changed. **If it comes again: read every star stack before buying, then one Lucky Seven by hand away from mobs, watching the MP.** Evidence: `F:\dev\maple-corpus\work\utility-plan\mpstop_20261231\`. Do not excuse jump-shots near a mob: that once let a hunt run 37 s with no stars |
| The brain's time | p50 0.593 ms on the Swamp, 0.6 allowed: a change that makes the bot think more needs something made faster first |
| The user's own play with the new claw, 15 minutes recorded | would say how close the bot is; today only a reckoning, about 93 % |
| For the character: Haste 10 / 20 | simulated +3.1 +-3.0 / +4.8 +-3.2 % EXP on the Swamp |
Closed, with their numbers, not to be tried again as they were: the log's queue (leaving faster, the ropes, a floor's worth, one list of floors, staying until a floor is empty, the order of the mobs, a step away that leads to a shot).

## Where it stands
The log of every round: `docs/plans/movement/clear-loop.md`; a new round is added at its end. The bot: `utility-build` since 2026-12-29 (pull request 5; `movement-build` f639623b): 60,200 EXP an hour live over 50 minutes (55,800 before the loop), simulated +6.8 % (+-1.1) on the Swamp. A round is built on a branch of its own off `utility-build`.
What its review left open, with the paths: `docs/plans/movement/review-5.md`, "Seen on the way, not repaired".

## For the next session (2026-12-31; rewritten at each wrap-up)
- **Nothing runs, nothing is half done.** The next idea, proposed and not yet asked for ("find the next one" starts it): **fewer quick turns.** Measure first, bot against user: of the 6.6 a minute counted on 40 hunts before round 4, 3.8 had nothing to do with a step away, 1.3 were a step's own two, 1.5 went into or out of one (`clear_end_runs.py`, `turns`). Their cause is not known: begin there.
- **After small repairs: quick tests** (the areas touched, and a few whole hunts against stored ones), not the whole suite (the user, 2026-12-29: "do not run the whole big suite ... just quick tests").
- **The user's reference play on the Swamp is K3 and CF, old claw.** `2026-12-29_1653_farming_32m20s_s00` is NOT their play, whatever its label ("the recording is hunt, not gameplay"); kept for other sessions, as is `2026-12-29_1749_ui-recording_bot_10m49s_s00` (the pet's feeding).
- **Stored hunts to compare with:** `F:\dev\maple-corpus\work\movement-plan\clear\batches` holds the final test's (its README.txt); older ones play again from `arms.json`. The reference on seeds 1-40 for today's bot has to be run anew. Small readers (EXP of a live hunt, wrong-way casts, quick turns by the keys): `...\clear\scripts\`.
- **Waits for the user's yes** (PLAN-utility's clean-up list, item 77): the old manager session's folder `C:\Users\Yoav\.claude\jobs\9f86a997\tmp`, 10.4 GB, nothing in it is needed. FIRST `cmd /c rmdir` on `before\assets\scene` and `mv4e_before\assets\scene` (links into the main folder's real one), then `git worktree remove` for `mv4e_before`, then the rest. That job is not to be deleted before the two links are gone.
