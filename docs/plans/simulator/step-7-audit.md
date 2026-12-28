# PLAN-simulator, the audit of what the bot is told: the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


AUDIT OF THE BRAIN'S INPUTS: the simulator beside the live program

**Outcome.** The brain, the Motor and the body model read 90 distinct fields, with mob kinds merged. 64 are given alike and 26 differ, in 13 groups (F1-F13 in found.md).
- One group was unknown and matters for timing: the simulated hand is 25 ms too quick (F12).
- None of the groups measured moves kills or contacts by a clear amount. Their 95 % intervals are about ±4 % on kills and ±7-10 % on contacts.
- The one row clear of zero is failed moves with a live-like noise in the readings of place and speed (F10).

**Method**
- *Static:* I read brain 8a39f125 against sim-build.
- *Reads recorded, simulated side:* `reads.py`, three maps, 240 s each.
- *Reads recorded, live side:* `feed.py`. The same brain in open loop on the Line 1 hunt (33,168 looks): our place, HUD and keys from its ticks.jsonl, the mobs from the real tracker over its kept replay. The only fields read live and never in the simulator are the events `exp`, `mob_died` and `mob_gone`. Four registry names differ only because the recorder was attached at another moment.
- *Distributions:* 900 s simulated a map beside the Swamp hunt of 49.5 min, HHG2 hunt a and Line 1.
- *Sizes:* 24 paired seeds of 600 s, variant less base, ±95 %. The base is sim-build 55044411 plus `vx`, so before commit 304ef009. Base Swamp: kills 14.9 a minute, contacts 6.07 a minute, empty casts 14.7 %, failed moves 0.39 in 10 min. Base HHG2: 14.0, 5.74, 20.7 %, 1.68.

**What differs, worst first**

| # | Field | Live | Simulated | Used in | Size |
|---|---|---|---|---|---|
| F10, F11 | `us.vx`, `us.vy`, the places of us and the mobs | a level walk reads 131-179 px/s (1-99 %); body model to picture 1.0 / 4.4 / 8.1 px (50 / 95 / 99 %) | 136-165; 0.3 / 2.6 / 5.3; mobs in fractions of a px | situation.py x_cast and x_land, Door._air, mover, Model | Swamp: failed moves +0.53 ±0.43 (0.39 -> 0.92), contacts +0.37 ±0.47, empty casts +0.9 ±1.1 points. HHG2 alone not measured |
| F12 | the Motor's `tick_own`; `expect.pending` | `motor.tick` at the frame's arrival; look -> first key of a shot 0.211 / 0.205 / 0.212 s (median; Swamp, HHG2, Line 1) | tick after the 27 ms of work; 0.192 / 0.189 / 0.180 s | motor.py:384-386, 868 `_reaction`; situation.py `_walk_now` | Swamp contacts +0.28 ±0.55, HHG2 +0.23 ±0.45, kills -1 %: not clear of 0 |
| F6 | `mob.id`, the list of mobs | let go after 4 s out of view, then a new number; 4.5 told a look; 19 known | the old number for ever; all 15 told; 9 known | where.py:260-285 (`known`, `free`, `believed`), `shot_at`, `hurt` | F4+F6+F7 together: Swamp kills +0.05 ±0.55, contacts +0.15 ±0.54; HHG2 +0.04, -0.03 |
| F7 | `mob_new`, a mob's first look | first found about 0.13-0.25 s after birth, news 0.03 s later | the mob at once, the news after 0.9 s | where.py `Clock` | as F6 |
| F4 | `view` windows | 3 | 1 | where.py P.view; look.py `in_view` | as F6 |
| F8 | `us.hp`, `us.mp`, potion keys | Beeperz's pet drinks at about 60 % HP and 50 % MP; the brain pressed 15 HP and 0 MP potions in 49.5 min | he presses 5.25 a minute himself | potion.py, rest.py `_hit` / `struck`, model.py `hurt` | kills -0.20 ±0.52, contacts +0.02 ±0.43 |
| F1 | `us.takeoff_lag_s`, `us.cast_lag_s` and their counts | measured: 0.038-0.042, 0.128-0.144 | the start values 0.045 and 0.15, count None (a default window of 0.35 s steps in) | situation.py `at_key`, combat.py:574-580, motor.py:1011-1026 | only inside "all together" |
| F2 | the moment of a cast's MP fall | 0.032-0.256 s after the key (5-95 %), 0.55 a minute later still | the same middle, but 0.126-0.155 | combat.py:617-660, `Door.see` | only inside "all together" |
| F13 | the lateness's own stop | ends the hunt; none in the four hunts | noted in `Look.stop` and ignored | card/hunt.py `_loop` | set in 2-6 of 24 ten-minute Swamp runs of the variants (base not recorded) |
| F9 | Neuralz's potions | +150 MP, +100 HP | +200, +120 | potion.py | not measured |
| F3 | events `exp`, `mob_died` | given | never | where.py:292 (a kind's EXP), :290 (a log counter only) | 0 when alone: 700 of 703 EXP steps were the file's 58 / 39 |
| F5 | `us.act` | several values | always "stand" | read by no decision | none |

The 7d repair handles `vx`, the unseen mobs, F4, F6 and F7 (707ebd20, 304ef009). I read those changes but did not test them.

**All together** (F1, F2, F4, F6, F7, F8, F10, F11; without F12):
- Swamp: kills +0.30 ±0.49, contacts +0.29 ±0.59, empty casts +0.9 ±0.9 points.
- HHG2: kills -0.25 ±0.53, contacts +0.22 ±0.38, empty casts -0.6 ±1.2 points.

**Your three leads**
1. Confirmed. `mob_died` "theirs" feeds only a counter in the log. `exp` changes nothing while he is alone on the map.
2. Confirmed (F4).
3. Confirmed. The `mob_new` event was also wrong the other way, 0.7 s late.

**Still to mend** (F12 was still open in sim-build when I last looked)
- **F12**, players/brain.py:229-230: `self._advance(t + 0.001); keys = self.motor.tick(t - look.L); self._advance(t + HANDS_S)`.
- **F10**, look.py `take`: read x + vx·dt, and y in the air, for us and the mobs of one picture; dt wanders with sd 10 ms and correlation 0.95 from look to look. Mobs in whole px.
- **F1**: a `SelfMeasure` on the player's registry: `update` each look, `cast_seen` at an MP step, `clock_moved` when L moves. About 15 lines, in variants.py `lags`.
- **F2**, world.py:526: a draw of 0.04-0.27 s in place of `sheet.mp_lag`.
- **F13**: end the run, or at least count it in the results.
- **F8, F9**: a pet as in variants.py `pet`; Neuralz's potions in the hunts' settings.

**Not checked**
- The new Swamp recording's kept replay had no meta.json yet, so the tracker's `node`, `vx` and `hp` were compared on Line 1 only.
- The live value of the fact `hits.<kind>` is in no log. I compared casts a kill from the logs instead, and the shapes agree.
- Not simulated: late looks (0.5 % of gaps over 45 ms on the long Swamp hunt, 0.02 % on HHG2), pauses and the lost camera, the board's 8 ms steps.
- `us unseen` on HHG2 (3.8 % live, 0.3 % simulated) does not compare: that hunt ran an older tag reader.

**What surprised me**
- The wander in F10 is a fit, not an explained cause. It matches two separate readings: the walk speeds, and the spread of jump key -> first air look (live sd 14.4-15.1 ms, simulated 12.3-13.2, with the wander 14.8).
- The simulated world moves by the same body model the brain forecasts with, so its forecasts come out better than live.
- The profile's `[pet]` lines say 40 and 10 %; the hunts show about 60 and 50 %.

**A mistake of mine, corrected.** My first "all together" runs piled the noise up from seed to seed. I threw them out (audit\wrong\) and ran them again; the numbers above are the new ones. found.md warns anyone who borrowed variants.py before that.

Nothing in any worktree was changed. Everything is in F:\dev\maple-corpus\work\simulator-plan\s7\audit\ : found.md, variants.py, simrun.py, effect.py (prints the sizes), compare.py, reads_sim.json, reads_live.json, runs\.
