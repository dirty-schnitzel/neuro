"""W: THE SAME WORLD COMPILED (numba): how much faster is it, one world and many at once? A port of tools/sim/w_world.py and of neuro/nav/body.py to flat records, every rule of
theirs kept; its own random numbers (a stream a world). A prototype for the number, not the engine. numba is NOT in the project's venv; this runs in
F:/dev/maple-corpus/work/simulator-plan/w/venv (numpy + numba only) from arrays the project's Python writes first.

    <project python> tools/sim/w_fast.py export                 -> w/fast_CELL.npz (map, kinds, rules, the brain's tape, the paths of nav/body.py to check against)
    <w/venv python>  tools/sim/w_fast.py check                  the body against nav/body.py on the same keys; the world against w_world.py's numbers
    <w/venv python>  tools/sim/w_fast.py speed [--reps 7] [--pin] [--threads 4]     -> w/fast.json
"""
import argparse
import ctypes
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\w")
CELLS = ("HHG2", "L1", "AT4")
KEYS = ("left", "right", "up", "down", "jump", "attack", "hp", "mp")
INF = math.inf


# ---------------------------------------------------------------------------------------------------- the project's side
def export():
    sys.path[:0] = [str(ROOT / "tools" / "sim")]
    from b_speed import CELLS as WHO
    from w_world import Body, KeyLog, STAND, Setup
    import random
    setup = lambda cell: Setup(WHO[cell][0], WHO[cell][1]["map_id"], WHO[cell][1].get("active", ()))                       # noqa: E731
    for cell in CELLS:
        s = setup(cell)
        m, c, g = s.map, s.map.cfg, s.map
        ids = list(m.floors)
        at = {n: i for i, n in enumerate(ids)}
        F = [m.floors[i] for i in ids]
        lo = np.cumsum([0] + [len(f.xs) for f in F])
        d = dict(ids=np.array(ids), seg=lo, xs=np.concatenate([f.xs for f in F]).astype(float), ys=np.concatenate([f.ys for f in F]).astype(float),
                 slope=np.concatenate([list(f.slope) + [0.0] for f in F]).astype(float), forbid=np.concatenate([list(f.forbid) + [False] for f in F]).astype(bool),
                 fl=np.array([[f.left, f.right, f.open_left, f.open_right, f.high, f.low] for f in F], float),
                 ropes=np.array([[r.x, r.top, r.bottom, at.get(r.node, -1)] for r in m.ropes], float).reshape(-1, 4), walls=np.array(m.walls, float).reshape(-1, 4),
                 sides=np.array([m.left, m.right, m._x0]), cells=np.cumsum([0] + [len(q) for q in m._cells]), cell=np.array([at[f.id] for q in m._cells for f in q], np.int64),
                 motion=np.array(s.motion, float), rules=np.array([getattr(c, k) for k in RULES], float),
                 points=np.array([[x, y, sorted(s.kinds).index(k), at[n]] for x, y, k, n in s.points], float),
                 kinds=np.array([[q.v, q.left, q.top, q.right, q.fly, q.exp, q.hurt] for _, q in sorted(s.kinds.items())], float),
                 blows=np.array([[v for p in (q.blows + [q.blows[-1]] * 8)[:8] for v in p] for _, q in sorted(s.kinds.items())], float),
                 walk=np.array(s.legs["walk"], float), stand=np.array(s.legs["stand"], float),
                 misc=np.array([s.stand_after, s.stand_edge, s.cost, s.holds, s.swing, s.lag, s.mp_lag, *s.flight, *s.band, *(s.lip or (0, 0, INF)), at[s.start], s.capacity], float))
        # keys to check the body with: the brain's own, and wild ones from many places
        paths, r = [], random.Random(3)
        for k in range(60):
            log, b = KeyLog(), None
            b = Body(m, log, s.motion, s.lag)
            f = m.floors[r.choice(ids)]
            x = r.uniform(f.left, f.right)
            b.put(STAND, x, f.y(x), node=f.id)
            start, ev, tr, t, down, hold = [x, f.y(x), at[f.id]], [], [], 0.0, set(), []
            for i in range(1, 60 * 60 + 1):
                for q in KEYS[:5]:
                    if r.random() < (0.05 if q in down else 0.02 if q != "jump" else 0.04):
                        log.key(t, q, q not in down)
                        ev.append([t, KEYS.index(q), q not in down])
                        down ^= {q}
                if r.random() < 0.01 and (not hold or hold[-1][1] < t):
                    log.hold(t, t + s.swing)
                    hold.append([t, t + s.swing])
                t = i / 60
                b.run(t)
                tr.append([b.x, b.y, b.vx, b.vy, b.mode, at[b.node] if b.mode == STAND else b.node])
                if b.y > 5000:
                    break
            paths.append((start, ev, hold, tr))
        d["start"] = np.array([p[0] for p in paths], float)
        for q, i in (("ev", 1), ("hold", 2), ("tr", 3)):
            d[q] = np.concatenate([np.array(p[i], float).reshape(-1, (3, 2, 6)[i - 1]) for p in paths])
            d[q + "_n"] = np.cumsum([0] + [len(p[i]) for p in paths])
        for name, p in [("new", OUT / "tapes" / f"new_{cell}_w16.json")] + [(f"tape{i}", OUT / "tapes" / f"{cell}_{i}.json") for i in range(1, 41) if (OUT / "tapes" / f"{cell}_{i}.json").exists()]:
            d["keys_" + name] = np.array([[t, KEYS.index(k.split(":")[0]), v] for t, k, v in json.loads(p.read_text(encoding="utf-8"))["keys"] if k.split(":")[0] in KEYS], float)
        np.savez(OUT / f"fast_{cell}.npz", **d)
        print(cell, len(F), "floors", len(m.ropes), "ropes", len(m.walls), "walls", len(s.points), "points", sum(len(p[3]) for p in paths), "body looks")


RULES = ("walk_force", "walk_drag", "fall_cap", "kick", "kick_s", "land_keep", "rejump_s", "swing_late_s", "drop_hop_px", "drop_deep_px", "same_px", "rope_ahead_px", "rope_behind_px",
         "rope_ground_px", "rope_hand_px", "rope_low_px", "rope_up_px", "rope_pull", "rope_top_s", "rope_stand_s", "leap_side", "leap_up", "throw_px_s", "throw_up_px", "throw_held", "step_s")
if len(sys.argv) > 1 and sys.argv[1] == "export":
    export()
    sys.exit()

from collections import namedtuple  # noqa: E402

import numba as nb  # noqa: E402

Rul = namedtuple("Rul", RULES)
Map = namedtuple("Map", "seg xs ys slope forbid fl ropes walls sides cells cell walk_v climb jump_v grav R points kinds blows walk stand stand_after stand_edge cost holds swing lag mp_lag "
                        "fl0 fl1 x0 x1 up half widen hand theta higher start")
MOBS, TODO, EV, HOLDS = 56, 24, 48, 4
F8, I4 = np.float64, np.int32
Mob = np.dtype([(k, F8) for k in ("x", "t", "s", "nt", "leg", "come", "home", "hy", "held", "back", "lo", "hi")] + [(k, I4) for k in ("on", "id", "kind", "f", "ph", "way", "hits", "left")])
Due = np.dtype([("t", F8), ("tc", F8), ("what", I4), ("a", I4), ("n", I4), ("i", I4)])
World = np.dtype([(k, F8) for k in ("t", "x", "y", "vx", "vy", "bt", "kt", "tout", "swing_until", "safe", "next_round", "full_at", "exp", "hp", "mp")]
                 + [("held", F8, (5,)), ("ev_t", F8, (EV,)), ("ev_k", I4, (EV,)), ("ev_d", I4, (EV,)), ("ha", F8, (HOLDS,)), ("hb", F8, (HOLDS,))]
                 + [(k, I4) for k in ("mode", "node", "through", "wall", "nev", "tev", "nh", "floor", "facing", "last_walk", "down", "g", "cap", "live", "next_id", "deaths", "waiting", "n",
                                      "kills", "casts", "found", "touches", "hits", "births", "fell", "pad")]
                 + [("rng", np.uint64), ("mobs", Mob, (MOBS,)), ("todo", Due, (TODO,))])
STAND, AIR, ROPE = 0, 1, 3
SLIDE, HELD, COME, WALK, FLY, DYING = range(6)
L, R_, U, D, J, A, HPK, MPK = range(8)
EPS, OUTP, CELL = 1e-9, 1e-6, 64.0
jit = nb.njit(cache=True, error_model="numpy")


@jit
def rnd(w):
    w["rng"] = w["rng"] + np.uint64(0x9E3779B97F4A7C15)
    z = w["rng"]
    z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    return ((z ^ (z >> np.uint64(31))) >> np.uint64(11)) * (1.0 / 9007199254740992.0)


# ---- the body (neuro/nav/body.py)
@jit
def piece(m, f, x, way):
    a, b = m.seg[f], m.seg[f + 1] - 2
    k = a
    if way >= 0:
        while k < b and m.xs[k + 1] <= x:
            k += 1
    else:
        while k < b and m.xs[k + 1] < x:
            k += 1
    return k


@jit
def fy(m, f, x):
    x = min(max(x, m.fl[f, 0]), m.fl[f, 1])
    k = piece(m, f, x, 1)
    return m.ys[k] + m.slope[k] * (x - m.xs[k])


@jit
def swing_at(w, t):
    b = -INF
    for i in range(HOLDS):
        if w["ha"][i] <= t < w["hb"][i]:
            b = max(b, w["hb"][i])
    return b


@jit
def next_change(w, t):
    out = INF
    n = w["nev"]
    for q in range(max(w["tev"], n - EV), n):
        if w["ev_t"][q % EV] > t:
            out = w["ev_t"][q % EV]
            break
    for i in range(HOLDS):
        if w["ha"][i] > t:
            out = min(out, w["ha"][i])
    s = swing_at(w, t)
    return min(out, s) if s > -INF else out


@jit
def side_at(w, t):
    out = 0
    for k in (L, R_):
        on, n = w["held"][k] > -INF, w["nev"]
        for q in range(n - 1, max(0, n - EV) - 1, -1):
            if w["ev_k"][q % EV] == k and w["ev_t"][q % EV] <= t:
                on = w["ev_d"][q % EV] == 1
                break
        out += (1 if k == R_ else -1) * on
    return out


@jit
def side(w):
    return (w["held"][R_] > -INF) * 1 - (w["held"][L] > -INF) * 1


@jit
def fly(m, w, vx, vy):
    if w["mode"] == STAND:
        f = m.fl[w["node"]]
        w["wall"] = 1 if w["x"] >= f[1] and not f[3] else -1 if w["x"] <= f[0] and not f[2] else 0
    elif w["mode"] == ROPE:
        w["wall"] = 0
    w["mode"], w["vx"], w["vy"], w["node"], w["through"] = AIR, vx, vy, -1, -1


@jit
def take_off(m, w, sd):
    v, k = w["vx"], m.walk_v
    fly(m, w, max(-k, min(k, v + m.R.kick * k * sd)) if sd else v, -m.jump_v)


@jit
def over(m, a, b):
    i, j, n = int(np.floor((a - m.sides[2]) / CELL)), int(np.floor((b - m.sides[2]) / CELL)), len(m.cells) - 1
    return max(i, 0), min(j, n - 1)


@jit
def below(m, w):
    i, j = over(m, w["x"], w["x"])
    if i > j:
        return False
    for q in range(m.cells[i], m.cells[i + 1]):
        f = m.cell[q]
        if f != w["node"] and m.fl[f, 0] <= w["x"] <= m.fl[f, 1] and w["y"] + 4 < fy(m, f, w["x"]) <= w["y"] + m.R.drop_deep_px:
            return True
    return False


@jit
def press(m, w, t):
    c = m.R
    if w["mode"] == AIR:
        return
    sd = side_at(w, t + c.kick_s)
    if w["mode"] == ROPE:
        if sd and not w["held"][D] > -INF:
            fly(m, w, sd * c.leap_side * m.walk_v, -c.leap_up * m.jump_v)
        return
    end = swing_at(w, t)
    if (end > -INF and end - t > c.swing_late_s) or w["bt"] - w["tout"] <= c.rope_top_s:
        return
    if not w["held"][D] > -INF:
        take_off(m, w, sd)
    elif not m.forbid[piece(m, w["node"], w["x"], 1)] and below(m, w):
        node = w["node"]
        fly(m, w, 0.0, -math.sqrt(2 * m.grav * c.drop_hop_px))
        w["through"] = node


@jit
def take_keys(m, w):
    due = w["bt"] - m.lag + EPS
    while w["tev"] < w["nev"] and w["ev_t"][w["tev"] % EV] <= due:
        q = w["tev"] % EV
        t, k = w["ev_t"][q], w["ev_k"][q]
        w["tev"] += 1
        if w["ev_d"][q]:
            if not w["held"][k] > -INF:
                w["held"][k] = t
            if k == J:
                press(m, w, t)
        else:
            w["held"][k] = -INF
    w["kt"] = max(w["kt"], due)


@jit
def catch(m, w, i, vy):
    w["mode"], w["node"], w["vx"], w["vy"], w["wall"], w["through"] = ROPE, -1 - i, 0.0, vy, 0, -1
    w["y"] = max(w["y"], m.ropes[i, 1] + 1.0)


@jit
def ground(m, w, h):
    c, f, fl = m.R, w["node"], m.fl[w["node"]]
    held = w["held"]
    pinned = swing_at(w, w["kt"]) > -INF
    if not pinned and (held[U] > -INF or held[D] > -INF):
        up = held[U] > -INF
        for i in range(len(m.ropes)):
            r = m.ropes[i]
            if abs(r[0] - w["x"]) <= c.rope_ground_px:
                y = w["y"] - c.rope_up_px if up else w["y"] + c.rope_hand_px
                if r[1] <= y <= r[2] and not (up and w["y"] <= r[1] + 6):
                    catch(m, w, i, 0.0)
                    return 0.0
    d = 0 if pinned else side(w)
    still = w["tout"] + c.rope_stand_s - w["bt"]
    if still > EPS:
        d, h = 0, min(h, still)
    v, wk = w["vx"], m.walk_v
    if d and v * d < 0:
        a, limit = d * c.walk_force, 0.0
    elif d and v * d < wk:
        a, limit = d * c.walk_force, d * wk
    elif d and v * d > wk:
        a, limit = -d * c.walk_drag, d * wk
    elif d:
        a, limit = 0.0, v
    elif v:
        a, limit = -math.copysign(c.walk_drag, v), 0.0
    else:
        return h
    if a and (limit - v) / a <= h:
        h, v1 = (limit - v) / a, limit
    else:
        v1 = v + a * h
    s = (v + v1) / 2 * h
    z = s if s else v if v else a
    way = 1 if z > 0 else -1
    end, is_open = (fl[1], fl[3]) if way > 0 else (fl[0], fl[2])
    if w["x"] == end:
        x, y = end + way * OUTP, w["y"]
        best, bd = -1, INF
        i, j = over(m, x, x)
        if i <= j:
            for q in range(m.cells[i], m.cells[i + 1]):
                g = m.cell[q]
                if g != f and m.fl[g, 0] <= x <= m.fl[g, 1] and abs(fy(m, g, x) - y) < bd:
                    best, bd = g, abs(fy(m, g, x) - y)
        if best >= 0 and bd <= c.same_px:
            w["node"], w["x"] = best, x
            w["y"] = fy(m, best, x)
            return 0.0
        if not is_open:
            w["vx"] = 0.0
            return h
        fly(m, w, w["vx"], 0.0)
        w["x"] = x
        return 0.0
    k = piece(m, f, w["x"], way)
    level = 1.0 / math.hypot(1.0, m.slope[k])
    corner = m.xs[k + 1] if way > 0 else m.xs[k]
    room = abs(corner - w["x"]) / level
    if abs(s) >= room:
        q = math.sqrt(max(0.0, v * v + 2 * a * way * room))
        h = min(h, 2 * room / (abs(v) + q)) if abs(v) + q else h
        w["x"], w["vx"], w["y"] = corner, way * q, fy(m, f, corner)
        return h
    w["x"] += s * level
    w["vx"] = v1
    w["y"] = m.ys[k] + m.slope[k] * (w["x"] - m.xs[k])
    return h


@jit
def rope(m, w, h):
    c, r = m.R, m.ropes[-1 - w["node"]]
    dx = r[0] - w["x"]
    if dx:
        t = abs(dx) / c.rope_pull
        w["y"] += w["vy"] * min(h, t)
        if t <= h:
            w["x"], w["vy"] = r[0], 0.0
            return t
        w["x"] += math.copysign(c.rope_pull * h, dx)
        return h
    v = 0 if swing_at(w, w["kt"]) > -INF else (w["held"][D] > -INF) * 1 - (w["held"][U] > -INF) * 1
    w["vy"] = v * m.climb
    if w["y"] > r[2] and v <= 0:
        t = (w["y"] - r[2]) / c.rope_pull
        w["y"] = r[2] if t <= h else w["y"] - c.rope_pull * h
        return min(t, h)
    if not v:
        return h
    end = r[1] if v < 0 else r[2] + 1.0
    t = max(0.0, (end - w["y"]) / w["vy"])
    if t > h:
        w["y"] += w["vy"] * h
        return h
    w["y"] = end
    if v > 0:
        fly(m, w, 0.0, 0.0)
    elif r[3] >= 0:
        w["mode"], w["node"], w["vx"], w["vy"], w["tout"] = STAND, int(r[3]), 0.0, 0.0, w["bt"] + t
        w["y"] = fy(m, w["node"], w["x"])
    else:
        return h
    return t


@jit
def root(a, b, c):
    if a <= 0:
        return -c / b if b > 0 else INF
    q = b * b - 4 * a * c
    if q < 0:
        return INF
    s = math.sqrt(q)
    return (-b + s) / (2 * a) if b <= 0 else -2 * c / (b + s)


@jit
def wall_ahead(m, w, h, a):
    v = w["vx"]
    if not v:
        return INF, 0.0
    way, out, ox = 1 if v > 0 else -1, INF, 0.0
    x, y, vy = w["x"], w["y"], w["vy"]
    sd = m.sides[1] if v > 0 else m.sides[0]
    if (sd - x) * way <= 0:
        return 0.0, x
    if (sd - x) / v <= h:
        out, ox = (sd - x) / v, sd
    x1 = x + v * h
    lo, hi = min(x, x1), max(x, x1)
    for i in range(len(m.walls)):
        q = m.walls[i]
        if q[0] < lo:
            continue
        if q[0] > hi:
            break
        if q[0] == x and way != (w["wall"] if w["wall"] else q[3]):
            continue
        t = (q[0] - x) / v
        if q[1] < y + vy * t + a * t * t / 2 <= q[2] and t < out:
            out, ox = t, q[0]
    return out, ox


@jit
def land_ahead(m, w, h, a):
    x, y, vx, vy = w["x"], w["y"], w["vx"], w["vy"]
    x1, y1 = x + vx * h, y + vy * h + a * h * h / 2
    lo, hi, up, down = min(x, x1), max(x, x1), min(y, y1), max(y, y1)
    best, bf = INF, -1
    i, j = over(m, lo, hi)
    for cl in range(i, j + 1):
        for q in range(m.cells[cl], m.cells[cl + 1]):
            f = m.cell[q]
            fl = m.fl[f]
            if fl[4] > down or fl[5] < up or f == w["through"] or fl[1] < lo or fl[0] > hi:
                continue
            if w["wall"] and x == (fl[0] if w["wall"] > 0 else fl[1]):
                continue
            k0 = piece(m, f, lo if vx else x, 1)
            k1 = piece(m, f, hi, -1) if vx else k0
            for k in range(k0, k1 + 1):
                p, s = m.xs[k], m.slope[k]
                t0, t1 = -INF, INF
                if vx:
                    t0, t1 = (p - x) / vx, (m.xs[k + 1] - x) / vx
                    if vx < 0:
                        t0, t1 = t1, t0
                t = root(a / 2, vy - s * vx, y - m.ys[k] - s * (x - p))
                if max(t0, 0.0) - 1e-6 <= t <= min(t1, h) + EPS and t < best:
                    best, bf = max(t, 0.0), f
    return best, bf


@jit
def rope_ahead(m, w, h, a):
    c, held = m.R, w["held"]
    up, down = held[U] > -INF, held[D] > -INF
    if w["vy"] < 0 or not (up or down) or (w["through"] >= 0 and down) or swing_at(w, w["kt"]) > -INF:
        return INF, 0
    x, y, vx, vy = w["x"], w["y"], w["vx"], w["vy"]
    best, bi = INF, 0
    for i in range(len(m.ropes)):
        r = m.ropes[i]
        ahead = (r[0] - x) * (1 if vx >= 0 else -1)
        if ahead < -25.0 or ahead - abs(vx) * h > c.rope_ahead_px or (not vx and -ahead > c.rope_ahead_px):
            continue
        hi, lo = (r[1] + c.rope_hand_px, r[2] + c.rope_low_px) if up else (r[1] - c.rope_hand_px, r[2] - c.rope_hand_px)
        if y > lo:
            continue
        t = 0.0 if y >= hi else root(a / 2, vy, y - hi)
        if vx:
            t = max(t, (ahead - c.rope_ahead_px) / abs(vx))
        if t > h or y + vy * t + a * t * t / 2 > lo + EPS:
            continue
        if (abs(vx) * t - ahead if vx else 0.0) > c.rope_behind_px + EPS:
            continue
        if t < best:
            best, bi = t, i
    return best, bi


@jit
def air(m, w, h):
    g, cap, vy0 = m.grav, m.R.fall_cap, w["vy"]
    a, vy1, fixed = g, 0.0, False
    if vy0 < 0 and -vy0 / g <= h:
        h, vy1, fixed = -vy0 / g, 0.0, True
    elif vy0 >= cap:
        a = 0.0
    elif (cap - vy0) / g <= h:
        h, vy1, fixed = (cap - vy0) / g, cap, True
    tw, wx = wall_ahead(m, w, h, a)
    tl, lf = land_ahead(m, w, h, a)
    tr, ri = rope_ahead(m, w, h, a)
    what = 0
    if tw <= h:
        h, what, fixed = tw, 1, False
    if tl <= h:
        h, what, fixed = tl, 2, False
    if tr <= h:
        h, what, fixed = tr, 3, False
    w["x"] += w["vx"] * h
    w["y"] += vy0 * h + a * h * h / 2
    w["vy"] = vy1 if fixed else vy0 + a * h
    if w["wall"] and w["vx"] * w["wall"] < 0:
        w["wall"] = 0
    if what == 1:
        w["x"], w["wall"], w["vx"] = wx, 1 if w["vx"] > 0 else -1, 0.0
    elif what == 2:
        w["mode"], w["node"], w["through"], w["wall"] = STAND, lf, -1, 0
        w["vx"], w["vy"], w["y"] = w["vx"] * m.R.land_keep, 0.0, fy(m, lf, w["x"])
        dj = w["held"][J]
        if dj > -INF and w["kt"] - dj >= m.R.rejump_s and not swing_at(w, w["kt"]) > -INF and not w["held"][D] > -INF:
            take_off(m, w, side(w))
    elif what == 3:
        catch(m, w, ri, w["vy"])
    return h


@jit
def body_run(m, w, until):
    idle = 0
    while True:
        take_keys(m, w)
        left = until - w["bt"]
        if left <= EPS:
            w["bt"] = max(w["bt"], until)
            return
        nx = max(next_change(w, w["kt"]) + m.lag - w["bt"], 0.0)
        h = min(left, m.R.step_s, nx if nx else left)
        md = w["mode"]
        used = ground(m, w, h) if md == STAND else rope(m, w, h) if md == ROPE else air(m, w, h)
        idle = 0 if used > 0 else idle + 1
        w["bt"] += used if idle < 50 else min(h, 1e-4)


@jit
def throw(m, w, sd):
    if w["mode"] != ROPE:
        against = w["held"][L if sd > 0 else R_] > -INF
        fly(m, w, sd * m.R.throw_px_s * (m.R.throw_held if against else 1.0), -math.sqrt(2 * m.grav * m.R.throw_up_px))


# ---- the mobs
@jit
def leg(m, w, b, t, way):
    tab = m.walk if way else m.stand
    u, n = rnd(w), tab.shape[1]
    i = 0
    while i < n - 1 and -tab[0, i] > u:
        i += 1
    b["way"], b["leg"] = way, t + tab[1, i]
    go(m, b, t)


@jit
def go(m, b, t):
    b["ph"], b["t"], b["s"] = WALK, t, b["way"] * m.kinds[b["kind"], 0]
    s = b["s"]
    b["nt"] = min(b["leg"], t + (b["hi"] - b["x"]) / s if s > 0 else t + (b["lo"] - b["x"]) / s) if s else b["leg"]


@jit
def at(m, w, b, t):
    while b["nt"] <= t:
        te = b["nt"]
        b["x"] = min(max(b["x"] + b["s"] * (te - b["t"]), b["lo"]), b["hi"])
        b["t"] = te
        ph = b["ph"]
        if ph == WALK:
            if b["way"] == 9:
                leg(m, w, b, te, int(rnd(w) * 3) - 1)
            elif te < b["leg"]:
                leg(m, w, b, te, 0 if rnd(w) < m.stand_edge else -1 if b["way"] > 0 else 1)
            elif b["way"] == 0:
                leg(m, w, b, te, 1 if rnd(w) < 0.5 else -1)
            else:
                leg(m, w, b, te, 0 if rnd(w) < m.stand_after else -b["way"])
        elif ph == FLY:
            b["s"] = (int(rnd(w) * 3) - 1) * m.kinds[b["kind"], 0]
            b["leg"] = b["nt"] = te + 0.6 + 2.4 * rnd(w)
        elif ph == SLIDE:
            b["ph"], b["s"], b["nt"] = HELD, 0.0, te + 0.42
        elif ph == HELD:
            if m.kinds[b["kind"], 4]:
                b["ph"], b["nt"], b["s"] = FLY, max(b["leg"], te), b["back"]
            elif te < b["come"]:
                b["ph"], b["nt"] = COME, b["come"]
                d = w["x"] - b["x"]
                b["s"] = m.kinds[b["kind"], 0] * (1 if d > 0 else -1)
            elif b["way"] != 9 and b["leg"] > te:
                go(m, b, te)
            else:
                b["ph"], b["s"], b["nt"], b["leg"] = WALK, 0.0, te, min(b["leg"], te)
        elif ph == COME:
            b["ph"], b["way"], b["leg"], b["nt"] = WALK, 1 if b["s"] > 0 else -1, te, te
    return min(max(b["x"] + b["s"] * (t - b["t"]), b["lo"]), b["hi"])


@jit
def my(m, b, x, t):
    if m.kinds[b["kind"], 4]:
        return b["held"] if b["ph"] == HELD or b["ph"] == DYING else b["hy"] + 30 * math.sin(t + b["id"])
    return fy(m, b["f"], x)


@jit
def new_round(m, w, t):
    n = len(m.points)
    order = np.arange(n)
    for i in range(n - 1, 0, -1):
        j = int(rnd(w) * (i + 1))
        order[i], order[j] = order[j], order[i]
    for i in order:
        if w["live"] >= w["cap"]:
            break
        x, y, kind, f = m.points[i]
        kind, f = int(kind), int(f)
        slot, taken = -1, False
        for q in range(MOBS):
            b = w["mobs"][q]
            if not b["on"]:
                slot = q if slot < 0 else slot
                continue
            if b["kind"] == kind:
                bx = at(m, w, b, t)
                if abs(bx - x) <= 100 and abs(my(m, b, bx, t) - y) <= 100:
                    taken = True
                    break
        if taken:
            continue
        if slot < 0:
            break
        b, k = w["mobs"][slot], m.kinds[kind]
        u, z = rnd(w), 0
        while z < 7 and u >= m.blows[kind, 2 * z]:
            z += 1
        b["on"], b["id"], b["kind"], b["f"], b["hits"] = 1, w["next_id"], kind, f, int(m.blows[kind, 2 * z + 1])
        b["left"] = b["hits"]
        lo, hi = m.fl[f, 0], m.fl[f, 1]
        if k[4]:
            b["lo"], b["hi"] = x - 150, x + 150
        elif hi - lo > 60:
            b["lo"], b["hi"] = lo + 20, hi - 20
        else:
            b["lo"] = b["hi"] = (lo + hi) / 2
        b["x"], b["t"], b["s"], b["nt"], b["home"], b["hy"] = min(max(x, b["lo"]), b["hi"]), t, 0.0, t, x, y
        b["ph"], b["way"], b["leg"], b["come"], b["back"] = FLY if k[4] else WALK, 9, 0.0, 0.0, 0.0
        w["live"] += 1
        w["next_id"] += 1
        w["births"] += 1
    w["deaths"] = 0


@jit
def later(w, t, what, a, tc):
    for i in range(TODO):
        q = w["todo"][i]
        if q["what"] < 0:
            w["n"] += 1
            q["t"], q["what"], q["a"], q["tc"], q["n"] = t, what, a, tc, w["n"]
            return


@jit
def cast(m, w, t, held):
    w["swing_until"] = t + m.swing
    q = w["nh"] % HOLDS
    w["ha"][q], w["hb"][q] = t, t + m.swing
    w["nh"] += 1
    if w["mp"] < m.cost:
        return
    w["casts"] += 1
    later(w, t + (0.0 if held else m.lag), 0, w["facing"], t)
    later(w, t + m.mp_lag, 1, 0, t)


@jit
def lipped(m, w, b, x, y):
    if m.higher == INF or m.kinds[b["kind"], 4]:
        return False
    f = w["floor"]
    if fy(m, f, w["x"]) - y <= m.higher:
        return False
    ax, ay, bx, by = w["x"], w["y"] - m.hand, x, y + m.kinds[b["kind"], 2] / 2.0
    n = max(2, int(abs(bx - ax) / 2.0))
    for i in range(1, n):
        px = ax + (bx - ax) * i / n
        if m.fl[f, 0] <= px <= m.fl[f, 1] and ay + (by - ay) * i / n - fy(m, f, px) > m.theta:
            return True
    return False


@jit
def take(m, w, tc, facing):
    t, best, bd = w["t"], -1, INF
    for q in range(MOBS):
        b = w["mobs"][q]
        if not b["on"] or b["ph"] == DYING:
            continue
        x, k = at(m, w, b, t), m.kinds[b["kind"]]
        d = (x - w["x"]) * facing
        lo, hi = (d + k[1], d + k[3]) if facing > 0 else (d - k[3], d - k[1])
        if hi < m.x0 or lo > m.x1 or abs(d) >= bd:
            continue
        y = my(m, b, x, t)
        h, feet = m.half + m.widen * (min(hi, m.x1) - m.x0), y - w["y"]
        if feet + k[2] <= -m.up + h and feet >= -m.up - h and not lipped(m, w, b, x, y):
            best, bd = q, abs(d)
    if best >= 0:
        w["found"] += 1
        later(w, tc + m.fl0 * m.swing + m.fl1 * bd, 2, best, float(w["mobs"][best]["id"]))


@jit
def land(m, w, q, ident):
    t, b = w["t"], w["mobs"][q]
    if not b["on"] or b["id"] != ident or b["ph"] == DYING or rnd(w) < 0.026:
        return
    x, k = at(m, w, b, t), m.kinds[b["kind"]]
    if k[4]:
        b["held"] = my(m, b, x, t)
    b["left"] -= 1
    b["x"], b["t"] = x, t
    if b["left"] <= 0:
        b["s"], b["nt"], b["ph"] = 0.0, INF, DYING
        w["kills"] += 1
        w["exp"] += k[5]
        w["live"] -= 1
        w["deaths"] += 1
        later(w, t + 0.78, 3, q, 0.0)
        if w["waiting"]:
            w["waiting"], w["next_round"] = 0, t + rnd(w)
        return
    if k[4]:
        b["back"] = b["s"] if b["ph"] == FLY else b["back"]
        b["s"], b["ph"], b["nt"] = 0.0, HELD, t + 0.62
    else:
        b["s"], b["ph"], b["nt"] = (-1 if w["x"] > x else 1) * 95.0, SLIDE, t + 0.2
    if rnd(w) < 0.97:
        b["come"] = t + 0.62 + (0.7, 1.1, 1.6, 2.2, 3.0, 4.0)[int(rnd(w) * 6)]


@jit
def grid(m, w, t):
    """The mobs that come turn; a touch."""
    can, x, y = t >= w["safe"], w["x"], w["y"]
    for q in range(MOBS):
        b = w["mobs"][q]
        if not b["on"] or b["ph"] == DYING:
            continue
        bx = at(m, w, b, t) if b["nt"] <= t else min(max(b["x"] + b["s"] * (t - b["t"]), b["lo"]), b["hi"])
        d, k = x - bx, m.kinds[b["kind"]]
        if b["ph"] == COME and abs(d) > 60 and (d > 0) != (b["s"] > 0):
            b["x"], b["t"], b["s"] = bx, t, -b["s"]
        if can and k[1] <= d <= k[3] and -20 <= my(m, b, bx, t) - y <= -k[2]:
            can = False
            w["safe"] = t + 1.5
            w["touches"] += 1
            if rnd(w) < 0.24:
                w["hits"] += 1
                w["hp"] = max(0.0, w["hp"] - k[6])
                throw(m, w, 1 if x >= bx else -1)


@jit
def run(m, w, until):
    while w["t"] < until - 1e-12:
        g = w["g"] + 1
        gt = g / 60.0
        t = gt
        for i in range(TODO):
            if w["todo"][i]["what"] >= 0 and w["todo"][i]["t"] < t:
                t = w["todo"][i]["t"]
        if w["t"] < w["swing_until"] < t:
            t = w["swing_until"]
        t = min(t, w["next_round"], w["full_at"])
        on = t == gt
        if t > until:
            t, on = until, gt <= until
        t = max(t, w["t"])
        if w["t"] >= w["swing_until"]:
            r, l = w["down"] >> R_ & 1, w["down"] & 1
            if r != l:
                w["facing"] = 1 if r else -1
            elif r and w["mode"] == AIR:
                w["facing"] = w["last_walk"]
        body_run(m, w, t)
        if w["mode"] == STAND:
            w["floor"] = w["node"]
        elif w["y"] > 5000:
            w["fell"] = 1
            w["t"] = until
            return
        w["t"] = t
        if on:
            w["g"] = g
            grid(m, w, t)
        if (on or t == w["swing_until"]) and w["swing_until"] <= t and w["down"] >> A & 1 and m.holds and w["mode"] == STAND and w["swing_until"] > -INF:
            cast(m, w, w["swing_until"], True)
        while True:
            q, tq, nq = -1, INF, 0
            for i in range(TODO):
                x = w["todo"][i]
                if x["what"] >= 0 and x["t"] <= t and (x["t"] < tq or (x["t"] == tq and x["n"] < nq)):
                    q, tq, nq = i, x["t"], x["n"]
            if q < 0:
                break
            x = w["todo"][q]
            what, a, tc = x["what"], x["a"], x["tc"]
            x["what"] = -1
            if what == 0:
                take(m, w, tc, a)
            elif what == 1:
                w["mp"] -= m.cost
            elif what == 2:
                land(m, w, a, tc)
            elif what == 3:
                w["mobs"][a]["on"] = 0
            elif what == 4:
                w["hp"] = min(532.0, w["hp"] + 100)
            else:
                w["mp"] = min(422.0, w["mp"] + 200)
        if t >= w["full_at"]:
            w["full_at"] = INF
            if not w["deaths"] and w["live"] >= w["cap"]:
                w["waiting"], w["next_round"] = 1, INF
        if t >= w["next_round"]:
            new_round(m, w, t)
            w["next_round"], w["full_at"] = t + 7.083, t + 7.07


@jit
def log_key(w, t, k, down):
    q = w["nev"] % EV
    w["ev_t"][q], w["ev_k"][q], w["ev_d"][q] = t, k, down
    w["nev"] += 1


@jit
def key(m, w, t, k, down):
    run(m, w, t)
    t = w["t"]
    if k < 5:
        log_key(w, t, k, down)
    if not down:
        w["down"] &= ~(1 << k)
        return
    w["down"] |= 1 << k
    if k == L or k == R_:
        w["last_walk"] = 1 if k == R_ else -1
    elif k == A:
        if t >= w["swing_until"] and w["mode"] != ROPE:
            cast(m, w, t, False)
    elif k == HPK or k == MPK:
        later(w, t + 0.5, 4 if k == HPK else 5, 0, t)


@jit
def reset(m, w, seed, cap):
    for i in range(MOBS):
        w["mobs"][i]["on"] = 0
    for i in range(TODO):
        w["todo"][i]["what"] = -1
    f = m.start
    w["rng"] = np.uint64(seed) * np.uint64(0xD1342543DE82EF95) + np.uint64(1)
    w["t"], w["bt"], w["kt"], w["tout"], w["g"], w["nev"], w["tev"], w["nh"] = 0.0, 0.0, -INF, -INF, 0, 0, 0, 0
    w["held"][:] = -INF
    w["ha"][:] = INF
    w["hb"][:] = -INF
    w["mode"], w["node"], w["floor"], w["x"] = STAND, f, f, (m.fl[f, 0] + m.fl[f, 1]) / 2
    w["y"], w["vx"], w["vy"], w["through"], w["wall"] = fy(m, f, w["x"]), 0.0, 0.0, -1, 0
    w["swing_until"], w["safe"], w["next_round"], w["full_at"], w["hp"], w["mp"], w["exp"] = -INF, 0.0, 7.1, 7.07, 532.0, 422.0, 0.0
    w["facing"], w["last_walk"], w["down"], w["cap"], w["live"], w["next_id"], w["waiting"], w["n"] = 1, 1, 0, cap, 0, 1, 0, 0
    w["kills"], w["casts"], w["found"], w["touches"], w["hits"], w["births"], w["fell"] = 0, 0, 0, 0, 0, 0, 0
    new_round(m, w, 0.0)


@jit
def obs(m, w, o):
    """w_world.World.obs' numbers."""
    t, x, y, md = w["t"], w["x"], w["y"], w["mode"]
    o[0], o[1], o[2], o[3], o[4], o[5], o[6], o[7], o[8] = x, y, w["vx"], w["vy"], md == STAND, md == AIR, md == ROPE, w["node"], w["facing"]
    o[9], o[10], o[11], o[12], o[13], o[14], o[15] = w["hp"] / 532, w["mp"] / 422, max(0.0, w["swing_until"] - t), 0, 0, w["live"], t
    n = 0
    dd, ii, xx, yy = np.empty(MOBS), np.empty(MOBS, np.int64), np.empty(MOBS), np.empty(MOBS)
    for q in range(MOBS):
        b = w["mobs"][q]
        if b["on"] and b["ph"] != DYING:
            bx = at(m, w, b, t)
            by = my(m, b, bx, t)
            v = (bx - x) ** 2 + (by - y) ** 2
            j = n
            while j > 0 and dd[j - 1] > v:
                dd[j], ii[j], xx[j], yy[j] = dd[j - 1], ii[j - 1], xx[j - 1], yy[j - 1]
                j -= 1
            dd[j], ii[j], xx[j], yy[j] = v, q, bx, by
            n += 1
    n = min(n, 40)
    for j in range(n):
        b, p = w["mobs"][ii[j]], 16 + 8 * j
        o[p], o[p + 1], o[p + 2], o[p + 3], o[p + 4] = 1, xx[j] - x, yy[j] - y, b["f"], b["kind"]
        o[p + 5], o[p + 6], o[p + 7] = b["ph"] == SLIDE or b["ph"] == HELD, b["left"] / b["hits"], b["s"]
    o[16 + 8 * n:] = 0


@jit
def episode(m, W, i, K, seconds, seed, cap, O, look):
    """A whole tape inside compiled code."""
    w = W[i]
    reset(m, w, seed, cap)
    q, n = 0, int(seconds * 30)
    for s in range(1, n + 1):
        t = s / 30
        while q < len(K) and K[q, 0] <= t:
            key(m, w, K[q, 0], int(K[q, 1]), int(K[q, 2]))
            q += 1
        run(m, w, t)
        if look:
            obs(m, w, O[i])
    return n


@jit
def step1(m, W, i, t, down, O):
    """A training step of world i: the keys to be down from now on (bits, as KEYS), then 1/30 s, then the observation."""
    w = W[i]
    ch = w["down"] ^ down
    if ch:
        for up in (0, 1):
            for k in range(8):
                if ch >> k & 1 and (down >> k & 1) == up:
                    key(m, w, w["t"], k, up)
    run(m, w, t)
    obs(m, w, O[i])


@nb.njit(nogil=True, cache=True, error_model="numpy")
def step_all(m, W, t, down, O):
    for i in range(len(W)):
        step1(m, W, i, t, down[i], O)


def step_par(m, W, t, down, O):
    """The same on threads (numba's own prange refuses records: "gufunc" fails to build), a slice of the worlds each."""
    n = len(W) // THREADS[0]
    list(POOL[0].map(lambda i: step_all(m, W[i:i + n], t, down[i:i + n], O[i:i + n]), range(0, len(W), n)))


THREADS, POOL = [4], [None]


@jit
def body_path(m, W, st, ev, hold, n, out):
    w = W[0]
    reset(m, w, 1, 1)
    w["x"], w["y"], w["node"] = st[0], st[1], int(st[2])
    e = h = 0
    for i in range(n):
        t0 = i / 60
        while e < len(ev) and ev[e, 0] <= t0:
            log_key(w, ev[e, 0], int(ev[e, 1]), int(ev[e, 2]))
            e += 1
        if h < len(hold) and hold[h, 0] <= t0:
            q = w["nh"] % HOLDS
            w["ha"][q], w["hb"][q] = hold[h, 0], hold[h, 1]
            w["nh"] += 1
            h += 1
        body_run(m, w, (i + 1) / 60)
        out[i, 0], out[i, 1], out[i, 2], out[i, 3], out[i, 4], out[i, 5] = w["x"], w["y"], w["vx"], w["vy"], w["mode"], w["node"]


def load(cell):
    d = dict(np.load(OUT / f"fast_{cell}.npz"))
    q = d["misc"]
    f = lambda k: float(q[k])  # noqa: E731
    m = Map(d["seg"].astype(np.int64), d["xs"], d["ys"], d["slope"], d["forbid"], d["fl"], d["ropes"], d["walls"], d["sides"], d["cells"].astype(np.int64), d["cell"], *map(float, d["motion"]),
            Rul(*map(float, d["rules"])), d["points"], d["kinds"], d["blows"], d["walk"], d["stand"], *(f(i) for i in range(17)), int(q[17]))
    return m, d, 13 if cell == "HHG2" else int(q[18])


def check():
    for cell in CELLS:
        m, d, cap = load(cell)
        W, O = np.zeros(1, World), np.zeros((1, 336), np.float32)
        worst, off, n = 0.0, 0, 0
        for i in range(len(d["start"])):
            a, b = d["tr_n"][i:i + 2]
            tr, out = d["tr"][a:b], np.zeros((b - a, 6))
            body_path(m, W, d["start"][i], d["ev"][slice(*d["ev_n"][i:i + 2])], d["hold"][slice(*d["hold_n"][i:i + 2])], b - a, out)
            e = np.abs(out[:, :2] - tr[:, :2]).max(axis=1)
            bad = e > 0.01
            n += len(e)
            worst = max(worst, float(e[~bad].max(initial=0.0)))
            if bad.any():
                off += 1
                k = int(np.argmax(bad))
                print("   path", i, "parts at", round(k / 60, 2), "s", tr[max(0, k - 1):k + 1].round(2).tolist(), out[k].round(2).tolist())
        print(cell, "the body:", len(d["start"]), "paths,", n, "looks;", off, "paths part from nav/body.py; the rest within", worst, "px")
        with open(OUT / f"same_tape_{cell}_numba.jsonl", "w", encoding="utf-8") as f:
            for seed in (i for i in range(1, 41) if f"keys_tape{i}" in d):
                for k in range(2):
                    episode(m, W, 0, d[f"keys_tape{seed}"], 300.0, 9000 + seed * 10 + k, cap, O, True)
                    w = W[0]
                    f.write(json.dumps({"seed": seed, "k": k, "kills": int(w["kills"]), "exp": int(w["exp"]), "casts": int(w["casts"]), "found": int(w["found"]), "touches": int(w["touches"]),
                                        "hits": int(w["hits"]), "fell": "fell" if w["fell"] else None}) + "\n")


def speed(a):
    from ctypes import windll
    k = windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    if a.pin:
        k.SetProcessAffinityMask(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.c_size_t(0xFFFF))
    from concurrent.futures import ThreadPoolExecutor
    THREADS[0], POOL[0] = a.threads, ThreadPoolExecutor(a.threads)
    rows = []
    for cell in CELLS:
        m, d, cap = load(cell)
        K = d["keys_new"]
        N = 256
        W, O = np.zeros(N, World), np.zeros((N, 336), np.float32)
        episode(m, W, 0, K, 5.0, 1, cap, O, True), episode(m, W, 0, K, 5.0, 1, cap, O, False)
        r = {"cell": cell, "at": time.strftime("%Y-%m-%d %H:%M"), "bytes a world": World.itemsize}

        def rep(fn, units):
            v = []
            for _ in range(a.reps):
                c = time.perf_counter()
                fn()
                v.append(1e6 * (time.perf_counter() - c) / units)
            v.sort()
            return [round(v[0], 3), round(v[len(v) // 2], 3), round(v[-1], 3)]
        for what, look in (("a tape, no observation", False), ("a tape, observation 30 a second", True)):
            v = rep(lambda: [episode(m, W, 0, K, 300.0, s, cap, O, look) for s in range(20)], 20 * 300)
            r[what + ": us a simulated second [min, median, max]"] = v
        # the training step: random keys (each world's own, changed 3 times a second) - chosen before the clock starts
        rng, T = np.random.default_rng(1), 600
        P = np.array([1, 2, 32, 32, 33, 34, 16 | 1, 16 | 2, 4 | 1, 4 | 2, 4, 8 | 16, 0, 128])
        acts = np.repeat(P[rng.integers(0, len(P), (T // 10, N))], 10, axis=0).astype(np.int64)

        def begin(n):
            for i in range(n):
                reset(m, W[i:i + 1][0], i + 1, cap)

        def go_(n, fn):
            t0, V, Q = W[0]["t"], W[:n], O[:n]
            for s in range(T):
                fn(m, V, t0 + (s + 1) / 30, acts[s, :n], Q)
        for n, fn, name in ((1, step_all, "1 world, called from Python a step"), (N, step_all, f"{N} worlds a call, one thread"), (N, step_par, f"{N} worlds a call, {a.threads} threads")):
            begin(n)
            go_(n, fn)
            v = rep(lambda: go_(n, fn), T * n)
            r[name + ": us a step [min, median, max]"], r[name + ": steps a second, median"] = v, round(1e6 / v[1])
        r["kills in the random worlds"] = int(W["kills"].sum())
        r["reset: us"] = rep(lambda: begin(N), N)
        rows.append(r)
        print(json.dumps(r, indent=1), flush=True)
    (OUT / "fast.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["check", "speed"])
    ap.add_argument("--reps", type=int, default=7)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--pin", action="store_true")
    a = ap.parse_args()
    ctypes.windll.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(ctypes.windll.kernel32.GetCurrentProcess()), 0x40)
    check() if a.what == "check" else speed(a)
