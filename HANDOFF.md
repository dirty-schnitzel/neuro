# neuro - handoff: the current state

This file is already in your context: CLAUDE.md imports it, so there is no need to read it again. It holds only
what is true NOW and what comes NEXT. The `handoff` skill rewrites it at the end of a session - it is never
appended to. Everything older is in HISTORY.md (grep it; what left this file on 2026-11-21 is its last
blocks). Rules that stay true: CLAUDE.md and .claude/rules/. Plans and their progress: PLAN-*.md.

## START HERE (2026-12-13): PLAN-utility 2b is SPLIT - 2b-1 (the box at close range) is BUILT, uncommitted in the worktree, its four questions answered ("ok all accepted"); next its continuation session (the commit, the live 10 minutes); then the damage plan session, then 2b-2 (combat by eye in serve)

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
in the tracker, the data model first, no simulator engine now (the model: `docs/state_model.md`; the discussion
that led to it: HISTORY.md, the block of 2026-11-24).

### The order from here
| # | Session | Run as | Status | Prompt |
|---|---|---|---|---|
| 4 | **PLAN-tracker.md's steps, one executor session each** (branch `tracker-build`): 1 label sets, 2 the graph and placement, 3 mobs in shadow, 3b spawn points, 4a drops, 4b other players and us, 5a the HP meter, 5 events, 5b the assassin's events, 6 the facts registry + profile + Skill.img, 6b the weapon and the swing, 7 the hotkey reader, 8 the stored tables, ~~9 the switch~~ (replaced by PLAN-utility, row 4a). Beside it, at any time: the viewer (PLAN-livemap.md Session 1: use `dev`). No engine session | Opus (8: medium) | **Steps 1-5b, 6, 6b, 7 DONE. Step 5b (2026-11-29, 4ca4bbb): every gate row MET** (the plan, "Step 5b, 2026-11-29"): Lucky Seven's hit / die poses on the star's flight line (0.353 s + 1.305 ms a px, 0.473 + 1.400, +-0.12 s), its box 0-430 px at the key-down; Haste / Claw Booster confirmed 3 + 5 / 3 + 5 (step 5: Booster 0); HUD steps without a cause 0 / 0 (step 5: 11 / 12); "by us" by chance 0.97 % / 0.88 % (step 5: 3.4 %); corpse 0 / 0 with the check made exact; the warrior 503 / 78 / 10, chance 0.27 %, step 3's rows identical; pytest 612 green, tick 18.9 ms. Left: step 8 (the stored tables, medium), not needed by PLAN-utility - beside row 4a or later | `PLAN-tracker.md`, "Session prompts" (step 8) |
| 4a | **The utility brain and its input, after the tracker:** PLAN-motor M1 the key clock + the Motor's shell, **M1b the character's facts (new)**, M2 the style file, gestures, likeness score, M3 the gestures live; then PLAN-utility 1 skeleton + Potion, 2 Combat's shot, 3 Combat's where, 4 Loot, 5 Buff + Rest, 6 the long run + the dial, 7 the switch (`world.py`, brain v2 / v3 and the old KeyDriver deleted). Branches `motor-build` off `dev` (worktree `.claude/worktrees/motor-build`), then `utility-build` off it | Opus (effort per step in each plan) | **APPROVED 2026-11-29. PLAN-motor phase 1 DONE** (M1, M1b, M2, M3; M4-M5 wait for the card; the plan's step reports). **PLAN-utility step 1 DONE 2026-12-11; step 2 closed by the user 2026-12-12** - its open loop's rows 1-3 stay MISSED on M2 and REF's parts and are graded again with step 3 (the user's 1 (b)); row 2 is read at the key-down on the brain's own records, limit 0.124. **Step 2a CLOSED by the user 2026-12-13** (PLAN-utility, "2a, the close" and the rounds before it): the backward moving jump-shot is the Motor's `BackShot` (the keys rule: the away key down at the jump, the mob's side one game frame or more after it) and the brain's fifth shot (its box where the hop carries us by the cast, its target also in front of our feet at the decision - the user's rule; the floor behind; offered only when the hands hold it); proven live by `motor-check --only back` (12 of 12, every row MET, the stars' sides by the user's eye); the live run (`runs\v2\utility_step2a`, 399 s - the user's decision): rows 1 and 4 MISSED and ACCEPTED (punches and late MP steps), 1 backward shot in 155 casts (0.6 %; the arena 0.4-1.6 %), its false out-of-stars stop fixed (config `Utility.mp_late_s`, `no_cast_quiet_s`); M2's gate, the arena gate and the kind's own rows unchanged / MET. **The order since 2026-12-13 (the user: "it would be smarter to test after we add this drastic behavior change"; PLAN-utility "The order from 2026-12-13"): 2b-1, the damage plan, 2b-2, 2c, step 3.** **2b-1, the box at close range: MEASURED** on the user's recording `20261213_101643_2#0` (229 casts read off the frames; the plan, "2b-1, measured"): every jump-shot beyond 60 px hit (49 of 49); within 30 px about half spend the MP for no number (a Snail 0 of 18; a jump in place inside the mob's body 1 of 17); a mob whose centre is behind us is never hit; casts from the ground punch up to a centre of 87 px; our star never drew "MISS" (the purple one is a mob missing us). **Approved by the user ("3 points ok, measurement ok"):** the punch zone 65 -> 87 px by the mob's centre, reaching 11 px behind us; a mob whose centre is behind us is the other side's target (50 of the bot's 126 dry close casts); nothing built for a jump-shot within 60 px (the damage plan's). **2b-1's build (2026-12-13; the plan, "2b-1, the build"): lines 1 and 2 BUILT, UNCOMMITTED in the worktree, stopped at its gates before the live run** - M1b's rows identical, the open loop no row worse (the side 137 -> 142, 94 -> 98, 100 -> 104), the fit's `touch_s` 1.28 -> 0.64, the arena gate's own rows MET, 56 of the bot's 126 dry close casts no longer offered; **step 2's arena test fails on `stuck`** (29 on JenkinsJob2 seed 1, 2 on the final state seed 1: a mob standing on us with its centre behind us, turned for once - 285 s of "wait"; whole suite 996 passed, 2 failed). Re-checked by the plan manager against the outputs. **Answered by the user ("ok all accepted"):** the stuck case is PLAN-damage's (the step away; the two tests' `stuck` check becomes an expected failure naming it, the turn mark is not changed), 2a's clause on the mob's centre as built, the punch zone's margin at both ends and the hold ending inside the zone as built, `x_cast` in a swing with the walk key down on 2b-2's list. **NEXT: 2b-1's continuation** (Opus, high; its prompt in the plan after the 2b-1 prompt: it takes over the uncommitted files, the expected-failure mark, the gates again, the commit, a live 10 minutes with video = the damage plan's baseline, the [2b-1] items closed by the user's word). **Then the damage plan session** (Fable, high: PLAN-damage.md, PROPOSED until the user's OK; "a plan session after 2b-1 is complete"), its steps, **2b-2** (the by-eye loop in `serve`; closed by "2b done"), **2c** if a list is left, **step 3** (its prompt carries step 2's four items and the re-grade); beside them the plan manager | PLAN-utility.md "Session prompts" (2b-1, 2b-2, 3-7); `docs/prompts/damage-plan.md`; PLAN-motor.md "Session prompts" (the manager) |
| 4b | Wide maps: plan, then execute, the scrolling minimap placed by several agreeing patches (Open items, "Ideas from another bot") | Fable, max -> Opus | after the tracker (the user, 2026-11-22) | - |
| 5 | **All AI and learning options** (FSM or clone, the clone, the benchmark) | - | **postponed until the utility brain is functional** (the user, 2026-11-29) | - |

### Decided by the user (also in the rules files: `.claude/rules/gamedata.md` - the sources, movement, no server data;
`perception.md` - the graphics settings, a death's credit (question 8); PLAN-tracker - step 5 accepted; earlier: HISTORY.md)
- **2026-12-08, the way forward:** "arduino work is done, challenge server initial phase passed"; the key path as it is
  (USB-to-TTL, the board, its 8 ms grid) "is good enough to proceed and doesn't require more work for now". The motor
  and utility plans run now on this PC through the board; the bank is not re-recorded for the card (it is the exact
  reference). The MS2130 is on its way: PLAN-second-pc P1, P4-P7, PLAN-card-perception and motor M4-M5 wait for it.
- **2026-12-10, the bot's rate:** the live bot looks 30 times a second, a variable (`--bot-fps`, a divisor of 60; only
  30 gated); recordings stay 60. **Built and merged: `bot-fps` is in `dev` (c1f8f2b, 2026-12-11) and from it in `motor-build` (57338d4);** its own state and what it left open: `docs/prompts/bot-fps.md`, "State", and Open items.
- **2026-12-10, the characters (PLAN-motor DECIDED 11):** Beeperz wears no Speed or Jump items; Claw Mastery 11, Nimble
  Body max; JenkinsJob2's keys 1 / 2 = Nimble Feet / Recovery. **The final state is at the caps: Speed 140, Jump 120.**
- **Not wanted now:** the two bot hunts for PLAN-data gate (b)'s tick cost; loot scene 3 of PLAN-loot.md section
  13 (windows over drops: "inventory will come much later down the line and is not a part of tracking").

### What the next sessions build on
- **`docs/state_model.md` (OK'd) + `PLAN-tracker.md` (APPROVED 2026-11-24).** The model: the map's graph, the
  facts, per frame us / mobs / drops / players with where each is on the graph and how it is seen, the events.
  The plan's prototypes (`tools/perc/track/proto_*.py`; outputs in `F:\dev\maple-corpus\work\track-plan\`) are the
  reference; their numbers are its measurements. **Built so far** (`tracker-build`; nothing reads it): the graph and
  placement (`track/graph.py`), the hotkey reader (`perception/slots.py` + `track/us.py`'s slots), in the Perceiver's
  shadow the mobs (`track/mobs.py`, `kinds.py`, `evidence.py`, `state.py`), spawn points (`spawns.py`), us and other
  players (`us.py`, `players.py`), the HP meter (`perception/meters.py` -> the mob record's `hp`, `hp_t`), and from
  the kept replay only the drops (`drops.py`) and **the events (`track/events.py`, config `Events`: the warrior's and
  the assassin's - a throw's flight windows and measured box, the buffs, a Booster's tier; it needs our keys, so the
  Perceiver does not run it yet - PLAN-utility wires it; `tools/perc/track/replay_events.py cache | run | l4 | sheet`
  grades it on the real tracker's records, `replay_ranged.py` measures a throw; outputs `...\track-plan\step5\`,
  `step5b\`)**; the facts registry, the profiles and the measurers (`facts.py`, `../profile.py`, `measure.py`; the
  weapon by name from `assets/mcw/weapons.json`; a skill's own action from `attacks.json` `action_frames`).
- **The footage for the tracker:** `20261121_000219_2#0`, Line 1 <Area 1>, 30.6 minutes of the user's farming
  in one stay (110,082 frames at 60 a second, 0 dropped), and `20261120_235747_1#0` (the same map, 4.2 minutes) -
  both at today's graphics settings; **the multi-hit capture `20261128_194822_4#0`** (The Cave of Evil Eye I, 6.1 min);
  **the assassin's `20261126_200826_2#0` and `20261126_202434_4#0`** (Ant Tunnel IV, 7.6 / 6.5 min, Beeperz; kept
  replays with Beeperz's tag picture `work\20261126_200826_2#0\self_tag_gray.npy`). Bank: `corpus.py list`.
- **`docs/game_rules.md`**: the game's rules from our footage, meowdb and v83 code, each with its source (F1 / F2 gained
  step 5b's: the hold at a swing's end, a buff's action, the star's flight); **open = its table 3** (21 questions).
- **The kept replay** (`F:\dev\maple-corpus\work\SESSION#K\track\`, `tools/perc/track/dump.py`): the Perceiver's
  facts + two bitmaps for every frame of 23 captures (+ the multi-hit and the two assassin ones) - the tracker's steps
  run from it with no GPU. A new kept replay goes into its own folder, never over the old one (PLAN-tracker stop rule 5).
- **The characters and the two references:** `profiles/JenkinsJob2.toml` and `profiles/Beeperz.toml` (now Steel Titans) are
  the characters as they are; `profiles/recorded/<character>-<date>.toml` each as it was in its captures, frozen (tests
  rest on those). JenkinsJob2's `20261210_001917_1#0` (16.6 min), Beeperz's `20261210_103325_2#0` (80.9 min); the
  amendment's measurements: `tools/brain/amend_*.py`, outputs + `BRIEF.md` in `F:\dev\maple-corpus\work\utility-plan\amend\`.

### Parked
- **No simulator engine now** (the user, 2026-11-22: "there might be an engine down the line, but after
  tracking and at least full fsm behavior"). A clone learns from recordings (the state + the user's keys); FSM
  and clone are benchmarked in live runs counted by the tracker's events. The viewer stays.
- **REWORKS.md's Execution and Brain reworks are now PLAN-motor.md and PLAN-utility.md** (row 4a; v3 steps 4-6 and
  PLAN-brain.md are only their reference); the code no plan reworks: REWORKS.md, "Left to rework". **Postponed until
  the utility brain is functional:** hours of recordings on one map, the dataset builder, the training code. Parked
  without a date: by-eye validation of every map (PLAN-data Sessions 2-3), the one gate list on the bank, the CPU mode.

## Open items (not scheduled; the detail is in the named file, or in HISTORY.md under the quoted words)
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
- **Perion Street Corner, live:** not recognised at serve's start on 2026-12-10 00:06 (after the 12-09 client patch; a ready offline test frame, the cause not looked into: HISTORY.md, "2026-12-10 - M1's live run's findings");
  recognised since (utility step 1's run and M3's two of 2026-12-11: 0.98-0.99, the camera never lost). **Its long floor is level only for 743, 900, 810, 180 and 743 px** (slopes between; motor-check lays its list on the middle 900). Brain v2 sends taps of 6-24 ms.
- **Found by utility step 1's live run (2026-12-11; PLAN-utility "Step 1", "The close"; none looked into):** a potion's HUD step comes 0.46-0.58 s after the key-down, close to the 0.6 s the goal waits before one more press; the Red Potion gave +100 HP, the MP potion +200 MP (v83: 50 / 100; not in game_rules.md);
  a utility run logs no physical keys; `timings.held` shows no tap; the log's `stats` fps counts the pauses. **Typing into the Claude window during a live run takes the game's focus and pauses the bot** (that run lost 85 s so): say it before a live run.
- **The 30-a-second loop's timing, left as it is (the user, 2026-12-10: "no cloud finder fix for now, no work on dxcam"; `work\fps30\REPORT-bot-fps.md`, step 4, with the fixes proposed):** the cloud finder (`clouds.py`) costs 15-58 ms in one tick once a second on cloud maps -> 1.94 % late ticks, gaps to 143 ms (utility step 1's run, 2026-12-11: 0.30 % late, the longest gap 131 ms);
  the Pacer reads only dxcam's newest frame, so after a long tick a hunt's recording loses frames (57.4 a second); frames.jsonl's `t` = when the loop took the frame (gaps uneven); serve's between-hunts Lie Detector look: 60 ms on the CPU every 0.3 s (53.5 a second).
- **Found by the motor's sessions, none looked into** (the amendment, M1b, M2's gate and board row: HISTORY.md, "2026-12-11 - the motor sessions' findings"; still to mind: `record` keeps no profile with a stay; the style holds no chorded held shot; a pool under 30 takes another character's tier).
- **The tracker sees a landing one frame late** (PLAN-motor "Step M2", decision 5): M2's landing row MISSED, 66.4 / 61.8 % within 0.035 s against 90 %; at 30 looks a second the air time reads 0.03 s long, so the 3 % line fires falsely (M3: 0.593 s seen against 0.563; by a parabola 0.559). Re-run `resynth.py landing` when fixed.
- **Found by M3's live runs (2026-12-11; PLAN-motor "Step M3", none looked into) - for PLAN-utility step 2:** the HUD's MP step is no clock for a cast (0.04-0.26 s after the key; later for presses made in the air) - **our pose is** (the run-analyst's measure on `facts.patches`: `runs\motor\m3-live\20261211_125528\analyst\throws.py`; the star leaves the hand 0.47-0.53 s after the key); a jump-shot's or ground shot's own turn tap is still down at the jump key, so **the first shot after a turn travels a hop (87-90 px)**; a `Turn` tap walks us 24-38 px; a turn INSIDE a run (a swing running) was not in M3's list; motor-check notices neither a cast that costs no MP (no stars) nor the user's own keys; the tag reader lost us 0.33 s after a fall, our first second on a rope was placed `air`; the stretch was hit 5 and 3 times (a Dark Stump: a knock-back = 9 ticks in the air, 19 px up).
- **Found by step 2a (2026-12-13; PLAN-utility "Steps 2a-2c"; none fixed - the user):** a **Delinquent Rudolph** (a Christmas event mob, assets id 900003) is not among Perion Street Corner's tracked kinds - the tracker never holds it (8 of the user's backward casts on JJ2's last third were at one; they sit in the fit's numbers); **a floor split into two graph nodes** at one height (M3, nodes 47 / 83) cuts `_room` at the node's end; **the floor under us read off a rope** - in the air just past a floor's end the Situation took the floor 120 px lower. The plan manager has not re-checked M3's numbers against its run folder.
- **Found by the damage measurements and 2b-1's (2026-12-13; PLAN-utility "The order from 2026-12-13", "2b-1, measured"; none looked into):** the tracker saw 82 of 89 hits on a mob within 60 px and gave 9 reactions where no number was drawn; whether the purple "MISS" over us (a mob missing us) is ever read as a hit on us is not checked; about 30 % of the user's casts never enter the habit table (the brain did not offer their own choice there); no recorded profile names `20261213_101643_2#0` (the measurement took `JenkinsJob2-2026-12-11.toml`); four bot casts at 34-111 px with MP spent and no number stay unexplained (2b's 52.17 s; the hunt `20261213_013450_1`, which kept no frames).

## Branches (2026-12-13)
- `dev` holds everything up to the tracker plan and the Arduino key path; merged into it and deletable: `rules`,
  `claude-arch`, `tracker`, `data`, `moving-scenery`, `tracker-plan`. `wt64` (detached at 64f9713, in another
  session's scratchpad) is not this layout's worktree - leave it to that session.
- **`tracker-build`** (off `dev` at 8f00b8e): PLAN-tracker's steps (step 5b, 4ca4bbb + its docs, pushed). Deletable
  on origin: `tracker-build-drops`, `tracker-build-facts`. `utility-plan`: the utility / motor plans.
- **`lie-record` is gone** (here and on origin): f907df9 (serve records every Lie Detector, unmerged) is on no branch -
  `git branch lie-record f907df9` keeps it, on the user's word; `docs/prompts/lie-detector-miss.md` names its worktree.
- **The Arduino key path is in `dev`** (088162e, `docs/arduino.md`).
- **`motor-build`** (worktree `.claude/worktrees/motor-build`, pushed, fd2809a): PLAN-motor M1 (`--motor new`), the amendment of 2026-12-10,
  M1b, M2, **M3 DONE** (`motor-check`, `m3_grade.py`; row 4a), 1658114 (brain v2's claw throws); `dev` is merged into it (57338d4). All of it is in `utility-build` (560ba2c).
  `bot-fps`: merged into `dev`, deletable; `bot-fps-step1` (28feee3, `[candidate]`, never merged as it is).
- **`utility-build`** (worktree `.claude/worktrees/utility-build`, pushed, 9e338f4; it has no `.venv`: run the main folder's `.venv\Scripts\python.exe` from it): PLAN-utility steps 1, 2 and 2a (the Combat goal, `tests/arena.py`, `tools/brain/replay_combat.py`, the backward shot: `BackShot`, the fifth shot, `motor-check --only back`, the false-stop fix), M3 merged in (560ba2c); the plan with 2b's split, and the measurement tools `tools/brain/threat_*.py`, `retreat_*.py` (the damage plan's) and `close_*.py` (2b-1's). **Its worktree holds 2b-1's build, UNCOMMITTED** (`combat.py`, `situation.py`, `track/facts.py`, `styles/user.brain.json`, three test files, `docs/game_rules.md`, PLAN-motor.md, the untracked `tools/brain/close_offer.py`) - the continuation session's to commit; leave it. The main folder's `dev` is behind `origin/dev`: pull it when no session runs there.
- **`tmp-assassin-brain`** (pushed, 8315a69, no worktree): the `[no-merge] brain:` Beginner fixes on top of `dev` -
  for hunts with the Arduino on the JenkinsJob profile; never merged.
- `main` has not moved since 2026-11-09 (02a639a) and has no CLAUDE.md. Parked: `vnc-keys` (the VM attempt).

## Waiting on the user
- **2b-1 (2026-12-13):** to start the continuation session (the prompt in PLAN-utility.md, after the 2b-1 prompt) and be at the game for its live 10 minutes with video; then a word on each [2b-1] item of the list (close or keep open).
- **For 2b-2 (PLAN-utility "Steps 2a-2c", the list):** footage for the box - **GROUND shots at mobs 65-130 px below** (`record --character JenkinsJob2 --label thief --label ground-shot-depth`; from the floor at y 2025, x 470-630 or -630..-450, down at the floor at 2145 - the session's spots, not checked on the map) and at a slope's lip above. **Not asked yet, would close what 2b-1's measurement left open:** ground shots stepping out from 40 to 100 px; jump-shots in place at a Stump from 10, 20, 30, 40 px; held re-casts while a mob walks in. **Are Delinquent Rudolphs still on the map** (the tracker cannot see them)?
- **The tick-phase bound of the live gates** (asked 2026-12-11, not answered; M3 passed both): M3's row has the old `R <= sqrt(3 / n)` (n x R^2 <= 3: a random stream fails 1 in 20; M3 had 2.98), E5 (e) of M2's gate has 4.6. Which one PLAN-utility's live rows use?
- **The rename's last leftover:** `.idea\maple-work.iml` (the IDE's project file, not in git).
- **A Lie Detector on video** (`record`): the miss of 2026-11-29 is likely explained (the client's new white-bar windows,
  a fifth template: 5cfe36d); a whole new-style one on video confirms it (detail: HISTORY.md, "2026-12-10 - M1's live
  run's findings; the Lie Detector on video"). `docs/prompts/lie-detector-miss.md` only if one is still missed.
- **Step 5b, to look at** (the plan, "Step 5b, 2026-11-29"): the corpse check made exact (step 5's loose check listed 3
  pairs on the assassin captures - each two mobs on the sheets `...\step5b\sheets\<cap>_corpse.png`); two rules came
  from the first chance run's cases (a meter fall taken back = a misread; no pad around a box measured at the key-down).
- **To confirm (utility step 1's close, 2026-12-11):** `profile.py` reads level 0 as a passive not learned (Beeperz's Critical Throw, in all three files) and refuses level 0 on a skill with a key - the session's reading.
  **Footage asked 2026-12-11, after JenkinsJob2's new capture:** PLAN-utility "Footage asked of
  the user", the block of 2026-12-11 (JenkinsJob2 with HP potions and loot; a 2-3 hit map; held shots in a jump).
- **The fade-in measured: 0.82 s** (v83 E3: 0.32; PLAN-tracker "Step 3b, try 2") - into game_rules.md E3? (not asked)
- Footage welcome: the tracker plan's ("Footage asked of the user": a map with flying mobs), PLAN-moving-scenery's for
  its steps 6-7 (and its last section's questions, if open), more walks (`record --label NAME`, chat minimized).
- The "explained" reading of PLAN-data's stop rule (REPORT-track-before.md 3), to confirm or change.
