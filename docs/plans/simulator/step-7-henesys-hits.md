# PLAN-simulator, Henesys Hunting Ground II's hits, the review: the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


**ANSWER**
- **I find no engine fault behind it; the lack is most likely chance.** With one empty minute taken out, it is 100 live hits against 126 simulated (0.79). 3.4 % of simulated sets of three hunts have as few. This map was also picked as the worst of three, which makes that about 10 %.
- **It does not repeat.** Neuralz's four other whole-map hunts of 2026-12-26 give 45 hits in 12.6 min of play = 3.56 a minute; the simulator says 3.49. All seven hunts together: 145 against about 170 (0.85, z about -1.4).
- **I propose no engine change.** The live count, the hit chance for Neuralz and the fill are not the cause.

**1. THE COUNT AND THE SPLIT**
- **Hits:** 26 / 39 / 35 are right. Hunts 2 and a: all 74 HP falls have a number drawn over him or a mob on him; I looked at most of them by eye. There are no hidden hits: every HP rise is a full potion, the +10 of standing still, or the level-up.
- **MISSes:** 56 in hunt 2 and 64 in hunt a, every one checked by eye. An older reading of hunt 2 agrees on hit or MISS and on kind; I have two more, from moments when his name tag was lost.
- **Hunt 1 has no recording in the bank,** so its MISSes cannot be read.
- **Play time was too long in hunt 2.** From 181 to 247 s his name tag was hidden behind a ladder and the bot stood still until the user took the keys. Play is 10.0 / 14.1 / 14.9 min. This explains about 3 of the 31 missing hits.

| | Live | Simulated | Ratio |
|---|---|---|---|
| Hits, three hunts | 100 = 2.56 a min [2.1-3.1] | 126 = 3.23 | 0.79 (z -1.7) |
| Hunt 1 / 2 / a | 26 / 39 / 35 | 32 / 42 / 52 | 0.80 / 0.93 / 0.67 |
| Contacts, hunts 2 + a | 194 = 6.69 a min | 210 = 7.24 | 0.92 (z -0.9) |
| Hits in them | 74 | 94 | 0.79 (z -1.4) |
| MISSes in them | 120 | 116 | 1.03 |

(Simulated = 24 runs a hunt, scaled to the live minutes; z uses the runs' own scatter.)

- **The 20 hits missing in hunts 2 + a:** about 7 from fewer contacts, 10 from which kinds touched him, 3 from luck of the draw.
- **The hit chance is right.** Given the kinds that touched him, 76.6 +-5.5 hits are expected and 74 came:

| | Stump | Slime | Orange M. | Green M. | Shroom | Red Snail | Blue Snail |
|---|---|---|---|---|---|---|---|
| Hits of touches | 6 of 60 | 13 of 42 | 34 of 58 | 17 of 17 | 0 of 8 | 2 of 6 | 2 of 3 |
| Seen / calculated, % | 10 / 10 | 31 / 36 | 59 / 63 | 100 / 100 | 0 / 10 | 33 / 10 | 67 / 10 |

**2. BY KIND, SITUATION AND PLACE** (one program for both sides)
- **Hits by kind, live / simulated:** Green 24 / 39, Orange 46 / 55, Slime 17 / 23, Stump 7 / 6.
- **Contacts, hunts 2 + a:** travelling shot 75 / 92, shot in place 21 / 29, landing from another floor 35 / 25, standing or walking 41 / 36, on a rope 9 / 11, rope's top 8 / 10. None passes |z| 2.
- **Exposure is equal:** mob-seconds within 60 px 12.9 / 13.1 a minute; travelling landings under 30 px from a survivor 3.69 / 3.73 a minute, in place 1.03 / 1.28. A touch once there: 50 / 63 % and 50 / 53 %.
- **The whole lack sits on the top floor (y -1045, Green and Orange Mushrooms):** 29 hits live, 54 simulated; everywhere else 71 / 72.
  - He was there 6.3 s a minute against 7.5, with 28 stays against about 33, and 1.1 hits a stay against 1.8.
  - Greens hit equally often per second near him (0.58 / 0.57); he was near them less.
  - 3.8 % of simulated sets have some floor this low, so it is a hint, not proof. The four other hunts show 1.34 top-floor hits a minute, like the simulator's 1.39 (these three: 0.74).

**3. RULED OUT**

| Suspect | Result |
|---|---|
| Fill: each hunt's own census (13 / 12 / 14) | hits -4 +-4 %, contacts -2 +-3 % (16 seeds a hunt) |
| Who lives where | numbers by floor and kind agree; Orange about 18 % fewer live, Slimes about 11 % more, within about 2 sd |
| Hit chance, damage | see above |
| What the bot is told (the audit's F4, F6, F7 and F12) | the audit's own runs, on today's brain: Swamp hits +0 and +3 +-9 %. On Henesys too few so far: 5 seeds of F12, hits -3 +-26 % |
| Hopping, and each picture's own body box | I stopped both runs at your message; no result of mine |

**4. WHAT WOULD SETTLE IT**
- About 2 hours of play would separate 0.79 from 1.00 at 3 sd, about 50 minutes at 2 sd.
- The sharper test, to be written down before the hunt: hits a minute on the top floor, 0.74 or 1.39. About 80 minutes gives 3 sd.
- Hits come in chains, so a run's hit count varies more than plain counting would give (variance 1.8 times the mean). Any z taken from the square root of the count is too large.

**WHAT SURPRISED ME**
- **A fault of the bot, not of the engine:** at the ladders at the floors' right ends the ladder hides his name tag. The bot then stands blind until a mob knocks him free (hunt 2 at 457 s, 2.1 s; hunt a at 168 s, 2.8 s) or the user steps in (66 s). A fix would be to step aside when the tag is lost while standing at a ladder. The simulated runs I looked at have no hole over 0.9 s.
- The live bot goes down to another floor more often: 6.0 a minute against 5.2 (z +2.6). Not explained.
- "Born under 1.5 s ago" is 20 live against 5 simulated contacts. I think this is the live tracker renaming mobs; I did not check it.

**NOT DETERMINED**
- Whether a small lack (up to about 15 %) is real.
- Hunt 1's MISSes, and hunt b, which I did not read.
- Weak points of the check on the four other hunts: they are short, I had seen their raw counts before writing the test down, one has rests (taken out), and one was played with the body model only logging. Without that last one: 33 hits in 9.7 min = 3.40 a minute.

**CONDITIONS**
- Processor only, normal priority, at most 3 long processes, with short analysis scripts beside them. The simulated runs waited for live hunts; the text reader did not look for one. I stopped only my own processes and changed nothing in a worktree.
- Engine: the forecasts' own (dd96392d60), each hunt with its own brain.

**FILES** in `F:\dev\maple-corpus\work\simulator-plan\s7\hhg2_hits\`
- **`contacts.json`, for the user's other session:** 220 lines, one a contact: hunt, run, time, hit or MISS, HP lost, kind, mob and whether the kind is sure. Hunt 1: hits only. The time is on the hunt's own clock, the text's first look less 0.05 s.
- **`telling12.png`:** the 12 telling cases. `miss_2.png`, `miss_a.png`, `hits_2.png`, `hits_a.png`: the MISSes and hits as read.
- `rules.txt` (the tests, written beforehand), `t_base.txt` (all tables), `t_top.txt` (the top floor).
- Programs: `lib.py`, `table.py`, `final.py`, `visits.py`, `comp.py`, `others.py`, `chance.py`, `sim_run.py`, `variants_.py`. `runs\` may be deleted.
