# PLAN-card-perception - APPROVED 2026-12-15 (rewritten for the MS2130; the user's answers: "Decided by the user")

The bot plays on the challenge server: a second PC with no software of ours, seen only through the MS2130 HDMI capture
card. This plan makes perception run on the card's picture and fill the same facts, so the tracker, the brain and the
Motor do not know which picture they got. Nothing is built in `neuro/` yet. The text of the earlier versions is in
HISTORY.md ("PLAN-card-perception.md as it stood before its rewrite").

**The answer in one paragraph.** Today's code cannot see through the card: its scene camera is lost on 12,299 of
12,300 frames. But the card is a fixed, noiseless and linear filter. So instead of repairing the incoming frame we pass
the EXPECTED picture (the scenery, and each candidate mob drawn on it) through the same filter and compare there. A
prototype of that (`tools/perc/card/`, `neuro/` untouched) finds the camera on every look of 8.8 minutes of real card
footage and 221 of the 231 mobs labelled by eye that the maps' lists hold; 5 of the 10 others stand under a rectangle
today's code masks. The trackers' code did not change by a line. It costs 2-3.5 ms a tick more than today's perception.
What it looks like: `F:\dev\maple-corpus\work\card-perception\sheet_real.png`.

## Decided by the user
- 2026-12-15: the challenge server only; official Classic World client and server behaviour; no third backend.
- 2026-12-15: at the very least a stable 30 looks a second: the whole tick fits in 33.3 ms in its slow ticks too.
  Later that day: "you have explicit approval to ignore latency caused by lost tag and proceed, wide maps will be fixed
  down the line".
- 2026-12-15, the answers to the plan's four questions ("the plan can proceed"):
  1. **Speed:** the gate is a limit on the card version's own speed ("it should be set for the card speed"), set from
     measured runs "so it doesn't fail without reason". Today's speed without the card is measured beside it only to know
     the card's share. The numbers: finding 5, "The gate's measurement".
  2. **PyAV:** "yes install" - step 1 installs it in `.venv` without asking again.
  3. **The gates with their weak spots: accepted** for the first version ("a non issue"): faint fading mobs and slivers
     under 100 px often missed; late ticks on maps with weather clouds; the card's live read measured first in step 1.
     The Delinquent Rudolphs may be missed: the user adds them to the map's kinds later.
  4. **walk3 and farm2 are from the challenge server.**
- 2026-12-15, step 1's additions: the key log "is ok"; "add an item to check the arduino delay and if it can be sped up,
  playing through the card + forward-keys has noticeable delay (still playable)". The user plays at this PC: `neuro forward
  --arduino COM8` for the keys, ffplay on the card for the picture (so ffplay holds the card: one program at a time).
  "the recording + ffplay + arduino was horrible latency wise, even worse than just ffplay" (the recording of 2026-12-15:
  one ffmpeg process wrote the lossless file and fed an sdl2 preview): the recorder's window must not be slower than ffplay.
- 2026-12-19, step 4 with Neuralz, not Beeperz (the user's OK of the plan manager's proposal): Neuralz, level 12, Lucky Seven 3 on Space,
  the plain throw on Q (`profiles/Neuralz.toml`), farms **Henesys Hunting Ground II** (10001011; a scene model exists) - a map Neuralz can farm,
  with little in front of the character. The gate rows stay; Ant Tunnel IV is covered by steps 2-3's simulated replay and graded live later, when
  Neuralz gets there. The footage is recorded by the user alone; the delay is measured by step 4's session right after it, the same day, with
  nothing replugged or restarted in between (P4: steady for an hour then, about 89 ms).
- 2026-12-19, step 4's answers: the false-mob row with the inventory window's looks left out ("accepted": 0 false outside it); the Lie Detector row
  "I will grade them when we get them and not block" (hard to get on the challenge server); the feet row graded against the tag's middle ("yes grade the
  feet against tag middle"), its 90.0 % "accepted" - **step 4 CLOSED**.
- 2026-11-30: Ant Tunnel IV style maps, the assassin; the Lie Detector and the drops are in the first version; the
  tracker, the events, the brain and the Motor stay as they are (a change to tracker code is a numbered finding the user
  approves); host play does not change.

## Words
- **Host**: the game on this PC, grabbed exactly. **K**: the card's own picture of the game window - brightness Y for
  every pixel, the colour values U and V once per two pixels of a row. **Through the card**: a picture we computed (the
  scene, a sprite, a hotkey's icon) put through the card's filter, so that it can be compared with K.
- **Exact replay / simulated replay**: the same bank capture seen by today's code, and by the prototype after the card's
  model was applied to each frame. **Real**: `walk3.mkv` and `farm2.mkv`, recorded through the card.
- **SEEN**: a mob's pixels that show the mob (`perception/fit.py`).

## Findings (2026-12-15; tools in `tools/perc/card/` and `tools/hw/`, outputs in `F:\dev\maple-corpus\work\card-perception\`)

### 1. What breaks in today's code (`tools/hw/cardsim_*.py`, `card_damage_lie.py`; outputs `damage\`)
Three sections (Ant Tunnel IV 90 s, Perion Street Corner 90 s, The Field South of Ellinia 25 s: 12,300 frames), the real
card's model, the window on an odd column, against an exact replay made by the same code.

| Reader | The card's picture as RGB | The same, sharpening undone first |
|---|---|---|
| Scene camera | **lost on 12,299 of 12,300** | found on all, exact place |
| Share of the world the scene explains (exact 0.94-0.97) | - | 0.28-0.40 |
| Mobs found | 0 | 21 / 2 / 24 % on the three maps; none false |
| Drops; the mobs' HP meters; the 8 hotkeys | none; none; none | none; 20 % with no fill; none |
| HP, EXP numbers | nothing lost | nothing lost |
| MP number | **wrong** on 604 of 5,400 (1004 read as 100) | depends on how the halved colour is spread back (finding 4) |
| Our name tag | 0.3 % lost, places exact | the same |
| Other players' tags | 81-90 % found, many false | 74-93 % |
| Lie Detector titles (bar 0.75) | gold 0.757, one frame under | as exact (0.848); best without one 0.58 |
| Minimap dot | within 0.2 px | within 0.2 px |

So undoing the card on the incoming frame is enough for the readers of text and for the Lie Detector, and not for
anything that compares with the scenery or a sprite.

### 2. The card's arithmetic (`tools/hw/card_exact.py`; outputs `card_exact\`)
Brightness: **every byte reproduced** on the two game frames that were not used to find it (1.05 M pixels each). U and V:
99.5-99.9 % equal, the rest off by 1. The prototype uses the simpler fitted model of P1: its prediction is within 2.1
levels on every pixel of those real frames, sprite edges and clipped pixels included.

### 3. The comparison in the card's picture (the design below), simulated and real
**Simulated, the whole Ant Tunnel IV capture (`20261126_202434_4#0`, 392 s, 23,537 frames), against the exact replay:**

| | Exact | Through the card |
|---|---|---|
| Scene camera | 23,475 frames | the same frames, 0 px off |
| Share of the world explained | 0.943 | 0.937 |
| Mobs (one mob on one frame) | 153,957 | 97.7 % found, 381 extra (0.25 %), 2 of a wrong kind; feet 0 px off at p99 |
| Drops (one drop on one frame) | 644,874 | 97.0 % found, 1,438 extra (0.2 %) |
| HP, MP, EXP; the 8 hotkeys | all | all the same, none wrong (23,537 frames; 188,296 readings) |
| The mobs' HP meters | 4,631 | 4,626 found, the same fill on all but one |
| Our name tag | 22,071 | 83 lost, the rest to the pixel |
| **The trackers:** live mobs found | 97.5 % | 96.4 % |
| An id kept across a cover | 86.5 % of 446 | 82.7 % of 428 |
| Deaths; credited to us | 249; 159 | 248; 159 |
| Drops tracked | 179 | 180 |
| Casts of Lucky Seven / Haste / Claw Booster | 236 / 5 / 5 | 236 / 5 / 5 |
| Blows by us | 199 | 194 |

- What is missed (`misses.py`): of mobs drawn solid with 200 or more visible pixels 1 of 136,843; with 100-200 pixels
  6 %; with 60-100 pixels 37 %; fading mobs 9 % at opacity 0.6-0.97, 18 % at 0.3-0.6, 68 % under 0.3. A mob that fades in
  is therefore seen a little later than natively (not measured in seconds).
- The settings hardly matter (`fitsweep.py`: 13 variants of tolerance, vote bar and step size miss 27-35 of 2,316; only
  the coarsest step, 51; the final prototype, with a cheaper fade search and the twin fix below, 38).
- An even and an odd window column give the same (`parity.py`, the whole 392 s capture and Perion's 90 s, 663 frames each).

**Real footage.** The camera on the whole 14.1-minute walk, 17 stays on 16 maps with a scene model, every 6th frame (`walkcam.py`):
found on all but the 2-3 last sampled frames of a stay (the fade into a loading screen); on the 11 stays without clouds
the scene explains 95-99 % of the world within 3 levels. Today's export matches every map. Today's map recognition named
the map of all 18 stays. (Ellinia town has no scene model: no mobs there.)

The whole prototype with the trackers, 30 looks a second (`carddump.py card`, `replaystats.py`):

| Recording, map | Looks | No camera | World explained (p1 / p50) | Our tag found |
|---|---|---|---|---|
| farm2, Perion Street Corner (80-236 s; 241-362 s) | 4,695; 3,615 | 0; 0 | 0.88 / 0.96; 0.92 / 0.96 | 98.9 %; 100 % |
| walk3, The Rain-Forest East of Henesys | 2,235 | 0 | 0.95 / 0.96 | 94.2 % |
| walk3, The Forest East of Henesys | 1,830 | 0 | 0.97 / 0.98 | 91.8 % |
| walk3, The Field South of Ellinia | 615 | 0 | 0.95 / 0.96 | 100 % |
| walk3, two rocky Perion maps (10004070, 10004090) | 300; 2,475 | 0; 0 | 0.87 / 0.95; 0.89 / 0.97 | 100 %; 97.5 % |
| *the same map natively: Perion, `20261210_001917_1#0`* | 59,443 | 0 | 0.86 / 0.96 | 98.4 % |

HP, MP and EXP were read on every one of the 15,765 looks, no value that jumped and came back. Casts and "hit by us"
could not be graded: no keys were recorded.

By eye (`cardlabels.py`; 62 frames over 7 stays, 248 mobs labelled by a helper that saw only the pictures):
- **Mobs of the map's kinds: 221 of 231 found.** The 10 others: 5 under the quest helper's rectangle (masked today
  too), 3 strips of legs at the screen's top edge, 1 in thick cloud, 1 behind our character. (The other 17 of the 248 are
  Rudolphs: below.) Feet within -5 / +5 px of the label in x, 0 / +4 in y (p10 / p90); the labeller's own spread is 0-3 px. 3 of the 221 were
  matched with a mob of another kind in the same spot.
- **No clear false mob:** 12 found mobs had no label; looked at one by one, 8 are real mobs the labeller missed (pigs
  behind grass, two snails face to face), 4 cannot be told (a second mob of one kind in one spot).
- Our tag right on 61 of 62 (the other: under the hotkey bar); HP, MP, EXP right on 62 of 62.

**No loss on real frames that the simulation did not show, but one in a map we had not simulated:** where one mob's
picture is another's plus something (Axe Stump = the Stump's picture + an axe, East Domain of Perion), a visible Stump
dropped out for one look at a time, because the vote gives each shared feature to one candidate only. Fixed in the
prototype (near-ties keep the feature); step 2 carries it as a test.

**Not the card's:** (a) Delinquent Rudolphs are not in the map's list of kinds, so nobody looks for them; with their id
added the fit finds 15 of the 17 labelled ones through the card. (b) On a map wider than its minimap window (The Forest
East of Henesys) the minimap gives the camera a wrong start, as it does natively (HANDOFF row 4b). A search of the whole
map on the scene's landmarks finds it: share 0.97.

### 4. The readers of drawn pictures (`cardreaders.py`)
- **Text, our tag, the Lie Detector, the map's name:** today's code on a BGR picture made back from K (sharpening undone,
  each colour sample repeated over its two pixels - not interpolated: that breaks MP).
- **Hotkeys:** each cell's own composite (keycap, icon, amount, label) through the card, every pixel within 3 levels, or
  no reading. 43,200 of 43,200 readings as exact. Real: jump, the chair, 4 eggs and the two skills read; a cell
  with a cooldown drawn over it is refused, as it would be today.
- **HP meters:** today's frame rule with two bars changed; the green share from the brightness alone.
- **Other players' tags:** real names' letters come out nearly pixel for pixel. What differs is the chat's notices
  ("You received EXP"), which today's reader takes for tags natively too. Not chased here.

### 5. Speed
`cardspeed.py`: the whole tick (the window cut from the raw frame, perception, trackers, brain v2) at the live pace of 30 a
second, 58 s a row, nothing else on the GPU. The ticks of a lost tag (the whole-screen tag look, the minimap search: up to
47 ms, in today's code too) are left out on the user's word, 2026-12-15: "explicit approval to ignore latency caused by
lost tag". ms, p50 / p90 / p99 / max:

| Footage | Today's, exact | Through the card | Over 33.3 ms (today's; card) |
|---|---|---|---|
| **Ant Tunnel IV** | 19.5 / 22.5 / 26.1 / 27.9 | **22.9 / 26.2 / 28.6 / 33.3** | 0; 1 of 1,619 |
| Perion (weather clouds) | 22.0 / 25.7 / 44.7 / 64.6 | 25.0 / 30.6 / 41.2 / 62.4 | 32; 70 of 1,728 |
| Real, farm2, Perion | - | 24.2 / 28.8 / 39.7 / 67.8 | -; 37 of 1,733 |
| Real, walk3, The Rain-Forest | - | 21.5 / 24.9 / 27.9 / 48.8 | -; 6 of 1,703 |

- The slow ticks of the cloud maps are the cloud finder (to 45 ms, about once a second), left as it is on the user's word
  of 2026-12-10. Ant Tunnel IV style maps have none.
- The Rain-Forest's: a hotkey with a cooldown drawn over it is searched again on every look, 17 ms (step 3 fixes it); one
  tick of 30 ms in the tracker, cause not looked into.
- The card's own parts: cut, upload, split, BGR back 1.5 ms; the fit + 1 ms; the rest spread.
- **Not in these numbers:** the card's read itself (another thread; not measured with the tick), the utility brain (0.1 ms
  in its own bench) and the live events.

**The gate's measurement** (2026-12-15, the plan manager; `speed_gate.sh`, `speed_gate.txt`): today's
code and the card version back to back, 58 s a run, lost-tag ticks left out as above; two parts of Ant Tunnel IV three
times each, Perion twice. ms:

| | Today's, p50; p99 (the runs' range) | Card, p50; p99 (range) | The card's share, p50; p99 | Over 33.3 ms (today's; card) |
|---|---|---|---|---|
| Ant Tunnel IV, 6 pairs | 16.8-19.3; 22.6-25.7 | **21.3-23.2; 27.3-29.1** (max 34.7) | +3.0 to +4.5; +2.5 to +4.9 | 0; **1 of 9,635** |
| Perion (clouds), 2 pairs | 21.8-22.3; 45.0-45.3 | 25.5-25.7; 40.5-40.7 | +3.2 to +3.9; -4.6 to -4.5 | 61 of 3,458; 138 of 3,456 |

**The gate set from it (step 3), on the card version's own speed:** p99 <= 31 ms (the worst run, 29.1, plus the runs' whole
spread, 1.8; the 30 proposed first left 0.9 ms) and at most 1 tick in 1,000 over 33.3 ms, over the whole 10 minutes
(measured 0.1 in 1,000). Not in these runs: the card's read in its thread, the live events, the utility brain. **A control, so
that the machine's state cannot fail it:** the same day `cardspeed.py` runs today's code on Ant Tunnel IV (240 s, 60 s long);
its p99 over 27 ms = the machine, not the code: put that right first, then grade.

### 6. Reading the card
- **cv2 does not give the card's planes:** OpenCV 5's DirectShow read returns converted BGR whatever is asked (raw mode
  and YUY2 set in five orders). The conversion clips what the sharpening pushed past the limits. The even gaps P1
  measured (p50 16.7, max 18.6 ms) are cv2's; an ffmpeg pipe gives the raw bytes with uneven gaps (19.9 / 32 / 33.5 ms).
- **Found by the plan manager (2026-12-15), for step 1:** `neuro forward` writes no key log (its hook has only an in-memory
  list, for a bench), and the recorder's own key log sees nothing played through it: the keys are swallowed, and the game's
  window is not on this PC. Without a log step 4 could grade neither casts nor "hit by us".
- **The delay the user feels, what is known (the plan manager):** the board's part is small - key command to Windows seeing the
  key 5.3 ms median, 9.0 max (`docs/arduino.md`, "Timing", on this PC, without `neuro forward`'s hook); of it the 8 ms
  keyboard poll costs about 4 ms on average, a 1 ms poll would save about 3.5 (a firmware build; the 8 ms is the user's
  choice of 2026-12-05, the receiver's own value). Not measured: forward's hook, the second PC, the card, ffplay's window.
- **ANSWERED by the delay session (2026-12-16): PyAV** gives the raw bytes evenly, 18,032 frames with the window and the recording
  running: gaps p50 16.66, p99 16.89, max 18.08 ms, none dropped (PLAN-second-pc, P4). The question as it stood: raw bytes AND even arrival. Candidates: ffmpeg's library inside our process (PyAV: a new
  package, the user's OK 2026-12-15), or the pipe with each frame's time taken from the card's steady 60 a second instead of
  from its arrival. Neither was tried live here.

## Design
```
the card, 60 a second (raw YUY2) -> the newest frame's game window -> GPU: K
   -> BGR made back (sharpening undone) -> CPU readers: HUD, our tag, tags, Lie Detector, minimap   (today's code)
   -> camera on landmarks through the card -> the expected scene (clouds drawn in) through the card
   -> D | the fit | drops | hotkeys | meters  -> FrameFacts + the evidence -> track/, the brain      (today's code)
```
1. **The card is linear, so a sprite's edge is no special case:** card(B + o a (s - B)) = card(B) + o L(a (s - B)), with B
   the scene, s the sprite, a its alpha, o its opacity and L the card's filter. The fit already computes a (s - B) for
   each candidate; L is three small operations along the row. The brightness is clipped at 0..255 on the expected side
   too, so clipped pixels compare like any other.
2. **One tolerance, 3 levels, on Y, U and V.** A pixel counts as known scenery only when the 2 pixels on each side of it
   in the row are known too.
3. **The vote's feature** is no longer a 2 x 2 block of palette colours but a colour pair x 2 rows of the sprite's own
   card picture, in steps of 8 levels, looked up in two grids half a step apart. Votes, cells and rules as today.
4. **Clouds and moving backgrounds** are drawn into the expected scene and go through the card with it.
5. **It is all new files (`neuro/card/`)** that subclass today's classes. In today's files only hooks are added, each with
   today's behaviour as its default. So host play cannot change, and no split of the Perceiver into source, backend and
   memory (the old step 3) is needed.

## Order against PLAN-utility
- Branch `card-build` off `utility-build`: its Perceiver already runs the events live. Steps 1-3 need no game and touch
  nothing that a step of PLAN-utility changes but `perceiver.py`'s hooks, so they run beside it - not while a session
  measures speed on the GPU.
- Step 7 of PLAN-utility (`world.py` and `Fitter.look` deleted) undoes nothing here: both are inherited, and the card
  version loses them with today's.
- PLAN-motor's M4 waits for this plan's step 3 (it names the old step 5) and for P4 (the delay, PLAN-second-pc).

## Steps (one executor session each)
| # | Builds | Gate |
|---|---|---|
| 1 | **The card's frames.** `neuro/card/space.py` (the exact integer model for simulating, the linear part for comparing), `neuro/card/source.py` (raw YUY2, the newest frame and its time; the game window found by itself at any column), `record --card` (raw planes, lossless, readable by `tools/perc/frames.py`), **with the keys played through `neuro forward`** in its keys.jsonl, on the frames' clock (forward keeps the board's port; how the two meet is the session's choice, and forward without a recording behaves as today), **and a live window while it runs** (the card is then not free for ffplay, and the user plays by that picture): it shows the newest frame only, drops what it cannot show, and never waits for the encoder or the disk. The delay itself is measured before this step by its own session (DONE 2026-12-16: PLAN-second-pc, P4): its viewer, `tools/hw/card_view.py`, is the starting point | The model = the card's bytes on P1's pictures 3 and 4: Y 100 %, U / V 100 % within 1. Live 10 minutes: 59.9-60.0 frames a second, no frame's time off the card's own 60-a-second beat by more than 2 ms, none older than 34 ms when taken at 30 looks a second. The window's place right on walk3, farm2 and 3 places the user drags it to, even and odd. A recording read back = the bytes that came in. Keys: 100 presses through `neuro forward` during a recording: each one's down and up in keys.jsonl once, none added. The window open: the frame rows above still met, **and its delay while recording, frame on the card to this PC's screen, no more than the user's plain ffplay's at p50 and p90, and the user's word after 2 minutes of play**. |
| 2 | **The scene side.** `neuro/card/`: landmarks, the expected scene, movers, clouds, the fit and its vote, the drops; a test for the twin pictures (Stump / Axe Stump) | **Simulated, the whole Ant Tunnel IV capture** (392 s) against its exact replay: the camera the same on every frame; mobs found >= 97.5 %, extra <= 0.4 %, wrong kinds <= 10, solid mobs with >= 200 visible px missed <= 10; drops >= 96.5 %, extra <= 0.5 %. **Real, the 62 labelled frames:** >= 219 of the 231 mobs of the maps' kinds, no clear false mob by eye; no visible mob out for one look on East Domain of Perion more often than 1 in 500. Host: `gate.py` identical, `bot speed` within noise |
| 3 | **The readers and the whole.** Hotkeys, meters, tags on the card; `CardPerceiver`; `serve --card --observe` (nothing pressed; the trackers and events run) | **Simulated:** hotkeys, HP, MP, EXP: no wrong value, >= 99.9 % read; meters >= 99 % found, fills equal; the Lie Detector sections as exact. The trackers' graders on the whole capture: live mobs found within 1.5 points of the exact replay, deaths and drops within 2 %, casts the same, the id kept across a cover within 5 points. **Real:** the replays of finding 3 made again: no look without a camera, HUD 100 %, our tag within 1 point of finding 3's. **Speed, live, 10 minutes, the game of the second PC on screen:** without the ticks of a lost tag, on a map without clouds: p99 <= 31 ms and at most 1 tick in 1,000 over 33.3 ms, after the control run (finding 5, "The gate set from it") |
| 4 | **Live, graded.** The footage below recorded and labelled; the delay, measured the same day right after the footage (P4 moved between 70 and 107 ms between replugs and restarts), taken off the frames' times; the trackers' thresholds looked at only where a row misses | On the assassin's card footage against the labels: mobs >= 95 % of the map's kinds outside the masked rectangles, no false mob on 2 looks in a row, our feet within 3 px on >= 95 %; a cast for >= 95 % of the MP steps that are a skill's price; each Lie Detector over the bar on every frame it shows. Any tracker change: a numbered finding for the user |

## Step 1, the build (2026-12-16 / 17; branch `card-build`)
**Built, test first** (`tests/test_card_space.py`, `test_card_source.py`, `test_card_keys.py`, `test_card_record.py`):
- `neuro/card/space.py`: the exact integer model (`card_int`, moved out of `tools/hw/card_exact.py`, which now measures it),
  `sim` (a native window -> the card's bytes, its 2 px of desktop on each side given or flat grey), `k_of` (K cut from a raw
  frame), `yuyv`; the linear `Card` ported from the prototype (its constants in the code, not read from F:), `sim` now exact.
- `neuro/card/source.py`: `card_frames` (PyAV), `Reader` (the newest frame; `take` for the window, `latest` for a look),
  `Locator` and `Window` (below). `neuro/card/view.py`: card_view.py's Direct3D window, moved (`tools/hw/card_view.py` and
  `delay.py` import it).
- `neuro/card/record.py` = `python -m neuro record --card [OUT]`: records at once until its window is closed (or `--seconds`);
  OUT/<date_time>_card (default: the corpus' `card\` folder - never `incoming\`, the bank's filing takes 1366x768): the
  whole 1920x1080 frame as it came, H.264 lossless yuv422p (`CardVideo`, runtime/video.py's writer with its own encoder,
  priority below normal), frames.jsonl (n, t = arrival), window.jsonl, keys.jsonl, crc.npy (each frame's CRC as it came),
  numbers.json, `--looks 30` (looks.npy). `tools/perc/frames.py` reads it: `read` gives K of the window, `Video.raw` the bytes.
- `neuro/card/keys.py` + a hook in `neuro/forward.py` (`Forwarder.tap`, None = as today): `neuro forward` writes the keys it
  types into the running card recording's keys.jsonl. The two processes meet through one file in the temp folder; forward
  looks for it at each 30 ms poll and keeps its last 5 s of keys, so the first keys of a recording are not lost.
- `tools/perc/card/step1.py gate RUN [--typed TEXT]` reads this table's live rows off a recording; `sheet RUN` draws each
  window place. `tools/hw/delay.py`: a run `record` (the recorder's window while it records) and `--out DIR`.

**Readings of this session (for the user's word):**
1. **"The card's own beat" = a line through the arrivals of the 2 s around each frame.** P4's 5-minute PyAV run
   (`delay\jump_000458.times.npy`, 18,032 frames): against ONE line through the whole run 10,946 frames are more than 2 ms
   off (the arrivals wander +-8 ms over minutes: the card's clock against this PC's); against the 2 s line the farthest is
   1.27 ms, none over 2. The short runs of P4 (8 x ~1,700 frames): within 1.79 ms of one line. So a frame's time is its
   arrival; no clock of ours is laid over it.
2. **The window is found on the hotkey bar** (the HUD picture in every capture, the client's own: `slots.Pack.panel`, its 593
   opaque pixels outside the 8 cells and above the status bar's shadow; `slots.signature` alone, 283 px of long lines, took
   1 px to the side for the place): searched on the brightness over the whole frame (12-13 ms), checked in brightness and
   colour, the place with the smallest error. 1 px to any side matches 70-76 % of its pixels against the 90 % needed. The
   bar hidden or half covered = no window. Followed 4 times a second; 3 misses in a row = searched again.
3. **`record --card` records the whole desktop**, so a drag is no cut and "the bytes that came in" holds for the whole
   frame; 10 minutes are about 7 GB (walk3: 0.7 GB a minute). No loading-screen cuts, no Lie Detector look, no mouse.
4. **`neuro forward` must run from this branch** (the `card-build` worktree) for its keys to be recorded.

**The gate, measured so far (no card):**

| Row | Measured | The plan |
|---|---|---|
| The model = the card's bytes, P1's pictures 3 and 4 (`card_exact.py` on `space.card_int`) | Y 100.000 % / 100.000 % exact; U 99.542 / 99.945 %, V 99.478 / 99.488 % exact, 100 % within 1 on both | Y 100 %, U / V 100 % within 1: **MET** |
| The window's place on P1's pictures 3 (even column) and 4 (odd) | (276, 148) and (263, 142), the bar's pixels >= 0.99 as the model's | right: **MET** |
| The window's place on farm2 (100 s, 300 s) and walk3 (300 s, 800 s) | (263, 142) on all four | right: **MET** |
| A recording read back (50 frames over 3 chunk files, a synthetic desktop) | 50 of 50 byte for byte | = the bytes that came in: MET offline, the live row waits |
| Keys (forward's rule driven, 100 presses + a held key) | 200 lines for 100 presses, the held key once, its end marked; nothing without a recording | each once, none added: MET offline, the live row waits |

**The live part, 2026-12-17** (the user; the PC quiet; outputs `F:\dev\maple-corpus\work\card-perception\step1\`: `a`, `b_delay`, `c`). **Every row MET but
one: the beat, 1 frame of 39,576.** The main run `c`: 660 s of `record --card --looks 30`, its window on the play screen:

| Row | Measured | The plan |
|---|---|---|
| Rate | 59.999 a second over 39,576 frames, none missing, none dropped | 59.9-60.0: **MET** |
| No frame off the card's beat by more than 2 ms (the 2 s line, reading 1) | **1 of 39,576: 4.05 ms late** (gaps 20.8 then 12.7 ms, at 86 s); p99 0.50 ms | none: **MISSED** |
| Age at 30 looks a second | 19,789 looks: p50 8.5, p99 15.0, max 16.9 ms | none older than 34: **MET** |
| A recording read back | 39,576 of 39,576 frames byte for byte (CRC) | all: **MET** |
| The window's place, dragged | 5 places held 13 s or more: (305, 97), (499, 57), (501, 253), (47, 83), (466, 60), odd and even; the bar 1.000 / 1.000 as the model's; both corners right to the pixel by eye; lost only while something covered the bar | right: **MET** |
| 100 presses through `neuro forward` | 120 digits typed, 120 downs and 120 ups, in order; Notepad on the second PC shows column 121. The whole run: 325 presses, 650 lines, none twice, none without its pair | each once, none added: **MET** |
| The window's delay while recording (key -> screen, 120 presses each, 8 starts in two alternating rounds, none unseen) | **75.2 / 82.8 ms** p50 / p90 (max 117.9) against `card_view.py`'s **75.9 / 83.9** (max 93.3); the difference's 95 % range over the starts -4.8 to +3.1 at p50 | no more than the viewer the user plays by: **MET**. The bar was ffplay's; the user, 2026-12-17: "go with card view" (they no longer play by ffplay; P4: it is slower) |
| 2 minutes of play | "some lines as usual but nothing too noticable, felt just like card view" | the user's word: **MET** |

- **The late frames are not ours:** a bare loop that only reads the card has them too (1 in 180 s with other sessions on 6.5 cores, 5.1 ms; 0 in 90 s quiet);
  the delay runs had 1 in 7,381 (3.9 ms). Not Python's garbage collector (each collection logged: none near a late frame). The cause is not known.
- **Finding 6's other way, the time taken from the steady beat, does not mend the row:** tried offline on the same arrivals (a causal line through the last 60 frames): the
  late frame 2.02 ms off instead of 4.03, so still 1 over 2 ms, and p99 0.79 instead of 0.50. Not built.
- **ACCEPTED by the user 2026-12-17 ("accepted, close"): the beat row as measured; step 1 is CLOSED.** One frame in 11 minutes whose time is 4 ms late changes nothing the
  trackers read (a look comes every 33 ms); its picture is whole.
- **Found on the way:** the card ran at 61.3 frames a second from 09:29 until its USB cable was replugged (PLAN-second-pc, "The card ran at 61.3"): read the rate before any
  footage. `neuro forward` started from the main folder (`dev`) logs no keys, and only a line in the recorder's console says so: start it from this worktree, and
  look for its line "a card recording runs: your keys -> ...". The whole desktop of the second PC is in the recording: private windows closed first.

## Step 2, the build (2026-12-17; branch `card-build`): CLOSED by the user 2026-12-18 - two simulated rows MISSED, accepted
**Built, test first** (`tests/test_card_scene.py`, `test_card_fit.py`, `test_card_drops.py`, each with the window on an odd and an even column):
- `neuro/card/scene.py` (`CardScene`: the expected scene through the card, the landmarks; `CardMovers`), `clouds.py`, `fit.py`
  (`CardVoter`, `CardFitter`, `CardFitConfig`), `drops.py`: they subclass today's classes; the settings are the prototype's.
- Today's files got hooks, each with today's behaviour as its default (no change of a result): `Scene._mark_seen`, `MoverFollow._sample_seen`,
  `Clouds.clear` (the Perceiver calls it instead of `undo`), `Fitter._voter` / `_search` / `_opacity` / `_packed`, `DropFinder._voter` / `_blocks` /
  `_features` / `_looked` / `_more_inputs`.
- `Card.sim` runs the exact model on the GPU (1.4 ms a frame, the numpy form 145; byte for byte the same, a test).
- The prototype's tools run on the new code (`cardperc.py` imports it; only its readers are still the prototype's, for step 3). The six ported prototype
  files stay until step 3 is ported too, then they can go. New grader: `tools/perc/card/blinks.py` (a mob out for one look).

**The port is the prototype, output for output:** on all 15,765 looks of the real recordings no fact differs; on the simulated capture made with the
prototype's float simulation 0 of 23,537 frames differ (150,384 found, 381 extra, as finding 3). The one addition: a mob's `cloud` number, as natively.

| Row | Measured | The plan (prototype, float simulation) |
|---|---|---|
| Camera, the whole Ant Tunnel IV capture | the same on every frame (23,475; 0 px off) | the same: **MET** |
| Mobs found | **97.39 %** (149,934 of 153,957) | >= 97.5 % (97.7): **MISSED by 0.11 points** |
| Extra mobs | **0.47 %** (730) | <= 0.4 % (0.25): **MISSED** |
| Wrong kinds; solid mobs with >= 200 px missed | 6; 6 of 136,843 | <= 10; <= 10 (2; 1): **MET** |
| Drops found; extra | 96.97 %; 0.22 % | >= 96.5 %; <= 0.5 % (97.0; 0.2): **MET** |
| Real, the 62 labelled frames | 221 of 231; the same 12 unlabelled finds as finding 3's, looked at then | >= 219, no clear false mob: **MET** |
| East Domain of Perion, a mob out for one look (seen with >= 200 px before and after) | 0 of 10,938; from 60 px: 3 of 11,283 | at most 1 in 500: **MET** (before the twin fix: 1 in 71) |
| Host: `gate.py --base eb40664`, all 6 clips | SAME, 100.0 / 100.0 % on each; every fact of 624 frames of 4 maps identical | identical: **MET** |
| Host: the suite; `bot speed` | no failure (3 expected ones, 1 unexpected pass, as before); tick 14.6 ms (eb40664: 14.9) | within noise: **MET** |
| Window on column 263 / 276 (654 frames) | the camera, HP, MP, EXP, hotkeys the same on both; mobs missed 106 / 102 of 4,260 | - |

**Why the two rows miss: the simulation is stricter, not the code worse.** Finding 3's frames came from a float model of the card; these come from step 1's
exact one, which is what the card sends. Against it the fit's linear model is off by more than 1.5 levels on 2.3 % of the scenery's pixels (the float
simulation: 0.8 %), never more than 3.1. Pictures: `F:\dev\maple-corpus\work\card-perception\step2\`.
- **Missed (`missed.png`):** 3,385 of the 4,027 are fading mobs: 75 % of those under opacity 0.3 (finding 3: 68), 20 % at 0.3-0.6 (18), 10 % at 0.6-0.97
  (9); solid ones with 60-100 px 40 % (37), 100-200 px 8 % (6). The accepted weak spots, a little weaker. (`misses.py` matches within 5 px, hence 4,027.)
- **Extra (`extra_window.png`):** 514 of 734 fall in the 4.3 s the buddy list was open (frames 2925-3182): its orange button passes for 3-5 % of a mushroom.
  Windows over the game are outside this plan. Without those frames: 220, 0.14 %.
- **No setting mends it** (`fitsweep.py`, 480 frames, 3,158 mobs): a tolerance of 2.5 / 3 / 3.5 / 4 misses 93 / 94 / 91 / 91; the expected scene through the exact
  model instead of the linear one 104. So there was no second try, and nothing was tuned. (2.5 leaves 4 extras instead of 12: the button.)

**ACCEPTED by the user 2026-12-18 ("I accept missed rows"): mobs found 97.39 % and extra 0.47 % on the exact simulation, as measured; step 2 is
CLOSED.** For step 3 (the plan manager): its tracker rows were set on the float simulation too (live mobs 96.4 against 97.5, 1.1 points of the 1.5
allowed), so it reports them both on the whole capture and without the buddy list's frames 2925-3182, and says which misses come from step 2's two causes.
Step 3's live map (the user, 2026-12-18): **The Rain-Forest East of Henesys** (10001070; no weather clouds; walk3's stay there: finding 5's
"Real, walk3, The Rain-Forest", 27.9 ms p99 with 6 ticks over 33.3 from a hotkey cell under a cooldown - step 3's fix).

**Found on the way: 6 of the 2,082 drop pictures cannot be found through the card, even lying alone** - Sword, Lionheart, Composite Bow, Blossom Antennae, Moonlight
Antennae always, Mokbi Throwing Stars on one of the two column parities. They are thin: fewer than 16 features for the vote. The prototype has the same.

## Step 3, the build (2026-12-17; branch `card-build`): the offline part DONE, the live part waits for the user
**Built, test first** (`tests/test_card_readers.py`, `test_card_perceiver.py`, `test_card_live.py`, on an odd and an even window column):
- `neuro/card/readers.py` (`CardSlots`, `CardMeters`, the tags' letters), `perceiver.py` (`CardPerceiver`, `card_kit`), `live.py` = `serve --card --observe`
  (its docstring says how it works: a run starts by itself on each recognised map, the play window has its own thread, the keys come from `neuro forward`).
- Today's files got hooks, today's behaviour the default: the Perceiver's `_new_slots` / `_new_camera` / `_new_movers` / `_new_clouds` / `_new_meters` / `_upload` /
  `_find_tags`, `tags.find_tags(text=)`; `source.Reader.subscribe`.
- The prototype's seven ported files are deleted (in git until 9c28ab1). New tools in `tools/perc/card/`: `samefacts.py`, `liecheck.py`, `splice.py`, `trackmiss.py`,
  `livecheck.py` (the live process on a recording), `step3.py` (the live gate off a run). Outputs: `F:\dev\maple-corpus\work\card-perception\step3\`.

**The port is the prototype:** 0 facts differ on the 15,765 real looks and on the 23,537 simulated frames.

| Row | Measured | The plan |
|---|---|---|
| Simulated: HP, MP, EXP; the hotkeys | 23,537 of 23,537 each; 188,296 of 188,296, none wrong | none wrong, >= 99.9 %: **MET** |
| Simulated: the mobs' HP meters | 4,626 of 4,631 = 99.89 %; every fill read on both is equal | >= 99 %, fills equal: **MET** |
| The Lie Detector, 5 sections, 1,953 looks, both columns | the same answer as natively on every look | as exact: **MET** |
| Live mobs found (exact 97.50 %) | **96.26 %**, 1.24 points less; without the buddy list's frames 96.29 % | within 1.5: **MET** |
| An id kept across a cover (exact 86.55 %) | 82.86 %; without 82.98 % | within 5: **MET** |
| Deaths; drops (exact 249; 179) | 248; 181, the same without | within 2 %: **MET** |
| Casts: Lucky Seven / Haste / Claw Booster (exact 236 / 5 / 5) | 236 / 5 / 5, the same without | the same: **MET** |
| Real, finding 3's replays again | no look without a camera; HP, MP, EXP on all 15,765; our tag as finding 3's to the look | 0; 100 %; within 1 point: **MET** |
| Host: the suite; `bot speed` | no failure (3 expected ones, 1 unexpected pass, as before); tick 14.6 ms (step 2: 14.6) | not moved: **MET** |
| Host: `gate.py --base 9c28ab1` | SAME, 100.0 / 100.0 % on all 6 clips | identical: **MET** |
| Speed, live, 10 minutes | waits | p99 <= 31 ms, <= 1 in 1,000 over 33.3 |

**The misses' causes** (`trackmiss.py`; 1,961 of 143,855 live mob-frames lost, 167 won): fading mobs 0.95 points, solid mobs under 200 visible pixels 0.38, the buddy list
0.02 - step 2's - and the tracker itself 0.01 (20 frames). Beside the rows: blows by us 192 (exact 196), deaths credited to us 154 (156; without the buddy list 156).
Three drops' tracks ended and began again at one place (exact: 0) though the drop pass saw them on the same number of frames: cause not found.
The exact replay was graded again with today's code (`exact_today`): finding 3's 199 / 159 came from the code before `utility-build`'s star-flight rule.

**The plan's fix for the cooldown was not enough.** A cell under a cooldown is not searched on every look: it changes once in 8 s (Recovery, walk3), and each change cost one
search of 17-20 ms - so once a second changes nothing. The search itself is now 0.3-0.5 ms with the same result (32 of the 160 pixels first; tested against the
whole comparison). The once-a-second rule is built as well. The "one tick of 30 ms in the tracker" was Python's garbage collector walking a loaded map's ~195,000 objects: `live.py` sets
them aside after loading (`gc.freeze`). **For the user: the host's hunt loop has the same stall (not changed).**

**Speed offline** (2026-12-17; the control, today's code on Ant Tunnel IV: p99 25.5 ms, limit 27). ms, without the looks of a lost tag:

| | p50 / p90 / p99 / max | Over 33.3 |
|---|---|---|
| Ant Tunnel IV, simulated, `cardspeed.py` | 21.9 / 25.1 / 27.5 / 32.4 | 0 of 1,622 |
| The Rain-Forest, walk3, `cardspeed.py` (the cooldown running; before the garbage collector's fix) | 21.2 / 24.1 / 26.7 / 49.6 | 1 of 1,642 (finding 5: 6) |
| The same, the whole live process without its window, 79 s (`livecheck.py`) | 21.4 / 23.9 / 26.1 / 29.3 | 0 of 2,292 |
| ... with its window and made-up keys, 78 s | 21.0 / 23.6 / 25.7 / 31.2 | 0 of 2,297 |

Not in these: the card's own read. The window shows a frame 0.6 ms after its arrival (p50; p99 1.5).

**The live part, 2026-12-18** (the user, Neuralz on The Rain-Forest East of Henesys; the control run first: today's code p99 26.4 ms; run `runs\card\20261218_234219_card_1`
in the worktree, graded by `tools/perc/card/step3.py gate`): 600 s of looks, 17,973 looks, the keys of `neuro forward` in it (2,154 key events).

| Row | Measured | The plan |
|---|---|---|
| Speed: p99 without the 919 looks of a lost tag | **27.5 ms** (p50 21.5, p90 24.5; with the look's line written 27.7) | <= 31: **MET** |
| Ticks over 33.3 ms | **8 of 17,054 = 0.47 in 1,000**; 7 of them at 564-571 s, when the game window was not seen and moved (the hotkey search under what lay over the bar, to 44 ms); the 8th the run's first Lie Detector look (36 ms) | <= 1 in 1,000: **MET** |
| HP, MP, EXP | read on 99.99 / 100 / 99.99 % of the looks | - |

- The card during the run: 36,112 frames, 60.003 a second, 1 missing, the farthest 18 ms off its beat (83 over 2 ms). The process' whole line ("141 missing, 282 ms") counts the
  map's loading before the run too: the loading holds the reader thread back. The window showed a frame 0.8 ms after its arrival (p50; p99 1.5).
- Garbage collections: 136, the longest 0.8 ms. The frame's age when taken: p99 2.9 ms, max 16.4.
- **Our tag found on 66.4 % of the looks** (finding 3's replay of this map: 94.2 %): 0 % from 180 to 300 s, 45-49 % from 540 s; 87-98 % in the other half-minutes. The
  run kept no pictures: the cause is not known. The scene camera was found after 7.7 s at the start, then held to the end (205 looks without one).
- The Recovery key (Insert) was unread on 7,659 looks: its cooldown drawn over it - refused, as designed.
- **The user's answers, 2026-12-19:** the tag's 0 % from 180 to 300 s = "sat on a chair behind a tree, expected to miss name"; the window was not moved by the user
  at 564-571 s ("lets proceed"). **CLOSED by the user 2026-12-19: "close step 3".**

## Step 4, the grading (2026-12-19; branch `card-build`): two rows MISSED as written, both for the user
**The footage** (`F:\dev\maple-corpus\card\20261219_002407_card`, Neuralz on Henesys Hunting Ground II, the user alone): 680 s, 40,761 frames, 59.998 a
second, 0 missing, the farthest 1.82 ms off the beat; keys.jsonl 2,276 lines from `neuro forward`. End (the MP potion) pressed 36 times, Delete (HP) never;
`i` (the inventory) 3 times, Esc once. The frozen profile: `profiles/recorded/Neuralz-2026-12-19.toml` (the potion keys: the user, 2026-12-19).
**The delay, right after it** (00:39, nothing replugged; `delay.py keys COM8 card --area 556,212,40,20 --presses 60`, 3 runs, every press seen; outputs
`F:\dev\maple-corpus\work\second-pc\delay\card_step4_20261219\r1-3`): p50 88.6 / 83.1 / 94.4, all 180: **p50 88.7 ms**, p10 79.2, p90 99.4, max 106.5 - P4's hour of
2026-12-17 (about 89) again. **The kept replay:** `carddump.py rec` (new: a `record --card` folder), 30 looks a second, `work\card-perception\replay\step4\` -
20,381 looks, a camera on every one, our tag on 98.8 %, HP / MP / EXP on 100 %. **Labels:** 60 looks spread over the footage (`tools/perc/card/step4.py sheets`),
two helpers that saw only the pictures, 30 each: 470 mobs, 36 unsure (`...\step4\20261219_002407_card\labels\labels.json`; their notes: the next paragraph).
Grades: `step4.py grade` / `casts` (outputs `grade.txt`, `casts.txt`, `casts_delay0.txt` in that folder).

| Row | Measured | The plan |
|---|---|---|
| Mobs of the map's kinds outside the masked rectangles | **fit 414 of 425 = 97.41 %** (the tracker 410 = 96.47 %); 1 wrong kind; 9 of the 11 missed are cut by the screen's edge with feet labelled past it | >= 95 %: **MET** |
| No false mob on 2 looks in a row | **46**: 38 of them inside the inventory window (open from ~313 s to ~510 s over the top left: the fit sees Orange Mushrooms in its empty cells, `false_inventory.png`); the other 8 are real mobs by eye and by their tracks - two overlapping mobs that move apart later (4928, 15230, 15916), two slimes / two stumps (6302, 27592), mobs cut by the top edge (11796: its label 28 px off; 20724: not labelled), 24158 two stumps by the picture (`false_sheet.png`, `false_zoom.png`) | 0: **MISSED as written; 0 outside the inventory window** ("Not in this plan": windows over the game other than the Lie Detector) |
| Our feet within 3 px - **graded against the tag's middle** (the user, 2026-12-19): our place (the tag's middle, its top less 1: `track/us.py`, the host's code) against the labelled tag's top middle | **54 of 60 = 90.0 %**: 2 off by 3.5 px (35148, 39956); 4 with no tag found - 3 hidden (a dropped cap over it 7674, a Slime 14544, the ladder's posts in front 25532: HANDOFF's open item) and 1 clear in a fall (20724, `tag_missed.png`). Against the sprite's base instead: 21 of 58 = 36 % (it moves with the pose: a throw 18-22 px forward, standing 5-7 px to the facing side; `feet_sheet.png`) | >= 95 %: **MISSED** |
| A cast for the MP steps of a skill's price | **223 of 228 = 97.8 %** (Lucky Seven, 8 MP; the keys 88.7 ms later; key -> MP step p5 / 50 / 95 0.013 / 0.106 / 0.22 s); the keys not moved: 228 of 228 (14 "its step late", 0.30-0.33 s) | >= 95 %: **MET** |
| Each Lie Detector over the bar | **none showed** (the best score on any look 0.58) | not graded: needs footage (b) |

- **The labellers' notes:** kind 4 (Shroom) is a small orange-capped mushroom (the brief said blue: the helper went by the sprites); the top floor's scenery
  mushrooms look like Orange / Green Mushrooms but have no face; the Slime's drop looks like a small faceless Slime; the mouse cursor (a white glove) looks like
  a drop; from 26906 to 33088 white bodies show above a platform at the screen's top edge (y 0-8, labelled unsure). "You have used up all of your throwing-stars"
  in the chat at 39268 (654 s).
- **Not rows, seen in the events' report** (`casts.txt`): 91 blows and 21 killing blows judged "another" and 32 % of the whole-EXP kills not `ours`, though
  neither labeller saw another player on the 60 looks - not looked into (the plain throw, Q, 50 presses, has no window in the events: a guess). HP steps 24, MP 310.
- **Our tag on the whole replay:** lost on 254 of 20,381 looks (1.2 %), 49 stretches; the five longest (0.70-0.97 s, at 340-362 s and 646-650 s) are all
  falls with the tag clear (`tag_lost_stretches.png`): the reader looks near our last place and a fall outruns it - M3 saw it on the host (HANDOFF: "the tag
  reader lost us 0.33 s after a fall"). The reader is the host's code (selfpos.py), the card only its picture: not changed (stop rule 4's spirit; no tuning).
- **Answered 2026-12-19:** (1) the false row accepted, the inventory's looks left out; (2) the feet row graded against the tag's middle (above: 90.0 %,
  MISSED); (3) the Lie Detector graded when one comes, not blocking. **The feet row's 90.0 % accepted as measured (the user, 2026-12-19): step 4 CLOSED.**
  Left open (host code, not this plan's): the tag reader loses us in a fall and under a cover.

## Stop rules
1. A gate missed after two tries: stop with the numbers and, where cases can be seen, a picture sheet. No workaround.
2. Step 1 finds no way to raw bytes at an even rate: stop - the user chooses (a package, another card driver path).
3. A host number changes (`gate.py`, the suite, `bot speed`): stop.
4. Tracker, events, brain or Motor code would have to change: stop, a numbered finding for the user.
5. The slow ticks miss step 3's bar with nothing left to cut: stop with the parts' table.
6. A new kept replay goes into its own folder; the bank and `20261215_card_walk\` are read only.

## Footage asked of the user
- **For step 1 (5 minutes at the second PC):** the game window dragged to 3 places, 20 s each.
- **For step 4, recorded by step 1's `record --card`:** (a) **Neuralz on Henesys Hunting Ground II (2026-12-19; it was: the assassin on Ant Tunnel IV)**, 10 minutes of normal farming,
  standard graphics settings, chat minimized, minimap open; 20 s standing still first; 2 potions, some loot, a rope.
  **Played through `neuro forward`, so the keys are logged:** casts and "hit by us" cannot be graded without them, and
  neither recording of 2026-12-15 has any. (b) A Lie Detector of each kind that shows up, from its first second.
- **P4 (PLAN-second-pc): done 2026-12-16.** It is no constant: key -> card frame read 90, 107 and 70 ms (p50) within a day (72 on 2026-12-17,
  after a restart, the game behind Notepad: step 1's 3 x 60 presses are done), and the card alone
  wanders by up to 17. So step 4 measures it again on the day of its footage, right after it (nothing replugged or restarted between), and takes off that day's number.

## Questions for the user
All four answered 2026-12-15: "Decided by the user".

**Kept for later (the user, 2026-12-15), for step 4 and PLAN-motor's M4:** what is the delay when the keys come from the Motor
and not from forward's hook? By the code the Motor skips the hook and the viewer's window; it shares the board (5.3 ms median,
9.0 max), the second PC and the card; it adds the wait for the next look (0-33 ms) and the tick (about 23 ms on Ant Tunnel
IV). To measure with the delay session's tool: a Motor key -> the first card frame that shows it, and picture -> key.

## Not in this plan
Sending keys and the guard without a local window (PLAN-motor M4-M5). Wide maps (row 4b). Event mobs (one line in the
map's list of kinds, for whoever owns that item). Windows over the game other than the Lie Detector. The MS2109.

## Session prompts
```text
Card perception, step N (N = 1..4). Read PLAN-card-perception.md (the findings, the design, step N's row, the stop
rules), .claude/rules/perception.md and the docstrings of tools/perc/card/ - the prototype is the reference and its
numbers are the plan's. Branch card-build in its worktree .claude/worktrees/card-build (made by the plan
manager off utility-build with card-p1 merged in, assets/scene linked; from step 2 on, merge utility-build's newest commit
first); python = the main folder's .venv, run from the worktree. Build only step N, test first: new
files in neuro/card/, in today's files only hooks whose default is today's behaviour. Do not tune: the settings are in
the prototype. Measure step N's gate with the prototype's tools pointed at the new code; no speed number while another
session uses the GPU. Report each gate row beside the plan's number. A missed row: the stop rules. PyAV is OK'd for .venv
(step 1, pinned in requirements.txt); ask before any other package. End with the handoff skill.
```
- **Step 1 (Opus, medium)** adds: "The raw bytes at an even rate are answered: PyAV (PLAN-second-pc, P4; pinned and installed). Start
  from tools/hw/card_view.py: its reader, its newest-frame window, its recorder. The model is tools/hw/card_exact.py (brightness
  exact); the window is found on the HUD's fixed pictures. The keys played through neuro forward go into the recording
  (finding 6). Never start or stop the user's running programs yourself, ask. Prepare everything, then ask once for the user's
  20 minutes with the card plugged in. First in them, since the second PC's cable was replugged on 2026-12-16: the game started again
  (it drew itself shifted in its window), the output 1920x1080, 60 Hz, RGB, full range, and the HUD's fixed pictures equal to the
  model's - else stop. Then tools/hw/delay.py keys COM8 card, 3 x 60 presses into Notepad: does the 70 ms hold after the
  restart? Its number goes into PLAN-second-pc, P4; it is no gate."
- **Step 2 (Opus, high)** adds: "Port cardspace.py, cardscene.py, cardmovers.py, cardclouds.py, cardfit.py and
  carddrops.py. The exact replay is damage\exact (Ant Tunnel IV, whole), the simulated one is yours to make in a new
  folder; misses.py, fitsweep.py, parity.py and cardlabels.py grade."
- **Step 3 (Opus, high)** adds: "Port cardreaders.py and cardperc.py. Beside the port: a hotkey cell that
  cannot be read (a cooldown over it) is searched in full at most once a second. The graders: tools/hw/cardsim_graders.py
  with --truth. Then serve --card --observe, live, with the user."
- **Step 4 (Opus, medium)** adds: "Starts only with that day's delay measured and the footage asked above. Labels first, by a helper
  that sees only the pictures (cardlabels.py's rules; have its 'false' list looked at: the labeller missed at least 8 real
  mobs on 2026-12-15)."

## Status
APPROVED 2026-12-15 (the four answers above). The delay session is done
(2026-12-16; PLAN-second-pc, P4). **Step 1: CLOSED by the user 2026-12-17 ("The live part"): every row
MET but the beat, 1 frame of 39,576 more than 2 ms late, accepted as measured.** **Step 2: CLOSED by the user 2026-12-18** (two simulated rows missed by a little,
accepted as measured: "Step 2, the build"). **Step 3: CLOSED by the user 2026-12-19 ("close step 3"): every row MET, offline ("Step 3, the
build") and live ("The live part, 2026-12-18").** **Step 4: CLOSED by the user 2026-12-19 ("Step 4, the grading"): mobs and casts MET; false mobs accepted (0 outside the inventory window); our
place 90.0 % against the tag's middle, accepted as measured; the Lie Detector graded when one comes. Every step of the plan is closed.**
