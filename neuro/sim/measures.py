"""THE FIGURES OF A HUNT, one definition for every player (PLAN-simulator D6): the user, the bot, a tape. Made from what the world told (events.py) and a look at the world as it is 30 times a
second (`Track`), after the run; nothing here is read by the world or a player.

    eye.track = Track(eye)                      before the run: who watches (run.Run.watch)
    m = measure(world.events, facts(world, seconds), eye.track.looks, eye.track.keys, lines)
    m["figures"]                                {figure: number, None: not to be had from this run}, in the order of FIGURES
    m["by"]                                     {"kills an hour, by kind": {...}, ...}: what a figure is made of
    counted(events)                             the bare counts; players/record.py's report is made from them too

HUNTING TIME: the run's seconds up to a death, without its rests: REST_S or more with no key of ours pressed or held but a potion's and Dark Sight's (tools/brain/sim_exam.py's rule for the user,
whose stand of 8 s with no cast is no play). The time is closed up over a rest, and what happens in one is left out of the looks. An hour, a minute = of that time.
THE FIGURES
  kills, EXP            a kill, and the EXP it pays; by kind, and by the ground the cast that killed was thrown from
  next level            what is missing at the end of the run / EXP an hour
  casts                 the game took the attack key. A cast that finds a mob within our fist's reach is a PUNCH: no star, no MP. "Casts a kill" counts the casts that threw (sim_exam.py's: by
                        the MP), "hit nothing" and "damage" all of them (a cast that hit nothing: no mob was found where the game took the key)
  touches               a mob's body on us: a hit or a MISS
  HP lost, given back   what the hits took; what potions, time and Recovery gave, no more than there was room for. MP: of the casts that threw
  the time              shares of the looks, the first that fits, after tools/brain/mv_a_lib.py: ELSE (thrown by a hit until we land; a buff's action), SHOOTING (from the jump key at most CHORD_S before
                        a cast, or the cast, to the swing's end), ON ROPES, TRAVELLING (between two grounds, and on a ground when nothing more is cast on it before we leave), WAITING
                        (STILL_PX or less in half a second, for STILL_S and more), WALKING UP (the rest: a cast follows on this ground)
  floors                visits, long floors, the last kill in reach, pauses: tools/brain/sim_exam.py's, on a grid of GRID_S, with our true place where that reads the tracker's
  alive, in view        the mobs that are not dying; of them the ones look.py's picture shows
  capacity              kills / (the mobs the map is filled up to x hunting time / the round's seconds)"""
import bisect
import functools
import json
import math
import re
from collections import Counter, defaultdict
from typing import NamedTuple

import numpy as np

from ..nav.body import ROPE, STAND
from . import rules as R
from .look import MIDDLE_PX, in_view, view_at
from .world import ASSETS, DYING

REST_S = 8.0
CHORD_S = 0.35
THROWN_S = 2.5                          # a hit's flight is over by then
STILL_PX, STILL_S = 12.0, 0.3
GRID_S, VISIT_S, LONG_PX, ARRIVE_S = 0.05, 0.15, 600.0, 0.55
LEVEL_PX = 70.0                         # a mob in reach is this near in height
PAUSE_S = (0.3, 3.0)
QUIET = ("hp", "mp", "hide")            # keys that are no play
WALKS = ("left", "right", "up", "down")

FIGURES = {                             # figure -> how many decimals it is shown with
    "kills an hour": 0, "EXP an hour": 0, "hours to the next level": 2, "casts a kill": 3, "casts that hit nothing, %": 1, "casts that are a punch, %": 1, "damage a cast": 1, "stars an hour": 0,
    "touches a kill": 3, "hits a minute": 2, "HP lost an hour": 0, "HP given back an hour": 0, "MP of the casts an hour": 0, "potions an hour": 1, "deaths": 2,
    "shooting, % of the time": 1, "travelling, %": 1, "walking up, %": 1, "waiting, %": 1, "on ropes, %": 1, "else, %": 1,
    "floor changes a minute": 2, "changes between long floors a minute": 2, "kills a visit of a long floor": 2, "length of such a visit, s": 1, "px a kill": 0, "failed moves in 10 minutes": 2,
    "mobs alive": 2, "mobs in view": 2, "spawn capacity used, %": 1, "already walking at the last kill": 3, "still there 1 s after it": 3, "pauses a minute": 2}


# ---- what is written down while it runs -------------------------------------------------------------------------------------
class Look(NamedTuple):
    t: float
    x: float
    y: float
    place: str                          # "s" standing, "a" in the air, "r" on a rope
    node: int                           # what we stand on; 0 else
    alive: int
    view: int
    reach: bool                         # a mob in view is in our reach at our height


class Track:
    """A look 30 times a second and every key of ours, whoever presses it (look.Eye has it). It only reads."""

    def __init__(self, eye, fps: float = 30.0):
        self.fps, self.looks, self.keys = fps, [], []
        self.reach, self._n = eye.w.sheet.reach, math.ceil(eye.t * fps - 1e-6)

    @property
    def due(self) -> float:
        return self._n / self.fps

    def take(self, eye) -> None:
        w, t, view, alive, seen, near = eye.w, eye.w.t, view_at(eye.corner()), 0, 0, False
        b = w.body_now()
        for m in w.mobs.values():
            if m.phase == DYING:
                continue
            alive += 1
            x, y = w.x(m, t), w.y(m, t)
            if in_view(x, y - MIDDLE_PX, view):
                seen += 1
                near = near or abs(x - b.x) <= self.reach and abs(y - b.y) <= LEVEL_PX
        self.looks.append(Look(t, b.x, b.y, "s" if b.mode == STAND else "r" if b.mode == ROPE else "a", b.node if b.mode == STAND else 0, alive, seen, near))
        self._n += 1

    def key(self, t: float, role: str, down: bool) -> None:
        self.keys.append((t, role, down))


class Facts(NamedTuple):
    """What the figures need of the world beside its events."""
    map: int
    seconds: float
    cost: int                           # MP a throw
    fill: int
    round_s: float
    potions: dict                       # the potion keys -> what they hold
    always: list                        # the buffs that run all the time
    level: int                          # at the end ...
    into: int                           # ... and his EXP into it
    reach: float


def facts(w, seconds: float) -> Facts:
    s = w.sheet
    return Facts(w.settings.map, seconds, s.cost, w.fill, w.settings.spawning.round_s, {**{k: q.name for k, q in s.potions.items()}, **{f"pet:{k}": f"{q.name} (the pet)" for k, q in s.pet.items()}}, list(s.always), w.level, w.into, s.reach)


# ---- the counts -------------------------------------------------------------------------------------------------------------
class Counts(NamedTuple):
    kills: int
    exp: int
    casts: int
    threw: int                          # the casts whose stars left our hand
    punches: int
    dry: int                            # the casts that found no mob
    stars: int
    damage: int
    touches: int
    hits: int
    lost: int
    back: int                           # HP given back
    drunk: Counter                      # potions, by their key
    deaths: int


def counted(events, until: float = math.inf) -> Counts:
    n, drunk, cast, found, fist = Counter(), Counter(), 0, set(), set()
    for e in events:
        if e.t > until:
            break
        what = e.what
        if what == "cast":
            cast += 1
        elif what == "target":
            found.add(e.cast)
        elif what == "release":
            n["threw"] += 1
            n["stars"] += len(e.lands)
        elif what == "star":
            n["damage"] += e.number or 0
            if e.punch:
                fist.add(e.cast)
        elif what == "kill":
            n["kills"] += 1
            n["exp"] += e.exp
        elif what == "touch":
            n["touches"] += 1
            n["hits"] += e.hit
            n["lost"] += e.lost
        elif what == "drink":
            drunk[e.role] += 1
            n["back"] += e.got_hp
        elif what == "recover":
            n["back"] += e.hp
        elif what == "death":
            n["deaths"] += 1
    return Counts(n["kills"], n["exp"], cast, n["threw"], len(fist), cast - len(found), n["stars"], n["damage"], n["touches"], n["hits"], n["lost"], n["back"], drunk, n["deaths"])


# ---- the time ---------------------------------------------------------------------------------------------------------------
def held(keys, roles, end: float) -> list:
    """[(down, up)] of every press of these roles, in order; one never let go: until `end`."""
    down, out = {}, []
    for t, role, d in keys:
        if roles(role):
            if d:
                down.setdefault(role, t)
            elif role in down:
                out.append((down.pop(role), t))
    return sorted(out + [(t, end) for t in down.values()])


def rests(keys, end: float) -> list:
    """[(from, until)]: the stretches of REST_S and more with no key of play."""
    out, last = [], 0.0
    for a, b in [*held([k for k in keys if k[0] <= end], lambda r: r.split(":")[0] not in QUIET, end), (end, end)]:
        if a - last >= REST_S:
            out.append((last, a))
        last = max(last, b)
    return out


class Clock:
    """The time closed up over the rests."""

    def __init__(self, cuts: list):
        self.cuts = cuts

    def __call__(self, t: float) -> float:
        return t - sum(min(t, b) - a for a, b in self.cuts if a < t)

    def out(self, t: float) -> bool:
        return any(a < t < b for a, b in self.cuts)


# ---- the floors -------------------------------------------------------------------------------------------------------------
class Ground(NamedTuple):
    id: int
    name: str                           # its nodes
    long: bool


@functools.lru_cache(16)
def grounds(map_id: int) -> dict:
    """{node: Ground}: the floors a plain walk joins are one (brain/utility/places.py, as sim_exam.py has them)."""
    from ..brain.utility.places import Places
    from ..config import Config
    from ..track.graph import Graph
    P = Places(Graph.for_map(map_id, ASSETS, edges=False), Config().utility)
    return {int(n): Ground(k, "/".join(map(str, g.nodes)), g.length >= LONG_PX) for k, g in enumerate(P.grounds) for n in g.nodes}


@functools.lru_cache(None)
def kind_name(kind: int) -> str:
    p = ASSETS / "mobs" / str(kind) / "mob.json"
    return str((json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}).get("name") or kind)


def runs_of(mask) -> list:
    """[(first, one past the last)] of the runs of True."""
    e = np.flatnonzero(np.diff(np.r_[0, np.asarray(mask).astype(int), 0]))
    return list(zip(e[::2].tolist(), e[1::2].tolist()))


def shares(t, x, place, ground, chords, swings, busy) -> dict:
    """The shares of the looks. `chords`: when each cast's play began, `swings`: when it was over; `busy`: [(from, until)] of a hit's flights and the buffs' actions."""
    n = len(t)
    what = np.full(n, "walking up", dtype="U12")
    before, after = np.interp(t - 0.25, t, x), np.interp(t + 0.25, t, x)
    still = np.zeros(n, bool)
    for a, b in runs_of((np.abs(after - before) <= STILL_PX) & (place == "s")):
        still[a:b] = t[b - 1] - t[a] >= STILL_S - 1e-9
    what[still] = "waiting"
    stays = []                                          # [ground, its first look, its last]
    for i in np.flatnonzero(place == "s").tolist():
        if stays and stays[-1][0] == ground[i]:
            stays[-1][2] = i
        else:
            stays.append([ground[i], i, i])
    for k, (_, a, b) in enumerate(stays):
        q = bisect.bisect_right(chords, t[b] + GRID_S) - 1
        last = chords[q] if q >= 0 and chords[q] >= t[a] - 0.02 else -math.inf
        go = np.arange(a, b + 1)
        go = go[(t[go] >= last) & ~still[go]]
        what[go] = "travelling"                         # (nothing more is cast on this stay)
        what[b + 1:stays[k + 1][1] if k + 1 < len(stays) else n] = "travelling"
    what[place == "r"] = "on ropes"
    for a, b in zip(chords, swings):
        what[np.searchsorted(t, a):np.searchsorted(t, b)] = "shooting"
    for a, b in busy:
        what[np.searchsorted(t, a):np.searchsorted(t, b)] = "else"
    return {k: float(np.mean(what == k)) for k in ("shooting", "travelling", "walking up", "waiting", "on ropes", "else")}


def visits(g, place, gd) -> list:
    """[[ground, from, until]] on the grid: the stands of VISIT_S or more, joined over the air between two on one ground."""
    seq = []
    for i in np.flatnonzero(place == "s").tolist():
        k = gd[i]
        if k is None:
            continue
        if seq and seq[-1][0] == k:
            seq[-1][2] = g[i]
        else:
            seq.append([k, g[i], g[i]])
    out = []
    for k, a, b in seq:
        if b - a < VISIT_S - 1e-9:
            continue
        if out and out[-1][0] == k:
            out[-1][2] = b
        else:
            out.append([k, a, b])
    return out


def floors(vis, kills_at, minutes: float) -> dict:
    """Changes and visits; a kill belongs to the visit its cast's key was pressed in."""
    starts, kv, long = [v[1] for v in vis], Counter(), []
    for t in kills_at:
        kv[max(0, bisect.bisect_right(starts, t) - 1)] += 1
    for j, (k, a, b) in enumerate(vis):
        if k.long:
            if long and long[-1][0] == k:
                long[-1][2], long[-1][3] = b, long[-1][3] + kv[j]
            else:
                long.append([k, a, b, kv[j]])
    return {"floor changes a minute": max(0, len(vis) - 1) / minutes, "changes between long floors a minute": max(0, len(long) - 1) / minutes,
            "kills a visit of a long floor": float(np.mean([v[3] for v in long])) if long else None, "length of such a visit, s": float(np.median([v[2] - v[1] for v in long])) if long else None}


def last_kills(g, place, side, climb, reach, kills_at) -> list:
    """Per last kill in reach: [the seconds from its star's arrival until a steady walk key, ... until any walk, up or down key]."""
    def walk(i):
        for q in range(i, i + 120):
            if side[q] and (side[q:q + 8] == side[q]).all():
                return (q - i) * GRID_S
        return 6.0
    out, n, at = [], len(g), sorted(t + ARRIVE_S for t in kills_at)
    for k, a in enumerate(at):
        i = max(0, int(np.searchsorted(g, a, "right")) - 1)
        if i + 140 >= n or place[i] == "r":
            continue
        if not reach[i + 6:i + 16].any() or (not (k + 1 < len(at) and at[k + 1] < a + 1.8) and not reach[i + 24:i + 34].any() and reach[i + 6]):
            w = walk(i)
            out.append((w, min(w, next(((q - i) * GRID_S for q in range(i, i + 120) if climb[q:q + 2].all()), 6.0))))
    return out


def _down(g, presses) -> np.ndarray:
    """Is it down at each moment of the grid; a tap between two of them still counts once."""
    a = np.zeros(len(g), bool)
    for d, u in presses:
        i, j = np.searchsorted(g, d), np.searchsorted(g, u, "right")
        a[i:max(j, i + 1)] = True
    return a


# ---- all of them ------------------------------------------------------------------------------------------------------------
def measure(events, f: Facts, looks=None, keys=(), lines=None) -> dict:
    """`looks`, `keys`: a Track's (None: the figures that need them are None). `lines`: the bot's own log, [(when, text)]; None: another player."""
    end = next((e.t for e in events if e.what == "death" and e.t <= f.seconds), f.seconds)
    cuts = rests(keys, end) if looks is not None else []
    clock, h = Clock(cuts), (end - sum(b - a for a, b in cuts)) / 3600
    n, of, out = counted(events, end), grounds(f.map), dict.fromkeys(FIGURES)
    if h <= 0:
        return {"hours": 0.0, "rests": len(cuts), "figures": out, "by": {}}
    ev = defaultdict(list)
    for e in events:
        if e.t <= end:
            ev[e.what].append(e)
    casts = {e.cast: e for e in ev["cast"]}
    kill, each = lambda v: v / n.kills if n.kills else None, lambda v: 100 * v / n.casts if n.casts else None        # noqa: E731
    out.update({"kills an hour": n.kills / h, "EXP an hour": n.exp / h, "hours to the next level": (R.exp_to_next(f.level) - f.into) / (n.exp / h) if n.exp and f.level < R.LEVEL_MOST else None,
                "casts a kill": kill(n.threw), "casts that hit nothing, %": each(n.dry), "casts that are a punch, %": each(n.punches), "damage a cast": n.damage / n.casts if n.casts else None,
                "stars an hour": n.stars / h, "touches a kill": kill(n.touches), "hits a minute": n.hits / h / 60, "HP lost an hour": n.lost / h, "HP given back an hour": n.back / h,
                "MP of the casts an hour": n.threw * f.cost / h, "potions an hour": sum(n.drunk.values()) / h, "deaths": n.deaths,
                "spawn capacity used, %": 100 * n.kills / (f.fill * h * 3600 / f.round_s) if f.fill else None,
                "failed moves in 10 minutes": None if lines is None else sum(bool(re.search(r"go: .*planned again", s)) for t, s in lines if t <= end) / h / 6})
    by = defaultdict(Counter)
    for e in ev["kill"]:
        g = of.get(casts[e.cast].node)
        for name, k in (("kind", kind_name(e.kind)), ("floor", g.name if g else str(casts[e.cast].node))):
            by[f"kills an hour, by {name}"][k] += 1 / h
            by[f"EXP an hour, by {name}"][k] += e.exp / h
    for role, v in n.drunk.items():
        by["potions an hour, by item"][f.potions.get(role, role)] += v / h
    by["a buff's share of the time, %"] = {k: 100 * v / h / 3600 for k, v in _buffs(ev["buff"], f.always, end, clock).items()}
    if looks:
        out.update(_tracked(ev, [q for q in looks if q.t <= end and not clock.out(q.t)], [k for k in keys if k[0] <= end], clock, of, end, h * 60, casts))
        out["px a kill"] = kill(out["px a kill"])
    return {"hours": h, "rests": len(cuts), "figures": out, "by": {k: dict(v) for k, v in by.items() if v}}


def _buffs(events, always, end: float, clock) -> dict:
    """{buff: the seconds of hunting time it ran}"""
    on, out = {}, Counter({b: clock(end) for b in always})
    for e in events:
        if e.until is not None:
            on.setdefault(e.name, clock(e.t))
        elif e.name in on:
            out[e.name] += clock(e.t) - on.pop(e.name)
    for name, t in on.items():
        out[name] += clock(end) - t
    return out


def _tracked(ev, looks, keys, clock, of, end: float, minutes: float, casts) -> dict:
    t, x, y = (np.array([clock(q.t) if k == 0 else q[k] for q in looks], float) for k in range(3))
    place, reach, gd = np.array([q.place for q in looks]), np.array([q.reach for q in looks], bool), [of.get(q.node) if q.place == "s" else None for q in looks]
    step = np.hypot(np.diff(x), np.diff(y))
    out = {"px a kill": float(step.sum()), "mobs alive": float(np.mean([q.alive for q in looks])), "mobs in view": float(np.mean([q.view for q in looks]))}
    # ---- the time
    jumps, chords, busy = [k[0] for k in keys if k[1] == "jump" and k[2]], [], [(e.t, e.until) for e in ev["act"] if not e.cast]
    for e in ev["cast"]:
        j = bisect.bisect_right(jumps, e.t) - 1
        chords.append(jumps[j] if j >= 0 and e.t - jumps[j] <= CHORD_S else e.t)
    lands = ev["landing"]
    for e in ev["touch"]:
        if e.hit:
            q = next((q for q in lands[bisect.bisect_right(lands, e.t, key=lambda q: q.t):] if q.after == "thrown"), None)
            if q is not None and q.t - e.t <= THROWN_S:
                busy.append((e.t, q.t))
    nodes = [q.node if g is None else -1 - g.id for q, g in zip(looks, gd)]
    out.update({f"{k}, %" + (" of the time" if k == "shooting" else ""): 100 * v for k, v in
                shares(t, x, place, nodes, [clock(c) for c in chords], [clock(e.t + e.swing) for e in ev["cast"]], [(clock(a), clock(b)) for a, b in busy]).items()})
    # ---- on the exam's grid
    g = np.arange(t[0], t[-1], GRID_S)
    if len(g) < 5:
        return out
    i = np.searchsorted(t, g + 1e-9, "right") - 1
    gx, gp, kills_at = x[i], place[i], [clock(casts[e.cast].t) for e in ev["kill"]]
    out.update(floors(visits(g, gp, [gd[k] for k in i]), kills_at, minutes))
    left, right, up, down = (_down(g, [(clock(a), clock(b)) for a, b in held(keys, r.__eq__, end)]) for r in WALKS)
    last = np.array(last_kills(g, gp, right.astype(int) - left.astype(int), up | down, reach[i], kills_at), float).reshape(-1, 2)
    if len(last):
        out["already walking at the last kill"], out["still there 1 s after it"] = float(np.mean(last[:, 0] == 0)), float(np.mean(last[:, 1] > 1))
    v = np.full(len(g), 99.0)
    v[2:-2] = np.abs(gx[4:] - gx[:-4]) / (4 * GRID_S)
    near = np.zeros(len(g), bool)
    for e in ev["cast"]:
        near[np.searchsorted(g, clock(e.t)):np.searchsorted(g, clock(e.t) + 0.8, "right")] = True
    out["pauses a minute"] = sum(PAUSE_S[0] - 1e-9 <= (b - a) * GRID_S <= PAUSE_S[1] + 1e-9 for a, b in runs_of((gp == "s") & (v < 20) & ~near)) / minutes
    return out


__all__ = ["FIGURES", "Track", "Look", "Facts", "Counts", "facts", "counted", "measure", "rests", "grounds"]
