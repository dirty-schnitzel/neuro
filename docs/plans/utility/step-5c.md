# PLAN-utility: Step 5c

Moved word for word from `PLAN-utility.md` (lines 1332-1402 of it) on 2026-12-30. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 41b8451e46185dc4a1bfd1612858e787a548ee71cee7f08d9f19277a04657340

<!-- moved text below, word for word -->
## Step 5c (written 2026-12-29 with the user; written again the same evening): the pet's food, by sight

**Why.** Under fullness 30 the pet is sad; at 0 it disappears (the user, 2026-12-29, verified in the game: "it disappears when 1 fullness runs out"; v83's 5 is wrong here): no loot and no potions by it. A hunt is short and starts at an unknown fullness, so a clock alone does not know it.

**What was measured (2026-12-29, Beeperz's Black Kitty, client id 5000004; scripts and outputs: `F:\dev\maple-corpus\work\utility-plan\pet\`):**
- **The sad recording:** `20261229_174959_card`, a bot hunt of 649 s on Murky Swamp II, fullness 30 -> 14 by the user. While it moved the cat showed `move` and `jump`, never the normal standing pose.
- **The mob fit finds the cat (the user: "why is it not running in the gpu? the pet is already there after subtracting the scene").** The cat's pictures given to `CardFitter` as one more type (42 poses:
  stand0, stand1, move, rest0, jump, hungry, cry, both ways round; `gpufit.py`, `gana.py`), one look every 2 s, 305 looks with a camera: the cat found on 256 (84 %), **sad on 89 (29 %), the longest time
  without it 28 s**. All 47 sad looks of the CPU's picture match are among them; the 42 more were looked at and are real, behind us, grass or a mob (`sheet3.png`).
- **No false sad:** 0 on 183 looks of two hunts with a cat that is fine (`20261228_235429` the Swamp, `20261226_104310` Line 1), the cat found on 161 of them.
- **ALL its poses must be in the table:** with `hungry` alone a walking cat is taken for a sad one (seen share 0.46-0.51).
- **The cost, paired on the same frames (102, twice): +0.5 ms** on a look that has the cat in its table (13.6 -> 14.1 at the idle GPU's clock). The mobs found: 1,160 without the cat, 1,159 with it, 3 looks
  of 305 differ by one mob.
- **A box around us (the user's idea) does not help on the GPU:** a fit of the cat alone costs 6.4 ms on the whole screen and 7.2 in a box of 400 x 125 (its cost is the round trips, not the pixels), and the
  box lost 19 of 256 sightings. On the CPU it did help (8 ms a look in the box): replaced by the fit.
- **From 30 to 0 is about 19 minutes of play:** a look every 2 s is early enough by far.
- **How fast it gets hungry** (for the sleep below): 1 point per 37.5 s active, 75 s AFK (the user's reading; `20261229_165336_card`, the pet menu open: 38.8 and 74.3 s; two bot hunts: 40.5 and 40.6).
- **Not checked in Classic World** (v83 code; the same on https://meowdb.com/msclassic/formulas/pets): one food +30, at most 100; food given at 100 costs 1 closeness.

**What is built:**
1. **The profile:** `[pet] name = "Black Kitty"` picks the client's pictures (`assets build` takes the seven poses of every pet); an `[[item]]` "Pet Food", key `pagedown`, `use = "pet"`. No `[pet]` or no food on the
   bar: no look. The pet's facts above (sad under 30, gone at 0, the two rates) go into `docs/game_rules.md` H6.
2. **The look:** the map's kit gets a second fitter, the mobs AND the cat; one look every 2 s uses it instead of the first, the other 59 of 60 cost what they cost today. No thread, no box, no picture match.
   Its cat is taken out of the fit's list before anything reads it (the trackers, the meters, the players); sad = the fit accepts a `hungry` pose. One sighting is enough. Another player's cat: only one whose
   feet are near our tag counts (the distance measured first, on the recording). The period in config.
3. **The Feed goal** (`brain/utility/feed.py`, a background tap like Potion): sad seen -> after a drawn delay, in a lull (`buff.lull`), 3 foods, their gaps drawn.
4. **The proof:** the count on the hotkey bar falls by 1 for each food. No fall: two more tries, then a log line. No food left: one warning on the dashboard; the hunt goes on.
5. **The sleep:** after a proven feeding no look for 35 minutes (from 100 to 30 takes 44 of play). Not saved: a new start of the program just looks.

**The gate:**
- **Tests first, each seen failing:** sad seen -> 3 taps; a tap with no fall of the count; no food; no `[pet]`; the sleep; our tag not read.
- **Recordings:** on `20261229_174959_card` no more than 30 s without a sad look; on the bot's hunts since 2026-12-26 with a cat fed less than 35 minutes of play before, 0 sad looks; the mobs' tracks the same as without the cat; one sheet of all sightings.
- **Speed:** `bot speed` not moved; a look with the cat at most 1 ms dearer than one without; in a 10-minute hunt no late tick more than without it.
- **Live on Beeperz, through the card:** a hunt begun with the cat under 30: seen, fed 3, the count down by 3, the cat's normal pose after it.

### Step 5c, the build, 2026-12-29: BUILT, fed live 2026-12-30, every gate row met or accepted; waits for the join with 5b
Branch `pet-feed`, pushed. Not merged anywhere. Tool: `tools/perc/card/pet_look.py`; outputs `F:\dev\maple-corpus\work\utility-plan\pet\gate\`.

**As built, where the text above left it open:** the look is `neuro/perception/pet.py`, one code for the host's and the card's fitter; it waits for our tag. Ours = its feet within 200 x 110 px of our tag (sad looks: 134 x 84 at
most). The next food's key goes down only after the last one's fall was seen, 0.3-1.0 s later: on 13 of the user's feedings the count falls 0.42-0.83 s after the key, and the game does not take every faster press (10 in 1.9 s: 3 foods).
**Chosen, no source:** the delay 2-10 s; after three presses with no fall no look for 5 minutes. The sleep is a hunt's: the next hunt looks at once. A `[pet]` written into the file during a hunt counts from the next one.

| Gate row | Result |
|---|---|
| Tests first, each seen failing | MET: they failed before the code; 12 deliberate breaks of the code, each caught |
| The whole suite | MET but for one time limit: 3,299 of 3,303 passed at 538fda1d. 3 lacked the simulator's pictures: passed as they are once `assets/look` was in the worktree (2026-12-29), with every test file that names the pictures |
| `..._with_combat_costs_under_its_line` (0.6 ms) | MET, the limit not raised (quiet PC, P-cores, 2026-12-29, ten runs each in turn, the median of their p50): `utility-build` 0.567 ms, merged `pet-feed` 0.574, with a pet to feed 0.575; over 0.6 in 1 / 1 / 0 of 10: the test stays near its line on both codes |
| `20261229_174959_card`: 30 s at most without a sad look | MET: 28 s; sad on 84 of 288 looks; by eye the sheet shows the sad cat on them, on a few mostly behind grass |
| A cat fed less than 35 minutes before: 0 sad looks | MET: 0 on 2,340 looks of six hunts (Ant Tunnel IV, Line 1, The Murky Swamp II). Five of them began 0-8 minutes after a feeding of ONE food, the sixth (`20261228_235429_card`) 62 minutes by the clock after three: how much of that was play is not known |
| The mobs' tracks the same as without the cat | **ACCEPTED as measured** (the user, 2026-12-29: "both answers confirmed"): not literally the same, no mob lost; no change to the fit for it. See below |
| One sheet of all sightings | `gate\20261229_174959_card_sad.png` |
| `bot speed` | MET, not moved: 65.8 fps (64.5-67.6) beside `utility-build`'s 66.7 (64.5-67.6), five runs each in turn |
| A look with the cat at most 1 ms dearer | **ACCEPTED as measured** (the user, 2026-12-30: "Accepted"; one look every 2 s stays): on average +0.40 ms (The Murky Swamp II) and +0.51 (Ant Tunnel IV), p50 0.36 / 0.53, p90 1.1 / 1.1, p99 2.9 / 2.5, paired on the same 740 frames each; more than 1 ms dearer on 12 / 13 % of the looks (with no cat in either fit: 1 %) |
| The late ticks of a 10-minute hunt | **ACCEPTED as measured** (the user, 2026-12-30: "accept"), not met by the count: the first 590 s of `20261230_111353_card_hunt_1` have 3 of 17,686, last night's 590 s without the feeding (`20261229_235922_card_hunt_2`) 1 of 17,689. Neither of the two more (6.9 and 137.1 s) came after a look with the cat, the only look the feeding makes dearer. Two hunts there without it: 3 of 13,824 in 461 s, 1 of 11,766 in 393 s. In all it had 70 of 28,828: 67 of them after 614 s, while this PC filed the recording |
| Live on Beeperz | MET (2026-12-30, The Murky Swamp II, `20261230_093554_card_hunt_1`): sad seen at 0.7 s, page down at 6.99, 15.13 and 17.60 s, each key up again after 0.10-0.17 s, the count 20 -> 19 -> 18 -> 17 seen 0.62-0.68 s after each key. By the recording (`gate\live_20261230_0935_before_after.png`): the sad pose before it, afterwards only normal ones, none sad on the 20 looks from 20 s on. The next hunt (`20261230_111353_card_hunt_1`, 16 minutes): 472 looks, the cat on 397, none sad, no food given |

**The wait for a lull has an end** (the user, 2026-12-29: "both answers confirmed"; tests first, seen failing): each food needs a lull, so on a crowded map the pet could go unfed. From a moment drawn from `Utility.pet_wait_s` (150-210 s after the sad
look) on, the foods still owed are given without one, their gaps as they are, and one line says so; with our tag not read still nothing is pressed.

**Pull request 5 merged in** (2026-12-29: `utility-build` into `pet-feed`, d5463081, no conflict; the four files both sides changed read by eye). The review's repairs start the brain afresh after a late look and after the guard let go
of the keys too, and that showed a flaw of this goal: a food whose key was down and whose count had not fallen yet was forgotten, so a restart after the third gave a fourth. Fixed (a2d50bbc), tests first, seen failing: its fall now
has its full 1.5 s before the next press; the food's key comes up with the rest. A second one: a food eaten while `[pet]` was out of the character's file counted for the next feeding. The tests of these areas and of the four files:
green, but for the 0.6 ms limit (0.611, four parts running) and the registry's 0.02 s one (0.0202 in the same run; alone three times passed).

**Before the worktree is deleted** two junctions are taken away first, `assets\scene` and `assets\look`: deleting through them empties the main folder's.

**The tracks.** On 62 of the 2,340 looks (and 4 of 288 on the sad recording) the fit with the cat finds another set of mobs than without it, as many more as fewer; without the cat in either, two fits of the same frame never differ
(347 looks). Why the cat's entries in the vote table do that was not looked into; the candidates' limit is not it (45 at most). What the tracker makes of it, on the 25 looks of `20261227_100111_card` that differ: 10 the same, 12 with a mob
"hidden" instead of "live" or the reverse for one or two looks (33-67 ms), 3 the same mobs under other numbers; none lost. Two stretches of 40 s: 47 tracks with and without it; 33 with and 34 without - the one more was a false
dying Ligator which the fit without the cat had made of the cat's own pixels, for 75 looks.

