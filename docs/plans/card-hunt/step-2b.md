# PLAN-card-hunt: Step 2b

Moved word for word from `PLAN-card-hunt.md` (lines 292-331 of it) on 2026-12-21. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 58bbed84a3787b38362599ff40dddf8137b3dd2d982df90eecb3bba2704f5409

<!-- moved text below, word for word -->
## Step 2b, the report (2026-12-21; executor, Opus high; `card-hunt-build` 8e45e59): G2b MET, but the 5-minute hunt was made in shorter pieces - the user: "step is complete as far as I'm concerned"
**Built.** `neuro/card/lateness.py`: the start value (`runs/card_lateness.json`, outside git, one a checkout; else 65 ms), the strict
judge, L = the median of the cases and six copies of the start, 1 ms a look at most, the two stops. A hunt that a stop of L ended does
not write its L. `card/hunt.py`: the twelve jumps and the mode LATE are gone, the brain plays from the first look. **Not counted twice**
by moving the cases of the tracker's two lags with L (`measure.py` `clock_moved`). `motor-check --card` keeps its twelve jumps. Tools:
`tools/card_hunt/late_replay.py` (the correction on finished hunts), `g2b_live.py` (the live rows). Commits d887f9b (the merge of
`utility-build` 99fae78), 2b3f8c1, 8e45e59. In the merge `Combat._gap` ("handed over before the body is free") reads `now`, as
`Play.after` does; on the host that is `t`.

**G2b, the tests**
| Row | Number | |
|---|---|---|
| recorded jumps (234 and 51), starts 55 / 66 / 86 ms: p90 after 25 cases <= 12 ms | asserted for all six, from every place in each recording | met |
| stand-ins, true L 85, start 65: L within 5 ms after 40 cases | met with the keys spread evenly over the look. **With keys drawn at random: 83 of 100 seeds within 5 ms** (p50 2.4, p90 5.8, max 9.3): where a key falls between two looks is luck, and the six start copies pull by about 2.4 ms | met, with that note |
| `us.takeoff_lag_s` within 10 ms of 0.038 s | 8 ms off at most over the 100 seeds; with the cases left unmoved the test fails | met |
| 1 ms a look, no time going back, a hit no case, the two stops, the last value read / written / missing | `tests/test_card_lateness.py` (17), `test_card_hunt.py` (15) | met |
| the host unchanged | `same_decisions.py`: `utility-build` 99fae78 against the merge, and the merge against the end: NO DECISION CHANGED (`...\card-hunt-plan\step2b\same`) | met |
| the suite | 1,466 passed in six parts at once; 4 real-time tests failed under that load and pass alone. `bot speed` 15.1 ms (step 2: 15.0) | met |

**G2b, live** (Neuralz, Henesys Hunting Ground II; `runs\card_hunt\s2b`; `...\card-hunt-plan\step2b\g2b_live.json`)
| Row | Hunt 1 | Hunt 2 | Hunt 3 | |
|---|---|---|---|---|
| length (Control on / off) | 35 s (0) | 115 s (9 switches) | 234 s (11 switches) | **no single 5-minute hunt**: 383 s in three; the user took Control to change place whenever the floor had no mobs; accepted |
| F7 -> the brain's first step, <= 2 s | 0.57 s | 0.60 s | 0.57 s | met (step 2: 18 s) |
| jump keys before that step | 0 | 0 | 0 | met |
| L at the start -> the end, ms | 65.0 -> 66.9 | 66.9 -> 72.8 | 72.8 -> 75.2 | met: each starts at the last one's end |
| the final L from the median of its own jumps, <= 10 ms, n >= 20 | 6.1 (n 20) | 4.2 (n 29) | 2.7 (n 66) | met |
| late ticks, <= 1 % | 1 of 1,113 | 3 of 4,011 | 5 of 7,275 | met |
| overlaps in `board.jsonl` | 0 in 4,597 commands, 27 switches; the board refused 0, dead-man 0 | | | met |
| the user's word | "amazing results", "It worked flawlessly", "couldn't find any issue" (the start was not named by itself) | | | met |

**Reported.** L's largest step 1.0 ms a look, 0 times back; hunt 3 by 30 s: 72.8, 75.3, 75.0, 79.8, 75.8, 75.3, 75.1, 75.1. The jumps' own
medians were 73.0, 77.0, 77.9 ms: 65 ms is a low start for this day. No key without a take-off. The tracker's take-off lag at the end
0.043 / 0.046 / 0.043 s. **`x_cast`, moving casts: 9.8 px** (n 93, p90 44.7, max 64.3; step 2: 9.4), moving jump-shot 11.9, in place 3.7:
a hunt without the start jumps is no worse and no better at it.

**Seen, not looked into.** The line "stuck: 10 s with no cast, no move and no EXP while 7 (8) mobs are known" came once in hunts 2 and 3;
the user says the bot pauses when its floor has no mobs (floors and looking for mobs: PLAN-utility step 3). For step 3 of this plan: ten
minutes on one floor will hold such pauses. The longest time between two polls is still 96-109 ms (step 2's C7 finding).

