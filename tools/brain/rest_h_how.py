"""PLAN-utility step 5 (Rest), measurement H: the way to a rest, what passes over its rope, the start after it, and whether K4's
short stops end on a mob's arrival more often than chance. Needs rest_h_when.py.      python tools/brain/rest_h_how.py  -> how.json

  can rest  a rope with 160 px or more from its top to the floor under its foot (`gap`)
  passes    times a live mob walked over the rope's top (within 25 px of it sideways, on the top floor +- 20 px) during the stop
"""
import json

import numpy as np

import rest_h_more as M
import rest_h_stops as L

OUT = L.OUT


def under(c, r):
    v = [float(np.interp(r[1], *o)) - r[3] for o in c["outl"].values() if o[0].min() - 5 <= r[1] <= o[0].max() + 5]
    v = [z for z in v if z > -20]
    return min(v) if v else np.nan


def p(v, nd=1):
    v = np.array([z for z in v if z is not None and np.isfinite(z)], float)
    return f"n {len(v)} min {v.min():.{nd}f} p25 {np.percentile(v, 25):.{nd}f} p50 {np.median(v):.{nd}f} p75 {np.percentile(v, 75):.{nd}f} max {v.max():.{nd}f}" if len(v) else "n 0"


def main():
    R = json.loads((OUT / "stops.json").read_text(encoding="utf-8"))
    X = json.loads((OUT / "more.json").read_text(encoding="utf-8"))
    C = {k: v.split()[0] for k, v in json.loads((OUT / "classes.json").read_text(encoding="utf-8")).items()}
    ropes = json.loads((OUT / "ropes.json").read_text(encoding="utf-8"))
    H, over, gapof = [], {}, {}
    for s in L.NAMES:
        c = L.load(s)
        for r in c["ropes"]:
            gapof[s, r[0]] = r[3] - r[2] + under(c, r)
        done = set()
        for r in [q for q in R if q["cap"] == s]:
            q = f"{s}#{r['n']}"
            m = X[q]
            if r["place"] == "rope":
                z = c["ropeof"][r["node"]]
                j0, j1 = np.searchsorted(c["t6"], [r["t"], r["t"] + r["s"]])
                on = np.array([any(v[5] in L.LIVE and abs(v[2] - z[1]) <= 25 and abs(v[3] - z[2]) <= 20 for v in c["mobs6"][j]) for j in range(j0, min(j1, len(c["mobs6"])))])
                over[q] = [int((np.diff(M.bridge(on).astype(int), prepend=0) == 1).sum()), round(float(on.sum()) * 0.1, 1), r["below_top"], r["hits_in"]]
            if C[q] != "rest" or r["episode"] in done:
                continue
            ep = [v for v in R if v["cap"] == s and v["episode"] == r["episode"] and C[f"{s}#{v['n']}"] == "rest"]
            done.add(r["episode"])
            last = ep[-1]
            main_ = next((v for v in ep if v["place"] == "rope"), ep[0])
            mm, ml = X[f"{s}#{main_['n']}"], X[f"{s}#{last['n']}"]
            d = dict(id=q, place="rope" if main_["place"] == "rope" else "ledge", way_s=round(main_["t"] - (r["t"] - m["way_s"]), 1), floors=m["way_floors"])
            if main_["place"] == "rope":
                ic = L.ix(c, r["t"] - m["way_s"])
                x, y = float(c["lx"][ic]), float(c["ly"][ic])
                far = lambda z: abs(z[1] - x) + max(0, z[2] - y, y - z[3] - 60)  # noqa: E731
                can = sorted((far(z), z[0]) for z in c["ropes"] if gapof[s, z[0]] >= 160)
                al = sorted((far(z), z[0]) for z in c["ropes"])
                d.update(rope=main_["node"], rank_can=[z[1] for z in can].index(main_["node"]) + 1 if main_["node"] in [z[1] for z in can] else None, n_can=len(can),
                         rank_all=[z[1] for z in al].index(main_["node"]) + 1, px=round(far(c["ropeof"][main_["node"]])), entry=mm["entry"], dir=mm["dir"], climb_s=mm["rope_s"],
                         used=mm["used"], out=ml.get("goes"), below_top=main_["below_top"], feet_over_floor=round(gapof[s, main_["node"]] - main_["below_top"]))
            ran = last["buff_left"] if last["buff_left"] else None
            e = L.buff_left(c, last["t"] + last["s"])
            d.update(back=ml["back"] if last is main_ else mm.get("back"), first=ml["first"], to_cast=last["to_cast"], buffs=ml["buffs10"], buff_at_end=min(e.values()) if e else None,
                     leap=ml.get("leap"), floor_before=mm.get("floor_before"), floor_after=ml.get("floor_after"), hp=[r["hp"][0], last["hp"][1]], mp=[r["mp"][0], last["mp"][1]], s=round(last["t"] + last["s"] - r["t"], 1))
            H.append(d)
    for d in H:
        print(d)
    rp = [d for d in H if d["place"] == "rope"]
    print("\nrope", len(rp), "ledge", len(H) - len(rp))
    print("last cast -> still, s:", p([d["way_s"] for d in H]), "| floor changes", sorted(d["floors"] for d in H))
    print("grab -> still, s:", p([d["climb_s"] for d in rp], 2), "| entry", {k: sum(d["entry"] == k for d in rp) for k in ("foot", "side", "top")}, "dir", {k: sum(d["dir"] == k for d in rp) for k in ("up", "down")})
    print("rank among the ropes one can rest on", sorted((d["rank_can"], d["n_can"]) for d in rp if d["rank_can"]), "| among all", sorted(d["rank_all"] for d in rp), "| px", p([d["px"] for d in rp], 0))
    print("used before", sum(d["used"][0] > 0 for d in rp), "of", len(rp))
    print("dir -> goes", {f"{a}->{b}": sum(d["dir"] == a and d["out"] == b for d in rp) for a in ("up", "down") for b in ("up", "down", "between")}, "back to the floor before", sum(bool(d["back"]) for d in rp))
    print("px under the top", p([d["below_top"] for d in rp], 0), "| feet over the floor below", p([d["feet_over_floor"] for d in rp], 0))
    print("first key", {k: sum(d["first"] == k for d in H) for k in {d["first"] for d in H}}, "| to the first cast, s", p([d["to_cast"] for d in H]))
    bz = [d for d in H if d["buff_at_end"] is not None and d["id"][:2] in ("RE", "K1", "K2", "K3", "K4")]
    print("Beeperz: buffs out at the end", sum(d["buff_at_end"] == 0 for d in bz), "recast within 10 s", sum(d["buff_at_end"] == 0 and len(d["buffs"]) == 2 for d in bz), "| still running", sum(d["buff_at_end"] > 0 for d in bz), "recast", sum(d["buff_at_end"] > 0 and len(d["buffs"]) > 0 for d in bz),
          "| Haste first", sum(len(d["buffs"]) == 2 and d["buffs"][0] < d["buffs"][1] for d in bz), "of", sum(len(d["buffs"]) == 2 for d in bz), "at", [d["buffs"] for d in bz if d["buffs"]], "cast before the buff", sum(bool(d["buffs"]) and d["to_cast"] < d["buffs"][0] for d in bz))
    print("\npasses over the rope's top: [passes, s with one there, px under the top, hits]")
    for q, v in over.items():
        if v[0]:
            print("  ", q, C[q], v)
    print("total passes", sum(v[0] for v in over.values()), "of them hanging 59 px or lower", sum(v[0] for v in over.values() if v[2] >= 59))
    print("\nLine 1's ropes: gap top -> the floor under the foot, stops, grabs (REF + K1 + SP)")
    for k in sorted({r["rope"] for r in ropes if r["cap"] == "REF"}, reverse=True):
        v = [r for r in ropes if r["cap"] in ("REF", "K1", "SP") and r["rope"] == k]
        print("  ", k, "x", round(v[0]["x"]), "length", v[0]["length"], "gap", round(gapof["REF", k]), "stops", sum(r["stops"] for r in v), "grabs", sum(r["grabs"] for r in v))
    for s in ("K2", "K3", "K4", "N5", "JJ2"):
        print("  ", s, [(r["rope"], round(gapof[s, r["rope"]]) if np.isfinite(gapof[s, r["rope"]]) else None, r["stops"], r["grabs"]) for r in ropes if r["cap"] == s and r["grabs"]])
    # K4: does a stop end on an arrival more often than a random moment of the empty play has one behind it?
    c = L.load("K4")
    pl = c["pl"][::6][:len(c["mobs6"])]
    rope = c["ropeof"][-13]
    f = np.array([max(M.avail(c, j, None), M.avail(c, j, rope) if pl[j] == c["P"]["ROPE"] else 0) for j in range(len(pl))]) > 0
    f = M.bridge(f)
    on = np.append(0, np.diff(f.astype(int))) == 1
    rec = np.array([on[max(0, j - 24):j + 1].any() and not f[max(0, j - 34):max(0, j - 24)].all() for j in range(len(f))])
    W = [r for r in R if r["cap"] == "K4" and C[f"K4#{r['n']}"] == "wait"]
    got = [X[f"K4#{r['n']}"]["age"] for r in W]
    k = sum(0 < g <= 2.5 for g in got)
    base = float(rec[(c["t6"][:len(f)] > 30)].mean())
    rng = np.random.default_rng(2)
    print("\nK4 waits: an arrival in the last 2.5 s before the first key:", k, "of", len(W), "| at a random moment", round(base, 3), "| by chance", round(float((rng.binomial(len(W), base, 100000) >= k).mean()), 4))
    (OUT / "how.json").write_text(json.dumps(dict(rests=H, passes=over), indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
