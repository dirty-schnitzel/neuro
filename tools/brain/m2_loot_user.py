"""Diagnosis (M2 gate, JJ2-2's loot / buff rows): the USER's side and the library's pools. Reads only.

    python tools/brain/m2_loot_user.py

1. Per stretch (REF1-8, JJ2-1..3, M1-3): the loot holds, the gaps inside a loot burst (likeness / amend_hands'
   definition: down-to-down under 0.4 s), burst sizes, buff holds - raw key-log values (no dither), quantiles + n.
2. The style's loot / buff instances by source (character, stretch) and attack-speed tier, with their holds' and
   inner gaps' quantiles.
3. The pool Library.pool builds for a JJ2-2 loot intent (tier = JJ2-2's swing, prefer walk 0 / 1) and for each JJ2
   buff role: its size and composition by source.
4. KS distances (likeness' lattice) of the user's JJ2-2 loot holds / gaps against: JJ2-1, JJ2-3, JJ2-1+3, the
   Beeperz instances of the pool, the JJ2 instances of the pool, the whole pool.

Output: F:\\dev\\maple-corpus\\work\\motor\\m2\\loot\\user.json
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import amend_hands as AH  # noqa: E402
import resynth as R  # noqa: E402
from keys_anatomy import presses  # noqa: E402
from neuro.motor.library import Library  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\motor\m2\loot")
NAMES = [f"REF{i}" for i in range(1, 9)] + ["JJ2-1", "JJ2-2", "JJ2-3", "M1", "M2", "M3"]


def q(v) -> dict:
    v = np.asarray(v, float)
    if not len(v):
        return {"n": 0}
    p = np.percentile(v, [5, 25, 50, 75, 95])
    return {"n": int(len(v)), "min": round(float(v.min()), 4), "p5": round(float(p[0]), 4), "p25": round(float(p[1]), 4),
            "p50": round(float(p[2]), 4), "p75": round(float(p[3]), 4), "p95": round(float(p[4]), 4),
            "max": round(float(v.max()), 4), "mean": round(float(v.mean()), 4)}


def role_presses(s: dict, fam: str) -> list:
    """[(down, up, key)] of the keys whose role's head is `fam`, inside the stretch."""
    keys = [k for k, r in s["key_role"].items() if r.split(":")[0] == fam]
    pr = presses(s["keys"])
    out = [(a, b, k) for k in keys for a, b in pr.get(k, []) if b is not None]
    return sorted(out)


def bursts(Z: list, iv: list) -> list:
    """amend_hands' burst cut on [(a, b, k)] -> [[(a, b), ...]]."""
    blk = lambda t: next((i for i, (x, y) in enumerate(iv) if x <= t < y), -1)  # noqa: E731
    out, cur = [], []
    for z in Z:
        if cur and z[0] - cur[-1][0] < 0.4 and blk(cur[-1][0]) == blk(z[0]):
            cur.append(z)
        else:
            if cur:
                out.append(cur)
            cur = [z]
    if cur:
        out.append(cur)
    return out


def ks(a, b):
    return AH.ks(a, b)[0]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    style = json.loads(R.STYLE.read_text(encoding="utf-8"))
    res = {"user": {}, "style": {}, "pools": {}, "ks": {}}
    user = {}
    for n in NAMES:
        s = R.stretch(n)
        Z = role_presses(s, "loot")
        B = bursts(Z, s["iv"])
        holds = [b - a for a, b, _ in Z]
        gaps = [y[0] - x[0] for bb in B for x, y in zip(bb, bb[1:])]
        sizes = [len(bb) for bb in B]
        F = role_presses(s, "buff")
        bh = [b - a for a, b, _ in F]
        by_role = collections.Counter(s["key_role"][k] for _, _, k in F)
        sw = sorted({round(s["state"].at(t)[0], 3) for t in np.arange(s["iv"][0][0], s["iv"][-1][1], 5.0)})
        user[n] = {"holds": holds, "gaps": gaps, "sizes": sizes, "buff": bh}
        res["user"][n] = {"minutes": round(sum(b - a for a, b in s["iv"]) / 60, 2), "swings_seen": sw,
                          "loot_hold": q(holds), "loot_gap": q(gaps), "burst_size": q(sizes),
                          "sizes_count": dict(sorted(collections.Counter(sizes).items())),
                          "buff_hold": q(bh), "buff_presses_by_role": dict(by_role),
                          "buff_casts_cut": collections.Counter(g["role"] for g in s["res"]["gestures"] if g["kind"] == "buff"),
                          "buff_cast_sizes": [g["n"] for g in s["res"]["gestures"] if g["kind"] == "buff"],
                          "loot_intents": len([g for g in s["res"]["gestures"] if g["kind"] == "loot"])}
        print(n, res["user"][n]["minutes"], "min; loot hold", res["user"][n]["loot_hold"], "\n   gap", res["user"][n]["loot_gap"],
              "\n   sizes", res["user"][n]["sizes_count"], "\n   buff", res["user"][n]["buff_hold"], dict(by_role), flush=True)

    # 2. the style's instances by source and tier
    for kind in ("loot", "buff"):
        groups = collections.defaultdict(list)
        for i in style["gestures"][kind]:
            groups[(style["sources"][i["s"]]["character"], i["s"], round(i["sw"], 3), i.get("role"))].append(i)
        res["style"][kind] = [{"character": c, "src": s_, "sw": sw, "role": r, "n": len(v),
                               "hold": q([h for i in v for h in i["h"]]), "gap": q([g for i in v for g in i["g"]]),
                               "sizes": dict(sorted(collections.Counter(len(i["h"]) for i in v).items()))}
                              for (c, s_, sw, r), v in sorted(groups.items(), key=lambda x: (x[0][1], x[0][2]))]
    # 3. the pools for JJ2-2's intents
    s = R.stretch("JJ2-2")
    sw = s["state"].at(s["iv"][0][0] + 60)[0]
    lib = Library(style, seed=1)
    for walk in (0, 1):
        p = lib.pool("loot", sw, {"walk": walk})
        c = collections.Counter((style["sources"][i["s"]]["character"], i["s"], i["sw"]) for i in p.items)
        res["pools"][f"loot walk={walk}"] = {"swing": sw, "size": len(p.items),
                                             "by_source": {f"{k[0]} src{k[1]} sw{k[2]}": v for k, v in sorted(c.items())},
                                             "jj2_share": round(sum(v for k, v in c.items() if k[0] == "JenkinsJob2") / len(p.items), 3),
                                             "lengths": dict(sorted(collections.Counter(len(i["h"]) for i in p.items).items()))}
        print("pool", walk, res["pools"][f"loot walk={walk}"], flush=True)
    for role in sorted({g["role"] for g in s["res"]["gestures"] if g["kind"] == "buff"}):
        p = lib.pool("buff", sw, {"role": role})
        c = collections.Counter((style["sources"][i["s"]]["character"], i.get("role"), i["sw"]) for i in p.items)
        res["pools"][f"buff {role}"] = {"size": len(p.items), "by": {f"{k[0]} {k[1]} sw{k[2]}": v for k, v in sorted(c.items())},
                                        "role_matching": sum(1 for i in p.items if i.get("role") == role),
                                        "hold": q([h for i in p.items for h in i["h"]]),
                                        "lengths": dict(sorted(collections.Counter(len(i["h"]) for i in p.items).items()))}
        print("pool", role, res["pools"][f"buff {role}"], flush=True)
    # 4. KS of JJ2-2's own against candidate sources
    p = lib.pool("loot", sw, {"walk": 1})
    jj = [i for i in p.items if style["sources"][i["s"]]["character"] == "JenkinsJob2"]
    bz = [i for i in p.items if style["sources"][i["s"]]["character"] != "JenkinsJob2"]
    G = user["JJ2-2"]
    cand = {"JJ2-1": user["JJ2-1"], "JJ2-3": user["JJ2-3"],
            "JJ2-1+3": {k: user["JJ2-1"][k] + user["JJ2-3"][k] for k in ("holds", "gaps", "buff")},
            "pool walk=1 all": {"holds": [h for i in p.items for h in i["h"]], "gaps": [g for i in p.items for g in i["g"]]},
            "pool walk=1 JJ2 only": {"holds": [h for i in jj for h in i["h"]], "gaps": [g for i in jj for g in i["g"]]},
            "pool walk=1 Beeperz only": {"holds": [h for i in bz for h in i["h"]], "gaps": [g for i in bz for g in i["g"]]},
            "REF all": {"holds": sum((user[f"REF{i}"]["holds"] for i in range(1, 9)), []),
                        "gaps": sum((user[f"REF{i}"]["gaps"] for i in range(1, 9)), [])}}
    for k, v in cand.items():
        res["ks"][k] = {"hold": ks(v["holds"], G["holds"]), "gap": ks(v["gaps"], G["gaps"]),
                        "hold_q": q(v["holds"]), "gap_q": q(v["gaps"])}
        print("KS vs JJ2-2 (raw, no dither):", k, round(res["ks"][k]["hold"], 3), round(res["ks"][k]["gap"], 3),
              res["ks"][k]["hold_q"]["p50"], res["ks"][k]["gap_q"].get("p50"), flush=True)
    (OUT / "user.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
