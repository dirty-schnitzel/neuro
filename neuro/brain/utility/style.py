"""The player's style, the BRAIN's part (PLAN-utility.md B14; PLAN-motor.md E7, 3): what is the user's and no
character's - how low they let HP and MP fall before a potion, how long a goal is kept, what a second was worth to
them on a map. One JSON file per player, `styles/<name>.brain.json`, written by `tools/brain/replay_brain.py fit`
from the recordings; the brain reads it and holds no such number itself.

It stands BESIDE the Motor's style file (`styles/<name>.json`, PLAN-motor step M2's `tools/brain/style_fit.py`: the
hands - gestures, holds, gaps) while that step is built in another branch; PLAN-utility B14 means the two to be one
file, which is a merge of two dicts once both exist.

    v            the file's version (1)
    name         the player's name for it
    likeness     the dial's default, 0..1 (`--likeness` replaces it for a run; PLAN-utility B11)
    tier1        margin_s [lo, hi]: by how many seconds of rho another goal must lead the active one;
                 stay_s [lo, hi]: a goal's minimum stay, s - each drawn anew at every change of goal (B4)
    choice       {goal: {"tau": EXP of difference that matter, "kappa": the habit's weight}} for tier 2's choice
                 rule (B5); a goal not named: 1 and 1 (fitted per goal by the step that builds the goal)
    rho          [{"character", "map", "exp_s", ...}]: the EXP a second the user made with that recorded character
                 on that map - where rho starts (B3)
    potion       urge_s: the urge's scale, seconds of rho at a full need; hold_s [lo, hi]: the potion key's hold;
                 again_s [lo, hi]: the gap before one more press when no HUD step came;
                 hp / mp: {"shares": the user's HP / MP shares at their presses (hp: the ones above the critical
                 line), sorted - a line is drawn from them per episode (B8)}; mp also "keys": the user's share of
                 presses on the profile's first, second ... MP item (Two keys: "at the user's ratio")
Units: shares of the HP / MP max and seconds - none holds a character (PLAN-motor E7).
"""
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

STYLES = Path(__file__).resolve().parents[3] / "styles"
SUFFIX = ".brain.json"
VERSION = 1


class StyleError(ValueError):
    pass


@dataclass(frozen=True)
class Style:
    name: str
    likeness: float
    margin_s: tuple
    stay_s: tuple
    potion: dict
    choice: dict = field(default_factory=dict)
    rho: tuple = ()
    path: Path | None = field(default=None, compare=False)
    raw: dict = field(default_factory=dict, compare=False, repr=False)

    def tau(self, goal: str) -> float:
        return float((self.choice.get(goal) or {}).get("tau", 1.0))

    def kappa(self, goal: str) -> float:
        return float((self.choice.get(goal) or {}).get("kappa", 1.0))

    def rho_for(self, character: str, map_id) -> float | None:
        """The user's EXP a second with that character on that map; None: no recording of it was fitted."""
        for r in self.rho:
            if r.get("character") == character and int(r.get("map", -1)) == int(map_id):
                return float(r["exp_s"])
        return None

    def quantile(self, use: str, u: float) -> float:
        """The user's share at a press of a `use` potion at the quantile u (0..1) of their own presses: the
        empirical quantile function, straight lines between the sorted shares."""
        v = self.potion[use]["shares"]
        return float(np.interp(u * (len(v) - 1), np.arange(len(v)), v))

    def key_habit(self, use: str, n: int) -> float:
        """The user's share of presses on the profile's n-th item of that use (1.0: no ratio fitted)."""
        k = self.potion[use].get("keys") or ()
        return float(k[n]) if n < len(k) and k[n] > 0 else (1.0 if not k else 1e-6)


def _need(d, k, where, kind=None):
    if not isinstance(d, dict) or k not in d:
        raise StyleError(f"{where}: `{k}` is missing")
    v = d[k]
    if kind is not None and not isinstance(v, kind):
        raise StyleError(f"{where}: `{k}` = {v!r} is not {kind if isinstance(kind, tuple) else kind.__name__}")
    return v


def _range(d, k, where) -> tuple:
    v = _need(d, k, where, list)
    if len(v) != 2 or not all(isinstance(x, (int, float)) for x in v) or v[0] > v[1] or v[0] < 0:
        raise StyleError(f"{where}: `{k}` = {v!r} is not [low, high]")
    return float(v[0]), float(v[1])


def parse(d: dict, path: Path | None = None) -> Style:
    """A style from its parsed JSON; what it lacks is refused by name (no default stands in for a player's number)."""
    where = str(path or "style")
    if _need(d, "v", where, int) != VERSION:
        raise StyleError(f"{where}: version {d['v']}, this code reads {VERSION}")
    t1 = _need(d, "tier1", where, dict)
    pot = _need(d, "potion", where, dict)
    potion = {"urge_s": float(_need(pot, "urge_s", where + " potion", (int, float))),
              "hold_s": _range(pot, "hold_s", where + " potion"), "again_s": _range(pot, "again_s", where + " potion")}
    for use in ("hp", "mp"):
        p = _need(pot, use, where + " potion", dict)
        sh = _need(p, "shares", f"{where} potion.{use}", list)
        if not sh or not all(isinstance(x, (int, float)) and 0 <= x <= 1 for x in sh):
            raise StyleError(f"{where} potion.{use}: `shares` is not a list of shares 0..1")
        potion[use] = {"shares": tuple(sorted(float(x) for x in sh)), "keys": tuple(float(x) for x in p.get("keys") or ())}
    like = float(_need(d, "likeness", where, (int, float)))
    if not 0 <= like <= 1:
        raise StyleError(f"{where}: `likeness` = {like} is not 0..1")
    return Style(str(_need(d, "name", where, str)), like, _range(t1, "margin_s", where + " tier1"),
                 _range(t1, "stay_s", where + " tier1"), potion, dict(d.get("choice") or {}),
                 tuple(d.get("rho") or ()), path, d)


def path_of(name) -> Path:
    p = Path(name)
    return p if p.suffix == ".json" else STYLES / f"{name}{SUFFIX}"


def load(name) -> Style:
    """The style `name` (styles/<name>.brain.json, or a path to such a file)."""
    p = path_of(name)
    if not p.exists():
        have = sorted(x.name[:-len(SUFFIX)] for x in STYLES.glob("*" + SUFFIX)) if STYLES.exists() else []
        raise StyleError(f"no style {p} - the styles there are: {', '.join(have) or 'none'} "
                         f"(tools/brain/replay_brain.py fit writes one)")
    try:
        return parse(json.loads(p.read_text(encoding="utf-8")), p)
    except json.JSONDecodeError as e:
        raise StyleError(f"{p}: {e}") from None
