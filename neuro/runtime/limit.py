"""THE HUNT'S LIMIT, on the game's clock (PLAN-utility step 5, B10; the user, 2026-12-24: "a changing number between 150-180 mins", and "after game is
closed no limit"). One clock a character, in a small file outside git (runs/limit/<character>.json): when its first hunt in this game began, and the limit
drawn then from config `limit_min`. It is the wall's time from there on: F8, a new F7, a Lie Detector, the user's own play and a restart of the program do
not set it back. THE GAME CLOSED does (`closed`: the exit seen through, the game's window gone for `limit_gone_s`): the next hunt draws a new one. Closed
while the program was off cannot be seen: `--limit new`.
After the limit a hunt is refused until the game is closed. `--limit off`: none. `--limit MINUTES`, for the live check only: that long from each hunt's
start, no file read or written. What happens at the limit: brain/utility/rest.py (the last rest), runtime/exit_game.py (the exit).
"""
import json
import random
import time
from pathlib import Path

DIR = Path(__file__).resolve().parents[2] / "runs" / "limit"


class GameClock:
    def __init__(self, character: str, cfg, rng=None, root=None, now=time.time):
        """`cfg`: config.Utility (`limit`: None = drawn, "new", "off", or minutes)."""
        self.character, self.cfg, self.rng, self.now = character, cfg, rng or random.Random(), now
        self.root = Path(root or DIR)           # (DIR read here: a test sets its own)
        self.limit_s = self.gone_s = None       # as of the last `start`

    @property
    def path(self) -> Path:
        return self.root / f"{self.character.replace('/', '_')}.json"

    def _read(self) -> dict | None:
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
            return {"from": float(d["from"]), "limit_s": float(d["limit_s"])} if not d.get("closed") else None
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def _write(self, path: Path, d: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(d), encoding="utf-8")
        tmp.replace(path)

    def start(self) -> float | None:
        """A hunt is about to start -> the seconds until the limit (negative: past it; None: there is none)."""
        c, now = self.cfg, self.now()
        if c.limit == "off":
            self.limit_s = self.gone_s = None
            return None
        if c.limit not in (None, "new"):
            self.limit_s, self.gone_s = 60.0 * float(c.limit), 0.0
            return self.limit_s
        d = None if c.limit == "new" else self._read()
        c.limit = None                          # (`new`: this once)
        if d is None:
            d = {"from": now, "limit_s": round(60.0 * self.rng.uniform(*c.limit_min), 1)}
            self._write(self.path, d)
        self.limit_s, self.gone_s = d["limit_s"], now - d["from"]
        return self.limit_s - self.gone_s

    def closed(self) -> None:
        """The game was closed: every character's clock ends with it."""
        for p in self.root.glob("*.json") if self.root.exists() else ():
            self._write(p, {"closed": self.now()})

    def line(self) -> str:
        if self.limit_s is None:
            return "the hunt's limit: OFF (--limit off)"
        return f"the hunt's limit: {self.limit_s / 60:.0f} min on the game's clock, {self.gone_s / 60:.0f} gone"

    def refusal(self) -> str:
        return (f"the limit: {self.gone_s / 60:.0f} min since this game's first hunt, its limit was {self.limit_s / 60:.0f} - no hunt until the game is "
                "closed (closed already, with this program off: start it with --limit new; --limit off overrides it)")
