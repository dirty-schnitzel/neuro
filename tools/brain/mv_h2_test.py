"""PLAN-movement, measurement H, wave 2: the user against themselves on the key recordings, and the range test again.

    python tools/brain/mv_h2_features.py K1 K2 [K3 K4]            first (and once more with --raw)
    python tools/brain/mv_h2_test.py K1 K2 [K3 K4] [--parts 1234567]     -> <H2>/test_*.json, printed tables

Parts (the questions of the task):
  1 features   each capture's windows beside REF's: median, 2.5-97.5 %, the share of windows outside REF's own range
  2 day        REF against each card capture by the first wave's classifier (ridge logistic, held out in 5 blocks of
               time), REF cut in thirds so that both sides have about as many windows; floors: REF's thirds against each
               other; the same with the keys aligned / as recorded; by what a feature needs (keys / picture / both); REF
               against itself with the card's delay put in (REFlate); REF's windows with little looting
  3 map        card capture against card capture
  4 range      the share of a window's features outside the 2.5-97.5 % range of the user's OTHER captures (mv_h_extra's
               `outside`), the range from REF only up to every capture of the user; false alarms, the bots, the AUC
  5 per feature: how far the user moves with the day and with the map, and what v2 still differs by
  6 length     classifier and range test on 60 / 30 / 15 s windows
  7 events     the pooled event samples (go, react, kill -> change), the first cast at a mob that comes into reach
The classifier, its weights and the AUC are mv_h_test.py's own functions on this wave's windows.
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
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\H2")
FIRST = ["REF", "M1", "M2", "M3", "JJ2"]
OLDU = FIRST + ["SP", "SP2", "SPC"] + list(H.PLAY)
V2 = [b for f in H.FAMILIES if f != "utility" for b in T.BOTS[f]]
UT = T.BOTS["utility"]
KEYS = [f for f in T.ALL if T.FEAT[f][0] == "K"]
PIC = [f for f in T.ALL if T.FEAT[f][0] in ("P", "PX")]
BOTH = [f for f in T.ALL if f not in KEYS + PIC]
GROUPS = {"all": T.ALL, "keys only": KEYS, "picture only": PIC, "both timed": BOTH}
SMALL = ["nowalk_p90", "pauses", "go", "go_iqr", "lrl_k", "kill_leave", "turns_k", "walk_share"]
FIVE = ["walk_share", "nowalk_p90", "go", "kill_instant", "lrl_k"]
r2 = lambda v: None if v is None or not np.isfinite(v) else round(float(v), 3)  # noqa: E731


def use(win=60, tag="aligned"):
    """mv_h_test's functions read their module's arrays: give them this wave's windows"""
    d = json.loads((OUT / f"windows_{win}_{tag}.json").read_text(encoding="utf-8"))["rows"]
    T.ROWS = d
    T.SRC = np.array([r["src"] for r in d])
    T.K = np.array([r["k"] for r in d])
    T.X = np.array([[r[f] if r[f] is not None else np.nan for f in T.NAMES] for r in d], float)
    T.LOOT = np.array([r["_loot"] for r in d])


def col(s, f):
    v = T.X[T.sel(s), T.NAMES.index(f)]
    return v[np.isfinite(v)]


def two(a, b, fs, nbs=(4, 5, 6, 7)):
    """the blocks classifier for several numbers of blocks: median, min, max (its own noise)"""
    v = [T.blocks(a, b, fs, nb) for nb in nbs]
    return [r2(np.median(v)), r2(min(v)), r2(max(v))]


MIN = 20                                                    # windows a range needs
THIRDS = [("REF", 0, 1 / 3), ("REF", 1 / 3, 2 / 3), ("REF", 2 / 3, 1)]


def features(card):
    use()
    out = {}
    print("\n== 1. the features: median [2.5 %, 97.5 %]; out = share of the capture's windows outside REF's range "
          "(REF's own: 5 %); sep = max(AUC, 1 - AUC) against REF")
    for f in T.NAMES:
        r = col("REF", f)
        lo, hi = np.percentile(r, [2.5, 97.5])
        row = dict(needs=T.FEAT[f][0], REF=[r2(np.median(r)), r2(lo), r2(hi), len(r)])
        txt = f"{f:14s} {T.FEAT[f][0]:4s} REF {np.median(r):7.2f} [{lo:6.2f},{hi:6.2f}]"
        for s in card:
            v = col(s, f)
            if not len(v):
                continue
            o = float(((v < lo - 1e-9) | (v > hi + 1e-9)).mean())
            q = np.percentile(v, [50, 2.5, 97.5])
            row[s] = dict(q=[r2(a) for a in q], n=len(v), out=r2(o), auc=r2(H.auc(v, r)))
            txt += f" | {s} {q[0]:7.2f} [{q[1]:6.2f},{q[2]:6.2f}] out {o:4.2f} auc {H.auc(v, r):4.2f}"
        b = np.concatenate([col(s, f) for s in V2])
        row["v2"] = [r2(a) for a in np.percentile(b, [50, 2.5, 97.5])]
        row["v2_out"] = r2(((b < lo) | (b > hi)).mean())
        print(txt + f" | v2 {np.median(b):7.2f} out {row['v2_out']:4.2f}")
        out[f] = row
    (OUT / "test_1_features.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def pairs(card, pp, title, file):
    out = {}
    for tag in ("aligned", "raw"):
        use(60, tag)
        for nm, fs in GROUPS.items():
            for a, b in pp:
                k = f"{a if isinstance(a, str) else 'REF%d' % (1 + round(a[1] * 3))}|" \
                    f"{b if isinstance(b, str) else 'REF%d' % (1 + round(b[1] * 3))}"
                if tag == "raw" and not any(x in card for x in (a, b)):
                    continue
                if not len(T.sel(a)) or not len(T.sel(b)):
                    continue
                out.setdefault(k, {})[f"{nm} / {tag}"] = two(a, b, fs)
    ks = [f"{g} / {t}" for g in GROUPS for t in ("aligned", "raw")]
    print(f"\n== {title}: AUC p50 [min-max over 4-7 blocks]")
    print(f"{'':12s} " + " ".join(f"{k:>24s}" for k in ks))
    for k, v in out.items():
        print(f"{k:12s} " + " ".join(f"{v[c][0]:.2f} [{v[c][1]:.2f}-{v[c][2]:.2f}]".rjust(24) if c in v else " " * 24 for c in ks))
    (OUT / file).write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def carry(a, b, fs, top=8):
    use()
    one = sorted(((r2(H.sep(col(b, f), col(a, f))), f, T.FEAT[f][0], r2(np.median(col(a, f))), r2(np.median(col(b, f))))
                  for f in fs if len(col(a, f)) > 4 and len(col(b, f)) > 4), reverse=True)
    base = T.blocks(a, b, fs)
    drop = sorted(((r2(base - T.blocks(a, b, [g for g in fs if g != f])), f) for f in fs), reverse=True)[:5]
    got, best = [], []
    for _ in range(5):
        v, f = max((T.blocks(a, b, got + [f]), f) for f in fs if f not in got)
        got.append(f)
        best.append([f, r2(v)])
    print(f"-- what tells {b} from {a}: alone (sep, needs, median {a}, {b}):", one[:top])
    print("   lost without it:", drop, "\n   added one by one:", best)
    return dict(alone=one, loss=drop, forward=best)


def day(card):
    pp = [("REF", c) for c in card] + [(t, c) for c in card for t in THIRDS] + \
        [(THIRDS[0], THIRDS[1]), (THIRDS[1], THIRDS[2]), (THIRDS[0], THIRDS[2])] + \
        [("REF", x) for x in ("M1", "M2", "M3")] + [("SP", "PL1"), ("M1", "M2")]
    out = {"pairs": pairs(card, pp, "2. the user against themselves", "test_2_day.json")}
    use()
    for c in card:
        out["carry " + c] = carry("REF", c, T.ALL)
    # the card's delay alone: REF's thirds with the delay put into one of them
    src = T.SRC.copy()
    v = []
    for i, j in ((0, 1), (1, 2), (0, 2), (1, 0), (2, 1), (2, 0)):
        a, b = THIRDS[i], ("REFlate",) + THIRDS[j][1:]
        v.append([two(a, b, fs)[0] for fs in GROUPS.values()] + [two(a, THIRDS[j], fs)[0] for fs in GROUPS.values()])
    v = np.array(v)
    out["delay alone"] = {g: dict(with_delay=r2(np.median(v[:, k])), without=r2(np.median(v[:, k + 4])))
                          for k, g in enumerate(GROUPS)}
    print("-- REF's thirds, the card's delay put into one (median of 6), beside the same thirds without:", out["delay alone"])
    # the loot: REF's windows with few loot presses
    lt = T.LOOT[T.SRC == "REF"]
    out["loot presses a window"] = {s: [r2(q) for q in np.percentile(T.LOOT[T.SRC == s], [10, 50, 90])] for s in ["REF"] + card}
    med = np.median(lt)
    for nm, m in (("few", lt <= med), ("many", lt > med)):
        i = np.flatnonzero(src == "REF")[m]
        T.SRC = src.copy().astype("U12")
        T.SRC[i] = "REFpart"
        for c in card:
            out[f"REF {nm} loot | {c}"] = {g: two("REFpart", c, fs) for g, fs in GROUPS.items()} | {"n": int(m.sum())}
            print(f"-- REF windows with {nm} loot presses (n {m.sum()}) | {c}:", out[f"REF {nm} loot | {c}"])
    # REF against its own halves by loot
    i = np.flatnonzero(src == "REF")
    T.SRC = src.copy().astype("U12")
    T.SRC[i[lt <= med]], T.SRC[i[lt > med]] = "few", "many"
    out["REF few | many loot"] = {g: two("few", "many", fs) for g, fs in GROUPS.items()}
    print("-- REF few | many loot:", out["REF few | many loot"], "presses", out["loot presses a window"])
    T.SRC = src
    (OUT / "test_2_day.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def maps(card):
    pp = [(a, b) for i, a in enumerate(card) for b in card[i + 1:]]
    out = {"pairs": pairs(card, pp, "3. map against map", "test_3_map.json")}
    for a, b in pp:
        out[f"carry {a}|{b}"] = carry(a, b, T.ALL)
    (OUT / "test_3_map.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def bounds(ref, f, lo=2.5, hi=97.5):
    """the user's range of a feature, each capture alike by the root of its windows (mv_h_extra.outside)"""
    r = [v for v in (col(s, f) for s in ref) if len(v)]
    if sum(map(len, r)) < MIN:                              # too few windows of the user hold it: not judged
        return np.nan, np.nan
    v = np.concatenate(r)
    w = np.concatenate([np.full(len(x), 1 / np.sqrt(len(x))) for x in r])
    o = np.argsort(v)
    cw = np.cumsum(w[o]) / w.sum() * 100
    return v[o][np.searchsorted(cw, lo)], v[o][min(len(v) - 1, np.searchsorted(cw, hi))]


def outside(ref, s, fs):
    x = T.X[T.sel(s)]
    n, c = np.zeros(len(x)), np.zeros(len(x))
    for f in fs:
        j = T.NAMES.index(f)
        a, b = bounds(ref, f)
        ok = np.isfinite(x[:, j]) & np.isfinite(a)
        n += ok & ((x[:, j] < a - 1e-9) | (x[:, j] > b + 1e-9))
        c += ok
    return n / np.maximum(c, 1)


def rng_test(ref, judged, fs):
    """judged = the user's captures scored (each without itself); the bots scored against as many captures as the user's
    are: every leave-one-out range in turn, the mean"""
    u = {s: outside([r for r in ref if r != s], s, fs) for s in judged}
    b = {}
    for s in V2 + UT:
        v = [outside([r for r in ref if r != h], s, fs) for h in judged if h in ref] or [outside(ref, s, fs)]
        b[s] = np.mean(v, 0)
    uu = np.concatenate(list(u.values()))
    w = np.concatenate([np.full(len(v), 1 / len(v)) for v in u.values()])
    o = np.argsort(uu)
    cw = np.cumsum(w[o]) / w.sum()
    th = {a: float(uu[o][min(len(uu) - 1, np.searchsorted(cw, 1 - a))]) for a in (0.05, 0.10)}     # captures alike
    v2, ut = np.concatenate([b[s] for s in V2]), np.concatenate([b[s] for s in UT])
    return dict(user_mean={s: r2(v.mean()) for s, v in u.items()}, user_n={s: len(v) for s, v in u.items()},
                user_flagged_20={s: r2((v > 0.20).mean()) for s, v in u.items()},
                user_flagged_30={s: r2((v > 0.30).mean()) for s, v in u.items()},
                v2_flagged_20=r2((v2 > 0.20).mean()), v2_flagged_30=r2((v2 > 0.30).mean()),
                ut_flagged_20=r2((ut > 0.20).mean()), ut_flagged_30=r2((ut > 0.30).mean()),
                thr5=r2(th[0.05]), thr10=r2(th[0.10]), v2_at5=r2((v2 > th[0.05]).mean()), v2_at10=r2((v2 > th[0.10]).mean()),
                ut_at5=r2((ut > th[0.05]).mean()), ut_at10=r2((ut > th[0.10]).mean()),
                auc_v2=r2(H.auc(v2, uu)), auc_ut=r2(H.auc(ut, uu)),
                auc_family={f: r2(H.auc(np.concatenate([b[s] for s in T.BOTS[f]]), uu)) for f in H.FAMILIES},
                bot_mean={s: r2(v.mean()) for s, v in b.items()})


def ranges(card, wins=(60,)):
    out = {}
    R = {"REF only": ["REF"], "REF + card": ["REF"] + card, "claw, same character": ["REF"] + card + ["M1", "M2", "M3"],
         "claw, two characters": ["REF"] + card + FIRST[1:], "first wave's 14": OLDU, "all of the user's": OLDU + card}
    for win in wins:
        use(win)
        for fn, fs in {"all features": T.ALL, "keys only": KEYS, "the 8 that say who plays": SMALL}.items():
            for rn, ref in R.items():
                judged = card if rn == "REF only" else (OLDU if rn == "first wave's 14" else (["REF"] + card))
                if rn == "all of the user's":
                    judged = ref
                if rn.startswith("claw"):
                    judged = ref
                d = rng_test(ref, judged, fs)
                out[f"{win} s | {fn} | {rn}"] = d
                print(f"[{win} s, {fn}, range from: {rn}] AUC v2 {d['auc_v2']} utility {d['auc_ut']} families {d['auc_family']}")
                print(f"     mean share outside, user {d['user_mean']}  | bots v2 "
                      f"{r2(np.mean([d['bot_mean'][s] for s in V2]))} utility {r2(np.mean([d['bot_mean'][s] for s in UT]))}")
                print(f"     windows with > 20 % outside: user {d['user_flagged_20']} v2 {d['v2_flagged_20']} utility "
                      f"{d['ut_flagged_20']}; > 30 %: user {d['user_flagged_30']} v2 {d['v2_flagged_30']} utility "
                      f"{d['ut_flagged_30']}; at a 5 % false alarm (> {d['thr5']}): v2 {d['v2_at5']} utility {d['ut_at5']}; "
                      f"at 10 % (> {d['thr10']}): {d['v2_at10']} {d['ut_at10']}")
    return out


def per_feature(card):
    """how far the user moves with the day (REF | same map later) and with the map, against how far v2 is"""
    use()
    out = {}
    ref = ["REF"] + card
    print("\n== 5. per feature: sep by day (REF|K1), by map (K1|K2 ...), REF's thirds (max); out = the user's windows outside"
          " the other captures' range, v2's / the utility brain's outside the range of all key captures + REF")
    prs = [(a, b) for i, a in enumerate(card) for b in card[i + 1:]]
    for f in T.ALL:
        d = H.sep(col("REF", f), col("K1", f))
        m = {f"{a}|{b}": r2(H.sep(col(a, f), col(b, f))) for a, b in prs}
        md = {f"K1|{x}": r2(H.sep(col("K1", f), col(x, f))) for x in ("M1", "M2", "M3")}
        th = max(H.sep(col(a, f), col(b, f)) for a, b in ((THIRDS[0], THIRDS[1]), (THIRDS[1], THIRDS[2]), (THIRDS[0], THIRDS[2])))
        fl = {}
        for s in ref:
            lo, hi = bounds([r for r in ref if r != s], f)
            v = col(s, f)
            fl[s] = r2(((v < lo - 1e-9) | (v > hi + 1e-9)).mean()) if len(v) else None
        lo, hi = bounds(ref, f)
        g = lambda ss: np.concatenate([col(s, f) for s in ss])  # noqa: E731,B023
        o = lambda v: r2(((v < lo - 1e-9) | (v > hi + 1e-9)).mean())  # noqa: E731,B023
        b, u, cl = g(V2), g(UT), g(["v2CLa", "v2CLb", "v2CLc"])
        allu = g(ref)
        mm = max([v for v in m.values() if v] or [0])
        verdict = "map" if mm >= 0.70 and mm > d + 0.08 else ("day" if d >= 0.70 and d > mm + 0.08 else
                                                             ("both" if min(d, mm) >= 0.70 else "steady"))
        out[f] = dict(needs=T.FEAT[f][0], day=r2(d), map=m, map_and_day=md, thirds=r2(th), user_out=fl, range=[r2(lo), r2(hi)],
                      v2_out=o(b), v2claw_out=o(cl) if len(cl) else None, ut_out=o(u), v2_sep=r2(H.sep(b, allu)),
                      ut_sep=r2(H.sep(u, allu)), moves_with=verdict)
    for f, r in sorted(out.items(), key=lambda kv: -(kv[1]["v2_out"] or 0)):
        print(f"{f:14s} {r['needs']:4s} day {r['day']} map {r['map']} thirds {r['thirds']} -> {r['moves_with']:6s} | user out {r['user_out']} "
              f"| range {r['range']} v2 out {r['v2_out']} (claw {r['v2claw_out']}) utility {r['ut_out']} | sep v2 {r['v2_sep']} ut {r['ut_sep']}")
    (OUT / "test_5_per_feature.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def tpr(b, u, fa=0.05):
    return r2((b > np.quantile(u, 1 - fa)).mean())


def lengths(card):
    out = {}
    print("\n== 6. window length: a held-out-by-source classifier (user's captures | v2's hunts) and the range test")
    rows = {"v2 all | user all": (OLDU + card, V2), "v2 spear | user Line 1 spear": (T.MELEE_L1, T.BOTS["v2spear"]),
            "v2 claw | user claw": (FIRST + card, ["v2CLa", "v2CLb", "v2CLc"]), "utility | user claw": (FIRST + card, UT)}
    for win in (60, 30, 15):
        use(win)
        for nm, (u, b) in rows.items():
            for g, fs in (("all", T.ALL), ("the 8", SMALL)):
                a, sc = loso_scores(u, b, fs)
                y = np.isin(sc[1], b)
                out[f"{win} s | {nm} | {g}"] = dict(auc=r2(a), at5=tpr(sc[0][y], sc[0][~y]), n_user=int((~y).sum()), n_bot=int(y.sum()))
        for nm, d in ((k, out[k]) for k in list(out) if k.startswith(f"{win} s")):
            print(nm, d)
    out["range"] = ranges(card, (60, 30, 15))
    (OUT / "test_6_length.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def loso_scores(user, bot, fs):
    """mv_h_test.loso, giving the held-out scores"""
    m = T.rows(user) | T.rows(bot)
    x, src, y = T.X[m][:, [T.NAMES.index(f) for f in fs]], T.SRC[m], np.isin(T.SRC[m], bot).astype(float)
    out = np.full(len(y), np.nan)
    for s in sorted(set(src)):
        te = src == s
        tr = ~te
        xx = T.prep(x, tr)
        out[te] = T.score(T.fit(xx[tr], y[tr], T.weights(src[tr], y[tr])), xx[te])
    return H.auc(out[y == 1], out[y == 0]), (out, src)


def responses(card):
    """a live mob comes into reach (sideways within our reach, 70 px up or down; none there for 1 s): until the next cast,
    to 4 s. seen = it walked or we walked (its distance at the entry within 40 px of the reach); born = it was suddenly
    there nearer than that"""
    import mv_h2_features as M
    out = {}
    names = ["REF", "M1", "M2", "M3", "JJ2"] + card + ["v2CLa", "v2CLb", "v2CLc"] + UT
    for n in names:
        s = M.stream(n, card, True)
        r = {"edge": [], "sudden": []}
        k = int(1 / H.DT)
        for a, b in H.runs_of(s.inreach):
            if a < k or s.inreach[a - k:a].any() or np.isnan(s.x[a - k:a]).any() or not s.play[a] or (b - a) * H.DT < 0.3:
                continue
            f = s.atk[(s.atk >= s.t[a] - 0.1) & (s.atk < s.t[a] + 4)]
            way = s.dirk[a] == np.sign(s.mdx[a])
            r["edge" if abs(s.mdx[a]) > s.reach - 40 else "sudden"].append(
                (float(f[0] - s.t[a]) if len(f) else np.nan, bool(way)))
        out[n] = r
    print("\n== 7. a mob comes into reach, none there for 1 s: seconds to the next cast (none in 4 s = left out, its share given)")
    pr = lambda v: dict(H.q([x[0] for x in v], 2), none=r2(np.mean([np.isnan(x[0]) for x in v])) if v else None,  # noqa: E731
                        toward=r2(np.mean([x[1] for x in v])) if v else None)
    res = {}
    for g, ss in {"REF": ["REF"], **{c: [c] for c in card}, "M1-M3": ["M1", "M2", "M3"], "JJ2": ["JJ2"],
                  "v2 claw": ["v2CLa", "v2CLb", "v2CLc"], "utility": UT}.items():
        res[g] = {k: pr([x for n in ss for x in out[n][k]]) for k in ("edge", "sudden")}
        v = [x[0] for n in ss for x in out[n]["sudden"] + out[n]["edge"]]
        res[g]["under_0.25"] = r2(np.nanmean([a < 0.25 for a in v if np.isfinite(a)])) if v else None
        print(f"{g:8s}", res[g])
    return res


def events(card):
    e = json.loads((OUT / "events_aligned.json").read_text(encoding="utf-8"))
    out = {}
    sets = {"REF": ["REF"], **{c: [c] for c in card}, "M1-M3": ["M1", "M2", "M3"], "JJ2": ["JJ2"], "spearman": ["SP", "SP2", "SPC", "PL1"],
            "v2 spear": T.BOTS["v2spear"], "v2 claw": ["v2CLa", "v2CLb", "v2CLc"], "utility": UT}
    print("\n== 7. pooled events")
    for nm, ss in sets.items():
        go = [x[1] for s in ss for x in e[s]["_go"]]
        re_ = [x for s in ss for x in e[s]["_react"]]
        kc = [x for s in ss for x in e[s]["_kill_change"]]
        ri = [x for s in ss for x in e[s]["_jump_rise"]]
        out[nm] = dict(go=H.q(go, 2), go_already=r2(np.mean(np.array(go) == 0)), go_over_1s=r2(np.mean(np.array(go) > 1)),
                       react_not_walking=H.q([x[1] for x in re_ if not x[2]], 2), react_n=len(re_),
                       react_already=r2(np.mean([x[2] for x in re_])) if re_ else None, kill_change=H.q(kc, 2),
                       kill_change_under_015=r2(np.mean(np.array(kc) < 0.15)), jump_rise=H.q(ri, 0),
                       low_jumps=r2(np.mean(np.array(ri) < 65)))
        print(f"{nm:9s}", out[nm])
    cp = json.loads((OUT / "capture_aligned.json").read_text(encoding="utf-8"))
    print("-- by capture:")
    for n in ["REF"] + card + ["M1", "M2", "M3", "SP", "PL1", "v2L1a", "v2L1c", "v2L1e", "v2ATa", "v2ATb", "v2CLc"]:
        c = cp[n]
        out["capture " + n] = {k: c[k] for k in c if not k.startswith("_")}
        print(f"{n:6s} rope tries {c['rope_tries']} fail {c['rope_fail_rate']} again {c['rope_again']} | up jumps {c['upjumps']} miss "
              f"{c['upjump_miss_rate']} | take-off iqr {c['takeoff_iqr'].get('p50')} on {c['links_5']} links | route bits "
              f"{c['route_entropy_bits'].get('p50')} rep3 {c['route_repeat3'].get('p50')} there-and-back {c['route_aba'].get('p50')} | fano kills {c['fano_kills']} moves "
              f"{c['fano_moves']} jumps {c['fano_jumps']} | rests/10 min {c['rests_per_10min']} | knocks/min {c['knocks_per_min']}")
    # the take-off place on the same links, Line 1: K1 against REF, and the old bot
    gmd = lambda v: float(np.abs(np.subtract.outer(v, v)).sum() / (len(v) * (len(v) - 1)))  # noqa: E731
    per = {n: {tuple(t[:3]): t[3] for t in cp[n]["_takeoffs"]} for n in ["REF", "K1", "SP", "PL1"] + T.BOTS["v2spear"]}
    v2 = {}
    for n in T.BOTS["v2spear"]:
        for k, v in per[n].items():
            if len(v) >= 4:
                v2.setdefault(k, []).append((gmd(v), len(v)))
    v2 = {k: float(np.average([a for a, _ in v], weights=[c for _, c in v])) for k, v in v2.items()}
    same = [(k, gmd(per["K1"][k]), gmd(v), len(per["K1"][k]), len(v)) for k, v in per["REF"].items()
            if len(v) >= 4 and len(per["K1"].get(k, [])) >= 4]
    out["takeoff K1/REF on the same links"] = dict(links=len(same), ratio=H.q([a / b for _, a, b, *_ in same if b > 0], 2),
                                                   K1_px=H.q([a for _, a, *_ in same], 1), REF_px=H.q([b for _, _, b, *_ in same], 1))
    for n in ("REF", "K1"):
        out[f"takeoff v2/{n} on the same links"] = H.q([v2[k] / gmd(v) for k, v in per[n].items()
                                                       if len(v) >= 4 and k in v2 and gmd(v) > 0], 2)
    print({k: v for k, v in out.items() if k.startswith("takeoff")})
    out["responses"] = responses(card)
    (OUT / "test_7_events.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def main():
    card = [a for a in sys.argv[1:] if not a.startswith("--") and not a.isdigit()]
    parts = sys.argv[sys.argv.index("--parts") + 1] if "--parts" in sys.argv else "1234567"
    if "1" in parts:
        features(card)
    if "2" in parts:
        day(card)
    if "3" in parts:
        maps(card)
    if "4" in parts and "6" not in parts:
        print("\n== 4. the range test")
        (OUT / "test_4_range.json").write_text(json.dumps(ranges(card), indent=1), encoding="utf-8")
    if "5" in parts:
        per_feature(card)
    if "6" in parts:                                        # holds part 4 (the 60 s windows)
        lengths(card)
    if "7" in parts:
        events(card)


if __name__ == "__main__":
    main()
