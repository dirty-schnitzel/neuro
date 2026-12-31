"""THE ROPE, part A2: which simple rule describes when the user stops under an exit and when they go on, and what it would have done to the climbs.

    python tools/brain/cf_rope_rule.py        -> careful/rope_rule.json, rope_rule.txt (prints); needs rope_climbs.json

THE MOMENT    the climb's feet pass H0 = 105 px under the top, or its first stop (40-150 px under) begins, whichever is first. A climb that never came
              so near (a leap off lower) has none; rests over 10 s are out.
RULES         on the nearest gap (cf_rope_climbs' GAP) on the exit's floor:  now(d) = gap now <= d;  at(s, d) = the gap in s seconds, the mob walking on at its
              speed and turning at its floor's end, <= d;  win(a, b, d) = the least of that over a..b s from now, a step of 0.1 s.
GRADE 1       hold said / not said against the user's own stop, a climb each. Fitted on CF's first half, graded on its second, and the other way round.
GRADE 2       the go: during the user's stops, every 0.1 s: rule says hold (right) or go; and at the moment the up key went down for good.
HARM          a touch begins when our feet are 53 px under the top or less (cf_rope_climbs: every touch but one). So a climb that goes on at time t from u px
              under is in contact when a live body comes within C px of the rope's x from t + (u - 52) / V to the exit + 0.30 s. Checked first on the real climbs.
              Then every climb is played by the rule on the mobs' REAL tracks: at the moment, hold while the rule says so (looked at 30 times a second, at 80 px or
              where the user stopped), at most 12 s, then go. The mobs are taken as not caring what we do.
"""
import json

import cf_rope_lib as R
import numpy as np

import cf_rope_climbs as RC

OUT = []
V, H0 = 128.0, 105.0


def pr(*a):
    print(*a)
    OUT.append(" ".join(str(x) for x in a))


def moment(w, c):
    S = [s for s in RC.stops(w, c) if s[2] <= 150]
    u = w.y[c["i0"]:c["i1"]] - c["top"]
    k = np.flatnonzero(u <= H0)
    a = c["i0"] + int(k[0]) if len(k) else None
    if S and (a is None or S[0][0] < a):
        a = S[0][0]
    return a


def rule(w, i, c, r):
    """does the rule say hold at frame i"""
    if r[0] == "now":
        return w.gap(i, c["rx"], c["top"]) <= r[1]
    if r[0] == "at":
        return w.gap(i, c["rx"], c["top"], s=r[1], how="walk") <= r[2]
    if r[0] == "win":
        return min(w.gap(i, c["rx"], c["top"], s=s, how="walk") for s in np.arange(r[1], r[2] + 0.01, 0.1)) <= r[3]
    if r[0] == "both":
        return rule(w, i, c, r[1]) and rule(w, i, c, r[2])


def contact(w, c, t_exit, u0=52.0, after=0.30):
    a, b = w.cp.at(t_exit - u0 / V), w.cp.at(t_exit + after)
    return min(w.gap(i, c["rx"], c["top"]) for i in range(a, b + 1, 2))


def play(w, c, i, r, u, cap=12.0):
    """(seconds held, the exit's time) by the rule from frame i, u px under the top"""
    t0 = float(w.T[i])
    j = i
    while j < len(w.T) - 1 and w.T[j] - t0 < cap and rule(w, j, c, r):
        j += 2
    d = float(w.T[min(j, len(w.T) - 1)] - t0)
    # held: the climb goes on to 80 px meanwhile, no nearer
    u1 = u if d == 0 else max(min(u, 80.0), u - V * d)
    return d, t0 + d + u1 / V


def conf(p, y):
    p, y = np.array(p), np.array(y)
    return int((p & y).sum()), int((p & ~y).sum()), int((~p & y).sum()), int((~p & ~y).sum())


def main():
    res = {}
    WS = {s: R.W(s) for s in ("CF", "K3")}
    D = {}
    for s, w in WS.items():
        rows = []
        for c in w.climbs:
            z = RC.one(w, c)
            i = moment(w, c)
            if i is None or z["rest"]:
                continue
            z["i"], z["u"] = i, float(w.y[i] - c["top"])
            z["y"] = any(40 <= q[2] <= 150 for q in RC.stops(w, c)) and z["wait"] >= 0.25
            rows.append(z)
        D[s] = rows
        pr(s, "climbs with a moment", len(rows), "held", sum(z["y"] for z in rows), "touched at the exit", sum(tt(w, z) for z in rows))
        # the contact test on the real climbs
        tops = [z for z in rows if z["end"] == "top"]
        for C in (-10, -5, 0, 5, 10, 15, 20):
            p = [contact(w, z, z["t1"]) <= C for z in tops]
            pr(f"   contact test C {C:3}: right / false / missed / quiet", conf(p, [tt(w, z) for z in tops]))
    # ---- grade 1
    RULES = [("now", d) for d in range(-10, 101, 10)] + [("at", h, d) for h in (0.3, 0.5, 0.6, 0.8, 1.0) for d in range(-10, 71, 10)] + \
            [("win", a, b, d) for a, b in ((0.0, 0.8), (0.3, 0.8), (0.3, 1.1), (0.5, 1.1)) for d in range(-10, 61, 10)]
    cf = D["CF"]
    P = {r: [rule(WS["CF"], z["i"], z, r) for z in cf] for r in RULES}
    Y = [z["y"] for z in cf]
    half = [z["t0"] < WS["CF"].T[-1] / 2 for z in cf]

    def acc(r, m):
        return sum(p == y for p, y, k in zip(P[r], Y, m) if k)
    pr("\nCF, hold or not at the moment: (held + said, said alone, held alone, neither)")
    for fam in ("now", "at", "win"):
        for r in sorted([r for r in RULES if r[0] == fam], key=lambda r: -acc(r, [True] * len(cf)))[:4]:
            pr("  ", r, conf(P[r], Y), f"right {acc(r, [True] * len(cf))} of {len(cf)}")
    for nm, m in (("first half", half), ("second half", [not k for k in half])):
        o = [not k for k in m]
        b = max(RULES, key=lambda r: acc(r, m))
        pr(f"   fitted on the {nm}: {b}, right {acc(b, m)} of {sum(m)}; on the other half {acc(b, o)} of {sum(o)}")
    pr("   always hold:", sum(Y), "never:", len(Y) - sum(Y))
    for r in [("now", 20), ("at", 0.5, 20), ("win", 0.3, 0.8, 10), ("win", 0.3, 1.1, 10), ("win", 0.0, 0.8, 10)]:
        bad = [(round(z["t0"], 1), "held alone" if y else "said alone", z["end"], round(WS["CF"].gap(z["i"], z["rx"], z["top"])), z["wait"], "T" if z["touched"] else "")
               for z, p, y in zip(cf, [rule(WS["CF"], z["i"], z, r) for z in cf], Y) if p != y]
        pr("   wrong by", r, bad)
    # ---- grade 2, the go
    pr("\nCF, the go: in the user's stops of climbs with a mob near, each 0.1 s of a stop the rule says hold / at the go (the last stop's end) the rule says go")
    w = WS["CF"]
    held = [z for z in cf if z["y"] and z["near"]]
    for r in [("now", 0), ("now", 20), ("now", 40), ("at", 0.5, 0), ("at", 0.5, 20), ("at", 0.8, 20), ("win", 0.3, 0.8, 0), ("win", 0.3, 0.8, 10), ("win", 0.3, 0.8, 20), ("win", 0.3, 1.1, 10)]:
        n = k = g = 0
        lead = []
        for z in held:
            S = RC.stops(w, z)
            for a, b, _ in S:
                for i in range(a, b, 6):
                    n += 1
                    k += rule(w, i, z, r)
            e = S[-1][1]
            g += not rule(w, e, z, r)
            d, _t = play(w, z, S[0][0], r, S[0][2])
            lead.append(float(w.T[S[0][0]] + d - w.T[e]))
        pr(f"   {str(r):26} hold {k} of {n} ({k / n:.0%});  go at the go {g} of {len(held)};  the rule's release less the user's, s: {RC.q(lead)}")
    # ---- the harm
    pr("\nEvery climb played by a rule on the mobs' real tracks. contact = the test at C 0; 'none' = straight on at climbing speed from the moment")
    ALL = [("none",)] + [("now", 0), ("now", 20), ("now", 40), ("at", 0.5, 20), ("win", 0.3, 0.8, 0), ("win", 0.3, 0.8, 10), ("win", 0.3, 0.8, 20), ("win", 0.3, 1.1, 0), ("win", 0.3, 1.1, 10), ("win", 0.3, 1.1, 20), ("win", 0.0, 1.1, 10)]
    for s, w in WS.items():
        v = [z for z in D[s] if z["end"] == "top"]
        real = [contact(w, z, z["t1"]) <= 0 for z in v]
        T_ = [tt(w, z) for z in v]
        pr(f" {s}: {len(v)} climbs to the top; the user's own: in contact {sum(real)}, touched {sum(T_)}, hit {sum(z['hit'] and tt(w, z) for z in v)}, waited {sum(z['wait'] for z in v):.1f} s")
        for r in ALL:
            hold, con, stop_t, quiet, capd = [], 0, 0, [], 0
            for z, t in zip(v, T_):
                d, te = (0.0, float(w.T[z["i"]]) + z["u"] / V) if r[0] == "none" else play(w, z, z["i"], r, z["u"])
                con += contact(w, z, te) <= 0
                capd += d >= 11.9
                if d > 0.05:
                    hold.append(d)
                    stop_t += t
                    if not t:
                        quiet.append(d)
            pr(f"   {str(r):26} holds {len(hold):3} (of the {sum(T_)} touched {stop_t}, quiet {len(quiet)}); in contact {con:3};  held s {RC.q(hold)}  sum {sum(hold):.0f} s = {sum(hold) / w.play_h / 36:.2f} % of play; over 12 s {capd}")
            res[f"{s} {r}"] = dict(holds=len(hold), touched=stop_t, contact=con, held=hold)
    (R.L.CAREFUL / "rope_rule.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (R.L.CAREFUL / "rope_rule.txt").write_text("\n".join(OUT), encoding="utf-8")


def tt(w, z):
    return w.touched(z["t1"] - 0.7, z["t1"] + 0.40)[0]


if __name__ == "__main__":
    main()
