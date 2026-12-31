# neuro

A MapleStory end-to-end human-emulation project, on MapleStory Classic World (official GMS Classic, launched
2026-10-21). The goal is twofold (the user, 2026-11-21): to create the most realistic software in the world that
automatically plays in a 2D combat game setting, specifically MapleStory; and to assess the viability and
effectiveness of AI models and other software solutions in mimicking human gameplay. The focus is strictly the
software and its performance: the loss of characters, items or play time is secondary.

The state across the plans and the next step are in HANDOFF.md, loaded at the end of this file; a running plan's
own state is its status block, the plan's first lines. Where everything else lives: the last section.

## Working with the user
- Senior Python test-automation dev (Windows, infra, security QA). Wants evidence - logs, frames, numbers - and
  test-first fixes. Watches every live run and says what they saw. Their game knowledge fixes designs: ask game
  questions directly.
- Reports are short: what was found, the fix, the command. Write them in normal technical English, in full
  sentences: standard software terms are fine. Define a plan's own labels (L5, carry-over 2, stop rule 4) and
  game-specific terms the first time they appear. Lead with the decision the user must make. Do not copy the
  compressed style of HANDOFF.md or the plans.
- Work runs in five kinds of session (claude_architecture.md section 10). Redoing a whole pillar: REWORKS.md first.
  - **Exploratory** (any model): a subject is explored until it is ripe for a plan session.
  - **Planner** (Fable, high or max): measures and prototypes first, then writes PLAN-<topic>.md with a gate per
    step, stop rules and session prompts: PROPOSED until the user's OK, nothing built in neuro/.
  - **Manager** (Opus at high or Fable at medium; `/manager PLAN-<topic>.md`): one per plan, beside its executors from the plan's
    review to its last step, so that small things never cost an executor's big context. It keeps the plan's
    status block true. Its duties: the `manager` skill.
  - **Executor** (Opus, or Fable at medium): follows the plan's steps and gates exactly and stops with numbers
    when one fails - no workarounds. When its question to the user is about cases that can be seen, it draws a
    picture sheet of exactly those cases and names its path in the plan (the user, 2026-11-26: not required - a
    question with nothing to show needs none).
  - **Director** (Opus, high; `/director` in a fresh session): reads every running plan's status block - one
    status table, the user's actions in order, how the plans affect each other.
- Plans, for every session. A plan's live copy is on its home branch (the status block's **Home** line); other
  branches carry older copies: check before reading or citing one. Never read a plan whole: the status block,
  "Decisions in force" and the open step; grep the rest. A session that works on a plan writes its state into
  the plan, not into HANDOFF.md; the director writes the plan's row.
- A planner delegates every measurement it expects to take 3 or more calls (a new script that will need
  re-runs and fixes) to a subagent (Opus or Sonnet, medium): each of its own calls re-reads its whole context,
  ~350K late in a session. A one-call check stays inline, and so does design reasoning. The brief: the
  question, the data (capture, kept replay), what is already ruled out, and no expected answer. The report
  asks for the method, the sample size and the spread (min, max, outliers) - not only the mean - and a "what
  surprised me" section. The script and its output stay on disk (`tools/<area>/`, the corpus's `work\`)
  so the planner can open them when a number decides something. Measurements that are already known to be
  needed go out together, in parallel.
- Discussing a plan session before it runs, Claude helps the user structure it: the goal in the user's words,
  the requirements (what it must output, how good, how fast), what is decided and what is left to the session,
  the user's game knowledge it needs, and what the user supplies first (footage, answers). Claude asks for a
  missing piece rather than filling it in. The result is the plan session's prompt, `docs/prompts/<topic>-plan.md`.
- An executor session whose gates Claude can check itself is started with `/goal <condition>`.
- Do no work that a later step of the plan replaces.

## Git
- Code: work on a side branch; commit and push there without asking once its tests are green. The user merges into
  `dev` and `main`. Never commit to or rewrite `main`. A big change starts on a new branch.
- Docs only (HANDOFF.md, CLAUDE.md, `.claude/rules/`, plans, `docs/`): commit and push straight on `dev`, no
  pytest needed. A running plan's file is committed alone, on its home branch: `git commit -- PLAN-<topic>.md`.
  Never `git add -A` in a worktree another session works in.
- The main folder can be behind `origin/dev`: when the current state matters, `git fetch` and read
  `git show origin/dev:HANDOFF.md`.
- Commit subjects stay under 72 characters; the details go in the body.
- No Claude attribution of any kind in commits or PRs. The commit email stays the GitHub no-reply address set in
  .git/config.
- Other sessions may be working in this folder at the same time. Leave files you did not create alone, and do
  not switch the folder's branch under a running session: a second session that edits code works in its own
  worktree (claude_architecture.md, "Parallel work").

## Environment
- Repo `C:\Users\Yoav\dev\neuro`: package `neuro/`, tests `tests/`, analysis tools `tools/`, run output
  `runs/` (not in git). Python is `.venv\Scripts\python.exe` only (3.12, torch + CUDA; the system python has no
  cv2 / torch). cv2 is the headless build: no windows - write a PNG or a local page.
- The game runs elevated, so the bot's console must too (`whoami /groups | Select-String Mandatory` -> High).
- The game window: windowed, client area exactly 1366x768 (native), display scale 100 %, nothing covering it,
  chat minimized, the minimap open in its usual place. The log must say `1366x768 native (no resize)`. Keys do
  not reach the game while it is unfocused: no background play.
- The recording bank ("the corpus") is `F:\dev\maple-corpus` (`config.CORPUS`) - never on C:. Say "capture" and
  "labels". How it works: the docstring of `tools/data/corpus.py`.
- Client export: `C:\Users\Yoav\dev\cw-data\export\`. v83 reference sources (reading only, nothing of them is
  ever run): `C:\Users\Yoav\dev\v83-ref\`.

## Commands (from the repo root)
```powershell
.venv\Scripts\python -m pytest                                        # no game needed; ends with the "bot speed" line
.venv\Scripts\python -m neuro watch runs\watch --seconds 14400   # the Lie Detector siren, no hunt
.venv\Scripts\python -m neuro serve runs\v2 --character NAME [--frames-png | --video]   # stays loaded: F7 hunt, F8 stop, F5 / F6 record -> the bank, Ctrl+C quit
.venv\Scripts\python -m neuro play                               # the second PC's game: the dashboard + the bot program (PLAN-card-hunt.md)
.venv\Scripts\python -m neuro run runs\v2\NAME --character NAME --seconds 180 [--frames-png] [--likeness L]
.venv\Scripts\python -m neuro record [--label NAME]              # the user plays -> the bank (F7 / F8); no perception, nothing pressed
.venv\Scripts\python -m neuro record --card [OUT]               # the second PC's game through the card, every frame + its window; closing it ends it
.venv\Scripts\python -m neuro assets build                       # client export -> assets/mcw (assets/README.md)
.venv\Scripts\python -m neuro assets scene                       # -> assets/scene, every map (not in git)
.venv\Scripts\python -m neuro assets look [--all | --parts]       # the simulator's pictures -> assets/look (not in git; assets/README.md)
.venv\Scripts\python -m neuro sim [--map M] [--character NAME] [--bot] [--settings FILE]   # play the simulator, or watch the bot in it (Esc: the menu)
.venv\Scripts\python -m neuro sim run FILE | compare A B | film WHAT | exam   # runs without a window, two settings compared, a video, is it true
.venv\Scripts\python tools\data\corpus.py list [--stays]              # what the bank holds
.venv\Scripts\python tools\data\unpack.py RUN [frames] [--out DIR]    # PNG files out of a video
.venv\Scripts\python tools\perf\bench.py [--baseline]                 # tick speed against the baseline
.venv\Scripts\python tools\hw\motor_bench.py COM8|none   # the key clock's timing through the board (none: nothing pressed)
.venv\Scripts\python tools\perc\replay\card_same.py replay OUT.pkl [--root DIR] | compare A.pkl B.pkl   # the perception gate: does every look see the same
```
A hunt writes `<out>\<date_time>_<n>\`: log.txt, ticks.jsonl, frames. Analysis tools: `tools/combat/probe/README.md`,
`tools/perc/replay/README.md`, `tools/play/`, `tools/nav/live_check.py`.

## Code map (`neuro/`)
| Where | What |
|---|---|
| `config.py` | every threshold and timing, the bot's own hotkeys: `Keys`, `Utility`, `Motor`, `Perception`, `Track`, `Events`, `Nav`, `Humanize`, `CORPUS` |
| `profile.py`, `../profiles/` | the character: its game keys, skills and levels, weapon type, own name tag's picture (one TOML file each) |
| `capture.py`, `keyboard.py`, `humanize.py`, `runtime/window.py` | the screen grab (dxcam, mss fallback), SendInput + the focus guard, randomised timing, the game window |
| `scene.py`, `perception/` | the scene model + scene camera; `perceiver.py` frame -> Observation; `vote.py` + `fit.py` the mobs; `drops.py` (in shadow); `facts.py` FrameFacts; `selfpos.py` our tag read whole, `ourselves.py` our place while it is hidden (its visible part + our body); `tags.py`, `hud.py`, `liedetector.py`; `slots.py` the hotkey reader; `meters.py` the mobs' HP meters; `pet.py` does our pet look sad |
| `track/` | the tracker (PLAN-tracker.md), run by the Perceiver, read by the brain: `graph.py` the map's graph + placement; `us.py`, `players.py`, `mobs.py`, `spawns.py`, `drops.py` (not live yet: Loot, PLAN-utility step 4); `kinds.py`, `evidence.py`, `state.py`; `facts.py` the facts registry, `reach.py` a swing by the client files, `measure.py`; `events.py` the events |
| `nav/` | `navmap.py` platforms / ropes (the graph is built on it); `identify.py` which map; `localize.py` the minimap window + our place; `body.py` our body by the game's rules, `links.py` the map's links by its flight, `camera.py` |
| `motor/` | the execution layer (PLAN-motor.md): `clock.py` the key clock (a thread: each key event written at its due time), `motor.py` the Motor, the one door to the keys (its verbs and gestures, the board's heartbeat from `motor.tick`, the bot's keys -> keys.jsonl and the tracker), `gestures.py`, `library.py` the style's instances |
| `brain/utility/` | the brain (PLAN-utility.md): `situation.py`, `value.py`, `tiers.py`; the goals `combat.py`, `potion.py`, `buff.py`, `rest.py` + `safe.py`, `feed.py` the pet's food, `idle.py`; `style.py` reading `../styles/<name>.brain.json`; where to go (PLAN-movement.md): `places.py`, `where.py`; the way there: `mover.py` on `nav/links.py`, `model.py` our body by our own keys |
| `runtime/` | `runner.py` (run / serve / watch), `hunt_utility.py` (the hunt loop, on the tracker's state and the Motor), `door.py` the brain's intents -> the Motor, `pace.py` the rate, `exit_game.py` the end of a hunt, `record.py` + `video.py` + `session.py` (the recorder), `recorder.py`, `keylog.py`, `marks.py`, `exp_meter.py`, `hits.py`, `motor_check.py` + `motor_card.py` |
| `dash/` | the dashboard (PLAN-dashboard.md): `channel.py` the shared memory between the bot and it, `link.py` the bot's side (serve, record, the utility hunt), `draw.py` what the bot believes as shapes on the picture (`timings.draw`); `boxes.py`, `overlay.py`, `hole.py` draw them in the hole; its tools are in `../tools/dash/` (`replay.py` plays a finished hunt into it, a card hunt with its recorded picture: `--card STAY`, `client.py` is a headless dashboard) |
| `card/` | the game seen through the capture card (PLAN-card-perception.md): `space.py` the card's model, `source.py` its frames + the game window found, `view.py` the live window, `record.py` `record --card`, `perceiver.py` + `readers.py` + `live.py` `serve --card --observe`, `keys.py` `neuro forward`'s keys in it |
| `sim/` | the simulator (PLAN-simulator.md), one engine for play, experiments and later training: `rules.py`, `sheet.py` the character calculated, `world.py`, `look.py` what a player sees; `players/` (the bot, a recording's keys), `run.py`, `measures.py`, `experiment.py`, `exam.py`; `maps.py`; `draw/` + `app/` the window; `env.py` for a program that learns (`docs/sim_env.md`). Knows no character and no map by name; a run of the bot for a test or a tool: `../tests/sim_bot.py` |
| `gamedata.py`, `cover.py` | `assets build` |

## Measuring
- Tests (the user, 2026-11-23): run only the tests of the area changed when that is possible
  (`pytest tests/test_<area>.py`). The whole suite only when there is a real risk: a change to code many parts
  use (config.py, perception, the scene model, the brain, the hunt loop), or one whose reach is unclear. A tool
  or skill change runs its own tests alone.
- Every pytest run ends with a `bot speed` line: report it after any perception or brain change and say whether
  it moved. It depends on the machine (the power plan, the game in front, another session computing): when it is
  far off, A/B with a WIP commit or a worktree, then re-run pinned to the performance cores. Re-baseline
  (`bench.py --baseline`) only for a deliberate speed change, in the same commit. One GPU job at a time while a
  speed number is being measured. Measure it where `assets/scene` exists (the main folder, or a worktree with it
  linked in): without it the bench skips the scene model and the fit, and shows ~3.5-3.7 ms a tick, meaningless.
- A live run shows that a change works; replays of recorded footage decide whether it is better, and so does the simulator: its
  EXP and kills count as results in all plans (the user, 2026-12-28). It has no other players: a crowded map is tested live.
  After a change of a rule in `neuro/sim`: `neuro sim exam`.
- Footage (the user, 2026-11-24): reuse the bank's captures when they serve - a new kept replay on today's build
  goes into its own folder, never over the one a plan's numbers were measured on. When new footage is needed or
  clearly better, ask for it: the user records it easily (say what to record, the label and the actions).
- To prove a test catches a bug: revert the fix, see the test fail, restore.

## Editing gotchas
- Line endings are mixed (CRLF and LF, sometimes inside one file; HISTORY.md is CRLF): never `sed -i`. Use the
  Edit tool or Python on bytes, and check `git diff --numstat` after a bulk edit. No string-patch scripts on code.
- Windows' default encoding is cp1252: always `encoding="utf-8"`.
- Every GAME key lives once, in the character's profile (`profiles/<character>.toml`: which key holds which skill,
  action or item; `neuro/profile.py`; the character is `--character NAME`, JenkinsJob by default). `Keys`
  (config.py) is filled from it and keeps only the bot's own hotkeys (F7-F12): never name a game key in code.
  Thresholds and timings live in config.
- A file edited and restored within the same second leaves a stale .pyc: delete `__pycache__` after such tricks.
- Tests import helpers from each other by module name (`from test_utility_combat import ...`), not relatively. Don't
  put `tools/` first on sys.path.
- Run Python on downloaded or untrusted files with `-I`. Never run scripts from other bot repositories.

## Where things live
| What | Where | Loaded |
|---|---|---|
| Rules that stay true | CLAUDE.md (this file, under 200 lines) | every session |
| Rules for one area | `.claude/rules/*.md` | when that area's files are touched |
| The current state across the plans, and the next step | HANDOFF.md (under 150 lines and 15,000 characters; a running plan's row is written by `/director`) | every session (imported below) |
| A plan, where it stands now (the status block on top, kept by its manager) and its open step | PLAN-<topic>.md | when working on it |
| A closed step's report, moved word for word (`tools/claude/file_step.py`) | `docs/plans/<topic>/` | on demand |
| A prompt for a session that has no plan | `docs/prompts/` | when run |
| The game's rules: our footage > meowdb's Classic World guides > v83 code | `docs/game_rules.md`; what meowdb says: `docs/meowdb.md` | on demand |
| How a tool works | its docstring or README | on demand |
| Finished work, old numbers, old decisions | HISTORY.md | grep it; never read it whole |
| How this layout is meant to work | claude_architecture.md | on demand |

**Ending a session: use the `handoff` skill** (also when the user says "update handoff"). **Raw run logs, tick
records and frames go to the `run-analyst` agent**, not into the main conversation. **A side question or check
in a big session goes to `@opus-dev`** (a measurement, a live check with an existing tool) **or `@sonnet-dev`**
(a plain lookup in the code, the docs, meowdb or v83): each has its own small context and returns a short
report. Design reasoning stays in the main session.

@HANDOFF.md
