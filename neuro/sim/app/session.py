"""ONE RUN IN THE WINDOW, played by hand or by the bot: its world, its pictures, its log. No window and no clock in it: whoever calls says when.

    s = Session(settings_of(map, character, seed, "you"), folder)          or the menu's settings
    s.press(t, "space", True)       a key of the user's by its name -> did it mean anything (the bot's run takes none)
    s.picture(t) -> QImage          on to t; None: the world waits (the same moment again)
    s.release(t)                    every key he holds comes up (a pause)
    s.close()

THE BOT (`s.bot`, players/brain.py; he casts his buffs himself) plays the run he would play with nobody watching, whatever the speed. A picture gives him BOT_S of the PC's time: when the
speed asked for needs more, the world stays behind it (`s.w.t`) and the window's clock waits for it.

A FAULT OF THE CODE (any exception but a fall out of the map) ends the run and nothing else. The bot's: he stops, as he does by himself, his keys come up and the world goes on. The world's, in
your own play or after the bot stopped: it stands as it is. The panel says so, `s.fault` says it whole (the menu shows it), the log has the traceback.

THE LOG, <folder>/<date>_<time>_<character>_<map id>.jsonl, a JSON object a line:
    {"head": ...}                   the settings (they are the whole run together with the keys), what each key is, `row`: the names of the numbers of a picture's row
    {"k": [t, key, role, down]}     every key, at the exact time the world took it: played again they give the same events
    {"e": [what, t, ...]}           every event of the world (events.py)
    {"p": [...]}                    a picture
    {"say": [t, text]}              a line of the bot's own log
    {"error": ...}                  our body fell out of the map and was put back; with "trace", the traceback: a fault of the code
    {"end": ...}                    the sums"""
import dataclasses
import json
import math
import time
import traceback
from datetime import datetime
from pathlib import Path

import numpy as np

from ...config import corpus_root
from ..draw.art import Art
from ..draw.paint import Painter, Panel
from ..draw.show import Show
from ..events import row
from ..look import Eye
from ..players.keys import roles
from ..run import commit, player_of
from ..settings import Character, Player, Settings
from ..world import Fell, World

BOT_S = 0.006                           # s of the PC's time for the bot and his world in one picture (a picture has 12 ms, its drawing 1.5 to 2.5)
DEAD_S = 5.0                            # he lies dead this long (made up, as in the prototype the user judged)
ROW = ["t", "x", "y", "place", "facing", "camera x", "camera y", "ms world", "ms commands", "ms drawing", "ms shown", "sprites"]
FLUSH = 120                             # pictures between two writes of the log
NOT_BUILT = {"loot": "nothing drops here: the simulator has no loot", "basic": "the plain throw is not built yet"}
now = time.perf_counter


def settings_of(map_id: int, character: str, seed: int, who: str = "you") -> Settings:
    """The game's; who falls starts again."""
    player = Player("brain", {"buffs": True}) if who == "the bot" else Player("user")
    return Settings(map_id, Character(character), seed=seed, again_s=DEAD_S, player=player)


def looks(s: Settings) -> str:
    """What the pictures of a run hang on: the map, the character and what he wears, throws and has learned."""
    c = s.character
    return repr((s.map, c.profile, {k: v for k, v in c.changes.items() if k in ("weapon", "gear", "stars", "skills")}))


def where(e: Exception) -> str:
    """A fault in words: what, and the line it came from."""
    at = traceback.extract_tb(e.__traceback__)[-1]
    return f"{e!r} in {Path(at.filename).name}, line {at.lineno} ({at.name})"


class Hand:
    """What the bot presses and says, for the log (players/brain.py's `record`)."""
    due = math.inf

    def __init__(self, write):
        self.write = write

    def of(self, player) -> None:
        self.b = player.brain

    def key(self, t: float, key: str, role: str, down: bool) -> None:
        self.write({"k": [t, key, role, int(down)]})

    def event(self, e) -> None: ...

    def before(self, seen) -> None: ...

    def after(self, seen, acts) -> None:
        for text in self.b.lines() + self.b.events():
            self.write({"say": [round(seen.arrival, 2), text]})


class Session:
    def __init__(self, settings: Settings, folder: Path | None = None, like: "Session | None" = None, keys: dict | None = None):
        """`settings`: `settings_of`'s, or the menu's; their player says who plays, at a death he starts again. `like`: another session: when it shows the same map and the same look, its pictures
        are taken. `keys`: {key: role}, the user's own (prefs.py) instead of the profile's."""
        s = dataclasses.replace(settings, again_s=DEAD_S, engine=commit())
        self.who = who = "the bot" if s.player.name == "brain" else "you"
        self.w, self.panel, self.held, self.cost, self.bot = World(s), Panel(), {}, 0.0, None
        eye = Eye(self.w)
        self.show = Show(self.w, eye)
        self.looks = looks(s)
        self.art, self.painter = (like.art, like.painter) if like and like.looks == self.looks else self._pictures()
        self.roles = keys if keys is not None and who == "you" else roles(self.w.sheet.prof)
        folder = folder or corpus_root() / "work" / "sim" / "play"
        folder.mkdir(parents=True, exist_ok=True)
        stamp, n = f"{datetime.now():%Y%m%d_%H%M%S}_{s.character.profile.replace('/', '-')}_{s.map}", 1
        while (file := folder / f"{stamp}{'' if n == 1 else f'_{n}'}.jsonl").exists():
            n += 1
        self.file, self.log = file, open(file, "w", encoding="utf-8", newline="\n")
        self.rows, self.ms, self.logged, self.until = [], [], 0, 0.0
        self.fault, self.stands = "", False             # a fault of the code that ended the run, in words; the world goes no further
        self._write({"head": {"simulated": True, "start": f"{datetime.now():%Y-%m-%d %H:%M:%S}", "settings": s.to_dict(), "fill": self.w.fill, "keys": self.roles, "row": ROW}})
        if who == "the bot":
            self.bot = player_of(eye, s, Hand(self._write))

    def _pictures(self) -> tuple:
        a = Art(self.w)
        return a, Painter(a)

    # ---- the user's keys ------------------------------------------------------------------------------------------------
    def press(self, t: float, key: str, down: bool) -> bool:
        role = self.roles.get(key)
        if role is None or self.bot is not None or self.stands:
            return False
        t = max(t, self.w.t)
        if role in NOT_BUILT:
            if down:
                self.panel.say(NOT_BUILT[role], self.w.t)
            return True
        if not down and key not in self.held:           # (let go in a pause already)
            return True
        if down:
            self.held[key] = role
            self.panel.pressed(self.w, role, t)
        else:
            del self.held[key]
        try:
            self._into(t, key, role, down)
        except Exception as e:
            self._breaks(e)
        return True

    def _into(self, t: float, key: str, role: str, down: bool) -> None:
        try:
            self.show.key(t, role, down)
        except Fell as e:
            self._fell(e)
            t = max(t, self.w.t)
            self.show.key(t, role, down)
        self._write({"k": [t, key, role, int(down)]})

    def release(self, t: float) -> None:
        for key in list(self.held):
            self.press(t, key, False)

    # ---- a picture ------------------------------------------------------------------------------------------------------
    def picture(self, t: float | None, over=None, more: str = ""):
        """`more`: a word for the status line."""
        a = now()
        if t is not None and not self.stands:
            try:
                self._on(max(t, self.w.t), a)
            except Fell as e:
                self._fell(e)
            except Exception as e:
                self._breaks(e)
        b = now()
        cmds = self.art.compose(self.show)
        c = now()
        q = self.painter.picture(cmds, self.panel.get(self.show, more or f"{self.cost:.1f} ms a picture"), over)
        d = now()
        self.cost = 0.95 * self.cost + 0.05 * 1000 * (d - a)
        if t is not None:
            if len(self.rows) >= FLUSH:
                self._flush()
            u = self.w.us()
            self.rows.append([self.w.t, round(u.x, 1), round(u.y, 1), u.place, u.facing, *self.show.view(), *(round(1000 * v, 2) for v in (b - a, c - b, d - c)), 0.0, sum(q[0] == "s" for q in cmds)])
        return q

    def _on(self, t: float, begun: float) -> None:
        if self.bot is None:
            return self.panel.news(self.show.run(t))
        try:
            self.bot.to(t, lambda: now() - begun > BOT_S)
        except Fell:
            raise
        except Exception as e:
            if self.bot.stop is not None:                                                           # (he does nothing any more: it is the world's)
                raise
            self._stops(e)
        self.panel.news(self.show.seen())
        if self.bot.stop is not None and self.w.t - self.panel.said[1] > 2.0:                       # (said again for as long as it is looked at)
            self.panel.say(f"the bot stopped: {self.bot.stop} (Esc: the menu)", self.w.t)

    def so_far(self) -> tuple:
        """-> (its log, written up to now; the run's time there): what a film of it is made from while it is still on."""
        self._flush()
        return self.file, self.until

    def shown(self, ms: float) -> None:
        """How long the last picture took to its window."""
        if self.rows:
            self.rows[-1][ROW.index("ms shown")] = round(ms, 2)

    def _fell(self, e: Exception) -> None:
        self._write({"error": str(e)})
        self.w.again()

    def _stops(self, e: Exception) -> None:
        """A fault of the bot's: his run is over, as when he stops by himself."""
        self.bot.stop, self.bot.running = f"a fault of his, {type(e).__name__}", False
        self.fault = f"The bot stopped at {self.w.t:.1f} s by a fault of his own: {where(e)}. All of it is in {self.file}"
        self.panel.said = "", -9.0                                                                  # (nothing said a moment ago holds it up)
        self.wrong(e)
        self.bot.motor.release_all()

    def _breaks(self, e: Exception) -> None:
        """A fault of the world's: it stands from here on, for what it would do next is no run."""
        self.stands = True
        self.held.clear()
        self.fault = self.fault or f"The run broke off at {self.w.t:.1f} s by a fault: {where(e)}. All of it is in {self.file}"
        self.panel.say(f"the run broke off: a fault, {type(e).__name__} (Esc: the menu)", self.w.t)
        self.wrong(e)

    def wrong(self, e: Exception) -> None:
        """A fault of the code into the log, now: who asks for it once a fault has it there once."""
        self._write({"error": repr(e), "trace": "".join(traceback.format_exception(e))})
        self.log.flush()

    # ---- the log --------------------------------------------------------------------------------------------------------
    def _write(self, r: dict) -> None:
        self.log.write(json.dumps(r, default=float) + "\n")

    def _last_keys(self) -> None:
        """The bot's hand is closed with its run; what it still held is no key of the log."""
        self.bot.record = None
        self.bot.close()

    def _flush(self) -> None:
        for e in self.w.events[self.logged:]:
            self._write({"e": row(e)})
        self.logged = len(self.w.events)
        for r in self.rows:
            self._write({"p": r})
            self.until = r[0]
        i = ROW.index("ms world")
        self.ms += [r[i:i + 4] for r in self.rows]
        self.rows = []
        self.log.flush()

    def close(self) -> None:
        if self.log.closed:
            return
        if self.bot is not None:
            try:
                self._last_keys()
            except Exception as e:                      # (after a fault of his: the log is ended all the same)
                self.wrong(e)
        self._flush()
        ms = np.array(self.ms) if self.ms else np.zeros((1, 4))
        self._write({"end": {"seconds": self.w.t, "kills": self.show.kills, "exp": self.w.exp, "pictures": len(self.ms), "ms_p50": np.median(ms, 0).round(2).tolist(),
                             "ms_p99": np.percentile(ms, 99, 0).round(2).tolist()}})
        self.log.close()
