# PLAN-dashboard: Step 10

Moved word for word from `PLAN-dashboard.md` (lines 899-924 of it) on 2026-12-20. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: ca786444d5d723117d680bbeac19edbe2c63c27af7751b0b36c9459ced21d5bd

<!-- moved text below, word for word -->
### Step 10 (2026-12-20): DONE on `dashboard-build` (7fbad78), every gate MET
`utility-build` 2874a35 merged in at the start (c2b6a48, no conflict). Outputs: `F:\dev\maple-corpus\work\dashboard-plan\step10\`
(`same_view.py` + `same_view.txt`, `sheet.py` + `control_states.png`).
- **What was built:** `channel.py`: `control` appended to `KINDS` and `PHASES` (the bot's side: nothing else). The
  board: no Abort button in any mode; Control (style "orange" = the theme's accent, the Character button's bad-file
  style) in Abort's exact place (327, 44, 102, 33 in the Controls), `GameButton.lit` (drawn pressed in, the face bright,
  a ring of the top line's colour) while `about.keys` is `user`; a click sends `control` with an empty argument. With
  `about.hunts` a card serve offers Hunt / Mark / Mode in "observing", Stop in "hunt starting" / "hunting" / "paused" /
  "control", Flag and Control in those and in `POLLED`; Record and Rec stop dimmed. Control is offered also to an
  observing card program whose `about` has `keys` (card-hunt step 1's program, to try it outside a hunt); step 6b's
  lists are unchanged without `keys`. `view.py`: in the phase "control" Combat and EXP say "control: the user plays"; a
  card hunt's snapshot in a hunt phase is shown as the host's; the Status adds "L 63 ms" from the snapshot's TOP-LEVEL
  `L` (seconds). `tools/dash/client.py press KIND=ARG` (`control=on`); `tools/dash/card/standin_hunt.py` (G10.2's
  stand-in owner, C3-C4's switching, no card, no board).
- **G10.1 MET:** the dashboard's and the channel's tests 88 passed (new: the old names' numbers and a command written by
  step 6b's code; Control in Abort's place in the three modes; the card hunt's offers by phase; one click = one
  `control` with "", lit on `user` only, 0 top-level windows; the "control" words and L). Checked to fail with the lit
  line removed. A run recorded before this step replays as before: every snapshot through step 6b's `view.py` and
  today's, every model compared - the host run `runs\v2\dash_g1\20261218_182251_1` 17,648 of 17,648 equal, the card
  observe run of G6b.3 18,001 of 18,001 (the Status's new `late` key, empty there, set aside). Not run: the whole suite
  (no brain or perception code changed), `bot speed`.
- **G10.2 MET** (the user, on the real board with the stand-in: "Bravo G10.2 full pass").
- **For PLAN-card-hunt step 2 (the seam):** the dashboard reads `L` (s) and `age_ms` at the snapshot's top level -
  `link.snapshot` does not carry `timings` through, so that step puts them there. PLAN-card-hunt's "For the dashboard's
  manager" item 2 still lists Abort among the offered buttons: replaced by the user's decision (no Abort button).

