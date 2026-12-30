"""A SWING BY THE CLIENT FILES (assets/mcw/attacks.json, from Character Afterimage): the boxes of a weapon type's stances against a mob's body box, and how long a
stance takes at an attack speed. Read by the facts registry (facts.py) and the events' rules of whose hit it was (events.py).

THE BOXES are relative to our feet, facing left. A swing picks one of the weapon's stances at random (spear / polearm: stabT1/T2, swingT2, swingP1/P2 - the same
boxes for both, checked 2026-11-05), so a mob is SURELY hit only where every stance's box overlaps its body, and MAYBE hit where any one does. Spear vs Bubbling: sure
27..137 px in front (dx = mob feet - our feet, in front > 0), maybe -2..159; the user's farming recording agrees: swings hit 70-90 % of the mobs 0..140 px in front.
THE LENGTH (`stance_ms`; docs/game_rules.md F1, meowdb section 4): each frame lasts trunc(its delay x (10 + tier) / 16), the tier = the weapon's attackSpeed + a
matching Booster's change, held to 0..10; the time MW shows players = that rounded up to 30 ms. A polearm at 8: stab 842 (870), swing 898 (900) ms. `swing_s`: the
longest of the weapon's stances (swings 800 ms, stabs 750) x (10 + attackSpeed) / 16: a polearm 0.90 s, live 0.89-0.92 s. A claw's throw is timed by its afterImage's
stances ("swordOL") by the same rule; their boxes are never its reach (that is facts.py's)."""
from dataclasses import dataclass
from statistics import median

FINISHERS = ("F",)                   # stances ending in F (swingPF, stabTF): skill finishers, not a plain swing


@dataclass
class Box:
    """Reach against one mob type, in front-positive px: a mob whose feet are at dx (in front > 0), dy (y down,
    mob feet - our feet) is hit if lo <= dx <= hi and ylo <= dy <= yhi."""
    lo: float
    hi: float
    ylo: float
    yhi: float

    def has(self, dx: float, dy: float, margin: float = 0.0) -> bool:
        return self.lo + margin <= dx <= self.hi - margin and self.ylo <= dy <= self.yhi


def body(mob: dict) -> tuple:
    """A mob's body box (lt x, lt y, rb x, rb y), facing left, median over its stand / move frames."""
    fr = [f for a in ("stand", "move") for f in (mob.get("frames") or {}).get(a, []) if f.get("lt") and f.get("rb")]
    if not fr:
        return (-25, -40, 25, 0)
    return tuple(median(f[k][i] for f in fr) for k, i in (("lt", 0), ("lt", 1), ("rb", 0), ("rb", 1)))


def boxes_vs(stances: list, mob_box: tuple) -> tuple:
    """(sure, maybe) Box of these stance boxes against a mob body. The attack box (facing left) [ltx, rbx] becomes
    [-rbx, -ltx] in front; the mob's body (symmetric enough: we use its half-widths) widens it on both sides."""
    hw_l, hw_r = -mob_box[0], mob_box[2]               # the mob's half-widths (facing left); either side may face us
    hw = (hw_l + hw_r) / 2
    h = -mob_box[1]                                     # body height above its feet
    los, his, ylos, yhis = [], [], [], []
    for ltx, lty, rbx, rby in stances:
        los.append(-rbx - hw)
        his.append(-ltx + hw)
        ylos.append(lty)                                # mob feet above the box top: its body hangs into the box
        yhis.append(rby + h)                            # mob feet below: its top must still reach the box bottom
    sure = Box(max(los), min(his), max(ylos), min(yhis))
    maybe = Box(min(los), max(his), min(ylos), max(yhis))
    return sure, maybe


def stance_ms(delays, tier: int, rounded: bool = False) -> int:
    """THE RULE: a stance's length in ms at an attack speed tier - each frame trunc(delay x (10 + tier) / 16), the
    tier held to 0..10, summed; `rounded`: up to a multiple of 30 ms (the time MW shows players, "a model")."""
    tier = min(10, max(0, int(tier)))
    ms = sum(int(d) * (10 + tier) // 16 for d in delays)
    return -(-ms // 30) * 30 if rounded else ms


def plain_stances(attacks: dict, weapon: str) -> list:
    """The stance names of a weapon type's plain attack (attacks.json: no finisher, not lying down)."""
    return [st for st in attacks["weapons"][weapon] if not st.endswith(FINISHERS) and not st.startswith("prone")]


def weapon_boxes(attacks: dict, weapon: str) -> list:
    """The boxes [ltx, lty, rbx, rby] of a weapon type's plain stances."""
    return [attacks["weapons"][weapon][st] for st in plain_stances(attacks, weapon)]


def swing_s(attacks: dict, weapon: str, attack_speed: int) -> float:
    """The weapon type's swing length in s: its longest plain stance (see the module's text)."""
    ms = attacks.get("stance_ms") or {}
    return max(ms.get(st, 800) for st in plain_stances(attacks, weapon)) * (10 + attack_speed) / 16 / 1000
