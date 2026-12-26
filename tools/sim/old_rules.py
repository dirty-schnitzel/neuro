"""TODAY'S SIMULATOR'S CHARACTER, FOR THE GATES' TOOLS ALONE (PLAN-simulator step 4): a stand-in for neuro/sim/sheet.py's Sheet with the rules it had until step 4, so that the new
engine can still be held against tests/arena_floors.py. Nothing in neuro/ knows it; it goes with tests/world/ (step 11).

    World(settings, sheet=Old("recorded/Beeperz-2026-12-22", buffs));  Run(settings, sheet=...)
    Old(name, buffs, damage=True, touches=True)       with one of the two False that half is the calculated one: what each is worth apart (gate (c))

A mob's "HP" are the casts it takes, drawn from the character's recordings (tests/world/blows.json); a cast takes one of them at its first star, the second nothing; one cast in 38 does
nothing. Of the touches 24 % hit, each for 1.15 x the kind's PADamage; 532 HP, 422 MP, a potion +100 HP or +200 MP."""
import json
import math
from pathlib import Path

from neuro.sim.sheet import Potion, Sheet, _kind

BLOWS = Path(__file__).resolve().parents[2] / "tests" / "world" / "blows.json"
SAME_AS = {"Neuralz": "recorded/Neuralz-2026-12-22", "Beeperz": "recorded/Beeperz-2026-12-22", "JenkinsJob2": "recorded/JenkinsJob2-2026-12-10"}     # as he is now: his last recording's
MISS_SHARE, TOUCH_HITS, UNKNOWN = 0.026, 0.24, 2
HP, MP, GIVES = 532, 422, {"hp": (100, 0), "mp": (0, 200)}


class Old(Sheet):
    def __init__(self, name: str, buffs=(), damage: bool = True, touches: bool = True):
        super().__init__(name, None, buffs)
        self.old_damage, self.old_touches = damage, touches
        if touches:
            self.hp, self.mp = HP, MP
            self.potions = {role: Potion(q.name, *GIVES[role.split(":")[0]], q.many) for role, q in self.potions.items()}
        row = json.loads(BLOWS.read_text(encoding="utf-8")).get(SAME_AS.get(name, name))
        kinds = {int(k): {int(n): c for n, c in v.items()} for k, v in row["blows"].items()} if row else {}
        self._casts = {}
        for k, v in kinds.items():
            total, up, self._casts[k] = sum(v.values()), 0, []
            for casts, n in v.items():
                up += n
                self._casts[k].append((up / total, casts))
        self._power = max((_kind(k)["maxHP"] / max(v, key=v.get) for k, v in kinds.items()), default=None)

    def mob_hp(self, kind, hp_x=1.0, luck=None) -> int:
        if not self.old_damage:
            return super().mob_hp(kind, hp_x, luck)
        u, seen = luck().random(), self._casts.get(kind)
        if seen:
            n = next((casts for up, casts in seen if u < up), seen[-1][1])
            return n if hp_x == 1.0 else max(1, math.ceil(n * hp_x - 1e-9))
        n = UNKNOWN if self._power is None else _kind(kind)["maxHP"] / self._power
        return max(1, math.ceil(n * hp_x - 1e-9))

    def blows(self, kind, star, r) -> tuple:
        if not self.old_damage:
            return super().blows(kind, star, r)
        return ((None, False),) * 2 if r.random() < MISS_SHARE else ((1, False), (0, False))

    def touch(self, kind, r) -> int | None:
        if not self.old_touches:
            return super().touch(kind, r)
        return round(1.15 * float(_kind(kind).get("PADamage") or 1)) if r.random() < TOUCH_HITS else None
