"""The Situation (PLAN-utility.md B2): the derived facts, once a tick - what both tiers read. Built from the
tracker's state (us, the mob records), our own keys as the Motor sent them, the facts registry and rho. Nothing in
it is remembered from the tick before but the tick period.

EVERY FACT OF OURS IS THE REGISTRY'S (`OurFacts`; PLAN-motor.md E7), read again on every tick, never a constant:
the walk and climb speeds, the jump (take-off speed, air time, apex, a walking jump's hop), the swing, the reach of
a throw and its box, the punch zone (its length in front and its reach behind us), the path's two lags as this run measures them, the attack skill and a cast's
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
             hit, nearest first: the mob's CENTRE is not behind our x (THE NEAR END, PLAN-utility 2b-1: a mob whose
             centre is behind us where the star is let go is not hit by a throw to that side, however far its body
             reaches past us - it is the other side's target, a turn; one at our x exactly is both sides'), its body
             reaches inside R in front (the far end; R = the reach; the body's wider half, as track/events.py judges
             a throw - the tracker's own judgement keeps the body at both ends) and its feet are 75 px above to
             110 px below ours (the registry's `us.throw_box`). `box`: at our feet's height NOW. Empty while we are
             not seen.
    box_floor, box_jump   THE BOX A SHOT WILL HAVE (step 2), from where we will stand: `box_floor` at the height of
             the floor under us (`floor_y`: standing, our feet; in the air, the surface of the floor we left at our
             x) - a ground shot's; `box_jump` at our feet's height AT THE CAST'S MOMENT of a jump-shot: the floor
             less the jump's own rise by then (`OurFacts.rise`: the jump's curve - the registry's take-off speed and
             gravity - at the chord's offset + `us.cast_lag_s` - `us.takeoff_lag_s` after the take-off). So a mob
             on the platform above is inside a jump-shot's box and outside a ground shot's (measurement 7).
             Both are taken from `x_cast`, where the next cast will find us: our x + our sideways speed for as long
             as we still fly, or - the walk key down that way - until the cast (the body's free moment + the player's
             gap + the chord's offset + `us.cast_lag_s`).
    box_back THE BOX OF A BACKWARD JUMP-SHOT to each side (PLAN-utility step 2a: the hop goes away from the side
             shot), {-1, +1}: from `x_back[side]` = `x_cast` less the hop's progress by its cast - walk speed x (its
             own chord's offset + `us.cast_lag_s`), less what `x_cast` holds of a move that way already (walking
             away) - at the jump's rise at that moment (`rise_back`); the mob must ALSO be in front of our feet
             where we stand at the decision - the box's near end at `x_cast`, its centre not behind us there: a mob
             behind us that the hop carries us onto, "in front" by its release, is no target (the user, 2026-12-12).
             Empty with no backward shot (`Look.back_of`).
    floor, floor_lo, floor_hi    the floor under us (standing: our node; in the air: the first surface under us,
             where we land - with no graph the node we left) and its ends (the graph's; None with no graph)
    THE BODY, AS OUR KEYS GIVE IT (`KeyBelief`: the game's rules of rules/brain.md on the keys really sent - in open
    loop the user's): held = the keys down; walk = the walk key down (-1 / +1 / 0); moving = a walk key was down
    in the last second (the habit's context: B5); casts = the casts that began since the last tick [(when, by the
    held key, in a jump)] - an attack key-down with no swing running, and the held key again at each swing's end;
    rise = how far a jump-shot's cast is above the floor;
    swing_until / air_until / free_at = until when a swing runs, we are in the air, and the later of the two.
    With the Motor's expectations handed in (`expect`: live, on the run's clock) those three are the Motor's - it
    knows the keys PLANNED, not only the ones sent.
    rho      our EXP a second (value.py); price: what a second is worth to an urge
    area     the graph nodes we may hunt on (None: all); events: the tracker's events of this tick
    period   the tick period, s: the median of the last ticks' gaps (one frame period is added wherever a moment is
             read off the picture); free_at: the Motor's expectation (PLAN-motor M2), None until it exists
Step 3 adds the nodes of the area (mobs known, spawn points due, seconds from here), step 4 the drops.
"""
import math
from collections import deque
from dataclasses import dataclass, field

import numpy as np

EMPTY_I = np.zeros(0, np.int64)
EMPTY_F = np.zeros(0, np.float64)
EMPTY_B = np.zeros(0, bool)
ALIVE = ("live", "hit")
INF = float("inf")
WALK = {"left": -1, "right": 1}             # the walk keys (their own names: motor/gestures.WALK) -> the side
MOVING_S = 1.0                              # "we were moving": a walk key down in the last second (B5)
PERIODS = 30                    # the tick period: the median of this many gaps
FACTS = {"walk_speed": "us.walk_speed", "climb_speed": "us.climb_speed", "jump_speed": "us.jump_speed",
         "air_s": "us.air_s", "apex_px": "us.apex_px", "hop_px": "us.hop_px", "swing_s": "us.swing_s",
         "reach": "us.throw_px", "punch_px": "game.punch_px", "punch_back_px": "game.punch_back_px",
         "gravity": "game.gravity",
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
    punch_px: float | None = None           # the punch zone: a mob's centre this far in front of our x ...
    punch_back_px: float | None = None      # ... to this far behind it (a cast from the ground punches)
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
    attack_key: str | None = None           # the profile's keys of the two roles the body's belief follows
    jump_key: str | None = None
    holds: bool = False                     # the attack skill casts again while its key is held (the profile's `hold`)

    @classmethod
    def of(cls, reg) -> "OurFacts":
        get = reg.get
        key = get("key.role.attack")
        bound = get(f"key.{key}") if key else None
        attack = bound.split(":", 1)[1] if bound and bound.startswith("skill:") else None
        box = get("us.throw_box")
        return cls(**{name: get(fact) for name, fact in FACTS.items()}, box=None if box is None else tuple(box),
                   attack=attack, cast_mp=get(f"skill.{attack}.mp") if attack else None,
                   buffs=tuple(get("us.buffs") or ()), attack_key=key, jump_key=get("key.role.jump"),
                   holds=bool(get(f"profile.skill.{attack}.hold")) if attack else False)

    def rise(self, after_takeoff: float) -> float:
        """How far our feet are above the floor this long after a take-off, px (the jump's own curve)."""
        if not self.jump_speed or not self.gravity or after_takeoff <= 0 or after_takeoff >= (self.air_s or 0.0):
            return 0.0
        return max(0.0, self.jump_speed * after_takeoff - self.gravity * after_takeoff * after_takeoff / 2)

    def cycle(self, off: float, gap: float) -> float:
        """THE CYCLE of a run of jump-shots (PLAN-motor E7, the rule of the rhythm): from one cast to the next =
        the body's free moment - the later of the swing's end and the landing - + the player's gap."""
        return max((self.swing_s or 0.0) + off, (self.takeoff_lag_s or 0.0) + (self.air_s or 0.0)) + gap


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
    swing_until: float = -INF
    air_until: float = -INF
    vx: float = 0.0
    floor_y: float | None = None
    x_cast: float | None = None
    rise: float = 0.0
    floor_lo: float | None = None
    floor_hi: float | None = None
    held: frozenset = frozenset()
    walk: int = 0
    moving: bool = False
    casts: tuple = ()
    mob_half: np.ndarray = field(default_factory=lambda: EMPTY_F)
    box_floor: dict = field(default_factory=lambda: {-1: EMPTY_I, 1: EMPTY_I})
    box_jump: dict = field(default_factory=lambda: {-1: EMPTY_I, 1: EMPTY_I})
    box_back: dict = field(default_factory=lambda: {-1: EMPTY_I, 1: EMPTY_I})
    x_back: dict = field(default_factory=dict)
    rise_back: float = 0.0

    @property
    def hp_share(self) -> float | None:
        return self.hp / self.hp_max if self.hp is not None and self.hp_max else None

    @property
    def mp_share(self) -> float | None:
        return self.mp / self.mp_max if self.mp is not None and self.mp_max else None


class KeyBelief:
    """What our sent keys say of the body, by the game's rules (rules/brain.md; PLAN-motor E4): an attack key-down
    with no swing running begins a cast, and a held attack key casts again at each swing's end (the profile's
    `hold`); a jump key-down with the body free takes off `us.takeoff_lag_s` later for `us.air_s`; a walk key
    down is "moving". A belief: a key the game dropped (a knock-back) is not known here."""

    def __init__(self):
        self.held: set = set()
        self.swing_until = self.air_until = self.walk_t = -INF
        self.walk = 0

    def _held_casts(self, t: float, f, new: list) -> None:
        sw = f.swing_s
        while f.holds and sw and f.attack_key in self.held and -INF < self.swing_until <= t:
            new.append((self.swing_until, True, self.swing_until < self.air_until))
            self.swing_until += sw

    def update(self, t: float, keys, f) -> list:
        """`keys`: our key events since the last tick -> the casts that began [(when, by the held key, in a jump)]."""
        new = []
        for e in sorted(keys or (), key=lambda e: e["t"]):
            k, te = e["key"], e["t"]
            self._held_casts(te, f, new)
            if e["down"]:
                first = k not in self.held
                self.held.add(k)
                if k == f.attack_key and first and f.swing_s and te >= self.swing_until - 1e-6:
                    new.append((te, False, te < self.air_until))
                    self.swing_until = te + f.swing_s
                elif k == f.jump_key and first and f.air_s and te >= max(self.swing_until, self.air_until) - 1e-6:
                    self.air_until = te + (f.takeoff_lag_s or 0.0) + f.air_s
                elif k in WALK:
                    self.walk, self.walk_t = WALK[k], te
            else:
                if k in WALK and k in self.held:
                    self.walk_t = te
                self.held.discard(k)
        self._held_casts(t, f, new)
        down = [WALK[k] for k in self.held if k in WALK]
        if down:
            self.walk_t = t
            self.walk = down[0] if len(down) == 1 else self.walk
        else:
            self.walk = 0
        return new


class Look:
    """Builds the tick's Situation. Kept between ticks: the registry, the profile's items by use, each mob kind's
    half body width (the registry's `mob.<kind>.body_box`), the area, the last tick gaps, the body's belief from
    our keys (`KeyBelief`), the map's graph (the floor under us) and the chord's offset (`off_s`: the player's
    jump key -> attack key, the style's)."""

    def __init__(self, registry, profile, area=None, graph=None, off_s: float = 0.0):
        self.registry = registry
        self.area = frozenset(area) if area else None
        self.graph, self.off_s = graph, off_s
        self.ahead_s = 0.0                      # the body's free moment -> the next cast's key (the gap + the offset)
        self.off_of = None                      # f -> (off_s, ahead_s) at our swing's tier (the brain sets it)
        self.back_of = None                     # f -> a backward jump-shot's chord offset, None: none (the brain's)
        self.body = KeyBelief()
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

    def _period(self) -> float:
        """The tick period: the median of the last gaps (plain Python: this runs on every tick)."""
        n = len(self.gaps)
        if not n:
            return 0.0
        v = sorted(self.gaps)
        return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2

    def _floor(self, place, node: int, from_node: int) -> int:
        """The floor under us: standing, our node; in the air the first surface under us when the graph knows it as
        a floor (where we will land), else the node we left."""
        if place == "stand":
            return node
        g = self.graph
        if place == "air" and g is not None and g.index.get(int(node), len(g.left)) < len(g.left):
            return node
        return from_node

    def of(self, t: float, us: dict, mobs, keys, events, rho: float, price: float, buffs_until: dict | None = None,
           expect=None) -> Situation:
        """`us`: track/us.Us.state(); `mobs`: the tracker's records (track/state.Mob); `keys`: our key events sent
        since the last tick; `events`: this tick's; `buffs_until`: track/facts.Buffs.until; `expect`: the Motor's."""
        if self.last_t is not None and t > self.last_t:
            self.gaps.append(t - self.last_t)
        self.last_t = t
        f = OurFacts.of(self.registry)
        if self.off_of is not None:
            self.off_s, self.ahead_s = self.off_of(f)
        casts = self.body.update(t, keys, f)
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
            t=t, period=self._period(), seen=bool(us.get("seen")), x=us.get("x"),
            y=us.get("y"), place=place, node=node, floor=self._floor(place, node, us.get("from_node") or 0),
            facing=us.get("facing") or 0, act=us.get("act") or "unknown",
            hp=None if hp is None else hp[0], hp_max=None if hp is None else hp[1],
            mp=None if mp is None else mp[0], mp_max=None if mp is None else mp[1], exp=us.get("exp"), items=items,
            downs={k["key"]: k["t"] for k in keys or () if k["down"]},
            buffs={n: u - t for n, u in (buffs_until or {}).items()}, f=f, rho=rho, price=price, area=self.area,
            events=events or [], vx=us.get("vx") or 0.0, held=frozenset(self.body.held), walk=self.body.walk,
            moving=t - self.body.walk_t <= MOVING_S, casts=tuple(casts))
        b = self.body if getattr(expect, "swing_until", None) is None else expect
        s.swing_until, s.air_until = b.swing_until, b.air_until
        s.free_at = max(s.swing_until, s.air_until)
        s.facing = getattr(expect, "facing", 0) or s.facing        # the keys planned say more than the keys sent
        if s.seen and s.x is not None:
            # where the next cast will find us: we keep our sideways speed while we fly, and while the walk key is down
            ahead = max(0.0, s.free_at - t) + self.ahead_s + (f.cast_lag_s or 0.0)
            go = ahead if s.walk and s.walk * s.vx > 0 else min(ahead, max(0.0, s.air_until - t) if place == "air" else 0.0)
            top = 1.2 * (f.walk_speed or 0.0)
            s.x_cast = s.x + min(max(s.vx, -top), top) * go
            s.floor_y = s.y
            g = self.graph
            k = None if g is None else g.index.get(int(s.floor))
            if k is not None and k < len(g.left):
                s.floor_lo, s.floor_hi = float(g.left[k]), float(g.right[k])
                if place != "stand":
                    fy = float(g.surface_y([int(s.floor)], [s.x])[0])
                    s.floor_y = s.y if math.isnan(fy) else fy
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
            half = s.mob_half = np.fromiter((self._half(m.kind) for m in ms), np.float64, n)
            if s.seen and s.x is not None and f.box is not None:
                lo, hi, ylo, yhi = f.box
                alive = s.mob_seen & np.fromiter((m.state in ALIVE for m in ms), bool, n)
                lag = (f.cast_lag_s or 0.0)
                rise = s.rise = f.rise(self.off_s + lag - (f.takeoff_lag_s or 0.0))
                todo = [(s.box, s.x, s.y, (-1, 1)), (s.box_floor, s.x_cast, s.floor_y, (-1, 1)),
                        (s.box_jump, s.x_cast, s.floor_y - rise, (-1, 1))]
                back = None if self.back_of is None else self.back_of(f)
                if back is not None:            # the backward shot's: where its hop has carried us by its cast
                    s.rise_back = f.rise(back + lag - (f.takeoff_lag_s or 0.0))
                    step = (f.walk_speed or 0.0) * (back + lag)
                    for side in (-1, 1):
                        have = max(0.0, (s.x - s.x_cast) * side)        # x_cast's own move away from that side
                        s.x_back[side] = s.x_cast - side * max(0.0, step - have)
                        todo.append((s.box_back, s.x_back[side], s.floor_y - s.rise_back, (side,)))
                for box, x0, y0, sides in todo:
                    if box is not s.box and box is not s.box_back and y0 == s.y and x0 == s.x:
                        box.update(s.box)
                        continue
                    dx = s.mob_x - x0
                    adx = np.abs(dx)
                    dy = s.mob_y - y0
                    ok = alive & (dy >= ylo) & (dy <= yhi)
                    for side in sides:
                        d = dx * side
                        near = d >= lo          # THE NEAR END: its centre not behind us (the module's text)
                        if box is s.box_back:   # ... and where we stand now: a mob behind us that the hop carries us
                            near &= (s.mob_x - s.x_cast) * side >= lo           # onto is none (2a's rule)
                        i = np.flatnonzero(ok & near & (d <= hi + half))
                        box[side] = i[np.argsort(adx[i], kind="stable")]
        return s
