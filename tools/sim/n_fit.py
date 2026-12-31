"""N, the formula against the numbers: which points and attack must a character have had, if meowdb's damage formula is right? Read from the stars' own numbers alone
(n_read.py ... n_csv.py), written down BEFORE the user's form is read: a blind test.

    python tools/sim/n_fit.py
The formula (docs/meowdb.md section 7, Lucky Seven: W 3.0, M 0.5), one star that is no critical, before the cut to a whole number:
    K x (u + (v x W x LUK + R) / 100) x 100 / (100 + PDDamage)      u even in 0.8-1.0, v even in M-1,   K = the skill's % / 100 x weapon attack (claw + stars + gear),
                                                                    R = STR + DEX + 2 x Attack Power of buffs and mastery
Fitted: K, LUK, R by the likelihood of the whole distribution (whole numbers, the kinds of one character pooled); the interval = where the log likelihood is within 1.92 of
the best with the other two refitted. Then: K / skill % = the weapon attack, for the skill's level in the recorded profile.
-> F:/dev/maple-corpus/work/simulator-plan/n/fit.json"""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

D = Path(r"F:\dev\maple-corpus\work\simulator-plan\n")
W, M = 3.0, 0.5
PDD = {"Bubbling": 20, "Horny Mushroom": 10, "Zombie Mushroom": 10, "Stump": 30, "Dark Stump": 30, "Red Snail": 0, "Snail": 0, "Blue Snail": 0, "Slime": 10, "Orange Mushroom": 0,
       "Green Mushroom": 0, "Shroom": 0}
WHO = {"Beeperz 12-10 (REF)": (("REF",), 20), "Beeperz 12-22 (K1, K4)": (("K1", "K4"), 20), "Beeperz 11-26, Meba (M1, M2)": (("M1", "M2"), 20), "JenkinsJob2 12-10 (JJ2)": (("JJ2",), 1),
       "Neuralz 12-22 (N5)": (("N5",), 9)}


def cdf(x, a0, a1, b0, b1):
    """P(A + B <= x), A even in a0..a1, B even in b0..b1."""
    p = lambda q: np.maximum(q, 0.0) ** 2 / 2                                        # noqa: E731
    return (p(x - a0 - b0) - p(x - a1 - b0) - p(x - a0 - b1) + p(x - a1 - b1)) / ((a1 - a0) * (b1 - b0))


def loglik(par, data):
    K, L, R = par
    if min(K, L) <= 0 or R < 0:
        return -1e18
    out = 0.0
    for pdd, (n, c) in data.items():
        s = K * 100 / (100 + pdd)
        f = lambda x: cdf(x, s * (0.8 + R / 100), s * (1 + R / 100), s * W * M * L / 100, s * W * L / 100)      # noqa: E731, B023
        p = f(n + 1.0) - f(n * 1.0)
        out += float((c * np.log(np.maximum(p * 0.999 + 0.001 / 400, 1e-12))).sum())        # (one star in a thousand may be a misread or another's)
    return out


def best(data, start, fixed=None):
    """Nelder and Mead by hand over the free ones."""
    free = [i for i in range(3) if fixed is None or i != fixed[0]]

    def full(v):
        q = list(start)
        for i, x in zip(free, v):
            q[i] = x
        if fixed is not None:
            q[fixed[0]] = fixed[1]
        return q
    S = [np.array([start[i] for i in free], float)]
    for j in range(len(free)):
        v = S[0].copy()
        v[j] *= 1.08
        S.append(v)
    F = [-loglik(full(v), data) for v in S]
    for _ in range(400):
        o = np.argsort(F)
        S, F = [S[i] for i in o], [F[i] for i in o]
        if F[-1] - F[0] < 1e-6 and max(np.abs(S[-1] - S[0]) / np.abs(S[0])) < 1e-6:
            break
        c = np.mean(S[:-1], axis=0)
        r = c + (c - S[-1])
        fr = -loglik(full(r), data)
        if fr < F[0]:
            e = c + 2 * (c - S[-1])
            fe = -loglik(full(e), data)
            S[-1], F[-1] = (e, fe) if fe < fr else (r, fr)
        elif fr < F[-2]:
            S[-1], F[-1] = r, fr
        else:
            k = c + 0.5 * (S[-1] - c)
            fk = -loglik(full(k), data)
            if fk < F[-1]:
                S[-1], F[-1] = k, fk
            else:
                S = [S[0]] + [S[0] + 0.5 * (v - S[0]) for v in S[1:]]
                F = [F[0]] + [-loglik(full(v), data) for v in S[1:]]
    return full(S[0]), -F[0]


def main():
    skill = json.loads((Path(__file__).resolve().parents[2] / "assets" / "mcw" / "skills.json").read_text(encoding="utf-8"))
    rows = skill.get("skills", skill)
    l7 = next(r for r in (rows.values() if isinstance(rows, dict) else rows) if r["name"] == "Lucky Seven")["levels"]
    stars = defaultdict(lambda: defaultdict(Counter))
    head = None
    for r in csv.DictReader(open(D / "stars.csv", encoding="utf-8")):
        head = head or list(r)
        kind, v = r["kind"], r["number"]
        if r["clean"] != "1" or r["critical"] == "1":
            continue
        if kind in PDD and v and v.isdigit():
            stars[r["capture"]][PDD[kind]][int(v)] += 1
    out = {}
    for who, (caps, level) in WHO.items():
        pool = defaultdict(Counter)
        for c in caps:
            for p, n in stars[c].items():
                pool[p].update(n)
        data = {p: (np.array(sorted(n)), np.array([n[k] for k in sorted(n)])) for p, n in pool.items() if sum(n.values()) >= 15}
        n = sum(int(c.sum()) for _, c in data.values())
        if not n:
            print(who, "no stars", head)
            continue
        S = l7[str(level)]["damage"] / 100
        got = max((best(data, (k0 * S, l0, 40.0)) for k0 in (20, 28, 36, 45) for l0 in (60, 110, 160)), key=lambda q: q[1])
        (K, L, R), top = got
        ci = []
        for i, v0 in enumerate((K, L, R)):
            lo = hi = v0
            for way in (-1, 1):
                v = v0
                for _ in range(60):
                    v2 = v + way * max(0.01 * v0, 0.2)
                    if v2 <= 0 or top - best(data, (K, L, R), (i, v2))[1] > 1.92:
                        break
                    v = v2
                lo, hi = (v, hi) if way < 0 else (lo, v)
            ci.append((lo, hi))
        out[who] = {"stars": n, "skill %": 100 * S, "K": K, "LUK": L, "R = STR + DEX + 2 AP": R, "weapon attack": K / S, "95 %": {"weapon attack": [x / S for x in ci[0]], "LUK": ci[1], "R": ci[2]},
                    "loglik": top, "LUK and R if the weapon attack is": {}}
        for w in range(20, 61):
            if ci[0][0] / S - 0.5 <= w <= ci[0][1] / S + 0.5:
                q, lk = best(data, (K, L, R), (0, w * S))
                out[who]["LUK and R if the weapon attack is"][w] = [round(q[1], 1), round(q[2], 1), round(top - lk, 2)]
        x = out[who]
        print(f"{who}: {n} stars, Lucky Seven {level} = {100 * S:.0f} %: weapon attack {x['weapon attack']:.1f} [{ci[0][0] / S:.1f}-{ci[0][1] / S:.1f}], LUK {L:.0f} [{ci[1][0]:.0f}-{ci[1][1]:.0f}], "
              f"STR + DEX + 2 AP {R:.0f} [{ci[2][0]:.0f}-{ci[2][1]:.0f}]")
        print("     if the weapon attack is: LUK, R (log likelihood lost)", "; ".join(f"{w}: {v[0]:.0f}, {v[1]:.0f} ({v[2]})" for w, v in x["LUK and R if the weapon attack is"].items()))
    (D / "fit.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
