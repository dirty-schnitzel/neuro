# The "careful" recording against the normal play, and the bot's own hits (2026-12-27)

Asked by the user, 2026-12-27: "Analyze the recording and find behaviors we can easily add to movement in order to increase carefulness and reduce
damage"; their examples: waiting on a rope under a Ligator, jumping to the apparently safest spot and holding it, watching where they land.
**CF** = `20261226_233516_card#0`, The Murky Swamp II, Beeperz, 21.8 min, label `careful` (added to the filed stay on the user's word). **K3** =
`20261222_205124_card#0`, the same map and character, normal play. One recording a side. Four measurements by agents; the tables, the pictures and how to load
CF: `F:\dev\maple-corpus\work\movement-plan\careful\` (`BRIEF.md`, `READY.md`); the scripts `tools/brain/cf_*.py`. Nothing in `neuro/` was changed.

## CF against K3 (90 % intervals, 60 s pieces)
Hits an hour 180 -> 111 (-69 [-115, -25]; n 85 / 39); a kill 0.150 -> 0.103; HP lost an hour 28,500 -> 16,500; kills a minute 20.0 -> 18.0; EXP a minute 976 ->
881 (-95 [-153, -34]). The map held no fewer mobs (15.1 / 16.4). Hits an hour by situation (by eye, all 124): landing from another floor 45 -> 17, standing 21 ->
3, a rope with a mob at the top 25 -> 14, the travelling jump-shot 57 -> 34, in place 19 -> 14; a hop without a shot 2 -> 14.

## The rope: real, and it worked
- A body over the exit: touched at the exit 6 of 27 climbs on CF, 19 of 25 on K3 (p 0.0002); no body there: 0 of 76. CF waited in 24 of the 27, K3 in 3 of 25.
- They stop 78 / 91 / 134 px under the top (p10 / p50 / p90; touches begin at 42-53 px), 0.42 / 1.65 / 4.11 s, creeping up in 1-5 stops, and go when the mob has begun
  to walk away (21 of 26), before the exit is free. 11 leaps off, then up again 2-5 s later; none touched.
- **The rule:** hold at about 80 px under the top while a live body, walked on at its speed and turned at its floor's end, will be within 20 px of the rope between our
  feet passing 52 px under the top and the exit + 0.3 s; asked at every look, committed under 55 px. Played on the real tracks: contacts 27 -> 6 on CF (the user 11), 25
  -> 2 on K3; waiting 7.2 / 5.7 % of play (the user on CF 59 s, the rule 90 s). d = 10: 8 / 6 contacts, 6.0 / 4.8 %. Going on regardless after 3 s leaves 15 of K3's
  25, after 8 s 4: at the cap, leap off, never up.

## The landing: only half there
- Through the air 7 of 33 (CF) and 21 of 70 (K3) touched, no proven difference; **down a rope 0 of 18**, about 1.6 s dearer. A mob on the landing: a pause at the edge
  on CF (4 of 7 over 1 s; K3 1 of 10), and three of the four then jumped onto it. No steering in the air.
- Part of CF's gain is its route: from floor 43 mostly to 37, on K3 mostly to 47, the dead end where Ligators collect.
- From floors 47, 37, 50 and 96 the landing is under the picture at the take-off (59 of 62). Where it is in view a forecast rule stops 4 of 4 and 8 of 10 of the touched ways and
  0-1 clean ones, but waiting leaves contact in 2 of 5 and 4 of 9, and another take-off point is free in 1 of 5 and 4-5 of 9.
- **A mob's place foretold by its speed:** good for about 0.6 s (within 40 px: Ligator 88 %, Jr. Necki 77 %), at 1.0 s 72 / 61 %. "Stays where it is" at 0.6 s: 53 / 42 %.

## The spot and the shot
- No "safest spot": the place taken is the nearest one at working distance (about 220 px from the nearest mob; percentile 0.74-0.76 of the floor's places); the distance
  from mobs, mobs on one side and the back to an end foretell nothing. The first stand is held longer (2.90 -> 3.76 s). Hits a minute: in a stand 0.87 / 0.70, elsewhere on the floor
  4.43 / 3.53.
- **The shot is the clear difference:** jump-shots in place 28 -> 44 % of casts, travelling 38 -> 26 %, in the same situations (-19 points [-23, -15] by a model fitted on K3).
- A travelling shot landing (forecast) under 30 px from a surviving mob: hit in 18 of 52 (K3), 8 of 22 (CF); at 30-60 px 0 of 32 and 0 of 18 (on the bot's hunts, K1 and N5
  pooled 4 of 52). None under 30 px would save about 16 % of all hits, for 4.1 / 2.5 % of the casts.
- Holding has no visible cost in EXP; the trips and ropes have (about -28 of the -95). About -80 cannot be assigned cleanly.

## The bot's own hits (its live hunts of 2026-12-26, all by eye; hits an hour)
| | bot, Line 1 | user K1 | bot, HHG2 | user N5 |
|---|---|---|---|---|
| all (n) | 51 (17) | 65 (27) | **140 (35)** | 75 (12) |
| landing from another floor | **21** | 19 | 8 | 12 |
| a rope, a mob at the top + the first second out | 9 | 27 | 20 | 0 |
| travelling jump-shot | 6 | 5 | **68** | 31 |
| standing | 6 | 2 | 24 | 6 |
| jump, the head into a mob on the floor above | 6 | 10 | 0 | 0 |

- HHG2: 23.5 % of its travelling shots are forecast to land under 30 px from a surviving mob (N5 13.1, K3 14, CF 13; Line 1 4.7). Of 49 that really did: 17 priced as a
  touch and taken anyway, 15 the mob moved (the choice is made about 1.0 s before the landing, the price looks at the mob's PRESENT body), 8 both off, 5 the blows wrong.
- With a mob at the exit it is hit in 6 of 17 rope exits, without in 2 of 101. The Mover never sees mobs. No bot hunt on the Swamp exists.
- **MV-4's touch price, tested alone** (today's code, one-floor arena, 12 seeds of 300 s, tau 2.95; `careful\bot\arena.txt`), 1.38 s against 4.8 s: touches a kill 0.939 against
  0.667 (JenkinsJob2), 0.234 / 0.193 (the reference), 0.228 / 0.186 (the final state); kills a minute 14.3 / 15.1, 36.5 / 36.9, 37.4 / 39.4. MV-4's row compared the whole build with the
  old one (0.909 against 0.981): the new shot habit lowered the touches, the lower price gave them back.
- **The live log misses hits:** 6 of Line 1's 17 came in the same reading as the pet's potion, so HP rose (`runtime/hits.py` sees only falls).
- `obs.mobs` and `track.mobs` in ticks.jsonl come from two trackers with different ids: never join them by id.
