# Maps and EXP: where to farm, and why real players make more than the bot

Started 2026-12-30, state of 2027-01-01. Two questions, for the assassin Beeperz (level 38, going to 50):
1. **Which map at which level**, for the user playing and for the bot?
2. **Why do real assassins make more EXP an hour than our bot**, and what closes the gap?

The repairs of the bot and the simulator that came out of it are rows in `docs/refinement.md`, "What is open". This file holds the map numbers, the sources and what to research next.

## For the next session
1. **Ask the user what they saw** in the simulator on Forgotten Entrance II (2027-01-01, level 39). The play itself is of no use: `20270101_201414_Beeperz_10006050.jsonl` is 2.8 hours long, but holds 7 kills in its first minute and then an open window. A comparison with the bot needs a new play of about 10 minutes.
2. **Portals inside a map** are the largest known cause, and the user confirmed they work (`docs/game_rules.md` A10). They need a plan of their own. Helpful first: about 3 minutes recorded on Monkey Forest II, the tree hole used some 10 times, Up pressed from different distances and again straight after coming out (how near, how long, is there a wait). Asked for on 2027-01-01, not in yet.
3. **Do other players raise our EXP?** One live hunt on a busy Monkey Forest I or Forgotten Entrance III, the bot kept on the longest floor by marks. The simulator has no other players and cannot settle it.
4. **Forest Up North IX:** a few minutes recorded, the mobs on the map counted. The capacity formula says 6, the real EXP needs about 12 to 16.
5. **Once portals are built:** run the table below again. Forgotten Entrance II, Monkey Forest I and Ant Tunnel Park have portals too, so their numbers should change as well.
6. Read mcwo.app again for the user's level: its numbers grow every day.

## Where to farm (today's answer)
| Level | The user | The bot |
|---|---|---|
| 37-39 | The Burnt Land V (EXP, mesos, Wolbi and Kumbi) or The Burnt Land II (the best supported) | The Burnt Land V |
| 40-46 | Forgotten Entrance II; Monkey Forest I for more mesos | Monkey Forest I, Forgotten Entrance II, The Burnt Land V |
| 47-53 | Primeval Forest II (161K at 50, 16 players, flyers), The End of Fleeting Light (163K at 50, 12 players); not simulated | the same three as above |

**Not for the bot until portals exist:** Monkey Forest II (it stands still on the bottom floor after 20 to 30 s).
**Excavation Site III** can end a hunt early: the rope fault in `docs/refinement.md`.

## The numbers, thousand EXP an hour
Real = solo assassins on mcwo.app, the median, levels within 3, in brackets how many players; read 2027-01-01. Bot = simulated, 600 s a run, the idle time counted; 8 runs a map at 37, 3 at 40 / 45 / 50. "-" = no number.

| Map | 37 real / bot | 40 real / bot | 45 real / bot | 50 real / bot | Mesos, real, at 40 or 45 |
|---|---|---|---|---|---|
| Forgotten Entrance II | 118 (4, all level 40) / 63 | 123 (14) / 76 | 123 (22) / 83 | 133 (13) / 87 | 61-65 |
| Monkey Forest I | 114 (4, all level 40) / 67 | 116 (9) / 79 | 120 (18) / 89 | 133 (16) / 87 | 69-72 |
| Forgotten Entrance III | 113 (4, all level 40) / 45 | 106 (8) / 52 | 105 (10) / 55 | 127 (7) / 51 | 54-55 |
| Lorang Lorang | 105 (3) / 50 | 106 (8) / 54 | 113 (21) / 52 | 127 (15) / 49 | 57-71 |
| Monkey Forest II | - / 4 | 109 (7) / 3 | 123 (17) / 3 | 125 (17) / 3 | 58-70 |
| The Burnt Land V | 94 (8) / 67 | 96 (10) / 72 | 102 (22) / 82 | 109 (19) / 89 | 61 |
| The Burnt Land II | 85 (15) / - | 89 (20) / 73 | 101 (14) / 80 | 113 (5) / 81 | 59-62 |
| Monkey Swamp I | 84 (6) / 64 | 96 (12) / 70 | 101 (22) / 79 | 110 (14) / 84 | 49-60 |
| Forest Up North IX | 89 (4) / 47 | 94 (5) / 57 | 100 (3) / 59 | - / 60 | 58-60 |
| The Burnt Land III | 80 (9) / 66 | 83 (10) / - | 95 (7) / - | 102 (3) / - | 46-49 |
| The Burnt Land I | 80 (4) / 71 | 85 (4) / - | 105 (3) / - | - | 43 |
| Excavation Site III | 78 (10) / 71 | 80 (8) / - | - | 87 (3) / - | 43 |
| The Murky Swamp I | 77 (6) / 69 | 80 (4) / - | - | 93 (4) / - | 46 |
| The Murky Swamp II | 69 (6) / 61 | 69 (4) / - | - | - | 46 |
| Deep Ant Tunnel I | 64 (6) / 57 | - | - | - | - |

Simulated at 37 and lower than the Swamp, no real number at that level: Ant Tunnel II 59, Ant Tunnel III 51, Ant Tunnel Park 44, The Cave of Evil Eye III 49, Forgotten Entrance I 34, Dangerous Valley 25.

**The characters simulated:** 37 = Dark Guardian, LUK 162, Claw Mastery 20, no Critical Throw. 40 / 45 / 50 = Blood Avarice (29 attack), 38 DEX of his own points, the rest LUK, Critical Throw 3 a level from 38, Haste from 48; clothes and Wolbi as in the profile. Different builds: do not read 37 -> 40 as the effect of levels alone.
**Live, to compare:** the bot on The Murky Swamp II 59-60K, on Excavation Site III 71K.

## Why the gap (found 2027-01-01; they overlap)
| Cause | Worth | How sure |
|---|---|---|
| Portals inside a map: neither the bot nor the simulator knows them | Monkey Forest II 3 -> 73-91K, Forgotten Entrance III 52 -> 72-90K | clear |
| Nobody in reach 37-51 % of the time: a floor runs dry when we are alone, others' kills refill it | +10 to +20 %; about double on Forgotten Entrance III and Lorang Lorang when holding one floor | the effect is clear in a scratch test; that the real players had company is a guess |
| More weapon attack (+10) | 0 to +14 % by map | the effect is clear; the real players' gear is unknown |
| Forest Up North IX's 6 mobs | up to +26K there | medium |
| Small steps at a rope's top | about +11K on Lorang Lorang | clear |
| The bot's human-like delays | +3 to +8 % | small, and on purpose |

**The bot's hands are not the cause:** on the same settings the user makes 58.5K and the bot 54.7K (The Murky Swamp II), 56.1K and 54.1K (Ant Tunnel IV). The user is hit less than half as often on the Swamp.

## Throws to kill
- Lucky Seven 20, Claw Mastery 20, Wolbi. **Level 37:** Jr. Necki and the Ant Tunnel's mushrooms 1; Ligator, Fire Boar and Dark Axe Stump 2; Curse Eye 2.2; Lupin 3.0; Glowshroom 3.3; Lorang 3.5; Raffle 4.5.
- **Misses:** at 37 half or more of the stars miss Zombie Lupin, Golden Stirge, Aqumander and Copper Drake. From 38 none misses a Glowshroom.
- **Glowshroom in 2 throws,** Critical Throw first: with Dark Guardian 56 % of the time at level 46 and 91 % at 54; with a 29-attack Avarice 58 % at 44 and 92 % at 50.
- **An Avarice needs 40 DEX:** he has 37 with the boots, so 3 points.

## Loot the players confirmed (freemarketclassic.com, votes of about 2026-11-10)
- **Wolbi:** Fire Boar. **Kumbi:** Lupin. So The Burnt Land IV and V have both.
- **Claw Attack Scroll 60 %:** Green Mushroom, disputed (19 for, 11 against). **Blood Avarice:** Raffle, a single report.
- Level 40 thief clothes: Fire Boar (Red Pilfer, Red Shadow), Curse Eye (Green Pilfer), Ligator (Khaki Shadow).
- Classic's real drop rates are not published anywhere; the percentages on these sites are v83's.

## Sources, best first
1. **mcwo.app**: real 15-minute runs from a free overlay, by map, path and level, with mesos read from the inventory. Use the page's own request, few at a time: `https://mcwo.app/api/stats?class=Thief&path=Night Lord&level=40&party=solo` ("Night Lord" = assassin). It gives `exp_hr`, `exp_hr_low` / `_high`, `mesos_hr`, `players`, `runs`, `by_level`, `by_party`; `widened` = players from a wider range of levels. The code is MIT; no terms were found for the data: ask its author before it goes into the paper. It leans a little high: 15 s without EXP ends a run, and players choose to share. Gear is not told.
2. **meowdb.com** (`docs/meowdb.md`): maps, mobs, routes, logged EXP by class. The "EXP /hr" on a map's page is a calculator's estimate, not play. Its drop lists load by script only.
3. **The client's files** (`assets/mcw`): portals, mobs, spawn points, skills.
4. Sites that sell mesos (u4n, iggm, fullboosts): do not use their numbers.

## Running it again
Scripts, settings and mcwo.app's answers: `F:\dev\maple-corpus\work\sim\exp_gap_2027-01\`. Results: `maps37_lv37`, `lv44_fe2_burnt1`, `lv40_50_real` beside it, each a `runs.jsonl`.
- `lv4050.py`: a batch over maps and levels. `setting(map, level, seed)` is the character. It waits for a live hunt to end and stops itself when a run hangs. The scripts import each other and hold absolute paths of a temporary folder: correct these first.
- `screen.py`: every map of the client by EXP a throw, without a hunt. `hits.py`: throws to kill. `route.py`: the way between two maps, by portals.
- `goodmaps\`, `badmaps\`: the two studies of the gap, with the portal patch.

**Mind these, each cost us a wrong answer:**
- **Count the idle time.** The simulator's EXP an hour leaves out every 8 s without a key; the true figure is `EXP an hour x hours x 3600 / seconds`. Monkey Forest II showed 57K and made 3K.
- **EXP a throw does not rank maps.** It put the Ant Tunnels first and they came out below the Swamp: walking decides.
- **Look at the level behind a real number.** "Level 37" on mcwo.app means 34 to 40, and on the harder maps all were 40.
- **Give every run a time limit:** Ant Tunnel Park, seeds 3 and 8 at level 37, never ended.
- Mobs' own attacks (Lupins, for one) are not in the simulator, so those maps look a little better than they are.
