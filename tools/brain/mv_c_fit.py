"""Movement plan, measurement C: the user-like policy fitted in the simulator on one capture and graded on another.

    python tools/brain/mv_c_fit.py fit        random search on REF's first 50 min and on M1 -> OUT/C/fit.json
    python tools/brain/mv_c_fit.py test       the predictions against the captures -> OUT/C/test.json

FITTED  UserLike's delta, lam, theta, keep, hop and the off-view hazard h_out; the loss = the summed squared relative errors of
  what the user DID and what was seen, never the EXP or the kills: floor changes a minute (a 10 % error counts 1), the
  share of time in moves between floors (10 %), the share of kills on our own floor (10 %), casts made in moves (25 %),
  births in view a minute (10 %), mobs in view (10 %). Every other number of the body is measured (mv_c_body.py).
TESTED  "blind": everything from the fitted part, only the test's rests are given; "players": + the other players'
  in-view hazard as seen in the test part and h_out scaled with it; "births": + h_out refitted on the test part's births
  in view (nothing of our own play).
"""
import json
import sys
from multiprocessing import Pool

import mv_c_sim  # noqa: F401  (first: it sets one thread a process)
import numpy as np

from mv_c_policies import Nearest, UserLike, body_of, env_of, tables
from mv_c_sim import OUT, World, run

MAP = {"R": 10003061, "M": 10005063}
KEYS = ("exp_h", "kills_min", "floors_min", "trip_share", "kills_visit", "own", "trip_kills", "shoot0", "births_min", "view", "casts_min", "alive", "repeat")


def seen(part):
    b, o = tables()[0][part], tables()[1][part]
    s = b["class_s"]
    tk = {"REF": 296 / 1471, "REF1": 194 / 914, "REF2": None, "M1": 12 / 199, "M2": 11 / 175}[part]
    from mv_c_sim import repeat
    fl = b["floors"]
    fl = [x for i, x in enumerate(fl) if i == 0 or x != fl[i - 1]]
    return dict(exp_h=b["exp_h"], kills_min=b["kills_min"], floors_min=b["floors_min"], trip_share=b["trip_share"], kills_visit=b["kills_visit"],
                own=b["target"]["own"], trip_kills=tk, shoot0=b["shootable"][0], births_min=o["births"] * b["minutes"] / b["minutes"], view=o["in_view"],
                casts_min=b["casts_min"], repeat=repeat(fl))


def job(a):
    part, bp, pol, body_kw, env_kw, seeds, extra = a
    b = tables()[0][part]
    W, Wn = World.get(MAP[part[0]], "haste"), World.get(MAP[part[0]], "none")
    body = body_of(bp, **body_kw)
    env = env_of(part, rests=[tuple(x) for x in b["rests"]], **env_kw)
    cls, kw = pol
    r = [run(W, body, env, {"user": UserLike, "near": Nearest}[cls].bind(**kw), b["minutes"] * 60, seed=s, w_slow=Wn, start=tuple(b["first"])) for s in seeds]
    return {k: [float(x[k]) for x in r] for k in KEYS}, extra


W_ = dict(floors_min=.1, trip_share=.1, own=.1, trip_kills=.25, births_min=.1, view=.1)


def loss(r, o):
    return sum(((np.mean(r[k]) / o[k] - 1) / w) ** 2 for k, w in W_.items() if o[k])


def fit():
    out = {}
    rng = np.random.default_rng(5)
    with Pool(18) as pool:
        for part, seeds in (("REF1", 2), ("M1", 9)):
            o = seen(part)
            lo, hi = np.array([.2, 0, 0, 0, 0, 0]), np.array([8, 1.5, 1.4, 1.0, 4, .025 if part[0] == "R" else .12])
            X = lo + (hi - lo) * rng.random((300, 6))
            allr = []
            for rd in range(3):
                J = [(part, part, ("user", dict(delta=x[0], lam=x[1], theta=x[2], keep=x[3], hop=x[4])), {}, dict(h_out=x[5]), range(1000 * rd, 1000 * rd + seeds * (1 + rd)), i) for i, x in enumerate(X)]
                for r, i in pool.imap_unordered(job, J, chunksize=4):
                    allr.append((loss(r, o), X[i].tolist(), {k: float(np.mean(v)) for k, v in r.items()}, rd))
                top = sorted([z for z in allr if z[3] == rd], key=lambda z: z[0])[:20]
                T = np.array([z[1] for z in top])
                print(part, "round", rd, "best", [round(top[0][0], 2)], np.round(top[0][1], 3), "the 20 best p10/p90", np.round(np.percentile(T, [10, 90], axis=0), 3).tolist(), flush=True)
                X = np.clip(T[rng.integers(len(T), size=100)] + rng.normal(size=(100, 6)) * T.std(0) * .6, lo, hi)
            best = top[0]
            res = {k: (round(best[2][k], 3), None if o.get(k) is None else round(o[k], 3)) for k in KEYS if k in o}
            print("  ", part, "(model, seen)", res)
            out[part] = dict(best=best[1], loss=best[0], top=[(z[0], z[1], z[2]) for z in top], seen=o, model=best[2])
    (OUT / "fit.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def test():
    F = json.loads((OUT / "fit.json").read_text(encoding="utf-8"))
    O = tables()[1]
    out = {}
    with Pool(18) as pool:
        for fp, tps in (("REF1", ("REF1", "REF2", "M1", "M2")), ("M1", ("M1", "M2", "REF1", "REF2"))):
            for tp in tps:
                o = seen(tp)
                cross = fp[0] != tp[0]
                bodypart = fp if not cross else ("M1" if tp[0] == "M" else "REF1")
                kwb = {}
                if cross:                                                   # the hands and feet of the fitted capture; the claw, the mobs and the loot of the map
                    f = body_of(fp)
                    kwb = dict(delay=f.delay, gap=f.gap, walk=f.walk, cyc_v=f.cyc_v, leave=f.leave, tax=f.tax)
                x0 = F[fp]["best"]
                h_fit = F[fp]["best"][5] if not cross else F["M1" if tp[0] == "M" else "REF1"]["best"][5]
                base = O[fp if not cross else bodypart]["h_in"]
                modes = {"blind": dict(h_in=base, h_out=h_fit), "players": dict(h_in=O[tp]["h_in"], h_out=h_fit * O[tp]["h_in"] / base)}
                P = ("user", dict(zip(("delta", "lam", "theta", "keep", "hop"), x0[:5])))
                hs = np.linspace(0, .05 if tp[0] == "R" else .15, 11)
                n = 6 if tp[0] == "R" else 24
                rs = pool.map(job, [(tp, bodypart, P, kwb, dict(h_in=O[tp]["h_in"], h_out=h), range(500, 500 + n), h) for h in hs])
                bi = np.array([np.mean(r["births_min"]) for r, _ in rs])
                h = float(hs[np.argmin(np.abs(np.convolve(np.pad(bi, 1, mode="edge"), [.25, .5, .25], "valid") - o["births_min"]))])
                modes["births"] = dict(h_in=O[tp]["h_in"], h_out=h)
                for m, ek in modes.items():
                    S = 54
                    # the 20 best fits, not the best alone: how far the fit's own freedom moves the answer
                    r = {k: [] for k in KEYS}
                    for q, _ in pool.map(job, [(tp, bodypart, P, kwb, ek, range(s, s + 3), 0) for s in range(0, S, 3)]):
                        for k in KEYS:
                            r[k] += q[k]
                    alt = [np.mean(q["exp_h"]) for q, _ in pool.map(job, [(tp, bodypart, ("user", dict(zip(("delta", "lam", "theta", "keep", "hop"), z[1][:5]))), kwb, ek, range(200, 200 + (4 if tp[0] == "R" else 16)), 0) for z in F[fp]["top"][:18]])]
                    row = {k: dict(mean=float(np.mean(v)), sd=float(np.std(v)), seen=o.get(k), err=(float(np.mean(v) / o[k] - 1) if o.get(k) else None)) for k, v in r.items()}
                    row["alt_fits_exp_h"] = [float(min(alt)), float(np.mean(alt)), float(max(alt))]
                    out[f"{fp}>{tp} {m}"] = dict(env=ek, rows=row)
                    print(f"{fp}>{tp} {m:7s} h_in {ek['h_in']:.3f} h_out {ek['h_out']:.3f} | " + "  ".join(f"{k} {row[k]['mean']:.4g}±{row[k]['sd']:.2g} ({o[k]:.4g}, {row[k]['err']:+.0%})" for k in KEYS if o.get(k)) + f" | other good fits {min(alt):.0f}..{max(alt):.0f}", flush=True)
                out[f"{fp}>{tp} null"] = F[fp]["seen"]["exp_h"] / o["exp_h"] - 1
    (OUT / "test.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    {"fit": fit, "test": test}[sys.argv[1]]()
