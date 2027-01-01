# Maps and EXP: where to farm, and why real players make more than the bot

Started 2026-12-30, state of 2027-01-02. Two questions, for the assassin Beeperz (level 39, going to 50):
1. **Which map at which level**, for the user playing and for the bot?
2. **Why do real assassins make more EXP an hour than our bot**, and what closes the gap?

The repairs of the bot and the simulator that came out of it are rows in `docs/refinement.md`, "What is open". This file holds the map numbers, the sources and what to research next.

**The character now (the user, 2027-01-02):** level 39, LUK 172, DEX 35, Critical Throw 6, Claw Mastery 20, Dark Guardian, Wolbi. **How the user farms:** a busy channel, one floor of their own, others clear the rest. On Forgotten Entrance II in the simulator they saw too few mobs: that world has no other players.

## For the next session
1. **One live hunt of 20 minutes on The Burnt Land I,** a busy channel, only the big bottom floor (52) marked. Foretold: 92-106K with others clearing the rest, far less when nobody does. It tests both the bot's map and the way other players are simulated. The four hunts there on 2026-12-30 (15-44K, under 3 minutes each, other floors marked, the day of the late looks) say nothing about it.
2. **Portals inside a map** (not built, 2027-01-02) need a plan of their own. Helpful first, asked for on 2027-01-01, not in yet: about 3 minutes on Monkey Forest II, the tree hole used some 10 times, Up pressed from different distances and again straight after coming out (how near, how long, is there a wait).
3. **How fast do others clear a floor?** The simulated numbers hang on it (below). From recordings on busy maps: the life of the mobs that others killed.
4. **Forest Up North IX:** a few minutes recorded (not in yet), the mobs on the map counted. The capacity formula says 6, the real EXP needs about 12 to 16.
5. Read mcwo.app again. On 2027-01-02 its newest run was still of 2026-12-30: the same data as the day before.

## Where to farm (today's answer)
| Level | The user (one floor, a busy channel) | The bot |
|---|---|---|
| 39 | Forgotten Entrance II, the bottom floor; if it is taken, Forgotten Entrance III, the bottom floor | The Burnt Land I, the bottom floor (52), to be proven live; whole map on an empty channel: West Rocky Mountain IV or Monkey Forest I |
| 40-46 | Forgotten Entrance II; Monkey Forest I for more mesos | the same, and Forgotten Entrance III's bottom floor (82) |
| 47-53 | Primeval Forest II (161K at 50, 16 players, flyers), The End of Fleeting Light (163K at 50, 12 players); not simulated | Monkey Forest I, Forgotten Entrance II, The Burnt Land V |

**Not for the bot:** Monkey Forest II's whole map until portals exist (it stands still on the bottom floor after 20 to 30 s).
**Excavation Site III** can end a hunt early: the rope fault in `docs/refinement.md`.

## The numbers at level 39, thousand EXP an hour
- **Real** = solo assassins on mcwo.app asked for level 39 (36 to 42), the median; in brackets how many players and their levels. Whether others were on their map is not told ("solo" = no party).
- **Bot** = simulated with today's character, 600 s a run, the idle time counted. **Whole map** = nobody else there, 4 runs (Forgotten Entrance II: 8). **One floor** = only the floor with the most spawn points, the mobs of all other floors dying 2-10 s (the user's figure for a busy farming map) or 15-45 s (near what fitted one live hunt on Ant Tunnel IV) after their birth; 3 runs each (Forgotten Entrance II at 2-10 s: 8).

| Map (the floor) | Real (players; levels) | Real, mesos | Bot, whole map, alone | Bot, one floor, 2-10 s | 15-45 s | Hits a minute, 2-10 s |
|---|---|---|---|---|---|---|
| Forgotten Entrance I | 126 (3; all 41) | 68 | 51 | no large floor | - | - |
| Forgotten Entrance II (74) | 122 (9; 40-42) | 65 | 72 | 95 | 78 | 11.7 |
| Monkey Forest I (182) | 116 (9; 40-42) | 72 | 76 | 94, one run of 3 out of HP potions | 93 | 15.5 |
| Forgotten Entrance III (82) | 111 (7; 39-41) | 55 | 52 (at 40) | **106** | **93** | 7.6 |
| Monkey Forest II (146) | 109 (4; 40-42) | - | 3 (at 40) | 77, all out of HP potions | 63 | 16.4 |
| Lorang Lorang (373) | 106 (8; 38-42) | 57 | 54 (at 40) | 87, all out of HP potions | 85 | 18.5 |
| The Burnt Land V (47) | 96 (9; 37-42) | 61 | 71 | 94 | 57 | 7.5 |
| Ant Tunnel (which of the client's maps is not known) | 95 (7; 37-42) | 76 | Ant Tunnel I 66, II 63 | - | - | - |
| Monkey Swamp I (146) | 94 (10; 38-42) | 49 | 66 | 72 | 61 | 11.5 |
| Forest Up North IX | 94 (4; 37-39) | 60 | 57 (at 40) | - | - | - |
| The Burnt Land II (29) | 88 (19; 36-42) | 54 | 73 | 90 | 51 | 4.0 |
| Another Path | 87 (10; 39-42) | 49 | 57 | - | - | - |
| The Burnt Land III | 86 (9; 37-42) | 49 | - | - | - | - |
| The Burnt Land I (52) | 85 (4; 37-42) | 43 | 72 | **106** | **92** | 5.8 |
| West Rocky Mountain IV (80) | 83 (7; 39-42) | 53 | 77 | 89 | 59 | 2.5 |
| Excavation Site III | 82 (9; 36-41) | 43 | 71 (at 37) | - | - | - |
| The Murky Swamp I | 77 (5; 36-40) | 46 | 69 (at 37) | - | - | - |
| The Murky Swamp II | 69 (6; 36-40) | 46 | 64 | - | - | - |

- **Players of level 40 and lower alone:** Forgotten Entrance II 124 (3, all 40), Forgotten Entrance III 111 (5), The Burnt Land V 94 (4), Monkey Swamp I 92 (4), The Burnt Land II 84 (12), The Burnt Land I 80 (3).
- **Real, asked for 42 / 44:** Forgotten Entrance II 122 (17) / 122 (21), Monkey Forest II 117 (15) / 121 (16), Monkey Forest I 116 (12) / 116 (16), Lorang Lorang 110 (14) / 114 (20), Forgotten Entrance III 103 (13) / 104 (10), The Burnt Land V 103 (14) / 101 (19), The Burnt Land II 95 (20) / 100 (17).
- **Live, The Murky Swamp II, whole map, levels 38-39:** 58.1K over 407 minutes, 9 hunts of 20 minutes and more, 54.6 to 62.2K. The simulator: 64.4K, 11 % too high (the live hunts hold rests and other players).

## The numbers at 45 and 50, thousand EXP an hour
Read 2027-01-01. Bot = the whole map, nobody else there, 3 runs each, another character: Blood Avarice (29 attack), 38 DEX of his own points, the rest LUK, Critical Throw 3 a level from 38, Haste from 48.

| Map | 45 real / bot | 50 real / bot |
|---|---|---|
| Forgotten Entrance II | 123 (22) / 83 | 133 (13) / 87 |
| Monkey Forest I | 120 (18) / 89 | 133 (16) / 87 |
| Forgotten Entrance III | 105 (10) / 55 | 127 (7) / 51 |
| Lorang Lorang | 113 (21) / 52 | 127 (15) / 49 |
| Monkey Forest II | 123 (17) / 3 | 125 (17) / 3 |
| The Burnt Land V | 102 (22) / 82 | 109 (19) / 89 |
| The Burnt Land II | 101 (14) / 80 | 113 (5) / 81 |
| Monkey Swamp I | 101 (22) / 79 | 110 (14) / 84 |
| Forest Up North IX | 100 (3) / 59 | - / 60 |

## Why the gap (they overlap)
| Cause | Worth | How sure |
|---|---|---|
| Others clear the other floors, so ours refills: our whole-map numbers have nobody else | one floor beside fast others against the whole map alone: Forgotten Entrance II +32 %, III about double, Monkey Forest I +24 %, The Burnt Land I +47 %, II +24 %, V +32 %. Beside slow others: Forgotten Entrance II +7 %, Monkey Forest I +24 %, The Burnt Land I +28 %, The Burnt Land II and V 20-30 % LESS | simulated. That it happens to us is supported live: one floor of Excavation Site III (33) made 72.5K and 74.0K (15.7 and 8.1 minutes, 2026-12-31); simulated 3-7K with nobody else, 58K beside slow others, 87K beside fast ones (3 runs each). That the real players had company is a guess |
| What is then left at level 39 | Forgotten Entrance II 27K, Monkey Forest I 22K, Lorang Lorang 19K; Forgotten Entrance III 5K, The Burnt Land V 2K, none on The Burnt Land I and II | simulated against real; the real players are up to 3 levels higher, gear unknown |
| Portals inside a map: neither the bot nor the simulator knows them | whole map: Monkey Forest II 3 -> 73-91K, Forgotten Entrance III 52 -> 72-90K; nothing for a bot that holds one floor | clear |
| More weapon attack (+10) | 0 to +14 % by map | the effect is clear; the real players' gear is unknown |
| Being hit: on the maps with Lupins 12 to 18 hits a minute on one floor | not measured; the HP potions run out within 7.5 to 9 minutes on Monkey Forest II and Lorang Lorang | simulated |
| Forest Up North IX's 6 mobs | up to +26K there | medium |
| Small steps at a rope's top | about +11K on Lorang Lorang, whole map | clear |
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
Scripts, settings and mcwo.app's answers: `F:\dev\maple-corpus\work\sim\exp_gap_2027-01\`. Results: `maps37_lv37`, `lv44_fe2_burnt1`, `lv40_50_real`, `lv39_profile`, `onefloor_lv39` beside it, each a `runs.jsonl` (`others_probe\fe*.jsonl`: Forgotten Entrance II); mcwo.app's answers of 2027-01-02: `mcwo\2027-01-02\`.
- `lv39.py`: the whole map with today's profile. `onefloor.py`: one floor held, others clear the rest (`exc3_floor.py`: Excavation Site III as in the live hunts). Both ready to run: a process a run, a time limit, they wait for a live hunt. `bigfloors.py`: a map's largest floors. `real_table.py`: mcwo.app's answers with the players' levels. `live_hunts.py`: every live hunt with its map, marks and EXP.
- `lv4050.py`: a batch over maps and levels. `setting(map, level, seed)` is the character. It waits for a live hunt to end and stops itself when a run hangs. The scripts import each other and hold absolute paths of a temporary folder: correct these first.
- `screen.py`: every map of the client by EXP a throw, without a hunt. `hits.py`: throws to kill. `route.py`: the way between two maps, by portals.
- `goodmaps\`, `badmaps\`: the two studies of the gap, with the portal patch.

**Mind these, each cost us a wrong answer:**
- **Count the idle time.** The simulator's EXP an hour leaves out every 8 s without a key; the true figure is `EXP an hour x hours x 3600 / seconds`. Monkey Forest II showed 57K and made 3K.
- **EXP a throw does not rank maps.** It put the Ant Tunnels first and they came out below the Swamp: walking decides.
- **Look at the level behind a real number.** "Level 39" on mcwo.app means 36 to 42, and on Forgotten Entrance II and the Monkey Forests all were 40 or higher.
- **Give every run a time limit:** Ant Tunnel Park, seeds 3 and 8 at level 37, never ended.
- Mobs' own attacks (Lupins, for one) are not in the simulator, so those maps look a little better than they are.
- **"Alone on the whole map" and "one floor beside others" rank the maps differently.** Say which one a number is. More than six players raise a map's capacity (`docs/game_rules.md` E2): not in the one-floor numbers.
