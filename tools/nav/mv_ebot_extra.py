"""Measurement E (bot), step 5 (after mv_ebot_moves.py and mv_ebot_fails.py): what the first tables left open.

  chains    trips joined into JOURNEYS: consecutive trips with no fight and no gap (0.25 s) between = the player's view.
            Seconds, times the goal was changed, share of ground time the bot stood still, direction changes.
  still     inside journeys: every stretch on the ground with |vx| < 15 px/s for 0.15 s+ and no swing: how long
  freeze    no movement (4 px) for 1.5 s+ while a trip runs: how many, where, which move, how long
  roam      after a roam arrival / an empty map: how long it stood (IDLE)
  dead link links tried 10+ times that never worked
  leg       walking legs before a jump / a drop / a grab: px walked, take-off speed
  hop       hops on a level floor that no link asked for (the ground left upwards, back on the same floor), a minute
            of walking, split by a knock (HP lost, or thrown against the walk) or not
  rounds    the time per move kind that failed: seconds from the start of the first failed try to the end of the first
            good move after it (what a failure costs)
Run: python tools/nav/mv_ebot_extra.py GROUP     -> <OUT>/extra_<group>.json
"""
import collections
import json
import pickle
import sys
from multiprocessing import Pool

import mv_ebot_lib as L
from mv_ebot_lib import HOLD, MODE, NODE, ST, SWING, T, TR, VX, X, Y, q


def one(run):
    R = L.load(run)
    tk = R["ticks"]
    N = len(tk)
    o = collections.defaultdict(list)
    trs = L.trips(R)
    j = 0
    while j < len(trs):
        a = j
        while j + 1 < len(trs) and trs[j + 1]["i0"] < N and tk[trs[j + 1]["i0"]][T] - tk[min(trs[j]["i1"], N) - 1][T] <= 0.25 \
                and not any(tk[i][MODE] == "LOCAL" for i in range(trs[j]["i1"], trs[j + 1]["i0"])):
            j += 1
        i0, i1 = trs[a]["i0"], min(trs[j]["i1"], N - 1)
        hs = [tk[i][HOLD] for i in range(i0, i1) if tk[i][HOLD]]
        dsts = [trs[i]["dst"] for i in range(a, j + 1)]
        secs = tk[i1][T] - tk[i0][T]
        rev_goal = 0
        for b in range(a, j):
            h0 = next((tk[i][HOLD] for i in range(trs[b]["i1"] - 1, trs[b]["i0"] - 1, -1) if tk[i][HOLD]), 0)
            h1 = next((tk[i][HOLD] for i in range(trs[b + 1]["i0"], trs[b + 1]["i1"]) if tk[i][HOLD]), 0)
            rev_goal += bool(h0 and h1 and h0 != h1)
        o["journey"].append({"secs": secs, "trips": j - a + 1, "platform_changes": sum(x != y for x, y in zip(dsts, dsts[1:])),
                             "flips": sum(x != y for x, y in zip(hs, hs[1:])), "rev_goal": rev_goal})
        # standing still on the ground inside the journey
        s = None
        for i in range(i0, i1 + 1):
            still = tk[i][ST] == "g" and abs(tk[i][VX]) < 15 and i < i1
            if still and s is None:
                s = i
            if not still and s is not None:
                d = tk[i][T] - tk[s][T]
                if d >= 0.15:
                    p = tk[i - 1][TR]
                    o["still"].append({"s": d, "start": s <= i0 + 2, "move": p and p[1], "phase": p and p[2],
                                       "swing": any(tk[v][SWING] for v in range(max(s - 12, 0), i))})
                s = None
        # freezes
        s = i0
        for i in range(i0, i1 + 1):
            if abs(tk[i][X] - tk[s][X]) > 4 or abs(tk[i][Y] - tk[s][Y]) > 4 or i == i1:
                if tk[i][T] - tk[s][T] >= 1.5:
                    v = tk[max(i - 1, s)]
                    n = v[NODE]
                    at = "air" if v[ST] == "a" else "rope" if v[ST] == "r" else "ground"
                    end = ""
                    if at == "ground":
                        p = L.nav(R["map"], run).platforms.get(n)
                        end = " at its end" if p and min(abs(v[X] - p.left), abs(v[X] - p.right)) <= 20 else ""
                        if p and any(abs(r.x - v[X]) <= 16 and min(abs(r.top - v[Y]), abs(r.bottom - v[Y])) <= 25
                                     for r in L.nav(R["map"], run).ropes):
                            end += " beside a rope's end"
                    if at == "rope":
                        r = L.nav(R["map"], run).rope(n)
                        end = " top" if v[Y] - r.top <= 25 else " bottom" if r.bottom - v[Y] <= 25 else " middle"
                    o["freeze"].append({"s": tk[i][T] - tk[s][T], "where": at + end, "move": v[TR] and v[TR][1],
                                        "phase": v[TR] and v[TR][2], "t": tk[s][T], "run": run, "x": v[X], "y": v[Y]})
                s = i
        j += 1
    # idle stretches
    s = None
    for i, k in enumerate(tk):
        if k[MODE] == "IDLE" and s is None:
            s = i
        if k[MODE] != "IDLE" and s is not None:
            o["idle"].append(tk[i][T] - tk[s][T])
            s = None
    # hops nobody asked for, while walking on a floor (any mode), and back on the same floor
    i = 1
    walk = 0.0
    while i < N:
        if tk[i][ST] == "g" and tk[i][HOLD]:
            walk += min(tk[i][T] - tk[i - 1][T], 0.2)
        ph = tk[i][TR][2] if tk[i][TR] else None
        if tk[i][ST] == "a" and tk[i - 1][ST] == "g" and ph not in ("air", "crouch"):
            e = next((v for v in range(i, min(i + 60, N)) if tk[v][ST] != "a"), None)
            if e and tk[e][NODE] == tk[i - 1][NODE] and tk[e][T] - tk[i][T] > 0.12:
                rise = tk[i - 1][Y] - min(tk[v][Y] for v in range(i, e))
                hurt = L._hurt(tk, max(i - 4, 0), min(e + 8, N - 1)) > 0
                dx = tk[e][X] - tk[i - 1][X]
                h = tk[i - 1][HOLD]
                o["hop"].append({"rise": rise, "hurt": hurt, "along": bool(h and dx * h > 30), "walking": bool(h),
                                 "trip": tk[i][TR] is not None, "t": tk[i][T], "run": run})
                i = e
        i += 1
    o["walk_s"] = walk
    # what a failure costs
    for tr in trs:
        ms = L.moves(R, tr)
        bad = None
        for m in ms:
            if not m["ok"] and not m["cut"] and bad is None:
                bad = m
            elif m["ok"] and bad is not None:
                o["cost"].append((bad["kind"], bad["t1"] - bad["t0"], m["t1"] - bad["t0"]))
                bad = None
        for m in ms:
            if m["link"] and m.get("x_off") is not None and m["ok"] and m["i0"] > tr["i0"]:
                o["leg"].append((m["kind"], abs(m["x_off"] - m["x0"]), abs(m.get("vx_go") or 0)))
    return run, R["map"], dict(o)


def main():
    grp = sys.argv[1]
    with Pool(8) as p:
        rs = list(p.imap_unordered(one, L.runs(grp)))
    al = lambda k: [x for _, _, o in rs for x in o.get(k, [])]  # noqa: E731
    out = {}
    J = al("journey")
    out["journeys"] = {"n": len(J), "secs": q([x["secs"] for x in J]), "trips in one": q([x["trips"] for x in J], 0),
                       "goal platform changed on the way": round(sum(x["platform_changes"] > 0 for x in J) / len(J), 3),
                       "goal platform changes": q([x["platform_changes"] for x in J], 0),
                       "with a reversal from a new goal": round(sum(x["rev_goal"] > 0 for x in J) / len(J), 3),
                       "reversals": sum(x["flips"] for x in J), "of them by a new goal": sum(x["rev_goal"] for x in J),
                       "journeys of 3 s+": {"n": sum(x["secs"] >= 3 for x in J),
                                            "platform changed": round(sum(x["secs"] >= 3 and x["platform_changes"] > 0 for x in J)
                                                                      / max(1, sum(x["secs"] >= 3 for x in J)), 3),
                                            "reversals": q([x["flips"] for x in J if x["secs"] >= 3], 0)}}
    S = al("still")
    tot = sum(x["secs"] for x in J)
    out["still"] = {"minutes of journeys": round(tot / 60, 1),
                    "at the start": q([x["s"] for x in S if x["start"]]),
                    "at the start, share of journeys": round(sum(x["start"] for x in S) / len(J), 3),
                    "inside, no swing": q([x["s"] for x in S if not x["start"] and not x["swing"]]),
                    "inside per journey minute": round(sum(not x["start"] for x in S) / (tot / 60), 2),
                    "inside, seconds share": round(sum(x["s"] for x in S if not x["start"]) / tot, 4),
                    "inside, by move and phase": dict(collections.Counter(f"{x['move']} {x['phase']}" for x in S
                                                                         if not x["start"]).most_common(12))}
    F = al("freeze")
    out["freeze"] = {"n": len(F), "secs": q([x["s"] for x in F]), "total_s": round(sum(x["s"] for x in F), 1),
                     "where": dict(collections.Counter(x["where"] for x in F).most_common()),
                     "move": dict(collections.Counter(f"{x['move']} {x['phase']}" for x in F).most_common(12)),
                     "longest": sorted(F, key=lambda x: -x["s"])[:12]}
    out["idle"] = q(al("idle"))
    H = al("hop")
    w = sum(o.get("walk_s", 0) for _, _, o in rs) / 60
    out["hops"] = {"walking minutes": round(w, 1), "n": len(H), "hurt": sum(x["hurt"] for x in H),
                   "not hurt": sum(not x["hurt"] for x in H),
                   "rise not hurt": q([x["rise"] for x in H if not x["hurt"]], 0),
                   "rise 50 px+, 30 px+ along the walk key, not hurt (looks like a travelling jump)":
                   sum(x["rise"] >= 50 and x["along"] and not x["hurt"] for x in H),
                   "examples": [x for x in H if x["rise"] >= 50 and x["along"] and not x["hurt"]][:8]}
    C = collections.defaultdict(list)
    for k, a, b in al("cost"):
        C[k].append((a, b))
    out["a failure costs"] = {k: {"the failed move": q([a for a, _ in v]), "to the first good move after": q([b for _, b in v])}
                              for k, v in C.items()}
    G = collections.defaultdict(list)
    for k, a, b in al("leg"):
        G[k].append((a, b))
    out["leg before the take-off, not a trip's first move"] = {k: {"px": q([a for a, _ in v], 0), "vx": q([b for _, b in v], 0)}
                                                              for k, v in G.items()}
    rows = pickle.loads((L.OUT / f"rows_{grp}.pkl").read_bytes())
    D = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        for m in r["moves"]:
            if m["link"] and not m["cut"] and (m["t_off"] is not None or m["kind"] in ("descend", "exit")):
                D[(r["map"],) + tuple(m["link"][:3]) + (m["link"][5],) + tuple(m["link"][3:5])][0] += 1
                D[(r["map"],) + tuple(m["link"][:3]) + (m["link"][5],) + tuple(m["link"][3:5])][1] += m["ok"]
    out["links tried 10+ times, under 50 %"] = [[k, n, ok] for k, (n, ok) in sorted(D.items(), key=lambda kv: kv[1][1] / kv[1][0])
                                                if n >= 10 and ok / n < 0.5]
    out["links tried 10+ times"] = sum(1 for n, ok in D.values() if n >= 10)
    (L.OUT / f"extra_{grp}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    for k, v in out.items():
        print("##", k)
        if isinstance(v, dict):
            for a, b in v.items():
                print("  ", a, b)
        elif isinstance(v, list):
            for a in v:
                print("  ", a)
        else:
            print("  ", v)


if __name__ == "__main__":
    main()
