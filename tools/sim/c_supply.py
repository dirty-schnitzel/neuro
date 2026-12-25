"""Simulator plan, measurement C, part 2: THE SUPPLY. Along the user's real path and real camera over a whole recording runs the world's OWN population (tests/arena_floors.py:
`_round` = the fill and the births, `_mobs_step` = the walks), and each real kill is imposed as the death of the simulated mob of that kind nearest to the real victim.

    python tools/sim/c_supply.py K1 [N5 K4 REF] [--caps 16,17] [--seeds 10] [--foreign]      -> c/supply_<capture><f>.json

imposed    our kills of S2/casts_<capture>.pkl at the victim's dying moment - 0.18 s (DEAD_LOOK_S), at its place then (no victim known: 0.3 s after the EXP step, our place, the EXP's
           kind); --foreign: also the deaths the tracker saw that paid us nothing. `off` = the px from the real victim to the mob that died for it, over floors: sideways |dx| and |dy|;
           `none_of_kind` = kills with no mob of that kind alive on the whole map: the nearest of any kind dies
looks      2 a second, the first 60 s left out; the same filter on both sides: confirmed live mobs (the tracker's live / hit / tentative; the world's not dying) whose x and y - 20 lie in the
           1366 x 700 picture of the RECORDED camera and not under the minimap's window
view       their number a look, by kind;  near = right after each of our kills (0.1 s after its death) the nearest one's |dx| within -130..+80 px of our feet, `none` = none in view so
band       share of the looks (our place known, not on a rope) with a mob in the star's band to our left or right (`Floors._in_band`, both facings, `_lip` in it)
Spread: over the seeds the min-max of the run means; the recording's own by 60 s blocks bootstrapped (95 %).
Not in it: the user's hits that do not kill (the hurt mob comes at him), the chase, a touch. The births, legs, points are the world's."""
import argparse
import collections
import json
import math
import random

import numpy as np

import c_windows as W

BLK = 60.0


def ident(m):
    return m["id"]


def run(tape, w, cap, seed, foreign, real=False):
    """The looks' rows and the kills' rows of one run (real=True: of the recording)"""
    T, r = tape.T, tape.r
    cam = tape.cp.cam
    w.rng = random.Random(f"{tape.name} {cap} {seed}")
    w.cap, w.mobs, w.births, w.todo = cap, [], [], []
    w.points = [(float(x), float(y), int(k), int(n)) for x, y, k, n in zip(w.graph.spawn_x, w.graph.spawn_y, w.graph.spawn_kind, w.graph.spawn_node) if int(n) in w.nav.platforms]
    w.safe_until = math.inf
    t = float(T[0])
    if not real:
        w._round(t)
        w.last_round = t
    w.next_round, w.waiting, w.deaths_since = t + W.Floors.__init__.__globals__["ROUND_S"], False, 0
    evs = [(e["td"] - 0.18, 0, e) for e in tape.dies if foreign or e["ours"]] + [(e["td"] - 0.08, 2, e) for e in tape.dies if e["ours"]]
    evs += [(float(x), 1, None) for x in np.arange(T[0] + 60.0, T[-1] - 1, 0.5)]
    evs.sort(key=lambda z: (z[0], z[1]))
    looks, near, off, none = [], [], [], 0
    dt = 0.03
    box = {k: w._mob(0, k, 0.0, 0.0, next(iter(w.nav.platforms)), 1, 1) for k in {p[2] for p in w.points}}

    def seen(i, now):
        if real:
            mobs = []
            for v in tape.alive(now):
                k = int(np.searchsorted(v.f, i))
                if k < len(v.f) and v.f[k] == i and v.live[k] and v.kind in box:
                    mobs.append({**box[v.kind], "id": v.id, "x": float(v.x[k]), "y": float(v.y[k]) - r.off * 0, "node": int(v.n[k])})
        else:
            mobs = [m for m in w.mobs if m["state"] != "dying"]
        cx, cy = cam[i]
        if np.isnan(cx):
            return None
        return [m for m in mobs if cx <= m["x"] < cx + 1366 and cy <= m["y"] - 20 < cy + 700 and not (m["x"] - cx < 215 and m["y"] - 20 - cy < 195)]
    full_s = W.Floors.__init__.__globals__["FULL_S"]
    for te, what, e in evs:
        while not real and t < te - 1e-9:
            t1 = min(te, t + dt)
            w.sim.b.__dict__["q"].x = -1e6
            W.Floors._mobs_step(w, t1, t1 - t)
            t = t1
            full = sum(m["state"] != "dying" for m in w.mobs) >= cap
            if not w.waiting and t >= w.last_round + full_s and not w.deaths_since and full:
                w.next_round, w.waiting = math.inf, True
            if w.waiting and w.deaths_since:
                w.waiting, w.next_round = False, t + w.rng.random()
            if t >= w.next_round:
                w._round(t)
                w.next_round = t + 7.083
        i = min(int(np.searchsorted(T, te)), len(T) - 1)
        if what == 0 and not real:
            c = [m for m in w.mobs if m["kind"] == e["kind"]]
            if not c:                                           # (the nearest of any kind dies: the map loses as many as in the recording)
                none += 1
                c = w.mobs
                if not c:
                    continue
            m = min(c, key=lambda m: math.hypot(m["x"] - e["x"], m["y"] - e["y"]))
            off.append((abs(m["x"] - e["x"]), abs(m["y"] - e["y"])))
            w.mobs = [q for q in w.mobs if q is not m]
            w.deaths_since += 1
        elif what == 1:
            v = seen(i, te)
            if v is None:
                continue
            row = [te, len(v), None, dict(collections.Counter(m["kind"] for m in v))]
            if r.place[i] in (0, 1) and np.isfinite(r.x[i]):
                q = w.sim.b.__dict__["q"]
                q.x, q.y, q.mode = float(r.x[i]), float(r.y[i] - r.off), int(r.place[i])
                q.node = int(r.node[i]) if r.place[i] == 0 else 0
                if q.node in w.nav.platforms:
                    w.node = q.node
                keep, w.mobs = w.mobs, v
                try:
                    row[2] = w._in_band(1) is not None or w._in_band(-1) is not None
                finally:
                    w.mobs = keep
            looks.append(row)
        elif what == 2 and te > T[0] + 60 and r.place[i] >= 0 and np.isfinite(r.x[i]):
            v = seen(i, te)
            if v is not None:
                d = [abs(m["x"] - r.x[i]) for m in v if -130 <= m["y"] - r.y[i] <= 80 and not (real and m["id"] == e["id"])]
                near.append((te, min(d) if d else None))
    return looks, near, off, none


def summary(looks, near):
    n = np.array([x[1] for x in looks], float)
    kinds = sorted({k for x in looks for k in x[3]})
    b = np.array([x[2] for x in looks if x[2] is not None], float)
    d = [x[1] for x in near]
    have = [x for x in d if x is not None]
    return dict(view=n.mean(), none_in_view=float((n == 0).mean()), kinds={W_NAMES.get(k, str(k)): float(np.mean([x[3].get(k, 0) for x in looks])) for k in kinds}, band=b.mean(),
                near_none=1 - len(have) / max(1, len(d)), near_p10=np.percentile(have, 10), near_p50=np.median(have), near_p90=np.percentile(have, 90), near_200=np.mean([x is not None and x <= 200 for x in d]), n_looks=len(n), n_kills=len(d))


from c_table import NAMES as W_NAMES  # noqa: E402


def block(looks, near, n=1000):
    """95 % of the recording's own means over 60 s blocks"""
    rng = np.random.default_rng(0)
    out = {}
    for name, rows in (("view", [(x[0], x[1]) for x in looks]), ("band", [(x[0], x[2]) for x in looks if x[2] is not None]), ("near_200", [(t, d is not None and d <= 200) for t, d in near])):
        b = (np.array([x[0] for x in rows]) // BLK).astype(int)
        u, inv = np.unique(b, return_inverse=True)
        s, c = np.bincount(inv, np.array([float(x[1]) for x in rows])), np.bincount(inv)
        k = rng.integers(0, len(u), (n, len(u)))
        out[name] = [float(x) for x in np.percentile(s[k].sum(1) / c[k].sum(1), (2.5, 97.5))]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("caps_", nargs="+")
    ap.add_argument("--caps", default=None)
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--foreign", action="store_true")
    a = ap.parse_args()
    FILL = {"K1": (16, 17), "REF": (16, 17), "N5": (15, 14), "K4": (33, 17)}
    for s in a.caps_:
        tape = W.Tape(s)
        w = W.World(s, tape.map_id)
        by = collections.defaultdict(list)                      # second -> tracks alive then
        for v in tape.tr.values():
            for q in range(int(v.t0), int(v.t1) + 1):
                by[q].append(v)
        tape.alive = lambda t: by.get(int(t), ())
        dies = []
        for k in tape.kills:
            v = tape.tr.get(k["mob"])
            i = min(int(np.searchsorted(tape.T, k["t"])), len(tape.T) - 1)
            kind = k.get("kind") or k.get("ekind")
            if v is not None and v.died is not None:
                q = int(np.searchsorted(v.f, np.searchsorted(tape.T, v.died)))
                q = min(q, len(v.f) - 1)
                dies.append(dict(id=v.id, td=v.died, x=float(v.x[q]), y=float(v.y[q]), kind=v.kind, ours=True))
            elif kind:
                while i > 0 and not np.isfinite(tape.r.x[i]):
                    i -= 1
                dies.append(dict(id=None, td=k["t"] + 0.3, x=float(tape.r.x[i]), y=float(tape.r.y[i]), kind=int(kind), ours=True))
        lost = len(tape.kills) - len(dies)
        for i, t in tape.foreign.items():
            v = tape.tr[i]
            q = min(int(np.searchsorted(v.f, np.searchsorted(tape.T, t))), len(v.f) - 1)
            dies.append(dict(id=i, td=t, x=float(v.x[q]), y=float(v.y[q]), kind=v.kind, ours=False))
        tape.dies = dies
        L, N, _, _ = run(tape, w, 1, 0, False, real=True)
        res = dict(capture=s, kills=sum(e["ours"] for e in dies), foreign=sum(not e["ours"] for e in dies), kind_unknown=lost, real=summary(L, N), real95=block(L, N), sim={})
        print(s, "kills", res["kills"], "foreign", res["foreign"], "REAL", json.dumps({k: (round(v, 3) if isinstance(v, (int, float)) else v) for k, v in res["real"].items()}, default=float), res["real95"], flush=True)
        for cap in ([int(x) for x in a.caps.split(",")] if a.caps else FILL[s]):
            out, offs, nones = [], [], []
            for seed in range(a.seeds):
                L, N, off, none = run(tape, w, cap, seed, a.foreign)
                out.append(summary(L, N))
                offs += off
                nones.append(none)
            o = np.array(offs)
            d = {k: [float(np.mean([z[k] for z in out])), float(min(z[k] for z in out)), float(max(z[k] for z in out))] for k in out[0] if k not in ("kinds", "n_looks", "n_kills")}
            d["kinds"] = {k: float(np.mean([z["kinds"].get(k, 0) for z in out])) for k in sorted({q for z in out for q in z["kinds"]})}
            h = np.hypot(o[:, 0], o[:, 1])
            d["off_px"] = [float(x) for x in np.percentile(h, (10, 50, 90, 100))]
            d["off_within"] = {str(p): float((h <= p).mean()) for p in (100, 200, 400, 800)}
            d["none_of_kind"] = [float(np.mean(nones)), int(min(nones)), int(max(nones))]
            res["sim"][str(cap)] = d
            print("  cap", cap, json.dumps(d, default=lambda x: float(x)), flush=True)
            (W.OUT / f"supply_{s}{'_foreign' if a.foreign else ''}.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
