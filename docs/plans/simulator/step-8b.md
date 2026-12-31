# PLAN-simulator, step 8b (the app after the sitting): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.
Received 2026-12-28 10:55.

STEP 8b IS BUILT; GATE ROWS (a) TO (d) ARE MET. Commit 429f4549 on sim-build, pushed. No file under `neuro/sim` outside `app/` changed, so 3f59cf4a stays MV-4d's commit.

**The user must close and restart the simulator to get this.** Their window has been open since 10:29 and still runs the old code. I did not touch it.

## How the user does it now (mouse or keyboard)
- **Save a character:** Esc, page Character, change him, then "Save this character".
  - The name is proposed ("Beeperz 35"); the row "a name for him" changes it.
  - An existing name is written over only on a second press.
  - The page Play has a button that leads there.
- **What is saved:** level, points, skills, gear and its numbers, stars, potions, pet, always-on buffs, EXP into the level. The map is not.
- **Choose him, on any map:** page Character, "Choose a saved character ...", pick him, then page Play, "New run". His changes are marked as before. The same list has "Beeperz, as his file has him".
- **Delete him:** the button "Delete Beeperz 35", or the Delete key in the list. Both ask twice.
- **Next start:** if the program starts with the same character, the last one chosen is already in the menu, marked as changed, and a line says so.
  - The run on screen is still the one the command asked for; "New run" plays the saved one.
  - If another character is started, it only names the saved one.
  - "Put everything back", or picking another character, ends the offer.
- **Use him in an experiment:** page Experiment, A or B, arrow to "saved character: Beeperz 35". He plays on the menu's map with nothing else changed. The right side of the page now lists what is changed in A and in B.
- **Watch or film A or B:** on a result, "Watch A or B ..." (W) or "Film A or B ..." (V), then choose.
  - Each side stands with its changes ("nothing changed" / "weapon: Dark Guardian; level: 35; ...").
  - A result with one setting asks nothing.
  - While watching, the picture says "you watch B of <experiment>", then "watching B, 1 x".
  - Esc returns to the result, and the menu's own values are untouched.

## Gate
- **(a) MET.** 39 new test cases, all failing on the old code, all passing now. One more was added afterwards and not seen failing: a one-setting result asks nothing.
  - A and B watched equal the result's settings field by field, except the seed, which is the first run's. Checked in the menu and in the real window off screen.
  - For films, the command gets the right side and seed. No B film was rendered from the menu.
  - The menu's values are equal before and after watching and filming.
  - A character with more than 10 changes comes back equal after a restart and on two other maps.
  - 25 kinds of broken file (bad JSON, a skill, claw, cap, stars, potion or buff that is gone, wrong types, an unknown profile) are each refused with a sentence, in the list, as an experiment's side and at the start. Nothing changes and nothing crashes.
- **(b) MET.** Hashes of `profiles/` are identical in the new test and the existing one; git shows no change there.
- **(c) MET.** All 19 files green, 713 passed, 0 failed, 7 processes at once: app 39, brain 33, draw 50, env 40, exam 6, experiment 38, film 35, held 13, hunt 10, lab 19, look 42, maps 12, measures 20, menu 61, settings 35, setup 17, sheet 67, true 23, world 153.
  - After that pass I shortened the status line (`menu.py`, `window.py`) and ran only app, film and menu again: green.
- **(d) MET.** 16 pictures in `F:\dev\maple-corpus\work\simulator-plan\s8b\`, made with a copy of the user's experiment, and looked at. They showed the watched run's long name cutting off the speed in the status line; mended.

Two existing tests were changed because they asserted the old behaviour: W and V taking A silently, and W changing the menu.

## What surprised me
- "A into the menu" / "B into the menu" on a result still replace the menu's values, as their names say. Unsaved changes are lost there.
- Two new experiments appeared in the user's folder while I worked (12-28 1045 and 1052). My scripts wrote only to temporary folders, so I take them to be the user's.

## Left
- **To know after MV-5:** a saved character is stored as changes on top of his profile. When Beeperz's profile is updated, whatever was not changed in the saved one follows the new profile. The page Saved settings already works this way.
- **For the manager to judge:** I read "offered again at the next start, marked as changed" as "in the menu, but not played until New run", so that a start without options stays the real character.
- Nothing else of the step is open. I did not edit the plan or `docs/plans/`.
