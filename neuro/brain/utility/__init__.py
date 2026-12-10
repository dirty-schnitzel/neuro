"""The utility brain (PLAN-utility.md): a two-tier utility AI. This file only WIRES the parts; no rule lives here.

    ONE TICK (B1):  the tracker's state + our keys + the facts registry
        -> situation.py   the Situation: the derived facts, once a tick (every fact of ours from the registry)
        -> value.py       rho, our EXP a second: the price of a second; an option's net value
        -> tiers.py       TIER 1 which goal owns the body (commitment, yield points), which background goal fires;
                          TIER 2 which of a goal's options (the choice rule); the decision log
        -> a file a goal  potion.py (background; step 1). Combat, Loot, Buff, Rest: steps 2-5
        -> intents        what to do, by role - runtime/hunt_utility.py hands them to the Motor
    style.py              the player's numbers (styles/<name>.brain.json): none of them is in this code

`Utility.step(t, us, mobs, keys, events)` -> (the intents, a stop reason or None). THE STOPS (B12; step 1's): we
died; HP under the critical line with no HP potion left; MP under one cast with no MP potion left. The Lie
Detector, the focus, the window and a lost scene camera stay outside the brain (the hunt loop).
`Utility.log` = the tick's decision log (tiers.py) with `ms`, what the Situation and both tiers cost.
"""
import time
from collections import Counter

from . import value
from .potion import Potion
from .situation import Look
from .tiers import Tiers


class Utility:
    def __init__(self, cfg, registry, profile, style, hz, map_id, graph=None, likeness: float | None = None,
                 area=None):
        """`cfg`: config.Config; `registry`: the facts (track/facts.py); `profile`: the character's; `style`: the
        player's (style.py); `graph`: the map's (rho's start with no style value); `area`: graph node ids."""
        self.cfg, self.registry, self.style, self.hz = cfg.utility, registry, style, hz
        self.likeness = next(v for v in (likeness, cfg.utility.likeness, style.likeness) if v is not None)
        start, self.rho_why = value.start_rate(style, profile.name, map_id, graph, registry, self.cfg.round_s)
        self.rho = value.Rho(start, self.cfg.rho_window_s)
        self.look = Look(registry, profile, area)
        self.potions = {use: Potion(use, style, self.cfg, hz, self.likeness) for use in ("hp", "mp")}
        self.tiers = Tiers(list(self.potions.values()), style, hz, self.likeness)
        self.situation = None
        self.log = {}
        self.stats = Counter()
        self.ms = []                            # every tick's cost, ms

    def set_profile(self, profile) -> None:
        """The character's file was read again (its facts are in the registry already)."""
        self.look.set_profile(profile)

    def reset(self) -> None:
        """After a pause (the focus lost, the scene camera found again): nothing is waited for."""
        for p in self.potions.values():
            p.asked_t = p.down_t = p.again_t = None

    @property
    def mode(self) -> str:
        """The tick in one word, for the ticks log."""
        if self.log.get("stop"):
            return "STOP"
        fg = self.log.get("fg")
        return fg.upper() if fg else ("POTION" if self.log.get("fired") else "IDLE")

    def describe(self) -> str:
        s = self.style
        return (f"utility brain: style {s.name!r}, likeness {self.likeness:g}; goals " +
                ", ".join(g.name for g in self.tiers.goals) + f"; rho starts at {self.rho.start:.2f} EXP a second "
                f"({self.rho_why}); the critical HP line {self.cfg.hp_critical:g}")

    def _stop(self, s) -> str | None:
        hp, mp = self.potions["hp"], self.potions["mp"]
        if s.hp is not None and s.hp <= 0:
            return "we died"
        share = s.hp_share
        if share is not None and share < self.cfg.hp_critical and hp.gone(s):
            return f"HP {share:.0%} is under the critical line and no HP potion is left"
        cast = s.f.cast_mp
        if s.mp is not None and cast and s.mp < cast and mp.gone(s):
            return f"MP {s.mp} is under one cast ({cast}) and no MP potion is left"
        return None

    def step(self, t: float, us: dict, mobs, keys, events, buffs_until: dict | None = None, expect=None) -> tuple:
        t0 = time.perf_counter()
        rho = self.rho.update(t, us.get("exp"))
        s = self.situation = self.look.of(t, us, mobs, keys, events, rho, self.rho.price(), buffs_until, expect)
        stop = self._stop(s)
        if stop is not None:
            self.log = {"t": round(t, 4), "fg": None, "rho": round(rho, 4), "goals": {}, "choices": [], "fired": [],
                        "acts": [], "ms": None, "stop": stop}
            return [], stop
        acts = self.tiers.step(s)
        self.log = self.tiers.log
        for a in acts:
            self.stats[f"{a.goal} taps"] += 1
        ms = 1000 * (time.perf_counter() - t0)
        self.log["ms"] = round(ms, 4)
        self.ms.append(ms)
        return acts, None
