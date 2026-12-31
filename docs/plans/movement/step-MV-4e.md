# PLAN-movement: Step MV-4e

Moved word for word from `PLAN-movement.md` (lines 423-448 of it) on 2026-12-28. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 5dd5ae8c67acf7f3f83f698371a19a29be1a5e7cefabebd5037257c47c06c76f

<!-- moved text below, word for word -->
## Step MV-4e: the hang under a rope's top (the user, 2026-12-28, in PLAN-simulator: "agreed to both"; ready to start)
We hang up to 2.5 px under the floor at a rope's top; the tracker calls feet within 3 px of a floor "standing" (`config.py`, `Track.stand_tol`); `Mover._arrive` taps a walk key and nothing moves. By how far the goal lies along the floor: to 10 px the way is "done" while we hang, 11 to 45 px it never ends, from 60 px we get off. What brings it on: up let go 1-2 px too early. Not seen live, nor in 26.7 simulated hours without the gate's own drops; all 3 misses left of the 106 hunts are it. The report: `docs/plans/simulator/step-11-four-points.md`, 4 (on `sim-build`).

| What | Gate |
|---|---|
| tests | `tests/test_utility_mover.py::test_hung_2_px_under_a_ropes_top_he_gets_off_it` (3 goals) passes and loses its expected-failure mark; the same at 1 and 2.5 px under the top; an ordinary exit at a rope's top as before; the suite |
| the 106 hunts, new engine and new list | 40 of 40; at most 3 misses of 66, none of them this hang |
| nothing else moves | the Swamp and Line 1, 40 pairs against the code before it: EXP and touches a kill not worse beyond chance; the brain's p50 no more than 0.02 ms over |

**BUILT 2026-12-28 (d93c0974, `brain/utility/mover.py` alone): every gate row MET; the step's close is the manager's.** The rule (`_hung`, `_up_again`): with no move under way, the tracker saying "stand", our feet still and within 10 px of a rope whose top
leads to this floor, one of two things says that we hang - our feet more than 0.75 px lower than a floor shows them, or the model 3 px on by a walk key and the picture not. Then up is pressed again until the picture had the time to show us out, 3 times at most; the way
cannot be left meanwhile. The tracker is not touched.

| What | Result |
|---|---|
| tests | **MET.** The three goals at 1, 2.3 and 2.5 px under the top, 4 seeds each; new: through the card's picture (12 cases), 0.4 px under (2), a lost up key; standing there or out by an ordinary climb no further up key is pressed and nothing is waited for (5 goals, 4 seeds). With the rule off 21 of them fail; at 2.5 px the old code passed too (the tracker calls that the rope) |
| the suite | **MET, not in one run:** 3,033 tests in four parts beside another session's suite, 18 failed there. 15 passed alone; the picture of map 10002033 was missing in this worktree (built, passes); two of `test_window.py` run at about 11 looks a second on this PC and passed on a further try: `..._wrong_size_...` 1 of 3 alone here, 0 of 2 on the code before |
| the 106 hunts (`sim\mv4e_gate.jsonl`) | **MET: 40 of 40, 66 of 66**, no miss left. The ten hunts that hung in PLAN-simulator's three repetitions: `stuck` in 10 of 10 with the rule off, 0 of 10 with it on (`mv4e\hung_before.txt`) |
| the Swamp and Line 1, 40 pairs of 600 s each against 6c631292 | **MET: all 80 runs the same to the last event** (the digests): EXP and touches a kill differ by 0. The rule never fired there: the hang does not come without the gate's own drops |
| the brain's p50, the same looks, 7 turns each | **MET:** Line 1 0.539 ms (0.551 before), Ant Tunnel IV 0.681 (0.733): no slower; the turns spread 0.53-1.07, another session was computing. `bot speed` 16.3 ms (MV-4d 16.1) |

- **Found: the card shows our standing feet on the floor's line, the screen 1 px under it** (`config.py` `feet_px` 1.0 is the screen's). Still looks on level floors: 1 px off in 4,427 of 4,443 on four card hunts, 0 in 7,604 of 7,606 on the screen's D-4. A fixed limit would have missed the shallow hangs live, so the
  mover reads it off our own walks (`Ways.shown`). The body model still takes 1 px everywhere: on a rope through the card its height is 1 px off. Not changed.
- **No false alarm on the live hunts:** 1,115 still looks beside a rope's top (three hunts, 222,000 looks), none over the limit, and no hang either. In the ten hunts above it pressed up 18 times, 12 of them truly hanging; the other 6 stood already, the picture behind: one press too many, no harm seen.
- All 2,412 ropes of the export end 1 to 3 px under their floor: any up let go there too early hangs.

