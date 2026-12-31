"""PLAN-movement, measurement H, task 2, beside mv_h_test.py: (1) the event samples pooled per side (they are too few a
minute for a window); (2) the route's repeats by blocks of 40 floors; (3) a small test of the features that said "who
plays"; (4) a RANGE test that needs no bot at all: how many of a window's / a whole run's features lie outside the
range of the user's OTHER captures (each capture held out in turn), and how often it raises a false alarm on the user.

    python tools/brain/mv_h_extra.py     -> <H>/extra.json
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_lib as H  # noqa: E402
import mv_h_test as T  # noqa: E402

warnings.simplefilter("ignore")
EV = json.loads((H.OUT / "events.json").read_text(encoding="utf-8"))
CP = json.loads((H.OUT / "capture.json").read_text(encoding="utf-8"))
L1U, L1B, ATU, ATB = T.MELEE_L1, T.BOTS["v2spear"], T.MELEE_AT, T.BOTS["v2pole"]
CLAW, UT = T.CLAW, T.BOTS["utility"]
out = {}


def pool(names, k):
    return [4.0 if v is None else v for n in names for v in EV[n][k]]


print("(1) events pooled")
out["events"] = {}
for k in ("_go", "_kill_change", "_kill_leave", "_react"):
    sets = {"user L1 spear": L1U, "bot L1 spear": L1B, "user Ant spear": ATU, "bot Ant pole": ATB, "user claw": CLAW,
            "user JJ2": ["JJ2"], "bot v2 claw": ["v2CLa", "v2CLb", "v2CLc"], "bot utility": UT}
    v = {n: pool(s, k) for n, s in sets.items()}
    d = {n: H.q(a, 2) for n, a in v.items()}
    a = {"L1": H.auc(v["bot L1 spear"], v["user L1 spear"]), "Ant": H.auc(v["bot Ant pole"], v["user Ant spear"]),
         "v2 claw|JJ2": H.auc(v["bot v2 claw"], v["user JJ2"]), "utility|JJ2": H.auc(v["bot utility"], v["user JJ2"]),
         "SP|PL1": H.auc(pool(["PL1"], k), pool(["SP"], k)), "REF|SP,PL1": H.auc(pool(["SP", "PL1"], k), pool(["REF"], k)),
         "REF|M1,M2": H.auc(pool(["M1", "M2"], k), pool(["REF"], k)), "M1|M2": H.auc(pool(["M2"], k), pool(["M1"], k))}
    out["events"][k] = dict(dist=d, auc={n: round(x, 2) for n, x in a.items()})
    print(k, {n: round(x, 2) for n, x in a.items()})
    for n, x in d.items():
        print(f"     {n:16s} {x}  at 0: {np.mean([t == 0 for t in v[n]]) if v[n] else np.nan:.2f}  "
              f"0.05-0.3: {np.mean([0 < t <= 0.3 for t in v[n]]) if v[n] else np.nan:.2f}")

print("\n(2) route, blocks of 40 floors")
out["route"] = {}
for i, nm in enumerate(("entropy bits", "3-floor paths repeated", "there and back")):
    g = lambda s: [v for n in s for v in CP[n]["_route"][i]]  # noqa: E731,B023
    u, b, r = g(L1U), g(L1B), g(["REF"])
    t = len(r) // 3
    out["route"][nm] = dict(user_L1=H.q(u), bot_L1=H.q(b), REF=H.q(r), bot_user=round(H.auc(b, u), 2),
                            SP_PL1=round(H.auc(g(["PL1"]), g(["SP"])), 2), REF_SPPL1=round(H.auc(u, r), 2),
                            REF_1st_3rd=round(H.auc(r[-t:], r[:t]), 2))
    print(nm, out["route"][nm])

print("\n(3) the small test")
bots = [b for v in T.BOTS.values() for b in v]
out["small"] = {}
for nm, fs in {"who plays": ["nowalk_p90", "pauses", "go", "go_iqr", "lrl_k"],
               "+ leave, turns": ["nowalk_p90", "pauses", "go", "go_iqr", "lrl_k", "kill_leave", "turns_k"],
               "walk share alone": ["walk_share"], "nowalk_p90 alone": ["nowalk_p90"], "go alone": ["go"]}.items():
    a, d = T.loso(T.USERS, bots, fs, detail=True)
    fam = {s: s for s in T.USERS} | {b: H.BOT[b][1] for b in bots}
    af, df = T.loso(T.USERS, bots, fs, group=fam, detail=True)
    rng, fl = np.random.default_rng(1), []
    for _ in range(100):
        u = list(rng.permutation(T.USERS))
        v = T.loso(u[:7], u[7:], fs)
        if np.isfinite(v):
            fl.append(max(v, 1 - v))
    fmt = lambda d, s: " ".join(f"{k}:{d[k][0]}" for k in s if k in d)  # noqa: E731
    out["small"][nm] = dict(features=fs, by_source=round(a, 3), family_unseen=round(af, 3), floor=H.q(fl),
                            matched_L1=round(T.loso(L1U, L1B, fs), 3), matched_Ant=round(T.loso(ATU, ATB, fs), 3),
                            day_SP_PL1=round(T.blocks("SP", "PL1", fs), 3), char_REF_SPPL1=round(T.blocks("REF", ["SP", "PL1"], fs), 3),
                            map_REF_M=round(T.blocks("REF", ["M1", "M2"], fs), 3), util_JJ2=round(T.blocks("JJ2", UT, fs), 3),
                            called_bot=d, called_bot_unseen=df)
    r = out["small"][nm]
    print(f"[{nm}] by source {r['by_source']} family unseen {r['family_unseen']} floor {r['floor']} | matched L1 {r['matched_L1']} "
          f"Ant {r['matched_Ant']} | blocks: utility|JJ2 {r['util_JJ2']}, user day {r['day_SP_PL1']}, char {r['char_REF_SPPL1']}, map {r['map_REF_M']}")
    print("    called bot:", fmt(d, T.USERS), "||", fmt(d, bots))
    print("    unseen family:", fmt(df, bots))

print("\n(4) the range test: features outside the 2.5-97.5 % range of the user's other captures, each capture alike")


def outside(names_ref, x, fs, lo=2.5, hi=97.5):
    n = np.zeros(len(x))
    c = np.zeros(len(x))
    for f in fs:
        j = T.NAMES.index(f)
        ref = [T.X[T.SRC == s, j] for s in names_ref]
        ref = [r[np.isfinite(r)] for r in ref]
        ref = [r for r in ref if len(r)]
        v = np.concatenate(ref)
        w = np.concatenate([np.full(len(r), 1 / np.sqrt(len(r))) for r in ref])
        o = np.argsort(v)
        cw = np.cumsum(w[o]) / w.sum() * 100
        a, b = v[o][np.searchsorted(cw, lo)], v[o][min(len(v) - 1, np.searchsorted(cw, hi))]
        ok = np.isfinite(x[:, j])
        n += ok & ((x[:, j] < a - 1e-9) | (x[:, j] > b + 1e-9))
        c += ok
    return n / np.maximum(c, 1)


out["range"] = {}
for nm, fs in {"all features": T.ALL, "who plays + leave + turns": ["nowalk_p90", "pauses", "go", "go_iqr", "lrl_k",
                                                                  "kill_leave", "turns_k", "walk_share"]}.items():
    sh = {}
    for s in T.USERS + bots:
        ref = [u for u in T.USERS if u != s]
        sh[s] = outside(ref, T.X[T.SRC == s], fs)
    u, b = np.concatenate([sh[s] for s in T.USERS]), np.concatenate([sh[s] for s in bots])
    fams = {f: round(H.auc(np.concatenate([sh[s] for s in v]), u), 2) for f, v in T.BOTS.items()}
    out["range"][nm] = dict(auc=round(H.auc(b, u), 3), by_family=fams, share_outside={s: round(float(v.mean()), 3) for s, v in sh.items()})
    print(f"[{nm}] AUC {out['range'][nm]['auc']} by family {fams}")
    print("    mean share of features outside:", out["range"][nm]["share_outside"])
(H.OUT / "extra.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
