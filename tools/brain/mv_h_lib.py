"""PLAN-movement, measurement H: ONE STREAM FORMAT for the user's captures and the bot's hunts, and the movement
features taken from it (imported by mv_h_features.py, mv_h_test.py, mv_h_look.py; nothing to run here).

A Stream = one stretch of play on a 20-a-second grid (so that a 60 fps recording and a 24 fps hunt are read alike):
  t, x, y (map px), place ("s" stand, "a" air, "r" rope, "?" unknown), node (a floor's id, a rope's -1 - index),
  L R U D (the walk / up / down key is down), atk (times an attack starts), exp (reading), mobs (live mobs x, y), kills
  (times the EXP reading rises), jumps (take-offs seen in the POSITION: the old bot's jump taps are in no log).
Sources: user(cap) = capload.Cap (the kept replay + keys); bot(run) = a hunt's ticks.jsonl (+ keys.jsonl when it has
one). Brain v2's place and node are its own (timings.self); the utility bot's come from track/us.Place as the user's.
"""
import bisect
import json
import os
import pickle
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\H")
CACHE = OUT / "streams"
RUNS = Path(r"C:\Users\Yoav\dev\neuro\runs\v2")
DT = 0.05
WIN_S = 60.0

# name -> (capture, class, reach px, attack keys, cast cost or None)
USER = {
    "REF": ("20261210_103325_2#0", "claw", 400, ("space",), 16),
    "M1": ("20261126_200826_2#0", "claw", 400, ("space",), 16),
    "M2": ("20261126_202434_4#0", "claw", 400, ("space",), 16),
    "M3": ("20261127_235920_1#2", "claw", 400, ("space",), 16),
    "JJ2": ("20261210_001917_1#0", "claw", 300, ("space",), 8),
    "SP": ("20261121_000219_2#0", "melee", 139, ("q", "c", "w"), None),
    "SP2": ("20261120_235747_1#0", "melee", 139, ("q", "c", "w"), None),
    "SPC": ("20261128_194822_4#0", "melee", 139, ("q", "c", "w"), None),
}
# the user's own play recorded by the hunt program of the time (runs/play: ticks.jsonl by the perceiver brain v2 ran
# on + keys.jsonl): the same instrument as the v2 hunts beside them
PLAY = {
    "PL1": ("20261105_000802_1", "userplay", "melee", 136), "PA1": ("20261108_224651_1", "userplay", "melee", 139),
    "PA2": ("20261116_012059_1", "userplay", "melee", 139), "PA3": ("20261116_193954_1", "userplay", "melee", 139),
    "PA4": ("20261116_154819_1", "userplay", "melee", 139), "PA5": ("20261117_092718_1", "userplay", "melee", 139),
}
# name -> (run folder, family, class, reach)
BOT = {
    "v2L1a": ("20261106_220854_6", "v2spear", "melee", 136), "v2L1b": ("20261106_232634_14", "v2spear", "melee", 136),
    "v2L1c": ("20261107_000048_15", "v2spear", "melee", 136), "v2L1d": ("20261107_010143_21", "v2spear", "melee", 136),
    "v2L1e": ("20261107_090607_6", "v2spear", "melee", 136), "v2L1f": ("20261107_104041_12", "v2spear", "melee", 136),
    "v2ATa": ("air1/20261109_085235_6", "v2pole", "melee", 139), "v2ATb": ("20261115_201626_3", "v2pole", "melee", 139),
    "v2ATc": ("20261117_094333_1", "v2pole", "melee", 139), "v2ATd": ("20261117_111248_1", "v2pole", "melee", 139),
    "v2CLa": ("20261204_193308_16", "v2claw", "claw", 268), "v2CLb": ("20261205_234914_1", "v2claw", "claw", 268),
    "v2CLc": ("20261204_125904_2", "v2claw", "claw", 418), "v2CLd": ("20261204_003241_8", "v2claw", "claw", 418),
    "v2SWa": ("20261129_120714_2", "v2sword", "melee", 92), "v2SWb": ("20261129_122124_4", "v2sword", "melee", 92),
    "v2SWc": ("20261129_005542_4", "v2sword", "melee", 92), "v2SWd": ("20261206_202337_2", "v2sword", "melee", 92),
    "u2b1b": ("utility_step2b1b_2", "utility", "claw", 300), "uD4": ("damage_d4", "utility", "claw", 300),
    "uD6": ("damage_d6", "utility", "claw", 300), "u2b1": ("utility_step2b1", "utility", "claw", 300),
    "u2": ("utility_step2", "utility", "claw", 300), "u2a": ("utility_step2a", "utility", "claw", 300),
    "u2b": ("utility_step2b", "utility", "claw", 300), "u2b1b0": ("utility_step2b1b", "utility", "claw", 300),
}
FAMILIES = ("v2spear", "v2pole", "v2claw", "v2sword", "utility")
MAPS = {"v2L1": 10003061, "v2AT": 10005063}


class Stream:
    def __init__(self, **k):
        self.__dict__.update(k)


# ------------------------------------------------------------------------------------------------ building
def _sample(T, grid):
    """index of the last frame at or before each grid time, -1 when it is older than 0.12 s"""
    i = np.searchsorted(T, grid, "right") - 1
    ok = (i >= 0) & (grid - T[np.maximum(i, 0)] <= 0.12)
    return np.where(ok, i, -1)


def _kills(T, ex):
    """times the EXP reading rises: a new value read on 3 frames running (a misread digit does not last), a rise of
    at most 20 x the median rise; a fall = a level-up, taken as the new base"""
    out, cur, i, n = [], None, 0, len(ex)
    raw = []
    while i < n:
        v = ex[i]
        if v is None:
            i += 1
            continue
        if cur is None:
            cur = v
        elif v != cur:
            nx = [ex[j] for j in range(i, min(n, i + 3))]
            if all(a == v for a in nx):
                raw.append((float(T[i]), v - cur))
                cur = v
        i += 1
    up = [d for _, d in raw if d > 0]
    med = np.median(up) if up else 1
    return [(t, d) for t, d in raw if 0 < d <= 20 * med]


def _held_arr(pr, keys, grid):
    a = np.zeros(len(grid), bool)
    for k in keys:
        for d, u in pr.get(k, []):
            u = d + 0.1 if u is None else u
            i0, i1 = np.searchsorted(grid, d), np.searchsorted(grid, u, "right")
            a[i0:max(i1, i0 + 1)] = True                    # a tap between two grid points still counts once
    return a


def _swings(starts_or_pr, lock):
    """attack starts from presses [[down, up]]: one at the key-down unless a swing runs, again while it is held"""
    out, free = [], -1e9
    for d, u in sorted(starts_or_pr):
        u = d + 0.05 if u is None else u
        t = max(d, free)
        while t <= u or (t == d):
            out.append(t)
            free = t + lock
            t = free
    return out


def _mp_casts(T, mp, pr, cost):
    """a claw's casts: every MP fall of the skill's cost (less 0 / 3 / 6), at the attack press up to 0.45 s before it
    (a held key's later casts: the fall less 0.15 s)"""
    dn = sorted(d for d, _ in pr)
    out, last, used = [], None, set()
    for i, v in enumerate(mp):
        if v is None:
            continue
        if last is not None and last - v in (cost, cost - 3, cost - 6):
            t = float(T[i])
            j = bisect.bisect_right(dn, t) - 1
            if j >= 0 and t - dn[j] <= 0.45 and j not in used:
                used.add(j)
                out.append(dn[j])
            else:
                out.append(t - 0.15)
        last = v
    return sorted(out)


def _finish(name, mapid, cls, reach, T, X, Y, P, N, LRUD, atk, kills, exp, mobs, grid, bot, fam):
    s = Stream(name=name, map=mapid, cls=cls, reach=reach, bot=bot, fam=fam, t=grid, x=X, y=Y, place=P, node=N,
               L=LRUD[0], R=LRUD[1], U=LRUD[2], D=LRUD[3], atk=np.array(sorted(atk)), kills=kills, exp=exp, mobs=mobs)
    return s


def user(name) -> Stream:
    f = CACHE / f"{name}.pkl"
    if f.exists():
        return derive(pickle.loads(f.read_bytes()))
    from capload import Cap
    capid, cls, reach, akeys, cost = USER[name]
    c = Cap(capid)
    grid = np.arange(c.T[0], c.T[-1], DT)
    i = _sample(c.T, grid)
    ok = i >= 0
    pick = lambda a, bad: np.where(ok, np.asarray(a)[np.maximum(i, 0)], bad)  # noqa: E731
    names = np.array(["s", "a", "a", "r", "?"])
    P = np.where(ok, names[np.where(c.place < 0, 4, c.place)][np.maximum(i, 0)], "?")
    pr = [p for k in akeys for p in c.pr.get(k, [])]
    atk = _mp_casts(c.T, c.mp, pr, cost) if cost else _swings(pr, 0.8)
    if any(map(bool, c.mobs[:20000])):
        mobs = [np.array([(m[2], m[3], m[4] or 0) for m in c.mobs[j] if m[5] in ("live", "hit")], float).reshape(-1, 3)
                if j >= 0 else None for j in i]
    else:                                                   # no shadow tracker in this kept replay: world.py's tracks
        mobs_at = {}
        k0 = 0
        want = set(int(j) for j in i if j >= 0)
        for fn in sorted((Path(r"F:\dev\maple-corpus\work") / capid / c.kept).glob("rows_*.pkl")):
            rows = pickle.loads(fn.read_bytes())
            for q, r in enumerate(rows):
                if k0 + q in want:
                    mobs_at[k0 + q] = _world_mobs(r.get("mobs"))
            k0 += len(rows)
        mobs = [mobs_at.get(int(j)) if j >= 0 else None for j in i]
    H = [_held_arr(c.pr, (k,), grid) for k in ("left", "right", "up", "down")]
    s = _finish(name, int(c.stay["map"]), cls, reach, c.T, pick(c.me[:, 0], np.nan), pick(c.me[:, 1], np.nan), P,
                pick(c.node, 0), H, atk, _kills(c.T, c.exp), None, mobs, grid, False, "user")
    # every play key's down times (attack, jump, loot, buffs, walk): the rests, and the likeness with positions alone
    s.keydown = np.array(sorted(d for k, v in c.pr.items() if k in ("left", "right", "up", "down", "shift", "z", "1",
                                                                    "2", "e") + tuple(akeys) for d, _ in v))
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_bytes(pickle.dumps(s, protocol=pickle.HIGHEST_PROTOCOL))
    return derive(s)


def _world_mobs(ms):
    return np.array([(m["x"], m["y"], m.get("platform") or 0) for m in ms or [] if m.get("kind", "mob") == "mob"
                     and m.get("state") in ("live", "hit") and (m.get("unseen") or 0) < 0.5 and m.get("x") is not None],
                    float).reshape(-1, 3)


def bot(name) -> Stream:
    f = CACHE / f"{name}.pkl"
    if f.exists():
        return derive(pickle.loads(f.read_bytes()))
    from neuro.config import Track
    from neuro.track.graph import Graph
    from neuro.track.us import Place
    play = name in PLAY
    run, fam, cls, reach = PLAY[name] if play else BOT[name]
    d = RUNS.parent / "play" / run if play else RUNS / run
    log = (d / "log.txt").read_text(encoding="utf-8", errors="replace")
    mapid = int(re.search(r"map (?:recognised: )?(\d{2,9})", log)[1])
    keys = []
    if (d / "keys.jsonl").exists():
        keys = [json.loads(x) for x in (d / "keys.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    from keys_anatomy import presses
    pr = presses(sorted(keys, key=lambda e: e["t"]))
    pl = Place(Graph.for_map(mapid, ROOT / "assets" / "mcw", edges=False), Track()) if fam == "utility" else None
    if play:                                                # the tracker that wrote v2's timings.self, on these ticks
        from neuro.config import Config
        from neuro.nav.navmap import NavMap
        from neuro.nav.selfstate import SelfTracker
        strk = SelfTracker(NavMap.for_map(mapid, ROOT / "assets" / "mcw", Config().nav))
    T, X, Y, P, N, held, ex, mp, mobs, sw, sw0 = [], [], [], [], [], [], [], [], [], [], "null"
    ne, kheld = 0, set()
    for line in open(d / "ticks.jsonl", encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        o, tm = r["obs"], r["timings"]
        t = o["t"]
        T.append(t)
        ex.append(o.get("exp_points"))
        mp.append(o.get("mp_now"))
        mobs.append(_world_mobs(o.get("mobs")))
        if pl is not None:
            while ne < len(keys) and keys[ne]["t"] <= t:
                (kheld.add if keys[ne]["down"] else kheld.discard)(keys[ne]["key"])
                if keys[ne]["down"] and keys[ne]["key"] in ("up", "down"):
                    pl.grab_t = keys[ne]["t"]
                ne += 1
            me = o.get("me_map")
            seen = pl.update(t, me, kheld, keys_known=True)
            X.append(me[0] if me else np.nan)
            Y.append(me[1] if me else np.nan)
            P.append("saar"[pl.place] if seen else "?")
            N.append(pl.node if seen else 0)
            held.append(())
        else:
            s = tm.get("self") or {}
            if play:
                while ne < len(keys) and keys[ne]["t"] <= t:
                    (kheld.add if keys[ne]["down"] else kheld.discard)(keys[ne]["key"])
                    ne += 1
                z = strk.update(t, me_map=o.get("me_map"), map_pos=o.get("map_pos"), held=set(kheld))
                s = {} if z is None else dict(x=z.x, y=z.y, state=z.state, platform=z.platform, rope=z.rope)
            X.append(s.get("x") if s.get("x") is not None else np.nan)
            Y.append(s.get("y") if s.get("y") is not None else np.nan)
            st = s.get("state")
            P.append({"ground": "s", "air": "a", "rope": "r"}.get(st, "?"))
            N.append(s.get("platform") if st == "ground" and s.get("platform") is not None
                     else (-1 - s["rope"] if st == "rope" and s.get("rope") is not None else 0))
            held.append(tuple(tm.get("held") or ()))
            j = json.dumps((tm.get("v2") or {}).get("swing"))
            if j != sw0 and j != "null":
                sw.append(t)
            sw0 = j
    T = np.array(T)
    grid = np.arange(T[0], T[-1], DT)
    i = _sample(T, grid)
    ok = i >= 0
    pick = lambda a, bad: np.where(ok, np.asarray(a)[np.maximum(i, 0)], bad)  # noqa: E731
    kills = _kills(T, ex)
    if not play and fam != "utility":                       # v2's EXP also rises for other players' kills (shares):
        ks = [float(a) for a in re.findall(r"^\s*([\d.]+)s kill #", log, re.M)]      # its log's own kills, each at
        e = np.array([t for t, _ in kills] or [-9.0])                                # the EXP step within 1 s of it
        kills_own = sorted({float(e[np.argmin(np.abs(e - k))]) if np.abs(e - k).min() < 1 else k for k in ks})
    else:
        kills_own = None
    if play:
        H = [_held_arr(pr, (k,), grid) for k in ("left", "right", "up", "down")]
        atk = _swings([p for k in ("q", "c", "w", "space") for p in pr.get(k, [])], 0.8)
        kd = np.array(sorted(a for k, v in pr.items() for a, _ in v))
    elif pl is not None:
        H = [_held_arr(pr, (k,), grid) for k in ("left", "right", "up", "down")]
        atk = _mp_casts(T, mp, pr.get("space", []), 8)
        kd = np.array(sorted(a for k, v in pr.items() for a, _ in v))
    else:
        hv = {k: np.array([k in h for h in held]) for k in ("left", "right", "up", "down", "c", "space", "q")}
        H = [pick(hv[k], False).astype(bool) for k in ("left", "right", "up", "down")]
        if cls == "melee":                                  # an attack key held down = a swing after a swing
            a = hv["c"] | hv["space"] | hv["q"]
            e = np.flatnonzero(np.diff(np.r_[0, a.astype(int), 0]))
            pr_a = [[float(T[b]), float(T[min(c, len(T)) - 1])] for b, c in zip(e[::2], e[1::2])] + [[t, t] for t in sw]
            atk = _swings(pr_a, 0.8)
        else:
            atk = sw
        kd = None
    s = _finish(name, mapid, cls, reach, T, pick(X, np.nan).astype(float), pick(Y, np.nan).astype(float), pick(P, "?"),
                pick(N, 0), H, atk, kills, None, [mobs[j] if j >= 0 else None for j in i], grid, not play, fam)
    s.kills_own = kills_own
    s.keydown = kd
    s.tick = float(np.median(np.diff(T)))
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_bytes(pickle.dumps(s, protocol=pickle.HIGHEST_PROTOCOL))
    return derive(s)


# ------------------------------------------------------------------------------------------------ derived arrays
def runs_of(m):
    """[(start, end)) of the True runs of a boolean array"""
    e = np.flatnonzero(np.diff(np.r_[0, np.asarray(m).astype(int), 0]))
    return list(zip(e[::2], e[1::2]))


def near_times(grid, times, before, after):
    """grid points from `before` s before to `after` s after any of the times"""
    a = np.zeros(len(grid) + 1, int)
    for t in times:
        a[np.searchsorted(grid, t - before)] += 1
        a[np.searchsorted(grid, t + after, "right")] -= 1
    return np.cumsum(a)[:-1] > 0


def derive(s: Stream) -> Stream:
    n = len(s.t)
    # a gap of up to 0.4 s in our place (the tag behind something) is filled: a straight line, "in the air" when either
    # side is
    s.x, s.y, s.place, s.node = s.x.copy(), s.y.copy(), s.place.copy(), s.node.copy()
    for a, b in runs_of((s.place == "?") | np.isnan(s.x)):
        if a == 0 or b >= n or b - a > 8 or abs(s.x[b] - s.x[a - 1]) > 220:
            continue
        w = np.arange(1, b - a + 1) / (b - a + 1)
        s.x[a:b] = s.x[a - 1] + w * (s.x[b] - s.x[a - 1])
        s.y[a:b] = s.y[a - 1] + w * (s.y[b] - s.y[a - 1])
        side = a - 1 if s.place[a - 1] == "a" else b
        s.place[a:b], s.node[a:b] = s.place[side], s.node[side]
    s.exptot = float(sum(d for _, d in s.kills))
    own = getattr(s, "kills_own", None)                     # a kill of ours: an attack started in the 2.5 s before
    s.kt = np.array(own if own is not None else [t for t, _ in s.kills if len(s.atk) and
                                                 ((s.atk > t - 2.5) & (s.atk <= t)).any()])
    x, y = s.x, s.y
    k = 2                                                   # +-0.1 s
    s.v, s.vy = np.full(n, np.nan), np.full(n, np.nan)
    s.v[k:-k] = (x[2 * k:] - x[:-2 * k]) / (2 * k * DT)
    s.vy[k:-k] = (y[2 * k:] - y[:-2 * k]) / (2 * k * DT)
    s.v[np.abs(s.v) > 500] = np.nan                         # a portal, a lost place
    s.walk = s.L ^ s.R
    s.dirk = s.R.astype(int) - s.L.astype(int)
    s.inatk = near_times(s.t, s.atk, 0.0, 0.8)
    s.nearatk = near_times(s.t, s.atk, 1.0, 1.0)
    # a live mob in reach: sideways within the class's reach, 70 px up or down
    s.inreach, s.infloor = np.zeros(n, bool), np.zeros(n, bool)
    s.mdx = np.full(n, np.nan)                              # dx of the nearest live mob at our height
    for i, m in enumerate(s.mobs):
        if m is None or not len(m) or np.isnan(x[i]):
            continue
        d = m[:, 0] - x[i]
        lvl = np.abs(m[:, 1] - y[i]) <= 70
        if lvl.any():
            j = np.argmin(np.where(lvl, np.abs(d), 1e9))
            s.mdx[i] = d[j]
            s.inreach[i] = abs(d[j]) <= s.reach
            s.infloor[i] = abs(d[j]) <= 500
    # jumps from the position: an air run after standing whose feet rise >= 35 px (a knock-back rises ~19)
    s.jumps, s.airs = [], []
    P = s.place
    for a, b in runs_of(P == "a"):
        if a == 0 or b >= n or P[a - 1] != "s" or b - a > 60:
            continue
        seg = y[a - 1:b + 1]
        if np.isnan(seg).all() or np.isnan(y[a - 1]):
            continue
        rise = y[a - 1] - np.nanmin(seg)
        land = P[b]
        e = dict(i=a, j=b, t=float(s.t[a]), x=float(x[a - 1]), y=float(y[a - 1]), n0=int(s.node[a - 1]),
                 n1=int(s.node[b]) if land in "sr" else 0, land=str(land), rise=float(rise), xl=float(x[b]),
                 yl=float(y[b]), v0=float(np.nan_to_num(s.v[a - 1])))
        s.airs.append(e)
        if rise >= 35 or (land == "r" and rise >= 12):
            s.jumps.append(e)
    # activity and rests: nothing played and still for 3 s or more
    s.jt = np.array([e["t"] for e in s.jumps])
    act = s.L | s.R | s.U | s.D | near_times(s.t, s.atk, 0.1, 1.0) | (P == "a") | (np.abs(np.nan_to_num(s.v)) > 30)
    if s.keydown is not None:
        act |= near_times(s.t, s.keydown, 0.1, 0.3)
    bad = (P == "?") | np.isnan(x)
    s.rest = np.zeros(n, bool)
    for a, b in runs_of(~act):
        if (b - a) * DT >= 3.0:
            s.rest[a:b] = True
    for a, b in runs_of(bad):                               # we do not know where we are for 1 s or more: left out
        if (b - a) * DT >= 1.0:
            s.rest[a:b] = True
    s.restlen = [(b - a) * DT for a, b in runs_of(~act) if (b - a) * DT >= 2.0]
    s.play = ~s.rest
    s.pt = np.cumsum(s.play) * DT                           # play seconds so far
    s.win = np.where(s.play, (s.pt // WIN_S).astype(int), -1)
    s.nwin = int(s.pt[-1] // WIN_S)
    s.win[s.win >= s.nwin] = -1
    s.travel = s.play & ~s.nearatk & ~s.inreach & ((np.abs(np.nan_to_num(s.v)) > 50) | (P == "a")
                                                   | ((P == "r") & (np.abs(np.nan_to_num(s.vy)) > 30)))
    # turns: by the key (the first sideways key other than the last one's side), by the position
    s.turn_k = _turns(s.dirk)
    knock = np.zeros(n, bool)                               # thrown by a mob: its way is not our choice
    js = {e["i"] for e in s.jumps}
    for e in s.airs:
        if e["i"] not in js:
            knock[max(0, e["i"] - 2):e["j"] + 6] = True
    s.knocks = sum(1 for e in s.airs if e["i"] not in js and 5 <= e["rise"] < 35)
    vs = np.where(~knock & (np.abs(np.nan_to_num(s.v)) > 50), np.sign(np.nan_to_num(s.v)), 0).astype(int)
    s.turn_p = _turns(vs)
    # visits: standing on one floor for >= 0.15 s; air / rope in between two stands on one floor does not end it
    s.visits = []
    for a, b in runs_of(P == "s"):
        q = a
        while q < b:
            e = q
            while e < b and s.node[e] == s.node[q]:
                e += 1
            if (e - q) * DT >= 0.15 and s.node[q] != 0:
                if s.visits and s.visits[-1][0] == int(s.node[q]):
                    s.visits[-1][2] = e
                else:
                    s.visits.append([int(s.node[q]), q, e])
            q = e
    return s


def _turns(d):
    out, last = [], 0
    for i in np.flatnonzero(d):
        if last and d[i] != last:
            out.append(int(i))
        last = d[i]
    return np.array(out, int)


def load(name) -> Stream:
    return user(name) if name in USER else bot(name)


def ropes(mapid):
    m = json.loads((ROOT / "assets" / "mcw" / "maps" / str(mapid) / "map.json").read_text(encoding="utf-8"))
    from neuro.config import Track
    from neuro.track.graph import Graph
    g = Graph(m, track=Track(), edges=False)
    return np.array([(g.rope_x[i], g.rope_top[i], g.rope_bottom[i]) for i in range(len(g.rope_x))], float).reshape(-1, 3)


# ------------------------------------------------------------------------------------------------ the statistics
def auc(a, b):
    """P(a value of a > a value of b), ties half"""
    a = np.asarray([v for v in a if np.isfinite(v)], float)
    b = np.asarray([v for v in b if np.isfinite(v)], float)
    if len(a) < 5 or len(b) < 5:
        return float("nan")
    s = np.sort(b)
    return float(((np.searchsorted(s, a, "left") + np.searchsorted(s, a, "right")) / 2).mean() / len(b))


def sep(a, b):
    v = auc(a, b)
    return max(v, 1 - v) if np.isfinite(v) else v


def q(v, nd=3):
    v = np.asarray([u for u in v if u is not None and np.isfinite(u)], float)
    if not len(v):
        return {"n": 0}
    p = np.percentile(v, [0, 10, 50, 90, 100])
    return dict(n=len(v), **{k: round(float(a), nd) for k, a in zip(("min", "p10", "p50", "p90", "max"), p)})
