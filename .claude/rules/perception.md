---
paths:
  - "neuro/perception/**"
  - "neuro/scene.py"
  - "neuro/cover.py"
  - "neuro/capture.py"
  - "tools/perc/**"
  - "tools/loot/**"
---
# Perception and tracking: standing rules

- **One perception:** the scene model (the map drawn from the client files), the scene camera, the difference
  to the frame, the fit of mob sprites over the known scenery, the tracker (`neuro/track/`). No fallback path: a map
  without a clean scene model, or a window that is not native 1366x768, does not start a hunt.
- **The targets** (the user, 2026-11-16): as close to 100 % accuracy as possible for platforms, mobs and the
  player, the picture looked at once.
- **The rate (the user, 2026-12-10; it replaces 2026-11-16's "capped at 60"):** the live bot looks 30 times a
  second. The rate is a variable (`--bot-fps`, a divisor of 60): only 30 is gated, any other is an experiment.
  Recordings stay at 60. No rule counts frames: a window, a speed or a timeout is in seconds. Until
  `docs/prompts/bot-fps.md` is built the loop still takes the newest of dxcam's 60 as fast as it can (~55). The
  measurement behind it: `F:\dev\maple-corpus\work\fps30\REPORT.md`.
- **The reference is a look by eye.** Detection and tracking are graded against labels made by viewing frames
  (`tools/perc/label_eval.py`, labels beside the run or in the bank's `labels\`), never against another tool of
  the same family.
- **Replays decide.** A change to perception is judged by the same recorded looks before and after
  (`tools/perc/replay/card_same.py`: the card's stays and one of this PC's); a live run only shows that it works. Reference
  recordings are lossless (PNG or the bank's video): JPEG is useless for colour-exact work.
- **A death's credit is ours / shared / theirs / unknown, with our share of the HP the meter saw lost** (the drops in
  our hit windows against those outside them; PLAN-tracker step 5, question 8 - the user, 2026-11-26) - not "our last
  hit". EXP is shared by damage and by party: never a kill count or a quality number in the live rule; it is only the
  offline grader on solo captures.
- **Bot speed:** report the `bot speed` line after every change here. When it looks far off, check the machine
  before the code (CLAUDE.md, "Measuring").
- **The chat is minimized** in play and in every recording: its rectangle shows game world, so it is not masked.
  Footage with an open chat gives see-through ghosts there - ask the user to minimize it.
- **Graphics settings, the standard since 2026-11-21:** small damage numbers, own skill effects 20 %, other
  players' 0 %. The recorder cannot read the game's settings: an older capture is at the normal settings.
- **The tracker** keeps a mob by evidence, not by timers (`track/mobs.py`'s header): no timeout is added to it. Drops:
  `drops.py` runs in shadow and nothing reads it yet (PLAN-utility step 4).
- PLAN-moving-scenery.md's step 1 (2026-11-21, branch `moving-scenery` until the user merges it) draws the
  Henesys-side forests' sky in its real colour (the export fix + `assets scene`) and Ellinia's light rays as
  ADDED (`blend`). On code without it the rays are laid over (~20 % of the play area off on The Field South of
  Ellinia): pixel counts of "unexplained" there need a paired before / after. Nothing moves on those maps.
- **A kept replay or a gate is only as current as the local `assets/scene`** (not in git): after a scene rebuild,
  a replay made before it is of another build (HANDOFF.md, open items).
- The plan and its measured experiments: PLAN-perception.md; drops: PLAN-loot.md.
