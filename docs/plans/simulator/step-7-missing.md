# Simulator against game: the hits on the bot and its wasted throws (step 7, "what is missing")

Report of the user's own session (Opus, 2026-12-27), for the simulator plan's manager. Read only in every worktree; every test and the line that judges it were written down before its comparison (`rules.txt`).
*Contact*: a mob's touch, a hit or a MISS. *Live*: the real game. *Frozen engine*: e8e9299c, the one the question was asked about. *Repaired engine*: sim-build at d45ebaa5, not its last state. +- is one standard
error, z a difference in standard errors. Numbers marked (A) are those of the manager's agents, read and held against mine.

## The answer
1. **The Murky Swamp II: the bot is not hit more often in the simulator.** Both live hunts, 67 minutes: 412 contacts = **6.15 a minute, simulated 6.15** (by 5-minute pieces 0.97 [0.87-1.09]). The first hunt was a quiet one
   (5.09), the second a busy one (6.63). Hits 4.02 against 4.31 (0.93, z -1.0).
2. **Henesys Hunting Ground II: most likely chance.** 100 hits against 126 (A), z -1.7 by the runs' own scatter, not -2.2. As the worst of three maps, chance alone gives so few about one time in ten (A). It does not repeat: four
   other live hunts there have 3.56 hits a minute, the simulator 3.23 to 3.49. All seven: 145 against 167 (0.87, z -1.3). So there is nothing to explain by the map.
3. **The live bot does waste more throws: 11.0 % hit nobody, 7.7 simulated. Half to two thirds of that excess is turning.** The game turns him only at one of its 30 ms steps at which the new walk key is down ALONE. The bot often
   presses it together with the throw, and then throws the old way. The simulator turned him at once. Most of the rest: mobs and his own place lost from sight.
Things were missing, as the user felt: the mobs' speeds, the slow turn, mobs lost from sight. None of them makes the simulated bot be hit more often in all.

## Hits: the evidence
| Test | Result | Judged |
|---|---|---|
| T1 the mobs' speeds, which the simulated bot was never told, given to it (23 paired seeds) | contacts -0.25 +- 0.18 a minute; on ropes 0.81 -> 0.56 (live 0.52), shots in place 1.26 -> 0.98 | a fault, not the cause (a bot that does not read them plays the same run, to the last event) |
| T2 how crowded it is round the bot (mob-seconds within 60 px a minute) | first hunt 11.1, second 15.1, simulated 13.2 | the first hunt's "16 % fewer mobs" was chance |
| T3 the contacts, every text on the picture looked at | first 5.09, second 6.63, both 6.15, simulated 6.15 | chance is enough |
| T4 the user's own play: touched, once they land beside a mob that lives | in the game 40 % of 144, in the simulator 51 % of 47 (z 1.3) | as in the game |
| T5 the user's recorded keys in the free engine, Swamp (586 windows) | contacts with the engine's mobs / real mobs' walks 1.02 [0.97-1.07] | the world is not too dangerous |
| T10 the same on Henesys (276 windows) | 0.97 [0.91-1.04] | the same, hopping kinds and all |
| T7 the repaired engine against both Swamp hunts (23 runs) | 6.37 contacts a minute, live 6.15 (z -0.6); hits 4.43 / 4.02 (z -1.4) | it agrees |

The user's feeling in their own simulator session (8.9 contacts a minute) came from where they landed: 27 % of their jump-shots came down beside a living mob, on their recordings 8 to 11 %. They were trying close shots.

## Wasted throws: the evidence
In % of all throws, Swamp, both live hunts (2,408 throws). The classes, live and simulated, are the agent's (A), read off the pictures; the simulated truth I counted again on my own runs (7.4 % hit nobody, 4.6 % hit unseen).

| | Live | Frozen engine | Share of the gap |
|---|---|---|---|
| Wasted by the bot's log | 15.5 | 12.3 (A) | |
| ... though a mob was hit: the bot did not see it | 4.5 | 4.6 (A) | none |
| **... and nobody was hit** | **11.0** | **7.7 (A)** | **all of it: 3.25 +- 0.70** |
| of these: he threw the other way | 2.45 | 0.93 (A) | 48 % (z 4.6) |
| the mob was lost from sight (grass, light, another mob) | 0.79 | 0.00 (A) | 25 % |
| the bot did not know its own place / no star was thrown | 0.46 / 0.33 | 0.05 / 0.02 (A) | 13 % / 10 % |
| the mob was not where foretold | 4.19 | 4.59 (A) | none |

- **The turn, put into the engine as a trial (A, 24 paired seeds):** throws the other way 0.82 -> 2.22 % (live 2.45), throws that hit nobody +1.94 +- 0.43 points, all the log calls wasted +2.17 +- 0.52.
- **The turn, checked where it was not found (T11):** 28 other live hunts (Henesys 11, Ant Tunnel IV 7, Line 1 3, short ones on the Swamp 7), 4,346 throws, from the key logs and results alone. No turn: 79 % hit. Walk key after the throw's, or both down: 2 of 19. New key alone under 30 ms: 11 of 28. From
  30 ms on: 72 %. In the frozen engine the under-30-ms ones hit 66 of 72. The agent found the same on pictures of three older hunts.
- **Open in the turn:** with both walk keys down he did not turn: 1 hit of 11 throws in T11 (7 of them in the two long hunts); the agent's 0 of 6 on pictures (A) are from those same two hunts, so the two counts are not to be added. But `docs/game_rules.md` A4 has the user turning in the air for a backward throw. The user's recordings must decide that case before it is built.
- **Why "no mob in reach" so often:** those words are the bot's own view at the key. Of their excess (+1.8 points) more than four fifths are mobs that were there and that it had lost from sight, not empty places (A).
- **A trap:** the repaired engine wastes 15.3 % by the log, as live, but by two errors that cancel: too many of its own hits unseen (7.4 %, live 4.5), too few real misses (7.9 %, live 11.0). The unseen ones come from the covered mobs
  (T9, 12 paired seeds each: without them 7.7 -> 4.8 %, -2.84 +- 0.30; without the other changes in what the bot is told 7.7 -> 7.1, -0.62 +- 0.35). They are switched off again since 94654690.

## Ruled out
The mobs' walking and hopping (T5, T10); the touch once he is beside a mob (T4; a hint of a tenth too much stays, below); the live count (the log lacked 4 hits of 198 in the second hunt, the pet hides them); on Henesys the hit chance, the
number of mobs and the play time (A); for the wasted throws the damage and the mobs' places at the throw.

## The change to the engine (not applied; the manager's round 7e has it)
```python
# world.py `_move`: he turns only at a step of the game (rules.KEY_STEP_S, 0.030 s) at which one walk key alone is down and no swing runs; tried in s7\wasted\variants.py `v_turn`
k = math.floor(t / R.KEY_STEP_S + 1e-6)
if k > math.floor(self._t / R.KEY_STEP_S + 1e-6) and k * R.KEY_STEP_S >= self.swing_until and ("right" in down) != ("left" in down):
    self.facing = 1 if "right" in down else -1
```
The mobs' speeds are in since 707ebd20. Covered mobs: only when a mob is not hidden more often in the second after a throw at it than live.
**For the bot (movement plan, a proposal):** press the new walk key alone at least 35 to 40 ms before the throw, the old one up. 45 lost turns cost 59 throws in 67 minutes; seven of them cost two to four each, as the bot believes it has turned.

## Recordings that check it
The turn: the 28 other hunts (done), the user's own recordings (with the agent). The speeds: the 52-minute hunt's ropes, 0.54 contacts a minute against 0.56 with and 0.81 without them. The whole: the next hunt of either map. To see a
true gap of 10 % at two standard errors takes about 75 minutes for the Swamp's contacts, 100 for its hits, 225 for Henesys' hits; a gap of 20 % a quarter of that.

## What stays unknown
- A small gap in hits, up to about 15 %, on either map. The share of contacts that hurt is 65 % live, 70 simulated on the Swamp (z -1.9).
- Whether the engine touches about a tenth too often once he lands beside a mob (56 against 51 %, z -1.8): the open edge of a mob's box.
- A mob lies on him 3.1 s a minute live, 2.1 in the frozen engine, 2.6 in the repaired one, at the same number of contacts.
- Why the live bot goes down to another floor more often on Henesys (A).
- The bot itself started from recorded live moments (T6) is built (`starts.py`, `restart.py`, `t6.py`) and was not run: with the Swamp's gap gone the two questions came first.

## Conditions and slips
Two workers at idle priority, no graphics card; short reading programs ran beside the two. The simulated hunts looked for a live hunt before each run and found none; the reading of the texts and the restarts did not look. The 52-minute hunt was read by the manager before I had written a forecast with the speeds, so for T1 it is no blind check, and
by the letter of T1 it does not favour the speeds. I first took the repaired engine's matching total for the answer to the wasted throws; holding it against the pictures showed the two errors. Some times in `rules.txt` were guessed at first and corrected.

## Files (`F:\dev\maple-corpus\work\simulator-plan\s7\missing\`)
`telling12.png` the twelve moments; `rules.txt` every test and judgement; `t1` to `t11_table.txt` the tables; `h52\contacts.json` the second hunt's contacts; `runs.py` (variants), `t5.py` (keys from recorded moments), `turn.py`,
`chains.py`, `truth.py`. `runs\` (0.4 GB) and `tree_d45ebaa5_4697f881\` may be deleted.
