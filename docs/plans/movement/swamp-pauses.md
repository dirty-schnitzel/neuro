# The bot's pauses against the user's on The Murky Swamp II (2026-12-28)

The user's finding, measured: the bot "stops to think" after a hit, at a rope's top, after a landing, and shoots a little late. One agent (Opus), the manager's; its report, shortened by the manager, the tables
as given. The manager computed the simulator's EXP and hits again from the stored runs: the same. H7 = `20261227_144410_card_hunt_7`, H4 = `20261227_171931_card_hunt_4` (rests cut out), H3 =
`20261227_235214_card_hunt_3`; CF the user's careful, K3 their normal recording. +- and [ ] = 95 %; * = the interval leaves out 0.

**The answer: real, but a small part of the EXP gap: about 30 % of it against CF, 12 % against K3 (point estimates).**
1. After a hit: hardly. The next attack comes as soon as the user's (mean 0.75 s; 0.70, 0.74). The bot stands visibly still a little more often and presses fewer keys (4.8-5.4 in 2 s; CF 6.1, K3 7.7). What costs EXP is being hit twice as often.
2. At a rope's top: YES, the clearest: 0.55 s to the first attack (median) against 0.22 and 0.25.
3. After landing on another floor: not shown (0.45 s between CF's 0.30 and K3's 0.56).
4. Shots slightly late: YES, mostly when the next one needs a turn (0.41 s against 0.18 and 0.20), plus rare holds.

## The moments: seconds to the next attack with a mob to shoot, median (mean, waits cut at 3 s), n
| Moment | Bot, 3 hunts | H3 | CF | K3 |
|---|---|---|---|---|
| Hit, all | 0.64 (0.77), 358 | 0.65 (0.75), 101 | 0.58 (0.70), 34 | 0.54 (0.74), 73 |
| Rope's top | 0.54 (0.67), 207 | 0.55 (0.68), 47 | 0.22 (0.51), 42 | 0.25 (0.40), 59 |
| Another floor | 0.45 (0.67), 118 | 0.45 (0.57), 34 | 0.30 (0.60), 27 | 0.56 (0.74), 48 |
| After a jump-shot | 0.32 (0.73), 2311 | 0.31, 609 | 0.23 (0.63), 606 | 0.25 (0.60), 784 |
| Swing's end | 0.24, 2724 | 0.24, 714 | 0.16, 792 | 0.20, 1134 |
| A mob comes into reach, on the ground | 0.50 (0.72), 144 | 0.54, 39 | 0.40 (0.65), 29 | 0.68 (1.00), 35 |
| In a run of casts, same side | 0.150, 1748 | 0.150, 455 | 0.113, 581 | 0.143, 786 |
| In a run of casts, after a turn | 0.40, 238 | 0.41, 74 | 0.18, 43 | 0.20, 127 |

- p10 / p90: rope's top bot 0.39 / 1.08, CF 0.08 / 1.39, K3 0.08 / 0.90; turn bot 0.22 / 0.57, CF 0.06 / 0.39, K3 0.09 / 0.36. The bot's fastest of 207 rope tops: 0.29 s.
- To a real surprise (a mob walks into reach) the bot is not slower than the user. It is slow only where a person sees the moment coming.
- Visible still stretches of 0.2 s or more: 6.8-7.2 a minute, CF 2.7, K3 4.5; at rope tops 1.1-1.3 against 0.14-0.19. This is what the user sees; in all about 1 s a minute.
- Swarmed (two or more mobs within about 100 px): no key down 0.12-0.19 s of the 2 s after a hit in the air, the user 0.03 / 0.06 (13 and 19 hits: the direction only).

## The budget, seconds a minute, and the EXP gap
| | H7 | H4 | H3 | CF | K3 |
|---|---|---|---|---|---|
| Swings | 21.7 | 21.6 | 22.8 | 25.4 | 27.7 |
| Walking, a mob to shoot / none | 9.3 / 9.9 | 9.7 / 9.0 | 10.8 / 9.4 | 6.5 / 8.7 | 8.2 / 7.4 |
| Ropes, moving / still | 6.3 / 2.5 | 6.1 / 3.7 | 5.5 / 1.6 | 6.1 / 1.8 | 4.7 / 0.2 |
| In the air, no swing | 4.9 | 4.8 | 4.4 | 7.5 | 7.1 |
| Standing | 4.0 | 3.8 | 4.0 | 2.8 | 3.2 |
| Buffs | 0.8 | 0.8 | 0.8 | 0.9 | 1.0 |
| Dead (no key, no swing, not in the air; overlaps the rows above) | 6.4 | 7.4 | 5.4 | 4.3 | 3.0 |

EXP an hour: H7 44,520 [41,100-47,700], H4 44,519, H3 47,300 [44,100-50,300], CF 52,678 [49,500-55,800], K3 58,547 [55,700-61,400]. No other player's share shows. EXP a cast alike (20.6-21.5); casts a minute 36.0 / 36.0 / 38.0
against 42.2 / 45.4. H3's gap by what lies between two casts, EXP an hour (the casts' part; EXP a cast makes up the rest, -1,190 / +1,470):

| Part | Against CF (gap 5,380) | Against K3 (gap 11,250) |
|---|---|---|
| Rope trips (the pause at the top, 300-450, is in it) | +610 [-3,020, +4,080] | +4,570 [+1,180, +7,720] |
| Drops and jumps to another floor | +1,980 [+530, +3,340] | +420 (chance) |
| Shots in a run (point 4) | +1,360 [+840, +1,890] | +900 [+350, +1,440] |
| Walking over 60 px, a mob there | +1,340 [+210, +2,630] | +1,050 (at the edge) |
| Being hit: more hits, not slower answers | +1,240 [+320, +2,380] | +1,060 (at the edge) |
| Nothing to shoot | -220 (chance) | +1,420 (chance) |
| Buffs and swing length | +270 (chance) | +350 (chance) |

Points 2 and 4 together: about 1,650 EXP against CF, 1,350 against K3; 1 and 3 as pauses about 0. **What is left is mostly not hesitation:** rope time, hits, walks, floor changes (that part not explained).

## The causes (movement-build at 1d2d1fb4)
- **Every shot not planned ahead gets a surprise's reaction:** `combat.py:1996` sets no anchor once the body is free; `motor.py:866` then draws 0.15 +- 0.03 s and a tail (`library.py:335`, a default, never fitted). 47 % of the live shots, 0.41 s median from the look to the key's effect.
- **Turns:** `combat.py:1982` puts off a turning shot chosen inside a swing; it is chosen anew after it and then gets that reaction. 11 % of the casts in a run, about 1.0 s a minute.
- **Rope's top:** no shot is on offer on the rope; the way cannot be left for about 3 looks (`mover.py:379`, `:854`, `OUT_S` 0.1 s); then the reaction.
- **Holds:** `_plant` (`combat.py:1879`) refuses a ground shot handed over in the air, about half of them. The bot holds about 1.4 casts a minute, the user 4.0-5.4.
- **After a hit** a shot already handed over is not planned again (the longest pause, H7 at 841.5 s, 0.77 s).

## Tried in the simulator (3f59cf4a, 600 s, 40 pairs, seeds 1-40 on the Swamp unless said; base = 1d2d1fb4, MV-4d's change f on)
It has the same pauses by the same reader: rope's top 0.57 (H3 0.55), turn 0.41 (0.41), run gap 0.17 (0.17), standing 4.3 (4.0), casts 38.2 a minute (38.0). Not after a landing on another floor (0.65 against 0.45): it cannot judge those.

| Change | EXP an hour | Casts a minute | Hits a minute | Touches a kill | Standing |
|---|---|---|---|---|---|
| Base | 47,900 | 38.2 | 4.68 | 0.41 | 4.39 s a minute |
| the turn planned in the swing | +0.9 +- 1.8 % | +1.3 % | +1.7 +- 6 % | +1.1 % | -10 % * |
| the first shot at a rope's top timed from the exit | +0.4 +- 1.7 % | +0.2 % | -2.2 +- 6 % | -2.1 % | -7 % * |
| a hold may start from the air | +0.4 +- 1.7 % | -0.3 % | +0.1 +- 6 % | -0.8 % | +1 % |
| **the three together** | **+3.3 +- 2.1 %** * | +3.0 % * | +3.2 +- 6 % | -0.5 % | -13 % * |
| the three, new seeds 41-80 | +1.2 +- 2.1 % | +2.1 % * | +2.1 +- 5 % | +1.2 % | -15 % * |
| **the three, all 80 seeds** | **+2.2 +- 1.5 %** * | +2.5 % * | +2.7 +- 4 % | +0.3 % | - |
| the three, Line 1 | +1.3 +- 1.8 % | not read | +2.5 +- 10 % | +3.5 % | -12 % * |
| the three, and the rope left 0.05 s sooner | +1.9 % | +1.5 % | +4 % | not read | -18 % * |
| no waits under a rope's top | +3.5 +- 1.8 % * | +3.0 % * | **+13 +- 6 %** * | **+9 %** * | +3 % * |

- Hits a kill 0.289 -> 0.288 (seeds 41-80: 0.293 -> 0.296); still stretches of 0.3 s or more 3.7 -> 2.5 a minute.
- **Human:** the answers are drawn from the user's own on K3 and CF (0.02-0.6 s; 157 turns, 73 rope tops), never faster: turn 0.12 / 0.21 / 0.38 (p10 / p50 / p90; user 0.07 / 0.20 / 0.37), rope's top 0.26 / 0.38 / 0.85 (0.08 / 0.23 / 0.90). To mend: draws faster than the bot can see pile up near 0.11 and 0.25 s; draw them again, do not clip.

## What the agent would build
The turn and the rope's top, one small step behind switches: what we see coming is timed from its own moment by the user's own answers; the reaction stays for surprises. Expected +1 to +2 % EXP and about a third fewer visible stops: the
gain is mainly in how human it looks. The hold from the air shows nothing alone; the larger question is why the bot holds a third as often. Only live shows whether a turn key right at the swing's end is taken by the game, whether the user
still sees the pauses, and the pause after landings; EXP cannot be judged in one hunt (+-7 %).

## What surprised, method, limits
- The user's longest "stops" were punches (a claw beside a mob, 18-24 damage, no MP; 13 on CF, 31 on K3): corrected for. The user hops while travelling (2.5 hops a minute without a shot) and shoots on landing; the bot had one such hop in 90 minutes. CF's key-to-picture delay is 80 ms, K3's 129.
- Clock: every key is dated by when the picture shows its effect (jump arcs: bot 0.010-0.011 s, CF 0.081, K3 0.082 after the libraries' alignment); about 0.01 s of error left. The bot's ticks against a kept replay (H4, 25.3 minutes): 941 / 937 casts, 99 / 99 hits, each budget class within 0.35 s a minute.
- One human, two recordings, many rows: a lone * can be luck.
- Scripts `tools/brain/stall_*.py` (`stall_patch.py` = the changes, `stall_runs.py` = the runs and pairs); outputs, pictures and sides `F:\dev\maple-corpus\work\movement-plan\stalls\` (`sides\alt2` = the changes built; `sides\alt` and `runs\off_swamp.jsonl` are leftovers; `rope.txt` is from before the punches' correction).
