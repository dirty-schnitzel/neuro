"""Letter n: whose is each number. numbers_<S>.jsonl (n_read.py) + the casts (S2) -> n/stars_<S>.json, one row a star.

  track   one number on the screen: sightings of the same value and colour at the same map place (+-10 px across; at most 4 looks
          missing). t0 = its first look (looks every 1/30 s), cx = its middle, y0 = the height of its large digit at t0 (map px).
  pair    two tracks, the second 0.01-0.32 s after the first (the nearest to 0.115 s), 5-60 px higher and within 45 px across: the two stars of a cast.
  lag     t0 of the first number - the attack key; expected a + b x the target's distance, fitted robustly per capture on the
          pairs that have one cast 0.35-1.35 s before them; a pair is the cast's when it is within TOL (4 sd, 0.09-0.20 s) of that line and
          0..reach + 60 px in front of us; pairs over the cast's own target (45 px) go first.
  mob     the live / hit / dying tracked mob nearest under the first number (|dx| <= 45 px, feet 20-170 px below its top).
"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_lib import *
import collections, bisect


def tracks(s, veil=True):
    L = [json.loads(l) for l in open(OUT / f"numbers_{s}.jsonl", encoding="utf-8")]
    if veil and (OUT / f"numbers_{s}v.jsonl").exists():                       # n_veil.py's looks, where the exact reader has none
        E = {}
        for r in L: E.setdefault(r["i"], []).append(r)
        W = [json.loads(l) for l in open(OUT / f"numbers_{s}v.jsonl", encoding="utf-8")]
        W = [r for r in W if not any(q["v"] is not None and abs(q["X"] - r["X"]) < 12 and abs(q["Y"] - r["Y"]) < 12 for d in (0, 1, -1, 2, -2) for q in E.get(r["i"] + d, []))]
        L = sorted(L + W, key=lambda r: r["i"])
    big, small = (24, 21) if s in ("REF", "M1", "M2") else (18, 15.75)
    out, live = [], []
    for r in L:
        if r["v"] is None: continue
        w = 98 * (.75 if small < 20 else 1) if r["v"] < 0 else big + small * (r["nd"] - 1)
        cx = r["mx"] + w / 2; live = [z for z in live if r["i"] - z["i1"] <= 10]
        z = next((z for z in live if z["v"] == r["v"] and z["c"] == r["c"] and z["i1"] < r["i"] and abs(z["cx1"] - cx) <= 10 and -14 < r["my"] - z["y1"] < 8), None)
        if z is None:
            z = dict(v=r["v"], c=r["c"], t0=r["t"], i0=r["i"], cx=cx, y0=r["my"], X=r["X"], Y=r["Y"], n=0, e=r["e"], nd=r["nd"]); live.append(z); out.append(z)
        z["n"] += 1; z["veil"] = z.get("veil", 0) + r.get("veil", 0); z["i1"], z["cx1"], z["y1"], z["t1"], z["emax"] = r["i"], cx, r["my"], r["t"], r["e"]
    # n_veil.py reads a number while it fades too: the same number at the same place within 1 s of its first look is the same one
    out.sort(key=lambda z: z["t0"]); keep = []
    for z in out:
        if z["veil"] and any(q["v"] == z["v"] and q["c"] == z["c"] and abs(q["cx"] - z["cx"]) <= 6 and 0 <= z["t0"] - q["t0"] < 1. and z["y0"] < q["y0"] - 5 for q in keep[-12:]): continue
        keep.append(z)
    return keep


def near_mob(c, z, wide=45):
    i, best = min(z["i0"] + 1, len(c.T) - 1), None
    for j in (i, i + 6, i - 6):
        if not 0 <= j < len(c.T): continue
        for k, (kind, x, y, st) in c.mobs[j].items():
            if st in ("offscreen",): continue
            dx, dy = abs(x - z["cx"]), y - z["y0"]
            if dx <= wide and 20 <= dy <= 190 and (best is None or dx + abs(j - i) < best[0]):
                best = (dx + abs(j - i), c.rid(k), kind, st, round(x - z["cx"], 1), round(dy, 1))
    return best


PLAIN = dict(JJ2="q", N5="q", REF="c", M1="c", M2="c", K1="c", K4="c", K3="c", CF="c")


FOREIGN = {("M1", 119), ("M1", 88), ("M1", 176)}       # seen by eye: the two numbers come with a cleric's Magic Claw (blue claws), not with our stars


def pairs(tr):
    """[(first, second or None)] of the tracks, in time order"""
    used, out = set(), []
    for i, a in enumerate(tr):
        if i in used: continue
        best = None
        for j in range(i + 1, len(tr)):
            b = tr[j]
            if b["t0"] - a["t0"] > .32: break
            up = a["y0"] - b["y0"]
            if j in used or b["t0"] - a["t0"] < .01 or not 5 <= up <= 60 or abs(b["cx"] - a["cx"]) > 45: continue
            e = abs(b["t0"] - a["t0"] - .115) + abs(up - 31) / 100
            if best is None or e < best[0]: best = (e, j)
        used.add(i)
        if best: used.add(best[1])
        out.append((a, tr[best[1]] if best else None))
    return out


def assign(s, veil=True):
    from keys_anatomy import load_keys, presses, stay_dir
    c = Cap(s); tr = [z for z in tracks(s, veil) if z["n"] >= 2 or z["emax"] < 5.5]; P = pairs(tr); R = c.info["R"]
    ct = [x["t"] for x in c.casts]; press = [p[0] for p in presses(load_keys(stay_dir(c.id)[0])).get(PLAIN[s], [])]
    d = lambda k, a: (a["cx"] - c.casts[k]["x"]) * c.casts[k]["f"]
    X = []
    for a, b in P:
        ks = range(bisect.bisect_left(ct, a["t0"] - 1.35), bisect.bisect_right(ct, a["t0"] - .3))
        if b is not None and len(ks) == 1 and 0 < d(ks[0], a) <= R + 60: X.append((d(ks[0], a), a["t0"] - ct[ks[0]]))
    X = np.array(X); keep = np.ones(len(X), bool)
    for _ in range(6):
        B, A = np.polyfit(X[keep, 0], X[keep, 1], 1); e = X[:, 1] - A - B * X[:, 0]; sd = 1.4826 * np.median(np.abs(e[keep])); keep = np.abs(e) <= max(.05, 3 * sd)
    fit = dict(a=float(A), b=float(B), n=len(X), kept=float(keep.mean()), sd=float(sd)); tol = min(.2, max(.09, 4 * sd))
    # pairs to casts, the best first; then single numbers to casts still without any
    own = {}; given = set()
    def go(single):
        C = []
        for q, (a, b) in enumerate(P):
            if q in given or (b is None) != single: continue
            for k in range(bisect.bisect_left(ct, a["t0"] - 1.5), bisect.bisect_right(ct, a["t0"] - .25)):
                if k in own or not np.isfinite(c.casts[k]["x"]) or not -20 <= d(k, a) <= R + 60: continue
                e = a["t0"] - ct[k] - A - B * max(d(k, a), 0); w = 0
                if single and abs(e - .11) < abs(e): e, w = e - .11, 1                # the second star's number alone
                if single and any(abs(a["t0"] - t - A - B * max(d(k, a), 0)) < .1 for t in press if not any(abs(t - z) < .05 for z in ct)): continue
                if (s, k) in FOREIGN: continue
                m = c.mob(a["i0"], c.casts[k]["tg"], 20) if c.casts[k]["tg"] is not None else None
                off = m is None or abs(m[1] - a["cx"]) > 45                           # not over the cast's own target: only when nothing else fits
                if abs(e) <= tol: C.append((abs(e) + .3 * off, q, k, w))
        for e, q, k, w in sorted(C):
            if q not in given and k not in own: own[k] = (q, w); given.add(q)
    go(False); go(True)
    return c, tr, P, own, given, fit


if __name__ == "__main__":
    s = sys.argv[1]; c, tr, P, own, given, fit = assign(s)
    KD = {}
    for i in {m[0] for ms in c.mobs[::50] for m in ms.values()} | {x["tkind"] for x in c.casts if x["tkind"]}:
        m = json.loads((ROOT / f"assets/mcw/mobs/{i}/mob.json").read_text(encoding="utf-8")); KD[i] = (m["name"], m["info"])
    dy = {}
    for i, ms in enumerate(c.mobs):
        for k, m in ms.items():
            if m[3] == "dying": dy.setdefault(c.rid(k), float(c.T[i]))
    rows = []
    for q, (a, b) in enumerate(P):
        k = next((k for k, v in own.items() if v[0] == q), None); cs = c.casts[k] if k is not None else None
        ma = near_mob(c, a); tg = None
        if cs is not None and cs["tg"] is not None:
            m = c.mob(a["i0"], cs["tg"], 20)
            if m and abs(m[1] - a["cx"]) <= 60: tg = cs["tg"]; kind = m[0]
        mob, kind = (tg, kind) if tg is not None else (ma[1], ma[2]) if ma else (None, None)
        # alone = no other mob within 70 px of the number at its first look, so the number is certainly this mob's
        alone = sum(abs(m[1] - a["cx"]) <= 70 and -10 <= m[2] - a["y0"] <= 260 and m[3] != "offscreen" for m in c.mobs[a["i0"]].values()) <= 1
        for w, z in enumerate((a, b)):
            if z is None: continue
            st = w if b is not None or k is None else own[k][1]
            rows.append(dict(cap=s, cast=k, key=cs and round(cs["t"], 4), star=st + 1, both=b is not None, t0=z["t0"], lag=cs and round(z["t0"] - cs["t"], 4), kind=kind, name=KD[kind][0] if kind in KD else None,
                v=z["v"], crit=z["c"], miss=z["v"] < 0, mob=mob, alone=alone, castkill=bool(cs and cs.get("kill") is not None), how=cs and cs["how"], dying=dy.get(mob), dist=cs and round((a["cx"] - cs["x"]) * cs["f"], 1),
                looks=z["n"], e=z["emax"], dx=ma and ma[4], above=ma and ma[5], cx=z["cx"], y0=z["y0"], i0=z["i0"], X=z["X"], Y=z["Y"], nd=z["nd"], air=cs and cs["air"]))
    none = [dict(cast=k, t=x["t"], how=x["how"], kind=x["tkind"], kill=x.get("kill") is not None, dry=x["dry"], tdx=x["tdx"], over=x["over"]) for k, x in enumerate(c.casts) if k not in own]
    (OUT / f"stars_{s}.json").write_text(json.dumps(dict(fit=fit, rows=rows, casts=len(c.casts), none=none, KD={k: dict(name=v[0], **{z: v[1].get(z) for z in ("level", "maxHP", "PDDamage", "eva")}) for k, v in KD.items()}), default=float), encoding="utf-8")
    print(s, "tracks", len(tr), "MISS", sum(z["v"] < 0 for z in tr), "pairs", sum(b is not None for a, b in P), "single", sum(b is None for a, b in P), "fit", fit)
    print("casts", len(c.casts), "with two", sum(P[q][1] is not None for q, w in own.values()), "with one", collections.Counter(w for q, w in own.values() if P[q][1] is None),
          "with none", collections.Counter((z["how"], z["kill"]) for z in none))
    print("numbers without a cast: pairs", sum(q not in given and P[q][1] is not None for q in range(len(P))), "single", sum(q not in given and P[q][1] is None for q in range(len(P))))
    print("casts without a number", [(z["cast"], round(z["t"], 1), z["how"], z["kill"]) for z in none][:40])
