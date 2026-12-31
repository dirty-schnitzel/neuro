"""Movement plan, wave 2, measurement E2: does the same hand show on another character? One capture against others, every number in the
character's own units (running hops = walk speed x air time; shares of its own walk).

    python tools/nav/mv_e2_hand.py N5 REF K1 K3 K4        # the first against each other one      -> E2/hand_N5.json
MEDIAN +- = half the 95 % interval of the median (2,000 resamples). BAND = the lowest and highest median among the others: the same hand on
other maps and days. d = this median less each other one's; p = a permutation test of the medians. SPREAD on one link = SD of the
value less its own link-and-side median (links used 3 times or more, n - links degrees of freedom).
"""
import collections
import json
import sys

import numpy as np

import mv_e2_lib as Z

RNG = np.random.default_rng(5)


def moves(d):
    return [r for r in d["moves"] if r["rest"] < 2 and not r["seam"]
            and not (r["group"].startswith("jump") and r["secs"] < (r["ideal"] or .3) - .03)]


def half(v):
    b = np.median(RNG.choice(v, (2000, len(v))), axis=1)
    return (np.percentile(b, 97.5) - np.percentile(b, 2.5)) / 2


def perm(a, b, n=2000):
    d, z, k = abs(np.median(a) - np.median(b)), np.r_[a, b], 0
    for _ in range(n):
        RNG.shuffle(z)
        k += abs(np.median(z[:len(a)]) - np.median(z[len(a):])) >= d - 1e-9
    return k / n


def fisher(a, n, b, m):
    from math import comb
    N, K = n + m, a + b
    g = lambda x: comb(K, x) * comb(N - K, n - x) / comb(N, n)  # noqa: E731
    return sum(g(x) for x in range(max(0, K - m), min(K, n) + 1) if g(x) <= g(a) * (1 + 1e-9))


if __name__ == "__main__":
    N = sys.argv[1:]
    D = {s: json.loads((Z.OUT / f"rows_{s}.json").read_text(encoding="utf-8")) for s in N}
    V = {s: moves(D[s]) for s in N}
    out = {}
    hop = lambda r: r["hop_px"] * 1.0275  # noqa: E731
    over = lambda k: (lambda s: [r["secs"] - r["ideal"] for r in V[s] if r["group2"] == k and r["ideal"] is not None and not r["hit"]])  # noqa: E731
    rj = lambda s: [r for r in V[s] if r["group"].startswith("rope_up") and r["kind"].startswith("rope:jump") and 0 < r["to_rope"] <= 140 and not (s == "K3" and r["src"] == 60)]  # noqa: E731
    offs = lambda s: [r for r in V[s] if r["group"] in ("jump_off", "jump_across") and r["to_end"] < 150]  # noqa: E731

    def spread(rows, key, val):
        by = collections.defaultdict(list)
        for r in rows:
            by[key(r)].append(val(r))
        w = [np.array(v) for v in by.values() if len(v) >= 3]
        n = sum(len(v) for v in w)
        return (np.sqrt(sum(((v - v.mean()) ** 2).sum() for v in w) / (n - len(w))), n, len(w)) if n > len(w) else (None, 0, 0)
    num = [("over the flight, drop, s", over("drop"), 3), ("over the flight, jump up, s", over("jump_up"), 3), ("over the flight, jump off, s", over("jump_off"), 3),
           ("over the flight, walk off, s", over("fall"), 3),
           ("rope take-off, running hops", lambda s: [r["to_rope"] / hop(r) for r in rj(s)], 2), ("rope take-off, px", lambda s: [r["to_rope"] for r in rj(s)], 0),
           ("up key after the jump key, s", lambda s: [r["up_key"] for r in rj(s) if r["up_key"] is not None], 3),
           ("jump key to the catch, s", lambda s: [r["to_grab"] for r in rj(s)], 3), ("caught, share of the jump's top", lambda s: [r["grab_rise"] / (D[s]["facts"]["jump"] ** 2 / 4000) for r in rj(s) if 0 < r["grab_rise"] < 120], 2),
           ("jump off / across: hops before the end", lambda s: [r["to_end"] / hop(r) for r in offs(s)], 2),
           ("speed at the commitment, of its own walk", lambda s: [r["vx"] for r in V[s]], 2),
           ("landing to the next action, no rope tops, s", lambda s: [r["after"] for r in V[s] if r["group2"] != "rope_up"], 3),
           ("rope top, feet up to the next action, s", lambda s: [r["after_feet"] for r in V[s] if "after_feet" in r and r["group2"] == "rope_up"], 3),
           ("same-floor hops: travelled, own hops", lambda s: [h["dx"] / (D[s]["facts"]["walk"] * D[s]["facts"]["jump"] / 1000 * 1.0275) for h in D[s]["hops"]], 2)]
    for nm, f, nd in num:
        v = {s: np.array(f(s), float) for s in N}
        a = v[N[0]]
        print(f"\n{nm}")
        for s in N:
            if len(v[s]) < 3:
                print(f"   {s}: n {len(v[s])}: {np.round(v[s], nd).tolist()}")
                continue
            p = np.percentile(v[s], [10, 50, 90])
            t = f"   {s}: {p[0]:.{nd}f} / {p[1]:.{nd}f} / {p[2]:.{nd}f} (n {len(v[s])}), median +- {half(v[s]):.{nd + 1}f}, SD {v[s].std():.{nd + 1}f}"
            out[f"{nm} {s}"] = dict(n=len(v[s]), p10=p[0], p50=p[1], p90=p[2], half=half(v[s]), sd=v[s].std())
            if s != N[0] and len(a) >= 3:
                pv = perm(a, v[s])
                out[f"{nm} {s}"]["p"] = pv
                t += f" | {N[0]} less it {np.median(a) - p[1]:+.{nd + 1}f}, p {pv:.3f}"
            print(t)
    print("\nSPREAD on one link and side: SD (n, links of 3 or more)")
    for nm, rows, key, val, nd in (("rope take-off, hops", rj, lambda r: (r["src"], r["ropes"][0], r["dir"]), lambda r: r["to_rope"] / hop(r), 2), ("rope take-off, px", rj, lambda r: (r["src"], r["ropes"][0], r["dir"]), lambda r: r["to_rope"], 1),
                                   ("up key, s", lambda s: [r for r in rj(s) if r["up_key"] is not None], lambda r: (r["src"], r["ropes"][0], r["dir"]), lambda r: r["up_key"], 3),
                                   ("jump up, x px", lambda s: [r for r in V[s] if r["group2"] == "jump_up"], lambda r: (r["src"], r["dst"], r["dir"]), lambda r: r["x0"], 1),
                                   ("jump up, seconds", lambda s: [r for r in V[s] if r["group2"] == "jump_up" and not r["hit"]], lambda r: (r["src"], r["dst"]), lambda r: r["secs"], 4),
                                   ("drop, seconds", lambda s: [r for r in V[s] if r["group2"] == "drop" and not r["hit"]], lambda r: (r["src"], r["dst"]), lambda r: r["secs"], 4)):
        t = []
        for s in N:
            sd, n, k = spread(rows(s), key, val)
            t.append(f"{s} {sd:.{nd}f} ({n}, {k})" if sd else f"{s} - ")
        print(f"   {nm}: {' | '.join(t)}")
    print("\nSHARES")
    sh = [("at 80 % of its own walk or more", lambda s: [r["vx"] >= .8 for r in V[s]]), ("   jump up", lambda s: [r["vx"] >= .8 for r in V[s] if r["group2"] == "jump_up"]),
          ("still 0.1 s or more before", lambda s: [r["still"] >= .1 for r in V[s]]), ("   jump up", lambda s: [r["still"] >= .1 for r in V[s] if r["group2"] == "jump_up"]),
          ("   drop", lambda s: [r["still"] >= .1 for r in V[s] if r["group2"] == "drop"]),
          ("next action within .05 s, no rope tops", lambda s: [r["after"] <= .05 for r in V[s] if r["group2"] != "rope_up"]),
          ("   jump up", lambda s: [r["after"] <= .05 for r in V[s] if r["group2"] == "jump_up"]), ("   drop, walk off, jump off", lambda s: [r["after"] <= .05 for r in V[s] if r["group2"] in ("drop", "fall", "jump_off")]),
          ("cast in a jump up", lambda s: [r["cast"] > 0 for r in V[s] if r["group2"] == "jump_up" and not r["mp_out"]]),
          ("cast in a drop, walk off or jump off", lambda s: [r["cast"] > 0 for r in V[s] if r["group2"] in ("drop", "fall", "jump_off") and not r["mp_out"]]),
          ("rope tries missed", lambda s: [not a["ok"] for a in D[s]["attempts"]]),
          ("same-floor hops with a cast", lambda s: [h["cast"] for h in D[s]["hops"] if not h["mp_out"]]), ("same-floor hops over half a hop", lambda s: [h["dx"] > .5 * D[s]["facts"]["walk"] * D[s]["facts"]["jump"] / 1000 for h in D[s]["hops"]])]
    for nm, f in sh:
        v = {s: [bool(x) for x in f(s)] for s in N}
        a = v[N[0]]
        t = []
        for s in N:
            if not v[s]:
                t.append(f"{s} -")
                continue
            pv = f", p {fisher(sum(a), len(a), sum(v[s]), len(v[s])):.3f}" if s != N[0] and a else ""
            t.append(f"{s} {100 * np.mean(v[s]):.0f} % ({sum(v[s])} of {len(v[s])}{pv})")
        out[nm.strip() + " share"] = t
        print(f"   {nm}: {' | '.join(t)}")
    (Z.OUT / f"hand_{N[0]}.json").write_text(json.dumps(out, indent=1, default=lambda x: x.item()), encoding="utf-8")
