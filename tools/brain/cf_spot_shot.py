"""THE SHOT: travelling or in place, in the same situation, CF against K3; and what a rule on the landing would have saved.

    python tools/brain/cf_spot_shot.py         -> careful/cf_spot_shot.json, prints

CASTS     every jump-shot (mv_s2_lib kinds `jump` = travelling, `place` = in place) whose flight we saw (by = place), all floors; `keys` (our tag hidden, the
          ground's grass) are counted apart. hit / touched = hits_eye.json's opportunity of the same cast (0.1 s after the take-off .. 0.3 s after the landing).
THE HOP   what a travelling shot would do or did: from the take-off, HOP = 91 px (his own p50) in 0.56 s, the way he went (jump) or the way he faced (place).
d         the body gap from that landing to the nearest SURVIVING mob of the floor (not doomed, not the one this very cast kills), each mob walked on at its own
          speed of the 0.3 s before for 0.56 s: known at the take-off, no hindsight. d0 = the same for staying where he is. off = the landing is past the floor's end.
SAME SITUATION  a logistic model (ridge 1) of `travelling` on d's bins, d0's bins, the target's kind, distance (4 bins), blows left, off, floor ground / raised; fitted on K3 and
          asked about CF's casts and the other way: the share it expects against the share seen. The part it does not explain = a choice.
THE RULE  "no travelling jump-shot with d under D": the shots it changes, their hits and touches, less what in-place shots with the same d0 cost.
"""
import json

import numpy as np

import cf_spot_lib as Z
from cf_spot_lib import HALF, pc, q

HOP, AIR = 91.0, 0.56
DB = [(-1, 1, "0"), (1, 30, "1-30"), (30, 60, "30-60"), (60, 100, "60-100"), (100, 150, "100-150"), (150, 250, "150-250"), (250, 1e9, "250+ / none")]
TB = [(0, 100), (100, 180), (180, 260), (260, 999)]


def table(z):
    ev = json.loads((Z.L.CAREFUL / "hits_eye.json").read_text(encoding="utf-8"))[z.s]["opps"]
    got = {(k, round(e["t"], 4)): e for k, nm in (("jump", "jump-shot travelling"), ("place", "jump-shot in place")) for e in ev[nm]}
    out = []
    for c in z.d.casts:
        if c["kind"] not in ("jump", "place") or not c.get("flight"):
            continue
        e = got.get((c["kind"], round(c["t"], 4)))
        if e is None:
            continue
        i = z.ix(c["flight"][0])
        f = int(z.a.floor[i])
        x0 = float(z.x[i])
        dr = (np.sign(c["dx_j"]) if c["kind"] == "jump" else c["f"]) or c["f"]
        xl = x0 + dr * HOP
        ms = z.mobs(i, own=f, t=c["t"] + 0.01)

        def gap(x, ms=ms):
            return min(((abs(m[1] + m[5] * AIR - x) - HALF[m[4]], m[4]) for m in ms), default=(999.0, None))
        d, d0 = gap(xl), gap(x0)
        a, b = float(z.a.lines[f][0].min()) if f in z.a.lines else -1e9, float(z.a.lines[f][0].max()) if f in z.a.lines else 1e9
        out.append(dict(t=c["t"], go=c["kind"] == "jump", d=max(0.0, d[0]), dk=d[1], d0=max(0.0, d0[0]), d0k=d0[1], off=not a <= xl <= b, floor=f, tk=c["tkind"], tdx=c["tdx"], need=c["need"], first=c["first"], nR=c["nR"], by=c["by"],
                        touched=e["touched"], hit=e["hit"], back=bool(c["kind"] == "jump" and c["dx_j"] * c["f"] < 0), dx=c["dx_j"], blk=int(c["t"] // 60), sit=e["mob"],
                        n=len(ms)))
    return out


def b_(v, B):
    return next(k for k, z in enumerate(B) if z[0] <= v < z[1])


def X(Q):
    R = []
    for r in Q:
        t = b_(min(998, abs(r["tdx"])), TB) if r["tdx"] is not None else 4
        R.append(np.r_[1.0, np.eye(7)[b_(r["d"], DB)], np.eye(7)[b_(r["d0"], DB)], r["tk"] == 29, np.eye(5)[t], np.eye(4)[min(3, (r["need"] or 0))], r["off"], r["floor"] == 17, r["first"], min(3, r["nR"])])
    return np.array(R, float)


def logit(A, y, l2=1.0):
    w = np.zeros(A.shape[1])
    P = np.full(len(w), l2)
    P[0] = 1e-3
    for _ in range(50):
        p = 1 / (1 + np.exp(-A @ w))
        s = np.linalg.solve((A * (p * (1 - p))[:, None]).T @ A + np.diag(P), A.T @ (y - p) - P * w)
        w += s
        if np.abs(s).max() < 1e-7:
            break
    return w


def main():
    D = {s: table(Z.load(s)) for s in ("K3", "CF")}
    V = {s: [r for r in D[s] if r["by"] == "place"] for s in D}
    out = {}
    for s in D:
        print(s, "jump-shots", len(D[s]), "seen", len(V[s]), "| travelling", pc(sum(r["go"] for r in D[s]), len(D[s])), "seen", pc(sum(r["go"] for r in V[s]), len(V[s])), "| hits, touches of the travelling seen",
              sum(r["hit"] for r in V[s] if r["go"]), sum(r["touched"] for r in V[s] if r["go"]))
    y = {s: np.array([r["go"] for r in V[s]], float) for s in D}

    def line(name, fn, W=V):
        r = []
        for s in ("K3", "CF"):
            Q = [r_ for r_ in W[s] if fn(r_)]
            k = sum(r_["go"] for r_ in Q)
            r.append(f"{len(Q) / len(W[s]):4.0%} of the shots, travelling {pc(k, len(Q)):>12}" + (f" [{100 * Z.boot([r_['go'] for r_ in Q], [r_['blk'] for r_ in Q])[0]:.0f}, {100 * Z.boot([r_['go'] for r_ in Q], [r_['blk'] for r_ in Q])[1]:.0f}]" if len(Q) > 9 else ""))
        print(f"  {name:34} K3 {r[0]:52} CF {r[1]}")
    print("\nby d, the gap at the landing of a hop (forecast at the take-off):")
    for p, r, nm in DB:
        line(nm, lambda z, p=p, r=r: p <= z["d"] < r)
    print("by d0, the gap where he is:")
    for p, r, nm in DB:
        line(nm, lambda z, p=p, r=r: p <= z["d0"] < r)
    print("by the target:")
    for k in (18, 29):
        for n in ((1,) if k == 18 else (3, 2, 1)):
            line(f"{Z.NAME[k]}, blows left {n}", lambda z, k=k, n=n: z["tk"] == k and z["need"] == n)
        for p, r in TB:
            line(f"{Z.NAME[k]} at {p}-{r} px", lambda z, k=k, p=p, r=r: z["tk"] == k and z["tdx"] is not None and p <= abs(z["tdx"]) < r)
    line("the hop would pass the floor's end", lambda z: z["off"])
    line("a raised floor", lambda z: z["floor"] != 17)
    line("the ground (seen)", lambda z: z["floor"] == 17)
    line("the first shot at this mob", lambda z: z["first"])
    line("a later shot at it", lambda z: not z["first"])
    for a, b in ((0, 300), (300, 600), (600, 900), (900, 1200), (1200, 1500), (1500, 2000)):
        line(f"minutes {a // 60}-{b // 60}", lambda z, a=a, b=b: a <= z["t"] < b)
    print("\nthe same situation: fitted on one, asked about the other")
    for tr, te in (("K3", "CF"), ("CF", "K3")):
        w = logit(X(V[tr]), y[tr])
        p = 1 / (1 + np.exp(-X(V[te]) @ w))
        df = Z.boot(y[te] - p, [r["blk"] for r in V[te]])
        lo = float(np.mean((p > .5) == y[te]))
        print(f"  {tr} -> {te}: the model expects {p.mean():.0%} travelling, seen {y[te].mean():.0%}; {tr} itself {y[tr].mean():.0%}. Not explained {y[te].mean() - p.mean():+.0%} [{df[0]:+.0%}, {df[1]:+.0%}]; right {lo:.0%}")
        out[f"{tr}->{te}"] = dict(expect=float(p.mean()), seen=float(y[te].mean()), own=float(y[tr].mean()), diff90=list(map(float, df)))
    # both, with a CF term
    A = np.concatenate([np.c_[X(V[s]), np.full(len(V[s]), s == "CF")] for s in ("K3", "CF")])
    w = logit(A, np.r_[y["K3"], y["CF"]])
    print("  one model for both, CF's own term (log odds)", round(float(w[-1]), 2), "= odds x", round(float(np.exp(w[-1])), 2))
    print("\nhit rates of travelling / in place, by d (landing) for travelling, d0 (own place) for in place")
    for p, r, nm in DB:
        t = []
        for s in ("K3", "CF"):
            Q = [z for z in V[s] if z["go"] and p <= z["d"] < r]
            P = [z for z in V[s] if not z["go"] and p <= z["d0"] < r]
            t.append(f"{s} travelling hit {pc(sum(z['hit'] for z in Q), len(Q)):>11} touched {pc(sum(z['touched'] for z in Q), len(Q)):>11} | in place hit {pc(sum(z['hit'] for z in P), len(P)):>11} touched {pc(sum(z['touched'] for z in P), len(P)):>11}")
        print(f"  {nm:12}", "   ".join(t))
    base = {}
    pool = [z for s in V for z in V[s] if not z["go"]]
    for k, (p, r, nm) in enumerate(DB):
        Q = [z for z in pool if p <= z["d0"] < r]
        base[k] = (np.mean([z["hit"] for z in Q]), np.mean([z["touched"] for z in Q])) if Q else (0, 0)
    print("\nthe rule: no travelling jump-shot with d under D")
    for who, sel in (("any surviving mob", lambda r: True), ("a surviving Ligator only", lambda r: r["dk"] == 29)):
        for lim in (1, 15, 30, 45, 60, 80, 100, 150):
            t = []
            for s in ("K3", "CF"):
                G = [r for r in V[s] if r["go"]]
                Q = [r for r in G if r["d"] < lim and sel(r)]
                n, h, tt = len(Q), sum(r["hit"] for r in Q), sum(r["touched"] for r in Q)
                back = sum(base[b_(r["d0"], DB)][0] for r in Q)
                bt = sum(base[b_(r["d0"], DB)][1] for r in Q)
                t.append(f"{s}: changes {n:3} of {len(G)} ({n / len(G):4.0%}; {n / len(z_casts[s]):4.1%} of all casts), their hits {h:2} of {sum(r['hit'] for r in G)}, touches {tt:2}; in place would cost {back:4.1f} / {bt:4.1f}: saves {h - back:4.1f} hits, {tt - bt:4.1f} touches")
                out[f"rule {who} {lim} {s}"] = dict(n=n, of=len(G), hits=h, touches=tt, back=float(back), backt=float(bt))
            print(f"  D {lim:3} {who[:18]:18}", "  ".join(t))
    # a side: does he shoot in place because the mob is ahead of the hop or because it is already beside him
    print("\nthe hop backs away from the target:", {s: pc(sum(r["back"] for r in V[s] if r["go"]), sum(r["go"] for r in V[s])) for s in V})
    for s in V:
        print(s, "travelling shots with d < 30 and what killed / hit: target kinds", {k: sum(1 for r in V[s] if r["go"] and r["d"] < 30 and r["dk"] == k) for k in (18, 29)}, "the target itself is the mob at the landing",
              sum(1 for r in V[s] if r["go"] and r["d"] < 30 and r["tdx"] is not None and abs(abs(r["tdx"]) - 91) < 70 and r["tk"] == r["dk"]))
    out["shots"] = D
    json.dump(out, open(Z.L.CAREFUL / "cf_spot_shot.json", "w", encoding="utf-8"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))


if __name__ == "__main__":
    z_casts = {s: Z.load(s).d.casts for s in ("K3", "CF")}
    main()
