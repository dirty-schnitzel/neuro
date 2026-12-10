"""The Situation (PLAN-utility.md B2): the derived facts, once a tick - what both tiers read. Built from the
tracker's state (us, the mob records), our own keys as the Motor sent them, the facts registry and rho. Nothing in
it is remembered from the tick before but the tick period.

EVERY FACT OF OURS IS THE REGISTRY'S (`OurFacts`; PLAN-motor.md E7), read again on every tick, never a constant:
the walk and climb speeds, the jump (take-off speed, air time, apex, a walking jump's hop), the swing, the reach of
a throw and its box, the punch zone, the path's two lags as this run measures them, the attack skill and a cast's
MP, the buffs running. A buff that begins or ends, a re-read profile, a lag measured: the next Situation has it.

    us       seen (our tag found on this frame: else the last values stand), x, y (feet, map px), place (stand /
             air / rope), node, floor (the node under us; in the air: the one we left), facing (a belief), act;
             hp / hp_max / mp / mp_max / exp as the HUD shows them (None: not read yet)
    items    {use: ((key, left), ...)}: the profile's items of that use in its order, each with the count the hotkey
             reader shows on its key (None: not read; 0: the slot holds no item)
    downs    {key: when}: our key-downs the Motor sent since the last tick
    buffs    {skill: seconds left}
    mobs     arrays, one entry a mob in the state (a tentative track is not one yet): mob_id, mob_kind, mob_x,
             mob_y, mob_node, mob_seen (found on this frame), mob_live (not dying), mob_hp (its meter's share; NaN)
    box      {-1: [...], +1: [...]}: THE BOX ON EACH SIDE - indices of the SEEN LIVE mobs a throw to that side can
             hit, nearest first: the mob's body reaches inside 0..R in front (R = the reach; the body's wider half,
             as track/events.py judges a throw) and its feet are 75 px above to 110 px below ours (the registry's
             `us.throw_box`). Taken at our feet's height NOW; a jump-shot's box at the height of the cast's moment
             is step 2's. Empty while we are not seen.
    rho      our EXP a second (value.py); price: what a second is worth to an urge
    area     the graph nodes we may hunt on (None: all); events: the tracker's events of this tick
    period   the tick period, s: the median of the last ticks' gaps (one frame period is added wherever a moment is
             read off the picture); free_at: the Motor's expectation (PLAN-motor M2), None until it exists
Step 3 adds the nodes of the area (mobs known, spawn points due, seconds from here), step 4 the drops.
"""
from collections import deque
from dataclasses import dataclass, field

import numpy as np

EMPTY_I = np.zeros(0, np.int64)
EMPTY_F = np.zeros(0, np.float64)
EMPTY_B = np.zeros(0, bool)
ALIVE = ("live", "hit")
PERIODS = 30                    # the tick period: the median of this many gaps
FACTS = {"walk_speed": "us.walk_speed", "climb_speed": "us.climb_speed", "jump_speed": "us.jump_speed",
         "air_s": "us.air_s", "apex_px": "us.apex_px", "hop_px": "us.hop_px", "swing_s": "us.swing_s",
         "reach": "us.throw_px", "punch_px": "game.punch_px", "gravity": "game.gravity",
         "takeoff_lag_s": "us.takeoff_lag_s", "cast_lag_s": "us.cast_lag_s", "speed": "us.speed", "jump": "us.jump",
         "attack_speed": "us.attack_speed"}


@dataclass(frozen=True)
class OurFacts:
    """What the registry says of our character now (the names: FACTS; PLAN-motor E7's first two tables)."""
    walk_speed: float | None = None
    climb_speed: float | None = None
    jump_speed: float | None = None
    air_s: float | None = None
    apex_px: float | None = None
    hop_px: float | None = None
    swing_s: float | None = None
    reach: float | None = None              # a throw's reach R, px (None: the weapon throws nothing)
    punch_px: float | None = None
    gravity: float | None = None
    takeoff_lag_s: float | None = None
    cast_lag_s: float | None = None
    speed: float | None = None
    jump: float | None = None
    attack_speed: int | None = None
    box: tuple | None = None                # the throw's box: (front lo, hi, feet dy lo, hi)
    attack: str | None = None               # the attack skill (the profile's first `single` skill)
    cast_mp: int | None = None              # ... what a cast of it costs
    buffs: tuple = ()

    @classmethod
    def of(cls, reg) -> "OurFacts":
        get = reg.get
        key = get("key.role.attack")
        bound = get(f"key.{key}") if key else None
        attack = bound.split(":", 1)[1] if bound and bound.startswith("skill:") else None
        box = get("us.throw_box")
        return cls(**{name: get(fact) for name, fact in FACTS.items()}, box=None if box is None else tuple(box),
                   attack=attack, cast_mp=get(f"skill.{attack}.mp") if attack else None,
                   buffs=tuple(get("us.buffs") or ()))


@dataclass
class Situation:
    t: float
    period: float = 0.0
    seen: bool = False
    x: float | None = None
    y: float | None = None
    place: str | None = None
    node: int = 0
    floor: int = 0
    facing: int = 0
    act: str = "unknown"
    hp: int | None = None
    hp_max: int | None = None
    mp: int | None = None
    mp_max: int | None = None
    exp: int | None = None
    items: dict = field(default_factory=dict)
    downs: dict = field(default_factory=dict)
    buffs: dict = field(default_factory=dict)
    f: object = None
    rho: float = 0.0
    price: float = 0.0
    area: frozenset | None = None
    mob_id: np.ndarray = field(default_factory=lambda: EMPTY_I)
    mob_kind: np.ndarray = field(default_factory=lambda: EMPTY_I)
    mob_x: np.ndarray = field(default_factory=lambda: EMPTY_F)
    mob_y: np.ndarray = field(default_factory=lambda: EMPTY_F)
    mob_node: np.ndarray = field(default_factory=lambda: EMPTY_I)
    mob_seen: np.ndarray = field(default_factory=lambda: EMPTY_B)
    mob_live: np.ndarray = field(default_factory=lambda: EMPTY_B)
    mob_hp: np.ndarray = field(default_factory=lambda: EMPTY_F)
    box: dict = field(default_factory=lambda: {-1: EMPTY_I, 1: EMPTY_I})
    events: list = field(default_factory=list)
    free_at: float | None = None

    @property
    def hp_share(self) -> float | None:
        return self.hp / self.hp_max if self.hp is not None and self.hp_max else None

    @property
    def mp_share(self) -> float | None:
        return self.mp / self.mp_max if self.mp is not None and self.mp_max else None


class Look:
    """Builds the tick's Situation. Kept between ticks: the registry, the profile's items by use, each mob kind's
    half body width (the registry's `mob.<kind>.body_box`), the area, the last tick gaps."""

    def __init__(self, registry, profile, area=None):
        self.registry = registry
        self.area = frozenset(area) if area else None
        self.half = {}
        self.gaps = deque(maxlen=PERIODS)
        self.last_t = None
        self.set_profile(profile)

    def set_profile(self, profile) -> None:
        """The character's file as read now: which keys hold its items, by use, in the file's order."""
        self.profile = profile
        self.item_keys = {}
        for i in profile.items:
            self.item_keys.setdefault(i.use, []).append(i.key)

    def _half(self, kind: int) -> float:
        h = self.half.get(kind)
        if h is None:
            b = self.registry.get(f"mob.{kind}.body_box")
            h = self.half[kind] = 0.0 if not b else float(max(-b[0], b[2], 0))
        return h

    def of(self, t: float, us: dict, mobs, keys, events, rho: float, price: float, buffs_until: dict | None = None,
           expect=None) -> Situation:
        """`us`: track/us.Us.state(); `mobs`: the tracker's records (track/state.Mob); `keys`: our key events sent
        since the last tick; `events`: this tick's; `buffs_until`: track/facts.Buffs.until; `expect`: the Motor's."""
        if self.last_t is not None and t > self.last_t:
            self.gaps.append(t - self.last_t)
        self.last_t = t
        f = OurFacts.of(self.registry)
        slots = us.get("slots") or {}
        items = {}
        for use, ks in self.item_keys.items():
            row = []
            for k in ks:
                sl = slots.get(k)
                row.append((k, None if sl is None else (sl.get("amount") if sl.get("kind") == "item" else 0)))
            items[use] = tuple(row)
        hp, mp = us.get("hp"), us.get("mp")
        place, node = us.get("place"), us.get("node") or 0
        s = Situation(
            t=t, period=float(np.median(self.gaps)) if self.gaps else 0.0, seen=bool(us.get("seen")), x=us.get("x"),
            y=us.get("y"), place=place, node=node, floor=node if place == "stand" else (us.get("from_node") or 0),
            facing=us.get("facing") or 0, act=us.get("act") or "unknown",
            hp=None if hp is None else hp[0], hp_max=None if hp is None else hp[1],
            mp=None if mp is None else mp[0], mp_max=None if mp is None else mp[1], exp=us.get("exp"), items=items,
            downs={k["key"]: k["t"] for k in keys or () if k["down"]},
            buffs={n: u - t for n, u in (buffs_until or {}).items()}, f=f, rho=rho, price=price, area=self.area,
            events=events or [], free_at=getattr(expect, "free_at", None))
        ms = [m for m in mobs or () if m.confirmed]
        if ms:
            n = len(ms)
            s.mob_id = np.fromiter((m.id for m in ms), np.int64, n)
            s.mob_kind = np.fromiter((m.kind for m in ms), np.int64, n)
            s.mob_x = np.fromiter((m.x for m in ms), np.float64, n)
            s.mob_y = np.fromiter((m.y for m in ms), np.float64, n)
            s.mob_node = np.fromiter((m.node or 0 for m in ms), np.int64, n)
            s.mob_seen = np.fromiter((m.seen for m in ms), bool, n)
            s.mob_live = np.fromiter((m.state != "dying" for m in ms), bool, n)
            s.mob_hp = np.fromiter((np.nan if m.hp is None else m.hp for m in ms), np.float64, n)
            if s.seen and s.x is not None and f.box is not None:
                lo, hi, ylo, yhi = f.box
                half = np.fromiter((self._half(m.kind) for m in ms), np.float64, n)
                ok = s.mob_seen & np.fromiter((m.state in ALIVE for m in ms), bool, n)
                dy = s.mob_y - s.y
                ok &= (dy >= ylo) & (dy <= yhi)
                dx = s.mob_x - s.x
                for side in (-1, 1):
                    d = dx * side
                    i = np.flatnonzero(ok & (d >= lo - half) & (d <= hi + half))
                    s.box[side] = i[np.argsort(np.abs(dx[i]), kind="stable")]
        return s
