# The simulator for a program that learns: `neuro/sim/env.py`

The simulator plays one map of MapleStory Classic World: a character who throws stars, the map's mobs, their spawning, damage, EXP. This page is about driving it from a program that sees what a
player would see and presses keys. **Only the interface is here: no reward, no learner, no training.** The user postponed all of that until the bot's own brain works (2026-11-29).

You need the repo, its Python (`.venv\Scripts\python.exe`) and the client's data in `assets/mcw` (`assets/README.md`). No graphics card, no window and no game; nothing here can press a real key.

## Start

```python
import random
from neuro.sim.env import Env
from neuro.sim.settings import Character, Settings

env = Env(Settings(map=10001011, character=Character("Neuralz"), seconds=600), worlds=2)
obs = env.reset(seed=1)                                 # float32, a row a world
x, hp = env.index("x"), env.index("hp")                 # the columns of two fields
kills, done = 0, [False]
while not all(done):
    keys = [random.choice(({"right"}, {"left"}, {"right", "attack"}, {"left", "jump"}, ())) for _ in range(env.worlds)]
    obs, events, done = env.step(keys)                  # 1/30 s with those keys down
    kills += sum(e.what == "kill" for told in events for e in told)
print(kills, "kills;", env.why, obs[:, x], obs[:, hp])
```

The map is a number (`python -m neuro sim` shows them by name; 10001011 is Henesys Hunting Ground II, 10003061 Line 1 <Area 1>, 10005063 Ant Tunnel IV), the character a file of `profiles/`.
`Settings` holds everything else that defines a run (`neuro/sim/settings.py`): level, gear, buffs that always run, the number of mobs, how fast they are. `Settings.changed()` names what is not the
real game's. `Settings.player` is not read: you are the player.

| | |
|---|---|
| `Env(settings, worlds=1, mobs=24, hands=0.027, teacher=False)` | `worlds`: independent worlds beside each other; `mobs`: how many mobs an observation has room for; `hands`: s from a picture to the keys chosen on it |
| `env.reset(seed=None, only=None)` | a new episode in every world, or in the worlds of the list `only` -> all observations. World 0 gets `seed`, the next one `seed + 1`, ...; `None`: on from the last seed given out |
| `env.step(keys)` | a set of keys for each world -> observations, a list of events for each world, an array: which worlds have ended |
| `env.why` | for each world: `None`, `"time"`, `"death"` or `"fell"` |
| `env.roles`, `env.fields`, `env.index(name)` | the keys there are; the columns of an observation: name, unit, least, most, source, meaning; the column of a name |
| `env.floors`, `env.ropes`, `env.kinds` | the map, which every player may know: each floor's and rope's left, top, right, bottom in px (a floor may slope between them); the client's number of each kind of mob |
| `env.teacher(i)` | the engine's whole state, only with `teacher=True`: see "What a model must not be given" |

**The same settings, seed and keys give the same episode**, to the last bit, in any process, with any number of worlds, whether the observations are read or not.

**With a library that expects Gymnasium's interface** (not installed here, and not needed): `reset(seed)` returns its `obs`, with an empty `info`; `step` returns `obs, events, done`, where its
`terminated` is `why == "death"`, its `truncated` is `why == "time"`, its `info` can hold the events, and its `reward` is yours to define. `Box(low, high)` comes from `env.fields`, `MultiBinary(len(env.roles))`
is the action. A world that has ended is not started again by itself: call `reset(only=[i])`.

## The actions: which keys are down

A step takes the SET of keys that are down during it. Keys are roles, never names of a keyboard: `left`, `right`, `up`, `down`, `jump`, `attack`, the character's potions (`hp`, `mp`, `mp:2` ...), his
buffs (`buff:Haste` ...) and `hide` (Dark Sight) if he has it. A role he does not have is refused.

- **When.** The keys chosen on an observation change `hands` = 27 ms after it arrives, as the live bot's do, and stay so until the next step's change. The game then takes about 45 ms more to act on a key, and moves on its own beat of
  30 ms. With the picture's delay below, the first observation that shows a jump is the fourth after the one it was chosen on, 0.13 s later.
- **A key pressed for less than a step does not exist.** The shortest press is one step, 1/30 s. To press a key again, leave it out for one step.
- **`attack` held** throws again at each swing's end; you need not press it anew.
- **Order within a step:** the keys let go come first, then the new ones in the order of `env.roles`. So `{"down", "jump"}` drops through a floor.
- **A throw in the air:** press `jump` two steps before `attack` (one is enough to leave the floor; the throw itself then mostly still counts as one from it). Pressed in the same step the jump comes first, as in the game: he leaves the floor
  throwing. `attack` a step before `jump` holds him on the floor for the swing.
- `up` or `down` takes hold of a rope that is there; `left` or `right` with `jump` leaves it.

What the 1/30 s grid costs was measured with the bot, whose hands press at any moment (`tools/sim/s10_gate.py bot`): see "How true is it".

## The observation: what the bot's tracker would see

One row of float32 a world. **All values are as they are, in px, HP, seconds; nothing is scaled:** `env.fields` has each column's least and most. Every observation shows a picture that is **40 ms old**
when it arrives. What comes later still is said below. `x` grows to the right, `y` downward.

| Field | Unit, range | What it is, how late, what is not exact |
|---|---|---|
| `seen` | 0 / 1 | our name tag was read in this picture. Scenery hides it now and then on the maps we have recordings of, mostly for 0.1 s; `x`, `y`, `vx`, `vy` and the place are then the last ones read |
| `x`, `y` | px on the map | our feet, whole px |
| `vx`, `vy` | px/s, +-2000 | from our places of the last 0.2 s, so a turn or a jump shows in it by and by |
| `standing`, `in_air`, `on_rope` | 0 / 1 | one of the three, by the tracker's own rules from our feet and keys (all 0 only before the tag was ever read) |
| `floor` | 0, 1 ... | the floor we stand on or stood on last: `env.floors[floor - 1]` |
| `rope` | 0, 1 ... | the rope we hang on: `env.ropes[rope - 1]`; 0: none |
| `floor_left`, `floor_right` | px | from our feet to that floor's ends; the left one is negative |
| `facing` | -1 / 1 | **a belief:** by our walk keys and swings (`neuro/facing.py`): the side of the walk key down alone, or that was last; a turn inside a swing counts from its end. The game turns us at its next 30 ms step at which one walk key alone is down, and not in the middle of a swing; no picture is read for it. For a step of 1/30 s: a walk key alone down in one step's keys has turned us when the next step's keys go down (33 ms); **pressed in the same step as `attack` it has not: that throw goes the old way.** With `left` and `right` both down he keeps his side |
| `hp`, `hp_max` | HP | a hit's loss shows **0.42 s after the hit**, at the next picture |
| `mp`, `mp_max` | MP | as on the picture |
| `exp` | EXP | got since the start, not towards the next level |
| `view_left`, `view_top` | px | from our feet to the left top corner of the picture. The picture is 1366 x 700 px; the minimap's window hides its first 215 x 195 |
| `late` | s | how old the player believes the picture is, the hand's 27 ms in it. The bot's own estimate, which learns from its jumps: 0.067 at the start |
| `potions NAME` | 0 ... | left on that potion's key. **A character with a pet** (Beeperz) is given potions by it, with no key: one after a touch or a cast that leaves him under its share (`character.changes`: `{"pet": false}`: none) |
| `buff NAME` | s | how long our buff still runs: from our own key and its length. 0: not running; 9999: it always runs (`Settings`) |
| `hidden` | 0 / 1 | Dark Sight's icon, 0.35 s after its MP are gone (only a character who has it) |
| `key NAME` | 0 / 1 | the keys you hold now: not late, they are yours |
| `mobs` | 0 ... | how many mobs we know of, in the picture and remembered; it may be more than there is room for |

Then come `mobs` (24) slots of 11 numbers, the nearest mob first. K is 0, 1, 2 ... A slot not used is all 0.

| Field | Unit, range | What it is, how late, what is not exact |
|---|---|---|
| `mobK there` | 0 / 1 | the slot is used |
| `mobK number` | 1, 2 ... | our own count: the same mob keeps its number while we know it. **Slots change places as mobs come nearer; the number tells who is who** |
| `mobK kind` | 1 ... | `env.kinds[kind - 1]`, the client's mob number |
| `mobK dx`, `mobK dy` | px | from our feet to its feet |
| `mobK floor` | 1 ... | `env.floors[floor - 1]` |
| `mobK unseen` | s, 0-4 | 0: it is in the picture. Else it left it so long ago, and `dx`, `dy` lead to **where it was seen last**, not to where it is. It is forgotten after 4 s, or as soon as every place it can have reached is in the picture without it |
| `mobK hit` | 0 / 1 | it is being thrown back or held by a hit |
| `mobK dying` | 0 / 1 | it falls. The last star of a throw has to be there first |
| `mobK hp_known` | 0 / 1 | we have hit it and its HP meter was read. One step of a meter in 140 is not read; then the older value stays |
| `mobK hp` | share, 0-1 | what the meter showed: a whole throw at once, about 0.50 s after its key; 0 while not known |

**A mob is there from 0.18 s after its birth**, while it still fades in (for 0.82 s nothing hits it and it touches nobody). The ones that were on the map at the start are there at once.

**Not every mob in the picture is told, live.** On the recordings the grass, a portal's light, another mob or we ourselves cover one, mostly for 0.1 s: on The Murky Swamp II one Jr. Necki in five is missing
from a look and one Ligator in sixty, on other maps 1 to 5 % of all. The Swamp's is played (`look.py` `Covers`; also a mob that falls there may never be seen falling), the other maps' is not: there every mob in the picture is told. A mob under one of the three windows over the
picture (the minimap, the game's own at the right, the hotkeys) is out of it, on every map.

### What is missing, and why

- **Mobs out of the picture** (but the remembered ones), how many live on the map and when the next ones come: nobody sees them.
- **A mob's HP before our first hit, whom it follows, where it will turn:** the game does not show it. A mob's speed is not a field; two observations give it.
- **Our stars in the air, which mob a throw was given, our swing:** the tracker does not read them. A swing lasts about 0.6-0.8 s from the `attack` key (the character's `us.swing_s`).
- **Our level, stars left, a buff's cooldown:** the game shows them, but `look.py` does not tell them. `hp_max` jumps at a new level.
- **Time:** count your own steps.

### What a model must not be given

A model that is to play the real game may see only the observation. Two other things come out of the simulator and are more than any player has:

- **`events`** (`neuro/sim/events.py`): what happened during the step, exact and at once: `kill` with its EXP, `touch` with the damage, `cast`, `target`, `star`, `birth` also out of the picture, `level`, `death` ... They are there **for a reward and for logs**.
- **`env.teacher(i)`** (`world.State`): the engine's whole state. It is refused unless the `Env` was made with `teacher=True`, and is meant for a teacher or a critic in training that is thrown away afterwards.

`tests/test_sim_env.py` keeps this line: in one of two equal worlds something hidden is changed (mobs out of the picture moved, weakened or taken away, a mob's HP before the first hit, the next round, a star's landing, a
mob's next turn, the stars left, the luck of the next touch), and the two observations stay the same to the bit until a picture shows a difference.

## The end of an episode

- `"time"`: `Settings.seconds` are over.
- `"death"`: our HP came to 0. (With `Settings.again_s` set he lies there so long and starts again on the first floor instead, and the episode goes on.)
- `"fell"`: our body left the map, a fault of the engine; none in the test's million steps. Report the settings and the seed.

An ended world stands still: a step does nothing there until `reset(only=[i])`. The last observation is late like every other, so it may not show the fatal hit: `why` and the events tell.

## What the simulator does not have

- **Loot, meso and other players.** Marked floors on a big map run dry sooner than live, where others kill all over the map.
- **Melee, bows and magic:** only characters who throw stars. Mobs' own attacks (they hurt by touching only), portals, quests, the EXP lost at a death.
- Flying mobs fly in a made-up way, and a few maps have more that is not here: `neuro.sim.maps.about(map).gaps` names it for each map.

## How true is it

**Its EXP and kills count as results** (the user, 2026-12-28: "EXP and kills now count in all plans, the simulator is accurate enough"). The exam (`python -m neuro sim exam`) holds the engine
against recordings and against live hunts. On 2026-12-27 and 28:

| | EXP an hour, live | simulated | |
|---|---|---|---|
| The Murky Swamp II, 20 min (Beeperz) | 44,520 | 46,198 | live 3.6 % lower; **blind:** forecast written before the hunt |
| The same, 52 min (Beeperz) | 44,585 | 46,672 | live 4.5 % lower; blind too |
| The same, the user himself playing the simulator for 16.6 min | 55,124, the mean of his two recordings | 58,474 | the simulator 6.1 % higher; the mark was written before he played |
| Henesys Hunting Ground II, three hunts (Neuralz) | 9,556, 8,924, 9,927 | 9,847, 9,338, 10,142 | live 3.0, 4.4, 2.1 % lower; the rules had been looked at against these hunts |
| Line 1 <Area 1> (Beeperz) | 29,871 | 39,481 | live 24.3 % lower, with other players on the map; not judged |

Damage is calculated and within about 2 % of 7,000 numbers read off recordings. In the Swamp hunt kills an hour, throws a kill, floor changes and pauses were near the live ones; the bot wasted fewer throws than live (12.5 against 16.1 %) and
its moves failed less often (0.5 against 2.9 in ten minutes).

**How often we are hit** is about a seventh too high on the Swamp: 4.6 a minute against 4.0 live, inside the runs' own scatter (3.8 to 5.5); how often a mob touches us agrees (6.6 against 6.2). Judge a change by its share
of the hits, not by their number.

**Where it is not to be trusted:** the marked floors of a big map (Ant Tunnel IV: 4,239 EXP an hour against 51,922 live), because there are no other players to kill what gathers on the other floors.

### What the grid of 1/30 s costs

The bot presses at any moment; here keys change 30 times a second. Two checks with the bot (`tools/sim/s10_gate.py bot`, 300 s a run):

- **The same keys give the same run.** The bot played with his hands on this grid; the keys of each run, fed through `env.step`, gave the same events to the last one, 96 runs of 96.
- **What he loses by it,** against himself with free hands on the same seeds, kills: Henesys Hunting Ground II -0.6 % +- 2.4 (24 seeds), Line 1 -1.5 % +- 2.1 (24), **Ant Tunnel IV -8.2 % +- 2.6** (48; in 3 of them his own guard took
  the shifted keys for "out of stars" and stopped him, without those -4.6 % +- 1.5). Of 100 presses at most 0.2 were lost because the key was let go and pressed again within a step.

**Keys recorded elsewhere do not replay a hunt.** The free hands' keys moved to the grid afterwards and pressed blindly are at another place after 6 to 15 s (the median), and then throw at nothing. Record runs made on the grid.

## How fast

Steps a second of one world in one process, the observation included, on the performance cores of an i7-12700K (`tools/sim/s10_gate.py speed`, 2026-12-27, the round 7e's code, nothing else at work, the middle
of 5 runs of 9,000 steps; the slowest of the 30 runs 9,953, on Ant Tunnel IV):

| | with a made-up player | with the bot's keys | the world alone, us a step |
|---|---|---|---|
| Henesys Hunting Ground II, 13 mobs | 11,600 | 10,700 | 18 |
| Line 1 <Area 1>, 16 mobs | 11,100 | 11,800 | 19 |
| Ant Tunnel IV, 33 mobs | 10,400 | 10,100 | 23 |

- So an hour of play (108,000 steps) takes about 10 s of a core. Beside other work it is less.
- **Seeing costs more than the world.** Measured part by part on the first map (which itself adds some), us a step: the world 26, our body and the camera between its beats 15, the late picture and our place by the tracker 15, what is in the
  picture 12, the numbers and the array 11, the step itself 8.
- **More worlds in one `Env` do not make it faster:** they are played one after another. Use processes.
- Four processes at once (measured on step 10's and 7d's code): 45,900 and 44,400 steps a second together on the first two maps, 39,800 on Ant Tunnel IV.
- `reset` takes 0.8 to 1.5 ms.
