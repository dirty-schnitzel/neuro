# PLAN-dashboard: Step 11

Moved word for word from `PLAN-dashboard.md` (lines 934-969 of it) on 2026-12-24. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 25b3f9d01da61e21bf88e6c9d5b39fa4a4834dc1a672a86d922fee2c5b5a3e7c

<!-- moved text below, word for word -->
### Step 11 (2026-12-21..22): DONE on `card-hunt-build` (a6a4e58, 0052ac5, 29ddbc7, 581af2d; pushed); G11.2 MET, G11.1 missed on one row, accepted as measured by the user ("accept", 2026-12-22)
- **Part A, the hold (a6a4e58):** `source.Window.held` = the last place found, kept while the bar is not seen; `where`
  (seen now) is today's, unchanged - the looks and the guard read it. The hole's cut is at `held` (the corner only before
  the first find); the frame block says seen / not seen apart from the corner (`F_UNSEEN`), the Status: "the game window
  is not seen: the hole shows its last place". Every missed look searches at once (12 ms), so a dragged window is held at
  its new place at the first look that sees its bar.
- **Part B, the camera (0052ac5, 581af2d), measured first:** the minimap's camera (map pos - our tag) against the scene
  camera on the kept replays: at most 53 px off (5,042 looks on 47 captures; 7,699 more on the card runs: 54); true
  cameras under a game window match 0.31-0.45 (the Lie Detector stretches); a wrong one 0.20-0.31. The 92 px of
  `151919_card_2` was a WRONG camera: back one floor tile (90 px) over at 0.20-0.24 and followed to the run's end (35 s).
  Built (`scene.SceneCamera`, config `scene_reach` 64, `scene_sure` 0.5): lost or weak -> also looked for 64 px around the
  minimap's camera, the better match wins, a weak one farther than 64 px from it refused; our tag not seen -> swept for
  window by window from the minimap's dot (3 looks a tick, all in 0.8 s); after a loss only a sure match (>= 0.5) brings it
  back; while lost or weak the minimap's canvas is checked at its place every tick (`MinimapLocator.still`) - the user's
  recording went through a portal to Henesys Hunting Ground I, a look-alike of II, where II's Perceiver matched 0.20-0.76
  by II's minimap until this.
- **G11.1:** fake-source tests MET (found, lost, found at the same and at another place, a failed search). The user's
  recording `F:\dev\maple-corpus\card\20261222_002159_card` (257 s; Esc, game windows, the Cash Shop, portals out and back,
  a drag, menus) by `tools/dash/card/gate_11.py hold`: looks and guard identical to the code before (`where` equal on all
  15,396 frames; 13 guard stops each). **MISSED: "0 frames where the hole's place is not the window's" - 58 frames:** 51
  during the drag (191.2-192.2 s; 4 looks a second trail a moving window; held 0.2 s after it stopped), 7 at 205.9-206.8 s
  (below). Accepted as measured.
- **G11.2 MET:** `tools/perc/replay/camera_back.py`: `20261118_232410_1#11` back at the first look after its 6.4 s hole
  (before: never, 22 s); 48 spliced losses on 4 captures (hole / black / a window over scene and minimap, the view 700+ px
  away): 48 back, after 0.00 / 0.03 / 1.00 s min / p50 / max, 0 looks on a wrong camera (before: 0 of 48 back, 234 wrong looks
  in 5 cases). The recording (`gate_11.py camera`): the 4 losses on Hunting Ground II back 0.00-0.23 s after the picture,
  on Hunting Ground I it stays lost. `gate.py`: SAME on all 6 clips (100.0 % both ways). The suite green but
  `test_a_changed_jump_height_rebuilds_the_edges_on_the_worker` once (0.0203 s against 0.02, the known flake; 3 of 3 alone).
  `bot speed` not moved: tick 15.1 / 15.5 / 15.5 ms against 15.1 / 15.5 / 15.0 before step 11. A lost tick: p50 9.2 ms
  (11.6 before), p99 50 (24), max 88 (55) - the canvas search once a second while on another map.
- **Found, not fixed:** the quickslot panel collapsed or expanded slides its bar 20 px: the locator takes it for a moved
  window (205.24-205.99 s at (322, 116), 206.79 s at (322, 102)) - the hole and today's looks 20 px off for 0.75 s, the code
  before step 11 the same. The camera never starts on a map whose minimap scrolls sideways (The Forest East of Henesys:
  the known open item). The recording was made with the chat open.
- Outputs: `F:\dev\maple-corpus\work\dashboard-plan\step11\` (before / after json of each measurement).

