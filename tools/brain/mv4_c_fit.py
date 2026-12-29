"""PLAN-movement MV-4, measurement C, part 3: WHICH FORM OF COMBAT'S HABIT CARRIES TO A CAPTURE LEFT OUT, with the value term in place.
On the records of mv4_c_replay.py (no replay needed). The library: `python tools/brain/mv4_c_tables.py` prints and saves the tables.

THE CHOICE   among the shots on offer at the decision moment, u = V / tau_s - price x touches + kappa x log habit [+ the staying term];
             V = gain0 / rho - secs (seconds of rho), gain0 without the touches; price = touch_s / tau_s. Linear in (1 / tau_s, price, kappa,
             the staying's weights): fitted by Newton on the user's own shot among the offered, a capture weighing 1 / sqrt(its choices)
THE HABIT    log of (the side's share x the kind's share / the side's best kind's), as combat.py; the kind's share from
  A          the table prev | moving | first | band with back-off (alpha 4) - today's form
  B          the same with the TARGET's blows a kill, 1 / 2 / 3 (known to the brain then; not known: 2), between first and band
  B0         ... between prev and moving
  L          no table: a multinomial logit of the kind on prev, moving, first, moving x first, band, log blows, log blows x moving
  L-         L without the blows;  L3: the blows counted to 3 at most;  Lk: the toughest kind's in reach instead of the target's
  B2         B with two classes, 1 blow / 2 or more
STAYING      on an option that ENDS (its own movement, x_end) within 30 px of the last cast's place on the same floor (`keep`), with a live
             mob left on our level in reach; blows = the toughest kind's there (kmax)
  +S         log P(stay) on the keeping options, log P(leave) on the others; P = mv_s2_stay's logit (kmax), weight 1
  +Sw        ... its weight fitted
  +J         keep x (b0 + b1 log kmax), both fitted inside the choice
"""
import pickle
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4\c")
S = ["REF", "JJ2", "M1", "M2", "M3", "K1", "K2", "K3", "K4", "N5"]
FAMILY = {"REF": 1, "K1": 1, "K2": 2, "M1": 3, "M2": 3, "K4": 3, "M3": 4, "K3": 4, "JJ2": 5, "N5": 6}
KINDS = ["jump", "place", "ground", "held", "back"]
ROWS = {"jump": "single.jump.moving", "place": "single.jump.place", "back": "single.jump.back", "ground": "single.ground", "held": "single.hold"}
RI = {ROWS[k]: i for i, k in enumerate(KINDS)}
ALPHA, SPOT = 4.0, 30.0
STAY_B = {}                                     # {family left out: mv_s2_stay's coefficients (kmax)}, set by the caller


def blows(K, kind):
    v = K.get(kind, (None,))[0]
    return 2.0 if v is None else float(v)


def cls(b):
    return 1 if b < 1.5 else 2 if b < 2.5 else 3


def load(s, know="live"):
    """the records as this file reads them: only casts of a kind, ours seen by S2, a tick at their moment"""
    d = pickle.loads((OUT / f"dec_{s}_{know}.pkl").read_bytes())
    R, out = d["recs"], []
    for r in R:
        r["e"] = R[r["k"] + 1] if r["k"] + 1 < len(R) else None
        r["pv"] = R[r["k"] - 1] if r["k"] else None
    for r in R:
        e, p = r["e"], r["pv"]
        near = lambda a, b: abs(a["x"] - b["x"]) <= SPOT and abs(a["gy"] - b["gy"]) <= 30  # noqa: E731
        r["spot_next"] = None if e is None or not e["ok"] or not r["ok"] else near(e, r)
        r["spot_prev"] = None if p is None or not p["ok"] or not r["ok"] else near(p, r)
        if "opts" not in r or not r["ok"] or r["kind"] not in ROWS or r["out"]:
            continue
        r["blk"] = int(r["t"] // 60)
        sh = r["shots"] = [o for o in r["opts"] if o["do"] == "shot"]
        r["y"] = next((i for i, o in enumerate(sh) if o["row"] == ROWS[r["kind"]] and o["side"] == r["f"]), None)
        z = r["sit"]
        kind_of = {m[0]: m[1] for m in r["mobs"]}
        hp_of = {m[0]: m[4] for m in r["mobs"]}
        for o in sh:
            o["ri"] = RI[o["row"]]
            o["b"] = blows(r["K"], kind_of[o["target"]])
            o["hurt"] = hp_of[o["target"]] == hp_of[o["target"]] and hp_of[o["target"]] < 0.999
            prev, mov, first, band = o["ctx"].split("|")
            o["c"] = (prev, mov, first, int(band))
            o["keep"] = p is not None and p["ok"] and z["floor_y"] is not None and abs(o["x_end"] - p["x"]) <= SPOT and abs(z["floor_y"] - p["gy"]) <= 30
            o["own_keep"] = abs(o["x_end"] - o["x"]) <= SPOT
        lv = [] if z["x_cast"] is None or z["floor_y"] is None else [m for m in r["mobs"] if m[5] >= 1 and abs(m[2] - z["x_cast"]) <= z["reach"] and abs(m[3] - z["floor_y"]) <= 40]
        r["lev"] = len(lv)
        r["kmax"] = max((blows(r["K"], m[1]) for m in lv), default=1.0)
        for o in sh:
            o["kmax"] = max(r["kmax"], o["b"])
        if lv:
            dx = [(m[2] - z["x_cast"]) / z["reach"] for m in lv]
            nr = min(map(abs, dx))
            ln = (z["hi"] - z["lo"]) if z["hi"] is not None else 600.0
            r["sx"] = np.array([1, nr < .25, .25 <= nr < .5, len(lv) == 2, len(lv) >= 3, min(dx) < 0 < max(dx), np.log(max(ln, 100) / 600), np.log(r["kmax"])], float)
        out.append(r)
    return out


# ---------------------------------------------------------------- the habit
def chain(o, form):
    p, m, f, b = o["c"]
    k = cls(o["b"])
    return {"A": ((p,), (p, m), (p, m, f), (p, m, f, b)), "B": ((p,), (p, m), (p, m, f), (p, m, f, k), (p, m, f, k, b)),
            "B0": ((p,), (p, k), (p, k, m), (p, k, m, f), (p, k, m, f, b)),
            "B2": ((p,), (p, m), (p, m, f), (p, m, f, min(k, 2)), (p, m, f, min(k, 2), b))}[form]


def table(T, form):
    c = defaultdict(lambda: np.zeros(5))
    for r in T:
        o = r["shots"][r["y"]]
        for key in chain(o, form):
            c[key][o["ri"]] += 1
    return c


def lx(o, blow):
    """blow: "" none, "t" the target's, "c" the target's, counted to 3 at most, "k" the toughest kind's in reach instead"""
    p, m, f, b = o["c"]
    m, f, g, lb = m == "m", f == "f", p == "g", np.log({"t": o["b"], "c": min(o["b"], 3.0), "k": min(o["kmax"], 3.0), "": 1.0}[blow])
    v = [1, g, m, f, m * f, g * m, *[b == j for j in range(5)]]
    return v + [lb, lb * m] if blow else v


def softfit(x, y, w, k=5, l2=2.0):
    """multinomial logit by Newton on the full Hessian (the inputs are few); ridge l2 on all but the constants"""
    n, q = x.shape
    B, Y = np.zeros((q, k)), np.eye(k)[y]
    w = w / w.sum() * n
    reg = np.full((q, k), l2)
    reg[0] = 1e-3
    for _ in range(60):
        e = x @ B
        P = np.exp(e - e.max(1, keepdims=True))
        P /= P.sum(1, keepdims=True)
        g = x.T @ ((P - Y) * w[:, None]) + reg * B
        H = np.zeros((q * k, q * k))
        for a in range(k):
            for b in range(a, k):
                h = (x * (w * P[:, a] * ((a == b) - P[:, b]))[:, None]).T @ x
                H[a * q:(a + 1) * q, b * q:(b + 1) * q] = h
                H[b * q:(b + 1) * q, a * q:(a + 1) * q] = h
        H += np.diag(reg.T.ravel())
        d = np.linalg.solve(H, g.T.ravel()).reshape(k, q).T
        B -= d * min(1.0, 4.0 / max(1e-9, abs(d).max()))
        if abs(d).max() < 1e-6:
            break
    return B


class Habit:
    def __init__(self, form, T, w):
        self.form = form
        if form[0] == "L":
            self.blow = {"L": "t", "L-": "", "L3": "c", "Lk": "k"}[form]
            O = [r["shots"][r["y"]] for r in T]
            self.B = softfit(np.array([lx(o, self.blow) for o in O], float), np.array([o["ri"] for o in O]), w)
        elif form != "0":
            self.t = table(T, form)
        z = [r for r in T if r["facing"] and len({o["side"] for o in r["shots"]}) == 2]
        self.keep = float(np.mean([r["f"] == r["facing"] for r in z])) if z else 0.7

    def kind(self, o):
        if self.form == "0":
            return 0.2
        if self.form[0] == "L":
            e = np.array(lx(o, self.blow), float) @ self.B
            e = np.exp(e - e.max())
            return max(e[o["ri"]] / e.sum(), 1e-3)
        v = 0.2
        for key in chain(o, self.form):
            c = self.t.get(key)
            if c is not None:
                v = (c[o["ri"]] + ALPHA * v) / (c.sum() + ALPHA)
            # (an empty cell leaves the wider one's)
        return v

    def logs(self, r):
        kh = np.array([self.kind(o) for o in r["shots"]])
        sd = np.array([o["side"] for o in r["shots"]])
        top = np.array([kh[sd == x].max() for x in sd])
        sh = np.array([1.0 if not r["facing"] else 1 - self.keep if o["turn"] else self.keep for o in r["shots"]])
        h = sh * kh / top
        return np.log(np.maximum(h / h.max(), 1e-9))


# ---------------------------------------------------------------- the choice
def design(r, hab, stay, fam):
    """a row an option: [V, -touches, log habit, the staying's inputs ...]"""
    sh = r["shots"]
    rho = max(r["rho"], 1e-9)
    X = [np.array([o["gain0"] / rho - o["secs"] for o in sh]), -np.array([float(o["touch"]) for o in sh]), hab.logs(r)]
    if stay:
        k = np.array([float(o["keep"]) for o in sh]) if r["lev"] else np.zeros(len(sh))
        any_ = k.any()
        if stay == "J":
            X += [k, k * np.log(r["kmax"])]
        else:
            p = 1 / (1 + np.exp(-float(r["sx"] @ STAY_B[fam]))) if r["lev"] else 0.5
            X.append((np.where(k > 0, np.log(p), np.log(1 - p)) if any_ else np.zeros(len(sh))))
    return np.stack(X, 1)


def newton(D, y, w, fixed=None, l2=1e-3):
    """max of the weighted conditional log likelihood; fixed {column: value}; -> the coefficients"""
    q = D[0].shape[1]
    n = max(len(d) for d in D)
    X, M = np.zeros((len(D), n, q)), np.full((len(D), n), -np.inf)
    for i, d in enumerate(D):
        X[i, :len(d)], M[i, :len(d)] = d, 0.0
    y = np.asarray(y)
    w = w / w.sum() * len(D)
    b = np.zeros(q)
    b[:3] = 0.25, 1.0, 1.0
    for k, v in (fixed or {}).items():
        b[k] = v
    free = [k for k in range(q) if k not in (fixed or {})]

    def ll(b):
        u = X @ b + M
        top = u.max(1)
        return float((w * (u[np.arange(len(y)), y] - top - np.log(np.exp(u - top[:, None]).sum(1)))).sum()) - l2 * float(b @ b)
    cur = ll(b)
    for _ in range(80):
        u = X @ b + M
        P = np.exp(u - u.max(1, keepdims=True))
        P /= P.sum(1, keepdims=True)
        mu = np.einsum("ij,ijk->ik", P, X)
        g = (w[:, None] * (X[np.arange(len(y)), y] - mu)).sum(0) - 2 * l2 * b
        H = -np.einsum("i,ij,ijk,ijl->kl", w, P, X, X) + np.einsum("i,ik,il->kl", w, mu, mu) - 2 * l2 * np.eye(q)
        d = np.zeros(q)
        d[free] = -np.linalg.solve(H[np.ix_(free, free)], g[free])
        s = 1.0
        while s > 1e-6 and ll(b + s * d) < cur - 1e-12:
            s /= 2
        b = b + s * d
        new = ll(b)
        if abs(new - cur) < 1e-9:
            break
        cur = new
    return b


def fit(D, train, form, stay=None, fixed=None, fam=None, cross=False):
    """(the habit, the coefficients) on the captures `train`. cross: the coefficients on habits whose table left that choice's family out"""
    T = [r for s in train for r in D[s] if r["y"] is not None and len(r["shots"]) > 1]
    T1 = [r for s in train for r in D[s] if r["y"] is not None]
    nT = Counter(r["s"] for r in T1)
    wt = lambda R: np.array([1 / np.sqrt(nT[r["s"]]) for r in R])  # noqa: E731
    hab = Habit(form, T1, wt(T1))
    if cross:
        hs = {f: Habit(form, [r for r in T1 if FAMILY[r["s"]] != f], wt([r for r in T1 if FAMILY[r["s"]] != f])) for f in {FAMILY[s] for s in train}}
        X = [design(r, hs[FAMILY[r["s"]]], stay, fam) for r in T]
    else:
        X = [design(r, hab, stay, fam) for r in T]
    fx = dict(fixed or {})
    if stay == "S":
        fx[3] = 1.0
    b = newton(X, [r["y"] for r in T], wt(T), fx)
    for k in (0, 1, 2):                         # a price or a time with the wrong sign is no price: held at nothing
        if b[k] < 0 and k not in fx:
            fx[k] = 0.0
            b = newton(X, [r["y"] for r in T], wt(T), fx)
    return hab, b


def probs(r, hab, b, stay, fam):
    u = design(r, hab, stay, fam) @ b
    p = np.exp(u - u.max())
    return p / p.sum()
