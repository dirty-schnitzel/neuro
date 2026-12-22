"""PLAN-movement, measurement H, task 2: how well each movement feature, and one simple classifier, tells the bot's
windows from the user's - and the same number for the user against themselves (the floor).

    python tools/brain/mv_h_test.py        (after mv_h_features.py) -> <H>/auc.json, classifier.json, takeoff.json

AUC of a feature = P(a bot window's value > a user window's); 0.5 = says nothing, 0 or 1 = tells always.
The classifier = a ridge logistic regression on the windows' features (standardised; a missing value = the training
set's median), every source weighted alike. HELD OUT BY SOURCE: a capture's or a hunt's windows are scored by a model
that never saw that capture or hunt. The floor for that protocol: the user's captures split at random into a "bot"
half and a "user" half, the same training. For two captures alone (no source to hold out): 5 blocks in time.
"""
import itertools
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_lib as H  # noqa: E402

D = json.loads((H.OUT / "windows.json").read_text(encoding="utf-8"))
META, FEAT, ROWS = D["meta"], D["features"], D["rows"]
NAMES = list(FEAT)
SRC = np.array([r["src"] for r in ROWS])
K = np.array([r["k"] for r in ROWS])
X = np.array([[r[f] if r[f] is not None else np.nan for f in NAMES] for r in ROWS], float)
LEFT_OUT = {"v2CLd": "17 of its 18 minutes on one spot, thrown about by mobs (27 knock-backs a minute)"}
USERS = [n for n in list(H.USER) + list(H.PLAY)]
MELEE_L1, MELEE_AT = ["SP", "SP2", "PL1"], ["PA1", "PA2", "PA3", "PA4", "PA5"]
CLAW = ["REF", "M1", "M2", "M3", "JJ2"]
BOTS = {f: [n for n in H.BOT if H.BOT[n][1] == f and n not in LEFT_OUT] for f in H.FAMILIES}
PERION = ["v2CLa", "v2CLb"]
# what the character, the map or the score decides and not who plays: never in the classifier
NOT_WHO = ("exp_h", "kills", "casts_kill", "rope_share", "visits", "distinct", "gap_p50", "extra", "dry", "atk_share")
POS = [f for f in NAMES if FEAT[f][0] == "P" and f not in NOT_WHO]
ALL = [f for f in NAMES if f not in NOT_WHO]


def rows(names):
    return np.isin(SRC, names)


def fit(x, y, w, lam=1.0):
    m, s = np.average(x, 0, w), np.sqrt(np.average((x - np.average(x, 0, w)) ** 2, 0, w)) + 1e-9
    z = np.c_[np.ones(len(x)), np.clip((x - m) / s, -4, 4)]
    b = np.zeros(z.shape[1])
    R = np.eye(z.shape[1]) * lam
    R[0, 0] = 1e-6
    n = len(x)
    ww = w / w.sum() * n
    for _ in range(30):
        p = 1 / (1 + np.exp(-np.clip(z @ b, -30, 30)))
        g = z.T @ (ww * (p - y)) + R @ b
        h = (z * (ww * p * (1 - p) + 1e-9)[:, None]).T @ z + R
        d = np.linalg.solve(h, g)
        b -= d
        if np.abs(d).max() < 1e-6:
            break
    return m, s, b


def score(model, x):
    m, s, b = model
    return np.c_[np.ones(len(x)), np.clip((x - m) / s, -4, 4)] @ b


def prep(x, tr):
    med = np.nanmedian(np.where(np.isfinite(x[tr]), x[tr], np.nan), 0)
    med = np.where(np.isfinite(med), med, 0)
    return np.where(np.isfinite(x), x, med)


def weights(groups, y):
    """each class half the weight, each source inside it alike by the root of its windows"""
    w = np.zeros(len(y))
    for c in (0, 1):
        for g in set(groups[y == c]):
            m = (groups == g) & (y == c)
            w[m] = 1 / np.sqrt(m.sum())
        w[y == c] /= w[y == c].sum()
    return w


def loso(user, bot, feats, group=None, detail=False):
    """leave one source out: every source's windows scored by a model without it -> AUC over the held-out scores"""
    m = rows(user) | rows(bot)
    x, src, y = X[m][:, [NAMES.index(f) for f in feats]], SRC[m], np.isin(SRC[m], bot).astype(float)
    g = src if group is None else np.array([group[s] for s in src])
    out = np.full(len(y), np.nan)
    for s in sorted(set(g)):
        te = g == s
        tr = ~te
        if len(set(y[tr])) < 2:
            continue
        xx = prep(x, tr)
        out[te] = score(fit(xx[tr], y[tr], weights(src[tr], y[tr])), xx[te])
    ok = np.isfinite(out)
    a = H.auc(out[ok & (y == 1)], out[ok & (y == 0)])
    if not detail:
        return a
    return a, {s: (round(float(np.mean(out[src == s] > 0)), 2), int((src == s).sum())) for s in sorted(set(src))}


def blocks(a, b, feats, nb=5):
    """two sources alone (or two lists of (source, windows)): nb blocks in time held out in turn"""
    ma, mb = sel(a), sel(b)
    m = np.r_[ma, mb]
    y = np.r_[np.zeros(len(ma)), np.ones(len(mb))]
    fold = np.r_[(np.arange(len(ma)) * nb) // max(1, len(ma)), (np.arange(len(mb)) * nb) // max(1, len(mb))]
    x = X[m][:, [NAMES.index(f) for f in feats]]
    out = np.full(len(y), np.nan)
    for f in range(nb):
        te, tr = fold == f, fold != f
        if len(set(y[tr])) < 2 or not te.any():
            continue
        xx = prep(x, tr)
        out[te] = score(fit(xx[tr], y[tr], weights(y[tr].astype(int).astype(str), y[tr])), xx[te])
    return H.auc(out[y == 1], out[y == 0])


def sel(a):
    if isinstance(a, tuple):                    # (source, from share, to share)
        i = np.flatnonzero(SRC == a[0])
        return i[int(len(i) * a[1]):int(len(i) * a[2])]
    return np.flatnonzero(rows([a] if isinstance(a, str) else a))


def boot(user, bot, f, n=300, seed=0):
    """the AUC's 90 % range, whole sources drawn again"""
    rng, v = np.random.default_rng(seed), []
    j = NAMES.index(f)
    ux, bx = {s: X[SRC == s, j] for s in user}, {s: X[SRC == s, j] for s in bot}
    for _ in range(n):
        a = np.concatenate([ux[s] for s in rng.choice(user, len(user))])
        b = np.concatenate([bx[s] for s in rng.choice(bot, len(bot))])
        v.append(H.auc(b, a))
    v = [t for t in v if np.isfinite(t)]
    return [round(float(p), 2) for p in np.percentile(v, [5, 95])] if v else None


def table():
    cmp_bot = {"L1 spear": (MELEE_L1, BOTS["v2spear"]), "Ant pole": (MELEE_AT, BOTS["v2pole"]),
               "Perion claw": (["JJ2"], PERION), "utility": (["JJ2"], BOTS["utility"])}
    R3 = [("REF", 0, 1 / 3), ("REF", 1 / 3, 2 / 3), ("REF", 2 / 3, 1)]
    floors = {"REF thirds": list(itertools.combinations(R3, 2)), "day: SP|PL1": [("SP", "PL1")],
              "M1|M2": [("M1", "M2")], "char: REF|SP,PL1": [("REF", ["SP", "PL1"])],
              "map: REF|M1,M2": [("REF", ["M1", "M2"])], "map: L1|Ant spear": [(MELEE_L1, MELEE_AT)],
              "JJ2|REF": [("JJ2", "REF")]}
    out = {}
    print(f"{'feature':14s} needs | " + " ".join(f"{k[:11]:>11s}" for k in cmp_bot) + " | " +
          " ".join(f"{k.split(':')[-1].strip()[:12]:>12s}" for k in floors) + " | verdict")
    for j, f in enumerate(NAMES):
        b = {k: H.auc(X[rows(bt), j], X[rows(u), j]) for k, (u, bt) in cmp_bot.items()}
        fl = {}
        for k, ps in floors.items():
            v = [H.auc(X[sel(p[1]), j], X[sel(p[0]), j]) for p in ps]
            v = [a for a in v if np.isfinite(a)]
            fl[k] = max(v, key=lambda a: abs(a - 0.5)) if v else np.nan
        old = [b[k] - 0.5 for k in ("L1 spear", "Ant pole", "Perion claw") if np.isfinite(b[k])]
        same = len(old) > 0 and (all(v > 0 for v in old) or all(v < 0 for v in old))
        lo = min(abs(v) for v in old) + 0.5 if old else np.nan
        # the user against themselves: the same character and map on another day; and across maps / characters
        self_ = max([abs(fl[k] - 0.5) for k in ("REF thirds", "day: SP|PL1", "M1|M2") if np.isfinite(fl[k])] + [0]) + .5
        cross = max([abs(v - 0.5) for k, v in fl.items() if ":" in k and "day" not in k or k == "JJ2|REF"
                     if np.isfinite(v)] + [0]) + 0.5
        v = "follows map / character" if cross > lo else "who plays" if same and lo >= 0.7 and lo > self_ else "weak"
        if not same:
            v = "not one way" + (" + map / character" if cross > 0.75 else "")
        out[f] = dict(needs=FEAT[f][0], text=FEAT[f][1], bot={k: round(float(a), 3) for k, a in b.items()},
                      floor={k: round(float(a), 3) for k, a in fl.items()}, same_way=same, weakest=round(float(lo), 3),
                      self_floor=round(float(self_), 3), cross_floor=round(float(cross), 3), verdict=v,
                      l1_range=boot(MELEE_L1, BOTS["v2spear"], f), ant_range=boot(MELEE_AT, BOTS["v2pole"], f),
                      dist={s: H.q(X[SRC == s, j], 3) for s in USERS + list(H.BOT)})
        fm = lambda a: f"{a:.2f}" if np.isfinite(a) else "-"  # noqa: E731
        print(f"{f:14s} {FEAT[f][0]:5s} | " + " ".join(f"{fm(a):>11s}" for a in b.values()) + " | " +
              " ".join(f"{fm(a):>12s}" for a in fl.values()) + f" | {v}")
    (H.OUT / "auc.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def classifier():
    res, rng = {}, np.random.default_rng(0)
    bots = [b for v in BOTS.values() for b in v]
    users = [u for u in USERS if (SRC == u).sum() >= 1]
    sets = {"all": ALL, "position alone": POS}
    for nm, fs in sets.items():
        a, d = loso(users, bots, fs, detail=True)
        fam = {s: s for s in users} | {b: H.BOT[b][1] for b in bots}
        af, dfam = loso(users, bots, fs, group=fam, detail=True)
        fl = []
        for _ in range(100):
            u = list(rng.permutation(users))
            h = len(u) // 2
            v = loso(u[:h], u[h:], fs)
            if np.isfinite(v):
                fl.append(max(v, 1 - v))
        res[nm] = dict(features=fs, held_out_by_source=round(a, 3), held_out_by_bot_family=round(af, 3),
                       share_called_bot=d, share_called_bot_family_unseen={b: dfam[b] for b in bots if b in dfam},
                       floor_random_user_splits=H.q(fl))
        print(f"\n[{nm}: {len(fs)} features] bot | user, held out by source: AUC {a:.3f}; the bot's whole family unseen: "
              f"{af:.3f}; floor (user split at random, 100): {H.q(fl)}")
        print("   windows called bot (share, n):", d)
        print("   ... with the family unseen:", {b: dfam[b] for b in bots if b in dfam})
        # matched pairs: the same map and class, held out by source
        m = {"L1 spear": loso(MELEE_L1, BOTS["v2spear"], fs), "Ant pole": loso(MELEE_AT, BOTS["v2pole"], fs)}
        # two sources alone, 5 blocks in time: bot | user beside user | user
        two = {"bot|user v2L1c|SP": blocks("SP", "v2L1c", fs), "bot|user v2L1a|PL1": blocks("PL1", "v2L1a", fs),
               "bot|user utility|JJ2": blocks("JJ2", BOTS["utility"], fs),
               "bot|user v2 claw|JJ2": blocks("JJ2", PERION, fs),
               "user|user SP|PL1 (day)": blocks("SP", "PL1", fs),
               "user|user REF 1st|3rd third": blocks(("REF", 0, 1 / 3), ("REF", 2 / 3, 1), fs),
               "user|user REF 1st|2nd third": blocks(("REF", 0, 1 / 3), ("REF", 1 / 3, 2 / 3), fs),
               "user|user M1|M2 (day)": blocks("M1", "M2", fs),
               "user|user REF|M1,M2 (map)": blocks("REF", ["M1", "M2"], fs),
               "user|user REF|SP,PL1 (character)": blocks("REF", ["SP", "PL1"], fs),
               "user|user JJ2|REF (character + map)": blocks("JJ2", "REF", fs),
               "bot|bot v2L1a|v2L1e": blocks("v2L1a", "v2L1e", fs)}
        res[nm]["matched_by_source"] = {k: round(v, 3) for k, v in m.items()}
        res[nm]["two_sources_blocks"] = {k: round(v, 3) for k, v in two.items()}
        print("   matched map and class, by source:", res[nm]["matched_by_source"])
        for k, v in two.items():
            print(f"     {k:40s} {v:.3f}")
        # what carries it: one feature taken out; forward choice
        drop = {f: round(a - loso(users, bots, [g for g in fs if g != f]), 4) for f in fs}
        res[nm]["loss_without"] = dict(sorted(drop.items(), key=lambda kv: -kv[1]))
        got, best = [], []
        for _ in range(8):
            c = [(loso(users, bots, got + [f]), f) for f in fs if f not in got]
            v, f = max((t for t in c if np.isfinite(t[0])), key=lambda t: t[0])
            got.append(f)
            best.append([f, round(v, 3)])
        res[nm]["forward"] = best
        print("   loss without (top 6):", list(res[nm]["loss_without"].items())[:6])
        print("   added one by one:", best)
    (H.OUT / "classifier.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


def corr():
    """which features say the same (rank correlation over all windows, both sides)"""
    m = rows(USERS + [b for v in BOTS.values() for b in v])
    x = prep(X[m], np.ones(m.sum(), bool))
    r = np.argsort(np.argsort(x, 0), 0).astype(float)
    c = np.corrcoef(r.T)
    p = [(round(float(c[i, j]), 2), NAMES[i], NAMES[j]) for i in range(len(NAMES)) for j in range(i)
         if abs(c[i, j]) >= 0.75]
    print("\nsay nearly the same (|rank correlation| >= 0.75):", sorted(p, key=lambda t: -abs(t[0])))
    return p


def takeoffs():
    """the spread of a take-off place on the SAME links (Line 1): mean |difference| of two take-offs of one link and
    direction (the same for few cases as for many), the user's captures and the old bot's hunts"""
    C = json.loads((H.OUT / "capture.json").read_text(encoding="utf-8"))
    L1 = ["REF", "SP", "PL1"] + BOTS["v2spear"]
    per = {n: {tuple(t[:3]): t[3] for t in C[n]["_takeoffs"]} for n in L1}
    gmd = lambda v: float(np.abs(np.subtract.outer(v, v)).sum() / (len(v) * (len(v) - 1)))  # noqa: E731
    out, ratio = {}, []
    v2 = {}
    for n in BOTS["v2spear"]:
        for k, v in per[n].items():
            if len(v) >= 4:
                v2.setdefault(k, []).append((gmd(v), len(v)))
    for n in ("REF", "SP", "PL1"):
        rr = [(k, gmd(v), len(v), float(np.average([a for a, _ in v2[k]], weights=[c for _, c in v2[k]])))
              for k, v in per[n].items() if len(v) >= 4 and k in v2]
        out[n] = [dict(link=k, user=round(a, 1), n=c, bot=round(b, 1)) for k, a, c, b in rr]
        r = [b / a for _, a, _, b in rr if a > 0]
        ratio += r
        print(f"take-off spread on links shared with the old bot, {n}: {len(rr)} links; user median "
              f"{np.median([a for _, a, _, _ in rr]) if rr else float('nan'):.1f} px, bot "
              f"{np.median([b for *_, b in rr]) if rr else float('nan'):.1f} px, bot / user {H.q(r, 2)}")
    (H.OUT / "takeoff.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    import warnings
    warnings.simplefilter("ignore")
    print("windows:", {n: int((SRC == n).sum()) for n in USERS + list(H.BOT)})
    table()
    classifier()
    corr()
    takeoffs()
