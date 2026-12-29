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
THE LIP (the registry's `us.throw_lip`; PLAN-damage D-5, the user's word 2026-12-20): up a slope the ground itself
hides a mob from the band. A mob whose floor (its node's surface at its x) is more than lip[2] px (4) higher than ours
(our floor's surface at the x the throw is taken from) is not hit when the line from lip[0] px (28) above our feet to
its body's middle (its feet + half its body's top) runs deeper than lip[1] px (-3: less than 3 px above it) under the
ground of the floor under us (`Graph.outline`: its corners; off its ends the line is not judged) - `lip_pen`, the line
sampled every 2 px as it was measured. A mob on our floor's height or lower is never refused by it. The band's every
user takes it in: the boxes (`in_band`), a jump-shot's offsets (Combat's `aims`: a later key lifts the hand over the
edge), the places a step looks for (Combat's `_shot_from`). With no graph that knows the floor's outline: no lip.

    us       seen (our tag found on this frame: else the last values stand), x, y (feet, map px), place (stand /
             air / rope), node, floor (the node under us; in the air: the one we left), facing (a belief), act;
             hp / hp_max / mp / mp_max / exp as the HUD shows them (None: not read yet)
    items    {use: ((key, left), ...)}: the profile's items of that use in its order, each with the count the hotkey
             reader shows on its key (None: not read; 0: the slot holds no item)
    downs    {key: when}: our key-downs the Motor sent since the last tick
    buffs    {skill: seconds left} of the buffs that run; None: nobody told us (no tracker of buffs)
    mp_buff  how much of this tick's MP fall is a buff's cost: an MP fall of exactly the cost of one of our buffs whose
             key went down in the BUFF_S before it, once a cast - it is no step of the attack skill (Haste's 15 passes
             for Lucky Seven's 16)
    mobs     arrays, one entry a mob in the state (a tentative track is not one yet): mob_id, mob_kind, mob_x,
             mob_y, mob_node, mob_seen (found on this frame), mob_live (not dying), mob_hp (its meter's share; NaN)
    speed(i) the speed mob i walks on at, px/s: the tracker's over its last 0.25 s; 0 while it is being hit
    box      {-1: [...], +1: [...]}: THE BOX ON EACH SIDE - indices of the SEEN LIVE mobs a throw to that side can
             hit, nearest first: the mob's body box overlaps THE STAR'S BAND on that side (above), and its CENTRE is
             not behind our x (THE NEAR END, PLAN-utility 2b-1, kept beside the band: a mob whose centre is behind
             us is not hit by a throw to that side, however far its body reaches past us - it is the other side's
             target, a turn; one at our x exactly is both sides'), and THE LIP (above) does not hide it. `box`: from
             our x and feet NOW. Empty while we are not seen.
    box_floor, rise, x_cast   WHERE A SHOT WILL BE CAST FROM (step 2): `box_floor` = the band from `x_cast` at the
             height of the floor under us (`floor_y`: standing, our feet; in the air, the surface of the floor we left at our
             x) - a ground shot's. A jump-shot has no box here: its band is asked for at every offset THE HANDS HOLD
             (Combat's `aims`; PLAN-damage D3), our feet up by the jump's own curve at each (`OurFacts.rise`: the
             registry's take-off speed and gravity); `rise` = that at the hands' median offset.
             `x_cast` = where the next cast's key will find us (the body's free moment + the player's gap + the chord's
             median offset + `OurFacts.at_key`), for a shot that walks no further - the jump-shot in place, the ground
             shot, the hold - and so LETS A WALK KEY THAT IS DOWN GO at once: sent within a tick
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
    x_off    A MOVING JUMP-SHOT'S OWN FORECAST, to each side {-1, +1} (PLAN-utility 2b-1b): the gesture walks before its
             hop: `x_off[side]` = where the hop will TAKE OFF - what the floor's end is judged
             from (Combat's `_room`), and where the hop carries us on from at the walk speed (`us.hop_px` is the walk
             speed x the air time) up to the attack key (Combat's `aims`).
             The walk: from our x where we land (in the air: our sideways speed until the landing) we walk to that
             side from the moment its walk key is down AND the body is free (a swing on the ground pins us) until
             the take-off = the jump key + `us.takeoff_lag_s`. The jump key: handed over before the body is free
             (the anchor "free") it follows the free moment by the hands' gap - the run's with the walk key down,
             the standing one's without; with the body free it follows the decision by the hands' reaction (less
             half a frame period: the Motor's own) and - the walk key not down - by the gesture's own lead, the walk
             key's down before the jump key. The walk key: down already (as our keys were sent), or the gesture's
             own press, its lead before the jump key. Every time is the hands' median (`Look.hand_of`:
             Combat.gaps) or the registry's; their spread is the style's margin (`edge_px`) - but the gap's with the
             walk key down, which can walk 112 px past it: near the floor's end Combat's `_gap` holds the hands' draw
             to the gaps that keep the room (PLAN-utility 2b-2).
    turn, x_turn, box_turn   A GROUND SHOT THAT MUST TURN FIRST, to the side we do not face (`turn` = that side, 0: we
             face none), walks too: its own TURN TAP is a walk key, down from its lead before the attack key until the
             hand lets it go. `x_turn` = where the game takes the attack key; `box_turn[turn]` = the band from there:
             the turning shot's band, its near end and its punch zone read that place. The walk, from where we land:
             from the tap's down (not before the body is free: handed over with the anchor "free" the anchor follows the
             free moment by the hands' gap) to its up, at the latest the attack key (the swing pins us). Seconds walked
             = the MEDIAN over the hands' own turning instances (`Look.hand_of`: `turn` - each one's walk key's lead and
             up), the speed the registry's (`turn_walk`); hands with none: no walk. With `Look.turn_after` (Combat, WHAT WE SEE
             COMING) a shot handed over before the body is free turns after that moment, `x_off`'s too: the whole tap walks. (A turning jump-shot's tap is
             Combat's: which of the hands' taps depends on the mobs - `tap`, PLAN-damage D3.)
    unsure   WE ARE NOT SURE OF OUR SIDE (neuro/facing.py, NOT SURE; the Motor's word, config Motor.turn_unsure): the side of the key that was down alone last, for less than the game's step
             (-1 / +1); 0: we are sure, or the switch is off. `facing` is 0 then: neither side is believed, and a shot to either presses its arrow, so it is judged as one that turns
             (`turned_from`; `turns` = `x_turn` to each side)
    going    (when it began or will begin, the speed it began with), the picture's clock: our walk while a walk key is down (`on`: where it has us later, `reach`: when it has us at x); None: none
    change   in a Situation MADE FOR THE FORETOLD END OF OUR OWN WALK (Combat's `_foresee`: this look, decided when that walk ends - `late` holds the time until
             then, `x` = `x_cast` the place where the new walk key goes down): the player's own moment it is foretold by, (that key after the old one is up, the attack key after that,
             how long the new one is a tap), s (None: any other look)
    drift    the side a jump made now could travel to although it is "in place": a walk key that is DOWN as our keys
             were sent, or that the Motor has PLANNED and not yet let go (`expect.walking`: a turn tap handed over
             a tick ago) - -1 / +1, 0: none. The jump keeps the walk's direction at its take-off (PLAN-motor M3; 2b-1's
             live run, 29.86 s: a tap let go 0.04 s before the jump key, 80 px travelled).
    depth(i, x0, y0, side)   how deep mob i's body is inside the band of that side from (x0, y0), px (a shot's chance
             falls over the style's margin as this gets shallow: value.chance)
    in_band(x0, y0, side)    the mobs a throw to that side from (x0, y0) can hit, nearest first (the band, the near
             end, the lip)
    lip(i, x0, y0)           whether THE LIP hides mob i from a throw taken from (x0, y0) (arrays: Combat's)
    surface(xs)              the height (y) of the floor under us at each of those x - on a slope it changes; where the
             floor has none, or no graph is known: `floor_y` (the step away and the jump over a mob ask it: Combat)
    mob_ok   the seen live mobs (what any box is made of)
    level    THE MOBS AT THE FLOOR'S HEIGHT, either side, nearest first from `x_cast` - indices of the seen live mobs
             whose feet are 75 px above to 110 px below the floor under us (`OurFacts.level`: the up-and-down span of
             the tracker's rectangle, `us.throw_box`) and whose body is within the reach. What a cast FROM THE GROUND
             can punch and what can touch us where a shot ends: the punch zone and the touch cost read it, not the
             band - the band begins 65 px ahead and changes nothing in either (PLAN-utility 2b-0, line 4)
    floor, floor_lo, floor_hi    the floor under us (standing: our node; in the air: the first surface under us,
             where we land - with no graph the node we left) and its ends (the graph's; None with no graph)
    THE BODY, AS OUR KEYS GIVE IT (`KeyBelief`: the game's rules of rules/brain.md on the keys really sent - in open
    loop the user's): held = the keys down (none after a pause); walk = the walk key down (-1 / +1 / 0); moving = a walk key was down
    in the last second (the habit's context: B5); casts = the casts that began since the last tick [(when, by the
    held key, in a jump)] - an attack key-down with no swing running, and the held key again at each swing's end;
    swing_until / air_until / free_at = until when a swing runs, we are in the air, and the later of the two.
    With the Motor's expectations handed in (`expect`: live, on the run's clock) those three are the Motor's - it
    knows the keys PLANNED, not only the ones sent.
    rho      our EXP a second (value.py); price: what a second is worth to an urge
    area     the graph nodes we may hunt on (None: all); events: the tracker's events of this tick
    view     what of the map the picture shows: ((x0, y0, x1, y1), the windows over it, each the same), map px; None: not
             known (no scene camera; the open loop) - then nothing is asked about where to go
    period   the tick period, s: the median of the last ticks' gaps (one frame period is added wherever a moment is
             read off the picture); free_at: the Motor's expectation (PLAN-motor M2), None until it exists
The mobs remembered out of view and the spawn points due are where.py's; step 4 adds the drops.
"""
import bisect
import copy
import math
from collections import deque
from dataclasses import dataclass, field

import numpy as np

from ...motor.gestures import MIN_GAP

EMPTY_I = np.zeros(0, np.int64)
EMPTY_F = np.zeros(0, np.float64)
EMPTY_B = np.zeros(0, bool)
NONE = np.False_                            # THE LIP hides none: as a mask it selects nothing (`Situation.lip`)
ALIVE = ("live", "hit")
INF = float("inf")
WALK = {"left": -1, "right": 1}             # the walk keys (their own names: motor/gestures.WALK) -> the side
BUFF_S = 1.5                    # a buff's MP step comes this soon after its key at the latest (runtime/hits.py's)
MOVING_S = 1.0                              # "we were moving": a walk key down in the last second (B5)
PERIODS = 30                    # the tick period: the median of this many gaps
FACTS = {"walk_speed": "us.walk_speed", "climb_speed": "us.climb_speed", "jump_speed": "us.jump_speed",
         "air_s": "us.air_s", "apex_px": "us.apex_px", "hop_px": "us.hop_px", "swing_s": "us.swing_s",
         "reach": "us.throw_px", "punch_px": "game.punch_px", "punch_back_px": "game.punch_back_px",
         "gravity": "game.gravity", "drag": "game.drag", "walk_force": "game.walk_force",
         "walk_start_s": "game.walk_start_s", "jump_kick": "game.jump_kick", "kick_s": "game.kick_s",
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
    h = half + widen * (np.minimum(np.maximum(hi, x0), x1) - x0)
    return np.where((hi >= x0) & (lo <= x1), np.minimum(feet + up + h, h - up - top), OUT)


def lip_pen(xs, ys, ax, ay, bx, by, crests=None) -> np.ndarray:
    """THE LIP's depth (the module's text): how deep each line (ax, ay) -> (bx, by) runs under the floor whose corners
    are (xs, ys), left to right, px - + = under it somewhere, -inf: no point of it over the floor. Sampled as it was
    measured (tools/brain/damage_slope_grade.pen): n = max(2, int(|bx - ax| / 2)) pieces, their inner points. The line
    and the floor are straight between the floor's corners, so the most is at a point next to a corner where the line
    goes from rising over the ground to falling towards it - one where the ground turns down (`crests`, x: the
    outline's; None: every corner) - or the floor's end, or the first or the last point: only those are computed."""
    ax, ay, bx, by = (a.ravel() for a in np.broadcast_arrays(*(np.asarray(v, np.float64) for v in (ax, ay, bx, by))))
    if not len(ax):
        return EMPTY_F
    dx = bx - ax
    n = np.maximum(2.0, np.floor(np.abs(dx) / 2.0))[:, None]
    cx = xs if crests is None else crests
    cx = cx[(cx > min(ax.min(), bx.min())) & (cx < max(ax.max(), bx.max()))]
    t = np.floor((cx[None, :] - ax[:, None]) * n / np.where(dx == 0.0, 1.0, dx)[:, None])
    k = np.clip(np.concatenate([np.ones_like(n), n - 1.0, t, t + 1.0], axis=1), 1.0, n - 1.0)
    x = ax[:, None] + dx[:, None] * k / n
    y = ay[:, None] + (by - ay)[:, None] * k / n
    v = y - np.interp(x, xs, ys, left=np.nan, right=np.nan)
    return np.where(np.isnan(v), -INF, v).max(axis=1)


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


def turn_walk(taps, cap: float) -> float:
    """How long a turning ground shot's own turn tap walks us before the game takes its attack key, s: the median over
    the hands' instances `taps` [(the walk key's lead before the anchor, its up after it), ...] (the module's text).
    `cap`: the tap's walk cannot begin earlier than this before the anchor (the body is not free)."""
    out = []
    for lead, up in taps:
        down = -lead
        up = max(up, down + MIN_GAP)            # (as the gesture plays it: motor/gestures.events)
        out.append(max(0.0, min(up, 0.0) - max(down, -cap)))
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
    walk_start_s: float | None = None       # ... which begins this long after the key acts, s
    jump_kick: float | None = None          # a walk key held as we jump adds this share of the walk speed (capped at it)
    kick_s: float | None = None             # ... at the jump's moment, this long after the jump key, s
    takeoff_lag_s: float | None = None
    cast_lag_s: float | None = None
    speed: float | None = None
    jump: float | None = None
    attack_speed: int | None = None
    band: tuple | None = None               # the star's band (the module's text): (its start, its end = the reach,
                                            # its centre line above our feet, its half height there, px a px forward)
    lip: tuple | None = None                # THE LIP (the module's text): (the hand above our feet, the threshold, how
                                            # much higher the mob's floor), px
    level: tuple | None = None             # "at the floor's height": a mob's feet this far above .. below it, px -
                                            # the up-and-down span of the tracker's rectangle (`us.throw_box`)
    attack: str | None = None               # the attack skill (the profile's first `single` skill)
    cast_mp: int | None = None              # ... what a cast of it costs
    buffs: tuple = ()
    attack_key: str | None = None           # the profile's keys of the two roles the body's belief follows
    jump_key: str | None = None
    holds: bool = False                     # the attack skill casts again while its key is held (the profile's `hold`)

    @classmethod
    def of(cls, reg) -> "OurFacts":
        n = getattr(reg, "changes", None)
        if n is not None:                       # (asked on every look: made again when a fact has changed)
            kept = getattr(reg, "_ours", None)
            if kept is None or kept[0] != n:
                kept = reg._ours = (n, cls._read(reg))
            return kept[1]
        return cls._read(reg)

    @classmethod
    def _read(cls, reg) -> "OurFacts":
        get = reg.get
        key = get("key.role.attack")
        bound = get(f"key.{key}") if key else None
        attack = bound.split(":", 1)[1] if bound and bound.startswith("skill:") else None
        band, box, lip = get("us.throw_band"), get("us.throw_box"), get("us.throw_lip")
        return cls(**{name: get(fact) for name, fact in FACTS.items()}, band=None if band is None else tuple(band),
                   lip=None if lip is None else tuple(lip),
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


class _Asked(dict):
    """{side: value}, each computed by `of(side)` when it is first asked for."""

    def __init__(self, of):
        super().__init__()
        self.of = of

    def __missing__(self, side):
        v = self[side] = self.of(side)
        return v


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
    buffs: dict | None = field(default_factory=dict)
    mp_buff: int = 0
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
    vy: float = 0.0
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
    mob_ok: np.ndarray = field(default_factory=lambda: EMPTY_B)
    level: np.ndarray = field(default_factory=lambda: EMPTY_I)
    box_floor: dict = field(default_factory=lambda: {-1: EMPTY_I, 1: EMPTY_I})
    x_off: dict = field(default_factory=dict)
    drift: int = 0
    going: tuple | None = None
    change: tuple | None = None
    turn: int = 0
    unsure: int = 0
    x_turn: float | None = None
    turns: dict = field(default_factory=dict)
    box_turn: dict = field(default_factory=lambda: {-1: EMPTY_I, 1: EMPTY_I})
    ground: object = field(default=None, repr=False)                            # the map's graph
    lip_line: tuple | None = None                               # THE LIP's floor outline (`set_lip`)
    _lipc: dict = field(default_factory=dict, repr=False)       # ... "mob" -> each mob's floor, "mid" -> its middle
    view: tuple | None = None           # what of the map the picture shows: ((x0, y0, x1, y1), the windows over it, the
                                        # same way) - None: not told, and where.py says nothing
    records: list = field(default_factory=list, repr=False)     # the tracker's records behind the mob arrays (`speed`)
    late: float = 0.0                   # THE CARD'S LATENESS L (PLAN-card-hunt C5; 0 on the host): the state is `t`, the
                                        # decision is made L later, at `now` (Look.late)

    @property
    def now(self) -> float:
        """The moment the brain decides, on the state's clock: `t` + L (the host: `t`). The body's free moment, our
        keys' times and the Motor's expectations are on that clock (the keys' own times)."""
        return self.t + self.late

    def speed(self, i: int) -> float:
        """The speed mob i walks on at, px/s (+ right): the tracker's over its last 0.25 s; 0 while it is being hit."""
        m = self.records[i]
        return 0.0 if m.state == "hit" else getattr(m, "vx", 0.0) or 0.0

    def _goes(self) -> tuple:
        """Our walk with its key down (`going`): (x where it goes on from, the speed there, when - now, or when it begins)."""
        begin, v0 = self.going
        top = 1.2 * self.f.walk_speed
        x = self.x + (min(max(self.vx, -top), top) * max(0.0, self.air_until - self.t) if self.place == "air" else 0.0)
        return x, walk_on(v0, self.f.walk_force, self.f.walk_speed, self.t - begin)[1], max(self.t, begin)

    def on(self, t: float) -> tuple:
        """Where our walk has us at the moment t of the picture's clock, its key still down: (x, the speed)."""
        x, v, at = self._goes()
        px, v = walk_on(v, self.f.walk_force, self.f.walk_speed, t - at)
        return x + self.walk * px, v

    def reach(self, x: float) -> float:
        """When our walk, its key still down, has us at x (the picture's clock; passed already: now, or when it begins)."""
        x0, v, at = self._goes()
        px, a, top = (x - x0) * self.walk, self.f.walk_force, self.f.walk_speed
        if px <= 0:
            return at
        if not a or v >= top:
            return at + px / top
        up = (top * top - v * v) / (2 * a)      # (px until it is as fast as we walk)
        return at + ((math.sqrt(v * v + 2 * a * px) - v) / a if px <= up else (top - v) / a + (px - up) / top)

    def set_boxes(self) -> None:
        """`box` from where we are, `level`, `box_floor` and `box_turn` from where the next cast is taken (`x_cast`, `x_turn`, `floor_y`)."""
        f, half = self.f, self.mob_half
        if f.level is not None:                 # the mobs at the floor's height (the punch zone's, the touch's)
            dy, adx = self.mob_y - self.floor_y, np.abs(self.mob_x - self.x_cast)
            i = np.flatnonzero(self.mob_ok & (dy >= f.level[0]) & (dy <= f.level[1]) & (adx <= f.reach + half))
            self.level = i[np.argsort(adx[i], kind="stable")]
        same = self.floor_y == self.y and self.x_cast == self.x
        self.box = _Asked(lambda side: self.in_band(self.x, self.y, side))      # (asked at a cast and a buff only)
        self.box_floor = {side: self.box[side] if same else self.in_band(self.x_cast, self.floor_y, side) for side in (-1, 1)}
        self.box_turn = {side: self.in_band(self.x_turn, self.floor_y, side) if side == self.turn else EMPTY_I for side in (-1, 1)}

    def turned_from(self, side: int) -> "Situation":
        """This look as if we faced the other way than `side`: what a shot to `side` that presses its arrow is judged by while we are not sure of our side."""
        e = copy.copy(self)
        e.unsure, e.facing, e.turn, e.x_turn = 0, -side, side, self.turns.get(side)
        if len(e.mob_id) and e.f.band is not None and e.x_turn is not None:
            e.box_turn = {side: e.in_band(e.x_turn, e.floor_y, side), -side: EMPTY_I}
        return e

    def surface(self, xs) -> np.ndarray:
        """The floor's own height at each x (the module's text)."""
        xs = np.asarray(xs, np.float64)
        if self.ground is None or int(self.floor) not in self.ground.index:
            return np.full(len(xs), self.floor_y)
        y = np.asarray(self.ground.surface_y([int(self.floor)] * len(xs), xs), np.float64)
        return np.where(np.isnan(y), self.floor_y, y)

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

    def in_band(self, x0: float, y0: float, side: int) -> np.ndarray:
        """The seen live mobs a throw to that side from (x0, y0) can hit, nearest first (indices): the body box overlaps
        THE STAR'S BAND, and - THE NEAR END - its centre is not behind x0 (the module's text)."""
        if not len(self.mob_ok) or self.f.band is None:
            return EMPTY_I
        left, top, right = self.mob_body.T
        d = (self.mob_x - x0) * side
        dy = self.mob_y - y0
        lo, hi = (d + left, d + right) if side > 0 else (d - right, d - left)
        i = np.flatnonzero(self.mob_ok & (d >= 0) & (band_depths(self.f.band, lo, hi, dy + top, dy) >= 0))
        if len(i) and self.lip_line is not None:
            i = i[~self.lip(i, float(x0), float(y0))]
        return i[np.argsort(d[i], kind="stable")]

    def set_lip(self) -> None:
        """THE LIP's own facts of this tick (the module's text; Look.of calls it before the boxes): `lip_line` = the
        outline of the floor under us (`Graph.outline`), None when there is no lip to ask - no fact, no graph that
        knows the floor's outline -, the floor's highest point and the middle of every mob's body."""
        line = getattr(self.ground, "outline", None)
        ol = self.lip_line = None if self.f is None or self.f.lip is None or line is None else line(int(self.floor))
        if ol is None:
            return
        self._lipc.clear()
        self._lipc["mid"] = self.mob_y + self.mob_body[:, 1] / 2.0
        self._lipc["high"] = min(ol[4])         # our floor's highest point: a line that stays above it is over no lip

    def _mob_floor(self) -> np.ndarray:
        """Every mob's floor: its node's surface at its x (NaN: on none); computed when a lip is first asked for."""
        mob = self._lipc.get("mob")
        if mob is not None:
            return mob
        line = self.ground.outline
        nodes = set(self.mob_node.tolist())
        if len(nodes) == 1:                     # (the usual: every mob on one floor)
            o = line(nodes.pop())
            mob = np.full(len(self.mob_x), np.nan) if o is None else \
                np.interp(self.mob_x, o[0], o[1], left=np.nan, right=np.nan)
        else:
            mob = np.full(len(self.mob_x), np.nan)
            for node in nodes:
                o = line(node)
                if o is not None:
                    k = self.mob_node == node
                    mob[k] = np.interp(self.mob_x[k], o[0], o[1], left=np.nan, right=np.nan)
        self._lipc["mob"] = mob
        return mob

    def lip(self, i, x0, y0, want=None) -> np.ndarray:
        """THE LIP (the module's text): True where mob i is hidden from a throw taken from (x0, y0) - our x and our
        feet where the game takes the attack key - by the ground of the floor under us. `i`, `x0`, `y0` and `want`
        (only where it is True is the lip asked) broadcast together; one place (the boxes): `i` an array, the rest
        numbers. Arrays: NONE (False) when it hides none - a mask that selects nothing."""
        ol = self.lip_line
        if ol is None:
            return NONE
        hand, theta, higher = self.f.lip
        if want is None and type(x0) is float and type(y0) is float:
            xl, yl = ol[3], ol[4]                       # our floor's height at x0 (off its ends: `floor_y`)
            k = bisect.bisect_right(xl, x0)
            ours = yl[-1] if x0 == xl[-1] else self.floor_y if k == 0 or k == len(xl) else \
                yl[k - 1] + (x0 - xl[k - 1]) * (yl[k] - yl[k - 1]) / (xl[k] - xl[k - 1])
            up = np.maximum(y0 - hand, self._lipc["mid"][i]) - self._lipc["high"] > theta
            if not up.any():
                return up
            up &= self._mob_floor()[i] < ours - higher  # (NaN: on no floor)
            if not up.any():
                return up
            up = np.flatnonzero(up)
            out = np.zeros(len(i), bool)
            ii = i[up]
            out[up[lip_pen(ol[0], ol[1], x0, y0 - hand, self.mob_x[ii], self._lipc["mid"][ii], ol[2]) > theta]] = True
            return out
        ours = np.interp(x0, ol[0], ol[1], left=self.floor_y, right=self.floor_y) - higher
        over = np.maximum(np.asarray(y0) - hand, self._lipc["mid"][i]) - self._lipc["high"] > theta
        if not over.any():                              # (neither end of any throw under our floor's highest point)
            return NONE
        mob = self._mob_floor()[i]
        if not (mob < ours.max()).any():                # no mob higher than our floor anywhere asked
            return NONE
        up = over & (mob < ours)                        # (NaN: on no floor)
        if want is not None:
            up = up & want
        if not up.any():
            return NONE
        i, x0, y0 = np.asarray(i, np.int64), np.asarray(x0, np.float64), np.asarray(y0, np.float64)
        shape = np.broadcast_shapes(i.shape, x0.shape, y0.shape)
        at = np.nonzero(np.broadcast_to(up, shape))
        ii = np.broadcast_to(i, shape)[at]
        pen = lip_pen(ol[0], ol[1], np.broadcast_to(x0, shape)[at], np.broadcast_to(y0, shape)[at] - hand,
                      self.mob_x[ii], self._lipc["mid"][ii], ol[2])
        out = np.zeros(shape, bool)
        out[tuple(a[pen > theta] for a in at)] = True
        return out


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

    def reset(self) -> None:
        """After a pause: every key of ours came up while the brain was not stepped (its key-ups are not told, or told late, with their own times): none is
        held. A swing or a jump begun before it goes on to its end, as in the game: a key-down inside it begins nothing."""
        self.held, self.walk = set(), 0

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
        self.hand_of = None                     # f -> the hands' medians, s (Combat.gaps: `stand`, `move` = the free
                                                # moment -> a jump-shot's jump key, `lead` = a moving one's own walk
                                                # key -> its jump key, `react` = a decision -> the first key,
                                                # `ground` = a swing's end -> a ground shot's key, `turn` = the turn
                                                # taps: {"ground": ((lead, up), ...), ...}); None: the gap `ahead_s`
                                                # holds for the gaps, no lead, no turn tap
        self.turn_after = False                 # (Combat's `answer_turn`) a shot that turns, handed over before the body is free, presses its walk key after that
        self._turns = {}                        # `turn_walk`, kept by what it was asked with
        self.body = KeyBelief()
        self.late = 0.0                         # THE CARD'S LATENESS L (PLAN-card-hunt C5; the host: 0): set by the
                                                # card's hunt once it is measured
        self.half = {}
        self.gaps = deque(maxlen=PERIODS)
        self.last_t = None
        self.buff_downs, self.mp_was = [], None     # the buffs' key-downs whose MP step is not seen: (when, key, cost)
        self.set_profile(profile)

    def set_profile(self, profile) -> None:
        """The character's file as read now: which keys hold its items, by use, in the file's order."""
        self.profile = profile
        self.item_keys = {}
        for i in profile.items:
            self.item_keys.setdefault(i.use, []).append(i.key)
        self.buff_mp = {k.key: self.registry.get(f"skill.{k.name}.mp") for k in profile.skills if k.use in ("buff", "hide") and k.key}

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

    def _turn_s(self, h, cap: float) -> float:
        """`turn_walk` of the hands' turning ground shots, remembered by its arguments."""
        taps = (h.get("turn") or {}).get("ground") if h else None
        if not taps:
            return 0.0
        key = (id(taps), round(cap, 3))
        w = self._turns.get(key)
        if w is None:
            if len(self._turns) > 256:
                self._turns.clear()
            w = self._turns[key] = turn_walk(taps, cap)
        return w

    def _mp_buff(self, t: float, mp, keys) -> int:
        """`Situation.mp_buff` of this tick (the module's text)."""
        for k in keys or ():
            cost = self.buff_mp.get(k["key"]) if k["down"] else None
            if cost and not any(key == k["key"] for _, key, _ in self.buff_downs):
                self.buff_downs.append((k["t"], k["key"], cost))        # (its taps are one cast)
        self.buff_downs = [d for d in self.buff_downs if t - d[0] <= BUFF_S]
        if mp is None:
            return 0
        fall, self.mp_was = (self.mp_was - mp if self.mp_was is not None else 0), mp
        for d in self.buff_downs:
            if fall == d[2]:
                self.buff_downs.remove(d)
                return fall
        return 0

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

    def _walk_now(self, pending, walk: int, walk_from: float) -> tuple:
        """THE WALK KEY UP TO NOW (PLAN-card-hunt C5): the body's belief holds our keys up to the frame's time; through
        the card the Motor has sent L more of them (`pending`: its key events after the frame, Expected.pending) ->
        (the side of the walk key down now, its key-down) by KeyBelief's own rule."""
        held = {k for k in self.body.held if k in WALK}
        for e in sorted(pending or (), key=lambda e: e["t"]):
            k = e["key"]
            if k not in WALK:
                continue
            if e["down"]:
                if k not in held:
                    walk_from = e["t"]
                held.add(k)
                walk = WALK[k]
            else:
                held.discard(k)
        down = [WALK[k] for k in held]
        return (down[0] if len(down) == 1 else walk) if down else 0, walk_from

    def of(self, t: float, us: dict, mobs, keys, events, rho: float, price: float, buffs_until: dict | None = None,
           expect=None, view: tuple | None = None) -> Situation:
        """`us`: track/us.Us.state(); `mobs`: the tracker's records (track/state.Mob); `keys`: our key events sent
        since the last tick; `events`: this tick's; `buffs_until`: track/facts.Buffs.until; `expect`: the Motor's;
        `view`: what of the map the picture shows (Situation.view)."""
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
        late = self.late
        walk, walk_from = self.body.walk, self.body.walk_from
        if late and expect is not None:         # the walk key as the Motor sent it up to now, not up to the frame
            walk, walk_from = self._walk_now(getattr(expect, "pending", ()), walk, walk_from)
        s = Situation(
            t=t, period=self._period(), seen=bool(us.get("seen")), x=us.get("x"),
            y=us.get("y"), place=place, node=node, floor=self._floor(place, node, us.get("from_node") or 0),
            facing=us.get("facing") or 0, act=us.get("act") or "unknown",
            hp=None if hp is None else hp[0], hp_max=None if hp is None else hp[1],
            mp=None if mp is None else mp[0], mp_max=None if mp is None else mp[1], exp=us.get("exp"), items=items,
            downs={k["key"]: k["t"] for k in keys or () if k["down"]},
            buffs=None if buffs_until is None else {n: u - t for n, u in buffs_until.items()},
            mp_buff=self._mp_buff(t, None if mp is None else mp[0], keys), f=f, rho=rho, price=price, area=self.area,
            events=events or [], vx=us.get("vx") or 0.0, vy=us.get("vy") or 0.0, view=view, held=frozenset(self.body.held), walk=walk,
            moving=t - self.body.walk_t <= MOVING_S, casts=tuple(casts), late=late)
        b = self.body if getattr(expect, "swing_until", None) is None else expect
        s.swing_until, s.air_until = b.swing_until, b.air_until
        s.free_at = max(s.swing_until, s.air_until)
        s.unsure = getattr(expect, "unsure", 0)
        s.facing = 0 if s.unsure else getattr(expect, "facing", 0) or s.facing         # the keys planned say more than the keys sent
        if s.seen and s.x is not None:
            # where the next cast's key will find us: we keep our sideways speed while we fly; a walk key that is
            # down walks us only while the body is free, until the game takes its key-up, then we slide (the text)
            # (through the card the body free before `now` is handed over at `now`: L more - PLAN-card-hunt C5)
            ahead = max(late, s.free_at - t) + self.ahead_s + f.at_key(s.period)
            top = 1.2 * (f.walk_speed or 0.0)
            vx = min(max(s.vx, -top), top)
            go = min(ahead, max(0.0, s.air_until - t)) if place == "air" else 0.0
            s.x_cast = s.x + vx * go
            if s.walk and f.walk_speed:
                k = f.at_key(s.period)          # a key acts this long after it is sent, on the picture's clock
                land, freed = s.air_until, s.swing_until + k
                begin = max(walk_from + k, freed, land)                 # the walk: from the body free, the key down
                end = min(t + ahead, t + late + s.period + k)           # ... to its key-up, sent within a tick of now
                v0 = max(0.0, s.walk * vx) if begin == land > freed else 0.0        # a landing keeps the air's speed
                s.going = (begin, v0)
                if end > begin:
                    v, push = f.walk_speed, f.walk_force
                    _, now = walk_on(v0, push, v, t - begin)
                    far, v_up = walk_on(now, push, v, end - max(t, begin))
                    slide = min(t + ahead - end, v_up / f.drag) if f.drag else 0.0
                    s.x_cast += s.walk * (far + v_up * slide - (f.drag or 0.0) * slide * slide / 2)
            s.drift = s.walk or int(getattr(expect, "walking", 0) or 0)
            # a moving jump-shot's own forecast, to each side (the module's text): where its hop takes off
            h = self.hand_of(f) if self.hand_of is not None and f.swing_s else None
            gap = max(0.0, self.ahead_s - self.off_s)
            lead = h["lead"] if h else 0.0
            react = max(0.0, h["react"] - s.period / 2) if h else gap
            lag, v = f.takeoff_lag_s or 0.0, f.walk_speed or 0.0
            free_in = max(0.0, s.free_at - t)
            x_land = s.x + min(max(s.vx, -top), top) * (max(0.0, s.air_until - t) if place == "air" else 0.0)
            for side in (-1, 1):
                down = s.walk == side
                if free_in > late:              # handed over with the anchor "free"
                    jump_in = free_in + ((h["move"] if down else h["stand"]) if h else gap)
                    if self.turn_after and (s.unsure or s.facing and side != s.facing):
                        jump_in = max(jump_in, free_in + lead)
                else:                           # (decided at `now`, L after the state)
                    jump_in = late + react + (0.0 if down else lead)
                walk_from = max(free_in, 0.0 if down else jump_in - lead)
                s.x_off[side] = x_land + side * v * max(0.0, jump_in + lag - walk_from)
            # a ground shot that must turn first: its own turn tap's walk (the module's text)
            s.turn = -s.facing
            if s.turn or s.unsure:              # (handed over with the anchor "free": the free moment + the gap)
                cap = (h.get("ground", gap) if h else gap) if free_in > late and not self.turn_after else INF
                s.turns = {side: x_land + side * v * self._turn_s(h, cap) for side in ((s.turn,) if s.turn else (-1, 1))}
                s.x_turn = s.turns.get(s.turn)
            s.floor_y = s.y
            g = self.graph
            s.ground = g
            k = None if g is None else g.index.get(int(s.floor))
            if k is not None and k < len(g.left):
                s.floor_lo, s.floor_hi = float(g.left[k]), float(g.right[k])
                if place != "stand":
                    fy = float(g.surface_y([int(s.floor)], [s.x])[0])
                    s.floor_y = s.y if math.isnan(fy) else fy
        ms = [m for m in mobs or () if m.confirmed]
        if ms:
            n = len(ms)
            s.mob_id = np.array([m.id for m in ms], np.int64)
            s.mob_kind = np.array([m.kind for m in ms], np.int64)
            s.mob_x = np.array([m.x for m in ms], np.float64)
            s.mob_y = np.array([m.y for m in ms], np.float64)
            s.mob_node = np.array([m.node or 0 for m in ms], np.int64)
            s.mob_seen = np.array([bool(m.seen) for m in ms])
            s.mob_live = np.array([m.state != "dying" for m in ms])
            s.records = ms
            s.mob_hp = np.array([np.nan if m.hp is None else m.hp for m in ms], np.float64)
            body = np.array([self._body(m.kind) for m in ms], np.float64)
            s.mob_half, s.mob_body = body[:, 0], body[:, 1:]
            if s.seen and s.x is not None and f.band is not None:
                s.mob_ok = s.mob_seen & np.array([m.state in ALIVE for m in ms])
                s.rise = f.rise(self.off_s)     # the jump's curve at the chord's median offset (the lags cancel)
                s.set_lip()
                s.set_boxes()
        return s
