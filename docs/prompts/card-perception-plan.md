# The card perception plan session (PLAN-card-perception.md, rewritten): prompt

Run as: a planner (Fable, max), in the worktree `C:\Users\Yoav\dev\neuro\.claude\worktrees\card-p1` (branch `card-p1`;
`dev` is merged into it; it has no `.venv`: run the main folder's `.venv\Scripts\python.exe` from it). It REWRITES
`PLAN-card-perception.md` - PROPOSED until the user's OK, nothing built in `neuro/`. The old text moves word for word to
the end of HISTORY.md. Delete this file once the plan is written (it stays in git).

## The goal
The bot plays on the challenge server: a second PC with no software of ours, seen only through the MS2130 HDMI card.
Today's perception compares exact pixels, and the card changes them. Find, by prototype and numbers, the SMALLEST
change that lets perception run on the card's picture and fill the same facts, so that the tracker, the brain and the
motor do not know which picture they got.

## Decided by the user
- 2026-12-15: the scope is the challenge server only. Assume the official Classic World client and server behaviour: the
  files match the current version and its events. No third backend, no "good card".
- 2026-12-15, the speed: "The absolute lowest limit imaginable is 30fps, our current bot chosen run speed. stay above to
  get at the very least stable 30". So the WHOLE tick (the card's read, perception, the tracker, the brain) fits in
  33.3 ms in its slow ticks too, not only in the median. Propose a margin from your measurements; the user approves it.
- 2026-11-30: Ant Tunnel IV style maps, the assassin; the Lie Detector and the drops are in the first version; the
  tracker, the events, the brain and the Motor stay as they are: a change to tracker code is a numbered finding the user
  approves. Host play does not change.

## Already measured - read it, do not measure it again
1. **PLAN-second-pc.md, "Findings" (P1 and the footage), 2026-12-15.** Tools `tools/hw/p1_model.py` (`card()`: the model
   of this card; on two game frames it was not fitted on: p99 2, max 3 levels) and `p1_undo.py` (the sharpening undone
   on the incoming frame: within 1.5 levels except beside clipped pixels, 5-8 % of the window; 0.23 ms). In short:
   BT.709 limited range; colour at half width, 1/4 1/2 1/4 around the even pixel; brightness sharpened along the row by
   0.227 and clipped; no noise; 1:1; 60 a second.
2. **The old plan's "Findings" (2026-12-08):** today's perception on 16 GUESSED card models. Its tools
   `tools/hw/cardsim_*.py` (a simulated kept replay, the readers compared frame by frame, the trackers' graders) are the
   ones to reuse; its numbers do not hold for this card: no variant had the sharpening or the 1/4 1/2 1/4 filter.
   Outputs `F:\dev\maple-corpus\work\card-sim\`.
3. **The plan for the old MJPEG card** (`git show card-plan:PLAN-card-perception.md`, prototypes `tools/perc/card/` on that
   branch; its design is dropped). Three results to check on this card and reuse: the camera found on 6,000 of 6,000
   frames with the scene converted to the card's picture; the HUD and own-tag readers with their code unchanged (the HUD
   with the colours corrected); its table of the facts the tracker needs and what each empty one costs.

## The footage (read only)
`F:\dev\maple-corpus\work\second-pc\20261215_card_walk\` - the whole 1920x1080 desktop, H.264 lossless yuv422p (the card's
own planes), the game's client area 1366x768 at x 263, y 142: an ODD column, so a colour pair straddles the window's left
edge. Neuralz, Rogue lv 11 (no profile and no tag picture of this character exists yet).
- `walk3.mkv`, 14.1 min: the Henesys side, Ellinia's forest, Perion; 17 loading screens; damage numbers at the normal
  size; the minimap collapsed for the first ~50 s; stutters in bursts (the second PC is very old: the user's reading).
- `farm2.mkv`, 6.0 min: Perion Street Corner; the standard graphics settings from about second 80 (windows are open over
  the game before it); Delinquent Rudolphs (a Christmas event mob the tracker does not know) from about second 150; two
  loading screens, at 237 and 240 s. The bank holds the same map exact: `20261210_001917_1#0` (JenkinsJob2, 16.6 min).
- **No keys were recorded, and MP is full in every sample of farm2:** casts, and the events that need our keys, cannot be
  graded on it. No card frame has an exact twin: what it shows is graded by eye (labels.json, Claude's labels).

## What to find out, in this order
1. **What breaks, per reader**, on frames through the REAL model: put `p1_model.card()` behind the cardsim tools (the
   window at an odd column) and replay the bank's captures three ways - the card's picture as RGB; the same with the
   sharpening undone; the exact frame. The scene camera, the explained share, the fit, drops, HUD, slots, tags, meters,
   the minimap dot, the Lie Detector, then the trackers' graders. This table decides how big the plan is: a reader that
   loses nothing is left alone.
2. **The halved colour:** what is compared tightly, what loosely, what not at all. The hard case is a sprite's edge: the
   card mixes colours AFTER the sprite is drawn on the scene, so the two cannot be converted apart there.
3. **The clipped pixels** (brightness at 0 or 255, and their neighbours along the row): left out of the comparison or
   compared another way; what it costs on a dark map (Ant Tunnel IV) and a bright one (Ellinia's forest).
4. **Does it hold on the real footage?** The best variant on walk3 and farm2: the camera's lock and share map by map, mobs
   and our feet against by-eye labels, the HUD's numbers. First check that today's export matches each map. A loss on
   real frames that the simulation did not show is the session's most important finding.
5. **The speed:** ms a tick, p50 / p99 / max, the card's read included (cv2 over DirectShow gives even gaps: p50 16.7, max
   18.6 ms over 600 frames; an ffmpeg pipe does not), one GPU job at a time.
6. **The order against PLAN-utility:** where the card's frames and perception come in so that step 7 (`world.py` deleted)
   does not undo them, and whether the old step 3 (the Perceiver split into source / backend / memory) is needed at all.

## What the plan must hold
The measured findings; then the smallest list of steps, each with a gate in numbers (on real card footage where that is
possible), the stop rules, one executor prompt a step, and the footage each step needs. P4 (the delay from key to
picture, PLAN-second-pc) and Lie Detector footage through the card are still to be done: name the step that needs each.

## Rules
Nothing in `neuro/`; prototypes in `tools/hw/` or `tools/perc/card/`; outputs in
`F:\dev\maple-corpus\work\card-perception\` (F: has about 95 GB free); a new kept replay in its own folder. Other sessions
run in the other worktrees: no GPU job while one of them measures speed. A missed number is a finding, not a workaround.
Ask the user game questions directly. End with the `handoff` skill.
