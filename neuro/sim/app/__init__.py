"""PLAY THE SIMULATOR: a character of the profiles on a map of the client, drawn with the game's own pictures. This is a SIMULATION: it is not the game, reads nothing of it and
sends no key to anything.

START     python -m neuro sim                                       from the repo's folder; no elevated console is needed, the game need not run
          python -m neuro sim --map "Ant Tunnel" --character Neuralz --seed 5 --scale 1.5
          python -m neuro sim --bot --speed 4                       the bot plays, you watch
          Once before the first time, and after a game patch:       tools\\cwdata\\export_look.ps1 (its header has the command), then python -m neuro assets look
NO WINDOW python -m neuro sim run FILE  |  compare A B             the bot's runs of a settings file, two settings compared, figures and tables (neuro sim run --help)
          python -m neuro sim film WHAT --speed 4                   a play of yours or a run of the bot's as a video, 0.25 to 16 times real time (neuro sim film --help)
          python -m neuro sim exam                                  is it true? The simulator against the recordings and the bot's live hunts (neuro sim exam --help)
PLAY     with the character's own keys, listed below, or the ones you gave him on the menu's page Controls; the arrows walk, climb (up at a rope), lie down (down) and drop through a
          floor (down + jump). F11: the window larger. A click elsewhere pauses it, one into it goes on. At 0 HP he lies there 5 seconds and starts again on the first floor with everything full.
THE MENU  Esc, by keyboard or mouse: every map with a scene (type to search; each says what is not built on it), the character with his level, points, skills, gear, stars and potions, the mobs
          and the spawning, the bot, the keys, experiments and their results, videos, settings under a name. What is not as in the game is marked, and Backspace puts it back; it counts from the next
          "New run" on. The changes are a copy: no file of profiles/ is ever written. "Save this character" on the page Character keeps him with all that was changed, for any map and as a side of an
          experiment; the one chosen last is in the menu at the next start. Of an experiment's result either side can be watched or filmed: the menu's own values stay. A map that is played for the first time builds its pictures: a second or two.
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
    """A map's id, or a part of its name: of several the first the menu lists is meant when only it is among the ones offered first."""
    from .. import maps as M
    named = [m for m in M.maps() if text.lower() in M.name(m).lower()]
    hits = [m for m in M.maps() if text == str(m)] or [m for m in named if M.name(m).lower() == text.lower()] or [m for m in named if m in M.offered()["maps"]] or named
    if len(hits) != 1:
        raise argparse.ArgumentTypeError(f"{text!r}: " + (f"{len(hits)} maps are called so: {', '.join(f'{M.name(m)} ({m})' for m in hits[:12])}{' ...' if len(hits) > 12 else ''}" if hits else
                                                          "no map with a scene is called so (the menu's page Map searches them all)"))
    return hits[0]


def _who(text: str) -> str:
    from .. import maps as M
    if text not in M.characters():
        raise argparse.ArgumentTypeError(f"{text!r}: one of {', '.join(M.characters())}")
    why = M.why_not(text) or M.no_picture(text)
    if why:
        raise argparse.ArgumentTypeError(why)
    return text


def _keys(who: str) -> str:
    from ... import profile
    from ..players.keys import ARROWS, roles
    say = {"attack": "throw", "hp": "HP potion", "mp": "MP potion"}
    q = [f"{k} {say.get(r.split(':')[0], r.split(':')[-1])}" for k, r in roles(profile.load(who)).items() if k not in ARROWS and r not in ("basic", "hide", "loot")]
    return f"  {who + ':':14}{', '.join(q)}"


def parser() -> argparse.ArgumentParser:
    from ..maps import offered
    from .menu import SPEEDS
    who = offered()["characters"]
    ap = argparse.ArgumentParser(prog="python -m neuro sim", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="keys, from profiles/<character>.toml:\n" + "\n".join(_keys(w) for w in who))
    ap.add_argument("--map", type=_map, default=None, help="the map: a part of its name, or its id")
    ap.add_argument("--character", type=_who, default=who[0], help=f"a file of profiles/, star throwers only; default: {who[0]}")
    ap.add_argument("--seed", type=int, default=1, help="the same seed and the same keys give the same run")
    ap.add_argument("--settings", type=Path, default=None, metavar="FILE", help="everything from a settings file (the menu saves such ones, every run's folder has one), instead of the three above")
    ap.add_argument("--bot", action="store_true", help="watch the bot play")
    ap.add_argument("--speed", type=float, choices=SPEEDS, default=1.0, metavar="X", help=f"with --bot: times real time, one of {', '.join(f'{v:g}' for v in SPEEDS)}")
    ap.add_argument("--scale", type=float, choices=(1.0, 1.25, 1.5), default=None, metavar="X", help="the window's size, 1, 1.25 or 1.5: 1 = 1366 x 768, a pixel of the game a pixel of the "
                    "screen; left out: as it was the last time")
    ap.add_argument("--log", type=Path, default=None, help="where the sessions' logs go")
    return ap


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv[:1] in (["run"], ["compare"]):              # without a window: nothing of a picture is loaded
        from ..experiment import main as experiment
        return experiment(argv)
    if argv[:1] == ["exam"]:
        from ..exam import main as exam
        return exam(argv[1:])
    if argv[:1] == ["film"]:
        from ..draw.film import main as film
        return film(argv[1:])
    from ..maps import offered
    ap = parser()
    a = ap.parse_args(argv)
    from ..draw import build
    from ..settings import Settings
    try:
        s = Settings.load(a.settings) if a.settings else None
    except (OSError, ValueError) as e:
        ap.error(f"--settings {a.settings}: {e}")
    if not build.have(s.map if s else a.map or offered()["maps"][0]):
        from ...gamedata import EXPORT
        try:
            build.build_look(EXPORT, [s.map if s else a.map or offered()["maps"][0]])
        except OSError as e:
            ap.error(f"the pictures cannot be built: {e}")
    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"                               # one pixel of the picture = one of the screen, as the game's window
    from PySide6.QtWidgets import QApplication
    from . import window
    from .session import settings_of
    app = QApplication.instance() or QApplication(sys.argv[:1])
    s = s or settings_of(a.map or offered()["maps"][0], a.character, a.seed)
    if a.bot and s.player.name != "brain":
        s.player.name = "brain"
    try:
        win = window.Window(s, a.scale, a.log, speed=a.speed)
    except ValueError as e:
        ap.error(str(e))
    window.run(win, app)
    return 0
