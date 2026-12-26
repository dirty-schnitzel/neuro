"""A CHARACTER'S NUMBERS: the profile and the buffs that run -> what the world plays with. Star throwers only: any other profile is refused with the reason.

    s = Sheet("Neuralz")
    s.now(("Haste",))            -> Now: speeds, swing, the star's band ... with these buffs running (by the registry, track/facts.py)
    s.casts_a_kill(kind, u)      -> the casts a mob of that kind takes, u drawn in 0..1

TODAY'S RULES (step 1). The casts a kill are drawn from the character's recordings (data/casts_a_kill.json), HP, MP and the potions are one set for everybody (data/everybody.json,
made up): step 4 calculates all of it from level, points, gear and skills, and reads the changes, which are refused until then."""
import functools
import json
import math
from pathlib import Path
from typing import NamedTuple

from .. import profile
from ..config import Config
from ..gamedata import ROOT, load_skills
from ..track import facts as F

DATA = Path(__file__).resolve().parent / "data"
CASTS_UNKNOWN = 2                       # a character with no recording at all: every mob takes this many (made up)


class Refused(ValueError):
    """The simulator cannot play this character."""


class Now(NamedTuple):
    """What changes with the buffs."""
    walk: float                         # px/s
    climb: float
    jump: float
    gravity: float                      # px/s^2
    swing: float                        # s
    band: tuple                         # rules.in_band
    lip: tuple | None                   # (our hand over our feet, how deep under the ground the line may run, how much higher the mob's floor is at least)


class Buff(NamedTuple):
    mp: int
    hp: int
    action_s: float                     # how long it holds the body (one with no action of its own: the swing's time, as the brain and the Motor take it; not measured)
    time_s: float
    cooldown_s: float                   # from its key; 0: none


def _data(name: str) -> dict:
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


@functools.lru_cache(None)
def _hp(kind: int) -> float:
    return float(json.loads((ROOT / "mobs" / str(kind) / "mob.json").read_text(encoding="utf-8"))["info"]["maxHP"])


class Sheet:
    def __init__(self, name: str, changes: dict | None = None, buffs=()):
        """`changes` and `buffs` (the ones that always run): settings.Character's."""
        if changes:
            raise Refused(f"character.changes {sorted(changes)}: not built before step 4")
        self.name, self.always = name, tuple(buffs)
        self.prof = p = profile.load(self.name)
        self.cfg, self.skills = Config(), load_skills()
        unknown = [b for b in self.always if p.skill(b) is None or p.skill(b).use != "buff"]
        if unknown:
            raise Refused(f"{self.name}: no buff of his: {', '.join(unknown)}")
        reg = self._registry(())
        if reg.get("us.throw_band") is None:
            raise Refused(f"{self.name} carries a {p.weapon_class} ({p.weapon}): only star throwers can be played, melee is not built")
        attack = next((s for s in p.skills if s.key and s.use == "single"), None)
        if attack is None:
            raise Refused(f"{self.name}: no single-target skill on a key: nothing to throw with")
        self.attack, self.holds, self.cost = attack.name, bool(attack.hold), int(reg[f"skill.{attack.name}.mp"])
        self.key_lag, self.mp_lag = float(reg["us.takeoff_lag_s"]), float(reg["us.cast_lag_s"])
        self.flight = tuple((self.cfg.events.flight.get(p.weapon_class) or {}).get("hit", (0.57, 0.0013)))      # rules.star_lands
        self.buffs = {}
        for s in p.skills:
            time_s = p.buff_time(s.name, self.skills) if s.use == "buff" else None
            if time_s is not None:                                              # (a level not known has no length: its key does nothing)
                q = f"skill.{s.name}"
                self.buffs[s.name] = Buff(int(reg.get(q + ".mp") or 0), int(reg.get(q + ".hp") or 0), float(reg.get(q + ".action_s") or reg["us.swing_s"]), time_s,
                                          float(reg.get(q + ".cooldown_s") or 0.0))
        every = _data("everybody")
        self.hp, self.mp, self.potion, self.potions = every["hp"], every["mp"], every["potion"], every["potions"]
        self._casts, self._power = self._recorded()
        self._now: dict = {}

    def _registry(self, active: tuple) -> F.Facts:
        reg = F.base(self.cfg)
        F.add_profile(reg, self.prof, self.skills, active=active)
        return reg

    def now(self, running=()) -> Now:
        """With the buffs `running` and the ones that always run."""
        on = tuple(s.name for s in self.prof.skills if s.name in running or s.name in self.always)
        if on not in self._now:
            r = self._registry(on)
            lip = r.get("us.throw_lip")
            self._now[on] = Now(*(float(r[k]) for k in ("us.walk_speed", "us.climb_speed", "us.jump_speed", "game.gravity", "us.swing_s")),
                                tuple(float(v) for v in r["us.throw_band"]), None if lip is None else tuple(float(v) for v in lip))
        return self._now[on]

    # ---- the casts a kill (docs/game_rules.md F4 has the formula they come from; here they are drawn)
    def _recorded(self) -> tuple:
        """-> {kind: [(the share of the kills up to here, casts)]} of his recordings, and the HP one cast must take to explain them."""
        d = _data("casts_a_kill")
        row = d.get(d["same as"].get(self.name, self.name))
        kinds = {int(k): {int(n): c for n, c in v.items()} for k, v in row["blows"].items()} if row else {}
        out = {}
        for k, v in kinds.items():
            total, up, out[k] = sum(v.values()), 0, []
            for casts, n in v.items():
                up += n
                out[k].append((up / total, casts))
        return out, max((_hp(k) / max(v, key=v.get) for k, v in kinds.items()), default=None)

    def casts_a_kill(self, kind: int, u: float, hp_x: float = 1.0) -> int:
        """`hp_x`: the factor on the mob's HP."""
        seen = self._casts.get(kind)
        if seen:
            n = next((casts for up, casts in seen if u < up), seen[-1][1])
            return n if hp_x == 1.0 else max(1, math.ceil(n * hp_x - 1e-9))
        if self._power is None:
            return max(1, math.ceil(CASTS_UNKNOWN * hp_x - 1e-9))
        return max(1, math.ceil(_hp(kind) * hp_x / self._power - 1e-9))
