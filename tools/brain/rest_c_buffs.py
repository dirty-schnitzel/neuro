"""Rest plan, part c, question 3: the buffs (Haste, Claw Booster) and the rests, Beeperz' captures (N5, JJ2, SP cast none in the pickles).
    python tools/brain/rest_c_buffs.py       -> buffs.json
A buff cast = a press with its MP fall (amend_move_lib), presses within 3 s are one; it lasts 100 s (BUFF_S). lost = the seconds it would
still have run at the first stop's start, at most the stop + the way back. "before" = cast in the 30 s before the stop, against the share of
moments of play with a cast in the 30 s before (chance). recast = the first cast after the rest, counted from the last stop's end."""
import json

import numpy as np

from rest_c_lib import OUT, Cp, idle, q, qs

idle()
BUFF_S = 100.0
res, rows, pool = {}, [], {k: [] for k in ("exp", "casts")}
for s in ("REF", "K1", "K2", "K3", "K4"):
    c = Cp(s)
    res[s] = {}
    d = c.d
    B = {k: np.array([t for i, t in enumerate(v) if i == 0 or t - v[i - 1] > 3]) for k, v in d["buffs"].items()}
    up = {}
    for k, b in B.items():
        i = np.searchsorted(b, d["T"], "right") - 1
        age = np.where(i >= 0, d["T"] - b[np.maximum(i, 0)], 1e9)
        up[k] = age < BUFF_S
        w = d["dt"] * c.play
        res[s][k] = dict(casts=len(b), up_in_play=float((w * up[k]).sum() / w.sum()), chance30=float((w * (age < 30)).sum() / w.sum()),
                         gaps=q(np.diff(b), 1), up_all_s=float((d["dt"] * up[k]).sum()))
        rem = [max(0.0, BUFF_S - (e["a"] - b[b < e["a"]][-1])) if (b < e["a"]).any() else 0.0 for e in c.rests]
        lost = [min(r, e["fc"] - e["a"]) if np.isfinite(e["fc"]) else r for r, e in zip(rem, c.rests)]
        res[s][k]["lost_s"] = float(sum(lost))
        for e, r, l in zip(c.rests, rem, lost):
            n = b[b >= e["b"]]
            rows.append(dict(s=s, buff=k, a=e["a"], stop=e["stop"], remaining=r, lost=l, ran_out=0 < r < e["b"] - e["a"], up_at_start=r > 0, before30=bool(((b < e["a"]) & (b > e["a"] - 30)).any()),
                             before10=bool(((b < e["a"]) & (b > e["a"] - 10)).any()), recast_after=float(n[0] - e["b"]) if len(n) else None, first_cast=e["from_s"], up_at_end=r > e["b"] - e["a"]))
    # play with both / without either
    st = np.where(up["haste"] & up["booster"], 2, np.where(up["haste"] | up["booster"], 1, 0))
    for v in (0, 2):
        w = float((d["dt"] * (c.play & (st == v))).sum())
        f = lambda t: (c.play & (st == v))[np.clip(np.searchsorted(c.T, t), 0, len(c.T) - 1)]  # noqa: E731,B023
        res[s][f"play state {v}"] = dict(s=w, exp=float(c.xv[f(c.xt)].sum()) / w * 60 / c.R["exp"], casts=float(f(c.ck).sum()) / w * 60 / c.R["casts"])
    if d["cl"] is not None:
        i = d["cl"] == "buff"
        z = np.diff(np.concatenate([[0], i.astype(int), [0]]))
        L = [float(d["dt"][a:b].sum()) for a, b in zip(np.flatnonzero(z == 1), np.flatnonzero(z == -1))]
        res[s]["buff_runs"] = q(L)
    print(s, json.dumps(res[s], default=float))
for k in ("haste", "booster"):
    R = [r for r in rows if r["buff"] == k]
    A = [r for r in R if r["recast_after"] is not None]
    t = dict(n=len(R), up_at_start=sum(r["up_at_start"] for r in R), remaining=q([r["remaining"] for r in R if r["up_at_start"]], 1), ran_out=sum(r["ran_out"] for r in R), up_at_end=sum(r["up_at_end"] for r in R),
             lost=q([r["lost"] for r in R], 1), before30=sum(r["before30"] for r in R), before10=sum(r["before10"] for r in R),
             chance30=float(np.mean([res[r["s"]][k]["chance30"] for r in R])), recast_after=q([r["recast_after"] for r in A], 1),
             recast_within10=sum(r["recast_after"] <= 10 for r in A), recast_before_first_cast=sum(r["recast_after"] < r["first_cast"] for r in A))
    res["rests " + k] = t
    print(k, json.dumps(t, default=float))
    for r in R:
        print("   ", r["s"], round(r["a"]), "stop", round(r["stop"]), "left", round(r["remaining"]), "lost", round(r["lost"]), "before30", r["before30"], "recast", r["recast_after"] and round(r["recast_after"], 1))
json.dump(dict(tables=res, rests=rows), open(OUT / "buffs.json", "w", encoding="utf-8"), indent=1, default=float)
