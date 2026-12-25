"""N, the test of answer 3: THE DAMAGE CALCULATED from the user's points and gear against the numbers read off the footage, and THE CASTS A KILL it gives against the recorded
ones, by character and kind of mob. Nothing is fitted; the only thing the user did not say is the star, so every star of the client is tried and the likelihood names it.

    python tools/sim/n_check.py
Points: the user, 2026-12-26: DEX = 5 x floor(level / 5) (Beeperz 25 at 33), STR = INT = 4, the rest LUK, the four adding up to 20 + 5 x level; gear and mastery by the client's files.
The formula: docs/meowdb.md section 7 (Lucky Seven W 3.0, M 0.5; a critical x 1.2; x 100 / (100 + PDDamage)), made whole TO THE NEAREST (n_round.py: better than cut or up by 58 of log
likelihood). M1 and M2 were recorded before the patch v3.0.0 of 2026-12-09, which took 10 points off Lucky Seven at every level (n_patch.py; the user, 2026-12-26): its old table for them (level 33 by the HUD: t_m1.py).
A cast = two stars; a mob dies when the sum reaches maxHP.
-> F:/dev/maple-corpus/work/simulator-plan/n/check.json"""
import csv
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from n_fit import PDD, M, W, cdf  # noqa: E402

D = Path(r"F:\dev\maple-corpus\work\simulator-plan\n")
S2 = Path(r"F:\dev\maple-corpus\work\movement-plan\S2")
STARS = {"Subi": 15, "Wolbi": 17, "Mokbi": 19, "Kumbi": 21, "Tobi": 23, "Steely": 25, "Ilbi": 27}
KIND_ID = {"Bubbling": 14, "Horny Mushroom": 19, "Zombie Mushroom": 21, "Stump": 6, "Dark Stump": 11, "Red Snail": 5, "Snail": 2, "Blue Snail": 3, "Slime": 7, "Orange Mushroom": 9,
           "Green Mushroom": 13, "Shroom": 4}
LEVEL_UP_REF = 3509.9                       # REF: 33 -> 34 at this second (its recorded profile)


def points(level: int, dex=None) -> tuple:
    dex = 5 * (level // 5) if dex is None else dex
    return 4, dex, 4, 20 + 5 * level - 8 - dex


# who: captures -> level, DEX base, LUK of gear, DEX of gear, claw, Lucky Seven's %, Attack Power of Claw Mastery, the critical chance
SETS = {"REF, level 33": ("REF", 33, 25, 9, 2, 13, 1.30, 8, 0.07), "REF, level 34": ("REF", 34, 30, 9, 2, 13, 1.30, 11, 0.07), "K1": ("K1", 34, 30, 9, 2, 13, 1.30, 11, 0.07),
        "K4": ("K4", 34, 30, 9, 2, 13, 1.30, 11, 0.07), "M1": ("M1", 33, 25, 9, 2, 19, 1.40, 8, 0.07), "M2": ("M2", 33, 25, 9, 2, 19, 1.40, 8, 0.07),
        "JJ2": ("JJ2", 13, 10, 0, 0, 10, 0.50, 0, 0.05), "N5": ("N5", 14, 10, 0, 0, 10, 0.82, 0, 0.05)}


def law(K, L, R, pdd, crit=False):
    """n -> P(the number is n) as an array over 0..999."""
    s = K * 100 / (100 + pdd) * (1.2 if crit else 1.0)
    x = np.arange(1001.0) - 0.5                                     # (to the nearest whole number)
    c = cdf(x, s * (0.8 + R / 100), s * (1 + R / 100), s * W * M * L / 100, s * W * L / 100)
    return np.diff(c)


def casts_to_kill(K, L, R, pdd, hp, chance, most=9) -> list:
    """P(1 cast), P(2) ...: two stars a cast, each its own draw and its own critical."""
    one = (1 - chance) * law(K, L, R, pdd) + chance * law(K, L, R, pdd, True)
    two = np.convolve(one, one)[:1000]
    left, out = np.array([1.0]), []                                 # the law of the sum so far, below hp
    for _ in range(most):
        s = np.convolve(left, two)
        alive = s[:hp]
        out.append(float(s.sum() - alive.sum()))
        left = alive
    return out


def main():
    rows = list(csv.DictReader(open(D / "stars.csv", encoding="utf-8")))
    hp = {k: int(json.loads((ROOT / "assets" / "mcw" / "mobs" / str(i) / "mob.json").read_text(encoding="utf-8"))["info"]["maxHP"]) for k, i in KIND_ID.items()}
    name = {i: k for k, i in KIND_ID.items()}
    out = {}
    for who, (cap, level, dex, gl, gd, claw, S, ap, chance) in SETS.items():
        st, dx, _, luk = points(level, dex)
        L, R = luk + gl, st + dx + gd + 2 * ap
        mine = [r for r in rows if r["capture"] == cap and r["clean"] == "1" and r["kind"] in PDD
                and (cap != "REF" or (float(r["cast_t"]) < LEVEL_UP_REF) == (level == 33))]
        got = defaultdict(list)
        for r in mine:
            got[r["kind"], r["critical"] == "1"].append(int(r["number"]))
        ll = {}
        for star, a in STARS.items():
            q = 0.0
            for (kind, crit), v in got.items():
                p = law(S * (claw + a), L, R, PDD[kind], crit)
                q += float(np.log(np.maximum(p[np.array(v)] * 0.998 + 0.002 / 400, 1e-12)).sum())
            ll[star] = q
        star = max(ll, key=ll.get)
        second = max((s for s in ll if s != star), key=ll.get)
        K = S * (claw + STARS[star])
        print(f"== {who}: level {level}, LUK {luk}+{gl}, STR + DEX + 2 AP {R}, claw {claw}; the star by the likelihood: {star} ({STARS[star]}), the next, {second}, {ll[star] - ll[second]:.0f} worse")
        out[who] = {"level": level, "LUK": L, "R": R, "star": star, "loglik": ll, "kinds": {}}
        for kind in sorted({k for k, _ in got}, key=lambda k: -len(got[k, False])):
            v = np.array(got[kind, False])
            if len(v) < 15:
                continue
            p = law(K, L, R, PDD[kind])
            n = np.arange(1000)
            lo, hi, mean = int(n[p > 1e-9].min()), int(n[p > 1e-9].max()), float((n * p).sum())
            sd = float(np.sqrt((n * n * p).sum() - mean ** 2))
            z = (v.mean() - mean) / (sd / np.sqrt(len(v)))
            c = np.cumsum(p)
            ks = max(abs((v <= x).mean() - c[x]) for x in range(lo, hi + 1)) * np.sqrt(len(v))
            print(f"   {kind:16s} n {len(v):4d}  seen {v.min()}-{v.max()} mean {v.mean():.1f}   calculated {lo}-{hi} mean {mean:.1f}   mean off {100 * (v.mean() / mean - 1):+.1f} % ({z:+.1f} se), "
                  f"outside {int(((v < lo) | (v > hi)).sum())}, KS {ks:.2f} (1.36 = the 5 % line)")
            out[who]["kinds"][kind] = {"n": len(v), "seen": [int(v.min()), int(v.max()), float(v.mean())], "calculated": [lo, hi, mean], "z": float(z), "outside": int(((v < lo) | (v > hi)).sum()), "KS": float(ks)}
        # the casts a kill, against the recorded chains (world_blows.py's rule: kills with a sure cast, the casts that hit)
        d = pickle.loads((S2 / f"casts_{cap}.pkl").read_bytes())
        rec = defaultdict(Counter)
        for k in d["kills"]:
            if cap == "REF" and (float(k.get("t", 0)) < LEVEL_UP_REF) != (level == 33):
                continue
            hits = sum(not d["casts"][i]["dry"] for i in k.get("chain") or ())
            if (k.get("sure") or 0) >= 1 and hits:
                rec[int(k.get("kind") or k.get("ekind") or 0)][hits] += 1
        for i, c in sorted(rec.items(), key=lambda q: -sum(q[1].values())):
            if i in name and sum(c.values()) >= 10:
                p = casts_to_kill(K, L, R, PDD[name[i]], hp[name[i]], chance)
                n = sum(c.values())
                m0, m1 = sum(h * x for h, x in c.items()) / n, sum((j + 1) * q for j, q in enumerate(p))
                print(f"      casts a kill, {name[i]:16s} recorded {m0:.2f} {dict(sorted(c.items()))}   calculated {m1:.2f} {{{', '.join(f'{j + 1}: {n * q:.1f}' for j, q in enumerate(p) if n * q >= 0.05)}}}  {100 * (m1 / m0 - 1):+.0f} %")
                out[who]["kinds"].setdefault(name[i], {})["casts a kill"] = {"recorded": m0, "n": n, "calculated": m1, "recorded law": dict(sorted(c.items())), "calculated law": p}
    (D / "check.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
