"""Movement plan, B2, question 1: THE RESPAWN CLOCK. Found on K1: the rounds are not a free-running 7.08 s beat. The
server looks every ~1.012 s (a tick); a round falls 7 ticks (7.083 s) after the last one IF the map lost a mob
meanwhile; on a full map it WAITS, and falls at the first tick after the next death. So the phase jumps by whole ticks
at every pause in the killing.

    from mv_b2_clock import use; use()       mv_b_rounds.table then uses these rounds (rounds2) and not the even beat
    rounds2(d) -> R                          (sets d["resync"]: times where births showed another phase than the rule)

    python tools/brain/mv_b2_clock.py REF K1 K2      the tests of the rule -> B2/clock.json
      quiet    a round's time + 7 ticks passed with no death (EXP step, or a death seen): then the first death at tk;
               the phase of the births in the next 45 s (at least 2 rounds of births) against tk: (birth - tk) mod 7 ticks.
               The rule says 0..1.01 s; chance (a clock that runs on) is uniform over 0..7.08
      chain    from every birth cluster the rule alone (deaths in, no birth) foretells the next cluster: error;
               beside it the even beat's
"""
import sys

import numpy as np

import mv_b2_lib as L

TICK = 7.083 / 7
P7 = 7.083


def clusters(d):
    t = np.sort([b["t"] for b in d["births"].values() if b["how"] == "faded in" and b["point"] is not None])
    cl = np.split(t, np.where(np.diff(t) > .5)[0] + 1)
    return np.array([np.median(c) for c in cl]), np.array([len(c) for c in cl])


def deaths(d):
    """Every death known on the map: our EXP steps + the deaths seen that paid nothing."""
    kills = L.exp_kills(d)
    te = np.array([k[0] for k in kills])
    o = [x["t"] - .3 for x in d["deaths"] if not ((te - x["t"] >= -0.9) & (te - x["t"] <= 0.2)).any()]
    return np.sort(np.r_[np.repeat(te, [k[1] for k in kills]), o])


def nxt(r, D):
    """The rule: the round after r."""
    k = int(np.searchsorted(D, r))
    if k >= len(D):
        return r + P7
    return r + TICK * max(7, int(np.ceil((D[k] - r) / TICK)))


def ph(a, b):
    return (a - b + P7 / 2) % P7 - P7 / 2


def rounds2(d):
    c, m = clusters(d)
    D = deaths(d)
    R = [c[0]]
    j, sync = 1, []
    end = d["T"][-1]
    while R[-1] + 3 < end:
        r = R[-1]
        q = nxt(r, D)
        while j < len(c) and c[j] <= r + .4:
            j += 1
        if j < len(c) and c[j] < q - .4 or (j < len(c) and q + .4 < c[j] < q + P7 - .4):
            z = c[j:j + 4]                      # another phase: believed when two of the births after it share it, or 2+ mobs
            good = (np.abs(ph(z[1:], z[0])) < .35).sum() >= 2 or m[j] >= 2
            if good and c[j] - r > 1.2:
                sync.append(float(c[j]))
                R.append(c[j])
                j += 1
                continue
            if c[j] < q - .4:
                j += 1
                continue
        if j < len(c) and abs(c[j] - q) <= .4:
            q = .5 * q + .5 * c[j]
            j += 1
        if q >= end:
            break
        R.append(q)
    while R[0] - P7 > d["T"][0]:
        R.insert(0, R[0] - P7)
    d["resync"] = sync
    return np.array(R)


def use():
    import mv_b_rounds
    mv_b_rounds.rounds = rounds2


def main():
    for n in L.args(("REF", "K1", "K2")):
        import mv_b_data as B
        d = B.load(n)
        c, m = clusters(d)
        D = deaths(d)
        R = rounds2(d)
        r = dict(rounds=len(R), clusters=len(c), resyncs=[round(x, 1) for x in d["resync"]])
        # quiet
        Q = []
        for a, b in zip(R, R[1:]):
            k = int(np.searchsorted(D, a))
            if k < len(D) and D[k] > a + P7:
                tk = D[k]
                z = c[(c > tk) & (c < tk + 45)]
                y = c[(c > a - 45) & (c <= a + .3)]
                if len(z) >= 2 and len(y) >= 2:
                    # the births' own phase after and before: the circular mean; stopped at the next quiet
                    k2 = [q for q in R if q > tk + 2 and not ((D > q) & (D <= q + P7)).any()]
                    z = z[z < (k2[0] + P7 + .3 if k2 else 1e9)]
                    if len(z) < 2:
                        continue
                    pz, py = (np.angle(np.exp(2j * np.pi * v / P7).mean()) / 2 / np.pi * P7 for v in (z, y))
                    Q.append(dict(last=round(float(a), 1), death=round(float(tk), 2), n=len(z), after=round(float((pz - tk) % P7), 2),
                                  even_clock_error=round(float(ph(pz, py)), 2), first=round(float(z[0] - tk), 2)))
        a = np.array([q["after"] for q in Q])
        e = np.array([abs(q["even_clock_error"]) for q in Q])
        r["quiet"] = dict(n=len(Q), in_0_1_1=int(((a <= 1.15) | (a > P7 - .1)).sum()), chance=round(1.25 / P7, 3), after=L.pc(a),
                          even_clock_within_035=int((e < .35).sum()), first_birth_within_1_1=int(sum(q["first"] < 1.15 for q in Q)), cases=Q)
        # chain
        err, even = [], []
        for x, y in zip(c, c[1:]):
            q = x
            while q < y - P7 / 2 and q < y:
                q2 = nxt(q, D)
                if abs(q2 - y) > abs(q - y) and q2 > y:
                    break
                q = q2
            if q > x:
                err.append(y - q)
                even.append(float(ph(y, x)))
        err, even = np.array(err), np.array(even)
        k = np.array([y - x > 7.6 for x, y in zip(c, c[1:]) if True])[:len(err)]
        r["chain"] = dict(n=len(err), rule_within_035=round(float((np.abs(err) < .35).mean()), 3), even_within_035=round(float((np.abs(even) < .35).mean()), 3),
                          rule_abs=L.pc(np.abs(err)), even_abs=L.pc(np.abs(even)))
        # free run: one start, only the deaths
        F, q = [], c[0]
        while q < d["T"][-1]:
            F.append(q)
            q = nxt(q, D)
        F = np.array(F)
        o = np.array([np.abs(F - x).min() for x in c])
        r["free run from the first birth"] = dict(within_05=round(float((o < .5).mean()), 3), chance=round(1 / P7, 3))
        # the round's length where nothing was quiet
        g = np.diff(c)
        r["gap of one round, deaths in between"] = [int(((g > 6.5) & (g < 7.6)).sum()), L.pc(g[(g > 6.5) & (g < 7.6)])]
        v = [(p, np.mean([abs(np.exp(2j * np.pi * c[(c >= a) & (c < a + 150)] / p).mean()) for a in np.arange(0, d["T"][-1] - 150, 150) if ((c >= a) & (c < a + 150)).sum() > 5])) for p in np.arange(6.8, 7.4, .004)]
        r["best period, blocks of 150 s"] = [round(float(x), 3) for x in max(v, key=lambda z: z[1])]
        print("==", n)
        for k, v in r.items():
            print("  ", k, v)
        L.save("clock", n, r)


if __name__ == "__main__":
    main()
