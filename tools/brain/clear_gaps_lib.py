"""THE GAPS BETWEEN TWO SHOTS ON THE RAISED FLOORS, cut finely: the one reader clear_gaps_*.py share. The visits, the casts and the three kinds of gap (a hit in it, the next shot to the same side, to the
other) are clear_parts.py's own (`rows_of`, `cut`); here every gap stays a row of its own, with the pieces of its time.

    import clear_gaps_lib as G;  h = G.sim("user") | G.sim(7)          # a hunt played again (clear_gaps_replay.py)
    h = G.live("H3") | G.live(r"...\\card_hunt_3", end=995)            # a live one
    G.gaps(h) -> [dict], G.arrivals(h) -> [dict], G.shots(h) -> [dict]

A GAP = the swing's end (`e`) -> the next attack key (`q`). ITS PIECES, one after the other, each look of it in one of them:
  land       in the air at the swing's end, until we stand (or hang)
  none       no mob could have been shot at, from where we were, to either side: every living mob outside the star's band from the floor and from any height of a jump straight up, or its HP are gone by the
             stars in the air. In it `none_walk` (faster than 20 px/s) and `none_still`
  can        from the first look on which one could, on the ground, to the key of the shot: the jump key, or the attack key of a shot from the ground. `can_walk`, `can_still`; `later` = the part of it
             in which none could any more
  lead       the jump key -> the attack key
A simulated hunt: by the world's own test and its truth of what the stars will do. A live one: the same band on the tracker's mobs, no lip, no floor between; a mob counts as gone by our stars when it
is dying or gone within 0.9 s of the look with no later cast at it."""
import bisect
import ctypes
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = Path(__file__).resolve().parent
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\clear\gaps")
SIDE = OUT.parent / "sides" / "9870de023747"
sys.path[:0] = [str(SIDE), str(HERE)]
import clear_parts as P  # noqa: E402
import neuro  # noqa: E402,F401    (the frozen copy's, before any tool puts its own folder first)

assert Path(neuro.__file__).is_relative_to(SIDE)

BAND, BOX_TOP, HALF = (65.0, 400.0, 28.0, 12.25, 0.25), -28.5, {18: 14.0, 29: 43.0}
LIFTS = (0.0, 15.0, 30.0, 45.0, 60.0, 75.0)
WALK = 20.0


def sim(n) -> NS:
    d = pickle.load(open(OUT / "replay" / f"{n}.pkl", "rb"))
    L, ev, us = d["looks"], d["events"], d["us"]
    h = NS(name=str(n), bot=n != "user", live=False, t=np.array([q[0] for q in L]))
    old = _hunt(d)
    h.old = old
    h.x, h.y = np.array([u[4] for u in us]), np.array([u[5] for u in us])
    h.place = np.array([{"stand": "s", "air": "a", "rope": "r"}[u[6]] for u in us])
    h.vx, h.facing = np.array([u[0] for u in us]), np.array([u[1] for u in us])
    h.mobs = d["mobs"]                                           # (id, x, y, node, v, hp, doomed, mask)
    h.keys = _presses(d["keys"])
    h.casts, h.kills, h.hits = [], old.kills, old.hits
    tg = {e[2]: e for e in ev if e[0] == "target"}
    hit = {e[2] for e in ev if e[0] == "hit"}
    acts = [(e[1], e[3], e[2]) for e in ev if e[0] == "act" and e[2] not in ("throw", "punch")]
    punch = {e[2] for e in ev if e[0] == "star" and e[-1] is True}
    for e in ev:
        if e[0] == "cast":
            h.casts.append(dict(t=e[1], sw=e[7], side=e[4], held=e[3], n=e[2], target=tg[e[2]][3] if e[2] in tg else None, d=tg[e[2]][4] if e[2] in tg else None, hit=e[2] in hit, punch=e[2] in punch))
    h.acts = acts
    h.dead = {e[3]: e[1] for e in ev if e[0] == "kill"}
    _kinds(h)
    return h


def _hunt(d) -> "P.Hunt":
    """clear_parts.read_sim on a pickle in hand."""
    import tempfile
    f = Path(tempfile.gettempdir()) / "clear_gaps_one.pkl"
    pickle.dump({k: d[k] for k in ("events", "looks", "keys", "lines", "facts")}, open(f, "wb"), 4)
    return P.read_sim(f)


def _presses(keys) -> dict:
    """role -> [(down, up)]"""
    out, on = {}, {}
    for t, r, down in keys:
        if down and r not in on:
            on[r] = t
        elif not down and r in on:
            out.setdefault(r, []).append((on.pop(r), t))
    for r, t in on.items():
        out.setdefault(r, []).append((t, 1e9))
    return {r: sorted(v) for r, v in out.items()}


def at(h, t) -> int:
    return min(len(h.t) - 1, int(np.searchsorted(h.t, t)))


def _kinds(h) -> None:
    """Each cast's kind by what our body did: hold | ground | place, move, back (a jump-shot that comes down under 32 px from where its key was, on toward its side, or behind) | fall (thrown in a drop or
    a flight begun over 0.5 s before). `jump`: its jump key."""
    J = [a for a, _ in h.keys.get("jump", [])]
    for c in h.casts:
        t = c["t"]
        i = at(h, t)
        k = bisect.bisect_right(J, t + 0.03) - 1
        j = J[k] if k >= 0 and t - J[k] < 0.5 else None
        i2 = at(h, t + 0.12)
        air = h.place[i2] == "a" or h.place[i] == "a"
        c["jump"] = None
        if c.get("held"):
            c["kind"] = "hold"
        elif not air:
            c["kind"] = "ground"
        elif j is None:
            c["kind"] = "fall"
        else:
            c["jump"] = j
            e = i2
            while e < len(h.t) - 1 and h.place[e] == "a" and h.t[e] < t + 1.2:
                e += 1
            dx = (h.x[e] - h.x[at(h, min(j, t))]) * c["side"]
            c["dx"] = float(dx)
            c["kind"] = "move" if dx >= 32 else "back" if dx <= -32 else "place"


def can(h, i) -> tuple:
    """(could a living mob our stars will not kill be shot at to the left, to the right) from where we are at look i"""
    kept = h.__dict__.setdefault("_can", {})
    if i not in kept:
        b = 0
        for m in h.mobs[i]:
            if not m[6]:
                b |= m[7]
        kept[i] = bool(b & 5), bool(b & 10)
    return kept[i]


def nearest(h, i) -> list:
    """[(|dx|, dx, dy, id)] of the living mobs our stars will not kill, within 70 px in height, nearest first"""
    return sorted((abs(m[1] - h.x[i]), m[1] - h.x[i], m[2] - h.y[i], m[0]) for m in h.mobs[i] if not m[6] and abs(m[2] - h.y[i]) <= 70)


def pieces(h, e: float, q: dict) -> dict:
    """The time from e to the key of the cast q."""
    t, key = q["t"], (q["jump"] if q["jump"] is not None and q["jump"] < q["t"] else q["t"])
    key = max(e, key)
    p = dict.fromkeys(("land", "none_walk", "none_still", "can_walk", "can_still", "later", "lead"), 0.0)
    p["lead"] = t - key
    a, b = at(h, e), at(h, key)
    edges = [e, *h.t[a:b], key] if b > a else [e, key]
    idx = [max(0, a - 1), *range(a, b)] if b > a else [max(0, a - 1)]
    landed = seen = False
    first = None
    for i, u, v in zip(idx, edges, edges[1:]):
        if v <= u:
            continue
        if not landed:
            if h.place[i] == "a":
                p["land"] += v - u
                continue
            landed = True
            p["landed"] = u
        c, w = any(can(h, i)), "walk" if abs(h.vx[i]) > WALK else "still"
        if c and not seen:
            seen, first = True, u
        if not seen:
            p["none_" + w] += v - u
        elif c:
            p["can_" + w] += v - u
        else:
            p["later"] += v - u
    p["first"] = first
    return p


def visits(h, floors="raised") -> list:
    """clear_parts.rows_of's visits: [(ground, ta, tb, casts, kills, mobs at arrival, first look, last look)]"""
    o, out = h.old, []
    want = P.grounds(o.map, floors)[2]
    V = P.visits(o.t, o.ground)
    ct = [c["t"] for c in h.casts]
    for n, (k, a, b) in list(enumerate(V))[1:-1]:
        if k not in want or not o.play[a:b + 1].all():
            continue
        ta, tb = float(o.t[a]), float(o.t[b])
        c = h.casts[bisect.bisect_left(ct, ta - P.SHOW_S):bisect.bisect_right(ct, tb)]
        out.append(NS(ground=k, ta=ta, tb=tb, casts=c, kills=int(((o.kills >= ta - P.BEFORE_S) & (o.kills <= tb + P.AFTER_S)).sum()), mobs=int(o.there(k, ta)), n=n, hunt=h.name, was=V[n - 1], next=V[n + 1]))
    return out


def gaps(h, floors="raised") -> list:
    """A dict a gap: v (its visit), w (its length, as clear_parts has it: never under 0), what ("hit", "same", "other"), p, q (the casts), and its pieces"""
    out = []
    for v in visits(h, floors):
        for p, q in zip(v.casts, v.casts[1:]):
            e = min(p["t"] + p["sw"], v.tb)
            w = q["t"] - e
            hit = bool(((h.hits > p["t"]) & (h.hits < q["t"])).any())
            what = "hit" if hit else "same" if q["side"] == p["side"] else "other"
            out.append(dict(v=v, w=max(0.0, w), raw=w, e=e, what=what, p=p, q=q, h=h, **(pieces(h, e, q) if w > 0 else dict.fromkeys(("land", "none_walk", "none_still", "can_walk", "can_still", "later", "lead"), 0.0))))
    return out


# ---- live -------------------------------------------------------------------------------------------------------------------
FOLDERS = {"H7": "20261227_144410_card_hunt_7", "H4": "20261227_171931_card_hunt_4", "H3": "20261227_235214_card_hunt_3", "N3": "20261228_235323_card_hunt_3", "N1": "20261229_002217_card_hunt_1",
           "N2": "20261229_002853_card_hunt_2"}              # N*: since MV-4f, another gear
ENDS = {"N3": 995.0}


def _in(d: float, half: float, feet: float) -> bool:
    x0, x1, up, h0, widen = BAND
    lo, hi = d - half, d + half
    if hi < x0 or lo > x1:
        return False
    h = h0 + widen * (min(hi, x1) - x0)
    return feet + BOX_TOP <= -up + h and feet >= -up - h


def live(name: str) -> NS:
    """H7 H4 H3 N3 N1 N2 (the bot) or CF K3 (the user), through clear_parts.read_live and stall_lib.py: times on the picture's clock."""
    folder = P.HUNTS / "runs" / "card_hunt" / FOLDERS[name] if name in FOLDERS else None
    spec = name if name in P.KNOWN else str(folder)
    old = P.read_live(spec)
    import stall_lib as Z
    z = Z.load(name if name in P.KNOWN else folder.name)
    if name in ENDS:
        old.play[old.t > ENDS[name]] = False
    h = NS(name=name, bot=folder is not None, live=True, t=z.T, x=z.x, y=z.y, place=np.asarray(z.pl, str), old=old, kills=old.kills, hits=old.hits, folder=folder, z=z)
    n = len(z.T)
    a, b = np.maximum(0, np.arange(n) - 2), np.minimum(n - 1, np.arange(n) + 2)
    h.vx = (z.x[b] - z.x[a]) / np.maximum(z.T[b] - z.T[a], 1e-3)
    h.keys = {}
    for d, u, r in z.K:
        h.keys.setdefault(r, []).append((d, u))
    h.casts = []
    for t, sw, _, c in z.C:
        k = str(c["asked"])
        h.casts.append(dict(t=float(t), sw=float(sw), side=c.get("side") or 1, held=k.startswith("held") if name in ("CF", "K3") else k.startswith("hold"), n=len(h.casts) + 1, target=c.get("mob"), d=None, hit=None, punch=False, res=c.get("res")))
    if h.bot:                                                    # (the log names a planted key's second cast after the press that began it)
        A = h.keys.get("attack", [])
        for p, q in zip(h.casts, h.casts[1:]):
            q["held"] = any(a < p["t"] + 0.2 and b > q["t"] - 0.02 for a, b in A if abs(a - p["t"]) < 3) and q["t"] - p["t"] - p["sw"] < 0.05
    died, shot = {}, {}
    for i, q in enumerate(z.mobs):
        for m in q:
            if m[5] == "dying":
                died.setdefault(m[0], z.T[i])
    ct = [c["t"] for c in h.casts]
    for m, t in died.items():
        k = bisect.bisect_right(ct, t - 0.35) - 1
        shot[m] = ct[k] if k >= 0 and t - ct[k] < 1.3 else t
    h.mobs = _Masks(z, died, shot)
    _kinds(h)
    return h


class _Masks:
    """h.mobs of a live hunt, made when asked for."""

    def __init__(self, z, died, shot):
        self.z, self.died, self.shot, self.kept = z, died, shot, {}

    def __getitem__(self, i):
        if i not in self.kept:
            z, t, out = self.z, self.z.T[i], []
            for m in z.mobs[i]:
                if m[5] not in P.LIVE:
                    continue
                dx, dy, half, bits = m[2] - z.x[i], m[3] - z.y[i], HALF.get(m[1], 25.0), 0
                if abs(dx) < 460 and abs(dy) < 260:
                    for up in LIFTS:
                        for side, bit in ((-1, 1), (1, 2)):
                            if dx * side > 0 and _in(dx * side, half, dy + up):
                                bits |= bit * 4 if up else bit
                out.append((m[0], m[2], m[3], None, m[6], None, m[0] in self.died and self.shot[m[0]] <= t < self.died[m[0]], bits))
            self.kept[i] = out
        return self.kept[i]
