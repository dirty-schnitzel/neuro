# neuro - handoff: the current state

This file is already in your context: CLAUDE.md imports it, so there is no need to read it again. It holds only
what is true NOW and what comes NEXT. The `handoff` skill rewrites it at the end of a session - it is never
appended to. Everything older is in HISTORY.md (grep it; what left this file on 2026-11-21 is its last
blocks). Rules that stay true: CLAUDE.md and .claude/rules/. Plans and their progress: PLAN-*.md.

## START HERE (2026-12-29): PLAN-movement is DONE and merged into `utility-build`, as are the simulator's and the dashboard's code; PLAN-utility's steps 5b (Safety & exit) and 5c (the pet's food) are being finished
A running plan's state is its status block (the plan's first lines, kept by its manager). `/director` reads every block and writes the table below: when the two differ, the block is right. **The chain: PLAN-utility's 5b and 5c -> the live 2b-2, 2c -> 6, 7 -> 4 (Loot);** beside it the dashboard, and refining the bot without a plan (`docs/refinement.md` on `utility-build`). `card-build` is done and merged into `utility-build` and `dashboard-build`. What left this file on 2026-12-19: HISTORY.md, "2026-12-19 - the director's first rewrite".

**The user's goal (2026-11-19):** "have a great perception / tracking / data model in order to feed that into an
ai to see how many hours of farming on a specific map with a specific class and style are needed to teach it to
farm a map efficiently and humanlike. Then benchmark different models at the same job". **The benchmark ends in
a research paper (the user, 2026-11-24)** - what it needs and the reviewers' risks to design for (reproducible
release without the frames, live-run ethics, other players' names, small n): the `north-star-learning-curve`
memory; nothing scheduled for it yet. **Priorities
(2026-11-20):** "good tracking ready for ML applications, and a simulator that can 1 - show the current state of
the game live just like livemap but with real assets, 2 - take our input and be used to train AI". **Decided
2026-11-29:** "utility plan is the following plan after tracking, all ai and learning options are postponed until it
is functional" (PLAN-utility.md + PLAN-motor.md, both APPROVED; they replace tracker step 9). **OK'd 2026-11-23 with the tracker plan's prompt:** no guessing
in the tracker, the data model first (`docs/state_model.md`; the discussion that led to it: HISTORY.md, the block of
2026-11-24). **The simulator is built** (PLAN-simulator, 2026-12-28): see "What the sessions build on".

### The plans now (by `/director` from the status blocks, 2026-12-29 22:56)
| # | Plan (home) | State and step | Waits on the user | Block of |
|---|---|---|---|---|
| 4a | **PLAN-damage** (`utility-build`; under PLAN-utility) | **DONE 2026-12-21** (D-1 to D-6; reports in `docs/plans/damage/`). Its findings go to PLAN-utility's 2b-2 | Nothing | 12-21 |
| 4a | **PLAN-movement** (`utility-build`) | **DONE 2026-12-29:** the final test met, the review repaired, merged by pull request 5. Refining goes on in `docs/refinement.md` | Nothing | 12-29 21:56 |
| 4a | **PLAN-utility** (`utility-build`) | Steps 3 and 5 done. **5b (Safety & exit) being built in `safety-exit`; 5c (the pet's food) built on `pet-feed`.** Then 2b-2, 2c, 6, 7, 4 | 5c's speed row and live feeding; 2b-2 / 2c as refinement?; three one-floor rows; six small decisions; the Rudolph | 12-29 22:56 |
| 4a | **PLAN-motor** (`utility-build`) | **DONE 2026-12-20** (M5's two missed rows accepted as explained). A hunt on the second PC: PLAN-card-hunt | Nothing | 12-20 16:20 |
| 4d | **PLAN-dashboard** (`dashboard-build`) | Step 5's card half done, its code in `utility-build`. **Step 12 (the channel's faults, PC View before the bot) waits to start;** then 7, 8, 9 | Start step 12, then G12.4; pause or end when the window is lost; a hung bot | 12-28 20:40 |
| 4f | **PLAN-simulator** (`sim-build`) | **Every step done,** all its code in `utility-build` (the block, older, says pull request 4 is open). Left: `neuro sim exam whole` once, then the close | The merge into `dev`; the simulator for maps with other players | 12-28 21:20 |
| 4e | **PLAN-card-hunt** (`card-hunt-build`) | **DONE 2026-12-24**, every step filed (`docs/plans/card-hunt/`); its code is in `utility-build` (69a5eeb) | Nothing | 12-24 |
| 4c | **PLAN-card-perception** (`card-build`) | DONE 2026-12-19 (finished before the blocks: it has none). Merged into `utility-build` (e46ad68) and `dashboard-build` (5e28362). Next for the card: PLAN-card-hunt | Nothing | - |

### The order after them
| # | Session | Run as | Status | Prompt |
|---|---|---|---|---|
| 4 | **PLAN-tracker.md step 8** (the stored tables; branch `tracker-build`, steps 1-7 DONE, step 9 replaced by PLAN-utility). Beside it, at any time: the viewer (PLAN-livemap.md Session 1: use `dev`). No engine session | Opus, medium | not needed by PLAN-utility: beside row 4a or later | `PLAN-tracker.md`, "Session prompts" (step 8) |
| 4b | Wide maps: plan, then execute, the scrolling minimap placed by several agreeing patches (Open items, "Ideas from another bot") | Fable, max -> Opus | after the tracker (the user, 2026-11-22) | - |
| 5 | **All AI and learning options** (FSM or clone, the clone, the benchmark) | - | **postponed until the utility brain is functional** (the user, 2026-11-29) | - |

### Decided by the user (also in the rules files: `.claude/rules/gamedata.md` - the sources, movement, no server data;
`perception.md` - the graphics settings, a death's credit (question 8); PLAN-tracker - step 5 accepted; earlier: HISTORY.md)
- **The decisions of 2026-12-08 and 2026-12-10** (the way forward, the bot's rate, the characters): HISTORY.md, "2026-12-21 - the decisions of 2026-12-08 and 2026-12-10".
- **Not wanted now:** the two bot hunts for PLAN-data gate (b)'s tick cost; loot scene 3 of PLAN-loot.md section
  13 (windows over drops: "inventory will come much later down the line and is not a part of tracking").

### What the sessions build on
- **The simulator** (`neuro/sim/`, on `utility-build`; `python -m neuro sim`): one engine to play in, to measure the bot in and, later, to train in (`docs/sim_env.md`). Its validity gate was met in every row (a blind live hunt on the Swamp: -3.6 %), and its EXP and kills count in all plans (the user, 2026-12-28: "the simulator is accurate enough"). It plays a map with no other players: on a crowded one its EXP does not hold (Ant Tunnel IV), those are tested live. After a change of a rule in it: `neuro sim exam`.
- The data model `docs/state_model.md` (OK'd) and what PLAN-tracker built from it (`neuro/track/`, in the Perceiver's shadow); the game's rules `docs/game_rules.md` (open = its table 3); the kept replays `F:\dev\maple-corpus\work\SESSION#K\track\` (a new one goes into its own folder); the characters `profiles/*.toml` and, frozen as recorded, `profiles/recorded/`. The capture ids, the tools and the built-so-far list: HISTORY.md, "2026-12-19 - the director's first rewrite".

### Parked
- **Learning in the simulator** waits with all AI options (row 5). A clone learns from recordings (the state + the user's
  keys); FSM and clone are benchmarked in live runs counted by the tracker's events. The viewer stays.
- **REWORKS.md's Execution and Brain reworks are now PLAN-motor.md and PLAN-utility.md** (row 4a; v3 steps 4-6 and
  PLAN-brain.md are only their reference); the code no plan reworks: REWORKS.md, "Left to rework". **Postponed until
  the utility brain is functional:** hours of recordings on one map, the dataset builder, the training code. Parked
  without a date: by-eye validation of every map (PLAN-data Sessions 2-3), the one gate list on the bank, the CPU mode.

## Open items (not scheduled; the detail is in the named file, or in HISTORY.md under the quoted words)
- **Neuralz BANNED on the challenge server during the night of 2026-12-20/21** ("involved in botting activities", blocked until 05:21 local on 12-21): the record, the candidate causes and what is open are in `docs/challenge-server-bans.md` (entry #1).
- **Still open, the list moved to HISTORY.md ("2026-12-08 - open items: tracker findings, ideas from another bot,
  the rename"):** the tracker's findings of steps 4b, 5 and 5b (PLAN-tracker's step reports); the ideas from another
  bot, each for its phase (the user, 2026-11-22; the wide maps' agreeing patches below); the rename's leftovers.
- **A lost scene camera** releases every key until it is found again, even on a 1-tick miss: to be handled as cases come up live (HISTORY.md "The deletion (DONE 2026-11-17)").
- **meowdb's** map capacity, 5 s spawn cooldown and 100 px block (`docs/game_rules.md` E1-E2) are checkable on the kept replay - when a job needs spawning.
- **The bank's farming label** still counts only the attack and the plain attack (`Keys().swing_keys`), not `w` / `e`.
- **Perception, found by the tracker plan (not in its scope):** the fit sights "mobs" in slivers of players at the
  screen's edge; the play area's bottom two rows (y 698-699) are not masked; our tag reader misses our tag when front
  scenery hides part of it; the mob finder's misses (PLAN-tracker "Step 3, 2026-11-24"); step 6b: no pose of ours is
  read (a cast with no MP cost cannot be timed).
- **`PLAN-moving-scenery.md` is not valid UTF-8** (Read and Edit refuse it): converted on the user's word.
- **Wide maps:** F7 recognises sideways-scrolling minimaps, but their canvas is not found (HISTORY.md, "minimap canvas on its opaque pixels"); locator + perception untested. To plan and execute (the user, 2026-11-22), idea above.
- **The Arduino key path's and `neuro forward`'s open findings** (REPORT-arduino-review.md 3, 5-9; forward's review of 2026-12-08, left open on the user's word): HISTORY.md, "2026-12-10 - the Arduino path's open findings".
- **A recording's logged mouse is 2 frames (33 ms) ahead of its picture** (found 2026-11-28 on the bank's two Lie
  Detector sections: frames.jsonl's `cur` is read after the grab; `tools/perc/ld/cursor_delay.py`, numbers in its
  docstring). To fix when more footage is in (the user); until then pair frame i with the `cur` of frame i - 2.
- **Kept replays beside their recordings** (`maps\<map>\<stay>\replay\`): the user's idea, 2026-11-29, undecided; if wanted, after step 8.
- **The scene camera waits ~1 s on every map entry**, and **after a 6.4 s hole in a recording it never came back**
  (`20261118_232410_1#11`: 22 s blind; REPORT-track-before.md, "What surprised me" 1-2). **PLAN-data.md:** no `refile`
  command for a walk cut in the wrong place; "ONE gate list" on the bank agreed as a future plan session.
- **To delete in the near future (the user, 2026-12-06):** `C:\Users\Yoav\.claude\projects\C--Users-Yoav-dev-maple-work`
  (~270 old transcripts, 4.3 GB; `memory\` already gone) and its 8 `...-claude-worktrees-*` siblings, on the user's day.
- **The findings of the live runs and of the motor, utility and damage steps of 2026-12-10 to -13, none looked into** (Perion Street Corner live, the 30-a-second loop's timing, a landing seen one frame late, M3's, step 2a's, 2b-1's): HISTORY.md, "2026-12-19 - the director's first rewrite", and the plans' step reports. **Typing into the Claude window during a live run takes the game's focus and pauses the bot:** say it before a live run.

## Branches (2026-12-19)
- `dev` holds everything up to the tracker plan and the Arduino key path; merged into it and deletable: `rules`,
  `claude-arch`, `tracker`, `data`, `moving-scenery`, `tracker-plan`. `wt64` (detached at 64f9713, in another
  session's scratchpad) is not this layout's worktree - leave it to that session.
- **`tracker-build`** (off `dev` at 8f00b8e): PLAN-tracker's steps (step 5b, 4ca4bbb + its docs, pushed). Deletable
  on origin: `tracker-build-drops`, `tracker-build-facts`. `utility-plan`: the utility / motor plans.
- **`lie-record` is gone** (here and on origin): f907df9 (serve records every Lie Detector, unmerged) is on no branch -
  `git branch lie-record f907df9` keeps it, on the user's word; `docs/prompts/lie-detector-miss.md` names its worktree.
- **The Arduino key path is in `dev`** (088162e, `docs/arduino.md`).
- **`utility-build`** (worktree `.claude/worktrees/utility-build`, pushed; it has no `.venv`: run the main folder's `.venv\Scripts\python.exe` from it): the home of PLAN-utility, PLAN-damage and PLAN-motor; `motor-build` (f4feccb) and the dashboard's step 1 (54891fc) are merged in. 219 commits ahead of `dev`; a merge into `dev` conflicts only in HANDOFF.md and HISTORY.md (the trial of 2026-12-19).
- **`dashboard-build`** (worktree `.claude/worktrees/dashboard-build`, pushed): PLAN-dashboard's home; it takes `utility-build` in at each step's start (15 commits behind it now). `dashboard-plan` is merged into it; its outputs and PySide6 venv: `F:\dev\maple-corpus\work\dashboard-plan\`.
- **`card-build`** (worktree `.claude/worktrees/card-build`, pushed, 97856de): done; merged into `utility-build` (e46ad68) and `dashboard-build` (5e28362), 2026-12-19; `dev` lacks it.
- **Worktrees whose work is merged or closed, removable on the user's word:** `bot-fps`, `motor-build`, `wide-view-plan` (two untracked files there, `overlay_qt.py` and `overlay_raw.py`: look first). `bot-fps-step1` (28feee3, `[candidate]`) is never merged as it is.
- **`tmp-assassin-brain`** (pushed, 8315a69, no worktree): the `[no-merge] brain:` Beginner fixes on top of `dev` -
  for hunts with the Arduino on the JenkinsJob profile; never merged.
- `main` has not moved since 2026-11-09 (02a639a) and has no CLAUDE.md. Parked: `vnc-keys` (the VM attempt).

## Waiting on the user
- **Inside a plan:** the plans' table above and each block's "Waiting on the user". The older asks (2b-2's box footage, step 5b's sheets, utility step 1's confirm): HISTORY.md, "2026-12-19 - the director's first rewrite".
- **The rename's last leftover:** `.idea\maple-work.iml` (the IDE's project file, not in git).
- **A Lie Detector on video** (`record`): the miss of 2026-11-29 is likely explained (the client's new white-bar windows, a fifth template: 5cfe36d); a whole new-style one on video confirms it (detail: HISTORY.md, "2026-12-10 - M1's live run's findings; the Lie Detector on video"). `docs/prompts/lie-detector-miss.md` only if one is still missed.
- **The fade-in measured: 0.82 s** (v83 E3: 0.32; PLAN-tracker "Step 3b, try 2") - into game_rules.md E3? (not asked)
- Footage welcome: the tracker plan's ("Footage asked of the user": a map with flying mobs), PLAN-moving-scenery's for its steps 6-7 (and its last section's questions, if open), more walks (`record --label NAME`, chat minimized).
- The "explained" reading of PLAN-data's stop rule (REPORT-track-before.md 3), to confirm or change.
