# PLAN-simulator, the wasted throws and the rule of a turn: the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


**ANSWER**
- **Half of the excess is one fault: the simulator turns him too easily.** In the game a turn takes effect only at the game's 30 ms step; `world.py` turns him the moment the key goes down. So live he throws the wrong way more often: 2.45 % of all casts, simulated 0.96 %.
- With the game's rule in the engine, all wasted casts rise by 2.17 points (±0.52), which is 70 % of the 3.1-point gap. The wrong-way class reaches 2.22 %.
- The next 25 % of the gap is mobs the tracker loses in the grass. Aiming is not worse live.
- **Casts a kill are not explained:** they hardly moved with the turn (2.292 -> 2.303; live 2.38 / 2.37).

**THE RULE OF A TURN**
At each 30 ms step, if exactly one walk key is down and no swing runs, he faces that key's side. Otherwise he keeps his side. A throw goes to the side he faces when the throw's key goes down.

| State of the walk keys at the throw's key | Threw the new way |
|---|---|
| New key alone in force 0-10 ms | 7 of 22 |
| 10-20 ms | 12 of 21 |
| 20-30 ms | 16 of 20 |
| 30 ms and more | 292 of 293 |
| New key pressed after the throw's key | 0 of 29 |
| Both down, the new one last, in the air, 8-60 ms | 0 of 17 (user 10, bot 7) |

- **The chance grows as e / 30**, with e = the ms the new key was alone in force. Under 30 ms it foretells 29.8 ±3.3 turned; 35 did. The user alone: 17.3 ±2.5, seen 18. The bot's hunts lie a little high (17, foretold 12.6 ±2.1).
- **Old key let go while the new one is held:** he turns then, by the same ramp counted from the release. In the air 211 of 223 turned (foretold 211.4), on the ground 16 of 18 (16.3). This is how the user turns for a backward throw, so A4 is not contradicted: he releases the old key 7-68 ms before the throw.
- **New key pressed alone:** air 20 of 21 (19.7), ground 1 of 1.
- **Pressed or freed inside the swing before:** counts from the swing's end; 19 of 21 (19.7).
- **A tap let go before the throw:** 8 of 44 (7.6).
- **Whole rule played through the user's 346 readable throws:** one outright contradiction (M1, 281.15 s).
- **NOT FOUND:** both keys down on the ground; both down longer than 60 ms; a held key's next cast after a changed walk key.
- **Origin:** seen on the two Swamp hunts. Checked on hunts a, b and 2 (30 ms and more: 17 of 17), then on 14 recordings of the user: K1, K3, K4, CF, N5, REF, JJ2, M1, M2 and his five stays of 2026-12-12. Nothing is fitted; 30 ms is 7b's step.
- My first written test ("under 10 ms, under half turned") failed on 10 cases (6 turned). The later test, on the user's recordings, was met.

**PROPOSED FOR `world.py` (not applied)**
```python
# _move(t), in place of "a walk key turns us but in a swing":
k = floor(t / KEY_STEP_S + 1e-6)
if k > floor(self._t / KEY_STEP_S + 1e-6) and k * KEY_STEP_S >= self.swing_until - 1e-6 \
        and ("right" in self.down) != ("left" in self.down):
    self.facing = 1 if "right" in self.down else -1
```
The branch "of two, in the air, the one pressed last" goes. The bot must still be told the side its keys suggest, as live.

**THE CLASSES** (% of all casts; live 744 + 1,664; simulated 18,566 in 20 runs. Live outcome and side are read off the pictures, simulated ones are the world's own word.)

| | Hunt 1 | Hunt 2 | Live | Sim | Difference ± se | Share |
|---|---|---|---|---|---|---|
| Wasted by the log | 16.1 | 15.2 | 15.5 | 12.4 | +3.1 ±0.9 | 100 % |
| A mob was hit, the log missed it | 4.6 | 4.5 | 4.5 | 4.6 | 0.0 ±0.5 | 0 |
| **Threw the other way** | 1.6 | 2.8 | 2.45 | 0.96 | **+1.5 ±0.3** | **48 %** |
| **Its track lost** | 0.5 | 0.9 | 0.79 | 0 | **+0.8 ±0.2** | **25 %** |
| Our place not known | 1.1 | 0.2 | 0.46 | 0.06 | +0.4 ±0.1 | 13 % |
| No star thrown | 0.3 | 0.4 | 0.33 | 0.01 | +0.3 ±0.1 | 10 % |
| A mob reacted, no number read | 0.3 | 0.4 | 0.33 | 0 | +0.3 ±0.1 | 11 % |
| Mob or we not where foretold | 4.2 | 4.2 | 4.2 | 4.6 | -0.5 ±0.4 | -14 % |
| Mob fell to the cast before | 1.9 | 0.8 | 1.2 | 1.0 | +0.1 ±0.2 | 4 % |
| In the band, no reason seen | 1.3 | 0.8 | 1.0 | 0.8 | +0.2 ±0.2 | 7 % |
| A floor between, or its body then | 0.4 | 0.2 | 0.25 | 0.31 | -0.1 ±0.1 | -2 % |

By kind of shot, really wasted, live / simulated: travelling 11.7 / 9.5 %; in place 10.4 / 7.3; ground 7.5 / 4.8; backward 39 / 13 (only 33 live casts); hold too few (7).

**TRIALS** (paired seeds of 600 s; base 11.7 % wasted, 7.2 % really wasted; ± = 1 se)

| Given to the bot | Wasted by the log | Really wasted |
|---|---|---|
| **Turn** | **+2.17 ±0.52** | **+1.94 ±0.43** |
| F12, the hand | +1.26 ±0.46 | +1.18 ±0.38 |
| F10, wander | +0.92 ±0.51 | +0.22 ±0.43 |
| F1, lags | +0.73 ±0.52 | +0.51 ±0.46 |
| F2, MP (16 seeds) | +0.67 ±0.87 | +0.47 ±0.66 |
| Turn + F1, F2, F10, F12 | +2.44 ±0.60 | +1.86 ±0.51 |
| Covers | +2.74 ±0.56 | +0.45 ±0.40 |
| Turn + 7d's look (F6 and F7 are in it) | +5.01 ±0.60 | +2.17 ±0.49 |

- F12 passes my line alone but adds nothing beside the turn; that agrees with the audit's +0.9 ±1.1.
- F6 and F7 were not run alone. The audit's noise fault does not touch my runs: each variant is applied once per process.
- Covers bring mostly hits the log misses, as the other session found.
- After the turn, really wasted casts stand at 9.2 % against 11.0 % live.

**FOR THE MOVEMENT PLAN**
- **35-40 ms alone: supported.** From 30 ms on, 292 of 293 turned. The board writes in 8 ms steps, so 38-40 is the safe figure. It must count from the later of the new key's press and the old key's release.
- **Where the 65 wrong-way casts read live begin** (about 9 are probably misreadings): 20 new key after the throw's key, 10 at 0-30 ms, 8 both down, 3 a tap too short, 15 follow-ups of an earlier lost turn, 9 other.
- **Likely cause, from reading the code, not traced:** `motor.py:653-661` can replace the walk key's `lead` with one from another recorded chord than the throw key's `off`. In the user's own 519 chords the new key never comes after the throw's key, and under 30 ms in 4.
- The brain believes a turn at the key-down. Believing only 30 ms alone would end the follow-ups.

**WHAT STAYS UNKNOWN**
- The last 1.8 points: lost tracks, our place, casts with no star.
- A small hint: at mobs on the left branch tip (floor 83, x -290 to -365), about 7 of 46 live casts miss for no reason seen, against 1 of 85 simulated. Perhaps the lip rule.

**WHAT SURPRISED ME**
- "No mob in the box" is mostly not aiming: a quarter of its excess is casts that did hit.
- Hunt 1's extra comes partly from our own lost place (8 casts).

**SLIPS**
- In K1, K3 and K4 the stored cast time is about 50 ms late. I threw that first reading away and counted from the key itself.
- The template misread his five stays, so 20 of those throws (the 5 with both keys down, 15 short ones) I judged by eye.
- For a few minutes I ran four processes instead of three. The F2 run was stopped at 21 seeds (16 read).
- I looked at the 40 random casts but kept no written tally against the classes.

**FILES** in `F:\dev\maple-corpus\work\simulator-plan\s7\wasted\`
- **Picture sheets:** `sheets\random40_0.png` to `random40_4.png` (the 40 live casts; captions show the first, tracker-only class); `sheets\inband_0.png`, `inband_1.png`; both keys down: `sheets\both_user.png`, `both_user2.png`, `both_user3.png`
- **Tests written beforehand:** `rules.txt`
- **Turn:** `ramp.py`, `rulecheck.py` -> `rulecheck.txt`; `turnfit2.py`, `older.py`, `user_read.py`, `origin.py`
- **Table and trials:** `final.py` -> `final1.txt`, `final2.txt`, `final3.txt` ("all" crashed in `final2.txt`; `final.py all` gives it); `classify.py`, `simrun.py`, `variants.py`, `pass1.py`
- 1.7 GB; `runs\` and `trees\` may be deleted.
