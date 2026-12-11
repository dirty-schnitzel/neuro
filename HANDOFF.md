# neuro - handoff: the current state

This file is already in your context: CLAUDE.md imports it, so there is no need to read it again. It holds only
what is true NOW and what comes NEXT. The `handoff` skill rewrites it at the end of a session - it is never
appended to. Everything older is in HISTORY.md (grep it; what left this file on 2026-11-21 is its last
blocks). Rules that stay true: CLAUDE.md and .claude/rules/. Plans and their progress: PLAN-*.md.

## START HERE (2026-12-12): PLAN-utility step 2's live run again - all seven rows MET, the walk taps gone; the user's word closes step 2; their two points (hold the ground near a mob; the box on slopes) and the box found otherwise live wait for them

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
| 4a | **The utility brain and its input, after the tracker:** PLAN-motor M1 the key clock + the Motor's shell, **M1b the character's facts (new)**, M2 the style file, gestures, likeness score, M3 the gestures live; then PLAN-utility 1 skeleton + Potion, 2 Combat's shot, 3 Combat's where, 4 Loot, 5 Buff + Rest, 6 the long run + the dial, 7 the switch (`world.py`, brain v2 / v3 and the old KeyDriver deleted). Branches `motor-build` off `dev` (worktree `.claude/worktrees/motor-build`), then `utility-build` off it | Opus (effort per step in each plan) | **APPROVED 2026-11-29; M1, M1b DONE (2026-12-10); M2 DONE 2026-12-11** (PLAN-motor "Step M2") (the gate against the user's own range, E5 e; JJ2-2's hand row and the landing row missed, the first ACCEPTED, the second the tracker's: HISTORY.md, "2026-12-11 - M2's result"). **M3 DONE 2026-12-11** (PLAN-motor "Step M3"; `motor-build` 0772d27): `python -m neuro motor-check` + `tools/brain/m3_grade.py`; live through the board on JenkinsJob2 at Perion Street Corner (run `runs\motor\m3-live\20261211_125528`; the run before it was void for casts: no throwing stars) 11 rows MET - a take-off after 23 of 23 standing jump presses (lag 0.039 s), an MP step after 16 of 16 attack presses, the walk 150.3 px/s, the air time 0.559 s, a walking jump 84.1 px (the facts: 150, 0.563, 84.5), the facing right on all 16 shots (the user's eye, and the run-analyst's frames), tick-phase n x R^2 2.98, 0 refused, dead-man 0, `late` p99 0.34 ms, nothing down; **two rows MISSED and ACCEPTED by the user**: the run of 12's median gap 0.951 s against 0.908 +- 0.04 (the draws' spread, measured offline before the run: 18 of 100 runs miss) and the held key's spacing by the MP step (0.87 / 0.73 / 0.67 s; by our pose, measured after: 0.767 / 0.733 / 0.766); suite 859 green, tick 16.6 ms. **`motor-build` MERGED into `utility-build` 2026-12-11 (c2cce10). PLAN-utility step 1 DONE 2026-12-11** (the plan, "Step 1", "The close"; `utility-build` 674505a): the utility loop looks 30 times a second through the Pacer; live on JenkinsJob2 (level 14, Keen Eyes 9) at Perion Street Corner a HUD step after 6 of 6 HP and 2 of 2 MP presses, the lowest HP 0.342, key holds 0.11-0.18 s, no death, the brain 0.184 / 0.194 ms, the rate 30.0 with 0.30 % late ticks, the scene camera never lost - **accepted by the user as MET though the character was played through the run and 210.5 s of the 300 were perceived**; suite 887 green, tick 18.3 ms (baseline 18.4). **Step 2 BUILT 2026-12-11** (`utility-build` 8d48c58, M3 merged in at 560ba2c; the plan, "Step 2"): the tests and the arena MET; the open loop MISSED on rows 1-3 for M2 and REF's parts (the user: go live as it is, graded again with step 3; "yes to all" readings). **Its live 10 minutes (run `runs\v2\utility_step2`, 596 s, 163 casts): 6 rows MET, row 2 MISSED** (casts with no seen mob in the box 0.135 at the release against 0.1045; the brain's own count at the key-down 0.080); the user, watching: "Overall - not good" - the approach taps the walk key (187 presses of a median 0.063 s: tier 2 draws again every tick, 182 approach-to-wait and 96 left-right flips), 8 ground shots at mobs 75-103 px below our feet hit 1 (the box says 110; live nothing past 64: stop rule 7), 68 % of the run waiting (step 3's where). **The second close, 2026-12-12 (the plan, "The second close"; `utility-build` e9021a2 + the plan's 2d5d0d3):** the approach is kept (`combat.py` `_approaching`, `passed`; the user: yes to both readings) - the arena gate again MET on all nine runs (flips 0 / 0, before 63-491 / 29-263 a run); the arena rhythm test runs the gate's 600 s (the user); `bot speed` 16.3 ms, not moved; the hunt loop logs `timings.track`; **row 2 is read at the key-down on the brain's own records, limit the user's 0.124 there (the user, 2026-12-12)**; the box's depth not answered by the capture `20261211_224146_1#0` (no ground shot deeper than 62 px: the 110 px stays, the user records more later). **The live run again (`runs\v2\utility_step2b`, 596 s, started at x -62): all seven rows MET** (row 2 0.112; the approach's walk presses 3, of 4.0-7.8 s, against 187 of 0.063 s). Beside the rows: 90 casts, all before 306 s - 82 % of the run waiting with no mob on our floor (step 3's where); **42 % of the casts reacted (the first run 73 %): on level ground a target within 50 px in front 6 of 31, at 50 px or more 22 of 25 (the moving jump flies over it; the habit, not the value, picks it: 70 % with a mob within 100 px); a mob over 30 px below 1 of 7, over 30 px above 8 of 16 - the box found otherwise live a second time (stop rule 7)**. **NEXT: the user's word on step 2 (Waiting on the user); then step 3 (PLAN-utility "Session prompts"; Opus)** | PLAN-motor.md / PLAN-utility.md, "Session prompts" (M1b first), on branch `motor-build` |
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
- **Wide maps:** F7 recognises sideways-scrolling minimaps, but their canvas is not found (HISTORY.md, "minimap canvas
  on its opaque pixels"); locator + perception untested. To plan and execute (the user, 2026-11-22), idea above.
- **The Arduino key path's and `neuro forward`'s open findings** (REPORT-arduino-review.md 3, 5-9; forward's review of
  2026-12-08, left open on the user's word): HISTORY.md, "2026-12-10 - the Arduino path's open findings".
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

## Branches (2026-12-11)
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
- **`utility-build`** (worktree `.claude/worktrees/utility-build`, pushed, 2d5d0d3; it has no `.venv`: run the main folder's `.venv\Scripts\python.exe` from it): PLAN-utility step 1 DONE, step 2 BUILT (the Combat goal, `tests/arena.py`, `tools/brain/replay_combat.py`), the approach's fix and the track log in (e9021a2), its second live run MET on the seven rows. `test_the_loop_drinks_under_the_line...` (test_hunt_utility) failed once in a combined run, then passed 4 of 4: a one-off, its assertion not seen.
- **`tmp-assassin-brain`** (pushed, 8315a69, no worktree): the `[no-merge] brain:` Beginner fixes on top of `dev` -
  for hunts with the Arduino on the JenkinsJob profile; never merged.
- `main` has not moved since 2026-11-09 (02a639a) and has no CLAUDE.md. Parked: `vnc-keys` (the VM attempt).

## Waiting on the user
- **Utility step 2, after its second live run** (PLAN-utility "The second close", item 4; the run's pictures `runs\v2\utility_step2b\analyst\`): (1) the seven rows are MET - is step 2 DONE? (2) **the user, watching (2026-12-12): "Score for standing jump shot should be higher than moving jump shot (forward) when mobs are close by, desired result is more 'holding your ground' when a mob is close"** - a score term: in step 2 now, or in step 3's prompt? (3) **the user: "slope targeting need to be fixed the bot is clearly attacking mobs below and above the hitbox"** and the near end (a target within 50 px: 6 of 31 hit) - the box against the facts' 0..reach, -75..+110: footage asked - the user's ground shots and jump-shots at mobs within 50 px, at a slope's lip above, and GROUND shots 65-130 px below (from the floor at y 2025, x 470-630 or -630..-450, down at the floor at 2145); the box changes only on the user's word.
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
