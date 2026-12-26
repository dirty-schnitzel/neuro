"""THE MENU over the picture, as text and keys: no window in it. It changes a choice of its own; nothing is played with it before "restart", and no file is written."""
import functools
import json

from ..draw.paint import map_name
from ..sheet import DATA


@functools.lru_cache(1)
def offered() -> dict:
    """{"maps": [ids], "characters": [profiles]}: data/offer.json (step 8: every map with a scene)."""
    return json.loads((DATA / "offer.json").read_text(encoding="utf-8"))


class Menu:
    def __init__(self, map_id: int, character: str, seed: int):
        self.at, self.map, self.character, self.seed = 0, map_id, character, seed
        self.rows = ("go on", "map", "character", "seed", "restart", "quit")

    @property
    def chosen(self) -> tuple:
        return self.map, self.character, self.seed

    def items(self) -> list:
        return ["go on", f"map:  < {map_name(self.map)} >", f"character:  < {self.character} >", f"seed:  < {self.seed} >", "restart with these", "quit"]

    def key(self, name: str) -> str | None:
        """A key-down -> what is to be done: "go on", "restart", "quit"; None: nothing but what the menu shows."""
        what = self.rows[self.at]
        if name in ("up", "down"):
            self.at = (self.at + (1 if name == "down" else -1)) % len(self.rows)
        elif name in ("left", "right"):
            step = 1 if name == "right" else -1
            if what == "seed":
                self.seed = max(0, self.seed + step)
            elif what in ("map", "character"):
                q, now = offered()[what + "s"], getattr(self, what)
                setattr(self, what, q[((q.index(now) if now in q else 0) + step) % len(q)])
        elif name == "esc":
            return "go on"
        elif name in ("enter", "space") and what in ("go on", "restart", "quit"):
            return what
        return None
