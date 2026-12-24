"""Movement plan, S2: WHAT THE HANDS DO WITH NOTHING TO SHOOT, and a recording by 5-minute block.

    python tools/brain/mv_s2_idle.py [NAME ...] [--blocks]      -> S2/idle.json (with --blocks: S2/blocks_<NAME>.json)

A frame has "something" when a live mob stands within the reach sideways and in the band (mv_a_lib's M["shoot"]). Time used: the
play time and the rests under 10 s, standing on or jumping from a floor (no rope, no trip between floors), without the
typing (K4 350-400, 1220-1230 s). A nothing-stretch = 1 s or more without anything.
  bare jump   a take-off by the jump key with no cast from its key to its landing: moving = 32 px or more between the two
  empty tap   a press of the attack key with no MP fall 0.03-0.40 s after it and outside the swing of the cast before
  still       our feet moved under 12 px in 0.5 s
"""
import bisect
import collections
import json
import sys

import numpy as np

import mv_s2_kinds as SK
import mv_s2_lib as L
import mv_s2_tables as TB

TYPED = {"K4": ((350, 400), (1220, 1230)), **L.OUTSIDE}


def base(s):
    d = L.load(s)
    a = d.a
    T, dt = a.T, a.dt
    use = d.play.copy()
    for x, y, _ in a.rests:
        if y - x < 10:
            use[a.ix(x):a.ix(y)] = True
    for x, y in TYPED.get(s, ()):
        use[a.ix(x):a.ix(y)] = False
    return d, a, use


def idle(s):
    d, a, use = base(s)
    T, dt, cp = a.T, a.dt, a.cp
    trip = np.zeros(a.n, bool)
    for x in a.X:
        trip[x["i0"] + 1:x["i1"]] = True
    u = use & ~trip & (a.pl != cp.ROPE) & (a.pl >= 0) & np.isfinite(a.x)
    if s in TB.GROUND:
        u &= a.floor != TB.GROUND[s]
    some = a.M["shoot"] > 0
    no = u & ~some
    e = np.flatnonzero(np.diff(np.concatenate([[0], no.astype(int), [0]])))
    long = np.zeros(a.n, bool)
    L_ = []
    for i, j in zip(e[::2], e[1::2]):
        z = dt[i:j].sum()
        if z >= 1:
            long[i:j] = True
            L_.append(z)
    ct, cf = [c["t"] for c in d.casts], [c["fall"] for c in d.casts]
    P = sorted(a.c.pr.get("space", []))
    tap = []
    for t, _ in P:
        k = bisect.bisect_left(cf, t + 0.03)
        if k < len(cf) and cf[k] <= t + 0.40:
            continue
        j = bisect.bisect_right(ct, t) - 1
        if j >= 0 and t < ct[j] + d.casts[j]["sw"]:
            continue
        tap.append(t)
    J = [j for j, p in zip(d.jumps, [None] + d.jumps) if p is None or j["to"] > p["to"] + 0.05]
    bare = []
    for j in J:
        if bisect.bisect_left(ct, j["land"] - 0.03) > bisect.bisect_left(ct, j["t"] - 0.05):
            continue
        p, q = a.ix(j["to"] - 0.02), a.ix(j["land"] + 0.02)
        same = a.floor[p] == a.floor[min(q + 3, a.n - 1)]
        dx = a.x[q] - a.x[p]
        bare.append((j["to"], "off the floor" if not same else "moving" if not abs(dx) < 32 else "in place"))
    wd = sorted((t, k) for k in ("left", "right") for t, _ in a.c.pr.get(k, []))
    turns = [t1 for (t0, k0), (t1, k1) in zip(wd, wd[1:]) if k0 != k1]
    px = np.abs(np.diff(a.x, append=np.nan))
    px[~np.isfinite(px) | (px > 40)] = 0
    walkkey = a.c.heldarr["left"] | a.c.heldarr["right"]
    still = np.zeros(a.n, bool)
    b0, b1 = np.maximum(np.arange(a.n) - 15, 0), np.minimum(np.arange(a.n) + 15, a.n - 1)
    still = np.abs(a.x[b1] - a.x[b0]) < 12
    r = dict(name=s)
    for lab, m in (("nothing (1 s+)", long), ("something", u & some)):
        mi = dt[m].sum() / 60
        if mi < 0.1:
            continue
        at = lambda t: bool(m[a.ix(t)])  # noqa: E731
        nb = collections.Counter(k for t, k in bare if at(t))
        r[lab] = dict(minutes=round(mi, 2), share_of_time=SK.pc(dt[m].sum(), dt[u].sum()), px_s=round(px[m].sum() / dt[m].sum()),
                      still=SK.pc(dt[m & still].sum(), dt[m].sum()), still_on_ground=SK.pc(dt[m & still & (a.pl == cp.STAND)].sum(), dt[m].sum()),
                      air=SK.pc(dt[m & (a.pl == cp.AIR)].sum(), dt[m].sum()), walk_key=SK.pc(dt[m & walkkey[:a.n]].sum(), dt[m].sum()),
                      bare_in_place_a_min=round(nb["in place"] / mi, 1), bare_moving_a_min=round(nb["moving"] / mi, 1), bare_off_a_min=round(nb["off the floor"] / mi, 1),
                      bare_n=sum(nb.values()), empty_taps_a_min=round(sum(map(at, tap)) / mi, 1), empty_taps=sum(map(at, tap)),
                      casts_a_min=round(sum(map(at, ct)) / mi, 1), turns_a_min=round(sum(map(at, turns)) / mi, 1))
    r["stretches"] = L.q(L_, 1)
    r["nothing under 1 s, s"] = round(float(dt[no & ~long].sum()))
    # what ends or fills a long stretch: the hands' first act in it
    acts = sorted([(t, "a bare jump " + k) for t, k in bare] + [(t, "an empty tap") for t in tap] + [(t, "a cast") for t in ct] + [(t, "a walk key") for t, _ in wd])
    at_ = [z[0] for z in acts]
    F, per = collections.Counter(), []
    for i, j in zip(e[::2], e[1::2]):
        if dt[i:j].sum() < 2:
            continue
        k0, k1 = bisect.bisect_left(at_, T[i] + 0.3), bisect.bisect_left(at_, T[j - 1])
        F[acts[k0][1] if k1 > k0 else "none"] += 1
        per.append(sum("bare jump" in acts[k][1] for k in range(k0, k1)))
    r["first act in a stretch of 2 s+"] = {k: SK.pc(v, sum(F.values())) for k, v in F.most_common()}
    r["stretches of 2 s+"] = dict(n=sum(F.values()), with_a_bare_jump=SK.pc(sum(p > 0 for p in per), len(per)), with_3=SK.pc(sum(p >= 3 for p in per), len(per)), most=max(per or [0]))
    r["empty taps in all"] = len(tap)
    r["presses"], r["casts"] = len(P), len(ct)
    return r


def blocks(s, say):
    d, a, use = base(s)
    dd, _, _, doomed = SK.prepare(s, False)
    K = {}
    out = {}
    say(f"== {s} by 5-minute block")
    for b in range(int(a.t1 // 300) + 1):
        lo, hi = 300 * b, 300 * (b + 1)
        C = [c for c in dd.casts if c["on"] and lo <= c["t"] < hi]
        if len(C) < 15:
            continue
        m = np.zeros(a.n, bool)
        m[a.ix(lo):a.ix(min(hi, a.t1))] = True
        P = a.dt[m & d.play].sum() / 60
        F = [c for c in C if c["kind"] != "move"]
        A = [c for c in C if c.get("kill") is not None and c["left"]]
        Lv = [c for c in C if c["how"] == "react"]
        H = [h for h in d.hits if lo <= h["t"] < hi]
        r = out[b] = dict(play=round(P, 1), casts_min=round(len(C) / P, 1), kills_min=round(sum(lo <= k["t"] < hi for k in d.kills) / P, 1),
                          kinds=SK.mix(F), walk=SK.pc(sum(c["walk"] for c in C), len(C)), n100=round(np.mean([c["n100"] for c in C]), 2), n200=round(np.mean([c["n200"] for c in C]), 2),
                          nR=round(np.mean([c["nR"] for c in C]), 2), near150=SK.pc(sum(bool(c["near"]) and c["near"][0] <= 150 for c in C), len(C)), hits_min=round(len(H) / P, 1),
                          run2=SK.pc(sum(len(c["runl"]) >= 2 for c in C), len(C)), spot_after_kill=SK.pc(sum(c["spot"] for c in A), len(A)), n_kill=len(A),
                          spot_lives=SK.pc(sum(c["spot"] for c in Lv), len(Lv)), n_lives=len(Lv), dry=SK.pc(sum(c["dry"] for c in C), len(C)),
                          nothing=SK.pc(a.dt[m & use & (a.M["shoot"] == 0)].sum(), a.dt[m & use].sum()))
        say(f"  {5 * b:2d}-{5 * b + 5} min: " + " ".join(f"{k} {v}" for k, v in r.items()))
    (L.OUT / f"blocks_{s}.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    N = L.names(sys.argv[1:], ("REF", "K1", "K2", "K3", "K4", "M1", "M2"))
    if "--blocks" in sys.argv:
        for s in N:
            blocks(s, print)
    else:
        out = {}
        for s in N:
            out[s] = r = idle(s)
            print(f"== {s}")
            for k, v in r.items():
                print("   ", k, v)
        (L.OUT / "idle.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
