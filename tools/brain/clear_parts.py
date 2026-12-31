"""WHERE THE SECONDS A KILL GO ON THE RAISED PLATFORMS: the bot beside the user, for live hunts, for simulated ones, and for both side by side.

    python tools/brain/clear_parts.py --bot SPEC [SPEC ...] --user SPEC [...] [--beside-bot SPEC ... --beside-user SPEC ...] [--floors raised|short|long|all] [--seeds]

SPEC   H7 H4 H3 CF K3     the live hunts and recordings of tools/brain/stall_lib.py
       a folder           a live hunt's (ticks.jsonl, keys.jsonl, log.txt); its rows are kept once read (OUT\\cache)
       *.pkl              a simulated hunt (a glob is taken): events, looks, keys, facts, and `mobs` when clear_runs.py made it
       *.jsonl            a hunt somebody played in the simulator's window (work\\sim\\play)
--beside-*  a second pair of sides (live beside simulated): is the bot's excess there too, and by how much do the two differ
--seeds     a row a hunt as well

A VISIT = a stay on one ground: stands of 0.15 s or more, joined until another ground is stood on; the first and the last of a hunt are left out, and so is one with a pause, a rest or a hole in it.
Its time is cut at the casts, as likeness_swamp\\small.py cuts it (the session of 2026-12-28, whose table this gives again):
  to the first shot | swings | the gap from a swing's end to the next key: with a hit on us in it; else, by the mobs within 300 px and 70 in height at the swing's end: one ahead / only behind / none
  | after the last shot's swing. Kills = the EXP steps (live) or the deaths (simulated) from 0.3 s before the visit to 0.8 s after it.
What that table mixes is told apart under it (the session that made it, 2026-12-29):
  NO SHOT AT ALL        the visits without one: small.py counts them whole as "to the first shot"
  THROWN OFF            the time after the last shot where a hit ended the visit: the hit comes before we stand elsewhere, on no rope yet, our feet not under the ground we left
  A CLIMB THAT CAME BACK   from the first look on a rope with no shot of the visit after it, until we leave for good: up a rope, off it again and down onto the ground we came from (a mob at its top)
  THE NEXT SHOT         the gap without a hit by the side of the shot that ends it: the same, or the other (a turn). To be had from every hunt, also from one that kept no mobs
  A SHOT                the gaps in seconds a shot, for hunts that need another number of casts a kill (another gear)
  A VISIT               the same parts in seconds a visit; the difference a kill cut into "fewer kills a visit" (what comes once a visit is shared by fewer) and "slower"
  THE SAME MOBS         visits by the live mobs on the ground at arrival, 0 1 2 3 4+; and the bot's visits weighed so that they meet as many mobs as the user's

THE GROUNDS come from the map alone (neuro.sim.measures.grounds: floors a plain walk joins are one). RAISED = another floor lies under half its length or more, and a mob is born on it. On The Murky
Swamp II that is small.py's list (37, 43, 47/83, 50, 96/100; 17/60 is the bottom). On Line 1 <Area 1> it holds a floor of 3,490 px too (273), so --floors: short = raised and under 600 px,
long = raised and more. A ground where no mob is born (a crate, a step) ends a visit as any other and is itself not counted.

LIVE AND SIMULATED are not read alike in three things: the mobs at arrival are, live, the ones in the picture the tracker holds, and simulated all that stand on the ground; a punch is a cast in the
simulator and in the bot's log, not in the user's recordings; the user's hits live were read by eye, the bot's from the HP."""
import argparse
import bisect
import ctypes
import functools
import glob
import json
import pickle
import re
import sys
from pathlib import Path
from typing import NamedTuple

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for _p in (str(ROOT), str(HERE)):
    if _p not in sys.path:
        sys.path.append(_p)
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\clear")
HUNTS = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build")       # where stall_lib's three hunts lie
KNOWN = ("H7", "H4", "H3", "CF", "K3")
LIVE = ("live", "hit", "tentative")
VISIT_S, SHOW_S, BEFORE_S, AFTER_S = 0.149, 0.25, 0.3, 0.8
REACH_PX, LEVEL_PX, HOLE_S, ARRIVAL_S, LONG_PX = 300.0, 70.0, 0.5, 0.3, 600.0
UNDER_PX, THROW_S = 12.0, 2.5

SMALL = ("to the first shot", "swings", "gap: hit", "gap: mob ahead", "gap: mob behind only", "gap: none in reach", "after the last shot")
APART = ("no shot at all", "to the first shot, visits with one", "swings", "gap: hit", "gap: the next shot to the same side", "gap: the next shot to the other side", "after the last shot, by himself", "after the last shot, thrown off", "a climb that came back, no shot after")
ONCE = ("no shot at all", "to the first shot, visits with one", "after the last shot, by himself", "after the last shot, thrown off", "a climb that came back, no shot after")      # what comes once a visit
GAPS = ("gap: hit", "gap: the next shot to the same side", "gap: the next shot to the other side")
COLUMNS = tuple(dict.fromkeys(SMALL + APART)) + ("visits", "visits without a shot", "visits thrown off", "seconds", "shots", "kills", "mobs at arrival")
AT = {k: i for i, k in enumerate(COLUMNS)}
MOST = 4                                    # "4+" mobs at arrival


class Hunt(NamedTuple):
    """One hunt, however it was had. Arrays a look; the mobs as functions of a look's index (None: not kept)."""
    name: str
    map: int
    t: np.ndarray
    x: np.ndarray
    y: np.ndarray
    place: np.ndarray                       # "s" "a" "r"
    ground: list                            # a ground's number, or None
    play: np.ndarray
    casts: list                             # [(t, swing, side)]
    kills: np.ndarray
    hits: np.ndarray
    near: object                            # i -> [dx] of the live mobs near us in height, within REACH_PX
    there: object                           # (ground, t) -> live mobs on it


# ---- the pure part ----------------------------------------------------------------------------------------------------------
def visits(t, ground) -> list:
    """[(ground, first look, last look)]: stands of 0.15 s or more, joined until another ground is stood on."""
    seq, out = [], []
    for i, k in enumerate(ground):
        if k is None:
            continue
        if seq and seq[-1][0] == k:
            seq[-1][2] = i
        else:
            seq.append([k, i, i])
    for q in seq:
        if t[q[2]] - t[q[1]] < VISIT_S:
            continue
        if out and out[-1][0] == q[0]:
            out[-1][2] = q[2]
        else:
            out.append(q)
    return [tuple(q) for q in out]


def cut(ta: float, tb: float, casts: list, hits=(), near=lambda t: None) -> dict:
    """A visit's seconds by SMALL's and APART's parts, but what becomes of the time after the last shot is told by `after`. casts: [(t, swing, side)] in it; near(t) -> [dx] of the mobs or None."""
    v = dict.fromkeys(SMALL + APART, 0.0)
    if not casts:
        v["to the first shot"] = v["no shot at all"] = tb - ta
        return v
    v["to the first shot"] = v["to the first shot, visits with one"] = max(0.0, casts[0][0] - ta)
    hits = np.asarray(hits, float)
    for p, q in zip(casts, list(casts[1:]) + [None]):
        e = min(p[0] + p[1], tb)
        v["swings"] += max(0.0, e - max(p[0], ta))
        if q is None:
            v["after the last shot"] = max(0.0, tb - e)
            break
        if q[0] < e:
            v["swings"] -= e - q[0]
        w = q[0] - e
        if w <= 0:
            continue
        if ((hits > p[0]) & (hits < q[0])).any():
            v["gap: hit"] += w
            continue
        side = p[2] or 1
        v["gap: the next shot to the same side" if (q[2] or 1) == side else "gap: the next shot to the other side"] += w
        m = near(e)
        if m is None:
            for k in ("gap: mob ahead", "gap: mob behind only", "gap: none in reach"):
                v[k] = np.nan
        else:
            v["gap: mob ahead" if any(d * side > 0 for d in m) else "gap: mob behind only" if m else "gap: none in reach"] += w
    return v


def thrown_off(tb: float, y0: float, until: float, hits, y_at, rope_at) -> bool:
    """Did a hit end the visit that was last stood on at tb, height y0? `until`: when we stand elsewhere. A hit while we climb away or already fall below that ground ended nothing."""
    for h in hits:
        if tb - 0.15 < h < min(until, tb + THROW_S):
            return not rope_at(tb, h) and y_at(h) <= y0 + UNDER_PX
    return False


def row(v: dict, seconds: float, shots: int, kills: int, mobs: float, thrown: bool, climbed: float = 0.0) -> np.ndarray:
    """A visit as a line of COLUMNS. `climbed`: the seconds at its end from the first look on a rope with no shot after it (rows_of)."""
    a = v["after the last shot"]
    if shots:
        climbed = min(climbed, a)
        a -= climbed
    v = {**v, "no shot at all": v["no shot at all"] - (0.0 if shots else climbed), "a climb that came back, no shot after": climbed, "after the last shot, by himself": 0.0 if thrown else a, "after the last shot, thrown off": a if thrown else 0.0, "visits": 1, "visits without a shot": not shots, "visits thrown off": thrown,
         "seconds": seconds, "shots": shots, "kills": kills, "mobs at arrival": mobs}
    return np.array([v[k] for k in COLUMNS], float)


def rows_of(h: Hunt, floors: set) -> np.ndarray:
    """A line of COLUMNS a visit of these grounds."""
    out, V = [], visits(h.t, h.ground)
    at = lambda t: min(len(h.t) - 1, int(np.searchsorted(h.t, t)))                                  # noqa: E731
    rope = lambda a, b: bool((h.place[at(a):at(b) + 1] == "r").any())                               # noqa: E731
    ct = [c[0] for c in h.casts]
    for (k, a, b), after in list(zip(V, V[1:]))[1:]:
        if k not in floors or not h.play[a:b + 1].all():
            continue
        ta, tb = float(h.t[a]), float(h.t[b])
        c = h.casts[bisect.bisect_left(ct, ta - SHOW_S):bisect.bisect_right(ct, tb)]
        kills = int(((h.kills >= ta - BEFORE_S) & (h.kills <= tb + AFTER_S)).sum())
        v = cut(ta, tb, c, h.hits, lambda t: h.near(at(t)))
        last = at(min(c[-1][0] + c[-1][1], tb)) if c else a
        up = np.flatnonzero(h.place[last:b + 1] == "r")
        out.append(row(v, tb - ta, len(c), kills, h.there(k, ta), thrown_off(tb, float(h.y[b]), float(h.t[after[1]]), h.hits, lambda t: float(h.y[at(t)]), rope),
                       tb - float(h.t[last + up[0]]) if len(up) else 0.0))
    return np.array(out, float).reshape(-1, len(COLUMNS))


# ---- the sums ---------------------------------------------------------------------------------------------------------------
def a_kill(S) -> np.ndarray:
    """Sums (.. x COLUMNS) -> every column a kill."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return S / S[..., AT["kills"], None]


def fewer_or_slower(b, u) -> tuple:
    """(because of fewer kills a visit, because slower) of the difference b - u in seconds a kill. b, u: sums or a set of them. What comes once a visit costs a kill more when a visit has fewer kills:
    that share is the first; what is left - longer once a visit, longer from shot to shot - the second."""
    o = [AT[k] for k in ONCE]
    n = AT["visits"]
    with np.errstate(divide="ignore", invalid="ignore"):
        ob, ou = b[..., o].sum(-1) / b[..., n], u[..., o].sum(-1) / u[..., n]
        kb, ku = b[..., n] / b[..., AT["kills"]], u[..., n] / u[..., AT["kills"]]                  # (visits a kill)
        fewer = (ob + ou) / 2 * (kb - ku)
        return fewer, a_kill(b)[..., AT["seconds"]] - a_kill(u)[..., AT["seconds"]] - fewer


def strata(A) -> np.ndarray:
    """The rows' classes by the mobs at arrival, 0 .. MOST."""
    return np.minimum(A[:, AT["mobs at arrival"]], MOST).astype(int)


def as_met(b, u) -> np.ndarray:
    """b's sums (.. x classes x COLUMNS) weighed so that its visits meet mobs as often as u's do."""
    n = AT["visits"]
    with np.errstate(divide="ignore", invalid="ignore"):
        w = np.where(b[..., n] > 0, u[..., n] / b[..., n], 0.0)
    return (b * w[..., None]).sum(-2)


def by_class(A, weights) -> np.ndarray:
    """The sums of A's rows by class, each row `weights` (draws x rows) times -> draws x classes x COLUMNS"""
    s = strata(A)
    return np.stack([weights[:, s == j] @ A[s == j] for j in range(MOST + 1)], 1)


def drawn(A, n: int, rng) -> np.ndarray:
    """n draws of A's visits, summed by class."""
    return by_class(A, rng.multinomial(len(A), np.full(len(A), 1 / len(A)), size=n).astype(float))


# ---- the grounds ------------------------------------------------------------------------------------------------------------
@functools.lru_cache(16)
def grounds(map_id: int, which: str = "raised") -> tuple:
    """({node: ground number}, {number: name}, the numbers counted)"""
    from neuro.brain.utility.places import Places
    from neuro.config import Config
    from neuro.sim.world import ASSETS
    from neuro.track.graph import Graph
    g = Graph.for_map(map_id, ASSETS, edges=False)
    P = Places(g, Config().utility)
    born, of = [P.ground_of(int(n)) for n in g.spawn_node], {int(n): k for k, q in enumerate(P.grounds) for n in q.nodes}
    want = set()
    for k, q in enumerate(P.grounds):
        up = [any(b not in q.nodes and o.left <= x <= o.right and o.y_at(x) > g.platforms[a].y_at(x) + 4 for b, o in g.platforms.items())
              for a in q.nodes for x in np.arange(g.platforms[a].left, g.platforms[a].right + 1, 5.0)]
        raised, long = bool(up) and np.mean(up) >= 0.5, q.length >= LONG_PX
        if k in born and (which == "all" or raised and (which == "raised" or (which == "long") == long)):
            want.add(k)
    return of, {k: "/".join(map(str, q.nodes)) for k, q in enumerate(P.grounds)}, want


# ---- the readers ------------------------------------------------------------------------------------------------------------
def _dump(folder: Path) -> Path:
    """A live hunt's folder cut down to what stall_lib reads (stall_dump.py's rows); kept."""
    f = folder / "ticks.jsonl"
    to = OUT / "cache" / str(f.stat().st_size) / f"{folder.name}.pkl"
    if to.exists():
        return to
    rows = []
    for ln in open(f, encoding="utf-8"):
        try:
            r = json.loads(ln)
        except json.JSONDecodeError:                # (a hunt cut in the middle of a line)
            break
        o, tm = r["obs"], r["timings"]
        u, tr = tm.get("u") or {}, tm.get("track") or {}
        us = tr.get("us")
        rows.append(dict(mode=r["mode"], t=o["t"], me=tuple(us[:2]) if us and us[0] is not None else tuple(o["me_map"]) if o.get("me_map") else None, place=us[2] if us else None, hp=o.get("hp_now"),
                         exp=o.get("exp_points"), cam=o.get("cam"), fg=u.get("fg"), mobs=[tuple(m) for m in tr.get("mobs") or []],
                         omobs=[(m["id"], m["mob"], m["x"], m["y"], m["state"], m["vx"], m["platform"], m.get("unseen")) for m in o.get("mobs") or []]))
    keys = [json.loads(x) for x in open(folder / "keys.jsonl", encoding="utf-8") if x.endswith("\n")]
    to.parent.mkdir(parents=True, exist_ok=True)
    pickle.dump(dict(rows=rows, keys=keys, run=str(folder.resolve())), open(to, "wb"), 4)
    return to


class _Half(dict):
    def __missing__(self, k):
        return 25.0


def read_live(spec: str) -> Hunt:
    """A live hunt or recording through stall_lib.py. A pause (no look, or none of the bot's, for HOLE_S) and a rest are no play."""
    import stall_lib as Z
    B, given, name = Z.B, Z.OUT, spec
    B.ROOT, B.HALF = HUNTS, _Half(B.HALF)
    if spec not in KNOWN:
        folder = Path(spec)
        file, name = _dump(folder), folder.name
        head = (folder / "log.txt").read_text(encoding="utf-8", errors="replace")[:4000]
        B.MAP[name], B.HOP[name] = int(re.search(r"\bmap (\d+)", head)[1]), 91.0
        Z.OUT = file.parent
        if name not in Z.BOTS:
            Z.BOTS, Z.CUT[name] = (*Z.BOTS, name), []
    try:
        z = Z.load(name)
    finally:
        Z.OUT = given
    of = grounds(B.MAP[name])[0]
    play = z.play.copy()
    for i in np.flatnonzero(np.diff(z.T) > HOLE_S):
        play[i:i + 2] = False
    # the bot's own log says its hits (runtime/hits.py; when the HP fell): it knows what the pet's potion gives, where cf_bot_lib.py's reader has a number for the potion of 2026-12-27
    hits = np.array([h["t"] for h in z.hits] if spec in KNOWN else sorted(float(t) - B.CONTACT for t in re.findall(r"hit on us at ([\d.]+) s", z.log)))
    kept = {}

    def on(x, y):
        k = round(x / 6), round(y / 4)
        if k not in kept:
            kept[k] = of.get(int(z.floor_at(x, y)))
        return kept[k]

    def there(k, t):
        return max(sum(m[5] in LIVE and on(m[2], m[3]) == k for m in z.mobs[z.at(q)]) for q in t + np.arange(0, ARRIVAL_S + 0.01, 0.1))
    return Hunt(name, B.MAP[name], z.T, z.x, z.y, np.asarray(z.pl, str), [of.get(int(f)) if p == "s" and q else None for f, p, q in zip(z.fl, z.pl, play)], play,
                [(c[0], c[1], c[3].get("side") or 1) for c in z.C], np.array([t - 0.4 for t, _ in z.exp]), hits,
                lambda i: [m[2] - z.x[i] for m in z.mobs[i] if m[5] in LIVE and abs(m[3] - z.y[i]) <= LEVEL_PX and abs(m[2] - z.x[i]) <= REACH_PX], there)


def read_play(path: Path) -> dict:
    """A hunt played in the simulator's window, as a pickle of clear_runs.py holds one: a look 30 times a second out of the pictures' rows, the floor under us by the map's lines."""
    from neuro.sim.world import ASSETS
    from neuro.nav.body import Terrain
    from neuro.track.graph import Graph
    head, end, ev, keys, P = None, None, [], [], []
    for ln in open(path, encoding="utf-8"):
        r = json.loads(ln)
        head, end = r.get("head", head), r.get("end", end)
        if "e" in r:
            ev.append(tuple(r["e"]))
        elif "k" in r:
            keys.append((r["k"][0], r["k"][2], bool(r["k"][3])))
        elif "p" in r:
            P.append(r["p"])
    map_id = head["settings"]["map"]
    fl = Terrain(Graph.for_map(map_id, ASSETS, edges=False)).floors
    T, looks, seconds = [p[0] for p in P], [], end["seconds"] if end else P[-1][0]
    for i in range(int(seconds * 30)):
        p = P[min(len(P) - 1, bisect.bisect_left(T, i / 30))]
        pl = "s" if p[3] == "stand" else "r" if p[3] == "rope" else "a"
        d, n = min(((abs(f.y(p[1]) - p[2]), k) for k, f in fl.items() if f.left - 1 <= p[1] <= f.right + 1), default=(9, 0)) if pl == "s" else (9, 0)
        looks.append((i / 30, p[1], p[2], pl, n if d < 3 else 0, 0, 0, False))
    return {"events": ev, "looks": looks, "keys": keys, "lines": [], "facts": {"map": map_id, "seconds": seconds}}


def read_sim(path) -> Hunt:
    """A simulated hunt. All of it is known: the mobs from their births and deaths; where each is only when the run kept it (`mobs`: how many a look, and their dx, dy to us)."""
    from neuro.sim import measures as M
    path = Path(path)
    d = read_play(path) if path.suffix == ".jsonl" else pickle.load(open(path, "rb"))
    L, ev, m = d["looks"], d["events"], d.get("mobs")
    of = grounds(d["facts"]["map"])[0]
    t, play = np.array([q[0] for q in L]), np.ones(len(L), bool)
    for a, b in M.rests(d["keys"], float(t[-1])):
        play[(t >= a) & (t < b)] = False
    back = [e[1] for e in ev if e[0] == "back"]
    for e in ev:
        if e[0] == "death":
            play[(t >= e[1]) & (t < next((b for b in back if b > e[1]), 1e9))] = False
    dead = {e[3]: e[1] for e in ev if e[0] == "kill"}
    born = [(of.get(e[6]), e[1], dead.get(e[2], 1e9)) for e in ev if e[0] == "birth"]
    ends = np.cumsum(m["n"]) if m else None

    def near(i):
        if m is None:
            return None
        s = slice(int(ends[i] - m["n"][i]), int(ends[i]))
        dx, dy = m["dx"][s], m["dy"][s]
        return dx[(np.abs(dy) <= LEVEL_PX) & (np.abs(dx) <= REACH_PX)].tolist()
    return Hunt(path.stem, d["facts"]["map"], t, np.array([q[1] for q in L], float), np.array([q[2] for q in L], float), np.array([q[3] for q in L]),
                [of.get(q[4]) if q[3] == "s" and w else None for q, w in zip(L, play)], play, [(e[1], e[7], e[4]) for e in ev if e[0] == "cast"], np.array([e[1] for e in ev if e[0] == "kill"]),
                np.array([e[1] for e in ev if e[0] == "touch" and e[4]]), near, lambda k, s: sum(g == k and a <= s < b for g, a, b in born))


def read(spec: str) -> Hunt:
    return read_live(spec) if spec in KNOWN or Path(spec).is_dir() else read_sim(spec)


def side(specs: list, floors: str = "raised") -> list:
    """[(hunt's name, its rows)]"""
    names = [f for s in specs for f in ([s] if s in KNOWN or Path(s).is_dir() else sorted(glob.glob(s), key=lambda f: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", f)]))]
    if not names:
        raise SystemExit(f"nothing found: {specs}")
    out = []
    for n in names:
        h = read(n)
        out.append((h.name, rows_of(h, grounds(h.map, floors)[2])))
    return out


# ---- the tables -------------------------------------------------------------------------------------------------------------
class Pair:
    """Two sides, their sums, and N draws of the visits of each."""
    N = 2000

    def __init__(self, bot: list, user: list, seed: int = 1):
        rng = np.random.default_rng(seed)
        self.A = [np.concatenate([r for _, r in s]) for s in (bot, user)]
        self.S = [by_class(a, np.ones((1, len(a))))[0] for a in self.A]
        self.D = [drawn(a, self.N, rng) for a in self.A]

    def told(self, f) -> tuple:
        """f(bot's sums by class, the user's) -> (its value, low, high)"""
        d = f(*self.D)
        d = d[np.isfinite(d)]
        return (float(f(*self.S)), *(np.percentile(d, [2.5, 97.5]) if len(d) > self.N / 2 else (np.nan, np.nan)))


def _n(v, w=7, sign=False) -> str:
    return f"{'-':>{w}s}" if v is None or not np.isfinite(v) else f"{v:{'+' if sign else ''}{w}.2f}"


def _iv(q) -> str:
    return "      -" if not np.isfinite(q[0]) else f"{q[0]:+7.2f} [{q[1]:+.2f}, {q[2]:+.2f}]" + (" *" if (q[1] > 0 or q[2] < 0) and abs(q[0]) >= 0.005 else "  ")


def table(pairs: dict) -> None:
    """pairs: {what: Pair}, one or two of them side by side."""
    names = list(pairs)
    for w, p in pairs.items():
        for who, s, a in zip(("bot", "user"), p.S, p.A):
            q = s.sum(0)
            print(f"{w:5s} {who:4s} visits {len(a):5d}, kills {int(q[AT['kills']]):5d}, a visit: {q[AT['seconds']] / len(a):.1f} s, {q[AT['kills']] / len(a):.2f} kills, {np.nanmean(a[:, AT['mobs at arrival']]):.2f} mobs at arrival; "
                  f"without a shot {100 * q[AT['visits without a shot']] / len(a):.0f} %, thrown off {100 * q[AT['visits thrown off']] / len(a):.0f} %")

    def block(title, keys, f, same=False):
        print(f"\n{title:40s}" + "".join(f"{w + ' bot':>11s}{'user':>7s}   {'bot - user [95 %]':26s}{'same mobs: bot - user' if same else '':28s}" for w in names) + (f"{names[0]} - {names[1]}: the differences' difference" if len(names) > 1 else ""))
        for k in keys:
            line, two = f"{k:40s}", []
            for p in pairs.values():
                g = lambda s, k=k: f(s.sum(-2), k)                                                 # noqa: E731
                line += f"{_n(g(p.S[0]), 11)}{_n(g(p.S[1]))}   {_iv(p.told(lambda b, u: g(b) - g(u))):26s}"
                if same:
                    line += f"{_iv(p.told(lambda b, u: f(as_met(b, u), k) - g(u))):28s}"
                two.append(g(p.D[0]) - g(p.D[1]))
            if len(two) > 1:
                d, at = two[0] - two[1], [f(p.S[0].sum(-2), k) - f(p.S[1].sum(-2), k) for p in pairs.values()]
                d = d[np.isfinite(d)]
                line += _iv((at[0] - at[1], *np.percentile(d, [2.5, 97.5]))) if len(d) else "      -"
            print(line.rstrip())

    def kill(s, k):
        return a_kill(s)[..., AT[k]]

    def shot(s, k):
        return s[..., AT[k]] / s[..., AT["shots"]]

    def visit(s, k):
        with np.errstate(divide="ignore", invalid="ignore"):
            return s[..., AT[k]] / s[..., AT["visits"]]
    block("SECONDS A KILL, as small.py cuts them", SMALL + ("seconds", "shots"), kill, True)
    block("SECONDS A KILL, told apart", APART + ("seconds",), kill, True)
    block("SECONDS A SHOT", ("swings", *GAPS), shot)
    block("SECONDS A VISIT", APART + ("seconds", "shots", "kills", "mobs at arrival", "visits without a shot", "visits thrown off"), visit, True)
    print("\nTHE DIFFERENCE IN SECONDS A KILL, bot - user")
    for w, p in pairs.items():
        for what, f in (("fewer kills a visit (what comes once)", lambda b, u: fewer_or_slower(b.sum(-2), u.sum(-2))[0]), ("slower: once a visit or shot to shot", lambda b, u: fewer_or_slower(b.sum(-2), u.sum(-2))[1]),
                        ("  or: other mobs at arrival", lambda b, u: kill(b.sum(-2), "seconds") - kill(as_met(b, u), "seconds")), ("  and: slower with the same mobs", lambda b, u: kill(as_met(b, u), "seconds") - kill(u.sum(-2), "seconds"))):
            print(f"  {w:5s} {what:40s}{_iv(p.told(f))}")
    print("\nBY THE MOBS AT ARRIVAL      visits      s a kill                                    kills a visit                               s a visit")
    for w, p in pairs.items():
        for j in range(MOST + 1):
            line = f"  {w:5s} {j}{'+' if j == MOST else ' '}               {int(p.S[0][j, AT['visits']]):5d}{int(p.S[1][j, AT['visits']]):5d}"
            for f, k in ((kill, "seconds"), (visit, "kills"), (visit, "seconds")):
                g = lambda s, f=f, k=k, j=j: f(s[..., j, :], k)                                    # noqa: E731
                line += f"  {_n(g(p.S[0]), 6)}{_n(g(p.S[1]), 6)} {_iv(p.told(lambda b, u: g(b) - g(u))):29s}"
            print(line.rstrip())


def seeds(sides: list) -> None:
    """A line a hunt."""
    short = ("no shot", "first", "swings", "hit", "same side", "turn", "after", "thrown", "climb")
    print(f"\n{'A LINE A HUNT, s a kill':40s}visits kills  a visit    all" + "".join(f"{k:>10s}" for k in short))
    for n, a in sides:
        s = a.sum(0)
        print(f"{n[:39]:40s}{len(a):6d}{int(s[AT['kills']]):6d}{s[AT['kills']] / max(1, len(a)):9.2f}{a_kill(s)[AT['seconds']]:7.2f}" + "".join(f"{a_kill(s)[AT[k]]:10.2f}" for k in APART))


def main() -> None:
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    np.seterr(invalid="ignore", divide="ignore")
    p = argparse.ArgumentParser()
    p.add_argument("--bot", nargs="+", required=True)
    p.add_argument("--user", nargs="+", required=True)
    p.add_argument("--beside-bot", nargs="+")
    p.add_argument("--beside-user", nargs="+")
    p.add_argument("--names", nargs=2, default=("live", "sim"), help="what the two pairs are called")
    p.add_argument("--floors", choices=("raised", "short", "long", "all"), default="raised")
    p.add_argument("--seeds", action="store_true")
    a = p.parse_args()
    S = [side(x, a.floors) for x in (a.bot, a.user)]
    pairs = {a.names[0]: Pair(*S)}
    if a.beside_bot:
        S += [side(x, a.floors) for x in (a.beside_bot, a.beside_user)]
        pairs[a.names[1]] = Pair(*S[2:])
    table(pairs)
    if a.seeds:
        seeds([h for s in S for h in s])


if __name__ == "__main__":
    main()
