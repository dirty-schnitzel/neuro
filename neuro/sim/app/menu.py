"""THE MENU over the picture, as text and keys: no window in it. It changes a choice of its own; nothing is played with it before "restart", and no file is written."""
import functools
import json

from ..draw.paint import map_name
from ..sheet import DATA


@functools.lru_cache(1)
def offered() -> dict:
    """{"maps": [ids], "characters": [profiles]}: data/offer.json (step 8: every map with a scene)."""
    return json.loads((DATA / "offer.json").read_text(encoding="utf-8"))


PLAYERS = ("you", "the bot")
SPEEDS = (0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0)                                  # times real time, the bot's


def other_speed(speed: float, step: int) -> float:
    return SPEEDS[min(max(SPEEDS.index(speed) + step, 0), len(SPEEDS) - 1)]


class Menu:
    def __init__(self, map_id: int, character: str, seed: int, who: str = "you", speed: float = 1.0):
        self.at, self.map, self.character, self.seed, self.who, self.speed = 0, map_id, character, seed, who, speed
        self.rows = ("go on", "map", "character", "seed", "player", "speed", "restart", "quit")

    @property
    def chosen(self) -> tuple:
        return self.map, self.character, self.seed, self.who

    def items(self) -> list:
        speed = f"speed:  < {self.speed:g} x >" if self.who == "the bot" else "speed:  1 x (watch the bot to change it)"
        return ["go on", f"map:  < {map_name(self.map)} >", f"character:  < {self.character} >", f"seed:  < {self.seed} >", f"player:  < {self.who} >", speed, "restart with these", "quit"]

    def key(self, name: str) -> str | None:
        """A key-down -> what is to be done: "go on", "restart", "quit"; None: nothing but what the menu shows."""
        what = self.rows[self.at]
        if name in ("up", "down"):
            self.at = (self.at + (1 if name == "down" else -1)) % len(self.rows)
        elif name in ("left", "right"):
            step = 1 if name == "right" else -1
            if what == "seed":
                self.seed = max(0, self.seed + step)
            elif what == "player":
                self.who, self.speed = PLAYERS[(PLAYERS.index(self.who) + step) % len(PLAYERS)], 1.0
            elif what == "speed" and self.who == "the bot":
                self.speed = other_speed(self.speed, step)
            elif what in ("map", "character"):
                q, now = offered()[what + "s"], getattr(self, what)
                setattr(self, what, q[((q.index(now) if now in q else 0) + step) % len(q)])
        elif name == "esc":
            return "go on"
        elif name in ("enter", "space") and what in ("go on", "restart", "quit"):
            return what
        return None
