# The clearing loop: the log (branch `clear-build`; the order and the rule: PLAN-movement.md, "The clearing loop")

Begun 2026-12-29. Base: c964cdb2, `recorded/Beeperz-2026-12-27` (Steel Titans), The Murky Swamp II, 996 s a run. Kept by the manager after every round; +- = 95 %.

**THE USER'S ANSWERS, 2026-12-29 05:15 ("1 yes 2 yes 3 yes 4 yes"):** round 1's 160 new pairs decide, so **ROUND 1 IS KEPT** and is the best version from here on (`left2`: ff2ba8dd with `where_just_left`; the switch's default goes on when the kept changes are put together); **the new claw judges** (profile `Beeperz`, against `left2`; Steel Titans once in the exam); the stop's judge is put right; the hole behind the `stuck` run is mended behind a switch.

## Step 0 (read 2026-12-29)
One agent's (Opus); the manager held its report against the stored tables. Tools: `tools/brain/clear_parts.py` (the table, from stored runs or a hunt's folder; "raised" is read off the map), `tools/brain/clear_runs.py` (`run`, `pairs`; each arm a
frozen copy of a commit), 26 tests (8481f589). It gives `small.py`'s table on the old hunts to the digit. Outputs: `F:\dev\maple-corpus\work\movement-plan\clear\` (`parts_sim.txt`, `parts_H3.txt`, `parts_new.txt`).

| Seconds a kill, raised floors, bot - user | Live, H7 H4 H3 | Simulated, today's bot |
|---|---|---|
| all | +0.93 [0.70, 1.18] | +0.58 [0.33, 0.79] |
| **a climb that came back to its floor** | **+0.29 [0.17, 0.44]** | +0.01 |
| to the first shot, visits with a shot | +0.10 [0.06, 0.15] | +0.12 [0.07, 0.16] |
| gap, the next shot to the same side | +0.09 [0.04, 0.15] | +0.12 [0.06, 0.19] |
| gap, the next shot to the other side | +0.08 [0.03, 0.13] | +0.06 [0.00, 0.11] |
| gap with a hit in it | +0.12 [0.08, 0.16] | +0.06 [0.01, 0.11] |
| after the last shot, leaving by himself | +0.08 [0.00, 0.16]; same mobs at arrival -0.01 | +0.12 [0.04, 0.20]; same mobs +0.04, chance |
| swings | +0.11 [0.04, 0.19] | +0.04, chance |
| no shot at all; thrown off | +0.04; 0.00 | +0.03, chance; +0.01 |

- **A third of the live loss is gone already:** the climbs that came back were the rope fault mended by MV-4c (after H7 and H4; H3 and the three newest hunts 0.01-0.04). H3, the one old hunt with it, is at +0.51 [0.24, 0.80], today's bot simulated at +0.58.
- **Leaving is not slow for the same number of mobs, live or simulated.** The bot arrives where fewer stand (2.05 against 2.69 live, 2.26 against 2.80 simulated): +0.33 [0.18, 0.50] of the 0.93, +0.19 [0.06, 0.29] of the 0.58. For the same mobs it kills as many a visit.
- **More kills a visit is no gain by itself:** the stored hard ring has +24 % kills a visit and the same seconds a kill (-0.02 +-0.06). A change is judged by EXP and the "same mobs" rows.
- **The simulator does not show** the climbs that came back (nothing to work on). Not settled there: swings, visits without a shot. A mob ahead / behind only / none in reach: not in the stored runs, new runs keep it.
- *b, the hunts since MV-4f, new gear* (165 visits, 380 kills, 2.59-2.72 s a kill, 2.04 casts a kill): to the first shot 0.52 s a visit against 0.58 before, chance; the gap to the same side 0.20 s a shot (the old bot 0.16, the user 0.14 with the old gear). The totals cannot be held against the user's old-gear play.
- The weakest number is the user's side in the simulator: 66 visits of one hunt.
- The stored `as_is_1..40` are today's brain to the last event (one run of 60 s).

**c, the base** (6ac466c0, code 015728cac4, Steel Titans, seeds 1-40, 996 s; mean, sd between runs; nobody died, no run stopped):

| | EXP an hour | Kills an hour | Touches a kill | Hits a minute | Pauses a minute | Casts a kill |
|---|---|---|---|---|---|---|
| The Swamp | 48,894 (2,041) | 993 | 0.405 (0.054) | 4.68 | 2.05 | 2.33 |
| Line 1 | 37,901 (1,586) | 1,354 | 0.149 (0.022) | 0.82 | 2.97 | 1.33 |

**The same with the new claw** (profile `Beeperz`; ready, not the loop's measure unless the user says so): the Swamp 57,115 (2,345) EXP an hour, 1,161 kills, 0.306 (0.044) touches a kill, 3.93 hits a minute, 1.74 casts a kill; Line 1 37,709 (1,420), 1,347, 0.142 (0.026), 0.63, 1.33: no gain there.
On the Swamp 40 of 40 have the EXP of the likeness session's stored `as_is` runs. Batches: `...\clear\batches\`.

**Leaving, read by a second agent on its own reader (83e8b448, `tools/brain/clear_leave_*.py`, outputs `...\clear\leave\`): closed, nothing left to win.** After the last shot, s a kill against the user's 0.387: H7 + H4 (before MV-4c) +0.392 [0.25, 0.56], H3 +0.037 [-0.04, 0.16], six
hunts since MV-4f (new gear) +0.035 [-0.04, 0.10]; a visit 1.05 s against 1.13. Of the old 0.29: climbs up and back 0.17, fewer kills a visit 0.16, the bot's own delay negative. The walk through the last kill works at 89-92 % of the last shots.
- **What is left is where it goes:** straight back to the ground just left 36 % of the raised visits (H3 and the six new; the user 11 %), finding 1.60 mobs there, 2.55 elsewhere. With the same ground and mobs found it kills as many as the user. It leaves no more alive behind than the user (0.27 and 0.23 a visit).
- **Not to be made faster:** 73 % of its leavings begin without any stand, the user's 41 %; the user hops in 12 % of the visits, the bot never.
- Found: a step away goes on after its mob is dead (`combat.py:1357`, `_step_over`; 5 of 471 visits, 1.3-3.2 s each); one simulated hunt (`as_is_3`, 829-907 s) paces under a rope for 78 s, cause unknown.

## The queue of ideas
More come from the other session (the user, 2026-12-29: "the other session is searching for more ideas to get that exp and will send them to you, you add them to the loop"). Each gets a line here when it arrives: the idea, whose, the
evidence with its n, the part it should move, what binds against it. The order of trying is the manager's, by the seconds left in the part; the rule for keeping one is the same for all, and an idea dropped untried is written down with the reason.

| # | Idea | From | Evidence | State |
|---|---|---|---|---|
| 1 | Leaving: the last shot carries us toward the way out; the way on ready when the killing star is in the air | the user's order | +0.29 s a kill live, before MV-4f | CLOSED untried: the bot leaves as fast as the user since MV-4c (step 0) |
| 2 | Arriving: the first target chosen and faced in the air or on the rope, the attack key timed for the landing | the user's order | +0.23 s a kill live, before MV-4f | mostly answered: at a rope's top 71 of 99 first shots already use the user's answers (mean 0.36 s, theirs 0.45); the rest begin with a step or an approach: ROUND 2 takes part of it |
| 3 | The order of the mobs: one sweep from the way in to the way out | the user's order | none measured | CLOSED untried: the bot's order is as good as the user's ("The order of the mobs") |
| 4 | Fuller platforms (more kills a visit), in a general form, no list of one map's floors | the user's order | the ring: EXP +2.9 +-2.0 % and +2.4 +-2.2 % | waiting |
| 5 | Judge the loop with the new gear instead of Steel Titans | the likeness session, batch 1 | 22 pairs, the Swamp: 57,182 EXP an hour, +16.6 +-4.0 % over the old gear; a Ligator 2.00 shots, not 2.98; roads cost more than shots there | DECIDED by the user 2026-12-29: the new claw judges from round 2's repaired form on |
| 6 | Fewer shots that hit nothing: no shot at a mob our star in the air already kills; no shot too early or to the wrong side | the same | new gear 11.7 % of the shots, old 10.5, the user 10.0; 974 dry shots in 15 old-gear hunts: 22 % with a killing star in the air, 34 % followed by a hit within 1.2 s, 44 % neither; ceiling about 8,000 EXP an hour | smaller since batch 2: live 7.9 % (n 3,283) against the user's 7.0 (n 2,171). Left to win: a mob ahead at our height under 60 px (47 an hour, the user punches there) and one 60-130 px too high or low (7); beyond the user's rate: asked first |
| 7 | Ropes: grab higher; leave sooner when the exit is free; a jump or a drop where both lead there | the same | old gear, simulated: bot 210 trips an hour of 2.18 s, the user's ONE hunt 188 of 1.56; live 9 s a minute against CF 8, K3 5 | WITHDRAWN by its author, untried: live, the trip up without the standstill 2.01 s (the bot) and 2.07 (the user), caught at 74 and 69 px; the gap was the user's one simulated hunt. Left: ways without a rope 1.02 against 0.77 s, about 1 % of the time |
| 8 | Zones: which set of the Swamp's floors pays most, by the option "marks", no code | the same | none | DROPPED untried, its author's withdrawal: 16 mobs in all over 26 spawn points, floors nobody visits fill up and starve the rest |
| 9 | Haste to level 20 (now 1): a matter of skill points, not of the bot | the likeness session, batch 2 | by the sheet: walk 187.5 instead of 162.5 px a second, climb 150 / 130, jump 603 / 554; Claw Mastery at any level leaves a Ligator at 2.00 shots; not run | no round here; run by that session, new gear, 20 pairs, the Swamp: level 10 EXP +3.1 +-3.0 %, level 20 +4.8 +-3.2 %, touches a kill -4.4 +-7.9 %: the user's points to spend |
| 10 | THE GENERAL FORM OF 4: expect mobs on a floor by the time since we left it; one left under 20 s ago is nearly empty | the same | simulated: a visit to a raised floor earns 1.8 / 9.6 / 12.2 / 13.9 / 15.0 EXP a second with 0 / 1 / 2 / 3 / 4 mobs at landing; landings with 0 or 1: the bot 35 %, the ring 18, the user's one hunt 24; under 5 s away 9.7, over 60 s 14.1 | ROUND 1: KEPT |
| 11 | Shot rhythm: a held key for the second shot at a mob that needs two | the same | gaps under 0.1 s between two shots on one ground: the bot 20 %, the user 35; its guess +1 to +3 %; a hold from the air alone gave nothing (MV-4f) | goes into 16 |
| 12 | The gaps between two shots, same side (+0.12 s a kill simulated, +0.09 live) and other side (+0.06, +0.08) | step 0 | the table above | answered ("The gaps between shots"): ROUND 2, 16, 17 |
| 13 | A step away ends when no mob that will live is near any more | step 0's second agent | about 0.009 s a kill; walking away from nothing is visible | ROUND 2 |
| 14 | A thin seen floor (one mob) does not hide a much better believed one, wherever it lies: round 1's rule, wider | the likeness session's measurement, the manager's reading | below; against it: one tier for all lost EXP | NOT KEPT: EXP +0.06 +-1.2 % on rounds 1 and 2 |
| 15 | A FLOOR's worth instead of a place's (a stretch of it): all mobs known or believed on it, its time = the way + clearing them all, seen and believed in one list, the habit kept | the likeness session, batch 3 | a ceiling from saved new-gear hunts, one step ahead: another floor was better in 38 % of 1,816 choices on the Swamp (about +5,000 EXP an hour) and 59 % of 1,271 on Line 1 (+2,500); its author hopes for half at most; an untested guess at the cause | CLOSED untried in the simulator: in the model the Swamp +0.2 +-1.1 %, Line 1 -1.1 +-1.3 % ("Which floor next") |
| 16 | A hold goes on while its mob lives | the gaps' analysis | after a held cast the user goes on in 83 %, the bot in 15-22 % (simulated 86 and 26 %); held casts 15 % of the user's, 3.5 % of the bot's; 0.04-0.10 s a kill at the user's full share | CLOSED for EXP, untried: 0.15 % of the time with the old claw, 0.04 % with the new ("Why a hold ends"); a repair for looks, not before the loop's end |
| 17 | A step away only from a mob within about 100 px when a shot is on offer | the same | steps 12.3 / 10.1 % of the gaps (old / new hunts), the user 4.9; 64 of 129 such steps from a mob over 100 px off; 0.01-0.02 s a kill simulated, 0.03-0.05 live | ROUND 4 in another form: the level of the habit, not its distance |
| 18 | The step back as a hop: jump away, turn in the air, shoot after the landing, as the user does in 23 of 62 | round 2's builder, CF + K3 | the user steps back further (86 px, the bot 50-64) and less often; no gain measured | waiting: a new kind of step, more for looks and touches than for EXP |
| 19 | Line 1, seed 18, 86-117 s: the bot paces 170 px to and fro, 25 turns, no kill, the mover never reaching its place | the review of round 1 | one case, seen in both arms' code | cause proven, repairs being built ("The walking to and fro") |
| 20 | One list always: every unseen floor competes with the seen ones, the habit kept | "Which floor next" | in the model +1.2 +-0.8 % over round 1 on the Swamp, Line 1 the same | ROUND 3: NOT KEPT, EXP -0.2 +-1.4 %; touches a kill -5.5 +-4.7 % |
| 21 | 20 with the best place AFTER the next one in the value | the same | +1.5 +-0.8 % over round 1, not told from 20 | CLOSED untried: 20 was not kept |
| 22 | Fewer quick turns (the bot 5.7 a minute without round 2, 6.7 with it; the user 3.7-4.5) | the review of round 2, the manager | too many before the loop; "into a step", "out of a step" and turns with no step are most of them | for looks, not for EXP: a later round |
| 23 | A mob too close for any shot: do as the user does | round 4's builder, the manager | the bot gets out of such a moment as fast as the user (simulated 0.96 s to the next star, the user 0.89; hit as often), but gets into one three times as often (3.1 against 0.8 a minute on the Swamp) | CLOSED for EXP; its two faults: ROUND 5, NOT KEPT: EXP +0.3 +-1.0 % |

By the same message, time with the new gear: shooting 35.6 %, walking up 25.3, travelling 19.3, ropes 14.6, else 3.4, waiting 1.8 (old gear 40 / 24 / 17 / 13 for the first four; the user, old gear, 48 / 26 / 15 / 8). Not checked by the manager. Scripts: `likeness_swamp\leads.py`, `dry.py`, `build.py`, `newgear.py`. Batch 2 (2026-12-29) took 7 and 8 back and made 6 smaller; its scripts: `refill.py`, `live3.py`, `mine2.py`, `mine3.py`, `haste.py`.

**The belief knows, the choice does not ask it** (the likeness session's message, 2026-12-29; new gear, 20 hunts of the Swamp, a silent recorder at every choice of another ground; not checked by the manager): on floors wholly out of view the true mobs go with the bot's belief at r 0.84 (16,510 floor-moments, not independent), with the time
since we left at 0.26, which adds nothing to the belief; the belief is 0.5 mob too low (2.02 against 2.48). Of 2,703 choices that landed within 8 s 27 % met 0 or 1 mob; in 84 % of those the bot knew it, 95 % were chosen in the seen tier, and in every one it knew of 2 or more on some other floor (how far off is not in the number). Line 1 is to come.
New-gear hunts with their events: `likeness_swamp\runs\haste1_*.pkl`.
**Batch 3 of that session (2026-12-29), its last from saved data; not checked by the manager:** Line 1, 10 hunts: belief and true mobs r 0.80, 46 % of the landings met 0 or 1 mob, known at the choice in 83 %, 96 % chosen in the seen tier: the same fault. *finish* (stay while a known mob is on our floor), old gear, 40 pairs: EXP **-3.1 +-1.7 %**, touches a kill -4.1 +-6.0:
closed, and with it "the ground floor is left too early". *nofall* (not the game), 40 pairs: EXP +1.2 +-1.5 % for 46.6 -> 28.4 falls an hour: the falls are a small lever. Readers `regret.py`, `test_read.py`, `haste_read.py`; hunts `runs\{haste1,line1,finish,nofall}_*`.

**The gaps between shots, raised floors** (an Opus agent, 2026-12-29, fa9363fd, `tools/brain/clear_gaps_*.py`, outputs `...\clear\gaps\`; 25 cases looked at one by one). The ordinary rhythm is the user's: gaps up to 0.3 s to the same side 0.14 s (median) for both, live. The excess is long gaps and missing held casts; no single cause is over about 0.05 s a kill.

| Cause, s a kill | Simulated | Live, old hunts / since MV-4f | Where |
|---|---|---|---|
| the stand between a step away and the turn: 0.17 s (median, n 211 / 54 / 639 simulated), the user 0.00 (-0.04 to +0.04, n 66) | 0.035 | 0.048 / 0.026 | `combat.py:1357` tells the step's end only once it is reached, `:2081` lets the walk key go, `motor.py:554` then draws a surprise's reaction |
| more steps away than the user | 0.01-0.02 | 0.051 / 0.030 | `combat.py:1219`, `step_near_px` 150 |
| the rope's top, shots without an answer | up to 0.049 | - / 0.036 | mostly the two above |
| holds that end after one cast | 0.01-0.02 | 0.01 / 0.04 | `combat.py:976`, `:1033`; the reason not found |

- Not causes: landing late (0.02 s), the kinds of shot (key to next key the user's), refused shots (0.04), a mob walking into reach (0.47 s, the user 0.55). MV-4f mended the turns.
- No mob in reach: 0.076 s a kill in the old hunts, 0.120 with the new claw, the user 0.030: the stronger claw empties floors sooner; that is where to go, not the shots.
- **The user's one simulated hunt is played unlike their live ones** (36 % held casts against 15 %): rhythm is measured on CF and K3.

**Why a hold ends after one cast** (an Opus agent, 2026-12-29, 3ac17607, `tools/brain/clear_hold_*.py`, outputs `...\clear\hold\`; 25 cases looked at): a timing fault, not a choice. The hold's key-up is drawn from the user's own and falls, in about half of the ends with a mob in reach (57 % live, n 61), before the next shot is chosen (0.2 s before the body is free),
so "hold" is not on offer (`combat.py:970`, `:976`); in 5 % it is chosen when the key is already up and the bot waits 0.15 s longer. The user goes on in 92 % (n 127) while the mob lives and is the nearest, whatever its distance or blows left. Holding on saves 0.10 s [0.05, 0.15] a cast, no more touches are seen; at the user's full share of held casts at most 0.6 % of the time.
If ever mended for looks: ask one or two looks before the planned key-up, and fit the habit again with an input "after a held cast".

**The hunts that stopped by themselves: two OLD faults, neither round's doing** (round 1's builder, 2026-12-29, replayed look by look; seeds 37 and 451 play the same to the last event with round 2's files taken out; round 1's rule was not acting in any of the three). About one stop in 61 hours of play over all arms (3 in 184 h): the base's 0 in 84 h has a chance of 25 %.
- **A, up let go just short of a rope's top** (seed 37; seed 30 of `end2`): two looks before the way out the goal's point moves with its mob, Combat makes a new mover, and the old one's promise to hold up past the exit dies with it; the body hangs 1-2 px under the top, the tracker says "stand", the jump keys do nothing. `mover.py:385` `leavable`, `:1119`. MV-4e's repair works only while a way is under way.
- **B, a buff dated by a tap the game did not take** (seed 451): thrown into the air at the first taps, the third is taken; the Motor has us free 0.33 s too soon and jumps inside the action. `motor.py:203`, `buff.py:178`. In 0.6-0.8 % of the buffs a later tap is the one taken, in every arm.
- **Both built, off** (2026-12-29): A `utility.rope_top_kept` (d75343b2, `mover.py:393`: the way out is not left from about two looks before the exit until we are out, or thrown off and landed; 7 test cases); B `utility.buff_taken` (6a39952e, `buff.py:210`, `Motor.acted`, `door.py:204`: the first tap made while the pictures before and after it show us standing; 6 test cases). The three hunts reach 996 s; off is the base's run.
  B live: the tracker names the first fitting tap, also one in the air, so the buff goal works it out itself; seen 0.22 s after the key (52 card hunts, 382 buffs), too late in about 1 % (second tap taken) and 9 % (third). Not covered: a shot whose turn tap is already out. **Harm not ruled out on Line 1** (arm `mend`, both on, 40 pairs a map against the base, seeds 1-40): the Swamp EXP +0.8 % (+-0.85), touches a kill -1.1 % (+-2.5), 17 runs the same; Line 1 EXP -1.5 % (+-1.53), at the edge of chance, touches a kill -2.4 % (+-5.7), only 1 run the same: they act there in nearly every hunt. New seeds 41-80: EXP -0.5 % (+-1.3), all 80 -1.0 % (+-1.0). Each alone on 1-40: **the buff's repair harmless** (+0.06 % +-0.22, 38 runs the same); **the rope's is too broad** (-1.5 % +-1.5, 39 of 40 runs changed for a fault of one rope in thousands: every ordinary exit waits two looks). Sent back to be narrowed to the fault's own case; no hunt stopped.
- **The suite's `stuck` run explained too** (JenkinsJob2, seed 1; not the facing fix's fault): a mob within the reach sideways but 97-116 px lower gets neither a shot nor an approach (`combat.py:1610`, `_beyond` does not ask the height). Only that test, which hides the picture from the brain, meets it; with a picture `where.py` answers, and 30 stored hunts have no `stuck` line. Mend it or accept it as the test's own: the user's to say, before the check.
- **The rope's repair narrowed** (0393c1ad, `mover.py:893`): every exit may be left as today; only when a picture taken after up was let go still shows our feet under the floor is up pressed again and the way not left for a shot. Seeds 37 and 30 reach 996 s with no dead key; on Line 1 and the Swamp, seeds 1-3 each, 6 of 6 runs are the base's to the last event.
- **The stop's judge put right** (3e9d9001, `lateness.py:158`; the user's yes): a buff's tap with the pictures before and after it both in the air starts no action. Over 1,427 stored runs the only stop that changes is seed 451's; 38 of about 373,000 verdicts on single jump keys do. No switch: from here on both arms of a comparison come from the same commit or say so.
- **The `stuck` hole closed** (`utility.approach_low`, off; f4475818, never 7620f529 alone; `combat.py:1622`): a mob too low or too high for the band is walked up to, only standing with no shot on offer and no place told. The one-floor test: 0 of 12 runs stuck (1 of 12 before); in four hunts on real maps it never acts.
- All repairs together on round 1, new claw, 40 pairs a map (arm `fix`, f4475818): **no harm.** The Swamp EXP -0.1 % (+-0.3), 37 runs the same; Line 1 +0.10 % (+-0.51), 37 the same; no hunt stopped.
- To be on in the exam. For the user: the stop's judge (`lateness.py:150`) takes taps made in the air for an action's start; put right it would not have stopped seed 451. Not touched: it is their stop rule.

**Which floor next** (an Opus agent, 2026-12-29, e3b8af6c, `tools/brain/clear_floor_*.py`, outputs `...\clear\floor\`): about 20 rules compared in a small model of the hunt (the simulator's world, the brain's own `where.py`, simple hands; 3-5 s a hunt). It was held first against what real pairs had shown: all four signs right (round 1, the ring, *finish*, likeness 0), losses right in size, gains at a third to a half: good for sign and rough order, not under about 1 %. Valuing a choice one step ahead, as the 5,000 EXP ceiling did, has the ring's sign wrong: not to be used.

| Rule, EXP against today's, model | The Swamp | Line 1 |
|---|---|---|
| round 1 (just left) | +0.9 +-0.8, new claw +1.6 +-1.5 | +0.3 +-0.6 |
| a thin seen floor does not hide the others (14) | +1.6 +-1.4, +1.7 +-1.2 | +0.2 +-1.9 |
| a floor's worth instead of a place's (15) | -0.1 +-1.7, +0.5 +-1.2 | -1.1 +-1.3 |
| **one list always (20)** | **+2.3 +-0.9, +2.2 +-1.6** | +0.1 +-0.9 |
| 20 and the best place after it (21) | +2.7 +-0.9, +2.1 +-1.8 | +0.8 +-1.1 |
| every mob's true place told | +2.9 to +4.5 | - |

- **The prize is small:** even with every mob known +3 to +4.5 % over the bot before the loop; round 1 has +3.2 of real ones.
- One list always goes straight back more (+4.5 +-1.4 points; the user about 10 %, the bot 23-27) and is touched less (-0.035 +-0.016 a kill). The habit is needed: without it -5.7 %.
- The agent had looked into the 160 pairs of round 1 before their end, by mistake; used for nothing, the manager's reading was at the end as written.

**A mob too close for any shot** (round 4's builder, 2026-12-29, 2500508f on `clear-r4`, `tools/brain/clear_close*.py`; 238 moments of the user's over seven recordings, 12 hunts of the bot's): nothing large to win a moment. The user walks off in 26 % of them, the bot in about 80; the rest of theirs is hops, a walk through, a shot at once (16 of 36 hit anything): not worth copying.
- The bot lives nearer to mobs than the user in every way it gets there: MV-4d's finding again; its twelve changes brought little, so it is not counted on. Live, new claw, it takes 0.40 s [0.15, 0.67] longer than the user (old claw); the simulator does not show that.
- **Two faults:** (1) a step's promised place is judged with the mob where it stands now; it follows: at 104 of 187 places reached (Line 1 59 of 87) there was no shot, and those steps take 1.4 s instead of 0.8 (`combat.py:1269`). (2) It steps away from a mob whose shot it has just declined (`_steps`, `:1315`, does not ask `passing()`): 46 of 329 moments, 45 of 194 on Line 1.

**The order of the mobs on one floor** (the floor study's agent, 2026-12-29, 34878dcf on `clear-r3`, `tools/brain/clear_order*.py`, outputs `...\clear\order\`): closed. The bot shoots a floor's mobs in as good an order as the user: 0.065 s a kill from the best one live, 0.076 simulated, the user 0.063. The best order is worth +2.5 % EXP on the Swamp [2.3, 2.7] and +1.25 % on Line 1 [1.1, 1.4] only with foreknowledge of every mob's walk, the births and the exit;
a perfect plan over what is in the picture brings +0.65 and +0.3 %, no more than always taking the nearest. In the small model no sensible order gained. Mobs in reach on both sides are rare (10-19 % of the choices), and there the bot keeps its side as often as the user (58 and 59 %).
- *Seen beside it:* the live bot turned its way round more often than the user, 0.73 a kill against 0.45 on raised floors with the new claw (before rounds 2 and 4); the simulated best version 0.53. Most of those turns are not the order's.

**The walking to and fro: one OLD fault, no round's doing** (an Opus agent, 2026-12-29, 18b38daa on `clear-r4`, `tools/brain/clear_pace*.py`, outputs `...\clear\pace\`; three cases replayed, every event equal). The body model runs three copies of us, one 28 ms ahead; since the card's pictures are dated better the delay left is under that, so a key's release told late is lost there, and at a landing the middle copy can take over the wrong keys (`nav/body.py:270`, `:689`).
With `up` or `down` believed held every take-off is foretold wrong and refused: 239 times in 94 s in the worst case. A refused take-off counts as no failed move, so nothing ended it.
- *How often:* 9 hunts of 1,937 stored (535 h), mostly on Line 1, the longest 110 s, in the bot before the loop; about 0.1 % of the EXP there. Live (40 hunts, 5.6 h) the wrong key was there 9 times for 3 s or more and never made the bot pace; no stretch of 20 s since MV-4c.
- *Repairs being built, each behind a switch:* the middle copy lets go of a climb key our log has up (5 of 6 ordinary hunts the same, the sixth had the fault); a net: 12 take-offs refused running and our body is taken from the picture again, with a log line; the circle of falling off a floor's end and climbing the same rope.
- **Built, off** (4932e311, c07935dd, 238df600 on `clear-r4`): `body.climb_told`, `utility.refused_reseat` (12), `utility.floor_end_held`. Off is the same run; on, the three cases and two rope circles have no such stretch any more, five of six ordinary hunts are the same to the last event, the brain's time +0.002 ms. The net alone ends each case after one act, with its line in the log. **Everything kept with all repairs against rounds 1, 2 and 4, seeds 1-40 (arm `all`, 238df600):** the Swamp EXP -0.15 % (+-0.7), 32 runs the same, touches a kill +1.4 % (+-2.2); Line 1 EXP +0.11 % (+-1.27), 14 the same, touches a kill +2.46 % (+-3.75); no hunt stopped: no harm shown.
- *Found with it:* since the stop's judge was put right (3e9d9001) an old hunt's own code could not be played again in the simulator: mended (d1baf7f2), six old hunts the same to the last event on both engines. The exam of the simulator (`neuro sim exam`) makes its forecasts anew.
- **For PLAN-tracker (M7):** our tag hidden at the Swamp's rope x 252: 21 stretches of up to 40 s in the simulator, which draws the hole's length from a recording; live since 26 December mostly 3-4 s.

## The rounds
### Round 1: the floor just left does not hide the others (written before it is run, 2026-12-29)
**The fault:** an unseen floor is not considered while any mob is seen on any floor (`where.py`, the two tiers). With a mob seen only on the floor behind, the bot goes back in 92 % (n 61), the user in 31 % (n 36; `swamp-path.md`).
**The change, one:** when every mob in view that could be gone to is on another ground which we left less than a few respawn rounds ago, the believed places compete with those in one list, and a place on such a ground is worth less to the choice by a term fitted from the user's own journeys (K1 and K3, graded on K2, K4, REF, N5). Nothing else moves:
a mob on our own ground, on a ground not just left, or one we have hit is chosen as today. No number of one map: the time is in the map's own respawn rounds.
**Known against it:** believed and seen places ALWAYS in one list lost kills on Line 1 (old arena, 4-6 seeds), and likeness 0 in this choice -6.1 % (+-2.4) EXP; a "do not go back" term alone did not name the user's next floor better on other maps (`swamp-again.md`).
**It should bring** (the Swamp): straight back to the ground just left down by 10 points or more, mobs at arrival +0.15 to +0.3 a visit, EXP +1.5 to +2.5 %, touches a kill the same; Line 1 within 1 %. Such a gain is at the edge of what 40 pairs can show (+-2 %).

**Built** (2325be6d; the switch `utility.where_just_left`, off; a run with it off is the base's to the last event; 13 test cases): the list opens when we stand, every seen candidate lies on another ground we stood on under 5 rounds ago, and none of those mobs was hit by us; it stays open on the way to the place it gave.
- *The fitted term* (`replay_where.py left`, K1 + K3, 426 journeys, 37 with it): -0.85 s (se 0.51) at 5 rounds, the edge of the range asked for: not told from 0. Set to 0 it changes the first place in 5 of 61 of the Swamp's openings and none on K1, K2, K4, N5: **this round tests the opening of the list, not the term.**
- *On the user's journeys where it opens, their next floor named first, off -> on:* CF 5 -> 13 of 19, K3 5 -> 14 of 21, K2 4 -> 6 of 16, K1 4 -> 4 of 10, REF 13 -> 13 of 30, K4 14 -> 14 of 16. No other journey changes. It opens in 16-22 % of the Swamp's journeys, 3-4 % on Line 1: little to expect there.
- Its cost: a choice with the list open 0.79 against 0.40 ms (the Swamp), 1.26 against 0.49 (Line 1); the tick's p50 the same.
- Left as today: a mob that comes into view behind us while we climb still turns us round; a leap off a rope may go back to the ground just left.

**First test, 2026-12-29: passed.** 40 pairs, the Swamp, seeds 1-40 (`pairs_r1_swamp.txt`; the first rows computed again by the manager): **EXP 48,894 -> 50,434, +3.1 % (+-1.4)**, higher in 31 of 40; kills +4.4 % (+-1.6); touches a kill +0.2 % (+-5.5); hits a minute +4.8 % (+-5.1); pauses 2.05 -> 2.09 a minute.
The part it aimed at moved first: mobs at arrival 2.26 -> 2.53, kills a visit 2.21 -> 2.45, seconds a kill on raised floors 3.32 -> 3.19 (-0.13 +-0.05, of it -0.09 from fuller floors). More than the 1.5 to 2.5 % foretold. The second test runs: the Swamp on seeds 201-240 and Line 1 on 1-40; a reviewer reads the code.

**Second test, 2026-12-29: every number of the rule met** (the first rows computed again by the manager):

| Round 1 against the base | EXP | Touches a kill | Kills an hour | Pauses |
|---|---|---|---|---|
| the Swamp, new seeds 201-240 | **49,335 -> 50,490, +2.3 % (+-1.5)**, higher in 28 of 40 | -3.1 % (+-5.1) | +3.2 % (+-1.6) | the same |
| Line 1, seeds 1-40 (15 runs the same to the last event) | -0.4 % (+-1.3), 2 % allowed | -3.0 % (+-3.2) | -0.4 % | the same |

Mobs at arrival +0.32, kills a visit +15 %, seconds a kill on raised floors 3.31 -> 3.19 on the new seeds.

**The review (an Opus agent that saw the code and the numbers only): KEEP WITH A REPAIR.** Both seed sets together +2.7 % (+-1.0), not resting on a few seeds; the extra kills come within 10 s of the first other choice.
- **Where the EXP is:** the raised floors give the same kills in 10-13 % fewer visits; the time saved goes to the ground floor (+1,509 +-361 EXP an hour there, the raised floors -162 +-438).
- **More like the user:** a mob only on the floor behind, on / back / other: the user 61 / 31 / 8 %, the bot 5 / 92 / 4 before, 37-40 / 52-54 / 9 now; time on the ground floor 27 % as theirs (23). On K1, K2, K4, N5, REF it goes back as they do.
- **Fault A, to be mended first:** as we land the tracker names the floor below, so the floor we land on counts as "just left" and the bot turns away from living mobs beside it (about 1.4 times a run). Smaller: the grounds held on the way go stale; staying on the marks is not weighed in an opened list; two lines of the header are not true. In work.
- *Against, for the record:* a gain on one map with one character; the term is fitted on that map's own recording (K3), and hardly matters.
- Not this change's: Line 1, seed 18, 86-117 s, the bot paces 170 px left and right for 30 s, 25 turns, no kill, the mover never reaching its place; stands of up to 15 s at a rope's top at x 252, likely the hidden name tag.
**Repaired** (ff2ba8dd; 7 new test cases): the ground last stood on is never "just left"; the grounds held on the way are let go when we stand on the goal's ground, turn to another or give it up; staying is weighed on the marks; the header is true. Fault A on the two hunts that had it: 4 -> 0. Off, the run is still the base's to the last event.
- It changes a little more than the faults: after a jump off a floor on purpose that floor stays ours until we land (the user's next floor named first in 12 of 19 on CF and 13 of 21 on K3, 13 and 14 before, 5 and 5 without the rule).
Tested again as arm `left2` (computed by the manager from the rows; `pairs_r1b_*.txt`):

| Repaired, against the base | EXP | Touches a kill | Kills an hour |
|---|---|---|---|
| **the Swamp, new seeds 241-280: the one that decides** | **+1.2 % (+-1.45), 24 of 40: NOT beyond chance** | +0.6 % (+-4.8) | +1.7 % (+-1.6) |
| the Swamp, seeds 1-40 | +2.7 % (+-1.5) | -0.3 % (+-6.5) | +3.8 % (+-1.7) |
| Line 1, seeds 1-40 | -0.4 % (+-1.3) | -2.4 % (+-3.4) | -0.4 % |

**BY THE RULE IT IS NOT KEPT, 2026-12-29 02:50.** The best version stays the base. That the repair took the gain away is not shown: against the unrepaired version on the same seeds 1-40 -0.5 % (+-1.0). Both of its Swamp sets together: +1.9 % (+-1.0), but 1-40 had chosen the change.
**A larger test, written down before it is run:** seeds 301-460, never used, 160 pairs, the Swamp, `left2` against the base, read ONCE, at its end; it shows about +-0.75 %. It is information until the user says that it may decide (asked 2026-12-29: 160 new seeds in place of 40 for the second test).

**THE LARGER TEST, read once, 2026-12-29 03:42** (seeds 301-460, 160 pairs, the Swamp, `pairs_r1b_160.txt`): **EXP 49,209 -> 50,764, +3.2 % (+-0.74)**, higher in 119 of 160; kills +3.8 % (+-0.8); touches a kill +0.9 % (+-2.5); hits a kill +1.2 % (+-2.5), but **hits a minute +5.0 % (+-2.2), beyond chance** (4.62 -> 4.85: more kills an hour, as many hits a kill); pauses 2.02 -> 2.08 a minute;
mobs at arrival +0.28, seconds a kill on raised floors -0.13 (+-0.02). Every number of the rule would be met; that these seeds may decide is the user's to say.
**Two hunts stopped by themselves** ("two jump keys in a row showed no take-off", stop rule 4): `left2` seed 37 at 438 s and seed 451 at 801 s; none of the base's hunts. The manager had missed seed 37 when the set 1-40 was read. The cause is known (above): an old fault, not this change's.
**With the new claw, for information** (`left2`, profile `Beeperz`, the Swamp, seeds 1-40, `pairs_r1b_newclaw.txt`): EXP 57,115 -> 58,823, +3.0 % (+-1.25), higher in 31 of 40; touches a kill -3.6 % (+-5.5); hits a minute +0.6 % (+-5.2); no hunt stopped. The gain carries over.

### Round 2: our own walk's end is foreseen (written before it is run, 2026-12-29)
**The fault:** a step away, or an approach, ends where the brain itself planned it; still the shot after it waits for a surprise's reaction, standing: 0.17 s where the user rolls over from one key to the other. And a step goes on to its full length when its mob is dead already (5 of 471 visits, 1.3-3.2 s each).
**The change, one:** the end of a step or an approach is foretold, and the shot after it handed over in time, with the change of keys drawn from the user's own (never faster); a step ends when no mob that will live is near any more.
**It should bring** (the Swamp): the stand after a step from 0.17 s to about 0.02, the gaps to the other side -0.03 s a kill, EXP +0.5 to +1.5 %, touches a kill the same. **Known beforehand: 40 pairs show +-2 %, so by the rule it will most likely not be "beyond chance" even if it works.** It also takes away a stop that can be seen.

**Built, not run** (dfd0b6cc, 2aa5c0d4; the switch `utility.foresee_end`, off; off = the same run to the last event): the end of a step is foretold from our own walk, the shot handed over before it, the change of keys drawn from the user's own (CF + K3, n 62); the step ends when no mob that will live is near the stretch walked. One hunt of 300 s:
the stand after a step 0.22 -> 0.02 s (median, 17 steps, 9 of them foretold), the user's change of keys -0.02. The approach's end is left out: another mechanism. About half of the turning steps still end as a surprise, so half of the hoped-for gain.
**Sent back before the batch:** the attack key after the change comes sooner than the user's (0.089 / 0.130 / 0.234 s against 0.075 / 0.146 / 0.472, p10 / p50 / p90), and the order says never faster. **Decided by the manager, 2026-12-29, after that comparison had failed** (so it is written down): the reference is the user's 39 moments ON THE GROUND, not all 62. Their slow answers are hops away with the turn in the air (23 of 62), where the shot has to wait for the landing; the bot's step is walked. On the ground theirs is 0.072 / 0.120 / 0.285 (p90's spread 0.168-0.338),
the bot's as built 0.089 / 0.130 / 0.234: not quicker beyond the spread. The change of keys and the attack key are now drawn as one pair of one recorded moment.

**Finished** (95710bda): one whole moment of the user's is drawn when the step begins (change of keys, attack key, length of the tap; their short stand with it, no walk back). 400 made-up steps, bot / the user's 39 on the ground: the attack key 0.074 / 0.072, 0.121 / 0.120, 0.288 / 0.285 s (p10, p50, p90), the change of keys -0.017 / -0.015 (p50); none lower beyond the spread.
Against all 62 it is still quicker at p75 and p90 (-0.16, -0.18), the hops in the air. From choosing the step to the attack key 0.64 -> 0.42 s (p50); shots ending within 30 px of the mob 49 -> 22 %. *To watch:* the moving jump-shot is 42 % of these shots instead of 8 (the open loop); our own landing had been taken for a hit in some of 13 of 28 steps, mended after the last test hunt.
**95710bda crashes with the switch on** (the manager's check before the batch, seed 1, twice: `combat.py:1424`, a step without the field `stood`); off it is the base's run to the last event over 996 s. Sent back; whole hunts are to be played before it is handed over again.
**Mended** (04c04921): a jump over a mob made a step without that field. Seven whole hunts of 996 s ended by themselves; off is the base's digest. In them (the Swamp, seeds 1-4, 300 turning steps; Line 1, seeds 1-2, 61): 57 and 64 % of the ends foretold; foretold, n 209, the attack key 0.071 / 0.123 / 0.286 s (p10 / p50 / p90; the user's 39 0.072 / 0.120 / 0.285),
the change of keys -0.031 / -0.017 / 0.025 (-0.030 / -0.015 / 0.020): not quicker than theirs. All ends on the Swamp: the stand 0.16 -> 0.01 s (p50). Not foretold: nobody left to step from 84, no end told in time 37, a hit 25, another choice 34. The mix of shots does not move (moving 44.0 -> 40.5 % of the casts): the 42 % was the made-up steps'.
**First test, 2026-12-29 03:55: passed** (arm `end2`, 40 pairs, seeds 1-40, `pairs_r2_swamp.txt`): **EXP 48,894 -> 50,446, +3.2 % (+-1.7)**, higher in 31 of 40; kills +3.2 % (+-1.9); touches a kill -4.1 % (+-6.4); hits a minute -1.2 % (+-5.1); pauses 2.05 -> 2.07.
The part it aimed at: gaps to the other side -8 %, with only a mob behind -19 %, with a hit in them -12 %; seconds a kill on raised floors 3.32 -> 3.23 (-0.09 +-0.06). More than the 0.5 to 1.5 % foretold: to be believed only after new seeds.
**One hunt of the 40 (seed 30) stopped by itself, the same stop as round 1's two:** its rule is off here. Counts: base 0 of 400, `left` 0 of 120, `left2` 2 of 280, `end2` 1 of 40; the cause is known (above): an old fault, not this change's.
**Second test, 2026-12-29 04:20: every number of the rule met** (`pairs_r2_swamp_new.txt`, `pairs_r2_line1.txt`; no hunt stopped):

| Round 2 against the base | EXP | Touches a kill | Hits a minute | Pauses |
|---|---|---|---|---|
| **the Swamp, new seeds 501-540** | **49,255 -> 50,108, +1.7 % (+-1.4)**, higher in 25 of 40 | **-8.6 % (+-5.7)** | -7.2 % (+-5.2) | the same |
| Line 1, seeds 1-40 | +1.4 % (+-1.7) | -3.2 % (+-6.2) | -2.4 % (+-7.1) | the same |
| the Swamp, both sets, 80 pairs | +2.5 % (+-1.1) | -6.4 % (+-4.2) | -4.2 % (+-3.7) | the same |

The parts it aimed at, on the new seeds: gaps with only a mob behind -27 %, with a hit in them -18 %, seconds a kill on raised floors -0.10 (+-0.05).

**The review (another Opus agent, code and numbers only), 2026-12-29: KEEP WITH A REPAIR, and one question for the user.** Off is the old behaviour in every branch (read, and three digests); no key down or up twice; the gain is the claimed cause (from the choice of a step to the attack key 1.18 -> 0.86 s, about 81 steps a hunt). It holds the first 40 pairs for too high: against all 320 base runs +2.1 % (+-0.8).
- **Fault, to be mended before it is kept:** when the drawn step is walked and no shot is on offer, a "soonest end" one frame ahead is told on every look; a shot that then comes on offer is answered 33 ms after the decision (the ordinary reaction: 80 ms at least, about 190 in the median). 15-17 % of the foretold shots on the Swamp, 22 % on Line 1. A surprise must stay a surprise.
- In the same repair: the drawn moments are moved by 3 ms only and may repeat, so that 39 spikes show over many hunts (80 % of the shots have a near twin in their hunt; the user's own 56 %): moved by the library's own amount, never the last one again. Small: `cancel` does not give `free_at` back after a potion; a log field; the header.
- **More quick turns: a turn within 0.6 s of the last 5.5 -> 7.3 a minute on the Swamp (5.6 -> 7.2 on the new seeds), 6.6 -> 7.4 on Line 1; the user 4.5 (CF) and 3.7 (K3).** Too many before the change already. MV-4d allowed a tenth more at most. This one is asked of the user, with the repaired numbers.
- The reference of 39: sound in its reason, weak as proof, since the bot draws from the same 39. All step ends together the bot is still slower than the user (0.21 against 0.12 s, median).
**Repaired** (746fc631 on `clear-r2`; off is the base's run; six whole hunts ended by themselves). One end is foretold a step; a shot must have been on offer from it for one of the user's reactions before its first key, else it is a surprise: from coming on offer to the first key 0.154 s at least (n 144; 0.033 from the decision before).
- *The price:* 41 % of the turning steps foretold on the Swamp instead of 57; the stand over all of them 0.10 s (median; 0.01 before the repair, 0.16 off). **The numbers above do not carry over.**
- The draws moved as the library does and never the last again: near twins 24-58 % of a hunt's shots (73-82 before; the user's own 39 56 %). Against the 39 nothing is quicker beyond the spread; the attack key's median 0.111 s against 0.120. On Line 1 alone p75 and p90 are, on 12 shots: to be looked at in the batch.
- *The quick turns* are the step's own two, away and back (0.60 -> 1.99 a minute of all of them, seeds 1-4): away to back takes 0.44 s instead of 0.73, so they fall inside the 0.6 s. It is the change itself.
- `cancel` gives `free_at` back for a step's end; the same old fault stays for the other shots handed over early (MV-4f's), untested.
The test with the old claw (arm `end3`, seeds 541-580) was stopped at its start, nothing read, when the user chose the new claw. **Tested as arm `r12` (746fc631, rounds 1 and 2) against `left2` (round 1), new claw:** the Swamp on 1-40, then on 601-640, never used, which decide; Line 1 on 1-40.

| Round 2 repaired, on top of round 1, new claw | EXP | Touches a kill | Hits a minute | Pauses a minute |
|---|---|---|---|---|
| the Swamp, seeds 1-40 | 58,823 -> 59,780, +1.6 % (+-1.2) | +0.7 % (+-4.7) | +2.2 % (+-4.8) | 2.00 -> 2.18 |
| **the Swamp, new seeds 601-640** | **58,528 -> 60,021, +2.6 % (+-1.3)**, higher in 27 of 40 | -1.2 % (+-5.0) | +2.1 % (+-4.5) | 2.00 -> 2.13 |
| both, 80 pairs | +2.1 % (+-0.9) | -0.3 % (+-3.3) | +2.1 % (+-3.2) | +7.8 % (+-4.3); 5.2 allowed |
| Line 1, seeds 1-40 | 37,291 -> 38,271, +2.6 % (+-1.7), higher in 27 of 40 | -1.4 % (+-7.9) | +2.4 % (+-8.4) | 3.01 -> 3.09 |

No hunt stopped. Rounds 1 and 2 against the bot without them (seeds 1-40): 57,115 -> 59,780, +4.7 % (+-1.5). The fall in touches seen before the repair (-8.6 %) is not there any more.
- *Its keys on 601-640* (2,574 turning steps, 866 foretold): the attack key 0.070 / 0.114 / 0.273 s (p10 / p50 / p90; the user's 39 0.072 / 0.120 / 0.285), not quicker beyond their spread; all steps together 0.095 / 0.281 / 0.624.
- **Quick turns (one within 0.6 s of the last), 80 pairs, counted by the manager from the keys: 5.71 -> 6.66 a minute (+0.95 +-0.32); the user 4.5 (CF) and 3.7 (K3).** Three turns in 1.5 s 3.56 -> 3.97 (the user 2.6 and 2.8); all turns 24.8 -> 25.3 (17.6). Line 1: 6.53 -> 7.08 (+0.54 +-0.31). **Every number of the rule is met; ASKED of the user 2026-12-29 05:58: keep it with these turns?**
**The reviewer on the repair: KEEP** (120 runs, 17 hunts of their own, six steps look by look). No first key at the one-frame bound any more; from a shot's place being known to the first key 0.154 s at least, never under the reaction drawn. Near twins as many as in the user's own moments (43 and 45 %). Off is the old behaviour (four digests).
- *Left, none of it blocking:* "on offer" in the header means that a place for the shot is known since the step's choice; a ground shot held up by another mob in the punch zone would count as long known (not seen); no draw falls between 0.36 and 0.44 s, a hole in the user's own 39; `cancel`'s old fault stays for MV-4f's turns.
- **Before the exam:** the brain's p50 on a quiet PC (0.60-0.69 ms on the Swamp, up to 0.84 on Line 1 with logging and other work on it; 0.6 is the limit).

### Rounds 1 and 2 together, for information (2026-12-29 04:28; arm `both`, 04c04921, before round 2's repair)
The Swamp, seeds 1-40: EXP 48,894 -> 52,275, **+6.9 % (+-1.7)**, higher in 35 of 40; kills +8.1 % (+-1.9); touches a kill -6.2 % (+-5.9); hits a minute +1.7 % (+-5.5); pauses the same; no hunt stopped. On round 2 alone, round 1 adds +3.6 % (+-1.4); on round 1 alone, round 2 adds +4.1 % (+-1.4): they add up. Too high by about a percent:
these seeds chose both changes, and their base was an unlucky one (48,894 against 49,230 over 320 runs).

### Round 3: one list always (written before it is run, 2026-12-29)
**The change, one:** whenever a mob is in view, every place out of view that is believed to hold something is a candidate too, by the same value and the same habit; a mob we have hit still holds us. It takes the place of round 1's rule (its two numbers go) behind its own switch.
**Known against it:** one list lost kills on Line 1 in the old arena; the bot goes straight back more often, which the user does not. **It should bring** on top of the best version: the Swamp EXP +1 % (0 to 2), touches a kill lower, straight back +4 points; Line 1 the same. 40 pairs show +-1.4 %: most likely not beyond chance.
**The bar beside the rule:** if it earns EXP and goes back more often than round 1, it is a question to the user (it could look less human), and idea 14 is tried in its place.
**Built** (5076d300 on `clear-r3`, `where.py`; `utility.where_one_list`; idea 14 beside it, `utility.where_thin`, with round 1's rule in it; both off, off is the old run over 996 s on both maps; 18 new test functions; 12 whole hunts ended by themselves). One list is open on a rope too; while we land and the tracker names the floor below both rules stay shut; a mob in view is never also believed.
- *The tick:* one list adds 0.012 ms at most; **the brain's p50 is at the limit already without it:** 0.55-0.60 ms on the performance cores, 0.62-0.65 over whole hunts on the Swamp, the same for rounds 1 and 2 alone. To be settled before the exam, on a quiet PC against the code before the loop.
**Tested** on top of rounds 1 and 2 (round 2's word is the user's still), new claw, all arms from 5076d300: `ref3` (rounds 1 + 2), `one`, then `thin` as a comparison of its own. (`ref3` is `r12` in 39 of 40 runs; the one other is the stop's judge.)
**First test, 2026-12-29 07:33: EXP NOT UP, ROUND 3 IS NOT KEPT** (`one` against `ref3`, the Swamp, seeds 1-40, `pairs_r3_swamp.txt`): **EXP 59,802 -> 59,698, -0.2 % (+-1.4)**, higher in 19 of 40; kills +0.6 % (+-1.4); touches a kill -5.5 % (+-4.7), beyond chance; hits a minute -4.4 % (+-4.7); pauses the same. The raised floors go 4.5 % faster (2.39 -> 2.29 s a kill) and it does not show in the EXP.
No second test, by the rule: the switch stays off. 40 pairs do not exclude the 1 % the model gave; they do not show it either. With it the idea after it (21) is closed. Should touches ever matter more than EXP, this one lowers them.
**Idea 14 (`thin`), same seeds: NOT KEPT.** EXP +0.06 % (+-1.2), kills +0.3 % (+-1.2), touches a kill -1.0 % (+-4.0). By the letter EXP is "up"; the manager runs no second test for a twentieth of a percent. **The choice of the floor is worked out:** round 1 took what these rules can give.

### Round 4: a step away as often as the user's, by the mob's distance (written before it is run, 2026-12-29)
**The fault:** the bot steps away more than the user, most from mobs that are not near: with the mob under 100 px 25 % against 18, at 100-150 px 14 against 6 % (live, old hunts; "The gaps between shots"); 64 of 129 steps with a shot on offer were from a mob over 100 px off. One number (`step_habit` 0.285, fitted on other captures) stands for every distance.
**The change, one:** the habit of a step away is fitted from the user's play with the mob's distance in it. No limit set by hand, no change to a step's length or its end.
**It should bring,** on top of round 2: a third fewer steps, quick turns -0.5 a minute, EXP +0.5 % (-0.5 to +1.5). **Against it:** a step protects a little (3 to 10 points fewer hits within 2.6 s): touches a kill may rise; if they do beyond chance it is not kept.

**STOPPED AT THE FIT, 2026-12-29: the user's play does not support a distance term** (an Opus agent, d5afa520 on `clear-r4`, `tools/brain/clear_step_habit.py`; the real Combat replayed over the recordings, 945 choices with a step on offer, 51 steps of the user's): K1 + K3, slope -0.31 (se 0.64) per 100 px, +0.12 of log likelihood where 1.92 is needed. Nothing was built.
**What is wrong is the level:** 0.285 was fitted on 2026-12-26 at a touch price of 1.38 s; the price is 9.6 s now (4.8 x 2) and nobody fitted the habit again. At today's price K1 + K3 give **0.040 [0.023, 0.071]** (291 choices, 21 steps, 20 of them K3's). Graded on the five others, each by itself better: steps the user made 30, expected with 0.285 120, with 0.040 31; by distance 0-30 / 30-60 / 60-100 / 100-150 px the user 10.2 / 5.1 / 5.8 / 1.5 %, 0.040 gives 9.8 / 6.2 / 4.1 / 2.5, 0.285 27 / 22 / 17 / 14.

### Round 4, in its new form: the habit of a step away fitted again (written before it is run, 2026-12-29)
**The change, one number:** `step_habit` 0.285 -> 0.040, the fit above, already graded; behind a switch, nothing else.
**It should bring,** on top of rounds 1 and 2: steps with a shot on offer down to about a quarter; quick turns down by 0.5 to 1.5 a minute; EXP open, -1 to +2 %: fewer walks to and fro, but round 2 earns its share on just these steps, so a part of its gain may go. **Against it:** touches a kill may rise (a step protects a little); beyond chance higher: not kept, by the rule. The nearer to the user's play, the better the reason to ask them if it only just misses.
**Built** (bffdfe19, 768a9ace on `clear-r4`; `utility.step_refit`, off; off is the old run over 996 s). The style entry holds the touch price it was fitted at, and a test fails when the config's price is another. Two pairs a map, no judgement: steps with a shot on offer 80 -> 15 in all, steps without one 168 -> 180.
- **Two thirds of the bot's steps away are made with no shot on offer,** 151 of 168 as the only option there is; the habit does not touch those. So all steps together fall by about a fifth, and the quick turns likely by less than foretold (6.8 -> 6.2 a minute on the four pairs). Whether the user steps away at such moments is not measured.
- *Other numbers fitted at another touch price:* tau and kappa of Combat's choice (at 1.38 s; the price since raised to 4.8 by the user and doubled by MV-4d). The open loop's gate is graded at 4.8 s, the brain plays at 9.6: at 9.6 it is met too (K3 0.083, K4 0.066, N5 0.024; 0.12 allowed).
**Tested** as arm `step4` against `ref3` (rounds 1 + 2), new claw, the Swamp, seeds 1-40.
**First test, 2026-12-29 07:49: passed.** **EXP 59,802 -> 60,834, +1.7 % (+-1.4)**, higher in 26 of 40; kills +1.7 % (+-1.4); touches a kill +1.0 % (+-5.3); hits a minute +3.3 % (+-5.0); pauses 2.19 -> 2.12; no hunt stopped.
**Quick turns 6.65 -> 5.68 a minute (-0.97 +-0.33): as many as round 1 has without round 2 (5.63);** three turns in 1.5 s 3.95 -> 3.34; all turns 25.4 -> 23.7. The user 3.7-4.5, 2.6-2.8, 17.6.
**Second test, 2026-12-29 08:05: EXP NOT BEYOND CHANCE, so by the rule NOT KEPT on its EXP** (`step4` against `ref3`, new claw):

| | EXP | Touches a kill | Quick turns a minute |
|---|---|---|---|
| **the Swamp, new seeds 641-680** | **+1.0 % (+-1.3)**, higher in 24 of 40 | the same | 6.7 -> 5.7 (both sets, -0.9 +-0.2) |
| the Swamp, both sets, 80 pairs | +1.3 % (+-1.0) | +0.6 % (+-3.5) | |
| Line 1, seeds 1-40 | -0.8 % (+-1.7), 2 % allowed | -0.7 % (+-6.1) | 7.1 -> 6.8 |

**The reviewer: keep, for how human it is, with the text put right.** Steps after a swing by the nearest mob's distance (0-30 / 30-60 / 60-100 / 100-150 px): the user 12.2 / 11.1 / 4.9 / 3.3 %, the bot before 15.8 / 10.6 / 9.1 / 5.1, now 12.6 / 8.8 / 5.8 / 3.7. All turns 25.3 -> 23.6 a minute (the user 17.6). One weak sign against: hit within 2.5 s of a swing beside a mob 18.9 -> 20.1 % (+1.1 +-1.0).
- **The text put right:** the touch price is only a quarter of the change. Four older recordings (M1, M2, M3, JJ2) were left out; they give 0.286 at today's price too. The user steps away far less in the newer ones: K1 + K3 0.040, the five graded 0.038, all eleven 0.081. The number is this character's play now, to be fitted again for another. The true one lies between about 0.03 and 0.10 by the definition of a step.
- Found, not this change's: Line 1, seed 3 of `step4`, 848-942 s: 94 s to and fro on one floor with one cast; none of the other 239 Line 1 hunts has a stretch over 31 s. Being looked into with idea 19.
**To the user, as written beforehand** (it just misses and brings the bot nearer to their play). **What round 2 is worth beside it,** 80 pairs, the Swamp, seeds 1-40 and 641-680, `s14` (rounds 1 + 4) -> `step4` (1 + 2 + 4): **EXP 59,761 -> 60,679, +1.5 % (+-1.1)**; touches a kill the same; quick turns 5.34 -> 5.72 a minute (+0.38 +-0.20; without round 4 it was +0.95), all turns the same.
Against the bot before the loop, seeds 1-40: 57,115 -> 60,834, +6.5 % (+-1.9), too high since they chose the changes; touches a kill -1.8 % (+-6.3); hits a minute 3.93 -> 4.17, +6.3 % (+-5.8): more kills an hour, as many hits a kill. **DECIDED by the user, 2026-12-29 ("Yes to both"): ROUNDS 2 AND 4 ARE KEPT,** round 4 as an exception to the rule. The best version from here on: rounds 1, 2 and 4 (`step4`).

### Round 5: a step away leads to a shot (written before it is run, 2026-12-29)
**The change, one, in two parts named together before any run:** the place a step promises is judged with the mobs walked on to our arrival, as a shot's landing is already; and no step from a mob whose shot was just declined.
**It is a repair, not a hope for EXP:** at most about 1 % together, half of it likely, under what 40 pairs show. **Judged for harm and for looks,** by numbers fixed now: EXP on the Swamp and on Line 1 not more than 2 % lower (the mean), touches a kill not higher beyond chance, turns a minute not higher; and the thing itself: steps whose promised place has no shot down by a quarter at least. Met: it goes to the user as a repair, as rounds 2 and 4 do; EXP beyond chance: kept by the rule.

**Built in the form above (605e6f1f on `clear-r4`), not run:** its builder found that it had named the wrong main cause. Of 66 steps without a shot at the promised place (four hunts) 31 had their shot DECLINED by the rule for a mob behind us (`_behind`, fitted on mobs the user walks past), 17 because the mob came after us, 10 for a floor too short, 8 others. The share is 32 % on the Swamp and 40 % on Line 1, not 56 and 68.

### Round 5, with a third part (rewritten before any batch, 2026-12-29 08:50)
**Added, under the same switch:** while a step away is under way the rule for a mob behind us declines no shot: the step was chosen in order to shoot back. No new number.
**The bar, fixed now:** the share of the reached places without a shot down by a quarter at least, on both maps; EXP on the Swamp and on Line 1 not more than 2 % lower (the mean); touches a kill not higher beyond chance; turns a minute not higher beyond chance (on four hunts of the first form they were up on the Swamp: the likeliest to fail). Met: to the user as a repair. EXP beyond chance on new seeds: kept by the rule.
**It should bring:** about 0.25 s a step to the next star, four steps a minute: EXP +0.5 to +1.5 % on the Swamp. **Tested** on top of rounds 1, 2 and 4: one reference and one arm from the same commit, new claw, the Swamp on 1-40, new seeds 681-720, Line 1 on 1-40.
**Built** (b4a37b53 on `clear-r4`; `utility.step_true`, off; off is the old run over 996 s on both maps): the third part holds for the mob stepped from alone. Two hunts a map, no judgement: reached places without a shot 34 -> 19 % (the Swamp), 55 -> 2 % (Line 1); from a step to the next star 1.20 -> 0.91 and 1.40 -> 0.74 s; nothing answered sooner than one of the user's reactions (0.162 s at least).
- *Does it turn back more than the user?* The share of walks away that end in a shot back: the user 55 % (the Swamp) and 78 (Line 1), the bot 74 -> 66 and 81 -> 78. As often a minute as before on the Swamp (1.6; the user 0.9). To watch: quick turns.
**Tested** as arm `step5` against `step4`, new claw.

| Round 5 on rounds 1, 2 and 4 | EXP | Touches a kill | Turns a minute | Quick turns a minute |
|---|---|---|---|---|
| the Swamp, seeds 1-40 | -0.04 % (+-1.6) | +0.6 % (+-5.3) | 23.69 -> 24.19 (+0.50 +-0.48) | 5.68 -> 6.01 (+0.34 +-0.23) |
| the Swamp, new seeds 681-720 | +0.7 % (+-1.4), higher in 26 of 40 | -0.8 % (+-4.8) | 23.84 -> 24.04 (+0.20 +-0.80) | 5.77 -> 5.95 (+0.18 +-0.38) |
| the Swamp, 80 pairs | +0.3 % (+-1.0) | -0.1 % (+-3.5) | +0.35 (+-0.46) | +0.26 (+-0.22) |
| Line 1, seeds 1-40 | +1.1 % (+-1.8) | +1.2 % (+-5.1) | the same | 6.84 -> 7.04 (+0.20 +-0.40) |

**ROUND 5 IS NOT KEPT, 2026-12-29 09:35:** no EXP beyond chance. As a repair its bar is met over the 80 pairs and just missed on the first 40 (turns); the quick turns, which were not in the bar, go up a little, a quarter of what round 4 took away. The manager's word, told to the user: it stays off. The shorter way to the next star does not show in the EXP.

### The brain's time (2026-12-29; `...\clear\tick_ms.py`: whole hunts of 300 s, four seeds a map, in turns, the performance cores, one other light process on the PC)
p50 of the brain's step, ms, before the loop / round 1 / rounds 1, 2 and 4: the Swamp 0.557 / 0.578 / **0.587**, Line 1 0.506 / 0.507 / **0.536**; the limit 0.6. To be read once more on the exam's code.

## The exam (written before any of it is run, 2026-12-29 09:45)
**Two bots:** `before` = 6ac466c0, every switch of the loop off; `final` = the exam's commit with everything kept on: rounds 1, 2 and 4 (`where_just_left`, `foresee_end`, `step_refit`) and the repairs (`rope_top_kept`, `buff_taken`, `approach_low`, the pacing's once they are harmless); the stop's judge put right is in `final` alone. **Seeds 2001 and up, played by nothing before.** Each set read once, at its end.

| Set | Pairs | What it must show |
|---|---|---|
| the Swamp, new claw | 80 | EXP higher beyond chance |
| Line 1, new claw | 40 | EXP not more than 2 % lower (the mean) |
| Henesys Hunting Ground II, Neuralz | 40 | EXP not more than 2 % lower (the mean) |
| the Swamp, Steel Titans | 40 | EXP not more than 2 % lower (the mean) |

**On every set:** touches a kill not higher beyond chance; pauses 5.2 a minute at most; no hunt stopped by a fault of the bot. Reported beside it: hits a minute, turns, quick turns.
**Beside the runs:** the open loop of the shots 0.12 or less on K3, K4 and N5; the whole suite on a quiet PC; the brain's p50 at or under 0.6 ms. **Missed on one set:** the rounds are taken out one by one there, and the user told; nothing is tuned.
**The exam's commit: d1baf7f2 on `clear-r4`,** the switches by `--tune` (all nine: the six above and `climb_told`, `refused_reseat` 12, `floor_end_held`). The first half (`before`, 200 hunts: none died, none stopped) was played before it was ready, unread. The second ran from 11:04 to 11:35.
- *The open loop of the shots:* K3 0.079, K4 0.057, N5 0.027 (0.12 allowed): MET.
- *Tests:* the wider run (1,881; utility, mover, body, links, sim, motor, lateness, card hunt) fails in 5: 3 need pictures not in that worktree, the `stuck` test with its repair off by default, and the brain's cost line, which passes alone. The whole suite: still to be run.

**THE EXAM IS READ, 2026-12-29 11:35: ALL FOUR SETS MET** (each read once, computed by the manager; nobody died, no hunt stopped):

| Set, seeds from 2001 | EXP an hour, before -> final | Difference | Higher in | Touches a kill | Hits a minute | Pauses a minute |
|---|---|---|---|---|---|---|
| **the Swamp, new claw, 80** | 56,898 -> 59,712 | **+5.0 % (+-1.1)** | 69 of 80 | -1.7 % (+-3.8) | +3.5 % (+-3.8) | 2.00 -> 2.10 |
| the Swamp, Steel Titans, 40 | 49,327 -> 52,445 | +6.3 % (+-1.4) | 39 of 40 | -0.4 % (+-6.3) | +6.6 % (+-6.0) | 2.00 -> 2.16 |
| Line 1, new claw, 40 | 38,088 -> 38,620 | +1.4 % (+-1.6) | 24 of 40 | +2.7 % (+-7.2) | +2.0 % (+-8.3) | 3.00 -> 3.08 |
| Henesys Hunting Ground II, Neuralz, 40 | 10,578 -> 11,414 | +7.9 % (+-1.8) | 37 of 40 | -5.3 % (+-4.4) | +4.9 % (+-5.3) | 2.27 -> 2.39 |

Quick turns a minute: the Swamp 5.47 -> 5.85 (+0.38 +-0.21), Line 1 6.59 -> 6.98; all turns the same. Henesys was in no round: the gain is not the Swamp's alone. Against the user's one simulated hunt with Steel Titans (58,474) the bot goes from 84 to 90 %.
**Open:** the whole suite on a quiet PC; the brain's p50 on the exam's code; then the live hunt, which the user watches.

## The first live hunt of the finished bot (2026-12-29 11:53, the user watching: "bot looks really really good", "a small facing issue at the end of the run")
`clear-r4\runs\card_hunt\20261229_115340_card_hunt_2` (46f07d80 = the exam's bot, its digest on seed 2001 the same; Beeperz, new claw, the Swamp, no rests, likeness 1), 8.9 minutes without a gap; the last 68 s recorded: bank `2026-12-29_1201_bot_1m08s_s00`.
- **EXP 60,100 an hour [54,500, 66,300]** (minutes drawn again; one short hunt). The simulator foretold 59,700; the bot before the loop made 55,800 live [52,200, 59,600] in its 16.6 minutes of 28 December.
- **Against the user's own live play, old claw:** 58,547 (K3) and 52,678 (CF, careful), 55,124 together. They have no play with the new claw; the claw gives the simulated bot +16.8 %, which would put them at about 64,000: the bot at some 93 %. A reckoning, no measurement.
- Kills 20.9 a minute, casts a kill 1.76; already walking at the last kill 63 % (20 asked), still there 1 s after it 13 % (25 allowed), pauses 2.1 a minute (5.2); moves ending where foretold 73 of 73, ropes caught 28 of 28, no failed move, `stuck` 0, no stop.
- Turns 25.5 a minute, quick ones 6.3 (simulated 24.0 and 5.9; the user 17.6 and 3.7-4.5). On raised floors the gap to the next shot on the same side 0.11 s a shot (the user 0.14), to the other side 0.09 (0.05).
- **The facing at its end, found on the recording** (the run-analyst, 2026-12-29; `...\clear\live1\facing.png`, seen by the manager): 525.1-527.8 s, three shots thrown right with three Ligators on the left, a blow of 189. A backward shot (`BackShot`) let the "away" key go 4 ms before the attack; the game reads the arrows every 30 ms (`docs/game_rules.md` A5), so we never turned, and the belief said "left" for two more shots in place.
  **An old fault, not the loop's:** 4 such moments in this hunt (6 casts of 331), 7 in the 16.6 minutes of 28 December (7 of 565), 1 in 7.7 minutes (1 of 243); new is only that it went on over three casts. Backward shots 3 of 12 the wrong way. The Motor's guard (`turn_step_s`, 30 ms) holds for "answers" alone, `BackShot` left out (`motor.py`, about 717); `neuro/facing.py` counts any time alone as a turn; when the brain asks for an early attack (7-135 ms after the jump) the draws that fit are mostly the short ones: about 39 % the wrong way.
  *The repair, being built behind a switch on its own branch `clear-face`:* no shot that turns is thrown before the new side was alone for one step of the game, and a shorter turn is believed "not sure", so that the next shot presses its arrow. The simulated game turns at once, as the belief does: whether it shows the fault at all is looked at first.

## The whole suite (2026-12-29, d1e252ba on `clear-r4`: the live bot, three test files changed)
3,204 pass; 3 fail for want of `assets/look` (not in that worktree: to be run in `movement-build`); 3 files skipped for the same; one strict expected failure (a jump key just before a landing: 7 in 4,465 jumps with the loop's switches, 7 in 4,230 without: PLAN-damage D-3's old fault). `never_stuck` passes for all three characters. `bot speed` 15.0 ms a tick (baseline 18.4), not moved; the brain's cost line passes alone on the quiet PC.
- Tests changed for the new defaults, no limit loosened: named in the commit. `test_on_one_floor_it_never_waits_beside_a_mob_with_no_shot` plays with `step_refit` off: that world hides the picture, only there is "wait" on offer beside a step.
- Stretches of 0.5 s and more beside a mob with no shot, 16 hunts of 600 s: 24 with the switches, 22 without, the longest 3.0 and 2.5 s; in the hunt read look by look it walks to its next place with a mob on top of it.
**MERGED into `movement-build` on the user's word ("yes merge"), 2026-12-29, d29d8828.** The picture tests there: one failure, harmless, `test_sim_film.py::test_a_film_loads_nothing_that_can_press_a_key` (`combat.py:329` takes a number from `motor/library.py`, which presses nothing): being mended on `clear-face`. This log is kept in `movement-build` from here on.

## The wrong-way shots: the repair (built 2026-12-29, ef040da4 and b73e15f1 on `clear-face`; `motor.turn_alone`, `motor.turn_unsure`, both off; off is the exam's run to the last event)
The simulated game has the 30 ms step (`sim/world.py:351`) and shows the fault: 5 to 17 wrong casts a hunt, 59 in six hunts of 996 s; with both on **0 of 3,454**. (The simulated Motor had never been given the run's config: every `--tune motor.*` was ignored; mended.) Of the live hunts' wrong casts, 14 with two that the analyst had not listed, all would have been prevented.
- **Part 1:** no shot that turns is thrown before its arrow was alone 30 ms + 8 (the board's grid); a gesture that cannot give it is drawn again, the brain offers no attack key before its own tap has turned us. None refused in six hunts. The drawn times are slower than before at the quick end of every kind. **Part 2:** a shorter turn is "not sure": the next shot presses its arrow.
- Found: an arrow's press replaced by another stayed "down" in the Motor's belief for good; mended when either switch is on.
**The bar, written before its batch** (a repair; arm `face` against `all`, the same bot, new claw, seeds 1-40 of the Swamp and of Line 1): wrong-way casts at most a tenth; EXP not more than 2 % lower on either map (the mean); touches a kill not higher beyond chance; quick turns reported. A reviewer reads code and runs. Then a live hunt before it becomes the default.

**THE BAR IS MET, 2026-12-29 13:55** (`face` against `all`, new claw, seeds 1-40; the wrong-way casts counted by the manager: the side the bot asked for against the side the game threw):

| | Wrong-way casts | EXP | Touches a kill | Quick turns a minute | Pauses a minute |
|---|---|---|---|---|---|
| the Swamp | 361 of 23,281 (1.55 %), in 40 of 40 hunts -> **0 of 22,788** | -0.4 % (+-1.7) | -4.2 % (+-5.2) | 5.62 -> 5.69 | 2.11 -> 2.08 |
| Line 1 | 200 of 19,715 (1.01 %), in 39 of 40 -> **0 of 20,060** | **+2.9 % (+-1.5)**, higher in 31 of 40 | -2.8 % (+-5.9) | 6.79 -> 6.80 | 3.01 -> 3.16 |

No hunt stopped. The EXP on Line 1 is one of two maps on the usual seeds, not a proven gain. A live hunt is to come.
**The review (an Opus agent, code and numbers only): KEEP WITH A REPAIR.** The same count by its own reader (562 -> 0); no drawn time quicker, no pile of attacks at 38 ms (1.9 % of the turning casts at 38-46 ms, the user 3.1); on a model of the board's 8 ms poll 0 of 12,616 turning casts come under 30 ms; planned against written keys of the live hunt: 0.0 ms at the median, 1.6 at most.
- **Three faults in `motor.py`, being mended before it goes live:** a backward shot refused every time while the arrow toward the mob is held; **a refused moving shot can leave an arrow down for good** (never met in 80 hunts, 37 of 200 in the Motor alone); a shot refused instead of waiting when the old arrow's key-up is planned after the attack (one refusal in 44,269 shots, and the bot walked off a floor's end after it).
- Not covered: a knock-back that drops an arrow, the side kept on a rope, a held key's second cast after the arrow changed.

**The faults of the repair mended, ready for a live look, 2026-12-29 15:10** (e9564b8f on `clear-face`, `movement-build` merged in, both switches on by default): the review's three and a fourth of the same kind (a leftover tap up again before the throw), each with a test seen failing; after any refusal the plan is what it was. The review's fuzz, 250 runs: no key left down; its 4 shots that could fly wrong are a held key's second cast, the case not covered. The film's import test is mended (`MIN_SD` in `gestures.py`).
- *The manager's check,* 16 hunts of 996 s (arm `face2`, seeds 1-8 a map): 0 wrong-way casts of 8,607, no hunt stopped, 13 of 16 the same as before the mends.
- The 40 pairs a map were played before the mends; the exam's sets of "The final test" (PLAN-movement.md) repeat them on the final code. The whole suite: not run on this commit yet.

## The user's half of the final test: PASS (2026-12-29 afternoon: "amazing results", "full pass my test", "new hunts for mv5, everything looks good PASS")
Four live hunts on the Swamp with the repaired bot (e9564b8f; Beeperz, new claw, no rests, nothing recorded), `clear-face\runs\card_hunt\`:

| Hunt | Minutes | EXP an hour | Wrong-way casts, by the keys |
|---|---|---|---|
| 20261229_151541_card_hunt_1 | 7.5 | 62,400 [59,400, 67,400] | 0 of 283 |
| 20261229_152649_card_hunt_3 | 4.8 | 60,800 | 0 of 184 |
| **20261229_153234_card_hunt_4** | **29.7** | **60,100 [57,700, 63,000]** | 1 of 1,070 (1,519.4 s) |
| 20261229_160332_card_hunt_5 | 8.3 | 58,600 [51,500, 68,300] | 0 of 283 |
| all | 50.4 | 60,200 | **1 of 1,820** (14 of 1,139 before the repair) |

The simulator's forecast 59,700; the bot before the loop 55,800 live. The long one: already walking at the last kill 68 % of 273, still there 1 s after it 5.5 %, pauses 2.3 a minute, moves ending where foretold 98.7 % of 309, ropes caught 113 of 114, `stuck` 0; turns 23.4 a minute, quick ones 5.5. Three ended by F8, the last by the guard (the game window not seen in the card's picture).
**`clear-face` is merged into `movement-build` on that word (bd9ee3a6), the same bot.** The manager's half ("The final test", PLAN-movement.md) runs on it: arms `before` and `last`, seeds from 2201.

## The manager's half of the final test (bd9ee3a6, 2026-12-29 evening; each set read at its end, but for the old claw's, looked at once with 37 of 40 pairs in: the same answer)
| Set, seeds from 2201 | EXP an hour, the bot before the loop -> now | Higher in | Touches a kill | Pauses a minute | |
|---|---|---|---|---|---|
| the Swamp, new claw, 80 | 56,787 -> 60,660, **+6.8 % (+-1.1)** | 72 of 80 | -3.8 % (+-3.9) | 2.03 -> 2.17 | MET |
| the Swamp, Steel Titans, 40 | 49,002 -> 51,909, +5.9 % (+-1.2) | 39 of 40 | -8.2 % (+-5.6) | 2.00 -> 2.15 | MET |
| Line 1, 40 | 37,534 -> 38,134, +1.6 % (+-1.8) | 22 of 40 | -3.5 % (+-5.6) | 3.07 -> 3.05 | MET |
| Henesys Hunting Ground II, Neuralz, 40 | 10,306 -> 11,512, +11.7 % (+-5.8) | 37 of 40 | -7.8 % (+-5.3) | 2.30 -> 2.24 | MET |

- **Against the user's own simulated hunt with Steel Titans** (58,474): 51,909 = 0.89, 0.8 asked: MET.
- **The 106 hunts:** 40 of 40 and 66 of 66 (`sim\last_gate.jsonl`): MET.
- **f (MV-4d) on against off,** seeds 1001-1040: the Swamp touches a kill -9.9 % (+-4.7), EXP +0.4 % (+-1.3); Henesys -13.1 % (+-3.9), EXP +0.7 % (+-1.7); Line 1 -9.1 % (+-6.5), EXP +1.7 % (+-1.5); Ant Tunnel IV -4.8 % (+-3.5), EXP -1.8 % (+-2.2; 2 allowed): MET, f stays on.
- **The open loop of the shots:** K3 0.079, K4 0.057, N5 0.027 (0.12 allowed): MET. Pauses above.
- **The whole suite,** 155 files, green: four tests failed in the crowd (the brain's cost line, two of `test_window.py`, one film's pixels) and pass alone, `test_window.py`'s in turns with the older code 3 times of 3 each. `bot speed` 14.9 ms a tick, not moved.
- **The brain's p50 on the quiet PC,** whole hunts in turns, before the loop / now: the Swamp 0.582 / **0.593** ms (runs 0.582-0.621), Line 1 0.516 / 0.548: MET, with nothing to spare.

**THE MANAGER'S HALF IS MET IN EVERY ROW, 2026-12-29 20:20.** Open: the code review of pull request 5; then the plan closes and it is merged (the user: "if all pass, close and merge").

**The review of pull request 5 (`docs/plans/movement/review-5.md`): ten faults of the live bot repaired, merged as f639623b, 2026-12-29 21:50.** They act after a pause, a late look, a refused shot or a hidden name tag; two changes of play stay off (`walk_on_joined`, `where_forget_old`: `docs/refinement.md`). By the user's word (passed on by that session: "just quick tests and then merge") the whole suite was not run again: 579 quick tests passed; eight whole hunts, four a map, are the exam's to the last event.
