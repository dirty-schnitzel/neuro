"""Measurement E (bot), step 6: why the rope grabs miss, and four mechanisms seen in the printed cases (after
mv_ebot_fails.py).

  grab classes (a take-off that did not end on the wanted rope), first match wins:
    dead link       a link that never worked in 10+ tries over the group (mv_ebot_extra.py's list, recomputed here)
    knocked in the air   the sideways speed turned round or HP was lost before the landing (a mob's touch, MISS too)
    late take-off   less than 20 px before the rope, or past it
    early take-off  more than 70 px before it
    in range        none of these
  false place     a move ended by a place read in flight that did not last 0.2 s (the class "flick")
  fall asleep     a Fall that went to its "air" phase while standing: no key until the timeout
  stuck at top    an Exit holding `up` for 1.5 s+ without leaving the rope
  flight          the sideways speed and seconds of clean running jumps that landed level (+-10 px)
Run: python tools/nav/mv_ebot_ropes.py GROUP       -> <OUT>/ropes_<group>.json
"""
import collections
import json
import pickle
import sys
from multiprocessing import Pool

import mv_ebot_lib as L
from mv_ebot_lib import NODE, ST, T, X, Y, q


def one(run):
    R = L.load(run)
    tk = R["ticks"]
    nv = L.nav(R["map"], run)
    o = {"grab": [], "fall": [], "exit": [], "fly": [], "min": 0.0}
    o["min"] = sum(min(b[T] - a[T], .5) for a, b in zip(tk, tk[1:]) if b[T] > a[T]) / 60
    import mv_ebot_fails as F
    for tr in L.trips(R):
        for m in L.moves(R, tr):
            k = m["link"]
            if k is None:
                continue
            if m["kind"] == "grab" and m.get("t_off") is not None and k.dir:
                n, j = F.lasting(tk, m["i_off"])
                seg = tk[m["i_off"]:j + 1]
                back = max((-(b[X] - a[X]) * k.dir for a, b in zip(seg, seg[2:])), default=0)
                rx = nv.rope(k.dst).x
                # until the body reaches the rope: a catch pulls x to the rope, that is no knock
                o["grab"].append({"link": (R["map"], k.src, k.dst, k.dir), "ok": n == k.dst, "t": m["t_off"],
                                  "dx": (rx - m["x_off"]) * k.dir, "back": back > 6, "hurt": L._hurt(tk, m["i_off"], min(j, len(tk) - 1)) > 0,
                                  "start": (rx - m["x0"]) * k.dir, "vx": abs(m["vx_go"]), "run": run,
                                  "peak": m["y_off"] - min([s[Y] for s in seg] or [m["y_off"]])})
            if m["kind"] == "fall":
                stand = sum(tk[i][T] - tk[i - 1][T] for i in range(m["i0"] + 1, min(m["i1"], len(tk)))
                            if tk[i][8 + 3][2] == "air" and tk[i][ST] == "g")
                o["fall"].append((stand, m["ok"], m["cut"]))
            if m["kind"] == "exit":
                o["exit"].append((m["t1"] - m["t0"], m["ok"], m["cut"], tk[m["i0"]][Y] - k.lo))
            if m["kind"] == "jump" and k.dir and m["ok"] and m.get("t_land") and not m["knock"] and not m["min_hp_drop"] \
                    and abs(m["y_land"] - m["y_off"]) <= 10 and abs(m["vx_go"]) > 120:
                o["fly"].append((abs(m["x_land"] - m["x_off"]), m["t_land"] - m["t_off"], tk[1][T] - tk[0][T]))
    return run, o


def main():
    grp = sys.argv[1]
    with Pool(8) as p:
        rs = list(p.imap_unordered(one, L.runs(grp)))
    g = [x for _, o in rs for x in o["grab"]]
    by = collections.defaultdict(list)
    for x in g:
        by[x["link"]].append(x["ok"])
    dead = {k for k, v in by.items() if len(v) >= 10 and sum(v) == 0}
    c, ex = collections.Counter(), collections.defaultdict(list)
    st = collections.defaultdict(list)
    for x in g:
        if x["ok"]:
            continue
        w = ("dead link" if x["link"] in dead else "knocked in the air" if x["back"] or x["hurt"] else
             "late take-off" if x["dx"] < 20 else "early take-off" if x["dx"] > 70 else "in range")
        c[w] += 1
        st[w].append(x["start"])
        ex[w].append((x["run"], round(x["t"], 2), x["link"], round(x["dx"]), round(x["vx"])))
    late = [x for x in g if x["dx"] < 20 and x["link"] not in dead]
    mins = sum(o["min"] for _, o in rs)
    # the time from one miss to the next in play
    gaps = []
    for _, o in rs:
        t = [x["t"] for x in o["grab"] if not x["ok"]]
        gaps += [b - a for a, b in zip(t, t[1:])]
    F = [x for _, o in rs for x in o["fall"]]
    E = [x for _, o in rs for x in o["exit"]]
    fly = [x for _, o in rs for x in o["fly"]]
    fails = pickle.loads((L.OUT / f"fails_{grp}.pkl").read_bytes())
    fk = collections.Counter(x["class"] for r in fails for x in r["fails"])
    out = {"minutes": round(mins, 1), "running grabs": len(g), "not caught": sum(not x["ok"] for x in g),
           "not caught a minute of play": round(sum(not x["ok"] for x in g) / mins, 2), "classes": dict(c),
           "seconds between two misses": q(gaps, 1), "next miss within 15 s": round(sum(v < 15 for v in gaps) / max(1, len(gaps)), 3),
           "distance to the rope at the START of the move, by class": {k: q(v, 0) for k, v in st.items()},
           "miss share by the distance at the start of the move": {
               n: [len(v), round(sum(not x["ok"] for x in v) / max(1, len(v)), 3)] for n, v in
               ((f"{a}..{b}", [x for x in g if a <= x["start"] < b and x["link"] not in dead])
                for a, b in ((-400, 0), (0, 30), (30, 60), (60, 90), (90, 150), (150, 2000)))},
           "take-offs under 20 px": [len(late), sum(x["ok"] for x in late)],
           "examples": {k: v[:6] for k, v in ex.items()},
           "failed moves by class, all kinds": dict(fk),
           "falls": len(F), "falls that stood 0.5 s+ in the air phase": sum(s >= .5 for s, *_ in F),
           "seconds they stood": q([s for s, *_ in F if s >= .5]),
           "exits": len(E), "exits of 1.5 s+ that failed": sum(s >= 1.5 and not ok and not cut for s, ok, cut, _ in E),
           "their height over the rope's top at the start": q([d for s, ok, cut, d in E if s >= 1.5 and not ok and not cut], 0),
           "level running jumps: px": q([a for a, *_ in fly], 0), "level running jumps: s": q([b for _, b, _ in fly]),
           "level running jumps: px/s": q([a / b for a, b, _ in fly if b > 0.3], 0)}
    (L.OUT / f"ropes_{grp}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    for k, v in out.items():
        print(k, "|", v)


if __name__ == "__main__":
    main()
