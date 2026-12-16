"""The Situation (PLAN-utility.md B2): the derived facts, once a tick - what both tiers read. Built from the
tracker's state (us, the mob records), our own keys as the Motor sent them, the facts registry and rho. Nothing in
it is remembered from the tick before but the tick period.

EVERY FACT OF OURS IS THE REGISTRY'S (`OurFacts`; PLAN-motor.md E7), read again on every tick, never a constant:
the walk and climb speeds, the jump (take-off speed, air time, apex, a walking jump's hop), the swing, the reach of
a throw and the star's band, the punch zone (its length in front and its reach behind us), the path's two lags as
this run measures them, the attack skill and a cast's MP, the buffs running. A buff that begins or ends, a re-read
profile, a lag measured: the next Situation has it.

THE STAR'S BAND (the registry's `us.throw_band`; PLAN-utility 2b-0, measured on our casts with meowdb's numbers):
which mobs a throw to a side can reach. It begins 65 px in front of our x and ends at the reach R; its centre line is
28 px above our feet; its half height is 12.25 px at its start + 1 px per 4 px forward (at 65 px: 40 px up to 16 px
up; at 300 px: 99 px up to 43 px down). A mob is inside when its BODY BOX (the registry's `mob.<kind>.body_box`)
overlaps it: some part of its span sideways between the start and R, and its top-to-feet span meeting the band at
the farthest x it reaches inside (`band_depth`: how deep, px). It is taken FROM OUR X AND OUR FEET WHERE THE GAME
TAKES THE ATTACK KEY, standing or in the air - not at the star's release, not from the floor: a mob on a platform
above is reached by the band's own widening, and a low mob close by is under it from the first frames of a jump.
THE MOMENT (the user's answers, 2026-12-13): on the picture's clock the game takes a key `OurFacts.at_key` after its
key-down - the run's `us.takeoff_lag_s` less one frame period (the frame's age the measured lag holds); the same lag
sits on a chord's jump key and on its attack key, so a jump-shot's rise at the attack key is the jump's curve at the
chord's offset itself. `us.cast_lag_s` (the press to the MP step: the server's answer) is no part of it.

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
             hit, nearest first: the mob's body box overlaps THE STAR'S BAND on that side (above), and its CENTRE is
             not behind our x (THE NEAR END, PLAN-utility 2b-1, kept beside the band: a mob whose centre is behind
             us is not hit by a throw to that side, however far its body reaches past us - it is the other side's
             target, a turn; one at our x exactly is both sides'). `box`: from our x and feet NOW. Empty while we
             are not seen.
    box_floor, box_jump   THE BOX A SHOT WILL HAVE (step 2), from where we will stand: `box_floor` at the height of
             the floor under us (`floor_y`: standing, our feet; in the air, the surface of the floor we left at our
             x) - a ground shot's; `box_jump` at our feet's height WHERE THE GAME TAKES THE ATTACK KEY of a
             jump-shot: the floor less the jump's own rise by then (`rise` = `OurFacts.rise`: the jump's curve -
             the registry's take-off speed and gravity - at the chord's offset). So a mob on the platform above,
             far out, is inside a jump-shot's box and outside a ground shot's, and a low mob close by is inside a
             ground shot's only.
             Both are taken from `x_cast`, where the next cast's key will find us (the body's free moment + the
             player's gap + the chord's offset + `OurFacts.at_key`), for a shot that walks no further - the jump-shot
             in place, the ground shot, the hold - and so LETS A WALK KEY THAT IS DOWN GO at once: sent within a tick
             period (this tick's work + the Motor's dither; the bot's run: 0.009-0.061 s), every key acting `at_key`
             after it is sent, on the picture's clock. From our x: our sideways speed for as long as we still fly (a
             landing stops us); a walk key that is down walks us only while the body is FREE and the key is down -
             from the later of its key-down, the swing's end (a swing pins us; a jump-shot's runs past its landing, so
             a key-up inside it leaves us standing) and the landing - to that key-up: from rest pushed by the game's
             walk force (`game.walk_force`) up to the walk speed, from a landing with no swing at the air's speed;
             then we slide on the game's walk drag (`game.drag`: v x v / (2 x drag), 14 px from 150 px/s; the user's
             capture: a median 16, 13-20), not past the attack key's moment. Not the tracker's speed on the ground:
             just after a landing it still holds the hop's (PLAN-utility 2b-1b, "the forecast at the landing": 12
             casts 17-67 px off).
    box_move, x_move, x_off   A MOVING JUMP-SHOT'S OWN FORECAST, to each side {-1, +1} (PLAN-utility 2b-1b): the
             gesture walks before its hop and the hop carries us on, at the walk speed throughout (`us.hop_px` is the
             walk speed x the air time). `x_off[side]` = where the hop will TAKE OFF - what the floor's end is judged
             from (Combat's `_room`); `x_move[side]` = where the game takes its attack key; `box_move[side]` = the
             band from there at the jump's rise (a mob we will have passed by then is no target: the near end).
             The walk: from our x where we land (in the air: our sideways speed until the landing) we walk to that
             side from the moment its walk key is down AND the body is free (a swing on the ground pins us) until
             the take-off = the jump key + `us.takeoff_lag_s`. The jump key: handed over before the body is free
             (the anchor "free") it follows the free moment by the hands' gap - the run's with the walk key down,
             the standing one's without; with the body free it follows the decision by the hands' reaction (less
             half a frame period: the Motor's own) and - the walk key not down - by the gesture's own lead, the walk
             key's down before the jump key. The walk key: down already (as our keys were sent), or the gesture's
             own press, its lead before the jump key. Then the hop up to the attack key: the chord's offset, on the
             picture's clock (`at_key` less the take-off lag). Every time is the hands' median (`Look.hand_of`:
             Combat.gaps) or the registry's; their spread is the style's margin (`edge_px`).
    turn, x_turn, box_turn   A SHOT THAT MUST TURN FIRST - the jump-shot in place and the ground shot to the side we do
             not face (`turn` = that side, 0: we face none) - walks too: its own TURN TAP is a walk key, down from
             its lead before the gesture's anchor (a jump-shot's jump key, a ground shot's attack key) until the hand
             lets it go. `x_turn["jump"]`, `x_turn["ground"]` = where the game takes that shot's attack key;
             `box_turn[...][turn]` = the band from there (a jump-shot's at the jump's rise): the turning shot's
             band, its near end and its punch zone read that place, the shots that need no turn keep `x_cast`.
             The walk, from where we land: on the ground from the tap's down (not before the body is free: handed
             over with the anchor "free" the anchor follows the free moment by the hands' gap) to its up, at the
             latest the take-off (the jump key + `us.takeoff_lag_s`) or - a ground shot - its attack key (the swing
             pins us); a tap still down at the take-off makes the jump travel (PLAN-motor M3): the hop carries us
             on to the attack key (the chord's offset, as a moving shot's). Seconds walked = the MEDIAN over the
             hands' own turning instances of that gesture (`Look.hand_of`: `turn` - each one's walk key's lead and
             up), the lag and the speed the registry's (`turn_walk`); hands with none: no walk.
    drift    the side a jump made now could travel to although it is "in place": a walk key that is DOWN as our keys
             were sent, or that the Motor has PLANNED and not yet let go (`expect.walking`: a turn tap handed over
             a tick ago) - -1 / +1, 0: none. The jump keeps the walk's direction at its take-off (PLAN-motor M3; 2b-1's
             live run, 29.86 s: a tap let go 0.04 s before the jump key, 80 px travelled).
    box_back THE BOX OF A BACKWARD JUMP-SHOT to each side (PLAN-utility step 2a: the hop goes away from the side
             shot), {-1, +1}: from `x_back[side]` = `x_cast` less the hop's progress by its attack key - walk speed
             x its own chord's offset, less what `x_cast` holds of a move that way already (walking away) - at the
             jump's rise at that key (`rise_back`: the curve at its own offset); the mob must ALSO be in front of
             our feet where we stand at the decision - the box's near end at `x_cast`, its centre not behind us
             there: a mob behind us that the hop carries us onto, "in front" by its cast, is no target (the user,
             2026-12-12). Empty with no backward shot (`Look.back_of`).
    depth(i, x0, y0, side)   how deep mob i's body is inside the band of that side from (x0, y0), px (a shot's chance
             falls over the style's margin as this gets shallow: value.chance)
    level    THE MOBS AT THE FLOOR'S HEIGHT, either side, nearest first from `x_cast` - indices of the seen live mobs
             whose feet are 75 px above to 110 px below the floor under us (`OurFacts.level`: the up-and-down span of
             the tracker's rectangle, `us.throw_box`) and whose body is within the reach. What a cast FROM THE GROUND
             can punch and what can touch us where a shot ends: the punch zone and the touch cost read it, not the
             band - the band begins 65 px ahead and changes nothing in either (PLAN-utility 2b-0, line 4)
    floor, floor_lo, floor_hi    the floor under us (standing: our node; in the air: the first surface under us,
             where we land - with no graph the node we left) and its ends (the graph's; None with no graph)
    THE BODY, AS OUR KEYS GIVE IT (`KeyBelief`: the game's rules of rules/brain.md on the keys really sent - in open
    loop the user's): held = the keys down; walk = the walk key down (-1 / +1 / 0); moving = a walk key was down
    in the last second (the habit's context: B5); casts = the casts that began since the last tick [(when, by the
    held key, in a jump)] - an attack key-down with no swing running, and the held key again at each swing's end;
    rise = how far our feet are above the floor where the game takes a jump-shot's attack key;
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

from ...motor.gestures import MIN_GAP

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
         "gravity": "game.gravity", "drag": "game.drag", "walk_force": "game.walk_force",
         "takeoff_lag_s": "us.takeoff_lag_s", "cast_lag_s": "us.cast_lag_s", "speed": "us.speed", "jump": "us.jump",
         "attack_speed": "us.attack_speed"}
OUT = -INF                                  # `band_depth` of a body that is not inside the band sideways


def band_depth(band, lo: float, hi: float, top: float, feet: float) -> float:
    """How deep a mob's body is inside THE STAR'S BAND up and down, px - under 0: outside it (`OUT`: outside it
    sideways). `band`: the registry's `us.throw_band` (the module's text); `lo`, `hi`: the body's span forward from
    our x (+ = in front); `top`, `feet`: its span from our feet's height (y down: + = lower than our feet). Judged at
    the farthest x the body reaches inside the band - the band is widest there."""
    x0, x1, up, half, widen = band
    if hi < x0 or lo > x1:
        return OUT
    h = half + widen * (min(hi, x1) - x0)
    return min(feet + up + h, h - up - top)


def band_depths(band, lo, hi, top, feet) -> np.ndarray:
    """`band_depth` of many bodies at once (arrays)."""
    x0, x1, up, half, widen = band
    h = half + widen * (np.clip(hi, x0, x1) - x0)
    return np.where((hi >= x0) & (lo <= x1), np.minimum(feet + up + h, h - up - top), OUT)


def walk_on(v0: float, force: float | None, top: float, dt: float) -> tuple:
    """A walk key down for dt s from the speed v0, pushed by `force` up to `top` (None: at `top` at once) -> (px
    walked, the speed at its end)."""
    if dt <= 0:
        return 0.0, v0
    if not force or v0 >= top:
        return top * dt, top
    up = (top - v0) / force
    if dt <= up:
        return v0 * dt + force * dt * dt / 2, v0 + force * dt
    return v0 * up + force * up * up / 2 + top * (dt - up), top


def turn_walk(taps, cap: float, end: float, hop_s: float | None) -> float:
    """How long a turning shot's own turn tap walks us before the game takes its attack key, s: the median over the
    hands' instances `taps` [(the walk key's lead before the anchor, its up after it), ...] (the module's text).
    `cap`: the tap's walk cannot begin earlier than this before the anchor (the body is not free); `end`: the
    anchor -> the moment the ground walk ends at the latest (a jump-shot: the take-off lag; a ground shot: 0);
    `hop_s`: the take-off -> the attack key taken, walked on in the air by a tap still down at the take-off (None:
    no jump)."""
    out = []
    for lead, up in taps:
        down = -lead
        up = max(up, down + MIN_GAP)            # (as the gesture plays it: motor/gestures.events)
        w = max(0.0, min(up, end) - max(down, -cap))
        if hop_s is not None and down < end <= up:
            w += hop_s
        out.append(w)
    n = len(out)
    if not n:
        return 0.0
    out.sort()
    return out[n // 2] if n % 2 else (out[n // 2 - 1] + out[n // 2]) / 2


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
    drag: float | None = None               # the walk's drag, px/s^2: a walk key let go slides us v^2 / (2 drag)
    walk_force: float | None = None         # ... and its push, px/s^2: a walk key down speeds us up to the walk speed
    takeoff_lag_s: float | None = None
    cast_lag_s: float | None = None
    speed: float | None = None
    jump: float | None = None
    attack_speed: int | None = None
    band: tuple | None = None               # the star's band (the module's text): (its start, its end = the reach,
                                            # its centre line above our feet, its half height there, px a px forward)
    level: tuple | None = None              # "at the floor's height": a mob's feet this far above .. below it, px -
                                            # the up-and-down span of the tracker's rectangle (`us.throw_box`)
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
        band, box = get("us.throw_band"), get("us.throw_box")
        return cls(**{name: get(fact) for name, fact in FACTS.items()}, band=None if band is None else tuple(band),
                   level=None if box is None else (float(box[2]), float(box[3])),
                   attack=attack, cast_mp=get(f"skill.{attack}.mp") if attack else None,
                   buffs=tuple(get("us.buffs") or ()), attack_key=key, jump_key=get("key.role.jump"),
                   holds=bool(get(f"profile.skill.{attack}.hold")) if attack else False)

    def rise(self, after_takeoff: float) -> float:
        """How far our feet are above the floor this long after a take-off, px (the jump's own curve)."""
        if not self.jump_speed or not self.gravity or after_takeoff <= 0 or after_takeoff >= (self.air_s or 0.0):
            return 0.0
        return max(0.0, self.jump_speed * after_takeoff - self.gravity * after_takeoff * after_takeoff / 2)

    def at_key(self, period: float) -> float:
        """THE MOMENT THE GAME TAKES A KEY, on the picture's clock, s after its key-down: the run's
        `us.takeoff_lag_s` less one frame period of the picture it is measured on - the frame's age the measured lag
        holds (the user's answer 1 (b), 2026-12-13; PLAN-utility "2b-0, the build"). Never under 0."""
        return max(0.0, (self.takeoff_lag_s or 0.0) - period)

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
    mob_body: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))      # a row a mob: its body's left edge,
                                                                                # top and right edge around its feet
    level: np.ndarray = field(default_factory=lambda: EMPTY_I)
    box_floor: dict = field(default_factory=lambda: {-1: EMPTY_I, 1: EMPTY_I})
    box_jump: dict = field(default_factory=lambda: {-1: EMPTY_I, 1: EMPTY_I})
    box_back: dict = field(default_factory=lambda: {-1: EMPTY_I, 1: EMPTY_I})
    x_back: dict = field(default_factory=dict)
    rise_back: float = 0.0
    box_move: dict = field(default_factory=lambda: {-1: EMPTY_I, 1: EMPTY_I})
    x_move: dict = field(default_factory=dict)
    x_off: dict = field(default_factory=dict)
    drift: int = 0
    turn: int = 0
    x_turn: dict = field(default_factory=dict)
    box_turn: dict = field(default_factory=lambda: {"jump": {-1: EMPTY_I, 1: EMPTY_I},
                                                    "ground": {-1: EMPTY_I, 1: EMPTY_I}})

    @property
    def hp_share(self) -> float | None:
        return self.hp / self.hp_max if self.hp is not None and self.hp_max else None

    @property
    def mp_share(self) -> float | None:
        return self.mp / self.mp_max if self.mp is not None and self.mp_max else None

    def depth(self, i: int, x0: float, y0: float, side: int) -> float:
        """How deep mob i's body is inside the star's band of that side, taken from (x0, y0) - our x and our feet
        where the game takes the attack key -, px (`band_depth`)."""
        left, top, right = self.mob_body[i]
        dx, dy = (float(self.mob_x[i]) - x0) * side, float(self.mob_y[i]) - y0
        lo, hi = (dx + left, dx + right) if side > 0 else (dx - right, dx - left)
        return band_depth(self.f.band, lo, hi, dy + top, dy)


class KeyBelief:
    """What our sent keys say of the body, by the game's rules (rules/brain.md; PLAN-motor E4): an attack key-down
    with no swing running begins a cast, and a held attack key casts again at each swing's end (the profile's
    `hold`); a jump key-down with the body free takes off `us.takeoff_lag_s` later for `us.air_s`; a walk key
    down is "moving". A belief: a key the game dropped (a knock-back) is not known here."""

    def __init__(self):
        self.held: set = set()
        self.swing_until = self.air_until = self.walk_t = -INF
        self.walk_from = -INF                   # the walk key that is down: its key-down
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
                    if first:
                        self.walk_from = te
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
        self.hand_of = None                     # f -> the hands' medians, s (Combat.gaps: `stand`, `move` = the free
                                                # moment -> a jump-shot's jump key, `lead` = a moving one's own walk
                                                # key -> its jump key, `react` = a decision -> the first key,
                                                # `ground` = a swing's end -> a ground shot's key, `turn` = the
                                                # turn taps of a turning jump-shot / ground shot: {"jump": ((lead,
                                                # up), ...), "ground": ...}); None: the gap `ahead_s` holds for
                                                # the gaps, no lead, no turn tap
        self._turns = {}                        # `turn_walk`, kept by what it was asked with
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
        return self._body(kind)[0]

    def _body(self, kind: int) -> tuple:
        """(the body's wider half, its left edge, its top, its right edge) of a mob kind, px around its feet (the
        registry's `mob.<kind>.body_box`; a kind with none: a point)."""
        v = self.half.get(kind)
        if v is None:
            b = self.registry.get(f"mob.{kind}.body_box")
            v = self.half[kind] = (0.0, 0.0, 0.0, 0.0) if not b else (
                float(max(-b[0], b[2], 0)), float(b[0]), float(b[1]), float(b[2]))
        return v

    def _turn_s(self, h, kind: str, cap: float, end: float, hop_s: float | None) -> float:
        """`turn_walk` of the hands' turning instances of that gesture, remembered by its arguments."""
        taps = (h.get("turn") or {}).get(kind) if h else None
        if not taps:
            return 0.0
        key = (id(taps), kind, round(cap, 3), round(end, 4), None if hop_s is None else round(hop_s, 3))
        w = self._turns.get(key)
        if w is None:
            if len(self._turns) > 256:
                self._turns.clear()
            w = self._turns[key] = turn_walk(taps, cap, end, hop_s)
        return w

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
            # where the next cast's key will find us: we keep our sideways speed while we fly; a walk key that is
            # down walks us only while the body is free, until the game takes its key-up, then we slide (the text)
            ahead = max(0.0, s.free_at - t) + self.ahead_s + f.at_key(s.period)
            top = 1.2 * (f.walk_speed or 0.0)
            vx = min(max(s.vx, -top), top)
            go = min(ahead, max(0.0, s.air_until - t)) if place == "air" else 0.0
            s.x_cast = s.x + vx * go
            if s.walk and f.walk_speed:
                k = f.at_key(s.period)          # a key acts this long after it is sent, on the picture's clock
                land, freed = s.air_until, s.swing_until + k
                begin = max(self.body.walk_from + k, freed, land)       # the walk: from the body free, the key down
                end = min(t + ahead, t + s.period + k)                  # ... to its key-up, sent within a tick
                if end > begin:
                    v, push = f.walk_speed, f.walk_force
                    v0 = max(0.0, s.walk * vx) if begin == land > freed else 0.0    # a landing keeps the air's speed
                    _, now = walk_on(v0, push, v, t - begin)
                    far, v_up = walk_on(now, push, v, end - max(t, begin))
                    slide = min(t + ahead - end, v_up / f.drag) if f.drag else 0.0
                    s.x_cast += s.walk * (far + v_up * slide - (f.drag or 0.0) * slide * slide / 2)
            s.drift = s.walk or int(getattr(expect, "walking", 0) or 0)
            # a moving jump-shot's own forecast, to each side (the module's text): where its hop takes off, where
            # the game takes its attack key
            h = self.hand_of(f) if self.hand_of is not None and f.swing_s else None
            gap = max(0.0, self.ahead_s - self.off_s)
            lead = h["lead"] if h else 0.0
            react = max(0.0, h["react"] - s.period / 2) if h else gap
            lag, v = f.takeoff_lag_s or 0.0, f.walk_speed or 0.0
            free_in = max(0.0, s.free_at - t)
            x_land = s.x + min(max(s.vx, -top), top) * (max(0.0, s.air_until - t) if place == "air" else 0.0)
            for side in (-1, 1):
                down = s.walk == side
                if free_in > 0:                 # handed over with the anchor "free"
                    jump_in = free_in + ((h["move"] if down else h["stand"]) if h else gap)
                else:
                    jump_in = react + (0.0 if down else lead)
                walk_from = max(free_in, 0.0 if down else jump_in - lead)
                s.x_off[side] = x_land + side * v * max(0.0, jump_in + lag - walk_from)
                s.x_move[side] = s.x_off[side] + side * v * (self.off_s + f.at_key(s.period) - lag)
            # a shot that must turn first: its own turn tap's walk (the module's text)
            s.turn = -s.facing
            if s.turn:
                held = free_in > 0              # handed over with the anchor "free": the free moment + the gap
                gap_j, gap_g = ((h["stand"], h.get("ground", gap)) if h else (gap, gap)) if held else (INF, INF)
                hop_s = max(0.0, self.off_s + f.at_key(s.period) - lag)
                s.x_turn["jump"] = x_land + s.turn * v * self._turn_s(h, "jump", gap_j, lag, hop_s)
                s.x_turn["ground"] = x_land + s.turn * v * self._turn_s(h, "ground", gap_g, 0.0, None)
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
            body = np.array([self._body(m.kind) for m in ms], np.float64)
            s.mob_half, s.mob_body = body[:, 0], body[:, 1:]
            if s.seen and s.x is not None and f.band is not None:
                left, top, right = body[:, 1], body[:, 2], body[:, 3]
                alive = s.mob_seen & np.fromiter((m.state in ALIVE for m in ms), bool, n)
                if f.level is not None:         # the mobs at the floor's height (the punch zone's, the touch's)
                    dy, adx = s.mob_y - s.floor_y, np.abs(s.mob_x - s.x_cast)
                    i = np.flatnonzero(alive & (dy >= f.level[0]) & (dy <= f.level[1]) & (adx <= f.reach + body[:, 0]))
                    s.level = i[np.argsort(adx[i], kind="stable")]
                rise = s.rise = f.rise(self.off_s)      # the jump's curve at the chord's offset (the lags cancel)
                todo = [(s.box, s.x, s.y, (-1, 1)), (s.box_floor, s.x_cast, s.floor_y, (-1, 1)),
                        (s.box_jump, s.x_cast, s.floor_y - rise, (-1, 1))]
                todo += [(s.box_move, s.x_move[side], s.floor_y - rise, (side,)) for side in (-1, 1)]
                if s.turn:
                    todo += [(s.box_turn["jump"], s.x_turn["jump"], s.floor_y - rise, (s.turn,)),
                             (s.box_turn["ground"], s.x_turn["ground"], s.floor_y, (s.turn,))]
                back = None if self.back_of is None else self.back_of(f)
                if back is not None:            # the backward shot's: where its hop has carried us by its attack key
                    s.rise_back = f.rise(back)
                    step = (f.walk_speed or 0.0) * back
                    for side in (-1, 1):
                        have = max(0.0, (s.x - s.x_cast) * side)        # x_cast's own move away from that side
                        s.x_back[side] = s.x_cast - side * max(0.0, step - have)
                        todo.append((s.box_back, s.x_back[side], s.floor_y - s.rise_back, (side,)))
                for box, x0, y0, sides in todo:
                    if (box is s.box_floor or box is s.box_jump) and y0 == s.y and x0 == s.x:
                        box.update(s.box)
                        continue
                    dx = s.mob_x - x0
                    adx = np.abs(dx)
                    dy = s.mob_y - y0
                    for side in sides:
                        d = dx * side
                        lo, hi = (d + left, d + right) if side > 0 else (d - right, d - left)
                        ok = alive & (band_depths(f.band, lo, hi, dy + top, dy) >= 0)      # THE STAR'S BAND
                        near = d >= 0           # THE NEAR END: its centre not behind us (the module's text)
                        if box is s.box_back:   # ... and where we stand now: a mob behind us that the hop carries us
                            near &= (s.mob_x - s.x_cast) * side >= 0            # onto is none (2a's rule)
                        i = np.flatnonzero(ok & near)
                        box[side] = i[np.argsort(adx[i], kind="stable")]
        return s
