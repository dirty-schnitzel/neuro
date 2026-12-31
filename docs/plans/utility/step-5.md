# PLAN-utility: Step 5

Moved word for word from `PLAN-utility.md` (lines 4251-4356 of it) on 2026-12-28. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: e03c59047b45d827591e89d81c971e0afbfb9cc77a8e3c1fed6a6a84e01e408c

<!-- moved text below, word for word -->
## Step 5 (written again 2026-12-24 by a planner session; APPROVED by the user the same day): Rest and the hunt's time limit
- **What is built** (B10 has the behaviour; every new number is the user's decision or a rule of the game in config, or a line of the style):
  1. `brain/utility/safe.py`: a map's places from its floors, ropes, spawn points and the mobs' body boxes, in three kinds
     (`safe`, `hop`, none). Prototype `tools/brain/rest_s_rule.py`; the hop of 78 px: `docs/game_rules.md` C4.
  2. `brain/utility/rest.py`: the bank and the goal - due, the way, the climb to the height, still, over, and the ways back. Prototype of the bank
     `tools/brain/rest_p_schedule.py`. The style file gets a `rest` part (lengths, heights, cheapest or second).
  3. Small changes: Combat's `stuck`, `off` and dry-marks counts and rho stand still while Rest has the body; a line in the log and the mode `REST`;
     `--no-rest`; `--rest-test` (rests of 10-25 s after 40-70 s of play) and `--limit MINUTES`, for the live check only.
  4. The limit: drawn at each hunt's start and counted from there (`HuntBody.limit`), nothing kept; the planned end in `hunt_utility.py` and `card/hunt.py`, judged BEFORE the window guard
     (today a stop that comes from the brain, and a game window that goes, both sound the alarm); the exit, for the limit and for the other ends, as its own small part.
     **The exit's keys, recorded three times by the user** (2026-12-24, `20261224_173555_card#0`, `_173648_card#0`, `_173748_card#0`; Henesys Hunting Ground II): **Esc** (the
     menu opens), **Up** (from its first line round to its last), **Enter** (a confirmation box), **Enter**. The same four each time; from key to key 0.26-0.43, 0.34-0.41 and
     0.43-0.82 s, each held 0.07-0.14 s: drawn from these spans, never replayed. The game's window goes 5.3-5.5 s after the last key, then the desktop shows. **Two traps:** (a) in 2 of the 3 the card
     program lost the game window for 0.27 s while the menu or the box came up - the guard must not cut the exit off there, and "gone" means unseen for 2 s or more; a second try
     only after 10 s; (b) with another window open Esc may close that one instead (not recorded): Up, and each Enter, go only when the menu, or the box, is seen in the picture; else start again.
  5. Dark Sight: the use `hide` in `profile.py`, the skill in `profiles/Beeperz.toml`, its state in the facts, a reader of its icon (perception:
     this step's OK is the word stop rule 4 asks for; PLAN-tracker's manager is told). It can be left for last without holding up 1-4.
- **Who builds "go to a rope, hang, leave it".** Today's mover accepts a rope as its goal (read in the code, never tested) and hangs
  where it caught it; leaving is Combat's `go`, which works from a rope. Missing is only the climb to a height: about 40 lines in `rest.py`,
  the one part MV-3 replaces by a leg of its new mover. The seam: **a way takes a node and a position on it; for a rope the position is the
  height of our feet, and it ends still, no key down.** `safe.py`, the bank, the goal and the limit do not change in MV-3, and this step's tests are its check.
- **When it runs: after MV-2's first session is closed, beside its second.** The first session rewrites the simulator in `tests/`, which this step's
  rows need, so beside it both would change the same files; the second creates new files and shares at most config and `docs/game_rules.md`. Worktree
  `.claude/worktrees/rest-build`, branch `rest-build` off `movement-build`, merged back there before MV-3 starts.
- **The gate.** Rates, lengths and places are judged in tests and in the simulator; a live run holds too few rests: in 20 minutes at the real rate a
  right bot is inside 5-9 % in 47 % of runs, one that rests twice as often in 27 %.

| Row | A right bot passes; the user | A broken bot passes |
|---|---|---|
| **Tests.** *The bank*, 1,500 drawn hunts of 165 minutes with waits, late starts and cut rests, fixed seeds: 97 % of the hunts inside 5-9 %; no rest over 90 s, under 2 % within 0.5 s of it; ln length's sd 0.5 or more; play between rests never under 80 s, its sd / mean 0.65 or more | always (99.4 %; 0.68; 0.82). The user's own share is inside on 3 of 8 recordings with rests: asked for, not copied | never: no rests, half or twice the rate (0-0.1 % of the hunts inside), a 10-minute clock (sd / mean 0.03), lengths cut at the cap (26 % at it), one length (ln sd 0.31) |
| *The places:* the prototype's answer on all 243 maps (it guards the code, not the rule); the rule itself on a recording it was not made on (MV-1's hunt 2, once its kept replay exists): no touch at a `safe` height | no touch in 946 s of the user's own hanging there, nor by any tracked mob | a rule without hops 0.22 touches a minute, one without the platform's edge about 2.9 |
| *The goal,* each line of B10 a test: due, start, stepping back, 3 tries and two places, giving up; kept against a shot and a late buff; what ends it and what does not; no key in it but a potion's; rho, `stuck`, the leash and the dry-marks line unmoved by 90 s of rest; L = 0 never rests and still meets the limit; Dark Sight one press, its icon asked and watched; each hunt its own limit, from its own start, nothing on disk; the other ends exit after 20-40 s of siren, not after a Lie Detector nor when the user presses a key; the limit inside a rest, under the user's keyboard, with a lost camera, on a map with no place; F7 after it starts a hunt | always | each seen failing on the code without it |
| *`--no-rest`:* the brain of before to the last key, on Combat's one-floor references and 12 runs with several floors | always (fixed seeds) | any side effect of the changes in Combat or rho |
| **Simulator** (the corrected one; a hit on a rope no longer throws us off); three worlds: Neuralz on Henesys Hunting Ground II, Beeperz on Line 1, Beeperz on Ant Tunnel IV's marks. *The real rate,* 8 hunts of 60 minutes a world (about 10 minutes in all): each world's share inside 5-9 % | 99.8 % | half or twice the rate, or none: 0 |
| *`--rest-test`,* 24 runs of 10 minutes a world, about 430 rests: 97 % end in a still hang within 3 tries; every one inside its piece; no HP lost in the still part of a `safe` place; the next key within 1 s of the end; 0 `stuck`, nothing left down, no `go` to an unmarked place | always, also with a mover that catches 80 % of its ropes (99 % within 3 tries; today's catches 88 %) | one that catches half: 0. A climb that forgets the delay stops 11-17 px late, outside a 33 px piece in about 4 of 10 |
| *The same runs,* the two roam worlds: kills a minute of play within 5 % of the same seeds with `--no-rest` | yes | a rho that is not held, a rest that begins or ends badly |
| **Live, 12 minutes,** Neuralz on Henesys Hunting Ground II, two hunts of their own right after MV-3's Neuralz hunts, the user watching. *Hunt 1, 8 minutes, `--rest-test`:* of 5 or more rests at most one does not end in a still hang; feet inside the piece, no key but a potion's; no HP lost in the still part at a `safe` height | 99 %; the user's own hangs would lose no HP over that time in 94 % of runs | one that fails every second rest 11 %, every third 35 %; one that hangs in the walkers' reach under 1 %, in the hops' reach 64 % |
| *Hunt 2, about 3 minutes, the limit set to 2:* it goes to its place by itself, is still for the drawn 5-30 s, and then exits (or sounds the siren, until the exit is built); no key after that | always | seen at once |

- **Reported, not gated:** ropes caught at the first try; rests an hour, lengths, heights and places beside the user's; the seconds from the last cast to still (the
  user 4.0) and from the end to the first cast (1.4); HP lost in `hop` places; whether the rule picks the user's rope at the user's 27 rests; kills on the marks;
  the user's own look at the live rests.
- **Every other live run:** MV-3's and MV-4's hunts run with `--no-rest`, so their gates are not touched; a live row of this step missed keeps Rest off and does
  not hold up MV-3. MV-5's 60 + 30 played minutes run with rests at the real rate (3-9 in the hour), its gates leave them out on both sides, and it is
  Beeperz's live check: reported. Dark Sight live: 2 minutes at the end of MV-3's hunt on Beeperz, only on the user's word; without it, Dark Sight stays off.
- **What it costs:** share x (1 + 4.8 / 40): 7.5 % of the EXP an hour at the median share of 6.7 %; 6.3-8.7 % for nine hunts in ten; 5.6 % and 10.1 % at the two ends
  of 5-9 %. The user's own rests cost 8-22 % on REF, K1-K4 and N5. **What it buys** is not measured. No recording shows the user hunting for hours without a break,
  and none is longer than 81 minutes; the one ban on record followed about 8 hours logged in and idle (`docs/challenge-server-bans.md`) - the limit and the
  exit answer that, not the rests.
- **Step 6** then only watches: its 60 minutes hold 3-9 rests and never reach the limit.
- **Asked of PLAN-movement, written in there 2026-12-24 (30539e0):** `linger` without the hang on a rope (the long hangs on K4 are rests and chat: without
  them the user stands or hangs about 31 % of the empty time by calculation, not 41 %); MV-3's mover takes a rope and a height and passes this step's tests; the exam leaves
  out the looks of the goal `rest`; `--no-rest` in MV-3's and MV-4's gated hunts, rests on in MV-5; the 12 live minutes in MV-3's session; stop rule M5.
- **Found, not fixed:** after a Lie Detector ends a card hunt nothing silences its siren before its 120 s are over (`card/hunt.py`).

### Step 5, the build (2026-12-24 / 25): BUILT; every offline row MET but one, read by the letter: kills a minute of play on Henesys Hunting Ground II +5.8 % (the row: within 5 %), accepted by the user 2026-12-25; the live part waits for MV-3's session
Branch `rest-build` (off `movement-build` f50c1be), merged there 2026-12-25 (fb7634b), then deleted with its worktree on the user's word: f0654ab the places, 2a0cc49 the bank, e4ed673 the goal and the climb, 6603db2 the limit and
the exit, 7d5f5eb Dark Sight, 0ab9306 and 4e285a6 what a re-read and the rule-by-rule checks found, 5b5a8e5 the gate's last, 76695ab the limit made one hunt's (2026-12-25). `way.py`, `moves.py`, `travel.py`, `navmap.py`: not touched.
Outputs: `F:\dev\maple-corpus\work\utility-plan\step5\` (`final\` the gate's runs, `sim\` an earlier build's and the runs without rests, `same\`, `h2.json`, `after.json`, `pick.json`).

**What there is:** `brain/utility/safe.py` (the places), `rest.py` (`Bank`; the goal `Rest`; `Hang`, the way and the climb: the seam MV-3 replaces), `HuntBody.limit` in `runtime/hunt_utility.py`
(each hunt's own limit), `runtime/exit_game.py` (the exit; `leave`, the end of a hunt for both loops), `perception/icons.py` (Dark Sight's icon). Flags, handed on by `neuro play`: `--no-rest`,
`--rest-test`, `--limit MINUTES|off`, `--exit-game`, `--dark-sight`. **On by default: the rests and the limit. Off until seen live: the exit** (without `--exit-game` the limit ends in the
siren, every other end is as before) **and Dark Sight.** The simulator's older runs have no rests unless asked (`tests/arena.py`).

| Row of the gate | Result |
|---|---|
| The bank, 1,500 drawn hunts | **MET**: 99.3 % inside 5-9 %; longest 89.98 s, 0.3 % within 0.5 s of the cap; ln length's sd 0.67; least play 80.0 s, its sd / mean 0.78; half, double, a clock and one length are refused |
| The places | **MET**: the prototype's answer on all 243 maps. On MV-1's hunt 2, which the rule was not made on: 0 touches in 410 height-minutes of `safe`, 1.45 a minute at the other heights (`rest_h2.py`) |
| The goal, the limit, the exit, Dark Sight | **MET**: each line of B10 a test; 54 rules taken out one at a time, every one seen red |
| `--no-rest` | **MET**: 72 runs (Combat's one-floor references on 20 seeds, 12 runs on several floors), 91,831 key events, none different from the brain of before (`rest_same.py`): the references stand |
| Simulator, the real rate, 8 x 60 min a world | **MET**: 6.8 % / 6.4 % / 6.3 % (Neuralz on Henesys Hunting Ground II / Beeperz on Line 1 / Beeperz on Ant Tunnel IV's marks), 5.8-6.8 rests an hour |
| Simulator, `--rest-test`, 24 x 10 min a world | **MET**: 410 of 410 rests end in a still hang within 3 tries, each inside its piece; no HP lost in the still part; the next key 0.1 s after the end at most; 0 `stuck`, nothing left down, no `go` to an unmarked place |
| Kills a minute of play beside the same seeds with `--no-rest` | Line 1 -1.2 %: **MET. Henesys +5.8 %** [+2.0, +10.1]: **MISSED by the letter, on the high side** (an earlier build, the same seeds: +4.1 %); **accepted (the user, 2026-12-25: "I accept the result")** |
| The whole suite; the speeds | 1,960 passed, 1 failed (a stand-in in this step's own test, corrected since: passes); the brain's p50 0.55 ms (the old one 0.53; the line 0.6); `bot speed` in turns, old / new, the best of 4: 16.1 / 16.3 ms - not moved |

- **The kills row.** Not a faster bot after a rest: 14.0 kills a minute in the first 15 s after one, 15.2 from 30 s on, and the map holds as many mobs (`rest_after.py`). About 1 % of it is that a
  rest begins in a lull and so skips it (the next kill 4.3 s after a rest, 5.2 s after such a moment without one); the rest is within chance. **At the real rate, 8 hours a map: +0.6 % and -1.2 %.**
- **Accepted by the user (2026-12-24: "I accept this failure, tracker/brain will be reworked down the line to solve this"):** on an earlier build 5 `stuck` lines in one run of 72 (Neuralz, seed 15, the
  last 80 s): our name tag behind the scenery on the small step 108 in all of those 2,370 looks; the brain presses nothing while we are not seen. It did not come again in the 96 runs of the final code; it can.
- **The old mover's, not Rest's:** home late to the marks on Ant Tunnel IV (falls from floors 307 / 313 to 89 again and again): 1 in 4 hours with `--rest-test` (seed 23), 2 in 8 at the real
  rate (seeds 6, 8), 1 in 4 with `--no-rest` (seed 21).
- **World A is not the bare simulator:** another hunter kills 15 mobs a minute off the marks (`rest_sim.py`). Without one nothing is born on the marks of a full map: about 10 kills, then none, rests or not.
- **What the simulator cannot say:** its mobs do not hop and its body is a point, so "no HP lost" there is weak; hunt 2's row above is the evidence. Dark Sight was never in it.
- **Reported:** ropes caught at the first try 533 of 561. Last cast to still 3.6 / 4.1 s (Henesys / Line 1; the user 4.0), the end to the first cast 1.4 / 1.9 s (1.4), feet 74 / 72 px under the top (77). At the
  user's 25 rests on a rope their rope is one of the goal's places in 19 (9 `safe`, 10 `hop`), its first choice in 13, first or second in 16 (`rest_pick.py`).

**How B10 was read where it left room, for the user to correct:** (1) and (2), the limit's clock kept on disk and
the closed game told by its window, are corrected: the limit is one hunt's (the user, 2026-12-25), nothing is kept and the window between hunts says nothing about it. (3) A place farther than 10 s has
twice its foretold seconds, not 20 s. (4) After a step back the rest sets off again no sooner than the tiers' shortest stay (0.4-1.0 s): without it the walk key flickered at the box's edge. (5) An HP number that
falls in the first 0.6 s of a rest is the climb's hit. (6) Enter goes only when "EXIT GAME" is the marked line, not at the menu alone.

**For MV-3's live session** (Neuralz, Henesys Hunting Ground II, the user watching): hunt 1 `neuro play --character Neuralz --rest-test`, 8 minutes; hunt 2 `neuro play --character Neuralz --limit 2 --exit-game`. MV-3 replaces
`rest.Hang` (`Rest.ask` is where it is made); `tests/test_utility_rest.py` is its check. This step's game facts: `docs/game_rules.md` L.

### Step 5, the live part (2026-12-26, inside MV-3's live session): every row MET
Checked by the plan manager on the runs' own records, 2026-12-28; the runs are told in `docs/plans/movement/step-MV-3.md` (on `movement-build`).

| Row | Result |
|---|---|
| Hunt 1, `--rest-test`, 8.3 minutes (Neuralz, Henesys Hunting Ground II, `20261226_011213_card_hunt_1`) | **MET**: 5 of 5 rests end in a still hang at the first try, after 1.4-5.1 s; feet at y -720, -492, -251, -727, -975, not a pixel moved, each inside its `safe` piece; HP the same from the first look to the last (383, 299, 267, 323, 576); no key pressed, none down; 13.6-24.0 s, each its drawn length. Three ways given up for a mob in reach, as meant |
| Hunt 2, `--limit 2 --exit-game` | Neuralz: "out of stars" ended it as not planned, the siren, the user's key called the exit off, as built. **MET on Beeperz the same day** (`20261226_114012_card_hunt_1`; the user: "exit game just passed on Beeperz"): the limit at 121.7 s, still on its rope for 17.5 s, Esc, Up, Enter, Enter from 164.8 to 166.3 s, the window gone at 173.6 s; no siren, nothing left down |

- **Not run:** Dark Sight's two minutes: it stays off (`--dark-sight`) until the user's word.
- **For the user:** `--exit-game` on by default, now that it was seen; a cap on a hunt's first rest (at the real rate the first comes after 7.6 minutes, p50, 19.7, p90, 41 at most; PLAN-movement offered 15 minutes, 2026-12-27).

