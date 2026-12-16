# neuro - handoff: the current state

This file is already in your context: CLAUDE.md imports it, so there is no need to read it again. It holds only
what is true NOW and what comes NEXT. The `handoff` skill rewrites it at the end of a session - it is never
appended to. Everything older is in HISTORY.md (grep it; what left this file on 2026-11-21 is its last
blocks). Rules that stay true: CLAUDE.md and .claude/rules/. Plans and their progress: PLAN-*.md.

## START HERE (2026-12-17): the utility plan's step 2b-1b is finished and committed; NEXT is the damage plan

**2b-1b (the forecast and the turn mark) is CLOSED on `utility-build`**: its build 1875f3f, c1bbbe4; its last piece, the forecast at a landing (`x_cast` with a walk key down), f8bc50c: the second live run's 54 casts went from 12 to 0 over 15 px off. The suite: 1,035 passed, 3 expected failures, 1 unexpected pass, 0 failed. **The open loop's reference is now 418 / 442 / 311**, accepted by the user 2026-12-16 with the arena's casts at nothing as measured. `bot speed` read 17.1 ms beside 16.3, with other sessions computing on the machine; the user dropped that gate for this commit only (2026-12-17), so the next session that gates on speed must measure it. The damage plan's baseline is the second live run, `runs\v2\utility_step2b1b_2` (136 casts; rows 2 and 3 of step 2's seven MISSED, accepted). **Now: the damage plan session** (`docs/prompts/damage-plan.md` on `dev`; damage taken, spacing, the dead zone, ALL slope work, knockback) is working in the `utility-build` worktree: its untracked `tools/brain/damage_*.py` are its own. After it: PLAN-damage's steps on the user's OK, then 2b-2, 2c, step 3. The numbers: PLAN-utility.md, "Steps 2a-2c".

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
| 4a | **The utility brain and its input, after the tracker:** PLAN-motor M1 the key clock + the Motor's shell, **M1b the character's facts (new)**, M2 the style file, gestures, likeness score, M3 the gestures live; then PLAN-utility 1 skeleton + Potion, 2 Combat's shot, 3 Combat's where, 4 Loot, 5 Buff + Rest, 6 the long run + the dial, 7 the switch (`world.py`, brain v2 / v3 and the old KeyDriver deleted). Branches `motor-build` off `dev` (worktree `.claude/worktrees/motor-build`), then `utility-build` off it | Opus (effort per step in each plan) | **APPROVED 2026-11-29; M1, M1b DONE (2026-12-10); M2 DONE 2026-12-11** (PLAN-motor "Step M2"): under the gate against the user's own range (E5 e; a row judged only when 5 % of its range's re-samples are - the user, 2026-12-11) REF3, REF6 and M2 pass every fake-clock row; JJ2-2 misses the hand row (3 unusual of 17: the stretch's own loot holds, one chorded held shot, 15 ms between two sessions) - ACCEPTED by the user as explained; **the board row MET** (REF3 through the real clock and the board, `tools/brain/m2_board.py`: 0 unusual of 19, AUC 0.639, `late` p99 0.46 / 0.55 ms, 0 lost / doubled / out of order); the landing row MISSED - the tracker's (Open items). Today's KeyDriver misses on all four. **Since then (PLAN-utility.md holds it): `motor-build` merged in; utility steps 1, 2, 2a, 2b-1 CLOSED. 2b-0, the star's shape, MEASURED 2026-12-13 ("2b-0, measured"): meowdb's band from our feet at the attack key explains 66 of the recording's 74 dry casts (the facts' rectangle 18) and keeps 112 of 120 hits; its nine proposal lines APPROVED by the user. The moment ANSWERED (1 (b): the key-down + `us.takeoff_lag_s` less a frame; a jump-shot's rise = the curve at the chord's offset). The 2b-0 build again, 2026-12-13 ("2b-0, the build, again"): the rise check PASSED (median error +0.1..+1.0 px on six captures; the other reading 11-24 px low); the band BUILT (`us.throw_band`, `situation.py`'s four boxes, the moment) - UNCOMMITTED in the worktree with its tests and the refitted `styles/user.brain.json`; M1b's rows identical; offline 103 of the bot's 126 dry close casts no longer offered (2b-1: 56); the open loop's rows 1-3 worse than 2b-1's (offered 474 -> 451 of 569), ACCEPTED as measured by the user 2026-12-14 ("the attack key timed in the jump" = a design item for the damage plan and step 3, not built). The close and the commit, 2026-12-14 ("2b-0, the close"): the build, the arena's game by the band (`tests/arena.py`), the traces' tools (`tools/brain/arena_fall.py`, `arena_air.py`) and line 8's texts (`docs/game_rules.md` F3, PLAN-motor E7's row) are COMMITTED and pushed (980a82a, fd9f110, 0997077); the worktree is clean. The user's answers ("approved 1 to 4", "stay with design item"): the arena's fall (`_room` judges a moving hop from `x_cast`, the gesture walks up to 45 px more before its take-off) = 2b-1b's fifth item; under the band's arena "casts at nothing" is over the habit's 0.1045 on JenkinsJob2 (0.159-0.200) and the final state, so `test_the_arena_shoots_at_mobs` (that one row, split from the gate's test - every other row stays asserted) carries a strict expected-failure mark on those two, each owner gated on its row of the cause table (437 dry casts: 2b-1b "our x / both" 124; the design item "the attack key timed in the jump" - "the rise" 179; PLAN-damage - JenkinsJob2's mob on us, its `stuck` mark stays); 2b-2's list cut by three items. The suite: 1,013 passed, 3 expected failures; tick 16.8 ms, not moved. 2b-0 CLOSED by the user 2026-12-14. **2b-1b: CLOSED; its landing fix COMMITTED 2026-12-17 (f8bc50c).** NEXT, on `utility-build`: the damage plan (its session is running), PLAN-damage's steps, 2b-2, 2c, step 3** | `docs/prompts/damage-plan.md` on `dev` (Fable, max; running); then PLAN-utility.md, "Session prompts": "step 2b-2" |
| 4b | Wide maps: plan, then execute, the scrolling minimap placed by several agreeing patches (Open items, "Ideas from another bot") | Fable, max -> Opus | after the tracker (the user, 2026-11-22) | - |
| 5 | **All AI and learning options** (FSM or clone, the clone, the benchmark) | - | **postponed until the utility brain is functional** (the user, 2026-11-29) | - |

### Decided by the user (also in the rules files: `.claude/rules/gamedata.md` - the sources, movement, no server data;
`perception.md` - the graphics settings, a death's credit (question 8); PLAN-tracker - step 5 accepted; earlier: HISTORY.md)
- **2026-12-08, the way forward:** "arduino work is done, challenge server initial phase passed"; the key path as it is
  (USB-to-TTL, the board, its 8 ms grid) "is good enough to proceed and doesn't require more work for now". The motor
  and utility plans run now on this PC through the board; the bank is not re-recorded for the card (it is the exact
  reference). The MS2130 is on its way: PLAN-second-pc P1, P4-P7, PLAN-card-perception and motor M4-M5 wait for it.
- **2026-12-10, the bot's rate:** 30 looks a second (`--bot-fps`; recordings stay 60), built and merged - PLAN-motor E7 "The rate", `docs/prompts/bot-fps.md` "State".
- **2026-12-10, the characters (PLAN-motor DECIDED 11):** Beeperz wears no Speed or Jump items; Claw Mastery 11, Nimble Body max; JenkinsJob2's keys 1 / 2 = Nimble Feet / Recovery. **The final state is at the caps: Speed 140, Jump 120.**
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
- **Found by 2b-1b's live runs, not fixed:** a potion key inside a held attack ends the hold and the brain counts a re-cast; the brain has nothing that goes looking for mobs or changes floors (step 3's); `x_move`, `x_turn`, `x_back` and the turn mark are not in the tick record; a cast at a target the star in flight kills (2b-2's list).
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
- **Perion Street Corner, live:** not recognised at serve's start on 2026-12-10 00:06 (after the 12-09 client patch; a ready offline test frame, the cause not looked into: HISTORY.md, "2026-12-10 - M1's live run's findings"); recognised since (utility step 1's run and M3's two of 2026-12-11: 0.98-0.99, the camera never lost). **Its long floor is level only for 743, 900, 810, 180 and 743 px** (slopes between; motor-check lays its list on the middle 900). Brain v2 sends taps of 6-24 ms.
- **Found by utility step 1's live run (2026-12-11; PLAN-utility "Step 1", "The close"; none looked into):** a potion's HUD step comes 0.46-0.58 s after the key-down, close to the 0.6 s the goal waits before one more press; the Red Potion gave +100 HP, the MP potion +200 MP (v83: 50 / 100; not in game_rules.md); a utility run logs no physical keys; `timings.held` shows no tap; the log's `stats` fps counts the pauses. **Typing into the Claude window during a live run takes the game's focus and pauses the bot** (that run lost 85 s so): say it before a live run.
- **The 30-a-second loop's timing, left as it is (the user, 2026-12-10: "no cloud finder fix for now, no work on dxcam"; `work\fps30\REPORT-bot-fps.md`, step 4, with the fixes proposed):** the cloud finder (`clouds.py`) costs 15-58 ms in one tick once a second on cloud maps -> 1.94 % late ticks, gaps to 143 ms (utility step 1's run, 2026-12-11: 0.30 % late, the longest gap 131 ms);
  the Pacer reads only dxcam's newest frame, so after a long tick a hunt's recording loses frames (57.4 a second); frames.jsonl's `t` = when the loop took the frame (gaps uneven); serve's between-hunts Lie Detector look: 60 ms on the CPU every 0.3 s (53.5 a second).
- **Found by the amendment session (2026-12-10; none looked into - PLAN-motor parts 7 and 9, PLAN-utility measurement 7):**
  a recording's keys sit at another offset to its picture in each capture (0.013 / 0.035 / 0.080 s); November's key
  times use 2 of the grid's 4 phases; `jumpshot.py` is superseded by `amend_shot.py`; `record` keeps no profile with a stay.
  **By M1b (its "Found, not looked into"):** 4 of the 3 % line's 9 lines are false (the air time reads a frame long). **By M2's gate session:** the style holds no chorded held shot (0 of 56), so a held shot with a jump takes its jump hold from a jump-shot draw; a pool under 30 takes another character's tier.
  **By M2's board row (2026-12-11):** no two of the Motor's events shared one board report (0.0 %; the user's forwarded keys through an 8 ms poll: 1.4-1.9 %) - a device statistic, reported, never gated; holds as seen within 9 ms 98.7 / 98.9 % (M1's row was 99 %; not an M2 row).
- **The tracker sees a landing one frame late** (PLAN-motor "Step M2", decision 5): M2's landing row MISSED, 66.4 / 61.8 %
  within 0.035 s against 90 % (89.4 / 89.7 % without that frame) - the tracker's, not blocking M3; re-run `resynth.py landing`.

## Branches (2026-12-11)
- `dev` holds everything up to the tracker plan and the Arduino key path (088162e, `docs/arduino.md`); merged into it and deletable: `rules`,
  `claude-arch`, `tracker`, `data`, `moving-scenery`, `tracker-plan`. `wt64` (detached at 64f9713, in another
  session's scratchpad) is not this layout's worktree - leave it to that session.
- **`tracker-build`** (off `dev` at 8f00b8e): PLAN-tracker's steps (step 5b, 4ca4bbb + its docs, pushed). Deletable
  on origin: `tracker-build-drops`, `tracker-build-facts`. `utility-plan`: the utility / motor plans.
- **`lie-record` is gone** (here and on origin): f907df9 (serve records every Lie Detector, unmerged) is on no branch -
  `git branch lie-record f907df9` keeps it, on the user's word; `docs/prompts/lie-detector-miss.md` names its worktree.
- **`motor-build`** (worktree `.claude/worktrees/motor-build`, pushed, 4dd1ad4): PLAN-motor M1 (`--motor new`), the amendment of 2026-12-10,
  M1b, M2 DONE (row 4a), 1658114 (brain v2's claw throws). **`dev` is merged into it (57338d4: the rate, the 12-09 assets;
  the 8 tests of `test_corpus.py` pass again).** `bot-fps`: merged into `dev`, deletable; `bot-fps-step1` (28feee3, `[candidate]`, never merged as it is).
- **`tmp-assassin-brain`** (pushed, 8315a69, no worktree): the `[no-merge] brain:` Beginner fixes on top of `dev` -
  for hunts with the Arduino on the JenkinsJob profile; never merged.
- `main` has not moved since 2026-11-09 (02a639a) and has no CLAUDE.md. Parked: `vnc-keys` (the VM attempt).

## Waiting on the user
- **To start (2026-12-14), side by side:** the fix session (PLAN-utility.md, "step 2b-1b: the forecast at the landing"; no game needed) and the damage plan session (`docs/prompts/damage-plan.md`). Not decided: the Delinquent Rudolph is not among the map's tracked kinds (its sprites are in the assets) - a tracker session for event mobs, or its hits counted apart. **Footage promised by the user ("2b-0, measured", line 9; now read by the damage plan - all slope work is its own):** JenkinsJob2 on Perion Street Corner, one mob at a time, damage numbers in view, `record --character JenkinsJob2 --label thief --label star-shape`, 120-150 casts - (a) ground shots and jump-shots in place at a Stump 30-90 px UP the slope from about 100, 150, 200, 280 px and at the lip, about 8 a position; (b) about 30 ground shots at a mob 50-110 px below, 150-350 px away; (c) 20-30 ground shots at a mob 0-60 px below, 70-150 px away.
- **A merge to expect:** `docs/meowdb.md` was changed on `dev` (e3b675a, the re-read of eight pages) and on `utility-build` (section 5b, the throw's targeting search): it will conflict when `utility-build` is merged.
- **For 2b-2 (PLAN-utility "Steps 2a-2c", the list):** footage for the box - **GROUND shots at mobs 65-130 px below** (`record --character JenkinsJob2 --label thief --label ground-shot-depth`; from the floor at y 2025, x 470-630 or -630..-450, down at the floor at 2145 - the session's spots, not checked on the map) and at a slope's lip above. **Not asked yet, would close what 2b-1's measurement left open:** ground shots stepping out from 40 to 100 px; jump-shots in place at a Stump from 10, 20, 30, 40 px; held re-casts while a mob walks in. The footage is asked again only if 2b-0's measurement says the casts we have cannot settle the shape. Delinquent Rudolphs were still on the map on 2026-12-13 (2b-1's live run, 36.43 s: one knocked us off a ledge; the tracker cannot see them).
- **The rename's last leftover:** `.idea\maple-work.iml` (the IDE's project file, not in git).
- **A Lie Detector on video** (`record`): the miss of 2026-11-29 is likely explained (the client's new white-bar windows,
  a fifth template: 5cfe36d); a whole new-style one on video confirms it (detail: HISTORY.md, "2026-12-10 - M1's live
  run's findings; the Lie Detector on video"). `docs/prompts/lie-detector-miss.md` only if one is still missed.
- **Step 5b, to look at** (the plan, "Step 5b, 2026-11-29"): the corpse check made exact (step 5's loose check listed 3
  pairs on the assassin captures - each two mobs on the sheets `...\step5b\sheets\<cap>_corpse.png`); two rules came
  from the first chance run's cases (a meter fall taken back = a misread; no pad around a box measured at the key-down).
- **Promised by the user: the `--label star-shape` footage** (PLAN-utility "2b-0, measured", line 9), now read by the damage plan; the exact positions and casts: `dev`'s HANDOFF.md, "Waiting on the user". `origin/dev`'s HANDOFF.md is the plan manager's copy.
- **The fade-in measured: 0.82 s** (v83 E3: 0.32; PLAN-tracker "Step 3b, try 2") - into game_rules.md E3? (not asked)
- Footage welcome: the tracker plan's ("Footage asked of the user": a map with flying mobs), PLAN-moving-scenery's for its steps 6-7 (and its last section's questions, if open), more walks (`record --label NAME`, chat minimized).
- The "explained" reading of PLAN-data's stop rule (REPORT-track-before.md 3), to confirm or change.
