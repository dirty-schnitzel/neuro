# PLAN-simulator, step 5's touches, the check: the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


**ANSWER**

About half of the 1.53 is the test, about half is one missing rule, and the recorded count is also too low.
- **The test (50 %).** The held-window test keeps mobs that were already dead or unseen in the recording, and they touch us. This does not happen in a free-running simulation.
- **The rule (53 %).** A mob whose killing stars are arriving touches nobody. The engine lets it touch until it falls.
- **Two faults that nearly cancel (together -3 % of the excess).** The engine misses touches from below, because our body reaches about 50 px above our feet, not 20. The recordings' reader never looked there either, so 40 drawn MISSes were not counted.
- **What holds.** The sideways edge and the 1.5 s safe time are right. The tracker's lateness explains nothing measurable sideways.

With both corrections, a 4 px lower top edge and the test's dead mobs taken out, touches are 0.97 [0.92-1.02] of the corrected count and hits 0.93 [0.83-1.03]. I am sure of the two rule changes. I am less sure of the exact moment a doomed mob stops touching (about ±0.05 s).

**1. HOW 1.53 WAS COUNTED**

It is the touches at 2-15 s of every 15 s window, two seeds, on eight tapes. H1 has no texts read, so it is not in it. The recorded side is `t/hits.json`. My re-run gives 3,809 / 2,492 = 1.53, hits 1.39. Windows overlap, so a recorded touch counts several times; the eight tapes hold 631 distinct ones.

| Tape | REF | K1 | K4 | M1 | M2 | N5 | JJ2 | H2 |
|---|---|---|---|---|---|---|---|---|
| Ratio today | 1.60 | 1.63 | 1.47 | 1.65 | 1.54 | 1.75 | 2.26 | 1.25 |

Simulated against recorded touches by kind (another 372 recorded ones have no single kind, so these ratios read too high):

| Bubbling | Horny M. | Zombie M. | Stump | Slime | Orange M. |
|---|---|---|---|---|---|
| 1,316 / 666 | 868 / 514 | 666 / 354 | 245 / 130 | 242 / 202 | 237 / 146 |

**2. THE EXCESS OF 1,317, STEP BY STEP** (`c18_variants.py`, `c18b_variants.py`, `c20_table.py`, `c20b_table.py`; 95 % by 60 s blocks)

| Rule | Touches | / corrected count (2,630) |
|---|---|---|
| Today | 3,809 | 1.45 [1.37-1.53] |
| Without mobs dead (640) or unseen (142) on the tape | 3,149 | 1.20 [1.14-1.26] |
| + a doomed mob out, 0.10 s before its first star | 2,453 | 0.93 [0.88-0.99] |
| + our body 50 px high | 2,617 | 1.00 [0.94-1.05] |
| + top edge 4 px lower | 2,553 | 0.97 [0.92-1.02] |

- 138 of the 2,630 come from the 40 MISSes read afterwards.
- With the test's dead mobs left in, the last rule gives 1.20, so `s5_throw.py` will still show about 1.2 after a correct fix.

**3. BY EYE**

*48 touches drawn at random from the 304 that today's rule tells and the recording lacks* (rule run straight on the tapes: 882 against 631):

| Cause | Of 48 |
|---|---|
| Mob dying of our stars | 34 |
| Near pass, mostly a graze over its top | 9 |
| Really still safe, clocks shifted | 3 |
| MISS drawn but not read | 2 |

*40 of the 97 clear leftovers after the doomed and 50 px changes:*

| Cause | Of 40 |
|---|---|
| MISS drawn but not read (10 of them from below) | 13 |
| Graze over its top | 12 |
| Doomed mob, clock slightly off | 9 |
| Below a Bubbling in its hop picture, or at its very edge | 5 |
| Mob falling past our rope | 1 |

*Recorded touches the corrected rule lacks:* 88 of 631 at that stage. In 20 looked at, most came in the same tenth of a second as our own stars. One was by the untracked Rudolph.

**4. WHAT THE FOOTAGE SAYS THE RULE IS**

- **Doomed mob:** touches per second of contact are 11.8 before the killing key, 2.8 from the key to the first star, 0.8 from there to the die pose, and 0.04 in it. K2 and K3 agree: 10.9 / 2.4 / 0.3 / 0.08. The cut fits best 0.05-0.15 s before the first star's calculated time, on both halves of the tapes. Probably that time is late because we and the mob close in after the throw. A mob that was hit but lives still touches (27 of 44).
- **Sideways:** half of the contacts give a touch at 0-3 px inside the box: 14 of 31 at 0-3 px, 39 of 53 at 3-6, 10 of 39 at 0-3 outside. No change.
- **From below:** on ropes, 0.05 s before the text, the mob's feet are 55 px over ours (n 57; middle half 51-58, 5-95 % 29-60). v83 says 50. The fit is best at 50-55.
- **Top:** flat kinds touch in 29 of 31 passes 12 px or deeper, but 6 of 16 at 0-8 px. So the edge is 4-8 px lower, or a touch needs a moment; the data cannot separate these.
- **Safe time:** 1.50 s after a hit and after a MISS alike. The gaps under 2 s pile up at 1.50-1.55 s after both (34 of 92 after hits, 40 of 110 after MISSes). Below 1.45 s there are 3 and 2, probably misread. The clock's step is 0.05 s.
- **Text delay:** the text appears about 0.05 s after contact.

**5. FIT AND CHECK** (rule on the tapes, touches matched -0.08 to +0.20 s, top 8 px, `c21_final.py`)

F1 is the share of touches that agree one to one.

| | Tapes | Ratio | F1 |
|---|---|---|---|
| Fit | REF, M1, N5, A1, CLOSE | 1.32 -> 1.02 | 0.60 -> 0.79 |
| Check | K1, K4, M2, JJ2, H2, K3 | 1.23 -> 0.96 | 0.60 -> 0.77 |

Engine windows with the last rule of the table in 2: 0.97 on REF, M1, N5 and 0.97 on K1, K4, M2, JJ2, H2 (M2 lowest, 0.80). The check is not fully blind: my eye samples came from all eight tapes, and I chose -4 for the top after seeing both halves. That choice moves the total by 2.5 %.

**6. PROPOSED CHANGE** (not applied, not run in this form)
```python
# rules.py
UNDER_PX = 50.0     # our body is this high over our feet
DOOMED_S = 0.10     # a mob our stars will kill touches nobody from this long before the first is there (0.05-0.15)
TOP_PX = 4.0        # our feet must be this far under its top (4-8; optional)
# world.py: Mob gets `spared` = INF at birth; at the end of _due, after m.due += ...:
if m.hp <= m.due: m.spared = min(m.spared, lands[0] - R.DOOMED_S)
# _touches:
if m.phase == DYING or t >= m.spared: continue
if gap == 0.0 and -R.UNDER_PX <= y <= -k.top - R.TOP_PX:      # and the same edge in the `gap = ...` line below it
```
- **Expected effect:** about 19 % fewer touches in a free run (3,149 -> 2,553), an estimate from held bodies.
- **`s5_throw.py`:** take a mob out when the tape's own mob has died, or its touches stay too many.
- **`t_scan.py`:** its windows need `+ 62`, not `+ 32`, under the mob's feet.
- **Later:** use each picture's own box. A Bubbling's or Slime's hop pictures end 16-17 px above its feet, a Stirge's 18-20 px.

**7. WHAT SURPRISED ME**

- The rule erred both ways, and the reader had the same blind spot from below, so the missing touches there never showed.
- The two evidence sets support each other: the MISSes nobody had read are exactly where a 50 px body predicts them.
- Evidence T's hit chances leave out these MISSes. They are 40 of about 450 on these tapes, 37 of them on Beeperz, so his seen 49 % is somewhat too high.

**8. NOT DETERMINED**

- Whether a doomed mob stops touching at the star's real arrival or slightly before. Standing still beside a mob while killing it from a fixed distance would settle it.
- Top edge or minimum time: slow jumps over a Stump, about 20, would settle it.
- The texts from below were not read on K2, A2, STAR and SLOPE; on K3, A1 and CLOSE the re-reading found no more MISSes.
- At least two MISSes at a mob's first sighting are still uncounted (N5 533.4 s, K1 0.9 s). One of the 40 added (K4 809.7 s) I could not confirm in its cropped picture.
- Fading mobs were not measured again, and Dark Sight was not checked on these tapes.

**CONDITIONS**

- Kept replays and video frames only, processor only, idle priority. Nothing in sim-build was changed.
- I aimed at two workers, but a third small script may have overlapped for some seconds.
- I looked for a running hunt at the start and before three later batches, not before every one. None was running.

**FILES** in `F:\dev\maple-corpus\work\simulator-plan\s5\contacts\`
- `telling12.png`: the sheet of 12 telling cases.
- `eye0.png` to `eye5.png`: the 48. `r0.png` to `r3.png`: the 40.
- `more.png`: the re-read texts, the first 40 being the MISSes.
- `lib.py` and `c0`-`c23` `.py`: the scripts.
