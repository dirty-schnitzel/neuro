"""Movement plan, measurement C: a closed-loop simulator of one map for comparing movement policies by EXP an hour. A
prototype for the plan session, not the project's simulator.

    from mv_c_sim import World, Body, Env, run
    r = run(World.get(10003061, facts_name), Body(...), Env(...), policy, seconds=3600, seed=0)

THE WORLD  every floor cut into cells of STEP px, every rope into cells of 20 px; the moves between cells are walking and
  climbing at the character's speeds and the links: running and standing jumps, drops and falls by the game's real flight
  (gravity 2000, cap 670, the character's jump speed: so the user's running jumps to lower floors and falls over a gap are
  there), grabs / ladders / exits / leaps from navmap (built with the character's facts; a grab reaches 30 px farther than
  navmap's, as the user's far catches do). A move's seconds = measurement F's price (a constant + the flight or the climb).
  All pairs of cells: seconds D and the next cell on the way (Floyd-Warshall).
THE MOBS   measurement B's rule: every 7.09 s back to the capacity on points drawn among the free ones; they walk about.
OTHERS     every mob dies at `h_in` a second in view and `h_out` out of view (deaths by "another" in the captures; B's fit);
  mode "spots": the same players as `spots` hunters who each clear one place and move on.
OUR BODY   walks at `walk` x the walk speed; a mob is shootable within 425 px sideways (its body reaches
  into the 400: 43 of the 83 REF kills cast with nothing inside 400 px were at 400-453 px) and -130..+80 px in height from a
  floor, -100..+70 from the feet in the air between floors (measurement A), never from a rope. When the body is free and a
  mob is shootable, the next cast starts after a delay drawn from the user's own (Kaplan-Meier, by what is shootable); the
  cycle is the key gap + the swing; a cast kills with p `kill` (0.55 s after its key); during a cycle on the way
  somewhere we go on at `cyc_v`. A loot run follows a kill with p `loot_p`, once nothing is shootable; `tax` = seconds
  lost to knocks, failed moves and buff casts, drawn as 1 s stops. `leave` = the wait before walking off after a cycle.
WHAT THE POLICY KNOWS  the mobs on the screen now (1366 x 700 around us, held inside the map), the ones it remembers
  (last place and time; forgotten when their place is seen empty) and when each spawn point was last on screen.
  sight="all" shows the whole map.
LEFT OUT   the minimap's cover of the map, the mobs' chase and their touches (in `tax`), HP and MP, stars, other players'
  claims on a mob, a death's place for loot, the camera's lag, mobs crossing to another floor.
"""
import json
import math
import os
import pickle
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")                               # many runs side by side: one thread each
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (HERE, ROOT, ROOT / "tests"):
    sys.path.insert(0, str(p))
WORK = Path("F:/dev/maple-corpus/work/movement-plan")
OUT = WORK / "C"
STEP, RSTEP = 30.0, 20.0
P, LEG, STAND = 7.09, 1.3, .25
SPEED = {14: 139., 19: 112., 21: 112.}
EXP = {14: 28., 19: 41., 21: 45.}
G, VCAP = 2000.0, 670.0
C_JUMP, C_DROP, C_FALL, C_GRAB, C_EXIT = .123, .266, .055, .30, .108       # F/price.json (rope_up 0.408, split)
WALK, LINK = 0, 1
REACH, UP, DOWN, AUP, ADOWN = 425., -130., 80., -100., 70.


def char_facts(name):
    """walk, jump speed, climb of: "none" / "haste" (Beeperz), "final" (Speed 140, Jump 120)"""
    from neuro.track import facts as reg
    if name == "final":
        sys.path.append(str(Path(__file__).resolve().parents[2] / "tests"))
        from sim_bot import final_profile
        f = reg.base()
        reg.add_profile(f, final_profile(), active=("Haste", "Claw Booster"))
    else:
        from neuro import profile
        f = reg.base()
        reg.add_profile(f, profile.load("recorded/Beeperz-2026-12-10"), active=("Haste",) if name == "haste" else ())
    return f


class World:
    _c = {}

    @classmethod
    def get(cls, mid, name="haste"):
        k = (mid, name)
        if k not in cls._c:
            f = OUT / "cache" / f"world_{mid}_{name}.pkl"
            if f.exists():
                cls._c[k] = pickle.loads(f.read_bytes())
            else:
                f.parent.mkdir(parents=True, exist_ok=True)
                cls._c[k] = cls(mid, name)
                f.write_bytes(pickle.dumps(cls._c[k]))
        return cls._c[k]

    def __init__(self, mid, name):
        from neuro.track.facts import nav_of
        from neuro.track.graph import Graph
        from mv_b_capacity import A, forms
        f = char_facts(name)
        self.v, self.vj, self.climb = f["us.walk_speed"], f["us.jump_speed"], f["us.climb_speed"]
        apex = self.vj ** 2 / 2 / G
        g = Graph.for_map(mid, ROOT / "assets" / "mcw", nav=replace(nav_of(f), jump_height=apex - 7, rope_grab=max(80, apex + 3)))
        m = json.loads((A / str(mid) / "map.json").read_text(encoding="utf-8"))
        self.mid, self.name, self.C, self.vr = mid, name, forms(m)["footholds, no walls"][0], m["vrBounds"]
        floors = [int(i) for i in g.ids if i > 0]
        fl = {i: int(g.floor_of([i])[0]) for i in floors}
        first = {}
        for i in sorted(floors):
            first.setdefault(fl[i], i)
        self.rep = {i: first[fl[i]] for i in floors}
        cx, cy, cn, self.c0, self.cnt, self.x0 = [], [], [], {}, {}, {}
        for i in floors:
            pl = g.platforms[i]
            n = max(1, int((pl.right - pl.left - 10) // STEP) + 1)
            xs = np.linspace(pl.left + 5, pl.right - 5, n) if n > 1 else np.array([(pl.left + pl.right) / 2])
            self.c0[i], self.cnt[i], self.x0[i] = len(cx), n, float(xs[0])
            cx += xs.tolist(); cy += [pl.y_at(x) for x in xs]; cn += [i] * n
        self.nf = len(cx)
        for r, rp in enumerate(g.ropes):
            n = max(2, int((rp.bottom - rp.top) // RSTEP) + 1)
            ys = np.linspace(rp.top, rp.bottom, n)
            self.c0[-1 - r], self.cnt[-1 - r], self.x0[-1 - r] = len(cx), n, float(ys[0])
            cx += [rp.x] * n; cy += ys.tolist(); cn += [-1 - r] * n
        self.cx, self.cy, self.cn = np.array(cx, float), np.array(cy, float), np.array(cn, int)
        N = len(cx)
        self.sp = {i: (cx[self.c0[i] + 1] - cx[self.c0[i]] if self.cnt[i] > 1 else 1.0) for i in floors}
        D, NH = np.full((N, N), np.inf), np.tile(np.arange(N)[:, None], (1, N))
        self.kind = {}

        def add(a, b, s, k):
            if a != b and s < D[a, b]:
                D[a, b], NH[a, b], self.kind[(a, b)] = s, b, k
        for i, n in self.cnt.items():
            for q in range(self.c0[i], self.c0[i] + n - 1):
                s = abs(cx[q + 1] - cx[q]) / self.v if i > 0 else abs(cy[q + 1] - cy[q]) / self.climb
                add(q, q + 1, s, "walk" if i > 0 else "climb"); add(q + 1, q, s, "walk" if i > 0 else "climb")
        vj, v = self.vj, self.v
        forbid = {}
        for q in range(self.nf):
            i, x, y = cn[q], cx[q], cy[q]
            for d in (-1, 1):
                n, xl, t = self.arc(g, x, y, d * v, vj)
                if n is not None and n != i:
                    add(q, self.cell(n, xl), C_JUMP + t, "jump")
            n, xl, t = self.arc(g, x, y, 0., vj)
            if n is not None and n != i:
                add(q, self.cell(n, xl), C_JUMP + t, "jump")
        for i in floors:
            pl = g.platforms[i]
            for d, op, x in ((-1, pl.open_left, pl.left), (1, pl.open_right, pl.right)):
                if op:
                    n, xl, t = self.arc(g, x + d, pl.y_at(x), d * v, 0., skip=i)
                    if n is not None:
                        add(self.cell(i, x), self.cell(n, xl), C_FALL + t + 5 / v, "fall")
        for k in g.edges.nav.links:
            if k.src not in self.c0 or k.dst not in self.c0:
                continue
            if k.kind == "walk":
                q = self.cell(k.src, (k.lo + k.hi) / 2)
                add(q, self.cell(k.dst, (k.lo + k.hi) / 2), .01, "walk")
            elif k.kind == "drop":
                for q in self.cells_in(k.src, k.lo, k.hi, 0):
                    n, xl, t = self.arc(g, cx[q], cy[q] + 2, 0., 0., skip=k.src)
                    if n == k.dst:
                        add(q, self.cell(n, xl), C_DROP + t, "drop")
            elif k.kind == "grab":
                r = g.ropes[-1 - k.dst]
                for q in self.cells_in(k.src, k.lo, k.hi, 30 if k.dir else 16):
                    y = min(max(cy[q] - 78, r.top), r.bottom)
                    add(q, self.ycell(k.dst, y), C_GRAB + max(0, abs(cx[q] - r.x) - 45) / v, "grab")
            elif k.kind == "exit":
                add(self.c0[k.src], self.cell(k.dst, g.ropes[-1 - k.src].x), C_EXIT, "exit")
            elif k.kind == "descend":
                add(self.cell(k.src, g.ropes[-1 - k.dst].x), self.ycell(k.dst, g.ropes[-1 - k.dst].top + 20), .3, "descend")
            elif k.kind == "let_go":
                a = self.c0[k.src] + self.cnt[k.src] - 1
                n, xl, t = self.arc(g, cx[a], cy[a], 0., 0.)
                if n is not None:
                    add(a, self.cell(n, xl), .15 + t, "let_go")
            elif k.kind == "leap":
                for q in range(self.c0[k.src], self.c0[k.src] + self.cnt[k.src]):
                    if k.lo - 1 <= cy[q] <= k.hi + 1:
                        t = g.edges.nav.landing(k, cy[q])
                        b = self.cell(k.dst, t) if k.dst > 0 else self.ycell(k.dst, t)
                        add(q, b, .65, "leap")
        np.fill_diagonal(D, 0)
        for k in range(N):
            z = D[:, k:k + 1] + D[k:k + 1]
            b = z < D - 1e-9
            D = np.where(b, z, D)
            NH = np.where(b, NH[:, k:k + 1], NH)
        self.D, self.NH = D.astype(np.float32), NH.astype(np.int32)
        self.px, self.py = np.array(g.spawn_x, float), np.array(g.spawn_y, float)
        self.pk, self.pn = np.array(g.spawn_kind, int), np.array(g.spawn_node, int)
        self.plo = np.array([self.cx[self.c0[n]] + 10 for n in self.pn])
        self.phi = np.array([self.cx[self.c0[n] + self.cnt[n] - 1] - 10 for n in self.pn])
        self.np = len(self.px)
        self.floors = floors
        # what each floor cell reaches: the spawn points of its window (0.75 of the reach), for the policies' beliefs
        F = slice(0, self.nf)
        self.WP = ((np.abs(self.cx[F, None] - self.px[None]) <= .75 * REACH) & (self.py[None] - self.cy[F, None] >= UP)
                   & (self.py[None] - self.cy[F, None] <= DOWN)).astype(np.float32)
        self.segments()

    def segments(self, wid=700.):
        """floors with spawn points cut into pieces of at most `wid` px: the places a policy can name"""
        S = []
        for n in sorted(set(self.pn.tolist())):
            a, b = self.cx[self.c0[n]], self.cx[self.c0[n] + self.cnt[n] - 1]
            k = max(1, int(math.ceil((b - a) / wid)))
            for q in range(k):
                lo, hi = a + (b - a) * q / k, a + (b - a) * (q + 1) / k
                pts = np.nonzero((self.pn == n) & (self.px >= lo - (q == 0) * 50) & ((self.px < hi) | (q == k - 1)))[0]
                if len(pts):
                    S.append(dict(node=int(n), lo=float(lo), hi=float(hi), pts=pts, cell=self.cell(n, (lo + hi) / 2)))
        self.S = S
        self.seg_of_pt = np.zeros(self.np, int)
        for i, s in enumerate(S):
            self.seg_of_pt[s["pts"]] = i

    def cell(self, n, x):
        q = int(round((x - self.x0[n]) / self.sp_(n))) if self.cnt[n] > 1 else 0
        return self.c0[n] + min(max(q, 0), self.cnt[n] - 1)

    def sp_(self, n):
        if not hasattr(self, "sp") or n not in self.sp:
            a = self.c0[n]
            return self.cx[a + 1] - self.cx[a]
        return self.sp[n]

    def ycell(self, n, y):
        a, c = self.c0[n], self.cnt[n]
        return a + int(np.argmin(np.abs(self.cy[a:a + c] - y)))

    def cells_in(self, n, lo, hi, pad):
        a, c = self.c0[n], self.cnt[n]
        return [q for q in range(a, a + c) if lo - pad <= self.cx[q] <= hi + pad]

    @staticmethod
    def arc(g, x, y, vx, v0, skip=None):
        """the real flight (as mv_f_graph.arc): the first surface met coming down -> (node, x, seconds)"""
        t, vy, dt, y00 = 0.0, -v0, 1 / 120, y
        while t < 2.5:
            v2 = min(VCAP, vy + G * dt)
            y2, x2 = y + (vy + v2) / 2 * dt, x + vx * dt
            if vx:
                for w in g.walls:
                    if min(x, x2) < w.x1 < max(x, x2) and w.y1 < y2 < w.y2:
                        x2, vx = x, 0.0
            if v2 > 0:
                k = np.flatnonzero((g.seg_x1 <= x2) & (g.seg_x2 >= x2))
                if len(k):
                    ys = g.seg_y1[k] + (x2 - g.seg_x1[k]) * (g.seg_y2[k] - g.seg_y1[k]) / (g.seg_x2[k] - g.seg_x1[k])
                    hit = [(yy, int(g.seg_node[j])) for yy, j in zip(ys, k) if y - 1e-6 <= yy <= y2 and g.seg_node[j] != skip]
                    if hit:
                        return min(hit)[1], x2, t + dt
            x, y, vy, t = x2, y2, v2, t + dt
        return None, x, t


@dataclass
class Body:
    delay: dict = None                  # class -> the survival curve at 0.05 s steps; None: no delay
    gap: float = .067                   # the chord's jump key -> the cast key, mean
    swing: float = .6
    swing_slow: float = .7              # without the Booster
    kill: float = .865
    walk: float = .88
    cyc_v: float = .92
    loot_p: float = .154
    loot_s: float = .15                 # seconds a kill
    loot_v: float = .68
    tax: float = .028
    leave: float = .116
    over: float = .02
    up: float = 1.0                     # share of the time with Haste and the Booster (100 s up at a time)
    think: float = .3                   # seconds between two looks at the choice


@dataclass
class Env:
    h_in: float = .02
    h_out: float = .025
    spots: int = 0                      # > 0: the others as this many hunters with a place each
    sight: str = "screen"
    offy: float = 480.
    rests: list = field(default_factory=list)
    C: int = 0
    mob_v: float = 1.0
    warm: float = 120.
    ui: tuple = ()                      # the minimap and the like: screen rectangles that hide the mobs under them
    rate: float = 10.8                  # EXP a second a policy starts from as its own average


class View:
    """what a policy sees at a decision (cells are floor cells of the world)"""
    __slots__ = ("w", "t", "cell", "x", "y", "face", "mx", "my", "mk", "mw", "mage", "lt", "D", "goal", "arrived", "body", "area", "env", "rate")


def run(w0, body, env, policy, seconds=3600., seed=0, area=None, w_slow=None, trace=False, start=None, dt=.1):
    """-> dict of rates outside rests. w_slow: the world without Haste, used while the buffs are down (body.up < 1).
    area: a set of floor ids (platform mode; the policy keeps to it)"""
    rng = np.random.default_rng(seed)
    rand = rng.random
    W = w0
    C = env.C or W.C
    sx = np.zeros(C); sy = np.zeros(C); sk = np.zeros(C, int); sn = np.zeros(C, int)
    sv = np.zeros(C); slo = np.zeros(C); shi = np.zeros(C); alive = np.zeros(C, bool); doom = np.full(C, np.inf)
    ser = np.zeros(C, int); nser = 1
    spd = np.array([SPEED.get(int(k), 112.) for k in range(max(30, W.pk.max() + 1))]) * env.mob_v

    def turn(i):
        n = len(i)
        u = rand(n)
        s = spd[sk[i]]
        sv[i] = np.where(u < STAND, 0, np.where(u < STAND + (1 - STAND) / 2, -s, s))

    def fill():
        nonlocal nser
        dead = np.nonzero(~alive)[0]
        if not len(dead):
            return 0, None
        a = alive
        d2 = (W.px[:, None] - sx[a][None]) ** 2 + (W.py[:, None] - sy[a][None]) ** 2
        fr = np.nonzero(~((d2 < 1e4) & (W.pk[:, None] == sk[a][None])).any(1))[0]
        n = min(len(dead), len(fr))
        if not n:
            return 0, None
        p, i = rng.choice(fr, n, replace=False), dead[:n]
        sx[i], sy[i], sk[i], sn[i], slo[i], shi[i] = W.px[p], W.py[p], W.pk[p], W.pn[p], W.plo[p], W.phi[p]
        alive[i], doom[i] = True, np.inf
        ser[i] = np.arange(nser, nser + n)
        nser += n
        turn(i)
        return n, p
    fill()
    if start is None:
        ok = [s for s in W.S if area is None or s["node"] in area]
        cell = ok[int(rng.integers(len(ok)))]["cell"]
    else:
        cell = W.cell(start[1], start[0])
    x, y, node = float(W.cx[cell]), float(W.cy[cell]), int(W.cn[cell])
    vr = env_view(W, env)
    mem, lt = {}, np.full(W.np, -300.)
    t, warm = -env.warm, env.warm
    nxt_round = t + rand() * P
    link = None                                                 # (from cell, to cell, t0, t1, kind)
    cyc_end, cast_key, delay_at, begun = -9e9, None, None, None
    stop_until, stop_v, loot_debt, last_choice, goal, arrived, leave_at = -9e9, 0., 0., -9e9, None, True, -9e9
    st = dict(kills=0, exp=0., casts=0, trip_kills=0, own=0, floors=0, link_s=0., link_cast_s=0., walk_s=0., cyc_s=0., loot_s=0., tax_s=0., idle_s=0.,
              births=0, view=0., play=0., shoot=np.zeros(4), alive=0., decide=0, off=0, deaths=0, off_s=0.)
    seq, marks, tr, hidden = [], [], [], 0.0
    pol = policy(W, body, env, rng, area) if isinstance(policy, type) else policy.make(W, body, env, rng, area)
    v = View()
    face = 1
    link_had_cast = False
    acted = False
    rate = env.rate
    ui = np.array([(a - 20, b - 10, c + 20, d + 25) for a, b, c, d in env.ui], float).reshape(-1, 4)
    ua, ub, uc, ud = ui[:, 0:1], ui[:, 1:2], ui[:, 2:3], ui[:, 3:4]
    ui = len(ui) > 0

    def hid(px, py):
        u, w = px - (vx0 - 50), py - (vy0 - 20)
        return ((u >= ua) & (u <= uc) & (w >= ub) & (w <= ud)).any(0)
    spots = None
    if env.spots:
        spots = [(float(W.px[q]), float(W.py[q]), 0.) for q in rng.integers(W.np, size=env.spots)]
    up_now = True
    upt = t + rand() * 100
    KD = body.delay
    if KD:
        KD = {k: np.array(z)[::-1] for k, z in KD.items()}
        KT = np.arange(len(next(iter(KD.values())))) * .05
    count = lambda: t >= 0
    k3 = 0
    tax_debt, tax_at = 0., 1.
    rests = list(env.rests)
    while t < seconds:
        t += dt
        k3 += 1
        cnt = t >= 0
        # -------------------------------------------------- the world
        if t >= nxt_round:
            n, p = fill()
            nxt_round += P
            if cnt and n:
                st["births"] += int(((W.px[p] > vx0) & (W.px[p] < vx1) & (W.py[p] > vy0) & (W.py[p] < vy1) & ~hid(W.px[p], W.py[p])).sum()) if k3 > 2 else 0
        i = np.nonzero(rand(C) < dt / LEG)[0]
        if len(i):
            turn(i)
        sx += sv * dt
        o = (sx < slo) | (sx > shi)
        if o.any():
            sv[o] = -sv[o]
            np.clip(sx, slo, shi, out=sx)
        d = alive & (doom <= t)
        if d.any():
            alive[d] = False
        vx0, vx1, vy0, vy1 = vr(x, y)
        vis = alive & (sx > vx0) & (sx < vx1) & (sy > vy0) & (sy < vy1)
        if ui:
            vis &= ~hid(sx, sy)
        if spots:
            for q, (ox, oy, tn) in enumerate(spots):
                if t > tn:
                    j = int(rng.integers(W.np))
                    spots[q] = (float(W.px[j]), float(W.py[j]), t + 20 + 40 * rand())
                z = alive & (np.abs(sx - ox) < 400) & (np.abs(sy - oy) < 100)
                z &= rand(C) < 1 - math.exp(-.3 * dt)
                alive[z] = False
        elif env.h_out or env.h_in:
            z = alive & (rand(C) < np.where(vis, env.h_in, env.h_out) * dt)
            if z.any():
                alive[z] = False
        vis &= alive
        if cnt:
            st["alive"] += alive.sum() * dt
        if rests and t >= 0 and rests[0][0] <= t:
            if t < rests[0][1]:
                hidden = 1
                continue
            rests.pop(0)
        if cnt:
            st["play"] += dt
            st["view"] += vis.sum() * dt
        rate -= rate * dt / 120
        tax_debt += body.tax * dt
        # buffs
        if body.up < 1 and t > upt:
            up_now = not up_now if body.up > 0 else False
            upt = t + (100 if up_now else 100 * (1 - body.up) / max(body.up, .01))
            NW = w0 if up_now or w_slow is None else w_slow
            if NW is not W and link is None:
                cell = NW.cell(node, x)
                goal = None
                W = NW
        # -------------------------------------------------- our body: a link under way
        while link is not None and t >= link[3]:
            a, b, t0, t1, kd = link
            if cnt:
                st["link_s"] += t1 - t0
                if link_had_cast:
                    st["link_cast_s"] += t1 - t0
            if W.cn[b] > 0:
                n2 = int(W.cn[b])
                if W.rep[n2] != W.rep.get(node, None):
                    seq.append((t1, W.rep[n2]))
                    if cnt:
                        st["floors"] += 1
                node, x, y, cell, link = n2, float(W.cx[b]), float(W.cy[b]), b, None
                link_had_cast = False
                if t < cyc_end:
                    pass
                elif goal is not None and goal != cell:
                    step = int(W.NH[cell, goal])
                    if W.kind.get((cell, step)) not in ("walk", None):
                        link = begin(W, cell, step, t1, body, rng)
            else:
                g2 = goal if goal is not None else W.S[0]["cell"]
                step = int(W.NH[b, g2])
                link = begin(W, b, step, t1, body, rng)
        air = link is not None
        if air:
            a, b, t0, t1, kd = link
            f = min(max((t - t0) / max(t1 - t0, .01), 0), 1)
            x, y = float(W.cx[a] + (W.cx[b] - W.cx[a]) * f), float(W.cy[a] + (W.cy[b] - W.cy[a]) * f)
        onrope = air and kd not in ("jump", "drop", "fall")
        stopped = t < stop_until
        incyc = t < cyc_end
        # -------------------------------------------------- shooting
        lo, hi = (AUP, ADOWN) if air else (UP, DOWN)
        S = alive & (doom == np.inf) & (np.abs(sx - x) <= REACH) & (sy - y >= lo) & (sy - y <= hi)
        ns = int(S.sum())
        if cnt:
            st["shoot"][min(ns, 3)] += dt
        if ns and not incyc and not onrope and (not stopped or stop_v):
            if delay_at is None:
                if KD is None:
                    delay_at = max(cyc_end, t - dt)
                else:
                    own = int((S & (sn == node)).sum()) if not air else 0
                    c = KD["own2" if own >= 2 else "own1" if own else "else"]
                    j = int(np.searchsorted(c, rand()))              # the survival curve, ascending
                    delay_at = max(cyc_end, t - dt) + max(0., (len(c) - 1 - j) * .05 + .05 * rand())
            if t >= delay_at and not (stopped and not stop_v):
                key = delay_at + body.gap
                cyc_end = key + (body.swing if up_now else body.swing_slow)
                j = np.nonzero(S)[0]
                q = j[np.argmin(np.abs(sx[j] - x))] if rand() < .3 else j[int(rng.integers(len(j)))]
                face = 1 if sx[q] > x else -1
                stop_until = min(stop_until, t)
                if cnt:
                    st["casts"] += 1
                    st["cyc_s"] += cyc_end - delay_at
                    link_had_cast = air
                if rand() < body.kill:
                    rate += EXP[int(sk[q])] / 120
                    doom[q] = key + .55
                    if cnt:
                        st["kills"] += 1
                        st["exp"] += EXP[int(sk[q])]
                        st["trip_kills"] += air
                        st["own"] += (not air) and sn[q] == node
                        marks.append((t, EXP[int(sk[q])]))
                    if rand() < body.loot_p:
                        loot_debt += body.loot_s / body.loot_p
                delay_at = None
                incyc = True
                leave_at = cyc_end + (body.leave * (rand() < .7) / .7)
                last_choice = -9e9
        elif delay_at is not None and not ns:
            delay_at = None
        # -------------------------------------------------- what we know
        if k3 % 3 == 0 or last_choice < -1e9:
            if env.sight == "all":
                mem = {}
                see = alive & (doom == np.inf)
                lt[:] = t
            else:
                see = vis & (doom == np.inf)
                pv = (W.px > vx0) & (W.px < vx1) & (W.py > vy0) & (W.py < vy1)
                if ui:
                    pv &= ~hid(W.px, W.py)
                lt[pv] = t
                if mem:
                    for s, m in list(mem.items()):
                        if (vx0 < m[0] < vx1 and vy0 < m[1] < vy1) or t - m[3] > 60:
                            del mem[s]
                for q in np.nonzero(see)[0]:
                    mem[int(ser[q])] = (sx[q], sy[q], sk[q], t)
        # -------------------------------------------------- lost seconds, loot
        if not air and not incyc and not stopped:
            if loot_debt > 0 and not ns:
                stop_until, stop_v = t + loot_debt, body.loot_v
                if cnt:
                    st["loot_s"] += loot_debt
                loot_debt = 0.
            elif tax_debt > tax_at:
                stop_until, stop_v = t + tax_at, 0.
                if cnt:
                    st["tax_s"] += tax_at
                tax_debt -= tax_at
                tax_at = .3 + rng.exponential(.7)
            stopped = t < stop_until
        # -------------------------------------------------- the choice
        if not air and (t - last_choice >= body.think or arrived and t - last_choice >= .2):
            last_choice = t
            v.rate = rate
            v.w, v.t, v.cell, v.x, v.y, v.face, v.lt, v.goal, v.arrived, v.area = W, t, cell, x, y, face, lt, goal, arrived, area
            if env.sight == "all":
                q = np.nonzero(see & alive)[0]
                v.mx, v.my, v.mk, v.mage = sx[q].copy(), sy[q].copy(), sk[q].copy(), np.zeros(len(q))
            else:
                z = np.array(list(mem.values()), float).reshape(-1, 4)
                v.mx, v.my, v.mk, v.mage = z[:, 0], z[:, 1], z[:, 2].astype(int), t - z[:, 3]
            g2 = pol.choose(v)
            st["decide"] += cnt
            if g2 is not None:
                goal = int(g2)
            arrived = goal is None or goal == cell
        # -------------------------------------------------- walking / the next link
        if not air:
            if area is not None and cnt and W.rep[node] not in area:
                st["off_s"] += dt
            if goal is not None and goal != cell and not (stopped and not stop_v) and t >= leave_at or incyc and goal is not None and goal != cell:
                step = int(W.NH[cell, goal])
                kd = W.kind.get((cell, step))
                if kd == "walk" and W.cn[step] == node:
                    sh = body.cyc_v * (1 if ns == 0 or True else 0) if incyc else body.loot_v if stopped else body.walk
                    dd = 1 if W.cx[step] > x else -1
                    x += dd * W.v * sh * dt
                    a, c = W.c0[node], W.cnt[node]
                    x = min(max(x, W.cx[a]), W.cx[a + c - 1])
                    cell = W.cell(node, x)
                    face = dd
                    arrived = cell == goal
                    if cnt:
                        st["walk_s"] += dt * (not incyc)
                elif not incyc and not stopped:
                    link = begin(W, cell, step, max(t - dt, cyc_end, leave_at if leave_at < t else -9e9) if t - dt < max(cyc_end, leave_at) else t - dt, body, rng)
                    link_had_cast = False
            elif cnt and not incyc and not stopped:
                st["idle_s"] += dt
        if trace and cnt and k3 % 3 == 0:
            tr.append((t, x, y, node, ns, goal))
    pl = st["play"]
    nseq = [n for q, n in seq if q >= 0]
    r = dict(exp_h=st["exp"] / pl * 3600, kills_min=st["kills"] / pl * 60, floors_min=st["floors"] / pl * 60, casts_min=st["casts"] / pl * 60,
             trip_share=st["link_s"] / pl, kills_visit=st["kills"] / max(1, st["floors"] + 1), own=st["own"] / max(1, st["kills"]),
             trip_kills=st["trip_kills"] / max(1, st["kills"]), shoot0=st["shoot"][0] / pl, shoot1=st["shoot"][1] / pl, shoot2=st["shoot"][2] / pl, shoot3=st["shoot"][3] / pl,
             cyc=st["cyc_s"] / pl, walk=st["walk_s"] / pl, loot=st["loot_s"] / pl, tax=st["tax_s"] / pl, idle=st["idle_s"] / pl,
             view=st["view"] / pl, alive=st["alive"] / seconds, births_min=st["births"] / pl * 60, off=st["off_s"] / pl, repeat=repeat(nseq))
    if trace:
        r.update(trace=tr, seq=seq, marks=marks)
    return r


def begin(W, a, b, t0, body, rng):
    s = float(W.D[a, b]) + (body.over if W.cn[a] > 0 else 0)
    return (a, b, t0, t0 + s, W.kind.get((a, b), "walk"))


def env_view(W, env):
    vr = W.vr
    l, r, tp, bt = vr["left"], vr["right"], vr["top"], vr["bottom"]

    def f(x, y):
        cx = min(max(x - 683, l), max(l, r - 1366))
        cy = min(max(y - env.offy, tp), max(tp, bt - 768))
        return cx + 50, cx + 1316, cy + 45, cy + 715
    return f


def repeat(seq, k=3, back=40):
    """the share of 3-floor paths that were walked before within the last `back` floors"""
    n = hit = 0
    for i in range(k, len(seq) - k + 1):
        w = tuple(seq[i:i + k])
        lo = max(0, i - back)
        n += 1
        hit += any(tuple(seq[j:j + k]) == w for j in range(lo, i - k + 1))
    return hit / n if n else float("nan")
