"""ONE RUN PLAYED BY HAND: its world, its pictures, its log. No window and no clock in it: whoever calls says when.

    s = Session(map, character, seed, folder)
    s.press(t, "space", True)       a key of the user's by its name -> did it mean anything
    s.picture(t) -> QImage          on to t; None: the world waits (the same moment again)
    s.release(t)                    every key he holds comes up (a pause)
    s.close()

THE LOG, <folder>/<date>_<time>_<character>_<map id>.jsonl, a JSON object a line:
    {"head": ...}                   the settings (they are the whole run together with the keys), what each key is, `row`: the names of the numbers of a picture's row
    {"k": [t, key, role, down]}     every key, at the exact time the world took it: played again they give the same events
    {"e": [what, t, ...]}           every event of the world (events.py)
    {"p": [...]}                    a picture
    {"error": ...}                  our body fell out of the map and was put back
    {"end": ...}                    the sums"""
import json
import subprocess
import time
from datetime import datetime
from pathlib import Path

import numpy as np

from ...config import corpus_root
from ..draw.art import Art
from ..draw.paint import Painter, Panel
from ..draw.show import Show
from ..events import row
from ..players.keys import roles
from ..settings import Character, Mobs, Settings
from ..world import Fell, World

REPO = Path(__file__).resolve().parents[3]
DEAD_S = 5.0                            # he lies dead this long (made up, as in the prototype the user judged)
ROW = ["t", "x", "y", "place", "facing", "camera x", "camera y", "ms world", "ms commands", "ms drawing", "ms shown", "sprites"]
FLUSH = 120                             # pictures between two writes of the log
NOT_BUILT = {"hide": "Dark Sight is not built yet", "loot": "nothing drops here: the simulator has no loot", "basic": "the plain throw is not built yet"}
now = time.perf_counter


def settings_of(map_id: int, character: str, seed: int) -> Settings:
    """The game's, with the two rules the user judged right in the prototype (2026-12-26): mobs that hop, the stars at their measured moments."""
    return Settings(map_id, Character(character), seed=seed, mobs=Mobs(hop=True), star_moments=True, again_s=DEAD_S)


def commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip() or None
    except OSError:
        return None


class Session:
    def __init__(self, map_id: int, character: str, seed: int, folder: Path | None = None, like: "Session | None" = None):
        """`like`: a session of the same map and character: its pictures are taken."""
        s = settings_of(map_id, character, seed)
        s.engine = commit()
        self.w, self.panel, self.held, self.cost = World(s), Panel(), {}, 0.0
        self.show = Show(self.w)
        self.art, self.painter = (like.art, like.painter) if like else self._pictures()
        self.roles = roles(self.w.sheet.prof)
        folder = folder or corpus_root() / "work" / "sim" / "play"
        folder.mkdir(parents=True, exist_ok=True)
        stamp, n = f"{datetime.now():%Y%m%d_%H%M%S}_{character.replace('/', '-')}_{map_id}", 1
        while (file := folder / f"{stamp}{'' if n == 1 else f'_{n}'}.jsonl").exists():
            n += 1
        self.file, self.log = file, open(file, "w", encoding="utf-8", newline="\n")
        self.rows, self.ms, self.logged = [], [], 0
        self._write({"head": {"simulated": True, "start": f"{datetime.now():%Y-%m-%d %H:%M:%S}", "settings": s.to_dict(), "fill": self.w.fill, "keys": self.roles, "row": ROW}})

    def _pictures(self) -> tuple:
        a = Art(self.w)
        return a, Painter(a)

    # ---- the user's keys ------------------------------------------------------------------------------------------------
    def press(self, t: float, key: str, down: bool) -> bool:
        role = self.roles.get(key)
        if role is None:
            return False
        t, u = max(t, self.w.t), self.w.us()
        if role in NOT_BUILT:
            if down:
                self.panel.say(NOT_BUILT[role], self.w.t)
            return True
        if not down and key not in self.held:           # (let go in a pause already)
            return True
        if down:
            self.held[key] = role
            name = role.split(":")[-1]
            if role.startswith("buff:") and name in u.ready:
                self.panel.say(f"{name}: {u.ready[name] - t:.0f} s of its cooldown left", self.w.t)
        else:
            del self.held[key]
        self._into(t, key, role, down)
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
    def picture(self, t: float | None, over=None):
        a = now()
        if t is not None:
            try:
                self.show.run(max(t, self.w.t))
            except Fell as e:
                self._fell(e)
        b = now()
        cmds = self.art.compose(self.show)
        c = now()
        q = self.painter.picture(cmds, self.panel.get(self.show, f"{self.cost:.1f} ms a picture"), over)
        d = now()
        self.cost = 0.95 * self.cost + 0.05 * 1000 * (d - a)
        if t is not None:
            if len(self.rows) >= FLUSH:
                self._flush()
            u = self.w.us()
            self.rows.append([self.w.t, round(u.x, 1), round(u.y, 1), u.place, u.facing, *self.show.view(), *(round(1000 * v, 2) for v in (b - a, c - b, d - c)), 0.0, sum(q[0] == "s" for q in cmds)])
        return q

    def shown(self, ms: float) -> None:
        """How long the last picture took to its window."""
        if self.rows:
            self.rows[-1][ROW.index("ms shown")] = round(ms, 2)

    def _fell(self, e: Exception) -> None:
        self._write({"error": str(e)})
        self.w.again()

    # ---- the log --------------------------------------------------------------------------------------------------------
    def _write(self, r: dict) -> None:
        self.log.write(json.dumps(r, default=float) + "\n")

    def _flush(self) -> None:
        for e in self.w.events[self.logged:]:
            self._write({"e": row(e)})
        self.logged = len(self.w.events)
        for r in self.rows:
            self._write({"p": r})
        i = ROW.index("ms world")
        self.ms += [r[i:i + 4] for r in self.rows]
        self.rows = []
        self.log.flush()

    def close(self) -> None:
        if self.log.closed:
            return
        self._flush()
        ms = np.array(self.ms) if self.ms else np.zeros((1, 4))
        self._write({"end": {"seconds": self.w.t, "kills": self.show.kills, "exp": self.w.exp, "pictures": len(self.ms), "ms_p50": np.median(ms, 0).round(2).tolist(),
                             "ms_p99": np.percentile(ms, 99, 0).round(2).tolist()}})
        self.log.close()
