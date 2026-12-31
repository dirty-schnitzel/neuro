# PLAN-simulator, the hits on the Swamp, the review: the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


**ANSWER**
- **The excess is in contacts, not in how many hurt.** The simulated bot is touched about a fifth more often. The share that hurts and the damage a hit agree.
- **Part of the reported gap was the live count.** Our reader said 2.95 hits a minute; it was 3.54. So the gap is 3.54 against 4.31, not 2.95 against 4.30.
- **No engine rule I tested explains the rest.** The chain is: about 16 % fewer bodies within 60 px of the live bot, so fewer landings beside a survivor, so fewer contacts. Why fewer bodies are near is NOT found.
- **This hunt alone does not prove an excess** (contacts z -1.8, hits z about -1.2 to -1.6). Five hunts pooled do suggest one: 190 live hits against 235 forecast (-19 %, z -2.3).
- **I found two real engine faults.** Mending both does not reduce the hits; it probably raises them a little.

**1. THE SPLIT** (a minute; live 20.65 min, simulated 23 runs of 20 min)

| | live [95 %] | simulated | sim / live |
|---|---|---|---|
| Contacts | 105 = 5.09 [4.2-6.2] | 6.15 +-0.12 | 1.21 |
| Hits | 73 = 3.54 [2.8-4.5] | 4.31 +-0.10 | 1.22 |
| MISS | 32 = 1.55 [1.1-2.2] | 1.83 +-0.06 | 1.18 |
| Share that hurts | 69.5 % | 70.2 % | |
| HP lost a hit | 172 | 172 | |

- All 73 hits of the movement plan's list have their number on the picture. I read the MISSes off every look of the recording and checked each by eye.
- One run's contacts vary by 0.60 a minute. 1 of 23 runs was as low as the live hunt.

**2. BY SITUATION** (live n = a minute | simulated; in brackets, contacts a minute OF that situation)

| | live | simulated | Ligator live / sim | Necki live / sim |
|---|---|---|---|---|
| Travelling shot | 44 = 2.13 (8.9) | 2.08 (9.3) | 1.79 / 1.70 | .29 / .38 |
| Shot in place | 20 = .97 (6.2) | 1.26 (8.0) | .73 / 1.08 | .19 / .18 |
| Standing, walking | 19 = .92 (3.1) | 1.11 (3.8) | .53 / .75 | .29 / .36 |
| Landing from another floor | 12 = .58 (9.7) | .83 (14.6) | .39 / .64 | .10 / .19 |
| Rope's top, off a rope | 8 = .39 (4.3) | .58 (5.5) | .34 / .44 | .05 / .14 |
| On a rope | 2 = .10 (.7) | .23 (1.5) | .10 / .17 | 0 / .05 |

- No row is outside chance by itself (z -1.2 at most). Six live MISSes have no tracked mob, so the kinds do not add up; four of them are on the ground floor, in the grass.
- **The likeliest single class is the way down through the air:** touched 12 of 53 live, 39 % simulated (z -2.4). With about 8 classes asked, that is not proof.
- **By floor:** the live bot was on the ground floor 18.7 s a minute, simulated 15.6. That mix explains only about 2-3 % of the contacts.
- **Classes:** I looked at a random dozen of the movement plan's strips and agree with all 12. My program first differed on about 9 of 73, mostly "in place" against "travelling" and standing against walking. I then took their definition (sideways speed before the contact).

**3. WHERE THE GAP COMES FROM**
- **Bodies within 60 px:** 11.1 mob-seconds a minute live, 13.2 simulated (sd 1.3). Contacts per such second are equal (.46 / .47). Living mobs within 150 px at the shot's key: .63 against .75 (sd .04).
- **Landings under 30 px from a survivor:** travelling 3.24 against 3.89 a minute, in place 1.69 against 2.57. Touched once there: 63 / 62 % and 49 / 45 %, so the same. That is about 80 % of the gap.
- **By what the mob did:** mobs that walked to us 33 live against 52 simulated, both moving 11 against 22, we went into it 47 against 44. The live tracker loses and renames mobs, so "hit before or not" is unsafe.

**RULED OUT**

| Suspect | Number |
|---|---|
| Contact rule | On the live hunt's places, outside safe time, it would tell about 4-5 contacts too many of 105. K3 and CF, held: 0.88 and 1.02, as your 7c |
| Safe time, chains | Next contact at 1.45-2 s: 31 live, 34 expected |
| Hopping mobs' box | Neither kind here hops |
| The present picture's box | contacts -5 +-3 % |
| Top edge 6 px lower | -3 +-4 % |
| Mobs' own walking | Way made after 0.5-4 s: Ligators agree within .05, SW, K3 and CF alike; Neckis further apart, still within about 2 sd on CF |
| A Ligator after our star | Thrown back 18-21 px (engine 17), sets out at 0.6-0.7 s in both. Held 1.0 s: +2 +-4 % |
| Following | Real mobs lag by about 0.25 s of walking and set out away from us 14 %, not 7 %. Mended: -3 +-3 %. No following at all: -10 +-6 % |
| Picture 40 ms earlier | +3 +-3 % (later: not finished) |

- **Dying mobs:** the engine lets no doomed mob touch. The 0 of 18 landings beside a dying mob fits that.
- **Wasted casts, failed moves:** contact within 1.5 s after a wasted cast 20 % (n 120), after one that hit 15 % (n 624). The live bot's extra waste should ADD about 0.1 contacts a minute. Failed moves: 6, 2 with a contact, negligible.

**4. TWO FAULTS OF THE ENGINE**
- **The side a hit throws us.** The engine throws away from the mob's middle. The game throws us against our motion relative to the mob, so when we land past its middle we go BACK.
  - Ten tapes: right in 156 of 219 now, 182 of 219 by the new rule; where the two differ, 42 of 58.
  - The live Swamp hunt: 43 of 65 now, 60 of 65.
  - The bot's older Line 1 and Henesys hunts, not used to find it: 9 of the 11 that differ.
- **The one-way joint** (`game_rules.md` C3) is not built. Mobs walk 83 -> 47 and 100 -> 96, never back.
  - Crossings: 55 and 15 on the three recordings, 0 back. Engine: 0.
  - The closed floor 47 holds two to three times the engine's Ligators, floor 96 about four times.
- **Their effect:** side alone +10 +-4 % contacts here, -2 +-7 % on hunt a; joint alone -4 +-4 %; both +6 +-4 %; both with the slower following +5 +-4 %.

**PROPOSED, not applied**
```python
# world.py _touch: the throw's side
v = self.body.vx - m.v
side = (-1 if v > 0 else 1) if abs(v) > 20 else (1 if self.body.x >= self.x(m, t) else -1)
```
- **Joint:** a mob whose floor ends in a one-way link with a dead end behind it keeps walking on to the next floor, and that floor becomes its own. A working subclass is `_joint` in `variants_.py`; take the joints from the map file (20 maps), not by hand.
- **Checks:** the side on K2, A1, A2 or any new hunt; the joint by mobs per 100 px on K3, CF and SW. Expect both to leave the hits where they are or slightly higher.

**5. FOR TUNING THE BOT**
- Usable for ranking changes that avoid landing beside survivors: the shares by situation are alike and the chance of a touch once there is the same.
- Do not trust the absolute level (about 20 % high), nor savings on ways down and ropes, where the simulator may exaggerate most.

**OTHER HUNTS** (live | today's forecast): hunt 1 26 | 34, hunt 2 39 | 45, hunt a 35 | 52 (z -1.9), hunt b 17 | 16, Swamp 73 | 88. Henesys Hunting Ground II carries the excess too, Line 1 does not. Hunts 1, 2 and a were read from the log, without MISSes.

**WHAT SURPRISED ME**
- The movement plan's Line 1 count (17) meets the forecast; the bot's own log has 11.
- The simulated bot sees every mob behind the grass, the live tracker does not. This is not modelled and I did not measure its effect.

**NOT DETERMINED**
- Why fewer bodies are near the live bot. Chance is still possible.
- One more Swamp hunt of 40-60 min with the same code would about halve the uncertainty. The MISSes of hunt a, read the same way, would show whether Henesys has the same split.

**CONDITIONS, SLIPS**
- Processor only, idle priority. Each simulated run looked for a live hunt first and none was on; the smaller analysis scripts did not look.
- Short analysis scripts often ran beside my two workers, and for about a minute four workers ran. One of my kill commands also ended its own shell; only my processes were stopped. Nothing in a worktree was changed.
- For the held tapes I used the then uncommitted `exam.py`, `recordings.json` and `sim_seen.json`, copied from sim-build.

**FILES** in `F:\dev\maple-corpus\work\simulator-plan\s7\swamp_hits\`
- `telling12.png`: 12 live cases (6 throws, 2 MISSes, 2 overlaps without a touch, 2 joint crossings). `miss1.png`, `miss2.png`, `m3.png`: the MISSes.
- `sim_run.py` + `variants_.py` (runs), `counts.py` (variants), `klass.py` + `table2.py` (tables), `live_texts_all.py`, `overlap.py`, `expose.py`, `down.py`, `side.py`, `side_live.py`, `side_bot.py`, `seam2.py`, `hold.py`, `foll2.py`, `msd.py`.
- `runs\` is 0.9 GB and may be deleted.
