"""Movement plan, S2: ONE RECORDING, SEVERAL KINDS OF MOB - every shooting and holding number split by the TARGET's kind, by
the blow it is (1st, 2nd ...), and by what else is in reach. Made for K3 (Jr. Necki dies by 1 blow, Ligator by 3).

    python tools/brain/mv_s2_kinds.py [NAME ...] [--raised]      -> S2/kinds_<NAME>[-r].json, prints; --raised: without the
                                                                 half-blind ground floor (mv_s2_tables.GROUND)
    python tools/brain/mv_s2_kinds.py --rule                      -> S2/rule_kinds.json: the one rule per kind of target

1  per kind        casts whose target is sure (kill or reaction). spot = the NEXT cast within 30 px on the same floor; run = the
                   cast stands in a run of 2 or more casts from one spot (mv_s2_tables' runs); need = blows still needed
2  cells           moving | first | band, the kinds of shot by target kind, n of each
3  the next cast   after a cast: the target LIVES (the blow it was), or is KILLED, by the live mobs left in reach (band, R): none /
                   only kind A / only kind B / both; the same by what the next cast's target really was
4  the first shot  no wounded mob in reach, a mob of both kinds in reach (either side): the kind shot at, by which was the nearer;
                   and with a wounded one alive in reach: is it the one shot at?
5  left alive      a mob of 2+ blows: after its first blow, what the next cast at another mob was for, and the ones never finished
"""
import collections
import json
import sys

import numpy as np

import mv_s2_lib as L
import mv_s2_tables as TB
from mv_s2_lib import q, KINDS

pc = lambda a, b: round(100 * a / b, 1) if b else None  # noqa: E731


def mix(V):
    n = collections.Counter(c["kind"] for c in V)
    return "/".join(f"{100 * n[k] / len(V):.0f}" for k in KINDS) if V else "-"


def ci(v, blk, n=800):
    """90 % interval of a share, 60-second blocks redrawn"""
    v, blk = np.asarray(v, float), np.asarray(blk)
    if len(v) < 5:
        return None
    u = np.unique(blk)
    s, k = np.array([v[blk == b].sum() for b in u]), np.array([(blk == b).sum() for b in u])
    rng = np.random.default_rng(0)
    p = [s[i].sum() / k[i].sum() for i in (rng.integers(0, len(u), len(u)) for _ in range(n))]
    return [round(100 * float(x), 1) for x in np.percentile(p, [5, 95])]


def prepare(s, raised):
    d = L.load(s)
    a, cp = d.a, d.a.cp
    KD = d.info["KD"]
    rid = lambda k: d.root.get(k, k)  # noqa: E731
    skip = TB.GROUND.get(s) if raised else None
    cur = None
    for c in d.casts:
        c["on"] = c["ok"] and c["kind"] != "thrown" and (skip is None or int(c["floor"]) != skip) and not any(x <= c["t"] < y for x, y in L.OUTSIDE.get(s, ()))
        if cur is not None and c["ok"] and abs(c["x"] - cur[0]["x"]) <= 30 and abs(c["gy"] - cur[0]["gy"]) <= 30:
            cur.append(c)
        else:
            cur = [c]
        c["runl"] = cur
    doomed = {k["mob"]: d.casts[k["cast"]]["t"] for k in d.kills if k["mob"] is not None}
    blows = collections.Counter()
    first_blow = {}
    for k, c in enumerate(d.casts):
        c["nx"] = d.casts[k + 1] if k + 1 < len(d.casts) else None
        c["wounded_before"] = {m for m, n in blows.items()}
        sure = c["how"] in ("kill", "react")
        c["blow"] = blows[c["tg"]] + 1 if sure else None
        if sure:
            blows[c["tg"]] += 1
            first_blow.setdefault(c["tg"], k)
        c["name"] = KD[c["tkind"]]["name"] if c["tkind"] is not None else None
        e = c["nx"]
        c["spot"] = bool(e is not None and e["ok"] and c["ok"] and abs(e["x"] - c["x"]) <= 30 and abs(e["gy"] - c["gy"]) <= 30)
        # what is left in reach once this cast has done its work (at the swing's end, or at the next key)
        c["left"] = None
        if c["ok"]:
            i = a.ix(min(c["t"] + c["sw"], e["t"] if e is not None else 1e9))
            if np.isfinite(a.x[i]):
                c["left"] = collections.Counter(KD[m[1]]["name"] for m in cp.mobs[i] if m[5] in L.LIVE and doomed.get(rid(m[0]), 1e9) > c["t"] + 1e-6
                                                and abs(m[2] - a.x[i]) <= d.R and -130 <= m[3] - c["gy"] <= 80)
            j = c["i"]
            c["seen"] = [(abs(m[2] - c["x"]), KD[m[1]]["name"], rid(m[0]), (m[2] - c["x"]) * c["f"] > 0) for m in cp.mobs[j] if m[5] in L.LIVE
                         and doomed.get(rid(m[0]), 1e9) >= c["t"] - 1e-6 and abs(m[2] - c["x"]) <= d.R and -130 <= m[3] - c["gy"] <= 80]
    return d, first_blow, blows, doomed


def one(s, raised, say):
    d, first_blow, blows, doomed = prepare(s, raised)
    a = d.a
    C = [c for c in d.casts if c["on"]]
    out = dict(name=s, raised=raised)
    say(f"\n===== {s}{' raised floors only' if raised else ''}: casts {len(C)}")
    S = [c for c in C if c["how"] in ("kill", "react") and c["name"]]
    names = [n for n, k in collections.Counter(c["name"] for c in S).most_common() if k >= 15]
    dt, play = a.dt, d.play
    # 1
    say(f"1. per target kind ({'/'.join(KINDS)} %; floor casts = without move)")
    out["kinds"] = {}
    G = {n: [c for c in S if c["name"] == n] for n in names}
    for n in names:
        for b in (1, 2, 3, 4):
            V = [c for c in G[n] if min(c["blow"], 4) == b]
            if b > 1 and len(V) >= 15 or b == 1 and any(c["blow"] > 1 for c in G[n]):
                G[f"{n}, blow {b}{'+' if b == 4 else ''}"] = V
        V = [c for c in G[n] if c["first"] and c["moving"]]
        G[f"{n}, first cast, moving"] = V
        # a fresh start: no cast in the 1.2 s before
    pv = {id(c): p for p, c in zip([None] + d.casts, d.casts)}
    for n in names:
        G[f"{n}, first cast, no cast 1.2 s before"] = [c for c in G[n] if c["first"] and (pv[id(c)] is None or c["t"] - pv[id(c)]["t"] > 1.2)]
        G[f"{n}, first cast, chained (< 1.2 s)"] = [c for c in G[n] if c["first"] and pv[id(c)] is not None and c["t"] - pv[id(c)]["t"] <= 1.2]
    for g, V in G.items():
        if len(V) < 8:
            continue
        F = [c for c in V if c["kind"] != "move"]
        if not F:
            continue
        gr = [c["kind"] in ("ground", "held") for c in F]
        r = out["kinds"][g] = dict(
            n=len(V), kinds=mix(V), n_floor=len(F), floor=mix(F), ground=pc(sum(gr), len(gr)), ground_ci=ci(gr, [c["t"] // 60 for c in F]),
            jump=pc(sum(c["kind"] == "jump" for c in F), len(F)), jump_ci=ci([c["kind"] == "jump" for c in F], [c["t"] // 60 for c in F]),
            meant=pc(sum(c["kind"] in ("ground", "held") and c.get("slip") is None for c in F), len(F)),
            standing=pc(sum(c["kind"] != "jump" for c in F), len(F)),
            walk=pc(sum(c["walk"] for c in V), len(V)), moving=pc(sum(c["moving"] for c in V), len(V)), air=pc(sum(c["air"] for c in V), len(V)),
            run2=pc(sum(len(c["runl"]) >= 2 for c in V), len(V)), run3=pc(sum(len(c["runl"]) >= 3 for c in V), len(V)),
            spot=pc(sum(c["spot"] for c in V), len(V)), dist=q([abs(c["tdx"]) / d.R for c in V if c["tdx"] is not None]),
            n200=round(float(np.mean([c["n200"] for c in V])), 2))
        say(f"  {g:44s} n {len(V):4d} all {r['kinds']:16s} | floor {r['floor']:15s} jump {r['jump']} {r['jump_ci']} ground+held {r['ground']} {r['ground_ci']} meant {r['meant']} "
            f"| walk {r['walk']} moving {r['moving']} air {r['air']} | run2 {r['run2']} run3 {r['run3']} next from the spot {r['spot']} | dist {r['dist'].get('p10')}/{r['dist'].get('p50')}/{r['dist'].get('p90')}")
    out["hold"] = {}
    px = np.abs(np.diff(a.x, append=np.nan))
    px[~np.isfinite(px) | (px > 40)] = 0
    for n in names:
        D, W, A_, T_ = [], [], [], []
        for k in d.kills:
            if k["mob"] is None or not k["chain"] or k["ekind"] is None or d.info["KD"][k["ekind"]]["name"] != n:
                continue
            c = d.casts[k["chain"][0]]
            i, j = c["i"], a.ix(k["td"])
            if not c["on"] or not (np.isfinite(a.x[i]) and np.isfinite(a.x[j])) or k["td"] - c["t"] > 15:
                continue
            D.append(abs(a.x[j] - a.x[i])); W.append(px[i:j].sum()); A_.append((a.pl[i:j] == a.cp.AIR).sum() >= 6); T_.append(k["td"] - c["t"])
        out["hold"][n] = dict(displacement=q(D, 0), path=q(W, 0), left_ground=pc(sum(A_), len(A_)), s=q(T_),
                              within30=pc(sum(x <= 30 for x in D), len(D)))
        say(f"  first cast -> death, {n}: displacement {L.qs(q(D, 0))}; path {L.qs(q(W, 0))}; <= 30 px {out['hold'][n]['within30']} %; left the ground "
            f"{out['hold'][n]['left_ground']} %; s {L.qs(q(T_))}")
    # 2
    say("2. cells moving|first|band: by target kind, floor casts jump/place/ground/held/move %")
    out["cells"] = {}
    F = [c for c in S if c["kind"] != "move" and c["band"] is not None]
    for key in sorted({(c["moving"], c["first"], c["band"]) for c in F}, reverse=True):
        row = {n: [c for c in F if c["name"] == n and (c["moving"], c["first"], c["band"]) == key] for n in names}
        nm = f"{'moving' if key[0] else 'still'}|{'first' if key[1] else 'later'}|{key[2]}"
        out["cells"][nm] = {n: dict(n=len(V), kinds=mix(V)) for n, V in row.items()}
        if sum(len(V) >= 8 for V in row.values()) >= 1 and max(map(len, row.values())) >= 8:
            say(f"  {nm:16s} " + "   ".join(f"{n} {mix(V):15s} ({len(V)})" for n, V in row.items()))
    # 3
    say("3. the next cast, by what this one left: same spot %, [90 %], px p50, next is a standing kind %, walk key at it %, another floor %, s p50")
    out["after"] = {}
    H = collections.defaultdict(list)
    multi = {n for n in names if np.mean([k["sure"] for k in d.kills if k["mob"] is not None and k["chain"] and k["ekind"] is not None
                                          and d.info["KD"][k["ekind"]]["name"] == n] or [1]) >= 1.5}
    for c in C:
        e = c["nx"]
        if e is None or not e["ok"] or c["left"] is None or c["how"] not in ("kill", "react") or not c["name"]:
            continue
        if c.get("kill") is None:
            H[f"{c['name']} LIVES after blow {min(c['blow'], 3)}"].append((c, e))
        else:
            left = [n for n in c["left"]]
            hard, easy = any(n in multi for n in left), any(n not in multi for n in left)
            z = "both kinds" if hard and easy else "only 2+ blow mobs" if hard else "only 1 blow mobs" if easy else "none"
            H[f"KILLED ({c['name']}), left in reach: {z}"].append((c, e))
            H[f"KILLED (any), left in reach: {z}"].append((c, e))
            if left and e["name"] and e["t"] - c["t"] <= 3:
                H[f"KILLED (any), mobs left, the next target is a {e['name']}"].append((c, e))
                if hard and easy:
                    H[f"KILLED (any), both kinds left, the next target is a {e['name']}"].append((c, e))
    for g in sorted(H):
        V = H[g]
        if len(V) < 6:
            continue
        sp = [c["spot"] for c, _ in V]
        r = out["after"][g] = dict(n=len(V), spot=pc(sum(sp), len(sp)), ci=ci(sp, [c["t"] // 60 for c, _ in V]), px=q([abs(e["x"] - c["x"]) for c, e in V], 0),
                                   standing=pc(sum(e["kind"] not in ("jump", "move") for _, e in V), len(V)), ground=pc(sum(e["kind"] in ("ground", "held") for _, e in V), len(V)),
                                   walk=pc(sum(e["walk"] for _, e in V), len(V)), floor=pc(sum(e["floor"] != c["floor"] for c, e in V), len(V)), s=q([e["t"] - c["t"] for c, e in V]))
        say(f"  {g:74s} n {len(V):4d} spot {r['spot']} {r['ci']} px {r['px']['p10']:.0f}/{r['px']['p50']:.0f}/{r['px']['p90']:.0f} standing {r['standing']} ground {r['ground']} "
            f"walk {r['walk']} floor {r['floor']} s {r['s']['p50']}")
    # 4
    say("4. the kind shot at when both kinds are in reach")
    out["choice"] = {}
    P = collections.Counter()
    for c in S:
        kinds = {n in multi for _, n, _, _ in c["seen"]}
        if len(kinds) < 2:
            continue
        w = [z for z in c["seen"] if z[2] in c["wounded_before"] and z[1] in multi]
        tgt = "hard" if c["name"] in multi else "easy"
        if w:
            P[("wounded in reach", "shot it" if c["tg"] in {z[2] for z in w} else f"shot another: {tgt}")] += 1
            continue
        near = {h: min(z[0] for z in c["seen"] if (z[1] in multi) == h) for h in (True, False)}
        who = "hard nearer" if near[True] < near[False] else "easy nearer"
        P[(who, tgt)] += 1
        P[("all", tgt)] += 1
        sides = {(z[1] in multi, z[3]) for z in c["seen"]}
        if (True, True) in sides and (False, True) in sides:
            nf = {h: min(z[0] for z in c["seen"] if (z[1] in multi) == h and z[3]) for h in (True, False)}
            P[("both in FRONT, " + ("hard nearer" if nf[True] < nf[False] else "easy nearer"), tgt)] += 1
        elif (True, True) in sides or (False, True) in sides:
            P[("one kind in front, the other only behind", tgt)] += 1
        L_ = [z[0] for z in c["seen"]]
        t0 = next((z[0] for z in c["seen"] if z[2] == c["tg"]), None)
        P[("the nearest mob of all is the one shot at", "yes" if t0 is not None and t0 <= min(L_) + 1 else "no")] += 1
    for k, v in sorted(P.items()):
        tot = sum(x for z, x in P.items() if z[0] == k[0])
        out["choice"][" | ".join(k)] = [v, pc(v, tot)]
        say(f"  {k[0]:48s} {k[1]:24s} {v:4d} = {pc(v, tot)} %")
    # 5
    say("5. a 2+ blow mob after its first blow")
    B = collections.Counter()
    why, unfinished = collections.Counter(), []
    kill_of = {k["mob"]: k for k in d.kills if k["mob"] is not None}
    for m, k0 in first_blow.items():
        c = d.casts[k0]
        if c["name"] not in multi or not c["on"]:
            continue
        K = kill_of.get(m)
        last = K["cast"] if K else None
        seq = d.casts[k0 + 1:last + 1] if last is not None else d.casts[k0 + 1:k0 + 40]
        if last == k0:
            B["died by the first blow seen"] += 1
            continue
        other = [z for z in seq if z["how"] in ("kill", "react") and z["tg"] != m]
        if K:
            B["finished with no cast at another mob between" if not other else "finished, casts at another mob between"] += 1
            if other:
                why[f"{other[0]['name']} ({'killed' if other[0].get('kill') is not None else 'hit'})"] += 1
        else:
            B["never finished (its id)"] += 1
            unfinished.append(k0)
    U = collections.Counter()
    ex = []
    for k0 in unfinished:
        c = d.casts[k0]
        m = c["tg"]
        lastb = max(k for k, z in enumerate(d.casts) if z["tg"] == m and z["how"] == "react")
        z = d.casts[lastb]
        nxt = d.casts[lastb + 1:lastb + 3]
        # a kill of that kind near the place within 6 s: the same mob under another id
        same = any(k["mob"] is not None and k["mob"] != m and k["ekind"] == z["tkind"] and 0 < k["t"] - z["t"] <= 6 and k["cast"] is not None
                   and abs(d.casts[k["cast"]]["x"] + (d.casts[k["cast"]]["tdx"] or 0) * d.casts[k["cast"]]["f"] - z["x"] - (z["tdx"] or 0) * z["f"]) <= 120 for k in d.kills)
        lab = "probably the same mob killed under another id (a kill of its kind within 120 px, 6 s)" if same else \
            "left: we changed floor" if nxt and nxt[0]["floor"] != z["floor"] else "left: the next cast at a " + str(nxt[0]["name"]) if nxt and nxt[0]["how"] in ("kill", "react") else "left: other"
        U[lab] += 1
        ex.append((round(z["t"], 1), lab))
    out["left"] = dict(fate=dict(B), between=dict(why), unfinished=dict(U), cases=ex[:40])
    say(f"  {dict(B)}\n  casts at another mob in between, the first of them: {dict(why.most_common())}\n  never finished: {dict(U.most_common())}\n  cases {ex[:14]}")
    (L.OUT / f"kinds_{s}{'-r' if raised else ''}.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


def rule(say):
    """fitted on the other families; graded on K3's (M3's) floor casts, all and per kind of target. The casts a kill: the
    TARGET's kind's (+K), the recording's average for every target (+avg), none (hab)."""
    import mv_s2_rule as RU
    S = ["REF", "K1", "K2", "K3", "M1", "M2", "M3", "JJ2"]
    D = {s: RU.rows(s, True) for s in S}
    av = {s: float(np.mean([k["sure"] for k in L.load(s, need_a=False).kills if k["mob"] is not None and k["chain"]])) for s in S}
    for s in S:
        for r in D[s]:
            r["avg"] = av[s]
    say("K of the targets: " + "; ".join(f"{s} {sorted({round(r['K'], 2) for r in D[s]})} mean {av[s]:.2f}" for s in S))

    def X(R, what):
        if what == "hab":
            return RU.X(R, "hab")
        if what == "+avg":
            R = [dict(r, K=r["avg"], live=int(r["avg"] >= 1.5)) for r in R]
        return RU.X(R, "+K" if what in ("+avg", "+K") else "+near")
    out = {}

    def grade(title, train, test, sel):
        T = [(r, len(D[z])) for z in train for r in D[z]]
        w = np.array([1 / np.sqrt(n) for _, n in T])
        Rt = [r for r, _ in T]
        yt = np.array([r["y"] for r in Rt])
        R = D[test]
        y = np.array([r["y"] for r in R])
        P = {k: RU.fit(X(Rt, k), yt, w)(X(R, k)) for k in ("hab", "+avg", "+K", "+near")}
        blk = np.array([r["blk"] for r in R])
        fold = {k: i % 5 for i, k in enumerate(np.random.default_rng(0).permutation(np.unique(blk)))}
        f = np.array([fold[k] for k in blk])
        for nm, k in (("own", "+near"), ("flat", None)):
            p = np.zeros((len(y), 5))
            for i in range(5):
                a = f != i
                Ra, Rb = [r for r, u in zip(R, a) if u], [r for r, u in zip(R, a) if not u]
                p[~a] = RU.fit(X(Ra, k), y[a])(X(Rb, k)) if k else np.bincount(y[a], minlength=5) / a.sum()
            P[nm] = p
        for lab, fn in sel.items():
            m = np.array([fn(r) for r in R])
            if m.sum() < 15:
                continue
            say(f"-- {title}, {lab}: n {m.sum()}, real {'/'.join(f'{100 * v:.0f}' for v in np.bincount(y[m], minlength=5)[:4] / m.sum())}")
            for k, p in P.items():
                z = RU.score(p[m], y[m])
                out[f"{title}, {lab}, {k}"] = dict(z, n=int(m.sum()))
                say(f"     {k:6s} loss {z['loss']:.3f} TV {z['TV']:.3f} predicts {'/'.join(f'{v:.0f}' for v in z['pred'][:4])}")
    sel = {"all": lambda r: True, "1-blow targets": lambda r: r["K"] < 1.5, "2+ blow targets": lambda r: r["K"] >= 1.5}
    others = ["REF", "K1", "K2", "M1", "M2", "JJ2"]
    grade("K3 from REF K1 K2 M1 M2 JJ2", others, "K3", sel)
    grade("K3 from REF K1 K2 M1 M2 (no JJ2)", others[:-1], "K3", sel)
    grade("K3 from M3 alone", ["M3"], "K3", sel)
    for t in ("REF", "K1", "K2", "M1", "M2", "M3", "JJ2"):
        grade(f"{t} from K3 alone", ["K3"], t, sel)
    (L.OUT / "rule_kinds.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    txt = []

    def say(t):
        txt.append(t)
        print(t)
    if "--rule" in sys.argv:
        rule(say)
        (L.OUT / "rule_kinds.txt").write_text("\n".join(txt), encoding="utf-8")
    else:
        for s in L.names(sys.argv[1:], ("K3",)):
            one(s, "--raised" in sys.argv, say)
            (L.OUT / f"kinds_{s}{'-r' if '--raised' in sys.argv else ''}.txt").write_text("\n".join(txt), encoding="utf-8")
