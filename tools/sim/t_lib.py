"""T, shared: OUR DEFENCE SIDE CALCULATED (docs/meowdb.md section 7 "A mob's hit on us", section 10 HP and MP), nothing fitted, and the characters as the user gave them.

    python tools/sim/t_lib.py        prints every character's stats and the damage range / hit chance against each kind it met -> t/calc.json
Points: n_check.py's rule (DEX = 5 x floor(level / 5), Beeperz 25 at 33; STR = INT = 4; the rest LUK). Gear: the user's list, the client's incPDD / incEVA / incLUK / incDEX / incMHP / incMMP.
Nimble Body: Beeperz 15 (the user), JenkinsJob2 3 (the user), Neuralz 3 (Keen Eyes 1 asks for it; NOT said). Keen Eyes gives no evasion."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
WORK = Path(r"F:\dev\maple-corpus\work")
OUT = WORK / "simulator-plan" / "t"
C = WORK / "simulator-plan" / "client"
EQ = {}
for f in C.glob("*.json"):
    for k, v in json.loads(f.read_text(encoding="utf-8")).items():
        if k.isdigit():
            EQ[int(k)] = v
JJ = [1472022, 1040003, 1060001, 1072000]                                    # Beginner's Garnier, Undershirt, Blue Jean Shorts, Leather Sandals
NZ = JJ + [1002000]                                                          # + Brown Skullcap
BZ = [1002116, 1472001, 1040020, 1061041, 1072038, 1082037]                  # Dark Guise, Steel Titans, Dark Nightshift, Dark Sneak Pants, Red Enamel Boots, Steel Sylvia
BZM = [1002116, 1472007] + BZ[2:]                                            # with Meba
WHO = {"BZ32": (32, 25, BZM, 15), "BZ33": (33, 25, BZ, 15), "BZ34": (34, 30, BZ, 15),
       "JJ13": (13, 10, JJ, 3), "JJ14": (14, 10, JJ, 3), "JJ15": (15, 15, JJ, 3), "NZ14": (14, 10, NZ, 3), "NZ15": (15, 15, NZ, 3), "NZ12": (12, 10, NZ, 3)}


def gear(ids, key):
    return sum(int(float(EQ[i].get(key, 0))) for i in ids)


def stats(who, dpdd=0, deva=0):
    lv, dex, ids, nb = WHO[who]
    luk = 20 + 5 * lv - 8 - dex
    L, D, S = luk + gear(ids, "incLUK"), dex + gear(ids, "incDEX"), 4 + gear(ids, "incSTR")
    return dict(who=who, level=lv, STR=S, DEX=D, LUK=L, DEF=S // 4 + gear(ids, "incPDD") + dpdd, EVA=L // 3 + D // 6 + 5 + gear(ids, "incEVA") + nb + deva,
                HP=194 + 250 + 22 * (lv - 10) + (250 if lv >= 30 else 0) + gear(ids, "incMHP"), MP=113 + 250 + 17 * (lv - 10) + (250 if lv >= 30 else 0) + gear(ids, "incMMP"))


_M = {}


def mob(i):
    if i not in _M:
        d = json.loads((ROOT / "assets/mcw/mobs" / str(i) / "mob.json").read_text(encoding="utf-8"))
        _M[i] = dict(d["info"], name=d["name"])
    return _M[i]


def taken(pad, u, DEF, lv):
    raw = pad * (1.2 + 0.2 * u)
    return np.maximum(1, np.floor(raw * (1 - DEF / (DEF + 300 + 2 * raw)) - (DEF / 25 + lv / 10)))


def rng_(s, i):
    m = mob(i)
    v = taken(float(m["PADamage"]), np.linspace(0, 1, 2001), s["DEF"], s["level"])
    return int(v[0]), int(v[-1]), float(v.mean())


def chance(s, i, floor=True):
    m = mob(i)
    G = max(0, s["level"] - m["level"])
    a = m["acc"] * 100 / (5 * (G + 51))
    e = s["EVA"] / (1 + s["EVA"] / 80) / (1 + G / 40)
    f = 0.15 + 0.20 / (1 + np.exp((a - e) / 12))
    q = e / a
    p = 1.0 if q <= 1 - f else 0.0 if q >= 1 + f else (1 + f - q) / (2 * f)
    if q >= 1 + f:
        p = min(0.03, max(0.02, np.exp((a - e) / 18) * 0.03))
    return float(p + (1 - p) * 0.08) if floor else float(p)


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 1.0)
    p = k / n
    c, h = (p + z * z / 2 / n) / (1 + z * z / n), z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return float(c - h), float(c + h)


if __name__ == "__main__":
    for i in sorted(set(BZM + BZ + NZ)):
        print(i, {k: v for k, v in EQ.get(i, {}).items() if k.startswith("inc") or k in ("reqLevel", "tuc")})
    MET = {"BZ": (14, 19, 21, 18, 17, 16, 20, 22, 23, 24), "JJ": (2, 3, 5, 6, 11), "NZ": (2, 3, 4, 5, 6, 7, 9, 13)}
    out = {}
    for w in WHO:
        s = stats(w)
        print(s)
        out[w] = dict(s, mobs={})
        for i in MET[w[:2]]:
            try:
                m = mob(i)
            except FileNotFoundError:
                continue
            r, c = rng_(s, i), chance(s, i)
            out[w]["mobs"][m["name"]] = dict(damage=r, chance=c)
            print(f"    {i:3d} {m['name']:18s} lv {m['level']:3d} PAD {m['PADamage']:4d} acc {m['acc']:3d}  damage {r[0]}-{r[1]} mean {r[2]:.1f}  a hit in {100 * c:.1f} % (without the + 8 %: {100 * chance(s, i, False):.1f})")
    (OUT / "calc.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
