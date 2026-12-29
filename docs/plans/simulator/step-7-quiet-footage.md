# PLAN-simulator, step 7: footage with few other players: the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


**1. ANSWER**
- **Use (1), the whole: no.** No finished hunt in the bank or any `runs\` folder can replace Beeperz's Line 1 hunt. The quiet hunts of 10 minutes that are not Neuralz on HHG2 are JenkinsJob2's on Perion Street Corner. The engine cannot start their brain, and they hold too few kills.
- **Use (2), the parts: yes, clearly.** The user's own Beeperz recordings on **The Murky Swamp II** (K3, 30.8 min; CF "careful", 21.8 min) are almost free of other players. The map and both its mobs are new to the exam.
- **The same map is my pick for the hunt still to be made.** MV-4b already plans 3 + 20 minutes of Beeperz there, so only the forecast has to be written first.

**2. HOW COUNTED**
- "Not ours" = `s7_gate.py others`: a mob seen alive on 6 looks or more, then dying, with no EXP step of ours within 0.7 s.
- My copy gives 131 for hunt b and 3 for hunt 2, as step 7 does. The stricter `foreign` of `c_windows.py` gives K1 1.13 and REF 3.25 a minute, also as known.
- `foreign` runs high where the victim is often not found (19-23 % of kills on the Swamp's ground floor), so I give both.
- `inventory.py` found 957 hunt or observe folders, 302 of them 3 minutes or longer.

**3. USE (1), finished hunts of the bot**

| Hunt | Who, map | Min | Not ours a min | Result known? |
|---|---|---|---|---|
| `runs\v2\damage_d4` (12-18) | JenkinsJob2 lv 15, Perion | 9.9 | 0.40 (4 of 46 deaths) | yes, in its `analyst\d4_tables.txt` |
| `utility_step2b1b_2` (12-14) | JenkinsJob2, Perion | 9.9 | 0.50 | yes, PLAN-utility: 2,270 EXP an hour |
| `utility_step2`, `2b`, `2b1`, `2b1b` | same | 9.9 each | 0.20 / 0 / 0.10 / 0.20 | not searched one by one |
| `dash_g1\20261218_182251_1` | same | 9.8 | 1.12 | not found stated |
| `damage_d6` (12-20) | same | 5.4 | 0.37 | yes, step-D-6: 4,597 an hour |
| AT4 2026-12-27, longest `100117_card_hunt_5` | Beeperz, Ant Tunnel IV | 17.3 | **7.2** (125) | BLIND, nothing else read |
| AT4, the other pieces of 1 min or more | same | 2.1, 2.4, 2.5, 1.2, 4.1, 1.2 | 7.0, 10.0, 3.3, 10.4, 6.7, 6.0 | BLIND |

- **Can Perion be played?** `maps.about` lists no gap there (fill 16), and today's brain (2563dbf) with JenkinsJob2 ran 60 s on it.
- **Can the old brain? No.** I tried f2527d51, the last brain commit before D-4: `ImportError: cannot import name 'Body' from 'neuro.config'`. 2bc27c43 (D-6) and the earlier ones have no `nav/body.py` and no `places.py` either.
- **What it would need:** the engine's body rules beside the old config, a way round `brain.combat.where` (read in `players/brain.py`, `steady`), and probably the direct screen's delay instead of the card's (I did not check `look.py`).
- **Why it would still be weak:**
  - 11 to 43 EXP steps in 10 minutes. That alone is about +-15 % or more of scatter (my estimate from the counts), against a 15 % gate.
  - That brain cannot change floors: 11-44 `stuck` lines a hunt.
  - JenkinsJob2's throws already miss the exam (0.86).
  - The map had Delinquent Rudolphs on 12-13, an event mob outside its tracked kinds.
  - Others were around: 1.4 on the minimap on average in D-4 (step-D-4), and two in my 12 frames.

**4. USE (2), the user's recordings (all Beeperz)**

| Recording | Map | Min | Not ours a min (0.7 s rule / `foreign`) | Players seen | EXP an hour of play |
|---|---|---|---|---|---|
| **K3** `20261222_205124_card#0` | Murky Swamp II | 30.8 | **0.33 / 0.81** (PLAN-movement: 2 of 521 deaths) | one idle on a rope about half the time; two standing in one of my 12 frames | about 58,600 (976 a min) |
| **CF** `20261226_233516_card#0` | Murky Swamp II | 21.8 | about 0.6 (from the live observer's ticks) | one idle on a rope | about 52,900 (881 a min), played carefully |
| K2 `20261222_173034_card#0` | Transfer Area | 30.5 | 1.77 / 3.05 (PLAN-movement: 17 of 778) | in view 6.3 % of the time | 61,065 |
| M3 `20261127_235920_1#2` | Murky Swamp II | 7.3 | 1.50 / 1.78 | not looked at | 45,244 overall; before the 12-09 patch |

- **The simulator on these maps:** the Swamp has no gap (fill 16; Jr. Necki 272 HP, Ligator 853 HP). Transfer Area has one: Stirges "fly in a made-up way".
- **Work needed:**
  - K3 loads in `c_windows.Tape` as it is, with one line added to `WHO`. It then needs a tape from `exam_tapes.py` and an entry in `recordings.json`.
  - CF needs the same through `tools/brain/cf_lib.py`; its casts are in `movement-plan\careful\prep\S2`.
  - Both have a second replay with the hidden-tag fix (`track_tag\`). Use that one: our place on the ground floor is missing 0.8 / 4.5 % of the time there, against 37 / 43 % on the old one.
- **Not fully blind:** `recordings.json` says the hops and the following were chosen on K3 among others. The throws and the mobs in view on this map are not among the exam's nine tapes.

**5. RECOMMENDATION**
- **Parts:** add K3 first, then CF. K3's rate of play is also a cleaner bar for the user's own 15 minutes than Line 1, if they agree to play the Swamp.
- **Whole:** make MV-4b's 20-minute Swamp hunt the row. Fix the commit, write the forecast at fill 16, then hunt.
- **Doubts:**
  - It was quiet on two late evenings (12-22 and 12-26), which proves nothing for another hour. Count the others afterwards by the same rule.
  - `tag_holes.json` holds only HHG2, while the Swamp's grass hides the tag on a floor that is 30 % of play.
- **Ant Tunnel IV:** it is still blind, but not a fair "alone" test, since others killed there at about hunt b's rate or more. Agree before opening it how a miss will be read.

**6. LEFT OUT, AND WHY**
- **Neuralz on HHG2:** all hunts, as asked. `20261222_103707` (10.1 min, 0 not ours) has only 9 EXP steps.
- **Beeperz on HHG2:** `20261222_162140` (5.2 min, 0 not ours) looked like a second character on a known map, but it was `stuck` for most of the hunt (10 EXP steps).
- **Beeperz on the Swamp, bot:** 12-26 `121504`, `122112` and `122253` are 1.3-1.6 min; `hunts.json` says the first two were played on uncommitted code. The hidden-tag hunts are 0.2-3.5 min, the longest with one cast.
- **Beeperz on Line 1:** `20261226_114012`, 2.7 min.
- **Older brains (v2 / v3):** all of `runs\manual`, and `runs\v2` up to 12-06. The Spearman is refused by the simulator (melee). Quiet claw hunts exist: `20261204_003241_8` (18.1 min, 0.17) and `20261205_002640_3` (Perion, 16.6 min, 0.24). They are brain v2 on the old KeyDriver, a different player that would have to be ported. A sword hunt on A Split Road (`20261129_122124_4`, 0.23) is melee.
- **User recordings with many others:** Ant Tunnel IV K4 6.6, M1 12.4, M2 6.7 a minute; `20261225_092821_card_1` 17.6 and `094536` 4.0 (ticks); Rain-Forest 10.8.
- **Already in the exam:** REF, K1, N5, and JJ2 (0.36 a minute).
- **Not suited:** the walks of under 3 minutes a map; JenkinsJob2's Perion drills (star shape, jump-shot distance); the Spearman's captures.
- **Not opened:** hold-out captures, and the user's own Ant Tunnel IV play of 12-27.

**7. WHAT SURPRISED ME**
- The Swamp's emptiness was already in PLAN-movement and `game_rules.md` ("the user alone"), yet no exam tape uses it.
- Every Ant Tunnel IV recording, the user's or the bot's, has 3 to 18 deaths not ours a minute. It is no quieter than Line 1.
- JenkinsJob2's recording passes "few others" and still fails the throws, so other players do not explain that row.

**8. NOT DETERMINED**
- How many players were on the map out of view: the ticks hold no player records.
- CF by the kept-replay count: I used the live observer's ticks.
- Whether an old brain would run once the import is mended: I stopped at the first error.

No graphics card, one idle-priority process, no live program running at my one check (at the start). Outputs in `F:\dev\maple-corpus\work\simulator-plan\s7\quiet\`: `inventory.py`, `others.py`, `tapes.py`, `tapes2.py`, `tryold.py`, `look.py` and their JSON. `trees\` there holds two engine copies and can be deleted. Worth opening: `k3.png` and `cf.png` (raw card colours, so they look wrong) and `d4.png`.
