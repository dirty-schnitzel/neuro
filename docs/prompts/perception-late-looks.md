# Late looks on the maps with weather clouds: for the perception manager

Written 2027-01-02 by PLAN-utility's manager at that plan's close. Nobody owns this yet and nothing has been tried.
The numbers are the `speed:` and `rate:` lines of each hunt's `log.txt`; no new measurement was made for this note.

## The problem
The bot looks at the game 30 times a second, so a look has 33.3 ms. A look is **late** when the one before it took too
long and its slot has passed. On Excavation Site III (map 10004132) 10-41 % of the looks are late; on The Murky Swamp II,
a map without clouds, 0.03 %. No hunt is stopped by it any more, and what it costs in play (EXP, hits) was never measured.

## The hunts (Beeperz, through the card, `C:\Users\Yoav\dev\neuro\runs\card_hunt\`)
| Hunt | Minutes | Work of a look, p50 / p90 (ms) | Late looks | Looks a second |
|---|---|---|---|---|
| `20261231_000021_card_hunt_1` | 2.2 | 29.7 / 35.4 | 12.8 % | 29.7 |
| `20261231_000244_card_hunt_2` (recorded) | 1.2 | 32.4 / 38.5 | 30.2 % | 28.8 |
| `20261231_000414_card_hunt_3` (recorded) | 2.9 | 32.7 / 38.3 | 35.3 % | 28.7 |
| `20261231_000746_card_hunt_1` | 3.8 | 32.3 / 39.7 | 31.0 % | 28.2 |
| `20261231_001142_card_hunt_2` | 0.6 | 33.5 / 38.2 | 40.7 % | 28.6 |
| `20261231_001226_card_hunt_3` | 9.0 | 30.9 / 37.4 | 21.5 % | 29.2 |
| `20261231_002129_card_hunt_4` | 15.9 | 29.5 / 35.2 | 10.5 % | 29.8 |
| The Swamp, to compare: `20261231_173013_card_hunt_1` | 5.1 | 22.2 / 25.8 | 0.03 % | 30.0 |

- **The first three ran beside other jobs** (PLAN-utility's step 7, stopped at about 00:07). The last four did not.
- All seven are older than step 7's switch, which made a look 0.5-0.8 ms cheaper on average. The Swamp's hunt has it.

**Where the time goes** (p50 of each part, ms; medians do not add up to the whole):

| Part | Excavation Site III | The Swamp |
|---|---|---|
| `fit` (the mobs) | 10.0-11.7 | 8.7 |
| `clouds` (the clouds found and followed) | 5.0-5.7 | not listed |
| `movers` (moving backgrounds) | 1.5-1.7 | not listed |
| `diff` | 0.6-0.7 | 2.9 |
| `hints` | 1.8, in two of the seven hunts | not listed |

PLAN-moving-scenery.md's estimate for the clouds was about 2 ms, on this PC's own capture and not through the card.
By the same plan, 42 maps carry the `cloud` flag (Perion's region).

## Already ruled out
**The full video memory** was another fault, mended 2026-12-30 (b3ceb45d): every map visited stayed on the GPU, 1.0-1.4 GB
each. It made a look 172-282 ms and stopped two hunts on this map: slow looks are read as a late card (233 and 112 ms,
allowed 30-110). All seven hunts above came after it. It also explains The Burnt Land I's late looks of that day.

## Not known
1. Why the share goes from 10 to 41 % on one map in one night, also without the other jobs: the number of clouds on the
   screen, the mobs, the place on the map, or something outside perception.
2. Whether the clouds make `fit` dearer, or this map's mobs do.
3. Whether the other maps with the flag are as dear. Only this one was looked at.
4. What a late look costs the bot. Without that, how low the share must go is a question for the user. The bar met on
   the Swamp (step 7, row L): p50 at most 23.5 ms, late looks at most 0.1 %.

## To start from
- **Code:** `neuro/perception/clouds.py`, `neuro/card/clouds.py` (the same finder on the card's colours), `neuro/card/fit.py`
  (`_uncloud`, the search under a cloud), the `cloud_*` settings in `neuro/config.py`. The design: PLAN-moving-scenery.md.
- **Footage:** `F:\dev\maple-corpus\card\20261231_000249_card` holds hunts 2 and 3 above (to 66 s, and 86-259 s). It is not
  in the bank, and it has no `crc.npy`, no `numbers.json` and no "ended" line: it was not closed in the normal way.
- **Gate for any change:** `tools/perc/replay/card_same.py` (every look sees the same); speed: `tools/perc/card/cardspeed.py`,
  one GPU job at a time, with no hunt running.
- **Another session is changing the same code:** the branch `animated-backs` (animated backgrounds read on every look;
  `neuro/scene.py`, `neuro/card/scene.py`, `neuro/perception/perceiver.py`, `neuro/config.py`). Measure on top of it once it is
  merged, and ask that session what its part costs a look.
