"""THE GAME'S RULES: formulas and numbers with no state, each with its line in docs/game_rules.md (or where it was measured). Nothing of ours is imported.

These are the rules of tests/arena_floors.py, to the letter (PLAN-simulator step 1): also the ones the plan calls wrong or made up, which say so. How our body moves is not
here: neuro/nav/body.py and config `Body`. What is a character's is sheet.py's, what is a map's its file's. px, s and px/s; y grows downward; "in front" = the way we face."""
import bisect
import math

# ---- spawning (E2) ----------------------------------------------------------------------------------------------------------
ROUND_S = 7.083                     # between two rounds ...
FIRST_LATE_S = 0.017                # ... the first comes this much later (tests/arena.py's own 7.1 s; made up)
FULL_LOOK_S = 0.013                 # this long before a round it is settled whether the map is full and nobody died: then the round waits for a death ...
WAIT_S = 1.0                        # ... and comes up to this long after it
BLOCK_PX = 100.0                    # a point with a mob of its own kind this near (x and y) stays empty
CAPACITY_MOST = 40


def capacity(footholds, mob_rate: float) -> int:
    """How many mobs a map is filled up to (E2): by the spans of its footholds WITHOUT the walls."""
    f = [v for v in footholds if v["x1"] != v["x2"]]
    xs, ys = [v[k] for v in f for k in ("x1", "x2")], [v[k] for v in f for k in ("y1", "y2")]
    w, h = max(800, max(xs) - min(xs) - 40), max(600, max(ys) - min(ys) + 330 - 450)
    return max(1, min(CAPACITY_MOST, math.floor(w * h * mob_rate / 128000 + 1e-6)))


# ---- a mob on its own (C) ---------------------------------------------------------------------------------------------------
MOB_SPEED_X = 2.0                   # x v83's speeds: measured on 8 kinds (C1)
FLOOR_END_PX = 20.0                 # it turns this far inside its floor's ends ...
FLOOR_LEAST_PX = 60.0               # ... on a floor no longer than this it stays in the middle
FLY_PX, FLY_S, BOB_PX = 150.0, (0.6, 3.0), 30.0      # a flying kind drifts this far round its point, one way for so long, up and down: made up


def mob_speed(info: dict, flies: bool) -> float:
    """C1. (A kind of speed 0 walks at 60 px/s, and one with no walk picture walks: as in today's simulator.)"""
    v = ((info.get("flySpeed") or 0) + 100) * 1.25 if flies else ((info.get("speed") or 0) + 100) * 0.625
    return v * MOB_SPEED_X or 60.0


def drawn_length(table, u: float) -> float:
    """How long a walk or a stand lasts: `table` = (the shares still going, negated: rising; the seconds), measured on five recordings; u in 0..1."""
    still, secs = table
    return secs[min(bisect.bisect_left(still, -u), len(secs) - 1)]


HOP_SHARE = 0.25                    # of a jumping kind's decisions after a walk (C4) ...
HOP_PX_S, HOP_S = 555.0, 0.562      # ... its hop: up at this speed, this long, 78 px high (C4), at its walking speed
HOP_FALL = 2 * HOP_PX_S / HOP_S     # px/s^2


def hop_height(u: float) -> float:
    """px over its floor u seconds into a hop."""
    return max(0.0, HOP_PX_S * u - HOP_FALL * u * u / 2)


# ---- a mob that was hit (D) -------------------------------------------------------------------------------------------------
MISS_SHARE = 0.026                  # of the stars at a living mob do nothing (7 of 273 on one recording; step 4 calculates it)
KNOCK_PX, KNOCK_S = 19.0, 0.2       # it slides back this far in this time (D1) ...
HELD_S = 0.62                       # ... and stands this long from the hit
COMES_SHARE = 0.97                  # then it comes at us (35 of 36) ...
COME_S = (0.7, 1.1, 1.6, 2.2, 3.0, 4.0)     # ... for one of these times
COME_PAST_PX = 60.0                 # it walks on through us until this far past
GONE_S = 0.78                       # a dead mob is taken off this long after its death


# ---- a mob's body on us (B1) ------------------------------------------------------------------------------------------------
CONTACT_S = 0.005                   # a body near ours is looked for this often: a graze is shorter than the world's grid (PLAN-simulator, step 3's touches)
TOUCH_S = 1.5                       # from a touch to the next one, any mob's, at the earliest
TOUCH_HITS = 0.24                   # the share of the touches that is a hit (12 of 51), the rest a MISS
UNDER_PX = 20.0                     # our feet are under its box's top and at most this far under its feet


def touch_damage(attack: float) -> int:
    """`attack`: the kind's PADamage. (Made up; step 4 calculates it: B1's formula.)"""
    return round(1.15 * attack)


# ---- our throw (F2, F3) -----------------------------------------------------------------------------------------------------
STAR_S, STAR_SWING, STAR2_S = 0.42, 0.4, 0.12       # the star's moments (`star_moments`): the first star is at a mob 0 px away 0.42 s after the key at a swing of 0.6 s,
#                                                     + 0.4 x (the swing - 0.6), the second 0.12 s after it (seven recordings: tools/sim/d_flight.py)


def in_band(d: float, box: tuple, feet: float, facing: int, band: tuple) -> bool:
    """Does a mob's body reach into the star's band? `d`: its x from ours, + = in front; `box`: its left edge, top, right edge; `feet`: its feet from ours, + = lower;
    `band`: its start and end in front of us, its centre line over our feet, its half height at the start, px more a px forward (F3)."""
    left, top, right = box
    x0, x1, up, half, widen = band
    lo, hi = (d + left, d + right) if facing > 0 else (d - right, d - left)
    if hi < x0 or lo > x1:
        return False
    h = half + widen * (min(hi, x1) - x0)
    return feet + top <= -up + h and feet >= -up - h


def star_lands(distance: float, swing: float, flight: tuple, moments: bool) -> tuple:
    """When the blows of a cast arrive, s after its key: one, at `flight`'s share of the swing (today's rule: too early, PLAN-simulator D); with `moments` both stars."""
    share, per_px = flight
    if not moments:
        return (share * swing + per_px * distance,)
    first = STAR_S + STAR_SWING * (swing - 0.6) + per_px * distance
    return first, first + STAR2_S


LEAVES_S = 0.02                     # the stars are seen leaving our hand this long before they would be at a mob 0 px away (the picture's only: made up)


def star_leaves(swing: float, flight: tuple, moments: bool) -> float:
    """When the first star leaves our hand, s after its cast's key."""
    return star_lands(0.0, swing, flight, moments)[0] - LEAVES_S


# ---- a death in the window --------------------------------------------------------------------------------------------------
AGAIN_SAFE_S = 2.0                  # nothing touches us this long after we start again (made up; Settings.again_s)


# ---- potions and buffs (I) --------------------------------------------------------------------------------------------------
DRINK_S = 0.5                       # from a potion's key to its step
BUFF_LAG_S = (0.10, 0.29)           # from a buff's key to its MP and HP step, and with it the buff (79 casts, p10 .. p90)
