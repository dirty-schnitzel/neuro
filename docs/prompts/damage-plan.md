# The damage plan session (PLAN-damage.md): prompt

Run as: a planner (Fable, high). It writes `PLAN-damage.md` - PROPOSED until the user's OK, nothing built in `neuro/` -
in the `utility-build` worktree (`C:\Users\Yoav\dev\neuro\.claude\worktrees\utility-build`, committed on that branch,
where PLAN-utility.md lives). **Needs PLAN-utility steps 2b-1 and 2b-1b closed** (the user, 2026-12-13: 2b-1b - the
forecast of our place and the turn mark - runs first; ITS live 10 minutes with video are this plan's baseline, with
2b-1's run `utility_step2b1` beside it): if it is not, say so and ask. Its executor steps come BEFORE step 2b-2 (the by-eye loop) and step 3.
Delete this file once the plan is written (it stays in git).

## The goal, in the user's words
- 2026-12-12: "it appears to me that it's a part of a broader problem - the bot is not penalizing taken damage in
  combat: When I play, I try to avoid taking damage from mobs, except when I have no choice (e.g. moving to a location
  with a mob that can't be attacked, getting swarmed, making mistakes and getting hit, getting spawned on etc...)".
- The target: "take as few hits as I do on reference recordings (other specific recordings like back shots are less
  relevant)". The game: "Currently all mobs have only melee damage so yes, touching their body does damage to you for
  example jumping above a mob will prevent damage". HP: "lets ignore that for now and go for constant rate for
  simplicity, we assume having potions anyways".
- 2026-12-12: "I love the approach of fitting the habit" - a behaviour fitted from the recordings, not a hand-set score.
- 2026-12-13, asked whether "a short step away, then shoot back at the same mob" is what they do: "yes it matches".

## Already measured - read it, do not measure it again
PLAN-utility.md, "Steps 2a-2c": "The order from 2026-12-13" (hits, exposure, the step away, the threat key) and "2b-1,
measured" (what a close shot does). Scripts `tools/brain/threat_*.py`, `retreat_*.py`, `close_*.py` (docstrings);
tables, logs and sheets in `F:\dev\maple-corpus\work\utility-plan\threat\`, `threat\retreat\`, `step2b1\`. In short:
- The user is hit about once in 13-28 kills on both characters (0.036-0.077 a kill); the bot once in 2-8 (4 and 6
  hits in two runs, six incidents: `retreat\r5_timelines.txt`).
- Casts with a surviving mob within 30 px: the user 1.6 %, the bot 17.8 % and 41.1 % (before 2b-1's fixes).
- The user's step away: about 2 a minute on JenkinsJob2; it starts 0.59 s after a cast at that mob, lasts 0.43 s and
  about 25 px, the gap 92 -> 132 px, the next cast 0.09 s after the key is let go; taken at a quarter to a third of the
  casts with a surviving mob 30-150 px away; never hit in or just after one (0 of 46). The bot: 2 of 119.
- A jump-shot hits always beyond 60 px, about half the time within 30 px (a low mob: never), almost never from inside
  the mob's body - the table by gap and mob.

## Ruled out by the measurements (say so in the plan; do not propose them again)
- A threat key in the habit table (the gap, the time to contact, the side, both sides): no gain on the graded stretches.
- The touch price as the lever: `touch_s` / `tau_s` = 0.11 a touch - any value term under several seconds of farming is
  invisible beside the habit. Its place is likeness 0 (PLAN-utility step 6 refits it).
- Predicting where a mob will be, a time to contact: mobs barely chase here (closing speed p50 0).
- A hard rule "never land near a mob": on Beeperz the user does it freely. HP-based terms: the user's answer above.

## The direction (the user agreed to it; the design is the session's)
Spacing with a mob that will survive the cast, as ACTIONS the brain can take: (a) not closing the gap - the forward
moving jump toward such a mob (the item "holding the ground": the user's "Score for standing jump shot should be higher
than moving jump shot (forward) when mobs are close by"; in 5 of the bot's 6 incidents it hopped toward the mob);
(b) widening it - the step away, then the shot back (the backward jump-shot of step 2a is the same move in a jump);
(c) what the brain does about a jump-shot within 60 px, given the measured table.

## Left to the session
- The option's definition, when it is offered, its habit and what it is fitted and graded on (46 step-aways on
  JenkinsJob2, 104 on Beeperz, 12 on the emphasized capture - thin: say whether footage is needed and ask for it by
  label and actions); the Motor's side of it (a walk of a drawn length exists; anything new is PLAN-motor's rules).
- Not measured yet: where the user's close moving jumps take off and land against the mob, beside the bot's (13 of its
  34 landed past the mob); the bot's numbers on the brain after 2b-1 (its live run).
- The gates: the casts with a surviving mob within 30 / 60 px beside the user's; hits a kill reported beside
  0.036-0.077; step 2's and 2a's tests, open loop and arena not worse; the live run's rows. What likeness 0 does.
- The session prompts for its executor steps, and the lines PLAN-utility.md needs (B5, B6, the step table).
- **Added 2026-12-14, from step 2b-0 (PLAN-utility "2b-0, measured", "2b-0, the build, again" and the user's
  answers):** a throw is judged by meowdb's band from our feet at the attack key, not by a rectangle (the fact
  `us.throw_band`); a jump-shot at a close low mob flies over it and is no longer offered. **A design item handed to
  this session (the user's 1 (a)): "the attack key timed in the jump"** - the user picks the chord's offset by the
  target (early, 0.007-0.06 s after the jump key and 6-24 px up, at a low mob 50-120 px ahead on our floor), the
  brain takes one median offset; it touches the Motor's gestures and PLAN-motor M2's likeness rows. The close-mob
  half is this plan's to design or to refuse with numbers (the mob-above half is step 3's); the data:
  `F:\dev\maple-corpus\work\utility-plan\step2b0\build\lost.txt`. Also: 2b-0's fit moved the style's `touch_s`
  0.64 -> 1.28 and `tau_s` 11.56 -> 7.82.
- **Added 2026-12-14, from step 2b-1b (PLAN-utility "2b-1b" and the user's answers):** (1) the open loop's row 3
  fell 354 -> 324 -> 309 over 2b-0 and 2b-1b; 11 of the last 25 lost casts are the user's "walk on past the mob,
  then turn and hit it" (`step2b1b\open_loop\kind_diff.txt`, `lost_moving.txt`) - the step away's shape: say whether
  the design wins them back, and read it on the open loop. (2) `touch_s` doubled at each refit (0.64 -> 1.28 ->
  2.56): check FIRST whether the data pins it or the fit rides the edge of its search. (3) Under the band's arena
  JenkinsJob2 stands with a mob's body on ours and no shot offered for 215-461 s of 600 (`step2b1b\arena\
  stuck_jj2.txt`); the arena has no punch and no knockback - say what the live baseline shows of it. (4) The new
  turn mark lets a mob that walks through us be turned for again after each cast: the live baseline counts it.
- **Added 2026-12-14, from 2b-1b's continuation (PLAN-utility "2b-1b, the continuation" and the user's answers):**
  (5) every arena test on JenkinsJob2's run carries a non-strict expected-failure mark OWNED BY THIS PLAN (a mob
  standing on us swallows a run: 541 s, 46 casts) - taking those marks off is one of this plan's gates. (6) The
  arena has no punch and no knockback: say what it must model of being hit before its JenkinsJob2 rows and "hits a
  kill" mean anything (the simulator's rule changes on the user's word). (7) A fact to measure, on the bank's
  captures: how far we slide after a walk key-up (the sim slides 12-14 px, the brain forecasts none: turning shots'
  forecast is 15-19 px long with the away key down; a step away is a walk and a stop). (8) The open loop is now 419
  / 443 / 310 (2b-1: 444 / 474 / 354), the loss traced to two moves of the user's the bot lacks - the timed attack
  key and "walk past the mob, then turn".
- **Added 2026-12-14, from 2b-1b's live runs (PLAN-utility "2b-1b, the commit and the live run" and the user's
  answers):** **the baseline is the SECOND run, `runs\v2\utility_step2b1b_2`** (JenkinsJob2 on Perion Street
  Corner's bottom platform; the user: the middle platform's mobs did not respawn) with `utility_step2b1` and
  `utility_step2b1b` beside it - made, and 2b-1b CLOSED by the user 2026-12-14 with step 2's rows 2 and 3 MISSED
  as measured (PLAN-utility "2b-1b, the second live run": the baseline table, 7 hits = 0.18 a kill, 12.7 % of the
  casts with a surviving mob within 30 px; on flat ground 76 of 83 casts hit - the user: "On stumps on a flat
  surface the behavior is beautiful" - on slopes 28 of 39). **ALL SLOPE WORK IS THIS PLAN'S, in one piece (the
  user, 2026-12-14: "all slope work at once, in damage plan"):** (a) the dead zone on a slope - the user's Dark
  Stump at 554.94 s (hopped over, landed 25-38 px from it, only "wait" offered) and Dark Stump 28 at 134.8-157.5 s
  (8 casts over 22.2 s, 3 hits on us; decision ticks 16359, 16383-16429, 3787-4074); (b) the star's shape on
  slopes, moved here from 2b-2's list ("the box against the game": a mob above on a slope or at the lip, a mob far
  below, the band's lower edge - 3 hits 2-17 px under it in this run): measured on the `star-shape` footage
  (PLAN-utility "2b-0, measured", line 9; ask the user for it first), the facts' shape changed only on the user's
  word with M1b's rows run again. Beside this session a short fix runs (`x_cast` at a landing; PLAN-utility, "step
  2b-1b: the forecast at the landing"): read its numbers if they are in. The first run
  (`utility_step2b1b`: 72 casts, no mob for 307 s running) is no baseline but holds two inputs handed to this
  session (the user: "approve all"): (9) **the dead zone** - a mob's centre within 87 px and only "wait" offered: 16
  episodes, 29.4 s, seven of 2.1-3.5 s, all Red Snails (the punch zone forbids a ground shot inside 87 px, the band
  starts at 65 px, and between them a jump-shot's rise lifts the star over a 34 px snail); live the mob on us is
  short (15 episodes, the longest 1.86 s - a live mob walks on through us; the arena: 541 s). (10) **The stars over
  a small mob** - 19 of 64 casts whose target was inside the band at the key had no reaction; jump-shots in place at
  a Red Snail 104-156 px away, inside the band by 1-15 px with our feet 22-43 px up (the design item "the attack key
  timed in the jump" seen live). The cases and sheets: that run's `analyst\` (`episodes.txt`, `targets.txt`,
  `L1_400s_sheet.png`, `D_snail_on_us_sheet.png`, `L2_over_snail_470.png`). NOT this plan's: a cast decided at a mob
  our star in flight kills (2b-2's list).
- **Added 2026-12-16: KNOCKBACK (the user: "maybe we should add knockback mechanics into consideration in the damage
  plan?"; to the manager's proposal of what follows: "yes").** Measure it FIRST, on the bank's captures and the
  bot's three runs (our footage > meowdb > v83; a subagent, no expected answer): how far and which way a hit throws
  us, how long until we can act again, how long touching a mob does no damage, what happens to the held keys, and
  whether a slope or the air changes it. **The user on the no-damage window: "yes there is and yes it is used rarely
  to go through a mob without taking a second tick"** - so look for it in the recordings, and expect few cases. Then
  say what uses it: (a) the cost of a hit as time lost (`touch_s` doubled at each refit: does this pin it?); (b) our
  place after a hit, in the forecast, and a throw off a ledge (2b-1's run); (c) walking through a mob inside the
  window - an option, or refused with numbers; (d) what the arena must model (point 6 above; a mob on us lasts 541 s
  there, under 4 s live). A Delinquent Rudolph's hits (140-170 px; the tracker does not see it) are counted apart.

## How
CLAUDE.md, "Working with the user": measure and prototype first; every measurement of 3 calls or more goes to a
subagent with no expected answer; game questions are asked of the user directly; a question about cases that can be
seen gets a picture sheet. Stop rules of PLAN-utility.md apply (4: a tracker fault is reported, not fixed).
