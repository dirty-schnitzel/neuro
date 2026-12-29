"""LEAVING A RAISED PLATFORM on The Murky Swamp II: from the end of the last shot's swing to the last look that stands on it, cut into pieces. One reader for the bot's live
hunts H7 H4 H3 and the user's recordings CF K3 (stall_lib.py), the visits those of likeness_swamp/small.py (401 / 203: the same numbers come out).

    import clear_leave_lib as L;  V = L.visits_of("H7")       # a list of Visit dicts, fields below; L.cache() reads the lot from leave/visits.pkl

A visit: s name, g ground, a b its first and last look, ta tb, nk kills, c its casts [(t, sw, kind, row)], e = the end of the last cast's swing (at most tb), after = tb - e,
how it was left (`how`: rope up, rope down, drop, jump, shot's jump: a jump-shot that\ncomes down elsewhere, walked off, thrown off: a hit with no jump of ours but a shot's), to = the ground stood on next, xe / xo our x at e and at tb, P the pieces {name: seconds}.

THE PIECES of e .. tb, every look in exactly one, the first that fits (by the body on the picture, the same rule for bot and user):
  hit            from a contact until we stand again, 0.25 s at the least
  buff           still, within 0.8 s of a buff's key
  shot's flight  in the air since before e: the last shot's own jump (or fall)
  rope and back  on a rope, or in the air on the way to or from one, and back on this ground
  hop            in the air for another cause, and down on this ground
  first still    standing (under 40 px/s) before the first walk or jump
  later still    standing after it
  walk on        walking toward the point we leave at (xo)
  walk away      walking the other way
"""
import pickle
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import stall_lib as Z  # noqa: E402

Z.B.ROOT = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build")
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\clear\leave")
NAME = {37: "37", 43: "43", 47: "47/83", 83: "47/83", 50: "50", 96: "96/100", 100: "96/100", 17: "G", 60: "G"}
BOT, USER, NEW = ("H7", "H4", "H3"), ("CF", "K3"), ("N1", "N2", "N3", "N4", "N5", "N6")
WT = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees")
ROOTS = {**dict.fromkeys(NEW[:3], WT / "facing-fix"), **dict.fromkeys(NEW[3:], WT / "movement-build")}
for _s in NEW:
    Z.B.MAP[_s], Z.B.HOP[_s], Z.CUT[_s] = 10003111, 91.0, []
PIECES = ["shot's flight", "first still", "later still", "walk on", "walk away", "hop", "rope and back", "hit", "buff"]
WAYS = ["rope up", "rope down", "drop", "jump", "shot's jump", "walked off", "thrown off"]
SLOW = 40.0


def cut(t, g):
    """clear_lib.visits (likeness_swamp): stands of 0.15 s or more, joined until another ground is stood on"""
    v = []
    for i, k in enumerate(g):
        if k is None:
            continue
        if v and v[-1][0] == k:
            v[-1][2] = i
        else:
            v.append([k, i, i])
    out = []
    for q in v:
        if t[q[2]] - t[q[1]] < 0.149:
            continue
        if out and out[-1][0] == q[0]:
            out[-1][2] = q[2]
        else:
            out.append(q)
    return out


def load(s):
    """stall_lib's reader; the hunts N1 .. N6 (clear_leave_dump.py) by the same one"""
    if s in NEW:
        was = Z.OUT, Z.BOTS, Z.B.ROOT
        Z.OUT, Z.BOTS, Z.B.ROOT = OUT, NEW, ROOTS[s]
        z = Z.load(s)
        Z.OUT, Z.BOTS, Z.B.ROOT = was
        return z
    return Z.load(s)


class Src:
    """what the reader needs of a hunt, live or simulated: T x y pl fl, K keys [(down, up, role)], C casts, hits (contact times), kills (times), buffs (key times)"""

    def __init__(self, s):
        z = self.z = load(s)
        self.s, self.T, self.x, self.y, self.pl, self.fl, self.play = s, z.T, z.x, z.y, z.pl, z.fl, z.play
        self.C, self.K, self.buffs = z.C, z.K, z.bufft
        self.g = [NAME.get(int(f)) if p == "s" and q else None for f, p, q in zip(z.fl, z.pl, z.play)]
        self.hit = np.array([h["t"] for h in z.hits])
        self.kill = np.array([t - 0.4 for t, _ in z.exp])
        self.ropes = [(float(a), float(b), float(c)) for a, b, c in zip(z.g.rope_x, z.g.rope_top, z.g.rope_bottom)]
        self.finish()

    def finish(self):
        T, n = self.T, len(self.T)
        a, b = np.searchsorted(T, T - 0.07), np.minimum(n - 1, np.searchsorted(T, T + 0.07))
        self.v = (self.x[b] - self.x[a]) / np.maximum(T[b] - T[a], 1e-3)
        self.dt = np.diff(np.r_[T, T[-1]])

    def at(self, t):
        return min(len(self.T) - 1, max(0, int(np.searchsorted(self.T, t))))

    def down(self, role, a, b):
        return [k for k in self.K if k[2] == role and k[0] <= b and k[1] >= a]


class Sim(Src):
    """a stored simulated hunt (likeness_swamp/runs/*.pkl, user.pkl): its true events; a kill = its last star's arrival, a hit = a touch that took HP"""

    def __init__(self, p):
        d = pickle.load(open(p, "rb"))
        a, ev = d["looks"], d["events"]
        self.s = Path(p).stem
        self.T, self.x, self.y = (np.array([q[k] for q in a], float) for k in (0, 1, 2))
        self.pl, self.fl = np.array([q[3] for q in a], object), np.array([q[4] or -1 for q in a])
        self.play = np.ones(len(a), bool)
        self.g = [NAME.get(int(f)) if p == "s" else None for f, p in zip(self.fl, self.pl)]
        self.hit = np.array([e[1] for e in ev if e[0] == "touch" and e[4]])
        self.kill = np.array([e[1] for e in ev if e[0] == "kill"])
        self.buffs = [e[1] for e in ev if e[0] == "act" and e[2] != "throw"]
        air = {e[2]: e[8] for e in ev if e[0] == "cast"}
        self.C = [(e[1], e[7], "air" if air[e[2]] else "ground", dict(side=e[4], cast=e[2])) for e in ev if e[0] == "cast"]
        self.K, op = [], {}
        for t, k, dn in d["keys"]:
            if dn:
                op.setdefault(k, t)
            elif k in op:
                self.K.append((op.pop(k), t, k))
        self.K.sort()
        dead = {e[3]: e[1] for e in ev if e[0] == "kill"}
        self.born = [(NAME.get(e[6]), e[1], dead.get(e[2], 1e9), e[2]) for e in ev if e[0] == "birth"]
        self.lines, self.ev = d["lines"], ev
        self.finish()


SIM = Path(r"F:\dev\maple-corpus\work\sim\likeness_swamp")


def sim_cache(fresh=False):
    f = OUT / "sim_visits.pkl"
    if fresh or not f.exists():
        got = {}
        for p in sorted((SIM / "runs").glob("as_is_*.pkl")) + [SIM / "user.pkl"]:
            q = Sim(p)
            V = got[p.stem] = visits_of(p.stem, q)
            for v in V:
                for name, t in (("came", v["ta"]), ("at_e", v.get("e", v["tb"])), ("left", v["tb"])):
                    v[name] = sum(g == v["g"] and a <= t and b > t + (0 if name == "came" else 1.0) for g, a, b, _ in q.born)
        pickle.dump(got, open(f, "wb"))
    return pickle.load(open(f, "rb"))


def how(q, b, n):
    """how the ground was left between its last look b and the next stand n"""
    pl, y, T = q.pl[b + 1:n], q.y, q.T
    r = np.flatnonzero(pl == "r") + b + 1
    if len(r):
        return "rope up" if y[r[-1]] < y[b] - 10 else "rope down"
    jump = [k for k in q.K if k[2] == "jump" and T[b] - 0.2 <= k[0] <= T[b] + 0.1]
    if jump and any(k[0] <= jump[-1][0] + 0.05 and k[1] >= jump[-1][0] - 0.05 for k in q.K if k[2] == "down"):
        return "drop"
    shot = jump and any(-0.05 <= c[0] - jump[-1][0] <= 0.25 for c in q.C)      # (a jump-shot's jump, not one made to leave)
    if ((q.hit >= T[b] - 0.15) & (q.hit <= T[n] - 0.05)).any() and y[n] >= y[b] + 20 and (shot or not jump):
        return "thrown off"
    return "shot's jump" if shot else "jump" if jump else "walked off"


def pieces(q, e, b):
    """{piece: seconds} of e .. T[b], and the piece of every look"""
    T, pl = q.T, q.pl
    i0 = q.at(e)
    lab = {}
    xo = q.x[b]
    hits = [h for h in q.hit if e - 0.35 <= h <= T[b]]
    until = -9.0
    # the flights inside
    fly = np.zeros(b + 1 - i0, object)
    i = i0
    while i <= b:
        if pl[i] == "s":
            i += 1
            continue
        j = i
        while j <= b and pl[j] != "s":
            j += 1
        k = i
        while k > 0 and pl[k - 1] != "s":
            k -= 1
        rope = (pl[k:j] == "r").any()
        fly[i - i0:j - i0] = "rope and back" if rope else "shot's flight" if i == i0 and k < i0 else "hop"
        i = j
    moved = False
    for h in hits:                      # a hit: to the next stand after it
        pass
    out = dict.fromkeys(PIECES, 0.0)
    for i in range(i0, b):
        t = T[i]
        for h in hits:
            if h <= t + 1e-9 and h > until - 9 and t - h < 2.0:
                m = q.at(h)
                while m < b and (T[m] < h + 0.25 or pl[m] != "s"):
                    m += 1
                until = max(until, T[m] if T[m] - h < 2.0 else h + 0.25)
        f = fly[i - i0]
        still = abs(q.v[i]) < SLOW
        if t < until:
            w = "hit"
        elif f:
            w = f
            moved = moved or f != "shot's flight"
        elif still and any(0 <= t - k < 0.8 for k in q.buffs):
            w = "buff"
        elif still:
            w = "later still" if moved else "first still"
        else:
            moved = True
            w = "walk on" if (xo - q.x[i]) * q.v[i] > 0 or abs(xo - q.x[i]) < 3 else "walk away"
        lab[i] = w
        out[w] += min(T[i + 1], T[b]) - max(t, e) if i > i0 else T[i + 1] - e
    return out, lab


def visits_of(s, q=None):
    q = q or Src(s)
    T, out = q.T, []
    W = cut(T, q.g)
    for w, (k, a, b) in enumerate(W):
        if w == 0 or w == len(W) - 1 or k == "G" or not q.play[a:b + 1].all() or q.dt[a:b].max(initial=0) > 1.0:
            continue
        ta, tb = T[a], T[b]
        c = [x for x in q.C if ta - 0.25 <= x[0] <= tb]
        nk = int(((q.kill >= ta - 0.3) & (q.kill <= tb + 0.8)).sum())
        n = b + 1
        while n < len(T) - 1 and q.pl[n] != "s":
            n += 1
        v = dict(s=s, g=k, a=a, b=b, ta=ta, tb=tb, nk=nk, c=c, how=how(q, b, n), to=W[w + 1][0], frm=W[w - 1][0], back=w > 1 and W[w - 2][0] == k, tn=float(T[W[w + 1][1]]), tp=float(T[W[w - 1][2]]), xo=float(q.x[b]), n=n, dur=tb - ta)
        if c:
            e = min(c[-1][0] + c[-1][1], tb)
            i = q.at(e)
            v.update(e=e, after=tb - e, xe=float(q.x[i]), ye=float(q.y[i]))
            v["P"], v["lab"] = pieces(q, e, b)
            v["hits"] = [h for h in q.hit if e - 0.35 <= h <= tb + 0.1]
            j = q.at(c[-1][0])
            v["xk"], v["kind"], v["ie"] = float(q.x[j]), c[-1][2], i
            v["speed"] = [abs(float(q.v[m])) for m, w_ in v["lab"].items() if w_ == "walk on"]
            v["keys"] = sorted({k[2] for k in q.K if k[0] <= e + 0.02 and k[1] > e} & {"left", "right"})
        out.append(v)
    return out


def standing_on(q, V):
    """live hunts: the ids of the living mobs seen on the visit's ground when we came (`came`, the first 0.3 s), at the last swing's end (`at_e`) and at the last look on it (`left`, the last 0.3 s; the
    ones seen dying within 1 s are the last star's), and the ones only remembered there (`left_mem`: the tracker's hidden / offscreen)"""
    z, memo = q.z, {}

    def ground(m):
        k = (round(m[2] / 4), round(m[3]))
        if k not in memo:
            memo[k] = NAME.get(z.floor_at(m[2], m[3]))
        return memo[k]

    def ids(t0, t1, g, states):
        return {m[0] for i in range(q.at(t0), q.at(t1) + 1) for m in z.mobs[i] if m[5] in states and m[0] < 100000 and ground(m) == g}

    live = ("live", "hit")
    for v in V:
        g, tb = v["g"], v["tb"]
        dead = {m[0] for i in range(q.at(v["ta"]), q.at(tb + 1.0) + 1) for m in z.mobs[i] if m[5] == "dying"}
        v["came"] = len(ids(v["ta"], v["ta"] + 0.3, g, live))
        v["left_ids"] = ids(tb - 0.3, tb, g, live) - dead
        v["left"] = len(v["left_ids"])
        e = v.get("e", v["ta"])
        v["at_e"] = len(ids(e - 0.1, e, g, live) - dead)
        v["left_mem"] = len(ids(tb - 0.1, tb, g, ("hidden", "offscreen")) - dead - v["left_ids"])


def live_visits(s):
    q = Src(s)
    V = visits_of(s, q)
    standing_on(q, V)
    return V


def cache(fresh=False):
    f = OUT / "visits.pkl"
    if fresh or not f.exists():
        pickle.dump({s: live_visits(s) for s in BOT + USER + NEW}, open(f, "wb"))
    return pickle.load(open(f, "rb"))


def boot(A, B, f, n=2000, seed=1):
    """f(rows A) - f(rows B), visits drawn again: (difference, lo, hi)"""
    r = np.random.default_rng(seed)
    d = [f(A[r.integers(0, len(A), len(A))]) - f(B[r.integers(0, len(B), len(B))]) for _ in range(n)]
    return (f(A) - f(B), *np.percentile(d, [2.5, 97.5]))


if __name__ == "__main__":
    D = cache(True)
    print({s: (len(v), sum(x["nk"] for x in v), round(sum(x.get("after", 0) for x in v), 1)) for s, v in D.items()})
