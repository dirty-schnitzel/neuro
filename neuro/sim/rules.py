"""THE GAME'S RULES: formulas and numbers with no state, each with its line in docs/game_rules.md (or where it was measured). Nothing of ours is imported.

What a star and a touch do is calculated (PLAN-simulator step 4); the rest is measured on the footage or, where a section says so, meowdb's or v83's (step 5). What is made up says so. How our body
moves is not here: neuro/nav/body.py and config `Body`. What is a character's is sheet.py's, what is a map's its file's. px, s and px/s; y grows downward; "in front" = the way we face."""
import bisect
import math

# ---- our body, where the game does more than neuro/nav/body.py ----------------------------------------------------------------
KEY_STEP_S = 0.030                  # a movement key takes effect at the game's next step of so long (K): the key's own delay is the middle of it
DROP_LATE_S = 0.030                 # down + jump leaves the floor one such step later than a jump would (A6)
AIR_PX_S = 8.9                      # with no sideways speed in the air a walk key moves us so (A4; from the first moment: the game takes 0.04 s to it, 0.2 px)

# ---- spawning (E2) ----------------------------------------------------------------------------------------------------------
ROUND_S = 7.083                     # between two rounds ...
FIRST_LATE_S = 0.017                # ... the first comes this much later (tests/arena.py's own 7.1 s; made up)
FULL_LOOK_S = 0.013                 # this long before a round it is settled whether the map is full and nobody died: then the round waits for a death ...
WAIT_S = 1.0                        # ... and comes up to this long after it
BLOCK_PX = 100.0                    # a point with a mob of its own kind this near (x and y) stays empty
CAPACITY_MOST = 40


FADES_S = 0.82                      # a new mob fades in for so long (E3): until then no star does anything to it and it touches nobody


def capacity(footholds, mob_rate: float) -> int:
    """How many mobs a map is filled up to (E2): by the spans of its footholds WITHOUT the walls."""
    f = [v for v in footholds if v["x1"] != v["x2"]]
    xs, ys = [v[k] for v in f for k in ("x1", "x2")], [v[k] for v in f for k in ("y1", "y2")]
    w, h = max(800, max(xs) - min(xs) - 40), max(600, max(ys) - min(ys) + 330 - 450)
    return max(1, min(CAPACITY_MOST, math.floor(w * h * mob_rate / 128000 + 1e-6)))


def edges(footholds) -> dict:
    """How far the camera of a map goes whose file does not say it (J)."""
    xs, ys = [v[k] for v in footholds for k in ("x1", "x2")], [v[k] for v in footholds for k in ("y1", "y2")]
    return {"left": min(xs) + 25, "top": min(ys) - 300, "right": max(xs) - 25, "bottom": max(ys) + 100}


def shown(bounds: dict, w: float, h: float) -> dict:
    """What the camera may show of a map: up to its edges; a map narrower than the window stands in its middle (J)."""
    out = dict(bounds)
    for lo, hi, size in (("left", "right", w), ("top", "bottom", h)):
        room = size - (bounds[hi] - bounds[lo])
        if room > 0:
            out[lo] = bounds[lo] - room // 2
            out[hi] = out[lo] + size
    return out


# ---- a mob on its own (C) ---------------------------------------------------------------------------------------------------
MOB_SPEED_X = 2.0                   # x v83's speeds: measured on 8 kinds (C1)
FLOOR_END_PX = 20.0                 # it turns this far inside its floor's ends ...
FLOOR_LEAST_PX = 60.0               # ... on a floor no longer than this it stays in the middle
FLY_PX, FLY_S, BOB_PX = 150.0, (0.6, 3.0), 30.0      # a flying kind drifts this far round its point, one way for so long, up and down: made up


def one_way(footholds: dict, chains: list) -> dict:
    """The joints of a map's floors that lead one way (C3): {floor: {way: (x, the floor beyond)}}. `footholds`: id -> foothold; `chains`: each floor's own, left to right, the first one's id the floor's.
    A floor's last foothold that way names one of another floor beside it (which names another neighbour, or both were one floor): a mob walks on over it, and nobody comes back."""
    of, out = {i: c for c in chains for i in c}, {}
    for c in chains:
        for way, last, name, edge in ((-1, c[0], "prev", "x1"), (1, c[-1], "next", "x2")):
            to = of.get(footholds[last].get(name))
            if to is not None and to is not c:
                out.setdefault(c[0], {})[way] = float(footholds[last][edge]), to[0]
    return out


def mob_speed(info: dict, flies: bool) -> float:
    """C1."""
    v = ((info.get("flySpeed") or 0) + 100) * 1.25 if flies else ((info.get("speed") or 0) + 100) * 0.625
    return v * MOB_SPEED_X


def drawn_length(table, u: float) -> float:
    """How long a walk or a stand lasts: `table` = (the shares still going, negated: rising; the seconds), measured on five recordings; u in 0..1."""
    still, secs = table
    return secs[min(bisect.bisect_left(still, -u), len(secs) - 1)]


HOP_EACH_S, HOP_AGAIN = 0.09, 0.15  # a jumping kind hops so often a second, standing or walking (C4), and at once again after this share of its hops
HOP_PX_S, HOP_S = 555.0, 0.562      # its hop: up at this speed, this long, 78 px high (C4), on at its walking speed or straight up from a stand
HOP_FALL = 2 * HOP_PX_S / HOP_S     # px/s^2


def hop_height(u: float) -> float:
    """px over its floor u seconds into a hop."""
    return max(0.0, HOP_PX_S * u - HOP_FALL * u * u / 2)


# ---- a mob that was hit (D) -------------------------------------------------------------------------------------------------
KNOCK_PX, KNOCK_S = 19.0, 0.2       # it slides back this far in this time (D1) ...
HELD_S = 0.62                       # ... and stands this long from the hit

# how it follows us from then on (D2: 11 recordings, 1,800 stretches after a hit), at its own speed, for as long as we are on its floor
WRONG_WAY = 0.07                    # this share sets out away from us
TURN_S, TURN_PX = (0.8, 2.0), 80.0  # it walks on past us and turns this long after, but only from this far off
BACK_S = (0.3, 0.9)                 # at its floor's end it goes back for so long before it looks for us again
GIVES_UP_S = (1.0, 12.0)            # it gives up when we have been off its floor for so long


# ---- a mob's body on us (B1) ------------------------------------------------------------------------------------------------
CONTACT_S = 0.005                   # a body near ours is looked for this often: a graze is shorter than the world's grid (PLAN-simulator, step 3's touches)
TOUCH_S = 1.5                       # from a touch to the next one, any mob's, at the earliest
UNDER_PX = 50.0                     # our body's height: our feet are under its box's top and at most this far under its feet
DOOMED_S = 0.10                     # a mob that our stars in the air will kill touches nobody from this long before the killing cast's first is there


SIDE_PX_S = 20.0                    # a hit throws us against our motion relative to the mob (B2); with less between the two speeds than this away from its middle


def thrown_to(ours: float, its: float, ahead: float) -> int:
    """The side a hit throws us to: 1 right, -1 left. `ours`, `its`: the two sideways speeds in that moment; `ahead`: its x less ours."""
    more = ours - its
    return (-1 if more > 0 else 1) if abs(more) >= SIDE_PX_S else 1 if ahead <= 0 else -1


def touch_chance(accuracy: float, evasion: float, above: float) -> float:
    """The share of the touches that is a hit, the rest a MISS. `accuracy`: the kind's `acc`; `evasion`: ours; `above`: our level over its, 0 or more."""
    a, e = accuracy * 100 / (5 * (above + 51)), evasion / (1 + evasion / 80) / (1 + above / 40)
    f = _spread(a - e)
    p = min(0.03, max(0.02, math.exp((a - e) / 18) * 0.03)) if e > a * (1 + f) else _reaches(e, a, f)
    return p + (1 - p) * 0.08


def touch_damage(attack: float, defence: float, level: int, u: float) -> int:
    """`attack`: the kind's PADamage; `defence`, `level`: ours; u drawn in 0..1."""
    raw = attack * (1.2 + 0.2 * u)
    return max(1, math.floor(raw * (1 - defence / (defence + 300 + 2 * raw)) - (defence / 25 + level / 10)))


def _spread(ahead: float) -> float:
    """How far a roll of accuracy goes to either side."""
    return 0.15 + 0.20 / (1 + math.exp(min(ahead / 12, 700.0)))


def _reaches(evasion: float, accuracy: float, f: float) -> float:
    """The share of the rolls accuracy x (1 - f .. 1 + f) that reach the evasion."""
    q = evasion / accuracy
    return 1.0 if q <= 1 - f else 0.0 if q >= 1 + f else (1 + f - q) / (2 * f)


# ---- what a character is (docs/meowdb.md 7, 10 and its appendix; checked on 7,180 stars, 1,250 touches and five levels: PLAN-simulator, evidence N and T) -------
def points(level: int) -> tuple:
    """STR, DEX, INT, LUK of a thrower as the user raises them (his word, 2026-12-26): DEX once every five levels to the level, STR and INT never, the rest LUK."""
    dex = max(4, 5 * (level // 5))
    return 4, dex, 4, points_to_give(level) - 8 - dex


def points_to_give(level: int) -> int:
    """What the four add up to."""
    return 20 + 5 * level


LEVEL_MOST = 100


def exp_to_next(level: int) -> int:
    """The EXP from this level to the next (G)."""
    if level <= 5:
        return (level * level // 2 + 15) * level
    if level <= 50:
        q = level * level // 3
        return (q + 19) * q
    return math.trunc(exp_to_next(level - 1) * (1.0548 if level < 90 else 2.1))


THIEF = 4                           # a job's first digit
FIRST_JOB = 10                      # the level it begins at


def body_max(level: int, job: int) -> tuple:
    """HP and MP without the gear's, of a thief and what he becomes (a job advancement adds 250 to both)."""
    advanced = 1 if job % 100 == 0 else min(3, 2 + job % 10)
    return 194 + 22 * (level - FIRST_JOB) + 250 * advanced, 113 + 17 * (level - FIRST_JOB) + 250 * advanced


def defence(strength: int) -> int:
    return strength // 4


def evasion(dex: int, luk: int) -> int:
    return luk // 3 + dex // 6 + 5


def accuracy(dex: int, luk: int, level: int) -> int:
    """A thief's."""
    return math.floor((1.2 * dex + 2 * level + 0.6 * luk) / 4 + 15)


CRIT_CHANCE, CRIT_MORE = 0.05, 0.20                     # without gear or skill
THROW = {4001003: (3.0, 0.5)}       # a throwing skill's W and M, by the client's id: Lucky Seven's
DAMAGE_MOST = 99999


def star_hits(accuracy_: float, evasion_: float, under: float, level: int) -> float:
    """The share of our stars that hit. `evasion_`: the kind's `eva`; `under`: its level over ours, 0 or more; `level`: ours."""
    a = accuracy_ * 100 / (10 * under + 255)
    return 1.0 if a - evasion_ >= 25 + under * (0.5 * level + 15) else _reaches(evasion_, a, _spread(a - evasion_))


def weakens(defence_: float, under: float) -> float:
    """What a mob's PDDamage and its level over ours leave of a hit."""
    gap = 1.0 if under <= 0 else 1 / (1 + under * under * 0.005) if under < 10 else 1 / (1 + under * 0.05)
    return 100 / (100 + defence_) * gap


PUNCH_PX, PUNCH_BACK_PX = 87.0, 11.0                    # a cast from the ground with a mob's middle from so far behind our x to so far in front of it punches the mob (F3): no star, no MP
PUNCH_HAND = -30.0, -15.0           # ... whose body reaches this height, from our feet: the client's box of a claw's stab
PUNCH_SWING = 350 / 800             # its one number comes this share of the swing after the game has taken the key: the frame before the client's stab (F2, F3)
PUNCH_W = 1.0


def punch_damage(attack: float, luk: float, rest: float, base: float, stat: float) -> float:
    """A claw used close, before the mob's defence and a critical (F4). `attack`: the weapon attack worn without the stars'; the others as in star_damage. The game cuts it to whole: a 6 was
    seen where the nearest whole number of the least there is is 7."""
    return attack * (base + (stat * PUNCH_W * luk + rest) / 300)


def mastery(level: int) -> float:
    """M of a plain hit: how much of the primary stat it is sure of, by the mastery skill's own `mastery` (F4)."""
    return (min(10, level) / 10 + 0.1) * 0.7


def star_damage(attack: float, w: float, luk: float, rest: float, base: float, stat: float) -> float:
    """One star before the mob's defence and a critical. `attack`: the skill's damage share x all weapon attack worn; `rest`: STR + DEX + 2 x Attack Power;
    `base` drawn in 0.8..1, `stat` in M..1."""
    return attack * (base + (stat * w * luk + rest) / 100)


def whole(damage: float) -> int:
    """The game shows the nearest whole number (tools/sim/n_round.py)."""
    return min(DAMAGE_MOST, max(1, math.floor(damage + 0.5)))


# ---- our throw (F2, F3) -----------------------------------------------------------------------------------------------------
STAR2_S = 0.12                      # the second star comes this long after the first (F2)


def in_band(d: float, box: tuple, feet: float, facing: int, band: tuple) -> bool:
    """Does a mob's body reach into the star's band? `d`: its x from ours, + = in front; `box`: its body's left edge, top, right edge and bottom round its feet (no bottom: its feet);
    `feet`: its feet from ours, + = lower; `band`: its start and end in front of us, its centre line over our feet, its half height at the start, px more a px forward (F3)."""
    left, top, right, low = box if len(box) == 4 else (*box, 0.0)
    x0, x1, up, half, widen = band
    lo, hi = (d + left, d + right) if facing > 0 else (d - right, d - left)
    if hi < x0 or lo > x1:
        return False
    h = half + widen * (min(hi, x1) - x0)
    return feet + top <= -up + h and feet + low >= -up - h


def star_lands(distance: float, swing: float, flight: tuple) -> tuple:
    """When the two stars of a cast arrive, s after the game has taken its key (F2): the mob flinches at the first and falls at the second. `flight`: the share of the swing before they
    leave, and s a px."""
    share, per_px = flight
    first = share * swing + per_px * distance
    return first, first + STAR2_S


MP_S = (0.0, 0.22)                  # a cast's MP are gone so long after the game has taken its key, as likely early as late (F1: 1,123 casts on M1, M2, M3 and JJ2; checked on six recordings more)
METER_S = (0.39, 0.60)              # a mob's HP meter shows a cast this long after the game has taken its key, at any distance (F2: the quartiles of 222 steps on three recordings)
LEAVES_S = 0.02                     # the stars are seen leaving our hand this long before they would be at a mob 0 px away (the picture's only: made up)


def star_leaves(swing: float, flight: tuple) -> float:
    """When the first star leaves our hand, s after the game has taken the key."""
    return star_lands(0.0, swing, flight)[0] - LEAVES_S


# ---- a death in the window --------------------------------------------------------------------------------------------------
AGAIN_SAFE_S = 2.0                  # nothing touches us this long after we start again (made up; Settings.again_s)


# ---- potions and buffs (I) --------------------------------------------------------------------------------------------------
DRINK_S = 0.5                       # from a potion's key to its step
PET_HP_S = 0.42                     # from a touch, a hit or a MISS, that finds us under the pet's share to its potion: with the hit's own number (look.HP_S; 277 drinks, 270 in the same look, 7 0.2 s later)
PET_MP_S = (0.30, 0.63)             # from a cast the game has taken to the pet's MP potion, when it leaves us under its share (measured on the Swamp's 20 minutes, 79 drinks; checked on 245 of two hunts more)
BUFF_LAG_S = (0.10, 0.29)           # from a buff's key to its MP and HP step, and with it the buff (79 casts, p10 .. p90)

HIDE_LAG_S = (0.17, 0.31)           # from Dark Sight's key to its MP step (five casts), and with it we are hidden: no mob touches us (L)

# ---- what comes back by itself (I) ------------------------------------------------------------------------------------------
MP_BACK, MP_BACK_S = 3, 10.02       # always, on one beat whatever we do
HP_BACK, HP_BACK_S = 10, 10.0       # every so long of standing still on the ground, neither throwing nor hit; nothing on a rope
RECOVERY, RECOVERY_S = 1001, 5.0    # the skill Recovery, by the client's id, gives its `x` HP every so long while it runs
