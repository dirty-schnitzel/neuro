# PLAN-simulator, close jump-shots, the user's two hypotheses: the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


**ANSWER**
- **No to both hypotheses as a fault of the engine on The Murky Swamp II.** The game misses the same shots: a low Ligator is missed once our feet are too high when the game takes the attack key. The engine's limit for that lies within about 2 px of the game's (pooled -1.5 px [-4.0, +0.8]).
- **What the user felt is real, but it comes from his keys.** In his simulator session, 49 % of his close jump-shots had 60 ms or more between jump and attack. In his two long Swamp recordings it was 8 %. In the new recording the median interval over all jump-shots is 38 ms, against 66 ms in the simulator.
- I propose no change of the rule. I am fairly sure for Ligators. On Line 1 there is a hint that the engine is 5-7 px too strict.

| Hypothesis | Verdict |
|---|---|
| 1. Close shots miss more in the simulator | **Refuted** on the same casts. His session did miss more: 16 of 63 close, against 17 of 191 on K3 + CF |
| 2. The game accepts a longer interval | **Refuted for Ligators**; undecided for Line 1's mobs |
| Are they one thing? | **Yes.** Both are our height at the key against the band's lower edge, which rises 1 px per 4 px of distance |

**How long an interval a Ligator allows** (from the engine's rule and the jump's formula):

| Its middle at | Our feet may be up | Interval |
|---|---|---|
| 45 px | 19 px | ~36 ms |
| 80 px | 27 px | ~55 ms |
| 120 px | 37 px | ~80 ms |
| 80 px, still in its hit pose (18 px taller) | 45 px | ~100 ms |

**(1) SAME CASTS, GAME AGAINST ENGINE** (jump-shots, a mob in front under 120 px; hit = our number drawn or the mob reacted; engine = its rule at our place between two pictures)

| Interval | Swamp K3+CF game / engine | Seven other tapes game / engine | His simulator session |
|---|---|---|---|
| 0-40 ms | 142 / 141 of 152 | 346 / 352 of 355 | 15 of 15 |
| 40-60 | 21 / 20 of 23 | 118 / 120 of 120 | 13 of 17 |
| 60-80 | 7 / 7 of 8 | 67 / 64 of 68 | 12 of 18 |
| 80 and more | 4 / 5 of 8 | 35 / 30 of 50 | 7 of 13 |

- **Far shots** (120 px and more) hit 97-100 % up to 100 ms, in both.
- **By distance, Ligator nearest** (that mob hit, game / engine): 0-40 px 6 / 7 of 21; 40-60 px 14 / 15 of 18; 60-80 px 15 / 14 of 16; 80-120 px 81 / 84 of 90.
- **By our height at the take, Swamp, close:** up to 15 px all 108 hit; 15-35 px 61 of 67 (engine 59); over 35 px 3 of 14 (engine 4).
- **Coming down** there are too few close casts to judge (1 on the Swamp).
- **The hint on other maps:** from 60 ms on, 13 casts hit only in the game against 2 only in the engine.

**The edge** (px from the engine's; minus = the game is more generous)

| Casts | Edge [95 %] |
|---|---|
| Ligator, K3+CF | -0.5 [-5.5, +4.3] |
| Ligator, the bot's Swamp hunt | +4.5 [+1.2, +7.3] |
| Jr. Necki | +1.0 [-6.5, +10] |
| Line 1 (REF, K1) | **-7 [-11.5, -2]** |
| Ant Tunnel IV | 0 [-2.5, +2.3] |
| Stumps (JJ2) | +3.5 [-15, +4.5] |
| Henesys (N5) | 0 [-15, +12]: too few casts at the edge |
| The bot's six hunts | +0.5 [-0.5, +3.3] |

- **When the game looks:** the edge is sharpest from 20 ms before to 20 ms after the key + lag, and clearly worse from +90 ms on. The star's release is ruled out.
- **Our height at a given interval is right:** median error against the jump's formula 0.2 and -0.6 px on K3 and CF, -0.7 px in the engine.

**(2) THE NEW RECORDING, 41 casts**
- 30 are jump-shots with a mob nearer than 120 px in front. The engine agrees on 27.
- **The game itself missed the nearest Ligator in 6 of the 30:**

| Cast | Time | Interval | Distance | Under the edge | Game | Engine |
|---|---|---|---|---|---|---|
| #0 | 4.09 s | 45 ms | 68 px | 10 px | flew over it, hit the one behind | the same |
| #9 | 24.75 | 105 | 80 | 27 | nobody | nobody |
| #27 | 57.71 | 38 | 44 | 13 | nobody | nobody |
| #28 | 58.78 | 38 | 45 | 7 | nobody | nobody |
| #36 | 72.95 | 45 | 70 | 3 | nobody | nobody |
| #23 | 44.67 | 38 | 76 | -2 (inside) | nobody | **hit** |

- The other two disagreements go the other way. #34 (68.59 s, 90 ms, 73 px, 4 under) and #35 (70.87 s, 38 ms, 56 px, 6 under) hit the near Ligator; the engine would hit the one behind.
- His hits at long intervals (#31 82 ms, #34 90 ms) were on Ligators still in their hit pose.
- I matched our tag and the mobs' sprites on the processor (about 1-2 px). #15 is uncertain (tag half hidden). In #2-#4 two Ligators overlap.

**(3) HIS SIMULATOR SESSION** (played again: all 1,580 events the same; 140 jump-shots, 29 found nobody)
- 21 were under the lower edge only: by 1 to 25 px, 10 of them by less than 7.
- 2 were under it and also nearer than the band begins; 3 had no mob in front; 2 had a mob our stars will already kill; 1 was hidden by a floor or lip.
- With the pooled edge, I estimate the game would have hit about 3-4 of the 21.
- Whether the simulator makes him press later is not known. His recordings vary too (median 22 ms on K3, 53 on CF, 67 on K1).

**(4) CAUSE AND PROPOSAL**
- No change to `rules.in_band`. Do not move the edge on the Line 1 hint alone.
- **v83** (HeavenClient `CharStats.cpp:248`, `Combat.cpp`): a plain rectangle, 50 to 400 px in front, 5 px above to 50 below our feet; the nearest mob whose present body box overlaps it. Nothing special for a nearer mob. Our footage contradicts that rectangle.

**(5) THE THROW-BACK is the same.** Ligators hit in the air from 20-110 px (n 46): +10 px at 0.1 s, +16 at 0.2, +19 at 0.3, held to 0.6 s, coming back by 0.8-1.0 s. The same whether it came at us (30), stood (9) or went away (7), and from far. Engine: 19 px in 0.2 s, held 0.62 s.

**(6) IF THE EDGE WERE 3.5 px LOWER** (more than the data supports; 24 seeds x 600 s, paired, +- 1 standard error)

| A minute | Now | Change |
|---|---|---|
| Jump-shots that find nobody | 1.63 | -0.33 +-0.09 |
| Contacts | 6.07 | -0.10 +-0.24 |
| Hits | 4.22 | -0.02 +-0.15 |
| Landings by a survivor, in place | 1.99 | -0.18 +-0.14 |
| Landings by a survivor, travelling | 4.26 | +0.08 +-0.15 |
| EXP an hour | 46,483 | -0.3 % +-1.9 % |

So this rule does not explain the bot's extra contacts. My landing count (body gap under 30 px) is not the earlier review's.

**WHAT SURPRISED ME**
- The showcase recording holds the same misses he saw in the simulator.
- My first pass seemed to confirm a 3.5 px fault on the Swamp. It was my error: the tape with `need=True` counts a cast as 1 HP, so no mob was thrown back or got its taller hit body. **Anyone using `Held(need=True)` for geometry will meet this.**
- The exam's held casts read our height off the last picture, about 4 px too low while rising. That slightly hides an edge that is too strict.

**NOT DETERMINED**
- Line 1's 5-7 px, and any fault under about 4 px.
- A recording that would settle both: standing jump-shots at a lone, unhit Ligator at 60-90 px with 50-90 ms intervals, and the same at a Line 1 mob, about 40 each.

**CONDITIONS, SLIPS**
- Processor only, idle priority; nothing in a worktree changed; no process of others stopped.
- For some minutes I ran short scripts beside my two workers, so three at once. I looked at the process list before the two long batches, not before each short script. A live hunt folder appeared at 17:16, just before the bot runs; its files had stopped changing when I started them.

**FILES** in `F:\dev\maple-corpus\work\simulator-plan\s7\close_shots\`
- **Picture sheets** (29 casts, band and engine's verdict drawn): `close_shots_sheet_1.png`, `close_shots_sheet_2.png`, `close_shots_sheet_3.png`
- Same casts: `lib.py`, `interval.py` -> `interval.txt`, `tab1.py`. Edge and moment: `fit.py`, `chordfit.py`, `both.py`, `moment.py`, `bot.py`, `botrise.py`
- New recording: `frames.py`, `see.py`, `newtab.py`, `sheetnew.py`. His session: `play.py`, `play_tab.py`, `simint.py`, `compo.py`, `chord.py`
- Throw-back: `back.py`. Bot runs: `botrun.py`, `pair.py`. The folder `new\` (most of 4.5 GB) may be deleted.
