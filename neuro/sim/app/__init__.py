"""PLAY THE SIMULATOR: a character of the profiles on a map of the client, drawn with the game's own pictures. This is a SIMULATION: it is not the game, reads nothing of it and
sends no key to anything.

START     python -m neuro sim                                       from the repo's folder; no elevated console is needed, the game need not run
          python -m neuro sim --map "Ant Tunnel" --character Neuralz --seed 5 --scale 1.5
          python -m neuro sim --bot --speed 4                       the bot plays, you watch
          Once before the first time, and after a game patch:       tools\\cwdata\\export_look.ps1 (its header has the command), then python -m neuro assets look
NO WINDOW python -m neuro sim run FILE  |  compare A B             the bot's runs of a settings file, two settings compared, figures and tables (neuro sim run --help)
PLAY      with the character's own keys, listed below; the arrows walk, climb (up at a rope), lie down (down) and drop through a floor (down + jump).
          Esc: the menu - map, character, seed, player, speed, restart, quit (arrows and Enter; Esc again goes on). F11: the window larger. A click elsewhere pauses it, one into it goes on.
          At 0 HP he lies there 5 seconds and starts again on the first floor with everything full.
THE BOT   the player "the bot" is the project's own (the utility brain with its hands); it sees the world as through the capture card, late and with the name tag hidden at times. While it
          plays, left and right make it slower and faster, 0.25 to 16 times real time; the other keys do nothing. It plays the same run for the same seed at any speed.
NOT HERE  the plain throw (only the skill on the attack key throws), other players, a mob's own attacks; nothing ever drops: there is no loot.
STICKY KEYS   five presses of Shift, the jump key, make Windows open its Sticky Keys window over the game while that shortcut is on. This program only reads the setting and warns
          in the picture when it is on. Turn it off yourself: Settings > Accessibility > Keyboard > Sticky keys > Keyboard shortcut for Sticky keys.
THE LOG   every session is written to <recording bank>\\work\\sim\\play\\<date>_<time>_<character>_<map>.jsonl: the settings, every key, every event, a row a picture."""
import argparse
import os
import sys
from pathlib import Path


def _map(text: str) -> int:
    """A map's id, or a part of the name of one that is offered."""
    from ..draw.paint import map_name
    from .menu import offered
    maps = offered()["maps"]
    hits = [m for m in maps if text == str(m)] or [m for m in maps if text.lower() in map_name(m).lower()]
    if len(hits) != 1:
        raise argparse.ArgumentTypeError(f"{text!r}: one of {', '.join(f'{map_name(m)} ({m})' for m in maps)}")
    return hits[0]


def _keys(who: str) -> str:
    from ... import profile
    from ..players.keys import ARROWS, roles
    say = {"attack": "throw", "hp": "HP potion", "mp": "MP potion"}
    q = [f"{k} {say.get(r.split(':')[0], r.split(':')[-1])}" for k, r in roles(profile.load(who)).items() if k not in ARROWS and r not in ("basic", "hide", "loot")]
    return f"  {who + ':':14}{', '.join(q)}"


def parser() -> argparse.ArgumentParser:
    from .menu import SPEEDS, offered
    who = offered()["characters"]
    ap = argparse.ArgumentParser(prog="python -m neuro sim", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="keys, from profiles/<character>.toml:\n" + "\n".join(_keys(w) for w in who))
    ap.add_argument("--map", type=_map, default=None, help="the map: a part of its name, or its id")
    ap.add_argument("--character", choices=who, default=who[0], help=f"default: {who[0]}")
    ap.add_argument("--seed", type=int, default=1, help="the same seed and the same keys give the same run")
    ap.add_argument("--bot", action="store_true", help="watch the bot play")
    ap.add_argument("--speed", type=float, choices=SPEEDS, default=1.0, metavar="X", help=f"with --bot: times real time, one of {', '.join(f'{v:g}' for v in SPEEDS)}")
    ap.add_argument("--scale", type=float, default=1.0, help="the window's size: 1 = 1366 x 768, a pixel of the game a pixel of the screen")
    ap.add_argument("--log", type=Path, default=None, help="where the sessions' logs go")
    return ap


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv[:1] in (["run"], ["compare"]):              # without a window: nothing of a picture is loaded
        from ..experiment import main as experiment
        return experiment(argv)
    from .menu import offered
    ap = parser()
    a = ap.parse_args(argv)
    a.map = a.map or offered()["maps"][0]
    from ..draw import build
    if not build.have(a.map):
        ap.error("the pictures are not built yet: tools/cwdata/export_look.ps1, then python -m neuro assets look")
    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"                               # one pixel of the picture = one of the screen, as the game's window
    from PySide6.QtWidgets import QApplication
    from . import window
    app = QApplication.instance() or QApplication(sys.argv[:1])
    window.run(window.Window(a.map, a.character, a.seed, a.scale, a.log, who="the bot" if a.bot else "you", speed=a.speed), app)
    return 0
