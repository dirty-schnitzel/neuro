"""Movement plan, measurement A2: the main numbers on PART of a map's floors (a floor where our place or the mobs are badly read
left out), and split by the mob's kind.

    python tools/brain/mv_a2_subset.py K3 --without 60       # -> A2/subset_<cap>.json, prints: all floors | without | only those
    python tools/brain/mv_a2_subset.py K1 --without 244

A frame belongs to the floor stood on last (a trip to the floor it left). A journey, a visit belongs to the part when both its ends
(its floor) do. Bounds: the saved seconds of the part against the part's own play time.
By kind (the kind = the killed mob's EXP): where its last cast was made, the mob on another floor (only where the victim was found).
A cast's kind = the mob the tracker saw hit by us 0.15-1.25 s after the key (step-5 events; the nearest to 0.65 s), `none` = no hit seen.
"""
import argparse
import bisect
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mv_a2_lib import I, OUT, load, q, qs  # noqa: E402
from mv_a_budget import GROUPS, journeys  # noqa: E402


def part(a, inn, full):
    """inn(floor) -> is it in the part"""
    fl = {f: inn(f) for f in set(a.floor.tolist())}
    F = np.array([fl[f] for f in a.floor.tolist()])
    dt, nr = a.dt, (a.cl != "rest") & F
    act = float(dt[nr].sum())
    r = dict(play_s=round(act), pct_of_play=round(100 * act / float(dt[a.cl != "rest"].sum()), 1))
    r["groups"] = {g: round(100 * float(dt[nr & np.isin(a.cl, c)].sum()) / act, 1) for g, c in GROUPS.items() if g != "rests"}
    r["wait0"], r["wait1"] = (round(100 * float(dt[nr & (a.cl == c)].sum()) / act, 1) for c in ("wait0", "wait1"))
    K = [k for k in a.kills if (fl[a.casts[k["cast"]]["floor"]] if k["cast"] is not None else F[a.ix(k["t"])])]
    r["kills"], r["kills_min"], r["exp_h"] = len(K), round(len(K) / act * 60, 1), round(sum(k["exp"] for k in K) / act * 3600)
    C = [c for c in a.casts if fl[c["floor"]]]
    r["casts_min"], r["casts_in_air"] = round(len(C) / act * 60, 1), round(100 * float(np.mean([a.pl[c["i"]] == a.cp.AIR for c in C])), 1)
    v = [k for k in K if k["vic"]]
    r["victim_found"] = round(100 * len(v) / max(1, len(K)), 1)
    r["another_floor"] = round(100 * float(np.mean([not k["vic"][3] for k in v])), 1)
    r["kills_in_a_trip"] = round(100 * float(np.mean([k["cast"] is not None and a.cl[a.casts[k["cast"]]["i"]] == "trip+" for k in K])), 1)
    X = [x for x in a.X if fl[x["a"]]]
    r["changes_min"] = round(len(X) / act * 60, 1)
    S = [(i, s) for i, s in enumerate(a.S) if fl[s["node"]]]
    st = [s["ia"] for s in a.S]
    kn = collections.Counter(bisect.bisect_right(st, a.ix(a.casts[k["cast"]]["start"])) - 1 for k in K if k["cast"] is not None)
    kv = [kn[i] for i, _ in S]
    r["visits"], r["kills_a_visit"], r["visits_none"] = len(S), round(float(np.mean(kv)), 2), round(100 * float(np.mean(np.array(kv) == 0)), 1)
    r["stay"] = q([s["tb"] - s["ta"] - sum(max(0, min(y, s["tb"]) - max(x, s["ta"])) for x, y, _ in a.rests) for _, s in S])
    J = [j for j in journeys(a, (a.t0, a.t1 + 1)) if not j["rest"] and (full or fl[j["a"]] and fl[j["b"]])]
    if J and not full:
        i0 = [(a.ix(j["t"]), a.ix(j["t"] + j["s"])) for j in J]
        J = [j for j, (x, y) in zip(J, i0) if F[x:y].all()]
    r["journey"] = q([j["s"] for j in J])
    r["journey_pct"] = round(100 * sum(j["s"] for j in J) / act, 1)
    one = [j["s"] for j in J if j["hops"] == 1]
    r["journey_one"] = q(one)
    bound = lambda s: round(100 * (act / (act - s) - 1), 1)  # noqa: E731
    if len(one) >= 10:
        r["bound journeys p25 of one"] = bound(sum(max(0, j["s"] - np.percentile(one, 25)) for j in J))
        r["bound where"] = bound(sum(max(0, j["s"] - np.median(one)) for j in J))
    idle = nr & (a.M["shoot"] > 0) & ~a.cyc & (a.pl == a.cp.STAND) & np.isin(a.cl, ("approach", "runup", "pass", "wait1", "search"))
    d = np.diff(np.concatenate([[0], idle.astype(int), [0]]))
    cs = np.concatenate([[0], np.cumsum(dt)])
    r["bound no delay"] = bound(sum(max(0.0, cs[y] - cs[x] - 0.15) for x, y in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1))))
    r["place missing"] = round(100 * float(np.isnan(a.cp.me[F, 0]).mean()), 1)
    r["nothing shootable"] = round(100 * float(dt[nr & (a.M["shoot"] == 0)].sum()) / act, 1)
    lv = a.M["live"]
    r["live mobs mean"] = round(float(lv[nr].mean()), 2)
    ar = []
    fc = {}
    for c in a.casts:
        fc.setdefault(bisect.bisect_right(st, a.ix(c["start"])) - 1, c)
    for i, s in S:
        if i and i in fc and not (a.cl[s["ia"]:a.ix(fc[i]["start"]) + 1] == "rest").any():
            ar.append(max(0.0, fc[i]["start"] - s["ta"]))
    r["arrive_first_cast"] = q(ar)
    return r


def kinds(a):
    r = {}
    st = [s["ia"] for s in a.S]
    for e in [k for k, n in collections.Counter(int(k["exp"]) for k in a.kills).items() if n >= 15]:
        K = [k for k in a.kills if int(k["exp"]) == e and k["cast"] is not None]
        v = [k for k in K if k["vic"]]
        r[e] = dict(kills=len(K), another_floor=round(100 * float(np.mean([not k["vic"][3] for k in v])), 1), victims=len(v),
                    another_floor_raised_only=None,
                    last_cast_in_a_trip=round(100 * float(np.mean([a.cl[a.casts[k["cast"]]["i"]] == "trip+" for k in K])), 1),
                    last_cast_in_air=round(100 * float(np.mean([a.pl[a.casts[k["cast"]]["i"]] == a.cp.AIR for k in K])), 1),
                    distance=q([k["vic"][1] for k in v], 0))
    ef = I.STEP / "step5" / f"{a.cp.cap.replace('#', '_')}_events_i0.pkl"
    if ef.exists():
        import oldpickle
        ev = sorted((e["t"], e.get("kind"), e["id"]) for e in oldpickle.loads(ef.read_bytes())["events"] if e["ev"] == "mob_hit" and e.get("by") == "us")
        t = [e[0] for e in ev]
        cc = collections.defaultdict(lambda: dict(casts=0, shoot_s=0.0, air=0, trip=0))
        for c in a.casts:
            z = ev[bisect.bisect_left(t, c["t"] + .15):bisect.bisect_right(t, c["t"] + 1.25)]
            k = str(min(z, key=lambda e: abs(e[0] - c["t"] - .65))[1]) if z else "none"
            c["kind"] = k
            cc[k]["casts"] += 1
            cc[k]["shoot_s"] += c["end"] - c["start"]
            cc[k]["air"] += a.pl[c["i"]] == a.cp.AIR
            cc[k]["trip"] += a.cl[c["i"]] == "trip+"
        r["casts"] = {k: dict(casts=v["casts"], cycle_s=round(v["shoot_s"], 1), in_air=round(100 * v["air"] / v["casts"], 1),
                              in_trip=round(100 * v["trip"] / v["casts"], 1)) for k, v in cc.items()}
        # the gap between two casts one after another at one mob, on one stay
        g = collections.defaultdict(list)
        for x, y in zip(a.casts, a.casts[1:]):
            if y["t"] - x["t"] < 3:
                g["same mob's next blow" if x["kind"] == y["kind"] == "29" and x["exp"] == 0 else "after a kill" if x["exp"] else "other"].append(y["start"] - x["end"])
        r["swing's end -> the next cast's start, casts under 3 s apart"] = {k: q(v) for k, v in g.items()}
    return r


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("cap"), p.add_argument("--without", type=int, nargs="+", default=[])
    o = p.parse_args()
    a = load(o.cap)
    w = {a.rep.get(f, f) for f in o.without}                # a joined ground goes by its smallest node
    R = {"all": part(a, lambda f: True, True), "without": part(a, lambda f: f not in w, False), "only": part(a, lambda f: f in w, False)}
    R["kinds"], R["merged"], R["plain_casts"] = kinds(a), a.merged, len(a.plain)
    (OUT / f"subset_{o.cap}.json").write_text(json.dumps(R, indent=1, default=lambda z: z.item() if hasattr(z, "item") else str(z)), encoding="utf-8")
    print(o.cap, "without", sorted(w), "merged", a.merged, "plain casts", len(a.plain), "kills with no cast", sum(k["cast"] is None for k in a.kills))
    for k in R["all"]:
        if k == "groups":
            for g in R["all"][k]:
                print(f"  {g:42s} " + " | ".join(f"{R[c][k][g]:>7}" for c in ("all", "without", "only")))
        else:
            print(f"  {k:42s} " + " | ".join(qs(R[c][k]) if isinstance(R[c].get(k), dict) else str(R[c].get(k)) for c in ("all", "without", "only")))
    for k, v in R["kinds"].items():
        print("  kind", k, json.dumps(v, default=lambda z: z.item() if hasattr(z, "item") else str(z)))


if __name__ == "__main__":
    main()
