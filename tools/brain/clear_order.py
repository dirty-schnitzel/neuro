"""THE ORDER OF THE MOBS ON ONE FLOOR (the clearing loop's idea 3): the bot's beside the user's, and what the best order would bring.

    python tools/brain/clear_order.py compare          walking, turns, mobs gone back to, the next target's side, seconds a kill for the same number of mobs
    python tools/brain/clear_order.py best             each visit played again by a small engine, its own order against the best one and against plain rules

THE ENGINE plays a visit's kills only: the same mobs, each where it really stood and walked at that moment of the visit (after its own death: where it fell), each with the shots it really took. The hands:
  a shot        its swing (0.6 s) + the gap to the next one, 0.15 s; another side than the last one: TURN s more; each shot carries us HOP px on toward its side (while the mob is further than NEAR px)
  out of reach  (over REACH px) a walk at 187 px/s until the mob is at REACH, + START s
  the prices are the means of the user's (CF, K3) and the bot's own gaps with no hit in them (clear_order_lib.py's visits), the turn's the user's and the bot's alike: PRICES
  a star takes the nearest mob of the set on that side: so an order is a row of sides, not of mobs
  the end       the walk to where we really left the floor, or not (`exit`)
ITS OWN ORDER = the mobs in the order they were really first shot at, a mob left for another and shot again later in as many pieces; a shot at nobody is left out of every order.
THE BEST = of all rows of sides the shortest (up to 9 kills all of them, above that the 400 best at every step), knowing where every mob will walk, who will be born and where we will leave: a CEILING.
RULES that know nothing ahead: nearest; keep the side (the other side only when nobody is in reach on this one); keep the side to the end (until nobody is left on it); sweep (first those away from the way
  out, then on toward it - it knows the way out); plan (the best order over what is in the picture now, as if every mob stood still, asked again after every kill; the way out not known).

    python tools/brain/clear_order.py sides            how often a shot had mobs in reach on both sides, and which side was taken"""
import sys

import clear_order_lib as O
import numpy as np

WALK, REACH, NEAR = 187.0, 370.0, 130.0
SWING, GAP, TURN, START, HOP = 0.6, 0.15, 0.17, 0.2, 35.0
N = 2000


# ---- what was done ----------------------------------------------------------------------------------------------------------
def rows_of(v) -> dict:
    """The visit's counts"""
    S = [s for s in v.shots if s[3] is not None]
    t = np.arange(v.ta, v.tb + 1e-6, 0.1)
    x = np.interp(t, v.t, v.x)
    walk = float(np.abs(np.diff(x)).sum())
    legs, on, best = 0, 0, x[0]                                 # turns of our way: a leg back of 40 px or more
    for q in x:
        if on >= 0 and q > best or on <= 0 and q < best:
            on, best = (1 if q > best else -1) if on == 0 and abs(q - best) >= 40 else on, q if on or abs(q - best) >= 40 else best
        elif on and (best - q) * on >= 40:
            legs, on, best = legs + 1, -on, q
    turns = sum(p[1] != q[1] for p, q in zip(v.shots, v.shots[1:]))
    new = [(p, q) for p, q in zip(S, S[1:]) if q[3] != p[3]]
    other = sum(q[1] != p[1] for p, q in new)
    back = again = 0
    first = set()
    for s in S:
        if s[3] in first:
            continue
        first.add(s[3])
        tr = v.mobs.get(s[3])
        if tr is None:
            continue
        w = (tr[0] >= v.ta) & (tr[0] <= s[0])
        d = (tr[1][w] - np.interp(tr[0][w], v.t, v.x)) * s[1]
        back += bool(len(d) and d.min() < -60 and d[-1] > 0)
    runs = [s[3] for i, s in enumerate(S) if not i or S[i - 1][3] != s[3]]
    again = len(runs) - len(set(runs))
    return dict(kills=len(v.kills), secs=v.tb - v.ta, walk=walk, legs=legs, turns=turns, new=len(new), other=other, back=back, again=again, aimed=len(first), shots=len(v.shots), n0=v.n0)


# ---- the engine -------------------------------------------------------------------------------------------------------------
class Game:
    def __init__(self, v):
        dead = [i for _, i, n in v.kills if n and i in v.mobs]
        S = [s for s in v.shots if s[3] in dead]
        self.v, self.ids = v, dead
        self.shots = {i: sum(s[3] == i for s in S) for i in dead}
        self.tr = {i: v.mobs[i] for i in dead}
        self.start = v.ta, float(v.x[0])
        self.row = []                                           # its own order: [(mob, shots in a row)]
        for s in S:
            if self.row and self.row[-1][0] == s[3]:
                self.row[-1][1] += 1
            else:
                self.row.append([s[3], 1])
        self.side0 = S[0][1] if S else 0

    def at(self, i, t):
        a, b = self.tr[i]
        return float(np.interp(t, a, b))

    def there(self, i, t):
        return t >= self.tr[i][0][0] - 0.05

    def play(self, t, x, side, i, n):
        """n shots at mob i -> (t, x, side)"""
        t = max(t, float(self.tr[i][0][0]))
        for _ in range(n):
            m = self.at(i, t)
            s = 1 if m >= x else -1
            far = abs(m - x) - REACH
            if far > 0:                                         # to where it will be in reach (it walks too: looked at twice)
                w = far / WALK
                m2 = self.at(i, t + w)
                far = max(0.0, abs(m2 - x) - REACH)
                t, x = t + far / WALK + START, x + s * far
                m = m2
            if side and s != side:
                t += TURN
            t += SWING + GAP
            if abs(m - x) > NEAR:
                x += s * min(HOP, abs(m - x) - NEAR)
            side = s
        return t, x, side

    def end(self, t, x, out):
        return t - self.start[0] + (abs(x - self.v.xo) / WALK if out else 0.0)

    def own(self, out):
        t, x, side = *self.start, 0
        for i, n in self.row:
            t, x, side = self.play(t, x, side, i, n)
        return self.end(t, x, out)

    def rule(self, pick, out):
        t, x, side, left = *self.start, 0, list(self.ids)
        while left:
            here = [i for i in left if self.there(i, t)]
            if not here:
                t = min(float(self.tr[i][0][0]) for i in left)
                continue
            i = pick(self, t, x, side, {j: self.at(j, t) - x for j in here})
            t, x, side = self.play(t, x, side, i, self.shots[i])
            left.remove(i)
        return self.end(t, x, out)

    def best(self, out):
        S = [(self.start[0], self.start[1], 0, frozenset(self.ids))]
        for _ in range(len(self.ids)):
            new = {}
            for t, x, side, left in S:
                here = [i for i in left if self.there(i, t)]
                if not here:
                    t = min(float(self.tr[i][0][0]) for i in left)
                    here = [i for i in left if self.there(i, t)]
                late = [i for i in left if i not in here]
                for s in (-1, 1):
                    q = [(abs(self.at(i, t) - x), i) for i in here if (self.at(i, t) >= x) == (s > 0)]
                    if q:
                        i = min(q)[1]
                        a = (*self.play(t, x, side, i, self.shots[i]), left - {i})
                        k = a[3], a[2], round(a[1] / 5)
                        if k not in new or a[0] < new[k][0]:
                            new[k] = a
                if late:                                        # or wait for the next one to be born
                    i = min(late, key=lambda i: self.tr[i][0][0])
                    a = (*self.play(t, x, side, i, self.shots[i]), left - {i})
                    k = a[3], a[2], round(a[1] / 5)
                    if k not in new or a[0] < new[k][0]:
                        new[k] = a
            S = sorted(new.values(), key=lambda a: a[0])[:2000 if len(self.ids) <= 9 else 400]
        return min(self.end(t, x, out) for t, x, _, _ in S)


def nearest(g, t, x, side, d):
    return min(d, key=lambda i: abs(d[i]))


def keep(g, t, x, side, d):
    a = {i: q for i, q in d.items() if side and q * side >= 0 and abs(q) <= REACH}
    a = a or {i: q for i, q in d.items() if abs(q) <= REACH} or d
    return min(a, key=lambda i: abs(a[i]))


def keep_on(g, t, x, side, d):
    a = {i: q for i, q in d.items() if side and q * side >= 0} or d
    return min(a, key=lambda i: abs(a[i]))


def sweep(g, t, x, side, d):
    way = 1 if g.v.xo >= x else -1
    a = {i: q for i, q in d.items() if q * way < 0} or d
    return min(a, key=lambda i: abs(a[i]))


def plan(g, t, x, side, d):
    """The first mob of the best order over what the picture shows now (650 px), every mob taken to stand still, the way out not known: what a brain that plans perfectly could do."""
    a = {i: q for i, q in d.items() if abs(q) <= O.VIEW_PX} or d
    L, Q = sorted((-q, i) for i, q in a.items() if q < 0)[:8], sorted((q, i) for i, q in a.items() if q >= 0)[:8]
    if not L or not Q:
        return (L or Q)[0][1]
    memo = {}

    def go(i, j, at, s):
        """seconds from offset `at` with i gone on the left, j on the right"""
        if i == len(L) and j == len(Q):
            return 0.0
        k = i, j, round(at / 10), s
        if k not in memo:
            best = 1e9
            for way, q, n in ((-1, L, i), (1, Q, j)):
                if n < len(q):
                    m, shots = way * q[n][0], g.shots[q[n][1]]
                    w = 1 if m >= at else -1
                    far = max(0.0, abs(m - at) - REACH)
                    y = at + w * far
                    c = (far / WALK + START if far else 0.0) + (TURN if s and w != s else 0.0) + shots * (SWING + GAP)
                    y += w * min(shots * HOP, max(0.0, abs(m - y) - NEAR))
                    best = min(best, c + go(i + (way < 0), j + (way > 0), y, w))
            memo[k] = best
        return memo[k]
    cost = {}
    for way, q in ((-1, L), (1, Q)):
        m, shots = way * q[0][0], g.shots[q[0][1]]
        far = max(0.0, abs(m) - REACH)
        y = way * far
        c = (far / WALK + START if far else 0.0) + (TURN if side and way != side else 0.0) + shots * (SWING + GAP)
        y += way * min(shots * HOP, max(0.0, abs(m - y) - NEAR))
        cost[q[0][1]] = c + go(int(way < 0), int(way > 0), y, way)
    return min(cost, key=cost.get)


RULES = {"plan": plan, "nearest": nearest, "keep the side": keep, "keep it to the end": keep_on, "sweep": sweep}


# ---- the tables -------------------------------------------------------------------------------------------------------------
def boot(f, *A, seed=1, n=N):
    """f(the rows of each side, drawn again by visit) -> (value, low, high)"""
    rng = np.random.default_rng(seed)
    v = [f(*(a[rng.integers(0, len(a), len(a))] for a in A)) for _ in range(n)]
    return float(f(*A)), *np.nanpercentile(v, [2.5, 97.5])


SIDES = {O.SWAMP: [("user CF K3", ("CF", "K3")), ("live, old gear", ("H7", "H4", "H3")), ("live, new gear", ("N1", "N2", "N3", "N4", "N5", "N6")), ("simulated step4", ("step4",)), ("simulated base, old claw", ("base_old",))],
         O.LINE1: [("user K1 REF", ("K1", "REF")), ("live L1", ("L1",)), ("simulated step4", ("step4",)), ("simulated base, old claw", ("base_old",))]}
FLOORS = {O.SWAMP: (("raised floors", False), ("the bottom floor", True)), O.LINE1: (("long floors", True),)}


def compare():
    K = ("kills", "secs", "walk", "legs", "turns", "new", "other", "back", "again", "aimed", "n0")
    C = {k: i for i, k in enumerate(K)}
    rate = lambda a, b: lambda r: r[:, C[a]].sum() / max(1, r[:, C[b]].sum())                                                     # noqa: E731
    WHAT = (("seconds a kill", "secs", "kills"), ("px walked a kill", "walk", "kills"), ("our way turned, a kill", "legs", "kills"), ("shots to the other side, a kill", "turns", "kills"),
            ("next target on the other side", "other", "new"), ("a passed mob gone back to, of the mobs shot at", "back", "aimed"), ("left and shot at again later, of them", "again", "aimed"))
    for m, sides in SIDES.items():
        for what, long in FLOORS[m]:
            D = {}
            for n, names in sides:
                r = [rows_of(v) for h in names for v in O.visits(h, m) if v.long == long and v.n0 >= 3]
                D[n] = np.array([[q[k] for k in K] for q in r], float)
            print(f"\n== {m} {what}, visits with 3 mobs or more in the picture at arrival")
            U = D[sides[0][0]]
            for n, r in D.items():
                print(f"  {n:26s}{len(r):5d} visits {int(r[:, 0].sum()):6d} kills, {r[:, C['n0']].mean():.2f} mobs at arrival, {r[:, 0].mean():.2f} kills a visit")
            for name, a, b in WHAT:
                print(f"  {name}")
                for n, r in D.items():
                    v = boot(rate(a, b), r, n=600)
                    d = "" if r is U else "   less the user's, weighed to their mobs at arrival {:+.2f} [{:+.2f}, {:+.2f}]".format(*boot(lambda x, y: weighed(x, y, C, a, b) - rate(a, b)(y), r, U, n=600))
                    print(f"      {n:26s}{v[0]:8.2f} [{v[1]:.2f}, {v[2]:.2f}]{d}")


def weighed(x, y, C, a, b):
    """x's rate as if it met y's numbers of mobs (3, 4, 5, 6 or more)"""
    top = bot = 0.0
    for k in (3, 4, 5, 6):
        q, w = (r[r[:, C["n0"]] == k] if k < 6 else r[r[:, C["n0"]] >= 6] for r in (x, y))
        if len(q) and len(w):
            top, bot = top + len(w) * q[:, C[a]].mean(), bot + len(w) * q[:, C[b]].mean()
    return top / bot if bot else np.nan


def best():
    for m, sides in SIDES.items():
        print(f"\n== {m}: the engine; seconds a kill, its own order less the other one (positive: the other is faster)")
        for n, names in sides:
            V = [v for h in names for v in O.visits(h, m)]
            hunts = {}
            for v in V:
                hunts[v.hunt] = v.seconds
            G = [Game(v) for v in V if sum(1 for _, i, k in v.kills if k) >= 2]
            big = np.array([g.v.n0 >= 3 for g in G])
            long = np.array([g.v.long for g in G])
            kills = np.array([len(g.ids) for g in G], float)
            real = np.array([g.v.tb - g.v.ta for g in G])
            T = {out: {"own": np.array([g.own(out) for g in G]), "best": np.array([g.best(out) for g in G]), **{k: np.array([g.rule(f, out) for g in G]) for k, f in RULES.items()}} for out in (True, False)}
            total = sum(hunts.values())
            t = T[True]["own"]
            print(f"  {n}: {len(V)} visits, {len(G)} with 2 kills or more ({int(kills.sum())} kills of {sum(len(v.kills) for v in V)}); the engine's own order {t.sum() / kills.sum():.2f} s a kill, really {real.sum() / kills.sum():.2f}, r {np.corrcoef(t, real)[0, 1]:.2f}")
            for who, w in (("all of them", np.ones(len(G), bool)), ("3 mobs at arrival, raised / short", big & ~long), ("3 mobs at arrival, long", big & long)):
                if w.sum() < 8:
                    continue
                for k in ("best", *RULES):
                    R = np.c_[T[True]["own"] - T[True][k], T[False]["own"] - T[False][k], kills][w]
                    a, b = (boot(lambda r, c=c: r[:, c].sum() / r[:, 2].sum(), R, n=600) for c in (0, 1))
                    e = [100 * q * R[:, 2].sum() / (total - q * R[:, 2].sum()) for q in a]
                    print(f"      {who:34s}{int(w.sum()):5d}  {k:20s}{a[0]:+.3f} [{a[1]:+.3f}, {a[2]:+.3f}] s a kill; without the way to the exit {b[0]:+.3f}; EXP an hour {e[0]:+.2f} % [{e[1]:+.2f}, {e[2]:+.2f}]", flush=True)


def sides():
    """At a shot at a mob: living mobs of our floor 40 to 370 px off on both sides? And then: the nearest one's side, the last shot's side, the side with fewer mobs of the picture"""
    for m, groups in SIDES.items():
        print(f"\n== {m}")
        for n, names in groups:
            R = []
            for h in names:
                for v in O.visits(h, m):
                    dead = {i: t for t, i, _ in v.kills}
                    for k, s in enumerate(v.shots):
                        if s[3] is None:
                            continue
                        d = [float(np.interp(s[0], a, b)) - s[4] for i, (a, b) in v.mobs.items() if a[0] <= s[0] <= a[-1] + 0.1 and dead.get(i, 1e9) > s[0] + 0.45]
                        q = {w: [e * w for e in d if e * w >= 40] for w in (-1, 1)}
                        both = all(q[w] and min(q[w]) <= REACH for w in q)
                        last = v.shots[k - 1] if k else None
                        fresh = last is None or last[3] != s[3]
                        few = {w: sum(e <= O.VIEW_PX for e in q[w]) for w in q}
                        R.append((both, both and s[1] == min(q, key=lambda w: min(q[w])), last is not None, last is not None and last[1] == s[1], few[1] != few[-1], few[s[1]] < few[-s[1]], fresh))
            R = np.array(R, bool)
            b = R[:, 0]
            f = b & R[:, 6]
            print(f"  {n:26s}{len(R):6d} shots, mobs in reach on both sides at {100 * b.mean():.1f} % of them ({100 * f.sum() / R[:, 6].sum():.1f} % of the shots at a new mob, n {f.sum()}); there: at the nearest {100 * R[f, 1].mean():.0f} %, "
                  f"the last shot's side {100 * R[f & R[:, 2], 3].mean():.0f} %, the side with fewer mobs, where they differ {100 * R[f & R[:, 4], 5].mean():.0f} %")


if __name__ == "__main__":
    {"compare": compare, "best": best, "sides": sides}[sys.argv[1]]()
