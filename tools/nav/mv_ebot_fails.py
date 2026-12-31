"""Measurement E (bot), step 4: how the moves fail, rope by rope and case by case (needs mv_ebot_moves.py run first).

Every failed move (not cut) is put in one class, read from the ticks after it:
  flick       travel.py ended it on a node that did not last 0.2 s: we were still flying past a rope / a floor's height
  caught      it ended hanging on ANOTHER rope that did last
  landed      on another floor that did last
  missed      took off and came back to the source floor
  no take-off it never left the ground (a timeout, a replaced pick, a knock); long = 1.5 s or more
Rope grabs: every take-off of a grab, what it held 0.3 s after the first node it reached; the misses in a row at one
rope (the next try within 12 s); the miss share by the distance to the rope at the take-off.
Run: python tools/nav/mv_ebot_fails.py GROUP [cases KIND N]
"""
import collections
import json
import pickle
import random
import sys
from multiprocessing import Pool

import mv_ebot_lib as L
from mv_ebot_lib import HOLD, NODE, ST, T, TR, UP, VX, VY, X, Y, q


def lasting(tk, i, s=0.2):
    """The first node from tick i on that lasts `s` seconds, with the tick it starts at."""
    j = i
    while j < min(i + 250, len(tk)):
        n = tk[j][NODE]
        if n is not None:
            e = j
            while e < len(tk) and tk[e][NODE] == n and tk[e][T] - tk[j][T] < s:
                e += 1
            if e >= len(tk) or tk[e][T] - tk[j][T] >= s:
                return n, j
            j = e
        else:
            j += 1
    return None, j


def one(run):
    R = L.load(run)
    tk = R["ticks"]
    nv = L.nav(R["map"], run)
    fails, grabs, churn = [], [], []
    trs = L.trips(R)
    prev = None
    for tr in trs:
        ms = L.moves(R, tr)
        # the running trip was replaced by another within 0.15 s: did the destination / the walking direction change?
        if prev is not None and tr["i0"] - prev["i1"] <= 4 and prev["end"] == "cut":
            h0 = next((tk[i][HOLD] for i in range(prev["i1"] - 1, prev["i0"] - 1, -1) if tk[i][HOLD]), 0)
            h1 = next((tk[i][HOLD] for i in range(tr["i0"], tr["i1"]) if tk[i][HOLD]), 0)
            churn.append((tr["dst"] != prev["dst"], bool(h0 and h1 and h0 != h1)))
        prev = tr
        for m in ms:
            k = m["link"]
            took = m.get("t_off") is not None
            if not m["ok"] and not m["cut"] and k is not None:
                n, j = lasting(tk, min(m["i1"], len(tk) - 1))
                if m["end_node"] is not None and n != m["end_node"]:
                    c = "flick"
                elif m["end_node"] is None:
                    c = "in the air"
                elif m["end_node"] != m["src"]:
                    c = "caught another rope" if m["end_node"] < 0 else "landed on another floor"
                elif took:
                    c = "missed: back on the source"
                else:
                    c = "no take-off, " + ("1.5 s or more" if m["t1"] - m["t0"] >= 1.5 else "short")
                fails.append({"kind": m["kind"], "class": c, "secs": m["t1"] - m["t0"], "knock": m["knock"],
                              "hurt": m["min_hp_drop"], "run": run, "t0": m["t0"], "t1": m["t1"], "took": took,
                              "link": (k.kind, k.src, k.dst, round(k.lo), round(k.hi), k.dir), "end": m["end_node"],
                              "then": n, "matched": m["matched"], "good_anyway": n == k.dst,
                              "notice": None if m.get("t_land") is None else m["t1"] - m["t_land"]})
            if m["kind"] == "grab" and took and k is not None:
                n, j = lasting(tk, m["i_off"])
                rx = nv.rope(k.dst).x
                grabs.append({"run": run, "t": m["t_off"], "rope": k.dst, "dx": (rx - m["x_off"]) * (k.dir or 1),
                              "vx": abs(m["vx_go"]), "dir": k.dir, "got": "rope" if n == k.dst else "none" if n is None
                              else "other rope" if n < 0 else "floor", "t_end": tk[min(j, len(tk) - 1)][T], "src": k.src,
                              "hurt": L._hurt(tk, m["i_off"], min(j, len(tk) - 1)), "last_floor": n == k.src,
                              "rise": m["y_off"] - nv.rope(k.dst).bottom})
    return {"run": run, "map": R["map"], "fails": fails, "grabs": grabs, "churn": churn}


def case(run, t0, t1):
    tk = L.load(run)["ticks"]
    step = max(1, round(0.12 / 0.042)) if len(tk) < 2 or tk[1][T] - tk[0][T] > .03 else 7
    sel = [k for k in tk if t0 - 0.1 <= k[T] <= t1 + 0.6]
    for k in sel[::step]:
        print(f"    {k[T]:8.2f} x {k[X]:7.0f} y {k[Y]:6.0f} v {k[VX]:5.0f} {k[VY]:5.0f} {k[ST]} {str(k[NODE]):>5} hold {k[HOLD]:2d}"
              f" up {int(k[UP])} {k[TR]}")


def main():
    grp = sys.argv[1]
    f = L.OUT / f"fails_{grp}.pkl"
    if len(sys.argv) > 2 and f.exists():
        rs = pickle.loads(f.read_bytes())
        kind, n = sys.argv[3], int(sys.argv[4])
        v = [x for r in rs for x in r["fails"] if x["kind"] == kind and (len(sys.argv) < 6 or sys.argv[5] in x["class"])]
        random.Random(3).shuffle(v)
        for x in v[:n]:
            print(x["run"], x["class"], x["link"], "end", x["end"], "then", x["then"], f"{x['secs']:.2f}s knock {x['knock']} hurt {x['hurt']}")
            case(x["run"], x["t0"] if x["secs"] < 2.5 else x["t1"] - 2.5, x["t1"])
        return
    with Pool(8) as p:
        rs = list(p.imap_unordered(one, L.runs(grp)))
    f.write_bytes(pickle.dumps(rs))
    out = {}
    by = collections.defaultdict(list)
    for r in rs:
        for x in r["fails"]:
            by[x["kind"]].append(x)
    for kind, v in sorted(by.items()):
        out[kind] = {"failed": len(v), "class": dict(collections.Counter(x["class"] for x in v)),
                     "ended on the wanted node anyway": sum(x["good_anyway"] for x in v),
                     "knocked or hurt": sum(bool(x["knock"] or x["hurt"]) for x in v),
                     "secs by class": {c: q([x["secs"] for x in v if x["class"] == c]) for c in {x["class"] for x in v}},
                     "from the landing to the next move": q([x["notice"] for x in v if x["notice"] is not None])}
        print(kind, json.dumps(out[kind]))
    g = [x for r in rs for x in r["grabs"]]
    out["grabs"] = {"take-offs": len(g), "got": dict(collections.Counter(x["got"] for x in g)),
                    "miss_share": round(sum(x["got"] in ("floor", "none") for x in g) / max(len(g), 1), 3)}
    bins = collections.defaultdict(list)
    for x in g:
        if x["dir"]:
            bins[int(x["dx"] // 10) * 10].append(x["got"] != "rope")
    out["grabs"]["not caught by the distance at the take-off (px)"] = {b: [len(v), round(sum(v) / len(v), 3)] for b, v in sorted(bins.items())}
    bins = collections.defaultdict(list)
    for x in g:
        bins["hurt" if x["hurt"] else "not hurt"].append(x["got"] != "rope")
    out["grabs"]["not caught, HP lost in the air or not"] = {b: [len(v), round(sum(v) / len(v), 3)] for b, v in bins.items()}
    ropes = collections.defaultdict(list)
    for r in rs:
        for x in r["grabs"]:
            ropes[(r["map"], x["src"], x["rope"], x["dir"])].append(x["got"] != "rope")
    out["grabs"]["worst ropes (n >= 15)"] = [[k, len(v), round(sum(v) / len(v), 2)] for k, v in
                                            sorted(ropes.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])) if len(v) >= 15][:12]
    streak = collections.Counter()
    ex = []
    for r in rs:
        i, gg = 0, r["grabs"]
        while i < len(gg):
            n, j = 0, i
            while j < len(gg) and gg[j]["rope"] == gg[i]["rope"] and gg[j]["got"] in ("floor", "none") and \
                    (j == i or gg[j]["t"] - gg[j - 1]["t"] < 12):
                n, j = n + 1, j + 1
            if n:
                streak[n] += 1
                if n >= 2:
                    ex.append((r["run"], round(gg[i]["t"], 1), gg[i]["src"], gg[i]["rope"], n))
                i = j
            else:
                i += 1
    out["grabs"]["misses in a row at one rope"] = dict(sorted(streak.items()))
    out["grabs"]["examples of 2+"] = sorted(ex, key=lambda e: -e[4])[:15]
    c = [x for r in rs for x in r["churn"]]
    out["a running trip replaced at once"] = {"n": len(c), "to another platform": sum(a for a, _ in c),
                                              "walk key reversed by it": sum(b for _, b in c)}
    for k in ("grabs", "a running trip replaced at once"):
        for a, b in out[k].items():
            print(k, "|", a, b)
    (L.OUT / f"fails_{grp}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
