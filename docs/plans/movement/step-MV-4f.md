# PLAN-movement: Step MV-4f

Moved word for word from `PLAN-movement.md` (lines 434-465 of it) on 2026-12-28. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 6b337f159a0e8c8dabe668bd7e65d9e4346afc986bbf55144762d39203734b94

<!-- moved text below, word for word -->
## Step MV-4f: what we see coming is answered on time (APPROVED by the user 2026-12-28; after MV-4e)
Why, the cases, the causes with their lines, the prototype and its runs: `docs/plans/movement/swamp-pauses.md`. The bot answers a shot it could see coming like a surprise. Prototype, the three together: EXP +2.2 % (+-1.5, 80 seeds), hits a minute +2.7 (+-4), a kill the same, stops of 0.3 s or more a third fewer.

| What | Gate |
|---|---|
| tests | one for each of the three, seen failing first; no key before the moment it is timed from; an answer never under what the bot can see: drawn again, not clipped; the suite |
| the pauses, the simulated bot by the report's reader (`tools/brain/stall_*.py`) | the shot after a turn 0.30 s or less (median; 0.41 before, the user 0.18 and 0.20), at a rope's top 0.45 or less (0.57; 0.22 and 0.25); **never faster than the user:** p10, p50 and p90 of each not under theirs |
| the Swamp and Line 1, 40 pairs each on seeds not used before (81-120), against the code before it | EXP and hits a kill not worse beyond chance on either map; stops of 0.3 s or more a minute fewer beyond chance on the Swamp. Reported: EXP, casts a minute, hits a minute |
| the brain's p50 | no more than 0.02 ms over the code before it |

A part that fails is switched off and the others go on. Live only MV-5 shows whether the game takes a turn key right at the swing's end.

**BUILT 2026-12-28 (e4260f83, c0b887fe, 688a70b3, then cfdfed8c and 5662492b): every gate row MET, all three parts on; the step's close is the manager's.** Switches, config `Utility`: `answer_turn`, `answer_top`, `plant_air` (True). All three off: the same digest as d93c0974 on 4 of 4 runs (the Swamp and Line 1, seeds 21, 22).
The rules (`combat.py`, WHAT WE SEE COMING; `motor.py`, the anchor `"answer"`; the answers: `styles/user.brain.json`, `combat.answers`, written by `tools/brain/stall_answers.py` from K3 and CF, 157 turns and 73 rope tops, the moment -> the attack key, seconds):
1. *A turn:* a turning shot chosen before the body is free is handed over then; none of its keys before the free moment; an answer and a gesture that do not fit are both drawn again. A gesture whose turn key comes under 30 ms before its throw is drawn again too (docs/game_rules.md A5: the star would fly the old way).
2. *A rope's top:* the first shot, at a mob in view from the rope and on offer when the way can be left, timed from the last look on the rope, as the user's answers were read. Whatever comes on offer later keeps the reaction. With it `Mover.out`: the climb's end is told before the look's choice, not after it, by the same rule (`OUT_S` not changed): one look, 33 ms, sooner.
3. *The hold:* a ground shot handed over in a jump of ours may plant the key.
A hit, a landing later than foretold, a mob gone, out of reach, or in the punch zone: the shot is taken back (`TakeBack`) and chosen again on the next look: 239 of 2,971 on the Swamp's 40 runs.

| What | Result |
|---|---|
| tests | **MET.** 21 of the new cases fail with the switches off, the Motor's three on the code before. The suite, 3,069 tests in nine parts beside another session's: 12 tests failed there; one was real (`test_sim_true`: it held today's Door against the text of its move; it reads the moved file now), two were the runner's (process pools), the others wait on a clock; all pass alone, two of `test_window.py`'s on a further try (`..._wrong_size_...` 2 of 3, on the code before 0 of 3) |
| the pauses, the Swamp, seeds 81-120, all runs pooled (n before / after; the user n 170 and 101) | **MET.** After a turn p10 / p50 / p90 **0.13 / 0.24 / 0.46 s** (1,034 / 1,536; before 0.19 / 0.42 / 0.59; the user 0.07 / 0.20 / 0.37); at a rope's top **0.25 / 0.41 / 0.91** (960 / 957; before 0.41 / 0.56 / 0.98; the user 0.08 / 0.23 / 0.90): p50 0.23-0.25 and 0.39-0.42 (95 %). The rope top's p90 is met by a hair: 0.905 [0.82-1.00] against 0.901, itself of 101 cases (K3 0.90, CF 1.39) |
| the Swamp, 40 pairs, seeds 81-120 | **MET.** EXP 47,748 -> 48,713 (+2.0 +-2.1 %), hits a kill 0.291 -> 0.287 (-1.5 +-7.4 %), stops of 0.3 s or more a minute 3.72 -> 2.44 (**-34 +-6 %**). Casts a minute 37.9 -> 38.7 (+2.0 +-1.6 %), hits a minute 4.66 -> 4.71 (+1.2 +-6.1 %) |
| Line 1, 40 pairs, the same seeds | **MET.** EXP 37,086 -> 38,157 (**+2.9 +-2.0 %**), hits a kill 0.037 -> 0.033 (**-11 +-8 %**), stops of 0.3 s or more 3.74 -> 2.83 (-24 +-8 %). Casts a minute 29.3 -> 29.7 (+1.3 +-1.8 %), hits a minute 0.82 -> 0.75 (-9 +-8 %). Its pauses, no gate: after a turn 0.41 -> 0.28, a rope's top 0.66 -> 0.54 (what is on offer there comes later) |
| the brain's p50, the same looks | **MET.** A quiet PC, 9 turns each: Line 1 0.506 ms (0.508 before), Ant Tunnel IV 0.638 (0.639). These looks are an open loop, where no shot is handed over; in the closed loop, one hunt a map twice, 0.65-0.70 against 0.63-0.70. `bot speed` 15.0 ms (MV-4e 16.3), nothing of ours beside it |

- **`Mover.out` came after a look at the numbers, on seeds 1-24, not on the gate's:** without it the rope's top was 0.469 there [0.436-0.479], over the line of 0.45; with it 0.419. The 33 ms were an order of asking, not a wait anybody chose.
- Holds: 5.3 % of the casts (3.8 before; held casts 583 -> 812 in 400 minutes, 2.0 a minute, the user 4.0-5.4): still far from theirs.
- **Found, not fixed:** (1) the same fault of a turning gesture in every other shot that turns (the hands draw the turn tap and the chord apart: the attack key before or just after the turn key in about 1 in 30): mended only for the shots timed by an answer, so that the switches off change nothing. (2) `neuro/sim`'s record called a walk key pressed and let go inside one swing a turn (`wrong_way`): mended.
- Data: `...\movement-plan\mv4f\` (`gate.txt`; `runs\before_*.jsonl`, `after_*.jsonl`, a row a seed; `a_`, `b_`, `c_swamp` = the tries on seeds 1-24). The tool: `tools/brain/mv4f_runs.py` (`run`, `gate`, `moments`).

