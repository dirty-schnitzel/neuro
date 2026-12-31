"""THE HUMAN TEST IF THE CAREFUL PLAY IS JUDGED (or judges): the range of windows of 60 s, CFt / K3t beside the plan's captures.

    python tools/brain/cf_swamp_range.py      -> careful/swamp/range.json, prints

outside = the share of a window's features (mv_h_test.ALL) outside the 2.5-97.5 % of the range's windows (mv_h2_test.outside). five = the largest mean of 5 windows in a row (MV-5's row).
already walking / still there 1 s later / pauses a minute: mv_h2_features' own events and features, as the amendment's rows but read at the last mob's death."""
import json
import pickle

import cf_swamp_plan as PL
import numpy as np

W = PL.W
import mv_h2_features as F2  # noqa: E402
import mv_h2_test as M  # noqa: E402
import mv_h_test as T  # noqa: E402

W.extend("mv_h2_features")
F2.OUT = PL.SW / "H2"
F2.OUT.mkdir(exist_ok=True)
W.I.register("K3t", "CFt")
M.use(60)
rows = list(T.ROWS)
got = {}
for s in ("K3t", "CFt"):
    n, w, ev, _ = F2.one((s, ["K3t", "CFt"], True, 60))
    rows += [dict(src=s, k=i, **x) for i, x in enumerate(w)]
    got[s] = ev
T.ROWS = rows
T.SRC = np.array([r["src"] for r in rows])
T.K = np.array([r["k"] for r in rows])
T.X = np.array([[r[f] if r[f] is not None else np.nan for f in T.NAMES] for r in rows], float)
T.LOOT = np.array([r["_loot"] for r in rows])
M.MIN = 10
out = {}
five = lambda u: max(np.mean(u[i:i + 5]) for i in range(max(1, len(u) - 4)))  # noqa: E731
print("windows", {s: int((T.SRC == s).sum()) for s in ("K3", "K3t", "CFt", "M3", "K1", "K4")})
for judge, of in ((["K3t"], "CFt"), (["K3t", "M3"], "CFt"), (["K3", "M3"], "CFt"), (["CFt"], "K3t"), (["CFt", "M3"], "K3t"), (["K3t", "CFt", "M3"], "M3"), (["K1", "REF"], "CFt")):
    u = M.outside(judge, of, T.ALL)
    out[f"{judge} -> {of}"] = dict(n=len(u), mean=float(np.mean(u)), five=float(five(u)), over20=float(np.mean(u > .2)))
    print(judge, "judging", of, "n", len(u), "mean share outside", round(float(np.mean(u)), 3), "largest five", round(float(five(u)), 3), "windows over 0.20", round(float(np.mean(u > .2)), 2))
for s in ("K3t", "CFt"):
    v = np.concatenate([M.outside([q for q in ("odd",)], s, T.ALL)]) if False else None
    g = np.array([x[1] for x in got[s]["_go"]])
    x = {f: np.nanmedian(M.col(s, f)) for f in ("pauses", "walk_share", "nowalk_p90", "turns_k", "jumps")}
    out[s] = dict(already=[int((g == 0).sum()), len(g)], over1=[int((g > 1).sum()), len(g)], **{k: float(q) for k, q in x.items()}, pauses_mean=float(np.nanmean(M.col(s, "pauses"))))
    print(s, "already walking at the last kill", f"{(g == 0).sum()} of {len(g)} = {np.mean(g == 0):.2f}", "| still not 1 s later", f"{np.mean(g > 1):.2f}", "| medians", {k: round(float(q), 2) for k, q in x.items()}, "pauses mean", round(out[s]["pauses_mean"], 2))
far = {f: max(np.mean(M.col("CFt", f) < np.quantile(M.col("K3t", f), .025)), np.mean(M.col("CFt", f) > np.quantile(M.col("K3t", f), .975))) for f in T.ALL if len(M.col("CFt", f)) > 5 and len(M.col("K3t", f)) > 5}
print("CFt's windows most outside K3t:", {k: round(float(v), 2) for k, v in sorted(far.items(), key=lambda z: -z[1])[:8]})
(PL.SW / "range.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
