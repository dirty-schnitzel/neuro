"""Rest plan, part c, question 4: EXP an hour lost at a rest share.
    python tools/brain/rest_c_cost.py       -> cost.json   (reads fill.json: run rest_c_fill.py first)
A rest of L stopped seconds loses  R * (L + c),  R = EXP a second of play (outside the rests' outages), c = the overhead over an ordinary journey
(edges) less the rebound (60 s * the EXP excess of the first 60 s after it, fill.json). At a share p of the hour in stops:
loss an hour = R * 3600 * p * (1 + c / L). c's range = 4,000 resamplings of the rests (95 %)."""
import json

import numpy as np

from rest_c_lib import ALONE, OUT, Cp, idle, q

idle()
fill = {(r["s"], round(r["a"], 1)): r for r in json.loads((OUT / "fill.json").read_text(encoding="utf-8"))["rests"]}
rows = []
C = {s: Cp(s) for s in ALONE + ("K4", "JJ2", "SP")}
for s, c in C.items():
    med = float(np.mean([j["s"] for j in c.journeys()]))
    for e in c.rests:
        x = fill[s, round(e["a"], 1)].get("excess", {}).get("a0-60")
        rows.append(dict(s=s, a=e["a"], stop=e["stop"], over=e["overhead"] - med, rebound=60 * x["exp"] if x else None, chat=e["chat"]))
rng = np.random.default_rng(2)


def c_of(R, n=4000):
    o = np.array([r["over"] for r in R if np.isfinite(r["over"]) and not r["chat"]])
    g = np.array([r["rebound"] for r in R if r["rebound"] is not None])
    d = lambda v: v[rng.integers(0, len(v), len(v))].mean()  # noqa: E731
    both = [(d(o), d(g)) for _ in range(n)]
    z = np.array([a - b for a, b in both])
    return dict(n=len(o), overhead=float(o.mean()), overhead_ci=np.percentile([a for a, _ in both], [2.5, 97.5]).tolist(), n_rebound=len(g), rebound=float(g.mean()),
                rebound_ci=np.percentile([b for _, b in both], [2.5, 97.5]).tolist(), net=float(o.mean() - g.mean()), net_ci=np.percentile(z, [2.5, 97.5]).tolist())


res = {"alone": c_of([r for r in rows if r["s"] in ALONE]), "all": c_of(rows), "Beeperz+N5 with K4": c_of([r for r in rows if r["s"] in ALONE + ("K4",)])}
for lo, hi in ((10, 30), (30, 80), (80, 1e9)):
    v = [r["over"] for r in rows if lo <= r["stop"] < hi and np.isfinite(r["over"]) and not r["chat"]]
    res[f"overhead, stops {lo}-{hi:.0f}"] = q(v)
z = np.array([(r["stop"], r["over"]) for r in rows if np.isfinite(r["over"]) and not r["chat"]])
rk = lambda v: np.argsort(np.argsort(v))  # noqa: E731
res["overhead against length, rank correlation"] = float(np.corrcoef(rk(z[:, 0]), rk(z[:, 1]))[0, 1])
for k, v in res.items():
    print(k, v)
c0, (lo, hi) = res["alone"]["net"], res["alone"]["net_ci"]
print("share of play's EXP an hour lost, % : c", c0, lo, hi)
T = {}
for p in (.05, .07, .09):
    for L in (20, 45, 90):
        v = [100 * p * (1 + x / L) for x in (c0, lo, hi)]
        T[f"{p} {L}"] = dict(rests_an_hour=3600 * p / L, lost_pct=v, extra_pct=v[0] - 100 * p, exp_an_hour={s: [C[s].R["exp"] * 60 * x / 100 for x in v] for s in ALONE + ("K4",)})
        print(p, L, f"rests/h {3600 * p / L:.1f}  lost {v[0]:.1f} % ({v[1]:.1f}-{v[2]:.1f})", {s: [round(C[s].R["exp"] * 60 * x / 100) for x in v] for s in ("REF", "K1", "K2", "K3", "K4")})
res["table"] = T
print("what the user's own rests cost")
for s, c in C.items():
    tot = c.t1 - c.t0
    chat = sum(b - a for a, b in c.d["chat"])
    st, raw = sum(b - a for a, b in c.stops), sum(b - a for a, b, _ in c.d["runs"] if b - a >= 2)
    ov = sum(r["over"] for r in rows if r["s"] == s and np.isfinite(r["over"]))
    Rh = c.R["exp"] * 60
    act = c.xv.sum() / tot * 3600
    base = tot - chat
    lost = Rh * (st + ov) / base
    res["own " + s] = dict(minutes=tot / 60, stop_s=float(st), stop_s_with_chat=float(raw), share=st / base, share_10=sum(e["stop"] for e in c.rests) / base, overhead_s=ov, play_exp_h=Rh, actual_exp_h=act, lost_exp_h=lost,
                           lost_pct=100 * (st + ov) / base, extra_points=100 * ov / base)
    print(s, {k: round(float(v), 3 if v < 1 else 1) for k, v in res["own " + s].items()})
json.dump(dict(res, rests=rows), open(OUT / "cost.json", "w", encoding="utf-8"), indent=1, default=float)
