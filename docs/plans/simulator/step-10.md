# PLAN-simulator, step 10 (the training interface): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


STEP 10, THE TRAINING SEAM: BUILT, COMMITTED, PUSHED. Gates (a), (b) and (c) are met. Two extra speed figures are not measured, because a live hunt has been running since 16:45 (last item under "Left").

**Built**
- `neuro/sim/env.py`: `Env(settings, worlds, mobs=24, hands=0.027, teacher=False)` with `reset(seed, only)`, `step(keys)`, `why`, `fields`, `index`, `roles`, `floors`, `ropes`, `kinds`, `teacher(i)`.
- `docs/sim_env.md`: the page, with a 13-line example that a test runs, a table of every field, and how `reset` / `step` map to Gymnasium's interface.
- `tests/test_sim_env.py` (38 tests) and `tools/sim/s10_gate.py`. No reward, no learner, no new library.
- Use: `env = Env(Settings(map=10001011, character=Character("Neuralz")), worlds=2); obs = env.reset(seed=1); obs, events, done = env.step([{"right", "attack"}, ()])`.
- A step is one look of the bot: the picture is 40 ms old and the keys go out 27 ms after it. A jump shows at the 4th observation after the one it was chosen on. The shortest press is one step.
- `Watcher` makes the observation from look.py's output and our own keys and buffs; it holds no world.
- look.py's output holds more than a tracker sees, so the Watcher leaves these out: exact places of mobs out of view, mobs that still fade in, and our place before the name tag was first read. A mob out of view stays at its last seen place for at most 4 s.

**Gate (a): MET** (`s10_gate.py million --procs 1`, final code)
- 1,176,381 steps, 96 episodes, 8 maps: the three cells, Deep Ant Tunnel I (timed mobs), Ant Tunnel III (larger), Decayed Tunnel II (timed, flying), L Forest I, Perilous Descent I (starting again after deaths).
- No fall out of the map. In it: 264 deaths, 10 level-ups, 1,125 kills, 649 buff events, 147,149 steps on ropes.
- 96 of 96 the same again in another process beside a second world: observations and events. 96 of 96 the same events in a world nobody looks at.

**Gate (b): MET** (`s10_gate.py speed --reps 7`, three times, 16:36-16:43, load 1-3 %, performance cores, 9,000 steps a run). Median steps a second in the three rounds [least-most]:

| | made-up player | the bot's keys |
|---|---|---|
| HHG2 | 12,511 / 12,542 / 12,447 [12,086-12,691] | 11,470 / 11,517 / 11,511 [11,267-11,766] |
| L1 | 11,805 / 11,854 / 11,725 [11,627-12,005] | 12,058 / 12,119 / 12,120 [11,658-12,400] |
| AT4 | 10,571 / 10,566 / 10,547 [10,303-10,695] | 11,176 / 11,108 / 11,165 [10,825-11,257] |

- **The margin on AT4 is about 5 %.** Earlier versions gave 9,200-10,000 there at 10-17 % load; the final code was not measured under load.
- After these runs I made a small edit: a buff is told in the look it is due, and a step before `reset` is refused. The speed was not measured again.
- Where it goes, HHG2, us a step (the measuring adds some): world 26 (alone 20), body and camera between beats 15, late picture and our place 15, mobs and us in the picture 12, numbers and array 11, the step itself 8.
- look.py as it is gave 7,100 / 6,400 / 4,900 (not pinned, beside other work). What is seen was not cut. `Sight` in env.py skips mobs out of the picture, and the tracker's place rule is done for one point without numpy. A test holds both to look.py to the bit, on the three cells with ropes.
- Several worlds in one `Env` give no gain on HHG2 and L1 (11,900-13,800 with 4 to 64). Four processes together: HHG2 45,871, L1 44,416. `reset` takes 0.8-1.6 ms.

**Gate (c): MET** (`tests/test_sim_env.py`)
- In one of two equal worlds something hidden is changed: mobs out of view moved, weakened or removed; a mob's HP before the first hit; the next round; a star's landing; a mob's next turn; the stars left; the next touch's luck.
- The observations stay the same to the bit until a picture shows a difference, over up to 12 seeds each. Two exceptions: the stars left never show, and for the next touch's luck the test does not check the moment (a separate test checks when lost HP shows).
- The Watcher is also searched for any reference to the engine.

**The bot on the 1/30 s grid** (`s10_gate.py bot`, 300 s runs)
- His keys through `env.step` gave the same events in 96 of 96 runs.
- Kills against himself with free hands: HHG2 -0.6 % +- 2.4 (24 seeds), L1 -1.5 % +- 2.1 (24), **AT4 -8.2 % +- 2.6** (48).
- In 3 AT4 runs his "out of stars" guard stopped him falsely; without those -4.6 % +- 1.5. I doubled AT4's seeds after the first 24 gave -6.0 % +- 2.8.
- Touches on L1: +12 % +- 5.5.
- Free keys moved to the grid afterwards and pressed blindly are elsewhere after 6 to 15 s (median), so recorded keys do not replay a hunt. The page says so.

**Tests**
- 31 planted faults, each caught by an assertion. One was not caught at first (the Watcher holding the world); I sharpened that test and it is caught now.
- All `tests/test_sim_*.py` are green, in parts, a few skipped. Seven were seen failing before their fix, among them a real bug: buffs showed 0.0003 s left at the start.

**Not as the plan says**
- Tests were written after the first draft of env.py, not before.
- `{"jump", "attack"}` in one step often throws from the floor (68 of 120); the page says to press `jump` two steps earlier.
- Not in the observation because look.py does not tell them: level, stars left, buff cooldowns.
- The page gives the hits on the Swamp as 4.3 a minute against 3.0 to 3.5 live. The exam's file says 2.95 and your brief 3.5.

**Slips**
- From 16:45:30 to about 16:50 I ran 3 workers, for a moment more, beside the live hunt instead of 2; the fault runs were at normal priority. I had printed the process list and not read it. I then stopped my own batch and went on with 2 at idle priority. If that hunt's timing looks odd in those minutes, this may be why.
- My first AT4 figures for 4 processes and several worlds were wrong: a character died and a world that has ended costs nothing. They are not used; the tool now starts such a world again. The gate's own runs had no death (checked).

**For other plans:** the brain's "out of stars" guard stops falsely when keys reach the game up to 33 ms late (AT4 seeds 9, 30, 44).

**Left**
- When no live hunt runs: `s10_gate.py procs AT4 --procs 4` and `s10_gate.py speed` once more on the final code (AT4 with several worlds is in it), then AT4's four-process figure into the page.
- If more margin is wanted: a quicker `Ours.clone` in world.py gave 1 to 2 us a step in a trial. I did not touch the engine.

**Commits:** 489d62cd (env, tests, page), 25edadd0 (the gate's tool), f17a197c (page). Outputs: `F:\dev\maple-corpus\work\simulator-plan\s10\`.
