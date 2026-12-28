# The clearing loop: the log (branch `clear-build`; the order and the rule: PLAN-movement.md, "The clearing loop")

Begun 2026-12-29. Base: c964cdb2, `recorded/Beeperz-2026-12-27` (Steel Titans), The Murky Swamp II, 996 s a run. Kept by the manager after every round; +- = 95 %.

## Step 0 (running)
a. the table of the parts from simulated hunts, b. from the live hunts since MV-4f, c. the base on seeds 1-40, the Swamp and Line 1: waits for the PC.
- Warned by the session "Murky swamp bot likeness simulations" (its message, 2026-12-29, being checked): of the +0.52 s a kill of arriving and leaving about 0.31 is fewer kills a visit (2.13 against 2.91), about 0.21 slower arriving and leaving.

## The queue of ideas
More come from the other session (the user, 2026-12-29: "the other session is searching for more ideas to get that exp and will send them to you, you add them to the loop"). Each gets a line here when it arrives: the idea, whose, the
evidence with its n, the part it should move, what binds against it. The order of trying is the manager's, by the seconds left in the part; the rule for keeping one is the same for all, and an idea dropped untried is written down with the reason.

| # | Idea | From | Evidence | State |
|---|---|---|---|---|
| 1 | Leaving: the last shot carries us toward the way out; the way on ready when the killing star is in the air | the user's order | +0.29 s a kill live, before MV-4f | its cause is being looked for |
| 2 | Arriving: the first target chosen and faced in the air or on the rope, the attack key timed for the landing | the user's order | +0.23 s a kill live, before MV-4f | what MV-4f left is being measured |
| 3 | The order of the mobs: one sweep from the way in to the way out | the user's order | none measured | waiting |
| 4 | Fuller platforms (more kills a visit), in a general form, no list of one map's floors | the user's order | the ring: EXP +2.9 +-2.0 % and +2.4 +-2.2 % | waiting |
| 5 | Judge the loop with the new gear instead of Steel Titans | the likeness session, batch 1 | 22 pairs, the Swamp: 57,182 EXP an hour, +16.6 +-4.0 % over the old gear; a Ligator 2.00 shots, not 2.98; roads cost more than shots there | NOT an idea but a change of gear: the user's to say, asked 2026-12-29; until then Steel Titans. That session drafted the order's text and says the gear was its own choice, not the user's word |
| 6 | Fewer shots that hit nothing: no shot at a mob our star in the air already kills; no shot too early or to the wrong side | the same | new gear 11.7 % of the shots, old 10.5, the user 10.0; 974 dry shots in 15 old-gear hunts: 22 % with a killing star in the air, 34 % followed by a hit within 1.2 s, 44 % neither; ceiling about 8,000 EXP an hour | smaller since batch 2: live 7.9 % (n 3,283) against the user's 7.0 (n 2,171). Left to win: a mob ahead at our height under 60 px (47 an hour, the user punches there) and one 60-130 px too high or low (7); beyond the user's rate: asked first |
| 7 | Ropes: grab higher; leave sooner when the exit is free; a jump or a drop where both lead there | the same | old gear, simulated: bot 210 trips an hour of 2.18 s, the user's ONE hunt 188 of 1.56; live 9 s a minute against CF 8, K3 5 | WITHDRAWN by its author, untried: live, the trip up without the standstill 2.01 s (the bot) and 2.07 (the user), caught at 74 and 69 px; the gap was the user's one simulated hunt. Left: ways without a rope 1.02 against 0.77 s, about 1 % of the time |
| 8 | Zones: which set of the Swamp's floors pays most, by the option "marks", no code | the same | none | DROPPED untried, its author's withdrawal: 16 mobs in all over 26 spawn points, floors nobody visits fill up and starve the rest |
| 9 | Haste to level 20 (now 1): a matter of skill points, not of the bot | the likeness session, batch 2 | by the sheet: walk 187.5 instead of 162.5 px a second, climb 150 / 130, jump 603 / 554; Claw Mastery at any level leaves a Ligator at 2.00 shots; not run | no round here: that session simulates levels 1 / 10 / 20 itself, the user decides |
| 10 | THE GENERAL FORM OF 4: expect mobs on a floor by the time since we left it; one left under 20 s ago is nearly empty | the same | simulated: a visit to a raised floor earns 1.8 / 9.6 / 12.2 / 13.9 / 15.0 EXP a second with 0 / 1 / 2 / 3 / 4 mobs at landing; landings with 0 or 1: the bot 35 %, the ring 18, the user's one hunt 24; under 5 s away 9.7, over 60 s 14.1 | waiting; "20 s" may not stand in the code: it comes from the map's spawn rule |
| 11 | Shot rhythm: a held key for the second shot at a mob that needs two | the same | gaps under 0.1 s between two shots on one ground: the bot 20 %, the user 35; its guess +1 to +3 %; a hold from the air alone gave nothing (MV-4f) | waiting; the rhythm stays the user's own, never faster |

By the same message, time with the new gear: shooting 35.6 %, walking up 25.3, travelling 19.3, ropes 14.6, else 3.4, waiting 1.8 (old gear 40 / 24 / 17 / 13 for the first four; the user, old gear, 48 / 26 / 15 / 8). Not checked by the manager. Scripts: `likeness_swamp\leads.py`, `dry.py`, `build.py`, `newgear.py`. Batch 2 (2026-12-29) took 7 and 8 back and made 6 smaller; its scripts: `refill.py`, `live3.py`, `mine2.py`, `mine3.py`, `haste.py`.

## The rounds
None yet.
