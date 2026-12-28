# PLAN-movement: Step MV-4d

Moved word for word from `PLAN-movement.md` (lines 407-497 of it) on 2026-12-28. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 5ca7a03d56f2c78a8274f395adcae9f98f2c937d1a62986350ecce076cffbd12

<!-- moved text below, word for word -->
## Step MV-4d: fewer hits, EXP kept, in the new simulator (OK'd by the user 2026-12-27; ready to start since 2026-12-28)
Why: `docs/plans/movement/swamp-live-hits.md`; what the simulator can tell: `docs/plans/simulator/step-7-swamp-hits.md` on `sim-build`. The changes and the loop's rule are in its prompt ("Session prompts").

The gate, set by the manager (the target is the one proposed to the user on 2026-12-27). **"The base" in it is the code WITH MV-4c's change;** that change is the user's decision and not on trial here, its price in the simulator is reported.

| What | Gate |
|---|---|
| the loop, 40 pairs a map | target: touches a kill on the Swamp 30 % under the base's, EXP on the Swamp and on Line 1 no more than 2 % lower (the mean). **Short of 30 % but 15 % or more, beyond chance: it goes on to the live run all the same. Under 15 %: no live run, the switches off, MV-5 with MV-4c's bot** |
| the exam, once: new seeds, Henesys Hunting Ground II, Ant Tunnel IV | on the new seeds of the Swamp at least half of the gain, beyond chance; on each of the four EXP no more than 2 % lower and touches a kill not higher beyond chance |
| it still plays like the user | the open loop of the shots 0.12 or less on K3, K4 and N5; pauses 5.2 a minute at most; turns within 0.6 s no more than a tenth over the base's; reported: the kinds of shot and the time hopping or walking away without a shot beside CF's and K3's |
| all | the suite; the brain's p50 at or under 0.6 ms on a quiet PC, or no more than 0.02 ms over the base where that is over; the 106 hunts 40 of 40 and at most 3 misses of 66 |
| live, after the offline rows, the user watching | Beeperz, The Murky Swamp II, roam, `--no-rest`: 3 minutes read for faults, then 20 minutes. Gated: MV-4c's live rows (its report, "THE LIVE RUN"). **Reported: hits a kill, counted on the frames, beside MV-4c's hunt 0.30, 0.233 before it, the user's 0.103 and 0.150.** One hunt of 20 minutes shows a real fall of 30 % beyond chance only about every second time: a fall that is not beyond chance is no failure, a rise is a stop |

**THE LOOP, 2026-12-28 (Opus, high): ENDED BY ITS OWN RULE AFTER (b), NOTHING KEPT. The target (30 %, 15 % at least) is missed: 0 %. No live run, no exam; every switch is off and the bot plays as MV-4c left it. (c) and (d) are built and tested, NOT JUDGED: whether their 40 pairs are run is the manager's and the user's word.**
Tools: `tools/brain/mv4d_runs.py` (`side`, `run`, `pairs`, `shots`: its docstring has the figures), `mv4d_cause.py`, `mv4d_back.py`, `mv4d_away.py`, `mv4d_turn.py`; outputs `F:\dev\maple-corpus\work\movement-plan\mv4d\` (`runs\`, a line a run). Beeperz casts his buffs himself in these runs, as live; no rests.

*Step 0, the base* (811436de on 3f59cf4a, seeds 1-40, 600 s): on the Swamp 0.46 touches a kill (sd 0.07), 5.2 simulated hits a minute, EXP 47,700 an hour; landings under 30 px from a survivor: travelling 19 %, in place 14 %; pauses 2.3 a minute, turns 434 an hour; moving / in place / ground / hold / backward 41 / 44 / 11 / 3 / 1 %. On Line 1 0.16, 0.9, 36,500; 3 and 7 %; 3.3, 534; 61 / 18 / 15 / 0 / 5 %.
*MV-4c's price* (`rope_through` on against off, 40 pairs): the Swamp touches a kill **+10.0 %** (+-6.5), EXP **+4.0 %** (+-2.0), hits a minute +14 %; Line 1 +3.5 (+-4.2) and -0.6 (+-1.4): under the prompt's 15 % and 5 %.

| Change, 40 pairs each against the base | Touches a kill, Swamp / Line 1 | EXP, Swamp / Line 1 | By the rule |
|---|---|---|---|
| a, the target stopped by our star (`touch_star`) | -2.2 % (+-4.9) / 0.0 (the same 40 runs) | +0.2 (+-2.1) / 0.0 | not kept |
| the touch price x 1.5 (`touch_times`) | -3.7 (+-6.5) / -5.1 (+-7.2) | +0.1 (+-2.0) / 0.0 (+-2.0) | not kept |
| the touch price x 2 | **-7.3 (+-7.5)** / -8.2 (+-6.6) | +1.3 (+-2.2) / +0.9 (+-2.0) | not kept, by 0.2 points on the Swamp; no better than x 1.5 beyond chance (-3.7 +-7.1) |
| b, no buff beside a mob (`buff_clear`; at most 10 s after its end, the style's longest lead) | +4.8 (+-7.1) / -3.8 (+-7.1) | +1.0 (+-2.0) / +0.5 (+-2.2) | not kept: 1.65 of 12.5 buffs a run still begun beside a mob on the Swamp (about 2.8 before), Line 1 0.03; Booster up -1.4 points, Haste -1.6 |

- **Why the price brings little:** at x 2 the touches after a shot priced with one fall by 33 %, those after a shot priced with none rise by 21 %: what is not shot at beside us comes to us.
- **Why (b) is not clean:** of 14 such casts on 8 seeds one was at the 10 s limit; at the others the mob was not in the brain's list yet, or it stood at the choice and set out during the cast.
- (b)'s runs drew the hand's luck in another order than the base's (a fault of (c)'s code, mended in 8887f6bb): its pairs are fair but noisier. With all switches off 12 of 12 runs are the base's to the last event.
- **How the end was read:** "two changes running bring nothing" = (a) with both its prices, then (b).

*The cause on the newest hunt too* (`mv4d_cause.py`, one rule for both): of the 112 hits of `20261227_235214_card_hunt_3` 78 came after a shot, 35 of them priced with a touch and taken all the same; on `20261227_144410_card_hunt_7` 51 of 71, 28 priced. With the target stopped by our star the flags that are right go 97 -> 108 and 63 -> 72.

*(c), why no step away, on those 63 hits* (`mv4d_back.py`; the prompt's 27 and the newest hunt's): **19 a step had just been made** (about 32 px; the shot back then lands on the mob, often the only option left), **21 another mob on that side within the reach**, 15 on offer and not chosen, 8 no place with a shot. The user (`mv4d_away.py`), a living mob's body under 30 px off: careful play backs off in 49 % of the moments, by 78 px (p50), 8 of 19 by a hop; normal play 40 %, 66 px; the bot 31 %, 40 px.
BUILT (cd0af360; `back_off`): from a mob under 60 px off the step is one of the user's own backing-offs (style `combat.back`: 33 of the careful recording alone, 25-120 px, habit 0.786), one that ends clear of the mobs where they will be; another mob on that side is paid, not forbidden.
*(d), the shot "in place" with a turn* (`mv4d_turn.py`): 46-58 % come down over 30 px from the forecast on the two hunts (as faced 9-10 %). The cause: of the user's 202 turn taps 168 are held through the jump (74-120 px on) and 34 let go before it (24-69); the brain foretold one tap, the Motor drew by the lead alone, often of the other sort.
BUILT (0fd647c7; `turn_sorts`): one sort is chosen, foretold and named to the Motor by its key-up; no wait added. One simulated run of 5 minutes, no judgement: 57 % -> 11 % over 30 px.

| The gate | Result |
|---|---|
| the loop | **MISSED:** nothing kept, 0 % (15 % needed for a live run) |
| the exam; it still plays like the user; the 106 hunts; live | not run: there is no changed bot to judge |
| the suite, the brain's p50 | **MET** with every switch off: 132 files in four parts, four timing tests failed under that load and pass alone (`test_window.py` among them); `bot speed` 16.1 ms (MV-4c 16.0); p50 on the same looks Line 1 0.533 ms (the base 0.535), Ant Tunnel IV 0.657 (0.648; 0.02 allowed) |

**Where the step stands.** Committed on `movement-build`, pushed: 8b8ebff2 (a), 9a3b6147 (b), cd0af360 (c), 0fd647c7 (d), 254f8f86 and 8887f6bb (all off); nothing left uncommitted. A rare early jump key: `test_the_arena_keeps_the_rhythm...[the final state]` failed once with (d) on, 1 key of 454; over 18 seeds 1 of 2,729 with it, 1 of 2,693 without: to be looked at if (d) is kept.
**DECIDED (the user, 2026-12-28: "Change the loop rule, continue refining combat"): the loop goes on, with (c) and (d) next; the rule for keeping a change and the gate are unchanged. The results follow below.**
**The question as it was put:** either the step closes here and MV-5 runs with MV-4c's bot, as the gate says; or (c) and (d) get their 40 pairs after all (13 minutes, then the exam if they are kept): `python tools/brain/mv4d_runs.py run c --side F:\dev\maple-corpus\work\movement-plan\mv4d\sides\off --tune utility.back_off=true`, then `pairs base c`; the same with `utility.turn_sorts=true`, from the best version so far.

**THE LOOP GOES ON, 2026-12-28 (each against the best version so far, 40 pairs a map, seeds 1-40):**

| Change | Touches a kill, Swamp / Line 1 | EXP, Swamp / Line 1 | By the rule |
|---|---|---|---|
| c, backing off (`back_off`), against the base | **+7.3 % (+-7.0)** / -1.9 (+-7.7) | **-4.9 (+-2.0)** / +0.1 (+-2.1) | not kept: worse |
| d, the two sorts of turn tap (`turn_sorts`), against the base | -0.8 (+-6.9) / -9.6 (+-7.3) | +0.6 (+-2.4) / +1.2 (+-2.3) | not kept: nothing on the Swamp |
| **f = `touch_star` + `turn_sorts` + `touch_times` 2, as one change** (the price on top of a forecast that is right: the prompt's a, with d in it), against the base | **-10.0 (+-5.9)** / **-11.0 (+-7.7)** | +0.3 (+-2.1) / +1.0 (+-1.8) | **KEPT, the best version; on in the config (e5d6cb0d)** |

- f was named as one change before it was run, but after its parts were seen, and it is the sixth comparison against one base: the exam on seeds 1001-1040 has to confirm it.
- *What the touches are* (`mv4d_why.py`, the world's own truth, the base on the Swamp, 12 runs, 7.4 a minute): 55 % in the jump of a shot; of the jump-shots' 2.6 a minute were priced and taken (in two of three no shot, step or approach without a touch was on offer), 0.74 the mob walked otherwise than foretold,
  0.62 it was counted dead and lived (nearly always the target at its last cast), 0.42 we came down elsewhere, 0.2 the mob was not in the list. **40 % come within 2.5 s of the touch before, 20 % as the safe time after a hit ends** (1.50 s: `docs/game_rules.md` B3 on `sim-build`), still by the mob.
- *The same live* (`mv4d_safe.py`): as the safe time ends the user is by the mob that hit them in 32 % (careful) and 35 %, the bot in 54 %; hit again within 2.5 s 19 / 18 % and 27 %. BUILT for it: e (`safe_time`), being judged.

| The loop, on; each against f (40 pairs a map) | Touches a kill, Swamp / Line 1 | EXP, Swamp / Line 1 | By the rule |
|---|---|---|---|
| c again, on f | -3.5 % (+-7.9) / +7.1 (+-10.5) | -2.4 (+-2.4) / 0.0 (+-1.9) | not kept; closed |
| e, the safe time after a hit (`safe_time`) | +0.4 (+-6.7) / +8.8 (+-9.9) | -0.6 (+-1.9) / +0.2 (+-2.0) | not kept |
| b on f (`buff_clear`; the user's idea, 2026-12-28) | +1.4 (+-4.6) / +0.2 (+-5.1) | -0.2 (+-1.4) / -0.1 (+-1.1) | not kept: the touches in a buff's cast halve (1.3 -> 0.6 a run), too few to matter |

- *What held so far:* getting away more (c, e) never helps, a mob we hit follows; foretelling the landing right and pricing it does.
- *g, the moving shot against our own walk* (`mv4d_moving.py`): after a walk the other way a moving jump-shot came down **45 and 54 px (p50) short** of the forecast on the two live hunts, over 30 px off in 64 and 82 % (simulated 51 px, 90 %): it was foretold at full walk speed at once.
  BUILT (b7e5c579; `hop_real`): the turn tap's physics with the key kept down. Simulated: 2 px short, 12 % over 30 px. **NOT KEPT:** against f touches a kill +2.8 % (+-6.8) / +8.3 (+-8.3), EXP -0.2 / +0.2. The forecast is right now and it brings nothing: "foretelling the landing right helps", above, does not hold by itself.
- *Is f real?* Every variant built on f came out a little worse than f (c, e, b, g): the sign of a version that was lucky on seeds 1-40. Checked on seeds 41-80, played by neither (not the exam's 1001-1040): **real on the Swamp, nothing on Line 1.** Touches a kill **-8.2 % (+-6.5)** / +1.7 (+-8.8), EXP -0.9 (+-2.1) / -2.0 (+-2.4). All 80 seeds: **-9.1 % (+-4.3)** / -4.9 (+-5.9), EXP -0.3 / -0.5; pauses on the Swamp +8 % (2.4 a minute, 5.2 allowed).

**WHERE THE STEP STANDS, 2026-12-28: about -8 to -9 % on the Swamp; the gate needs 15 % for a live run, 30 is the target. The exam was not run (its seeds are untouched).** Ten comparisons, one change kept (f; on in the config: `touch_star`, `turn_sorts`, `touch_times` 2; off: `buff_clear`, `back_off`, `safe_time`, `hop_real`). Small corrections to Combat do not reach 15 %. If the step closes here the gate says all switches off.
**TO DECIDE (the user):** 1. (advised) the kind of shot after the CAREFUL recording: live the bot travels on 59 % of its jump-shots, careful play on 38 %, and toward a living mob 90-160 px ahead 37 against 14 %; it is fitted on K1 and K3 now, a change of the style, and it may miss the open loop's 0.12 on K3.
2. the touches outside Combat's shots: ropes and landings from another floor, about a quarter of all; this step's prompt leaves them out. 3. close the step.

**DECIDED (the user, 2026-12-28: "Go with 1"): the kind of shot after the careful recording.** Two styles, both named before any run (`tools/brain/mv4d_careful.py`), judged on seeds 41-80 against f, where f was not chosen:
- h1: `shot_habit.py`'s fit with CF in the place of K3. Open loop, its map left out: K3 0.064, K4 0.064, N5 0.043 (0.12 allowed).
- h2: today's habit with a moving jump-shot rarer by 0.62 in log odds, CF's own share: K3 0.093, **K4 0.140: over the gate**, so kept only on the user's word; it shows what the direction can give at most.
- A correction to the reason given for option 1: in the user's own situations the formula hops 33 % against their 26 (CF); the rest of "59 against 38 %" is the bot being on the move more often before the shot.

| h, against f, seeds 41-80 | Touches a kill, Swamp / Line 1 | EXP, Swamp / Line 1 | Moving shots, % of the casts, Swamp | By the rule |
|---|---|---|---|---|
| h1, CF in the place of K3 in the fit | -6.4 % (+-6.4) / +4.8 (+-7.2) | +0.8 (+-1.9) / -1.2 (+-2.4) | 38.5 -> 36.4 | not kept (the interval just holds 0) |
| h2, moving shots rarer by CF's own number | -1.5 (+-6.6) / +1.8 (+-7.2) | -0.4 (+-1.8) / +1.3 (+-2.5) | 38.5 -> 32.7 | not kept; over the open loop's gate as well |

- **The direction is answered:** h2 takes away three times as many moving shots as h1 and brings nothing, so h1's -6.4 % is not the moving shots' doing. Fewer jumps toward mobs do not make fewer touches in the simulator. The style file is unchanged.
- **Twelve comparisons, one change kept (f), -8 % on the Swamp on new seeds.** What the careful play does otherwise - further back, off through the mob, fewer moving shots - was copied one by one and none brought the touches down there. Live the user has 0.10-0.15 hits a kill, the bot 0.23-0.30: either the cause is one not
  tried, or the simulator does not show what makes that play safe. Not known which.
**TO DECIDE (the user):** close the step (advised), and whether f stays on for MV-5: the gate says off under 15 %; it would first need the exam (seeds 1001-1040, unused), the 106 hunts, the open loop and the suite on the final switches.

