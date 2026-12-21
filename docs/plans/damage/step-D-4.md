# PLAN-damage: Step D-4

Moved word for word from `PLAN-damage.md` (lines 337-425 of it) on 2026-12-21. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 5336d897ba10085cc3443b8103e67078284289e154d9c78971aace280da8d39f

<!-- moved text below, word for word -->
### Step D-4, the run (2026-12-18): MADE by the user, to be read (`runs\v2\damage_d4`)
- **The run:** `neuro run runs\v2\damage_d4 --seconds 600 --brain utility --character JenkinsJob2 --bot-fps 30 --video`, started by the user
  at 11:12; 600 s, no pause, late ticks 0.07 %, tick p50 21.5 ms, the brain p50 / p90 0.405 / 0.578 ms; 173 casts, 28 steps away. The
  69 s run in `runs\v2\scratch` (00:45) ran beside a GPU replay (tick 28.5 ms, late 3.1 %, a pause): not judged.
- **Changed since the baseline:** JenkinsJob2 is level 15 and Lucky Seven level 4 (was 1; 97a1f47): still 8 MP a cast (141 of 141 casts of
  the `star-shape` capture), but more damage, so fewer casts a kill and fewer mobs that survive a cast. The style file's casts a kill
  are still level 1's.
- **The user's observations (2026-12-18):** "Overall very very impressed with the semblance to my own gameplay, the gameplay was much
  safer, much more human, far lesser hits from mobs". (1) "with far away mobs, the bot tends to walk right up to the mob, stop very
  shortly and then start attacking. I would attack the mob with a jump shot on the way to it, whenever I'm in range". (2) "attacking
  after killing a mob - on many occasions I saw stars launched after the mob died - this can happen to me too but it seems to me
  less frequently". Both are measured in D-4's reading; their fixes belong to 2b-2's list unless the numbers say otherwise.

### Step D-4, the reading (2026-12-18): CLOSED by the user - every gate row MET; nothing built, nothing run live
Read by two run-analysts, the baseline's scripts copied into `runs\v2\damage_d4\analyst\` (only `Y_START` 2026 and the run's name
changed; the baseline's folders not touched), the touch tools with `"bot-d4"` added to `damage_hits_lib.BOT`, their outputs in a new
folder `damage\d4\` (nothing under `damage\hits\` written). Reproduced on the baseline first: 39 kills, 27 touches / 7 hits, 17 of 134
within 30 px, row 2's dying-target split, `x_cast`, the account. The session re-checked the 12 touches (`damage\d4\events.txt`) and the
50 kills (ids ever `dying`) itself. Every table: `analyst\d4_tables.txt`; the observations: `analyst\obs\`.
| Gate row | `damage_d4` | The baseline `utility_step2b1b_2` | |
|---|---|---|---|
| **Touches a kill <= 0.45** | **12 of 50 = 0.24** (95 % 0.12-0.42); by eye 13 of 50 = 0.26 (below) | 27 of 39 = 0.69 (by eye 28) | **MET** (the two counts against the kills: p 0.0012) |
| Casts with a surviving mob within 30 px <= 8 % | 12 of 173 = 6.9 % (60 px: 12.7 %) | 17 of 134 = 12.7 % (24.6 %) | MET |
| No wait of 2 s or more beside a mob | none; the longest 0.47 s (25.33 s: a Dark Stump fading in on us). A mob on us 0.5 s, the dead zone 0.0 s | two waits (3.80, 2.17 s); 12.1 s, 4.6 s | MET |
| Step 2's row 1, casts with an MP step >= 95 % | 171 of 173 = 98.8 % | 134 of 136 | MET |
| Row 2, no live body in the band at the key (not worse) | 20 of 173 = 0.116 (the rectangle 0.116); without the 19 casts at a dying target 3 of 154 = 0.019 | 18 of 134 = 0.134 (0.112); 6 of 122 | MET, and under step 2's own 0.124 |
| Row 3, the steady rhythm (not worse) | moving off 0.050 s (n 34), in place 0.004 (n 39) | 0.057 (n 22), 0.010 | MET (moving still over step 2's own 0.04) |
| Rows 4-7 | 0 of 19 ground / held casts with a mob in the punch zone; no profile line; HP never under 411 of 554; MP potions 6 / 6; no key left down | 0 of 14; met | MET |
| Reported: hits a kill; steps a minute | 3 of 50 = 0.06; 28 steps = 2.82 (yours 2.4) | 7 of 39 = 0.18; no step in that brain | |
- **The one MISS left out:** 27.30 s, a real MISS by eye; `damage_hits_purple.py` calls it `other` (654 px of text under its 800: our
  jump cut the crop). The baseline has one too (a fading MISS near 468.8 s). The run's other 8 `other` events are our own critical
  numbers over mobs (pink, new with Lucky Seven 4): rightly left out.
- **Who closed the gap, the 13 by eye** (`d4_touches.txt`; every toucher tracked in the second before, but for the one fading in):
  **our hop 7** - three a turned jump-shot "in place" straight after a step away (27.30, 285.26 a hit, 286.76), four a moving jump-shot
  (392.96 a hit, 398.80, 411.40, 577.90 after a step); **the mob 4** - two spawned on us or 32 px beside us (25.36; 49.80 a hit), one
  walked under our jump (340.90), one onto us after our landing (391.33); **our approach walk 2**, both into a mob that was not the
  target (386.80; 396.90: 2.1 s through Stump 79 on a slope). Two of the 13 on a slope. The baseline's 27: hop 16, the mob 9, walk 2.
- **The steps** (`d4_steps.txt`): 28, the gap at the choice a median 9.5 px (11 with the mob on us), walked a median 44.5 px; all on the
  bottom chain, none into another mob, none twice with no cast between; the next cast a median 0.93 s later, 22 of 27 hit. **No jump over
  a mob was offered on any tick.** **(A) 8 of the 28 were chosen 0.03-0.13 s before their mob died by a star in flight** and then walked
  on 153-160 px (D4's "walk on until a shot is on offer"), the next cast 2.4-81 s later. **(B) A turned jump-shot "in place" hops a
  median 74 px to its side** (n 15, -19..106; not turned: 0, n 53): the turn tap goes down 0.04 s before the jump key and comes up 0.09 s
  after it. After a step that hop goes back at the mob: 4 of the 13 touches, and 5 more landings 0-4 px from it. Whether the brain's
  forecast (`x_turn`) held those 74 px is not in the tick record.
- **`x_cast`** (in place / ground, no turn): n 63, median 0.0, p10 -0.8, p90 +3.9, 3 over 15 px (the baseline 12, min -66.7).
- **The account** (596.4 s; the baseline in brackets): waiting with mobs only on other floors 303 s (392), shooting 170 (133), walking
  59 (42), no mob seen 57 (3.4: two stretches at the top right), a mob on us 0.5 (12.1), the dead zone 0 (4.6). The log's 26 `stuck`
  lines, 7 stretches: only "wait" on offer, every known mob 223-575 px above (120 s on the slope at x 488) - step 3's, as before.
- **Lucky Seven 1 -> 4, the damage's share** (`d4_compare.txt`): casts a kill, the same mix of kinds on both, 4.68 -> 4.02 (-14 %; the
  casts that hit -16 %). Touches a kill = time with a surviving mob within 150 px a kill (2.29 -> 1.33 s, -42 %) x touches a minute of
  that time (18.2 -> 10.8, -41 %): about half of the fall is less time near mobs, half fewer touches while near; the damage accounts
  for a small part of the first half. An estimate, not an A/B. **The style's casts a kill are level 1's** (Stump 3.0, Dark Stump 5.0);
  the run: casts that hit, a kill, 2.56 / 4.06 on average; casts up to the kill at the logged target, a median 2 / 3.
- **How far the two runs compare:** this one started on the y 2026 level, not the basin, and spent 195 s at the upper right (19) and
  52 s in the basin (274); 173 s standing on slopes (38); 18 of its 43 kills cast at were Dark Stumps (7 of 31). Mobs seen 3.3 a tick
  (3.6), at our height 0.51 (0.44); other players on the minimap 1.4 (3.5). No Lie Detector.
- **Observation 1, the far mob: holds in part** (`obs\openings.txt`, `approach_offer.txt`). A first cast after a walk that began
  beyond the reach R: moving in 12 of 17 = 0.71, yours 30 of 43 = 0.70 (JenkinsJob2's reference). The distance at it, of R, p10 / p50 /
  p90: the bot 0.30 / 0.73 / 0.985, **yours 0.54 / 0.82 / 1.03** (the baseline 0.27 / 0.63 / 1.03). The target inside R before the
  cast: 0.70 s / 85 px at the median (yours 0.41 s / 44 px), p90 1.78 s / 248 px (1.12 / 147); the stop before a cast not moving 0.228 s
  (n 5; yours 0.060, n 13). **The cause: the distance drawn for the approach** (`combat.py`, "not yet at the distance drawn for this
  approach": no shot at the approach's target before it). The run's ticks through today's brain again without that hold (the same best
  option on 1,290 of 1,313 approach ticks): a moving jump-shot at the target comes on offer at 1.21-1.25 R on 17 of 23 approaches, the
  hold kept it off 342 of its 469 ticks, and it is the best option by u on 366 of 551. **`approach_R` (n 401) is the wrong pool for a
  far mob:** it holds walks that began inside the reach and mostly Beeperz's - 21 % of it under 0.4 R, 2 of your 43 from far. The
  cases: 333.80-340.41 s (drawn 0.134 R, cast in place 36 px from the Stump after 1.78 s / 248 px inside R; `obs\sheet_a340.png`),
  554.13-557.29, 395.30-398.26.
- **Observation 2, stars after the death: holds** (`obs\dying2.txt`, `surplus_why.txt`). A cast with no live mob left for its star:
  **20 of 173 = 11.6 %** (the target by geometry 10.4 %), the baseline 8.8 % (9.6), **yours 13 of 507 = 2.6 %** on JenkinsJob2's
  reference (Beeperz 5.1-8.8 %). All 22 casts at a target dying at the key or killed by an earlier star were decided before the tracker
  showed it. **Two causes: (a) the gap of about 0.11 s** between the moment the brain stops counting a star in flight (the hit line)
  and the die pose the tracker sees - all 12 of the baseline, about 14 of the 22 here; **(b) the casts a kill of level 1** - 8 here
  (64.97, 77.60, 80.57, 263.30, 309.77, 401.00, 402.93 s and the held cast at 39.73), decided while the star before still counted.
  Your own casts at a dying target mostly had another live mob in the band: the star went on to it.
- **Not known:** a mob's HP meter and the flights at a decision are not in the tick record (so not whether (A)'s steps counted the
  star in flight); your decision moment is a convention (the jump key - 0.3 s); the reference capture is at a lower Lucky Seven.
- **Found, for the user's word on where each goes** (none built; 2b-2's list unless said otherwise): (1) the casts a kill and R of
  the style refitted at Lucky Seven 4 (needs your play at that level: the `star-shape` capture's 141 casts, or new footage);
  (2) the 0.11 s between the flight's counted end and the die pose - the dying-target casts and (A)'s 8 steps; (3) (B), the turned
  jump-shot in place's 74 px after a step; (4) the approach's pool, walks from beyond the reach alone; (5) an approach through a mob
  that is not its target (2 touches); (6) `damage_hits_purple.py`'s MISS cut by our jump, and the critical numbers' colour.
- **ANSWERED by the user 2026-12-18: "close d4, 3 and 5 become d6".** D-4 is closed as met. The plan manager re-checked against the
  output files: 12 of 50 and 27 of 39 (`analyst\d4_gate.txt`), 12 of 173 within 30 px (`close_run.txt` B2), the events 9 MISS + 3 hits
  (`damage\d4\events.txt`), the exposure's arithmetic (`d4_compare.txt`: 89.1 s / 39 and 66.6 s / 50; its "touches a minute of that
  time" divides ALL touches by the time near a mob, 27 and 12, not only the 23 and 10 that fell inside it). **Where the six go:**
  (3) and (5) = a new step D-6, after D-5 (the steps' table; its gate is the manager's proposal, for the user's OK). (1), (2) and (4)
  are on 2b-2's list (PLAN-utility.md, "Steps 2a-2c", dated 2026-12-18), (1) first: it needs the user's farming at Lucky Seven 4 (the
  30 minutes on Perion Street Corner of "Footage asked of the user", line 2). (6) is fixed at D-5's start, test first.

