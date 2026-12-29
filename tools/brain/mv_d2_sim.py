"""Movement plan, measurement D2: measurement C's simulator with mobs that take `k` casts to die, and the STRUCTURE of a
run (or of a recording) by one set of definitions. Imported by mv_d2_run.py (the simulator) and mv_d2_user.py (the user).

`run2` is mv_c_sim.run (same world, respawn, body, sight, order of events) with these differences:
  hits      a mob dies at its hp-th cast; hp = floor(k) + 1 with probability frac(k), drawn at its birth (k = 2.33: 2 or 3).
            Every cast hits. A wounded mob that can be shot is shot before an untouched one (the most wounded first),
            else mv_c_sim's own draw (30 % the nearest, else any).
  no loot   the pet takes it (body.loot_p = loot_s = 0 in mv_d2_run); no rests, no Haste switching, no "spots", no `ui`
            beyond the camera's own rectangle unless env.ui is given.
  a log     every 0.1 s: x, y, the floor stood on last, standing / in a move, a cast's cycle running, a second lost;
            every stand on a floor (first and last moment), every cast, every kill.

`structure(log)`: the numbers, for a simulated and a recorded log alike (play time only: the user's rests are cut out)
  floors_min     floor changes a minute (mv_a_lib: two stands on one floor with air or rope between are one stay)
  visit_*        seconds from the first to the last stand of a stay
  kills_visit, zero_visits    kills whose cast began from the stay's first stand until the next stay's; the share with none
  floors_kill    floor changes a kill: not diluted by the seconds the casts themselves take
  shoot          share of time in a cast's cycle on a floor (mv_a_lib's `shoot`); cyc = in any cycle, moves included
  trip           between two stays (trip+ and trip-); leave = on a floor after the last act of the stay, or on a stay with
                 no act (runup + pass, their waits included); travel = trip + leave; engage = before a later act of the stay
                 (approach + search + waits); lost = knocks, failed moves, buffs, loot
  shoot_of       shoot / (shoot + travel)
  other_floor    share of the kills at a mob on another floor than the one stood on last (mv_a_lib's `vic`)
  px_min         sideways px a minute, summed over steps of 0.1 s; px_kill the same a kill
  hold_*         a stretch of floor held: cut greedily, the longest time from a moment on that the feet's range on one stay
                 stays within 400 px (one reach; hops included); tw = the time-weighted median (half of all held seconds
                 are in holds at least this long)
  area_*         the same with no regard to floors: feet's range within 800 px sideways and 300 px in height, moves included
  split, unfinished   (simulator only) the kills whose first and last cast were made on two stays; the mobs hit and never
                 killed by us (another took it, or it was left)
  still          share of the time on a floor with the feet within 12 px over 0.5 s
"""
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import mv_c_sim as M
import numpy as np

OUT = Path("F:/dev/maple-corpus/work/movement-plan/D2")
M.OUT = OUT                                                  # the worlds' cache: never in the first wave's folder
M.SPEED.update({29: 80., 18: 140.})                          # M3's tracks: the moving mobs' p50 78.6 and 139.6 px/s
M.EXP.update({29: 58., 18: 39.})                             # M3's EXP steps
from mv_c_sim import (ADOWN, AUP, Body, DOWN, Env, EXP, LEG, P, REACH, SPEED, STAND, UP, View, begin, env_view)  # noqa: E402


@dataclass
class Body2(Body):
    k: float = 1.                       # casts a kill
    told: float = -1.                   # what the policy believes it is (-1: the truth)
    kinds: tuple = ()                   # ((mob kind, its blows), ...): instead of k, each kind its own number
    recast0: bool = False               # the next cast at a wounded mob with no delay


@dataclass
class Env2(Env):
    """another player who works some floors one after another (K4's), beside the even rates: on the marked floors h_in, on his
    floors only he, elsewhere h_out"""
    hunter: tuple = ()                  # ((floor, weight), ...)
    pace: float = 2.                    # seconds between two of his kills while his floor holds a mob
    dwell: tuple = (20., 60.)           # seconds on a floor; he also leaves one that is empty for 1 s
    marks: tuple = ()


class View2(View):
    __slots__ = ("mhp", "krate")


def run2(W, body, env, policy, seconds=3600., seed=0, area=None, dt=.1):
    rng = np.random.default_rng(seed)
    rand = rng.random
    C = env.C or W.C
    sx, sy, sv, slo, shi = (np.zeros(C) for _ in range(5))
    sk, sn, ser, hp = (np.zeros(C, int) for _ in range(4))
    alive, doom, nser = np.zeros(C, bool), np.full(C, np.inf), 1
    hurt = np.zeros(C, int)
    spd = np.array([SPEED.get(int(k), 112.) for k in range(max(30, W.pk.max() + 1))]) * env.mob_v
    KK = np.full(max(50, W.pk.max() + 1), float(body.k))
    for a, b in body.kinds:
        KK[a] = b

    def turn(i):
        u = rand(len(i))
        s = spd[sk[i]]
        sv[i] = np.where(u < STAND, 0, np.where(u < STAND + (1 - STAND) / 2, -s, s))

    def fill():
        nonlocal nser
        dead = np.nonzero(~alive)[0]
        if not len(dead):
            return
        d2 = (W.px[:, None] - sx[alive][None]) ** 2 + (W.py[:, None] - sy[alive][None]) ** 2
        fr = np.nonzero(~((d2 < 1e4) & (W.pk[:, None] == sk[alive][None])).any(1))[0]
        n = min(len(dead), len(fr))
        if not n:
            return
        p, i = rng.choice(fr, n, replace=False), dead[:n]
        sx[i], sy[i], sk[i], sn[i], slo[i], shi[i] = W.px[p], W.py[p], W.pk[p], W.pn[p], W.plo[p], W.phi[p]
        alive[i], doom[i], hurt[i] = True, np.inf, 0
        kk = KK[sk[i]]
        hp[i] = kk.astype(int) + (rand(n) < kk % 1)
        ser[i] = np.arange(nser, nser + n)
        nser += n
        turn(i)
        return p
    fill()
    ok = [s for s in W.S if area is None or s["node"] in area]
    cell = ok[int(rng.integers(len(ok)))]["cell"]
    x, y, node = float(W.cx[cell]), float(W.cy[cell]), int(W.cn[cell])
    vr = env_view(W, env)
    mem, lt = {}, np.full(W.np, -300.)
    t = -env.warm
    nxt_round = t + rand() * P
    link, cyc_end, delay_at = None, -9e9, None
    stop_until, last_choice, goal, arrived, leave_at = -9e9, -9e9, None, True, -9e9
    tax_debt, tax_at, tax_until, nkill, rate, krate = 0., 1., -9e9, 0, env.rate, .3
    pol = policy.make(W, body, env, rng, area)
    v = View2()
    face, recast = 1, False
    ui = np.array([(a - 20, b - 10, c + 20, d + 25) for a, b, c, d in env.ui], float).reshape(-1, 4)
    KD = {k: np.array(z)[::-1] for k, z in body.delay.items()} if body.delay else None

    def hid(px, py):
        u, w = px - (vx0 - 50), py - (vy0 - 20)
        return ((u >= ui[:, 0:1]) & (u <= ui[:, 2:3]) & (w >= ui[:, 1:2]) & (w <= ui[:, 3:4])).any(0)
    lg = dict(x=[], y=[], on=[], cyc=[], lost=[], ns=[], empty=[])
    stays, casts, kills = [[W.rep[node], t, t]], [], []
    by_us = by_other = 0
    first, split, begun, left = {}, 0, 0, 0                    # mob -> the stay of its first cast
    seen_s = alive_s = 0.
    seen_births = seen_other = 0
    hunter = getattr(env, "hunter", ())
    if hunter:
        HF, HW = np.array([f for f, _ in hunter]), np.array([w for _, w in hunter], float)
        hn, hend, hnext, hempty = int(rng.choice(HF, p=HW / HW.sum())), t + 30, t, 0.
        rep = np.zeros(max(W.rep) + 1, int)
        for a, b in W.rep.items():
            rep[a] = b
    mk = None
    if getattr(env, "marks", ()):
        mk = np.nonzero([W.rep[int(q)] in env.marks for q in W.cn[:W.nf]])[0]
    k3 = 0
    while t < seconds:
        t += dt
        k3 += 1
        cnt = t >= 0
        if t >= nxt_round:
            new = fill()
            nxt_round += P
            if cnt and k3 > 2 and new is not None:
                q = (W.px[new] > vx0) & (W.px[new] < vx1) & (W.py[new] > vy0) & (W.py[new] < vy1)
                seen_births += int((q & ~hid(W.px[new], W.py[new])).sum() if len(ui) else q.sum())
        i = np.nonzero(rand(C) < dt / LEG)[0]
        if len(i):
            turn(i)
        sx += sv * dt
        o = (sx < slo) | (sx > shi)
        if o.any():
            sv[o] = -sv[o]
            np.clip(sx, slo, shi, out=sx)
        alive[alive & (doom <= t)] = False
        vx0, vx1, vy0, vy1 = vr(x, y)
        vis = alive & (sx > vx0) & (sx < vx1) & (sy > vy0) & (sy < vy1)
        if len(ui):
            vis &= ~hid(sx, sy)
        haz = np.where(vis, env.h_in, env.h_out)
        if hunter:
            f = rep[sn]
            haz = np.where(np.isin(f, env.marks), env.h_in, np.where(np.isin(f, HF), 0., env.h_out))
        z = alive & (doom == np.inf) & (rand(C) < haz * dt)
        if hunter:
            q = np.nonzero(alive & (doom == np.inf) & (f == hn))[0]
            hempty = 0. if len(q) else hempty + dt
            if t > hend or hempty > 1:
                w = HW * (HF != hn)
                hn, hend, hnext, hempty = int(rng.choice(HF, p=w / w.sum())), t + 2 + rng.uniform(*env.dwell), t + 2, 0.
            elif len(q) and t >= hnext:
                z[q[int(rng.integers(len(q)))]] = True
                hnext = t + env.pace * rng.uniform(.6, 1.4)
        if z.any():
            alive[z] = False
            by_other += int(z.sum()) * cnt
            seen_other += int((z & vis).sum()) * cnt
        vis &= alive
        if cnt:
            seen_s += vis.sum() * dt
            alive_s += alive.sum() * dt
        rate -= rate * dt / 120
        krate -= krate * dt / 120
        tax_debt += body.tax * dt
        # ------------------------------------------------ a move under way
        while link is not None and t >= link[3]:
            a, b, t0, t1, kd = link
            if W.cn[b] > 0:
                n2 = int(W.cn[b])
                if W.rep[n2] == stays[-1][0]:
                    stays[-1][2] = t1
                else:
                    stays.append([W.rep[n2], t1, t1])
                node, x, y, cell, link = n2, float(W.cx[b]), float(W.cy[b]), b, None
                if t >= cyc_end and goal is not None and goal != cell:
                    step = int(W.NH[cell, goal])
                    if W.kind.get((cell, step)) not in ("walk", None):
                        link = begin(W, cell, step, t1, body, rng)
            else:
                step = int(W.NH[b, goal if goal is not None else W.S[0]["cell"]])
                link = begin(W, b, step, t1, body, rng)
        air = link is not None
        if air:
            a, b, t0, t1, kd = link
            f = min(max((t - t0) / max(t1 - t0, .01), 0), 1)
            x, y = float(W.cx[a] + (W.cx[b] - W.cx[a]) * f), float(W.cy[a] + (W.cy[b] - W.cy[a]) * f)
        else:
            stays[-1][2] = t
        onrope = air and kd not in ("jump", "drop", "fall")
        stopped, incyc = t < stop_until, t < cyc_end
        # ------------------------------------------------ shooting
        lo, hi = (AUP, ADOWN) if air else (UP, DOWN)
        S = alive & (doom == np.inf) & (np.abs(sx - x) <= REACH) & (sy - y >= lo) & (sy - y <= hi)
        ns = int(S.sum())
        if ns and not incyc and not onrope and not stopped:
            if delay_at is None:
                if KD is None or (body.recast0 and recast and (S & (hurt > 0)).any()):
                    delay_at = max(cyc_end, t - dt)
                else:
                    own = int((S & (sn == node)).sum()) if not air else 0
                    c = KD["own2" if own >= 2 else "own1" if own else "else"]
                    j = int(np.searchsorted(c, rand()))
                    delay_at = max(cyc_end, t - dt) + max(0., (len(c) - 1 - j) * .05 + .05 * rand())
            if t >= delay_at:
                key = delay_at + body.gap
                cyc_end = key + body.swing
                j = np.nonzero(S)[0]
                w = hurt[j]
                if w.max() > 0:
                    q = j[np.argmax(w * 1e5 - np.abs(sx[j] - x))]
                else:
                    q = j[np.argmin(np.abs(sx[j] - x))] if rand() < .3 else j[int(rng.integers(len(j)))]
                face = 1 if sx[q] > x else -1
                hurt[q] += 1
                dead = hurt[q] >= hp[q]
                recast = not dead
                s0 = first.setdefault(int(ser[q]), len(stays) - 1)
                if hurt[q] == 1:
                    begun += cnt
                if dead:
                    split += cnt and s0 != len(stays) - 1
                if cnt:
                    casts.append((delay_at, len(stays) - 1))
                if dead:
                    e = EXP[int(sk[q])]
                    rate += e / 120
                    krate += 1 / 120
                    doom[q] = key + .55
                    if cnt:
                        kills.append((delay_at, len(stays) - 1, float(W.rep[int(sn[q])] != stays[-1][0]), e))
                        by_us += 1
                delay_at, incyc = None, True
                leave_at = cyc_end + (body.leave * (rand() < .7) / .7)
                last_choice = -9e9
        elif delay_at is not None and not ns:
            delay_at = None
        # ------------------------------------------------ what we know
        if k3 % 3 == 0 or last_choice < -1e9:
            see = vis & (doom == np.inf)
            pv = (W.px > vx0) & (W.px < vx1) & (W.py > vy0) & (W.py < vy1)
            if len(ui):
                pv &= ~hid(W.px, W.py)
            lt[pv] = t
            for s, m in list(mem.items()):
                if (vx0 < m[0] < vx1 and vy0 < m[1] < vy1) or t - m[3] > 60:
                    del mem[s]
            for q in np.nonzero(see)[0]:
                mem[int(ser[q])] = (sx[q], sy[q], sk[q], t, 1 - hurt[q] / KK[sk[q]] if hurt[q] < KK[sk[q]] else .3)
        # ------------------------------------------------ lost seconds
        if not air and not incyc and not stopped and tax_debt > tax_at:
            stop_until = t + tax_at
            tax_debt -= tax_at
            tax_at = .3 + rng.exponential(.7)
            stopped = True
        # ------------------------------------------------ the choice
        if not air and (t - last_choice >= body.think or arrived and t - last_choice >= .2):
            last_choice = t
            v.rate, v.krate = rate, krate
            v.w, v.t, v.cell, v.x, v.y, v.face, v.lt, v.goal, v.arrived, v.area = W, t, cell, x, y, face, lt, goal, arrived, area
            z = np.array(list(mem.values()), float).reshape(-1, 5)
            v.mx, v.my, v.mk, v.mage, v.mhp = z[:, 0], z[:, 1], z[:, 2].astype(int), t - z[:, 3], z[:, 4]
            g2 = pol.choose(v)
            if g2 is not None:
                goal = int(g2)
            arrived = goal is None or goal == cell
        if cnt:
            for n_, u in (("x", x), ("y", y), ("on", not air), ("cyc", incyc), ("lost", stopped and not incyc), ("ns", ns), ("empty", mk is not None and not shootable(W, mk, sx[vis & (doom == np.inf)], sy[vis & (doom == np.inf)]))):
                lg[n_].append(u)
        # ------------------------------------------------ walking / the next move
        if not air and goal is not None and goal != cell and (incyc or not stopped and t >= leave_at):
            step = int(W.NH[cell, goal])
            if W.kind.get((cell, step)) == "walk" and W.cn[step] == node:
                dd = 1 if W.cx[step] > x else -1
                x += dd * W.v * (body.cyc_v if incyc else body.walk) * dt
                a, c = W.c0[node], W.cnt[node]
                x = min(max(x, W.cx[a]), W.cx[a + c - 1])
                cell = W.cell(node, x)
                face = dd
                arrived = cell == goal
            elif not incyc and not stopped:
                t0 = t - dt if t - dt >= max(cyc_end, leave_at) else max(t - dt, cyc_end, leave_at if leave_at < t else -9e9)
                stays[-1][2] = max(stays[-1][1], t0)
                link = begin(W, cell, step, t0, body, rng)
    k0 = next((i for i, s in enumerate(stays) if s[2] >= 0), 0)
    log = dict(dt=dt, seconds=seconds, stays=[(n, max(a, 0.), b) for n, a, b in stays[k0:]], casts=[(a, max(0, s - k0)) for a, s in casts],
               kills=[(a, max(0, s - k0), o, e) for a, s, o, e in kills], **{k: np.array(z) for k, z in lg.items()})
    extra = dict(others=by_other / max(1, by_other + by_us), alive=alive_s / seconds, view=seen_s / seconds, births_min=seen_births / seconds * 60, others_min=seen_other / seconds * 60, shoot0=float(np.mean(log["ns"] == 0)),
                 split=split / max(1, by_us), unfinished=1 - by_us / max(1, begun))
    st = getattr(pol, "stats", None)
    return log, extra, st


def shootable(W, cells, mx, my, reach=400.):
    """can one of these mobs be shot from one of these floor cells (mv_a_lib's band)"""
    if not len(mx):
        return False
    dy = my[None] - W.cy[cells, None]
    return bool(((np.abs(mx[None] - W.cx[cells, None]) <= reach) & (dy >= UP) & (dy <= DOWN)).any())


def marks(lg, area):
    """platform mode: changes between the marked floors a minute, outings (runs of stays off them), the time off them, the share of
    time with nothing shootable from the feet, `empty` = no live mob in view that could be shot from anywhere on the marks;
    during `empty`: still, changes of floor a minute; how long it lasts"""
    dt, S, n = lg["dt"], lg["stays"], len(lg["x"])
    on = np.array([s[0] in area for s in S])
    mn = n * dt / 60
    t1 = np.array([s[1] for s in S])
    tt = (np.arange(n) + .5) * dt
    k = np.clip(np.searchsorted(t1, tt, side="right") - 1, 0, len(S) - 1)
    # off the marks: from the last stand on a mark to the first stand on one again
    off, outs, i = 0., [], 0
    while i < len(S):
        if on[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(S) and not on[j + 1]:
            j += 1
        a = S[i - 1][2] if i else 0.
        b = S[j + 1][1] if j + 1 < len(S) else n * dt
        outs.append(b - a)
        i = j + 1
    e = lg["empty"].astype(bool)
    x = lg["x"]
    still = np.zeros(n, bool)
    still[3:-3] = np.abs(x[6:] - x[:-6]) <= 12
    d = np.diff(np.concatenate([[0], e.astype(int), [0]]))
    runs = (np.flatnonzero(d == -1) - np.flatnonzero(d == 1)) * dt
    ch = [t1[q] for q in range(1, len(S)) if S[q][0] != S[q - 1][0]]
    ce = sum(bool(e[min(n - 1, int(t / dt))]) for t in ch)
    vis = [s[2] - s[1] for s, o in zip(S, on) if o]
    ks = np.bincount([q[1] for q in lg["kills"]], minlength=len(S))[on] if lg["kills"] else np.zeros(int(on.sum()))
    r = dict(between_min=sum(a and b for a, b in zip(on, on[1:])) / mn, outings_min=len(outs) / mn, outing_s=float(np.median(outs)) if outs else 0., off=float(sum(outs) / mn / 60),
             on_visit=float(np.mean(vis)), on_visit_p50=float(np.median(vis)), on_kills_visit=float(ks.mean()), on_zero=float((ks == 0).mean()),
             nothing=float(np.mean(lg["ns"] == 0)), empty=float(e.mean()), empty_p50=float(np.median(runs)) if len(runs) else 0., empty_p90=float(np.percentile(runs, 90)) if len(runs) else 0.,
             empty_max=float(runs.max()) if len(runs) else 0., empty_still=float(still[e].mean()) if e.any() else np.nan, empty_changes=ce / max(1e-9, e.sum() * dt / 60),
             full_still=float(still[~e].mean()) if (~e).any() else np.nan)
    r["share_" + str(min(area))] = float(np.mean([S[q][0] == min(area) for q in k]))
    return r


def cut(x, y, i0, i1, wx, wy):
    """greedy pieces [i, j) of i0..i1 within a range of wx sideways and wy in height"""
    out, i = [], i0
    while i < i1:
        a = b = x[i]
        c = d = y[i]
        j = i + 1
        while j < i1:
            a, b, c, d = min(a, x[j]), max(b, x[j]), min(c, y[j]), max(d, y[j])
            if b - a > wx or d - c > wy:
                break
            j += 1
        out.append(j - i)
        i = j
    return np.array(out, float)


def tw(v):
    v = np.sort(v)
    c = np.cumsum(v)
    return float(v[np.searchsorted(c, c[-1] / 2)]) if len(v) else math.nan


def raised(lg, ground):
    """the same without one floor (the Swamp's half blind ground): its stays, its seconds (with the moves that leave it), its kills"""
    dt, S = lg["dt"], lg["stays"]
    n = len(lg["x"])
    k = np.clip(np.searchsorted([s[1] for s in S], (np.arange(n) + .5) * dt, side="right") - 1, 0, len(S) - 1)
    up = np.array([s[0] != ground for s in S])
    r = structure(lg, only=up)
    r["ground_time"], r["ground_kills"] = float(1 - up[k].mean()), float(np.mean([not up[q[1]] for q in lg["kills"]]))
    r["low_exp_kills"] = float(np.mean([q[3] < 50 for q in lg["kills"]]))
    return r


def structure(lg, dist=False, only=None):
    dt, T = lg["dt"], lg["seconds"]
    x, y, cyc, lost = lg["x"], lg["y"], lg["cyc"].astype(bool), lg["lost"].astype(bool)
    n = len(x)
    S = lg["stays"]
    ta, tb = np.array([s[1] for s in S]), np.array([s[2] for s in S])
    mn = T / 60
    ks = np.bincount([k[1] for k in lg["kills"]], minlength=len(S)) if lg["kills"] else np.zeros(len(S))
    K = max(1, len(lg["kills"]))
    tt = (np.arange(n) + .5) * dt
    k = np.clip(np.searchsorted(ta, tt, side="right") - 1, 0, len(S) - 1)
    onstay = tt <= tb[k] + dt / 2
    if only is not None:                                     # shares and rates over the time whose last floor is one of these
        mn = float(only[k].sum()) * dt / 60
        K = max(1, sum(only[q[1]] for q in lg["kills"]))
        lg = dict(lg, kills=[q for q in lg["kills"] if only[q[1]]], casts=[c for c in lg["casts"] if only[c[1]]])
    sel = np.ones(n, bool) if only is None else only[k]
    pick = np.ones(len(S), bool) if only is None else only
    last = np.full(len(S), -1.)
    acts = [(a, s) for a, s in lg["casts"]] + list(lg.get("acts", []))
    for a, s in acts:
        if a <= tb[s] + .05:
            last[s] = max(last[s], a)
    shoot = onstay & cyc & ~lost
    trip = ~onstay & ~lost
    free = onstay & ~cyc & ~lost
    leave = free & (tt >= last[k])
    still = np.zeros(n, bool)
    still[3:-3] = np.abs(x[6:] - x[:-6]) <= 12
    f = lambda m: float(m[sel].mean())  # noqa: E731
    holds = [cut(x, y * 0, int(a / dt), max(int(a / dt) + 1, min(n, int(b / dt) + 1)), 400, 1) * dt for a, b in zip(ta[pick], tb[pick]) if a / dt < n]
    holds = np.concatenate(holds)
    area = cut(x, y, 0, n, 800, 300) * dt
    vis, ks, ns = (tb - ta)[pick], ks[pick], int(pick.sum())
    dx = np.abs(np.diff(x))
    dx = float(dx[(dx < 200) & sel[1:]].sum())
    r = dict(casts_kill=len(lg["casts"]) / K, kills_min=len(lg["kills"]) / mn, floors_min=(ns - 1) / mn, floors_kill=(ns - 1) / K, visit_mean=float(vis.mean()), visit_p50=float(np.median(vis)),
             visit_p90=float(np.percentile(vis, 90)), kills_visit=float(ks.mean()), zero_visits=float((ks == 0).mean()), shoot=f(shoot), cyc=f(cyc), trip=f(trip),
             leave=f(leave), travel=f(trip) + f(leave), engage=f(free & ~leave), lost=f(lost), shoot_of=f(shoot) / max(1e-9, f(shoot) + f(trip) + f(leave)),
             other_floor=float(np.nanmean([q[2] for q in lg["kills"]])) if lg["kills"] else math.nan, px_min=dx / mn, px_kill=dx / K,
             hold_mean=float(holds.mean()), hold_p50=float(np.median(holds)), hold_p90=float(np.percentile(holds, 90)), hold_tw=tw(holds),
             area_mean=float(area.mean()), area_p90=float(np.percentile(area, 90)), area_tw=tw(area), still=f(still & onstay))
    if dist:
        q = lambda v: dict(n=len(v), **{a: round(float(b), 2) for a, b in zip(("min", "p10", "p50", "p90", "max"), np.percentile(v, [0, 10, 50, 90, 100]))})  # noqa: E731
        r["dist"] = dict(visit=q(vis), kills_visit=q(ks), hold=q(holds), area=q(area))
    return r


if __name__ == "__main__":
    sys.exit(__doc__)
