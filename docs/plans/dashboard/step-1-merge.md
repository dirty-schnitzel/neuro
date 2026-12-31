# PLAN-dashboard: Step 1, merged into utility-build

Moved word for word from `PLAN-dashboard.md` (lines 859-881 of it) on 2026-12-20. Not edited after the move: `python tools/claude/file_step.py --verify` on this file checks it.

sha256: 0105300196e2b97ff8c768cd5a69a0d196ebd76700cd735972f4bcc09600c5f7

<!-- moved text below, word for word -->
### Step 1, merged into `utility-build` (2026-12-19, the plan manager; the user: "merge now")
`utility-build` 0862f12 (PLAN-damage D-1 to D-5's measurement) merged into `dashboard-build`, checked, then `utility-build`
fast-forwarded to the merge. Outputs: `F:\dev\maple-corpus\work\dashboard-plan\merge1\` (`base\` = 0862f12, `merge\`,
`same.txt`, `suite.txt`). The two checks the damage plan's manager added: the brain's cost, and the damage plan's own
references with the new moves in play.
- **Conflicts:** `combat.py` twice - `terms()` keeps D-2's `box` (the aimed boxes) and adds step 1's `state` / `due` /
  `turned`; a shot's `Play` keeps D-2's `off` / `lead` and step 1's `self.drawn`. `tools/data/hud_glyphs.json`: `utility-build`'s
  (a superset: the digit 5 as well). HISTORY.md both sides; HANDOFF.md `utility-build`'s side + the day's block. The option rows
  read every field with `.get`, so D-3's step and crossing options pass through them.
- **No decision changed** (`same_decisions.py`): the open loop 428 / 457 / 329 on both (the damage plan's reference) and the nine
  arena runs equal to the digit but the clock's figures. The arena plays the new moves: steps away 99 / 59 / 59 (JenkinsJob2, the
  reference, the final state), one jump over a mob.
- **The brain's cost, the arena's p50 / p90 ms, base -> merge** (run one after the other, 5 processes each):
  JenkinsJob2 0.472-0.484 / 0.563-0.574 -> **0.507-0.520** / 0.594-0.623; the reference 0.426-0.452 / 0.536-0.561 -> 0.453-0.480 /
  0.559-0.595; the final state 0.441-0.451 / 0.547-0.551 -> 0.478-0.488 / 0.579-0.611. The open loop's p50 a stretch 0.246-0.395
  -> 0.256-0.427. About +0.03-0.04 ms, the dashboard's log (Combat's option rows on every tick); **JenkinsJob2 crosses PLAN-damage's
  0.5 ms line.** **The user, 2026-12-19: "I accept 0.5ms if it's the cost of running the dashboard"** - it is (the same decisions, the
  same machine, the log the only difference): the damage plan's brain line is read against this merge's figures from here.
- **The suite:** 1,172 passed, 1 failed - `test_the_brain_with_combat_costs_under_its_line` (20 mobs, 600 ticks: p50
  0.555 ms against its 0.5). Run alone three times on each, alternating: `utility-build` 0862f12 over the line 1 of 3 (0.552),
  the merge 2 of 3 (0.507-0.544) - the line was marginal before the dashboard. On the user's acceptance its p50 line is 0.6 ms
  (a commit of its own; its file 158 passed). `bot speed` 15.7 ms (p90 17.2; not a row).

