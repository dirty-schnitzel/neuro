<div align="center">

# 🍄 neuro

**A vision-only hunting bot for MapleStory Classic World.**
It looks at the screen, works out where it is and what's around it, and fights with key presses.
It never reads game memory or packets.

![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![Windows](https://img.shields.io/badge/platform-Windows-0078D6?logo=windows&logoColor=white)
![CUDA](https://img.shields.io/badge/GPU-CUDA%20%2B%20PyTorch-76B900?logo=nvidia&logoColor=white)
![OpenCV](https://img.shields.io/badge/vision-OpenCV-5C3EE8?logo=opencv&logoColor=white)
![Tests](https://img.shields.io/badge/tests-3700%2B%20passing-brightgreen)

<table>
<tr>
<td align="center"><b>What you see</b></td>
<td align="center"><b>What the bot sees</b></td>
</tr>
<tr>
<td><img src="docs/img/play.gif" alt="Ant Tunnel IV: the bot fighting Horny and Zombie Mushrooms" width="100%"></td>
<td><img src="docs/img/vision.gif" alt="The same seconds with the bot's tracks, target, reach and HUD reading drawn on top" width="100%"></td>
</tr>
<tr>
<td colspan="2" align="center"><sub>Ant Tunnel IV, two kills in 7.5 s. The bot's own name tag is pixelated. These pictures were recorded in November 2026 with the
first bot, a spearman's: it is on the branch <code>spearman-old-bot</code>, and the code here plays differently.
<br>Box colours: <b>green</b> = a mob seen this frame, <b>magenta</b> = the current target, <b>orange</b> = a weak match,
<b>red</b> = a mob the tracker still believes in but can't see right now (often hidden under hit effects), <b>grey</b> = dying.</sub></td>
</tr>
</table>

</div>

> [!WARNING]
> Botting breaks Nexon's Terms of Service, and your account can be banned for it. This is a personal research
> project. It is built to run **while you watch it**: it pauses when the game loses focus, and it sounds a siren when
> it has to stop and when the in-game Lie Detector appears. It never answers the Lie Detector itself.

---

## ✨ What it does

| | |
|---|---|
| 🗺️ **Knows the map** | Recognises the current map from the minimap, then finds the exact place of the camera, and of us, on the map drawn from the client's own files |
| 👾 **Finds and tracks** | Explains the frame pixel by pixel with the map's mob sprites, then keeps a record of every mob, every other player and us: where each stands, how it was last seen, a mob's HP meter |
| ⚔️ **Fights with throwing stars** | Jump-shots on the move, in place and backwards, shots from the ground, and a held key. Every choice is scored in EXP per second against what a touch of a mob would cost |
| ✋ **Has a player's hands** | Presses are drawn from recorded gestures of a person playing: their lengths, their gaps, how two keys overlap. No wait is a fixed number |
| 🧗 **Moves around** | Works out which jumps, drops and climbs its character can make on the map, and goes where mobs are, or where it expects them to spawn |
| 🧪 **Looks after itself** | Reads the exact HP and MP numbers for potions, keeps its buffs up, feeds its pet when the pet looks sad, and rests where no mob can reach it |
| 🚪 **Knows when to stop** | Out of potions or stars, or at a hunt's time limit, it goes to a safe place, waits there and closes the game |
| 🚨 **Watches for the Lie Detector** | Lets go of every key and sounds a siren until a person deals with it |
| 📊 **Measures itself** | Every hunt writes `ticks.jsonl` (each look's facts, the options it weighed, its choice), `keys.jsonl` (every key it pressed), a log and a speed line |

It plays characters who throw stars (a claw). A hunt with any other weapon is refused at the start. Loot is not
picked up yet.

## 👁️ How it sees

<p align="center">
  <img src="docs/img/screen.png" alt="A full game frame with the parts the bot reads called out: minimap, HP/MP digits, EXP, mob tracks and the target" width="100%">
</p>

It looks 30 times a second, and every look goes the same way:

```mermaid
flowchart LR
    A[🖥️ The game's picture<br/>1366×768] --> B
    subgraph B[Perception]
        direction TB
        B1[Scene camera<br/>the picture placed on the map] --> B2[The fit<br/>mob sprites, pixel by pixel]
        B3[Name tags<br/>ours and the players'] --> B4[Tracker<br/>us · mobs · players · spawn points]
        B2 --> B4
        B5[HUD<br/>HP · MP · EXP · hotkeys]
        B6[Minimap → map id]
        B7[Lie Detector]
    end
    B --> C
    subgraph C[Brain]
        direction TB
        C1[Situation<br/>the facts of this look] --> C2[Which goal<br/>combat · buff · rest]
        C2 --> C3[Which option<br/>EXP gained − time × EXP a second]
        C4[Beside it<br/>potions · the pet's food]
    end
    C --> D[⌨️ Motor<br/>recorded gestures on a key clock]
```

All game knowledge comes from the **game's own client files**, exported once with HaRepacker
(`python -m neuro assets build`): footholds, ropes, spawns and minimaps of the maps; every animation frame, body box
and stat of their mobs; weapons, skills and items. There are no hand-drawn maps.

## ⚔️ How it decides

- **Goals compete for the body.** Combat, the buffs and the rests each offer what they could do now. An option is worth
  the EXP it should bring minus the time it takes, priced at the EXP a second this hunt is making. The goal changes
  only between two actions, never in the middle of one.
- **A person's play is the model.** How long the gaps are, when a potion is drunk, how close is too close, how long a
  rest is: these are distributions fitted to recordings of the author playing (`styles/`). One dial, `--likeness`, runs
  from 0 (EXP only) to 1 (that player).
- **The game's rules are written down with their source** in [docs/game_rules.md](docs/game_rules.md): what was
  measured on footage, what the community's guides say, and what the old client's code says.

## 🎮 The simulator

`python -m neuro sim` opens a window with the same maps, mobs and rules, drawn with the game's own pictures. You can
play it, or watch the bot play it at up to 16 times real time (`--bot`). `neuro sim compare` runs two settings of the bot
against each other without a window, and `neuro sim exam` checks the simulator against recordings and live hunts. It
sends no key to anything.

## 🚀 Quick start

**You need:** Windows, Python 3.12, an NVIDIA GPU with CUDA PyTorch, and the game windowed at exactly 1366x768.
Hunts run only on maps with a clean scene model; a few maps have backgrounds it does not follow yet and are refused.
The game runs elevated, so the bot must run from an **admin terminal**. Otherwise Windows silently drops its key
presses.

```powershell
# one-time: build the game data from your own client export (see assets/README.md), then the maps' scenes
python -m neuro assets build
python -m neuro assets scene

# stay loaded: F7 starts a hunt (the map is recognised then), F8 stops it, Ctrl+C quits
python -m neuro serve runs\v2 --character NAME

# a timed hunt that saves every 3rd frame
python -m neuro run runs\v2\my_run --character NAME --seconds 180 --frames-every 3

# no hunt: only the Lie Detector siren
python -m neuro watch runs\watch

# you play, the bot presses nothing: your keys + what it sees + the frames
python -m neuro serve runs\play --observe --frames-png

# the recording bank: record as lossless video (no perception); a recording files itself by map when it ends
python -m neuro record --label exploration
python tools\data\corpus.py list --stays
```

A character is one file, `profiles/NAME.toml`: its weapon, its skills with their levels, and which key holds what. No game
key is written anywhere else. The bot's own hotkeys (F5 to F12) are `Keys` in `neuro/config.py`.

## 🧪 Tests

```powershell
python -m pytest
```

About 3,700 tests, and none of them need the game: perception on real recorded frames, the brain on made-up
situations and in the simulator, the hands on a fake clock, and a **speed check**. Every pytest run ends with a
`bot speed` line. It replays 40 fight frames through a look of the live bot and fails if that got more than 25 %
(+2 ms) slower than this machine's baseline.

## 🗂️ Layout

| Path | What's there |
|---|---|
| `neuro/config.py` | every threshold and timing, and the bot's own hotkeys |
| `neuro/scene.py`, `neuro/perception/` | frame → facts: the scene camera, the fit, name tags, the HUD, the hotkey bar, the Lie Detector |
| `neuro/track/` | the tracker: us, mobs, players, spawn points, events, and the facts registry |
| `neuro/nav/` | the map: its platforms and ropes, which map it is, our body's movement, the links between floors |
| `neuro/brain/utility/` | the brain: the situation, the goals and their options, where to go and how |
| `neuro/motor/` | the hands: recorded gestures, written by a key clock |
| `neuro/runtime/` | run / serve / watch, the hunt loop, the recorder |
| `neuro/dash/` | a dashboard beside the game |
| `neuro/card/` | the same bot on a second PC's game, seen through a capture card, its keys through an Arduino |
| `neuro/sim/` | the simulator |
| `profiles/`, `styles/` | the characters; the player the bot is modelled on |
| `assets/mcw/` | game data converted from the client export |
| `tests/`, `tools/` | the tests; analysis, measurement and labelling scripts |

## 🛣️ Status

The state of the work and its plans: [HANDOFF.md](HANDOFF.md). Full history: [HISTORY.md](HISTORY.md). Next for the
brain ([PLAN-utility.md](PLAN-utility.md)): loot. After it: teaching models to play from recordings and in the
simulator, and measuring them against this bot.

<details>
<summary><b>Regenerating the README pictures</b></summary>

```powershell
python tools\readme\make_images.py runs\v2\press1 87.5 95
```

Builds `docs/img/{play,vision}.gif` and `screen.png` from a recorded run of the first bot. The GIFs hide only the
bot's own name tag. `screen.png` hides every name tag, the chat box and the HUD's character name. A tag found in
one frame is also hidden in the two frames before and after it, so a tag the finder misses for one frame stays
hidden. Check the frames by eye before you publish new ones.

</details>
