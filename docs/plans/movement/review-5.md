# The review of pull request 5: its findings repaired (2026-12-29)

Branch `review-5`, off `movement-build` 2d32dcaf. One agent a finding, one commit a finding; each repair has a test that was seen to fail with the repair taken out and to pass with it back (the runs of the caller, not the
agent's word). No test limit was changed. The merge into `movement-build` is the user's, through MANAGER-movement.

## The findings
| # | Finding | Result | Commit |
|---|---|---|---|
| 1 | Key-ups lost to the brain across Control or a lost scene camera | right, repaired. Both live runs show it: casts made up one swing (0.75 s) apart in the pause, then the false "out of stars" | 1e75c2ca |
| 2 | The pet's entry taken out of the character's file ends the hunt | right, repaired; what the pet drank before the edit still counts | 328c49f3 |
| 3 | A look over 1 s late: the brain believes its walk key down | right, repaired: `HuntBody` resets the brain once and says so. 1 of the 187 hunts whose log counts them had such a look | 705f5a3b |
| 4 | Swings planned and never made stay in the Motor's expectation | right, repaired: in the review's own script 105 of 150 next shots flew the wrong way, now 0 | 4d561d54 |
| 5 | An error, or a card with no frames, ends a hunt in silence | right, repaired in both loops; one alarm an end, none after F8, Stop, Abort, Exit or a Lie Detector | 992c745f |
| 6 | Eight Beeperz rows of `hunts.json` play the new claw | right, repaired; level, HP and MP of each row are its hunt's own HUD's (b: 34, 1232 / 1021; the others 35, 1254 / 1038) | eba16ded |
| 7 | A refused backward shot leaves its away key down | right, repaired; not seen live, and the spans the brain asks for were never refused (0 of 400 seeds) | bdf53044 |
| 8 | The limit never ends a hunt while our name tag is hidden | right, repaired: `limit_camera_s` (120 s) holds for the tag too. The longest stretch without it in eight large hunts: 15.4 s | 8037a874 |
| 9 | A way that fails on its first look leaves the old walk key down | right, repaired; three hunts had 789 such failures, none with a walk key down | 543cd956 |
| 10 | `Mover.first_side` answers 0 over a seam of a joined floor | right; behind `utility.walk_on_joined`, OFF. 128 of 1,465 random ways on the Swamp, none on Line 1 | da7b8571 |
| 11 | `Where.known` never forgets on ground not seen whole | right; behind `utility.where_forget_old`, OFF: forgotten `where_rounds` x `respawn_s` (35 s) after its last sighting | 457168f4 |
| 12 | `walk_on_near_s` is read by nobody | right, deleted | 60771297 |
| S1 | "up" held on after a leap by a freshly made way | true (6 of 400 replaced climbs, about 2 s each; no case in 292 live leaps), repaired | 8acb115b |
| S2 | `--dark-sight`: the last rest asked for again without end | true, repaired: another place, then the hunt ends as planned | 3978b1ee |

**One departure from the order's letter, in 1:** no new `KeyBelief` but its held keys and its walk let go of. A swing or a jump begun before the pause goes on in the game; after a camera lost for one look a new
object would take a key-down inside that swing for a cast with no MP step, a small version of the same fault. After a long pause the two are the same.

## The fresh review of the whole branch
One Opus agent, given the diff and the list. No blocking fault and nothing the repairs break; all 14 commits right for what they were asked. It ran the new tests of every commit but eba16ded on the old code: they fail there for the
reason given (`walk_on_joined`'s only because its config field is new there; it showed the switch off to be the old behaviour in 300 of 300 ways). It proved two more paths to the same faults, both mended with their tests:

| What it proved | Repair |
|---|---|
| 7 and 9: another goal takes the body, or our tag is hidden, on the very look that finds a key with no owner: it stayed down through the buff | `Combat.stop` lets go of it: 3ba0a31c |
| 3: the card's frames 0.1-0.25 s late: the key clock's guard lets go of every key between two looks, `hung` does not count it, the brain is not told. No case in 117 stored hunts | `Motor.dropped` counts it, `HuntBody` starts the brain afresh once and says so: de211478 |

These two commits were made after the review: a test each with the code taken out and put back, but no second reviewer.


## The simulator
One hunt of 300 s each on the Swamp (10003111) and on Line 1 (10003061), Beeperz as he is, his buffs his own, seed 7, on 2d32dcaf and on de211478, 10 and 11 off: the same to the last event, key and log line on both maps
(Swamp 1,701 events, 1,175 keys, 103 kills, 5,176 EXP; Line 1 1,356 / 1,364 / 108 / 3,024). It says that ordinary play has not moved. It does not run what 1, 3 and 5 repair: the simulator has its own loop, with no pause and
no late look.

## Tests
43 test files of the areas touched, one after the other, all passed; after the last two commits the 18 of them those can reach again, all passed (the rest was not repeated). `bot speed` (the PC quiet, twice each, in turns): 14.4 and 14.6 ms a tick,
`movement-build` 14.6 and 14.8: not moved; it times perception and brain v2, not the utility brain.

Not run: the whole suite; `neuro sim exam`; a live hunt.

## To be computed again
The exam's forecasts of the eight Beeperz rows. No kept forecast was made with the wrong claw (all are of 2026-12-27, before the profile changed), but the profiles are part of the engine's fingerprint, so none can be used again.

## Seen on the way, not repaired (nothing of it was asked for)
- `Motor.cancel` of a held shot that has begun drops its later swings from the belief although they still come; of a buff not sent yet it leaves the buff's swing behind. Whether the brain ever does either was not looked at.
- A walk key pressed between a shot and its taking back (`hold`, then `cancel`): belief and keys part, 200 of 200 in the review's script p1, part C. The cause was not looked into.
- The board's own dead-man may let go of the keys at a gap of 0.9-1.0 s, just under what `Motor.hung` counts (from reading).
- `hunts.json` rows "a" and "a, 3 min" name the living Neuralz: right today, wrong once his file is edited. `recordings.json` JJ15 names the living JenkinsJob2 (not checked).
- In the exam report of 2026-12-29, 19 of 48 runs of "marks 1" broke off with `'Where' object has no attribute 'ways'`: today's engine does not fully play the brain of dc61b7f7, which rows 1, 2 and marks 2-3 use too.
- `walk_on_joined` brings only part of its effect: `Combat._walk_blocked` still takes a seam for the floor's end (35 of the 128 ways).
- `runtime/hunt_v2.py` and `runtime/motor_card.py` end on an error in silence, too. On the host an error before the hunt's loop begins sounds no alarm of the hunt's.
- A name tag and a scene camera that are lost in turns, each for less than 120 s, could still hold the limit back (from reading).
