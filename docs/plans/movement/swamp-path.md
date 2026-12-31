# The path on The Murky Swamp II: the bot's roaming against the user's (2026-12-28)

The user's idea: "perhaps the lower number of shots from murky swamp is the path chosen, the platforms visited and how many mobs they hold". Measured by one agent (Opus), the manager's; its report
shortened by the manager, who read the split and the choice table against the agent's stored tables. H7, H4, H3 = the bot's hunts of 2026-12-27 (90 min, before MV-4f); CF the user's careful, K3 their normal
recording (21 and 28 min of play). [ ] = 95 %, blocks of 90 s drawn again. One reader for all.

**The answer: partly.** Of the gap in casts a minute (36.5 against 43.5) about 40 % [11-58] is where the time goes, about 60 % slower shooting on the same floor with as many mobs in reach. Against K3 the path is
59 % [43-73], against CF 2 % (nothing shown); H3 alone, the newest: 12 % [-43, +43] against both, 45 % [16-67] against K3. **The time on each floor is the user's; the order is not:** the user goes round the six floors
as a ring, the bot turns back and finds fewer mobs.

| Casts a minute, the gap | 3 hunts -> both (7.0) | -> CF (5.3) | -> K3 (8.7) | H3 -> both (5.4) |
|---|---|---|---|---|
| Time between floors | +2.5 [1.4, 3.6] | +1.5 [-0.1, 3.1] | +3.5 [2.4, 4.6] | +0.7 [-0.6, 2.1] |
| Which floors | -0.3 [-1.1, 0.4] | -0.5 | -0.2 | 0.0 |
| How many mobs there | +0.5 [-0.8, 1.9] | -0.9 [-2.9, 1.0] | +1.9 [0.3, 3.3] | -0.1 [-1.6, 1.7] |
| **Same floor, same number of mobs** | **+4.2 [2.9, 5.5]** | +5.2 [3.4, 7.4] | +3.2 [1.8, 4.9] | +4.5 [3.1, 6.0] |

| | H7 | H4 | H3 | CF | K3 |
|---|---|---|---|---|---|
| Between floors, % of play | 22.0 | 23.6 | 18.0 | 18.7 | 14.4 |
| Raised floors: mobs found on arrival | 2.23 | 2.15 | 2.13 | 2.80 | 2.70 |
| Visits without a kill | 12 % | 12 % | 12 % | 4 % | 5 % |
| Straight back to the floor just left | 28 % | 25 % | 19 % | 13 % | 9 % |

| Where next, a living mob in the picture | Bot: n, on / back / other % | User: n, on / back / other % |
|---|---|---|
| on the ring's next floor only | 186: 90 / 8 / 2 | 114: 95 / 5 / 0 |
| **on the floor behind only** | 61: **2 / 92** / 7 | 36: **61 / 31** / 8 |
| **on neither** | 117: **34 / 22 / 44** | 52: **79 / 10 / 12** |

- **What it gives the bot:** going on finds 2.55 mobs and 40.4 casts a minute until it leaves again [38.7-42.0]; going back 1.38 and 28.2 [24.7-31.6]. The situations differ: no proof of cause.
- **The cause is a rule, not poor sight:** an unseen floor is not considered while any mob is seen elsewhere (V3's two tiers; 77 % of the leavings). The bot also drops 47 -> ground 23 times an hour (the user 6), past floor 50.
- Re-weighted to the user's choices the bot's own results give +2.9 casts a minute on H3 [1.3, 4.8]: a ceiling, no forecast. The agent's guess: +1 to +2 (3 to 5 %).
- From landing to the first cast 0.52 s, the user 0.24 and 0.33 (before MV-4f). Casts a minute with 1 / 2 / 3 or more mobs in reach: bot 52-55 / 65-70 / 65-71, user 58-59 / 71-77 / 76-80.
- Against the idea: in the hunt with the stronger claw (`20261228_224013_card_hunt_1`, disturbed, its own column) going back was not worse, 37.0 against 33.6 (n 33 and 68).
- Nobody else shows on the map in any of them. The user walks the ring in opposite directions on the two days. By eye: 17 moments on picture sheets, the floor right in 17, the mobs in 15; arrivals not checked.
- Found: the bot's memory holds up to 41 mobs (median 14) on a map that holds 16: probably one mob under several ids; not looked into.

**From the session "Murky swamp bot likeness simulations" (2026-12-28, its message; `F:\dev\maple-corpus\work\sim\likeness_swamp`; code as bace2dca's, Steel Titans, 40 hunts of 996 s, seeds 1-40; not checked by the manager):**
- **A hard ring - only its own floor or the ring's next one: EXP +2.4 % [+0.2, +4.6]**, casts an hour +1.6 % (+-2.0), touches +2.4 % (+-4.2), time between floors -20 %, visits without a kill 12.9 -> 6.9 %, straight back 26.6 -> 4.8 %. One of four comparisons with one base: not proven.
- Likeness 0 is worse than 1: EXP -5.1 % (+-2.1), touches -12.9 % (+-5.5); in the choice of a place alone -6.1 % (+-2.4). The human habits do not cost the EXP.
- The user in the simulator 58,474 EXP an hour and 0.18 touches a kill, the bot 48,812 and 0.403. Live, by another rule for "a mob to shoot": the time with one about +4,200 EXP an hour, the shots about +4,600 (the same five recordings as here: no independent proof).

**STEP 5, THE TEST IN THE SIMULATOR, READ (2026-12-29, the manager): the path is worth about 3 % EXP.** The Swamp, 600 s, Steel Titans, code bace2dca, NEW seeds 41-78: 38 pairs of the 40 planned (stopped for the user's live hunt).

| Against the bot as it is, +- = 95 % | The user's odds (soft ring) | Only its own floor or the ring's next (hard ring) |
|---|---|---|
| EXP an hour (48,816) | +1.7 % +-1.7 | **+2.9 % +-2.0** |
| Kills an hour | +2.3 % +-1.9 | +3.7 % +-2.2 |
| Casts a minute (38.7) | +1.8 % +-1.7 | +2.0 % +-1.8 |
| Hits a minute | +7.1 % +-6.6 | +0.7 % +-5.7 |
| Touches a kill | +4.9 % +-7.6 | -2.9 % +-7.0 |
| Straight back to the floor just left (19.9 %) | -9.5 points | -17.4 points |
| Time between floors | -12 % | -18 % |
| Mobs found on arrival, raised floors (2.36) | +7 % | +19 % |

The hard ring's gain stands on two sets of seeds (1-40: +2.4 % [+0.2, +4.6], the other session's). Both are written for this one map (stop rule M2): what may be BUILT is the general rule - unseen floors compete with seen ones, a small preference for
the floor longest unseen - and it must hold on Line 1 too, where one list of seen and believed places had lost kills. Runs: `...\movement-plan\paths\runs\s2_{base,ring,hard}_swamp.jsonl`; `prun2.py`; `sides\`.

## Thrown off the platforms (the user, 2026-12-28: "The bot is getting thrown off platforms way more than me")
Measured by the session "Murky swamp bot likeness simulations" on stored runs, its message; not checked by the manager. Thrown off = after a hit the first stand is on another ground, 30 px or more lower.
- **Live, H7 + H4 + H3 (90 min) against CF + K3 (49 min): 34 an hour [25-42] (n 51) against 7.3 [2-13] (n 6).** Two causes: more hits on raised floors, 205 an hour against 102, and more of those throw off, 17 % against 7 % (the user's share rests on 6 falls).
- The simulator, seeds 1-40: 46.6 an hour [43-50] (n 516); the user's one hunt there 18 (n 5), with the same share a hit (18 and 20 %): there it is the number of hits alone.
- **Cost:** against a hit that throws nobody off, same floor, -25 EXP within 60 s [-41, -12]: about 850 EXP an hour at the live rate, about 670 to be had at the user's rate (1.5 % of the bot's EXP). Small in EXP, plain to see.
- **Floor 43, the top one, has half of the falls** (241 of 482): 44 % of the hits there throw off, 10 to 21 % on the others.
- Nothing is built on it. Not known: where on floor 43 the bot stands when it is hit, and where the user stands. Scripts: `F:\dev\maple-corpus\work\sim\likeness_swamp\thrown.py`, `thrown_cost.py`.

## The time to clear a platform (asked by the user of the same session, 2026-12-28; its message, not checked by the manager)
- **Live, the same recordings, from the landing until no live mob of that floor is in the picture, median s, bot / user:** 1 mob at arrival 3.0 / 2.6, 2 mobs 6.2 / 5.0, 3 mobs 8.9 / 7.3, 4 or more 12.6 / 11.5 (n 419 / 233 visits;
  for 1 and 2 mobs the intervals are apart). Seconds on the platform a kill 3.11 [2.99-3.23] / 2.62 [2.50-2.74]. Casts a kill the same (2.35 / 2.31), so is the share cleared (83 %): the bot is slower, not worse. The first shot after a landing
  0.51 / 0.28 s. Hunts from before MV-4f.
- **The ground floor is left too early (the simulator, true counts, visits that began with 4 mobs or more):** the bot (20 hunts, n 286) finds 8.9, stays 15.7 s, kills 6.7, leaves 4.65 alive; the user (ONE hunt, n 11) finds 9.0, stays 28.4 s,
  kills 11.9, leaves 2.2. On the raised floors both clear 74 %. The session's guess, not tested: the rest of the wide floor is out of the picture, so by the two tiers a mob SEEN on another floor beats those KNOWN on our own - the same rule
  as behind the turning back. The ring's test does not try this: it changes only where to go once the bot leaves.
- Raised floors, the bot's visits of 4 or more that were not cleared (n 85): 44 % ended within about a second of a hit; the user's 0 of 6.
- Scripts: `likeness_swamp\clear_live.py`, `clear_sim.py`, `clear_left.py`, `clear_lib.py`.
- **Where the seconds go on the raised floors (the same session, 2026-12-29, the saved live hunts, from before MV-4f):** seconds on the floor a kill 3.77 for the bot (401 visits, 854 kills), 2.84 for the user (203, 590): +0.93 [0.69, 1.16].
  Of it: from the last shot until off the floor +0.29 [0.16, 0.44], from the landing to the first shot +0.23 [0.13, 0.33], gaps with a hit in them +0.12, swings +0.11, gaps with a mob ahead +0.08, with one only behind +0.07, with none
  in reach +0.02 (chance). MV-4f works on the first shot; nothing works on the leaving. Script: `likeness_swamp\small.py`.
- Its test of `finish` (stay while a known mob is on our floor) and `nofall` was stopped at 21 of 80 runs for the user's hunt; its half-done figures are not to be used.
