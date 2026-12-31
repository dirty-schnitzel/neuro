"""Movement plan, S2: HOW THE HUNTING CHANGES WITH THE CASTS A KILL TAKES - the tables, one column a recording (definitions of a
cast, its kind and its target: mv_s2_lib.py).

    python tools/brain/mv_s2_tables.py [NAME ...] [--rebuild]       -> S2/tables_<NAME>.json each, S2/tables.txt

1 casts a kill     the chain's length per mob kind (all casts at the mob; "sure" = without the guesses)
2 kinds            shares of all casts but `thrown`; +- = 90 % interval, 60-second blocks redrawn 1,000 times
4 holding          first cast at a mob (its key) -> its first die pose: |our displacement|, path walked, left the ground;
                   px a 10 s of play (sideways path); walk key down at a cast's key; time by place (walk = on a floor at over
                   40 px/s over 0.2 s); runs of casts from within 30 px (and 30 px of height) of the run's first cast;
                   a STAY: on one floor within a window one reach wide, cut when we stand on another floor or the window is
                   overrun ("area": any floor, the window R wide and 200 px high)
5 jumps            take-offs from a floor by the jump key; with a throw = a cast's key between the jump key and the landing
6 near             live mobs in the band at each cast; hits (mv_g_events' knock-backs, one detector for all captures) and
                   what we did 0.05 s before; after a cast with a living mob within 150 px and 80 px of height at the
                   swing's end: up to the next cast (at most 2.5 s): leave (another floor), none (no cast), over (we crossed the
                   mob in the air), through (on the ground), away / toward (30 px or more), spot
7 after a kill     at the EXP step
8 heights          the target above the ground we stood on (tdg), above our feet (tdy)
9 the next cast    after a cast: the target lives / is killed and another is in the band within R / none is -> the next cast's
                   distance in px, from the same spot (<= 30 px), the floor changed, the seconds
"""
import bisect
import collections
import json
import sys

import numpy as np

import mv_s2_lib as L
from mv_s2_lib import q, qs, KINDS

TXT = []


def share(n, d):
    return round(100 * n / d, 1) if d else None


def boot(casts, key, t1, n=1000):
    rng = np.random.default_rng(0)
    bl = collections.defaultdict(collections.Counter)
    for c in casts:
        bl[int(c["t"] // 60)][key(c)] += 1
    B = list(bl.values())
    M = np.array([[b[k] for k in KINDS] for b in B], float)
    out = []
    for _ in range(n):
        s = M[rng.integers(0, len(M), len(M))].sum(0)
        out.append(s / s.sum())
    lo, hi = np.percentile(out, [5, 95], axis=0)
    return {k: (round(100 * lo[i], 1), round(100 * hi[i], 1)) for i, k in enumerate(KINDS)}


KEEP = {"K4": (194, 231)}                       # the platforms of "platform mode": NAME-p
GROUND = {"K3": 17, "M3": 60}                 # the half-blind ground floor (17 = the joined id of 17 + 60)


def tables(s, rebuild=False):
    """NAME-r (K3-r): the raised floors only: casts, kills, hits, jumps and time on the ground floor left out"""
    name, skip, keep = s, GROUND[s[:-2]] if s.endswith("-r") else None, KEEP[s[:-2]] if s.endswith("-p") else None
    s = s[:-2] if s[-2:] in ("-r", "-p") else s
    d = L.load(s, rebuild=rebuild)
    a, cp, T, R = d.a, d.a.cp, d.a.T, d.R
    good = np.isin(a.floor, keep) if keep else a.floor != skip if skip is not None else np.ones(a.n, bool)
    for x, y in L.OUTSIDE.get(s, ()):
        good[a.ix(x):a.ix(y)] = False
    on = lambda t: bool(good[a.ix(t)])  # noqa: E731
    CL = [c for c in d.casts if on(c["t"])]
    KL = [k for k in d.kills if (s not in L.OUTSIDE or on(k["t"])) and on(k["t"] - 0.55)]
    d.play = d.play & good
    P = float(a.dt[d.play].sum() / 60)
    C = [c for c in CL if c["kind"] != "thrown"]
    KD = d.info["KD"]
    rid = lambda k: d.root.get(k, k)  # noqa: E731
    r = dict(name=name, minutes=round(d.info["minutes"], 1), play=round(P, 1), R=R, casts=len(CL), kills=len(KL))
    r["casts a play min"], r["kills a play min"] = round(len(CL) / P, 1), round(len(KL) / P, 1)
    short = sum(min(y, a.t1) - x for x, y, _ in a.rests if y - x < 10) / 60
    r["rests under 10 s, min"], r["with them kept: casts / kills a min"] = round(short, 1), [round(len(CL) / (P + short), 1), round(len(KL) / (P + short), 1)]
    r["exp a play min"] = round(sum(k["exp"] for k in KL) / P)
    # 1
    r["casts / kills"] = round(len(CL) / len(KL), 2)
    r["casts that hit / kills"] = round(sum(not c["dry"] for c in CL) / len(KL), 2)
    r["kinds of mob"] = {}
    for m in sorted({k.get("kind") for k in KL if k["mob"] is not None}):
        ch = [k for k in KL if k["mob"] is not None and k["kind"] == m and k["chain"]]
        N = collections.Counter(min(4, len(k["chain"])) for k in ch)
        S = collections.Counter(min(4, k["sure"]) for k in ch)
        r["kinds of mob"][KD[m]["name"]] = dict(hp=KD[m]["hp"], n=len(ch), mean=round(np.mean([len(k["chain"]) for k in ch]), 2),
                                                sure=round(np.mean([k["sure"] for k in ch]), 2),
                                                dist={i: share(N[i], len(ch)) for i in (1, 2, 3, 4)},
                                                dist_sure={i: share(S[i], len(ch)) for i in (1, 2, 3, 4)})
    # 2
    n = collections.Counter(c["kind"] for c in C)
    r["kinds %"] = {k: share(n[k], len(C)) for k in KINDS}
    r["kinds 90%"] = boot(C, lambda c: c["kind"], a.t1)
    r["thrown"] = len(CL) - len(C)
    fl = [c for c in C if c["kind"] != "move"]
    r["ground+held % of floor casts"] = share(sum(c["kind"] in ("ground", "held") for c in fl), len(fl))
    r["moving jump % of floor casts"] = share(sum(c["kind"] == "jump" for c in fl), len(fl))
    G = [c for c in C if c["kind"] in ("ground", "held")]
    r["ground+held: meant / at a landing / the jump key lost, % of all"] = [share(sum(c.get("slip") == z for c in G), len(C)) for z in (None, "landing", "jump key")]
    r["kind told by the keys (tag hidden) %"] = share(sum(c["by"] == "keys" for c in C), len(C))
    z = [c for c in C if c["by"] == "place" and c["kind"] != "move"]
    r["the keys' rule agrees where seen %"] = share(sum(c["kkey"] == c["kind"] for c in z), len(z))
    r["dry %"] = share(sum(c["dry"] for c in C), len(C))
    r["dry: beyond the need %"] = share(sum(c["dry"] and c["over"] for c in C), len(C))
    # 3 contexts
    r["context %"] = dict(moving=share(sum(c["moving"] for c in C), len(C)), first=share(sum(c["first"] for c in C), len(C)),
                          band={b: share(sum(c["band"] == b for c in C), sum(c["band"] is not None for c in C)) for b in range(6)})
    r["target dist R"] = q([abs(c["tdx"]) / R for c in C if c["tdx"] is not None and not c["dry"]])
    # 4
    dt = a.dt
    play = d.play
    px = np.abs(np.diff(a.x, append=np.nan))
    px[~np.isfinite(px) | (px > 40)] = 0
    r["px a 10 s of play"] = round(float(px[play].sum() / dt[play].sum() * 10))
    w = 6
    i0, i1 = np.maximum(np.arange(a.n) - w, 0), np.minimum(np.arange(a.n) + w, a.n - 1)
    v = np.abs(a.x[i1] - a.x[i0]) / np.maximum(T[i1] - T[i0], 1e-3)
    st = a.pl == cp.STAND
    tot = dt[play].sum()
    walk = st & (np.nan_to_num(v) > 40)
    r["time %"] = dict(stand=share(dt[play & st & ~walk].sum(), tot), walk=share(dt[play & walk].sum(), tot),
                       air=share(dt[play & (a.pl == cp.AIR)].sum(), tot), rope=share(dt[play & (a.pl == cp.ROPE)].sum(), tot))
    r["cast with a walk key down %"] = share(sum(c["walk"] for c in C), len(C))
    r["first cast -> death"] = {}
    for lab, f in (("1", lambda z: z == 1), ("2", lambda z: z == 2), ("3+", lambda z: z >= 3), ("all", lambda z: True)):
        dis, path, left, sec = [], [], [], []
        for k in KL:
            if k["mob"] is None or not k["chain"] or not f(len(k["chain"])):
                continue
            z = d.casts[k["chain"][0]]
            p0, p1 = z["i"], a.ix(k["td"])
            if np.isfinite(a.x[p0]) and np.isfinite(a.x[p1]) and k["td"] - z["t"] < 15:
                dis.append(abs(a.x[p1] - a.x[p0]))
                path.append(px[p0:p1].sum())
                left.append((a.pl[p0:p1] == cp.AIR).sum() >= 6)
                sec.append(k["td"] - z["t"])
        r["first cast -> death"][lab] = dict(px=q(dis, 0), path=q(path, 0), left_ground=share(sum(left), len(left)), s=q(sec))
    runs, cur = [], None
    for c in CL:
        ok = c["ok"] and np.isfinite(c["gy"])
        if cur and ok and abs(c["x"] - cur["x"]) <= 30 and abs(c["gy"] - cur["gy"]) <= 30:
            cur["n"] += 1
            cur["t1"] = c["t"]
        else:
            cur = dict(x=c["x"], gy=c["gy"], n=1, t0=c["t"], t1=c["t"]) if ok else None
            if cur:
                runs.append(cur)
    N = sum(z["n"] for z in runs)
    r["runs within 30 px"] = dict(len=q([z["n"] for z in runs]), longest=sorted((z["n"] for z in runs), reverse=True)[:5],
                                  casts_in_2=share(sum(z["n"] for z in runs if z["n"] >= 2), N),
                                  casts_in_3=share(sum(z["n"] for z in runs if z["n"] >= 3), N),
                                  casts_in_5=share(sum(z["n"] for z in runs if z["n"] >= 5), N))
    ct = [c["t"] for c in d.casts]
    kt = [k["t"] for k in KL]
    for lab in ("stay", "area"):
        S, cur = [], None
        for i in range(0, a.n, 6):
            if not play[i] or not np.isfinite(a.x[i]):
                if not play[i]:
                    cur = None
                continue
            x, y, f = a.x[i], a.y[i], int(a.floor[i])
            if cur is not None and max(cur["hi"], x) - min(cur["lo"], x) <= R and (
                    f == cur["f"] if lab == "stay" else max(cur["y1"], y) - min(cur["y0"], y) <= 200):
                cur.update(hi=max(cur["hi"], x), lo=min(cur["lo"], x), y0=min(cur["y0"], y), y1=max(cur["y1"], y), t1=T[i])
            else:
                cur = dict(f=f, lo=x, hi=x, y0=y, y1=y, t0=T[i], t1=T[i])
                S.append(cur)
        for z in S:
            z["s"] = z["t1"] - z["t0"] + 0.1
            z["c"] = bisect.bisect_left(ct, z["t1"] + .1) - bisect.bisect_left(ct, z["t0"])
            z["k"] = bisect.bisect_left(kt, z["t1"] + .7) - bisect.bisect_left(kt, z["t0"] + .6)
        W = [z for z in S if z["c"] > 0]
        tt = sum(z["s"] for z in S)
        r[lab] = dict(n=len(S), with_cast=len(W), s=q([z["s"] for z in W]), casts=q([z["c"] for z in W]), kills=q([z["k"] for z in W]),
                      time_in_10s=share(sum(z["s"] for z in S if z["s"] >= 10), tt), time_in_20s=share(sum(z["s"] for z in S if z["s"] >= 20), tt),
                      longest=[round(z) for z in sorted((z["s"] for z in S), reverse=True)[:5]])
    r["floor changes a play min"] = None if skip is not None or keep else round(len(a.X) / P, 1)
    # 5
    J = [j for j, e in zip(d.jumps, [None] + d.jumps) if e is None or j["to"] > e["to"] + 0.05]        # one a take-off (two taps)
    J = [j for j in J if on(j["to"] - 0.05)]
    wt = [bisect.bisect_left(ct, j["land"] - 0.03) - bisect.bisect_left(ct, j["t"] - 0.05) > 0 for j in J]
    r["jumps a play min"], r["jumps with a throw %"] = round(len(J) / P, 1), share(sum(wt), len(J))
    r["jump-shots a kill"] = round(sum(c["air"] for c in CL) / len(KL), 2)
    # 6
    ok = [c for c in C if c["ok"]]
    r["near at a cast"] = {k: dict(mean=round(np.mean([c[k] for c in ok]), 2), dist={i: share(sum(min(c[k], 4) == i for c in ok), len(ok))
                                                                                     for i in range(5)}) for k in ("n100", "n200", "nR")}
    H = [h for h in d.hits if play[a.ix(h["t"])]]
    r["hits a play min"], r["hits a 100 kills"] = round(len(H) / P, 2), round(100 * len(H) / len(KL), 1)
    do = collections.Counter()
    for h in H:
        i = a.ix(h["t"] - 0.05)
        k = bisect.bisect_right(ct, h["t"]) - 1
        sw = k >= 0 and h["t"] - ct[k] < d.casts[k]["sw"]
        do[("rope" if a.pl[i] == cp.ROPE else ("air" if a.pl[i] == cp.AIR else "walk" if walk[i] else "stand") + (" in a cast" if sw else ""))] += 1
    r["when hit"] = dict(do.most_common())
    dead = {k["mob"]: d.casts[k["cast"]]["t"] for k in d.kills if k["mob"] is not None}

    def around(i, t, lim, h):
        out = []
        for m in cp.mobs[i]:
            if m[5] in L.LIVE and t <= dead.get(rid(m[0]), 1e9) + 1e-6 and abs(m[2] - a.x[i]) <= lim and abs(m[3] - (a.y[i])) <= h:
                out.append(m)
        return sorted(out, key=lambda m: abs(m[2] - a.x[i]))
    nx = collections.Counter()
    nxt, rule = [], collections.defaultdict(list)
    for k, c in enumerate(d.casts[:-1]):
        e = d.casts[k + 1]
        if not c["ok"] or not on(c["t"]):
            continue
        t1 = min(c["t"] + c["sw"], e["t"])
        i1 = a.ix(t1)
        gone = {k2 for k2, t in dead.items() if t <= c["t"] + 1e-6}
        N = [m for m in around(i1, t1, 150, 80) if rid(m[0]) not in gone] if np.isfinite(a.x[i1]) else []
        if N:
            m = N[0]
            i2 = a.ix(min(e["t"], c["t"] + 2.5))
            x1, x2 = a.x[i1], a.x[i2]
            if e["t"] - c["t"] > 2.5:
                o = "leave" if a.floor[i2] != a.floor[i1] else "none"
            elif a.floor[i2] != a.floor[i1]:
                o = "leave"
            elif not np.isfinite(x2):
                o = None
            else:
                m2 = next((z for z in cp.mobs[i2] if rid(z[0]) == rid(m[0])), m)
                s1, s2 = np.sign(m[2] - x1), np.sign(m2[2] - x2)
                mv = x2 - x1
                if s1 != s2 and mv * s1 >= 30:
                    o = "over" if (a.pl[i1:i2 + 1] == cp.AIR).any() else "through"
                elif abs(mv) < 30:
                    o = "spot"
                else:
                    o = "toward" if mv * s1 > 0 else "away"
            if o:
                nx[o] += 1
                nxt.append(e["tg"] == rid(m[0]) and e["t"] - c["t"] <= 2.5)
        # 9
        if e["ok"] and c["kind"] != "thrown":
            if c.get("kill") is None:
                z = "lives" if c["how"] == "react" else "dry"
            else:
                i = a.ix(c["t"] + c["sw"])
                left = [m for m in cp.mobs[i] if m[5] in L.LIVE and rid(m[0]) not in gone and np.isfinite(a.x[i])
                        and abs(m[2] - a.x[i]) <= R and -130 <= m[3] - c["gy"] <= 80]
                z = "killed, more" if left else "killed, none"
            rule[z].append((abs(e["x"] - c["x"]), e["t"] - c["t"], e["floor"] != c["floor"] or abs(e["gy"] - c["gy"]) > 30,
                            e["kind"] in ("ground", "held", "place"), e["kind"] in ("ground", "held")))
    nn = sum(nx.values())
    r["a living mob within 150 px after a cast"] = dict(n=nn, share_of_casts=share(nn, len(CL)), next={k: share(v, nn) for k, v in nx.most_common()},
                                                        next_cast_at_it=share(sum(nxt), len(nxt)))
    r["next cast"] = {}
    for z, V in rule.items():
        V = np.array(V, float)
        near = V[:, 1] <= 3
        r["next cast"][z] = dict(n=len(V), px=q(V[:, 0], 0), spot=share(((V[:, 0] <= 30) & (V[:, 2] == 0)).sum(), len(V)),
                                 floor=share(V[:, 2].sum(), len(V)), s=q(V[:, 1]), standing_kind=share(V[:, 3].sum(), len(V)),
                                 ground_kind=share(V[:, 4].sum(), len(V)), within_3s=share(near.sum(), len(V)))
    # 7
    wd = sorted(t0 for key in ("left", "right") for t0, _ in a.c.pr.get(key, []))
    down = [a.c.held(k["t"], "left") or a.c.held(k["t"], "right") for k in KL]
    tc, tw = [], []
    for k, w0 in zip(KL, down):
        j = bisect.bisect_right(ct, k["t"])
        if j < len(ct):
            tc.append(ct[j] - k["t"])
        j = bisect.bisect_right(wd, k["t"])
        if not w0 and j < len(wd):
            tw.append(wd[j] - k["t"])
    already = 0
    for k in KL:
        if k["cast"] is not None:
            already += bisect.bisect_right(ct, k["t"]) - 1 > k["cast"]
    r["at a kill"] = dict(walk_down=share(sum(down), len(down)), to_next_cast=q(tc), to_next_walk_if_up=q(tw),
                          next_cast_already_made=share(already, len(KL)))
    # 8
    good = [c for c in C if c["tdg"] is not None and c["ok"]]
    hit = [c for c in good if not c["dry"]]
    r["height over the ground"] = dict(q([c["tdg"] for c in hit], 0), p2=round(np.percentile([c["tdg"] for c in hit], 2)),
                                       p98=round(np.percentile([c["tdg"] for c in hit], 98)))
    r["height over the feet"] = q([c["tdy"] for c in hit], 0)
    r["by height"] = {}
    for lo, hi in ((-999, -60), (-60, -20), (-20, 20), (20, 60), (60, 100), (100, 999)):
        z = [c for c in good if lo <= c["tdg"] < hi]
        if z:
            kk = collections.Counter(c["kind"] for c in z)
            r["by height"][f"{lo}..{hi}"] = dict(n=len(z), dry=share(sum(c["dry"] for c in z), len(z)), **{k: share(kk[k], len(z)) for k in KINDS})
    D = [c for c in C if c["dry"]]
    why = collections.Counter()
    for c in D:
        if c["over"]:
            why["at a mob already being killed"] += 1
        elif c["how"] == "none":
            hi = any(m[5] in L.LIVE and 0 < (m[2] - c["x"]) * c["f"] <= R and not -130 <= m[3] - c["gy"] <= 80 for m in cp.mobs[c["i"]]) if c["ok"] else False
            why["only a mob out of the band in front" if hi else "nothing in front within the reach"] += 1
        elif abs(c["tdx"] or 0) <= 65:
            why["a mob in the band, closer than 65 px"] += 1
        elif (c["tdg"] or 0) > 80:
            why["a mob in the band, 80-130 px over the ground"] += 1
        elif (c["tdg"] or 0) < -40:
            why["a mob in the band, 40-80 px under the ground"] += 1
        else:
            why["a mob squarely in the band"] += 1
    r["dry: what was there"] = {k: share(v, len(D)) for k, v in why.most_common()}
    r["dry n"] = len(D)
    r["dry by kind %"] = {k: share(sum(c["dry"] for c in C if c["kind"] == k), n[k]) for k in KINDS}
    # a mob only too high: nothing in the band within R, one within R / 2 sideways 130-320 px over the ground
    ep, last = [], -9
    for i in range(0, a.n - 200, 6):
        if a.pl[i] != cp.STAND or not play[i] or not np.isfinite(a.x[i]):
            continue
        t, x, y = T[i], a.x[i], a.y[i]
        live = [m for m in cp.mobs[i] if m[5] in L.LIVE and t <= dead.get(rid(m[0]), 1e9)]
        if any(abs(m[2] - x) <= R and -130 <= m[3] - y <= 80 for m in live):
            continue
        z = [m for m in live if abs(m[2] - x) <= R / 2 and 130 < y - m[3] <= 320]
        if not z:
            continue
        if t - last > 1.0:
            j = bisect.bisect_left(ct, t)
            tn = ct[j] - t if j < len(ct) else 99
            i3 = a.ix(t + 3)
            ch = next((q0 for q0 in range(i, i3) if st[q0] and a.floor[q0] != a.floor[i]), None)
            tf = T[ch] - t if ch else 99
            e = d.casts[j] if j < len(ct) else None
            if tn < min(3, tf):
                o = "casts " + ("in a jump" if e["air"] else "from the ground") + (", dry" if e["dry"] else ", hits")
            elif tf < 3:
                o = "goes up to another floor" if a.y[ch] < y - 20 else "goes to another floor, level or lower"
            else:
                o = "stays on the floor 3 s, moving" if abs(np.nanmax(a.x[i:i3]) - np.nanmin(a.x[i:i3])) > 60 else "stays 3 s, still"
            ep.append(o)
        last = t
    cc = collections.Counter(ep)
    r["only a mob too high"] = dict(n=len(ep), a_play_min=round(len(ep) / P, 2), then={k: share(v, len(ep)) for k, v in cc.most_common()})
    (L.OUT / f"tables_{name}.json").write_text(json.dumps(r, indent=1, default=float), encoding="utf-8")
    return r


def fmt(v):
    if isinstance(v, dict) and set(v) >= {"p10", "p50"}:
        return f"{v['min']:g}|{v['p10']:g}/{v['p50']:g}/{v['p90']:g}|{v['max']:g}"
    if isinstance(v, (list, tuple)):
        return ",".join(str(x) for x in v)
    return "" if v is None else str(v)


def flat(r, pre=""):
    out = collections.OrderedDict()
    for k, v in r.items():
        if isinstance(v, dict) and not set(v) >= {"p10", "p50"} and v != {"n": 0}:
            out.update(flat(v, f"{pre}{k} > "))
        else:
            out[pre + str(k)] = v
            if isinstance(v, dict) and "mean" in v:
                out[f"{pre}{k} (mean, n)"] = f"{v['mean']} n{v['n']}"
    return out


def main():
    s_ = L.names(sys.argv[1:])
    F = {s: flat(tables(s, "--rebuild" in sys.argv)) for s in s_}
    keys = list(collections.OrderedDict.fromkeys(k for s in s_ for k in F[s]))
    lines = [f"{'':58s}" + "".join(f"{s:>26s}" for s in s_)]
    for k in keys:
        lines.append(f"{k[-58:]:58s}" + "".join(f"{fmt(F[s].get(k)):>26s}" for s in s_))
    (L.OUT / ("tables.txt" if len(s_) > 4 else "tables_" + "_".join(s_) + ".txt")).write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
