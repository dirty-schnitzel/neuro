"""Movement plan, measurement E (user): what the tables of mv_e_moves.py do not say. Reads E/moves.json (run it first).

    python tools/nav/mv_e_more.py       # -> E/more.json
1. flowing or stopped at the commitment (share of the walk speed), per kind; 2. the take-off's spread per link, rope and
side; 3. the trip from the last throw split into walked path / the move itself / the rest (the swing, waits); 4. Haste
against none on the same link; 5. every hop on one floor: with a throw, a mob in reach, moving or in place; 6. when
`up` goes down in a jump at a rope, and walk keys let go before the landing.
"""
import collections
import json

import numpy as np

from mv_e_lib import CAPS, OUT, L, load

q, qs = L.q, L.qs
R = json.loads((OUT / "E" / "moves.json").read_text(encoding="utf-8"))
res = {}


def p(name, v, nd=3):
    res[name] = q(v, nd)
    print(f"  {name}: {qs(res[name])}".replace("np.float64", ""))


print("1 FLOW: share of the walk speed at the commitment")
for k, v in sorted({r["group"]: 0 for r in R}.items()):
    w = [r for r in R if r["group"] == k and r["rest"] < 2]
    if len(w) < 10:
        continue
    vx = np.array([r["vx"] for r in w])
    res[f"flow {k}"] = e = dict(n=len(w), running=float((vx >= .8).mean()), slowed=float(((vx < .8) & (vx >= .2)).mean()),
                                standing=float((vx < .2).mean()), after_le_50ms=float(np.mean([r["after"] <= .05 for r in w])),
                                still_01=float(np.mean([r["still"] >= .1 for r in w])))
    print(" ", k, {a: round(b, 2) for a, b in e.items()})

print("2 TAKE-OFF spread per link, first rope and side (n >= 6)")
by = collections.defaultdict(list)
for r in R:
    if r["group"].startswith("rope_up") and r.get("to_rope") is not None and 0 < r["to_rope"] <= 140 and r["kind"].startswith("rope:jump"):
        by[(r["src"], r["ropes"][0], r["dir"])].append(r["to_rope"])
v = {k: w for k, w in by.items() if len(w) >= 6}
for k, w in sorted(v.items(), key=lambda z: -len(z[1]))[:14]:
    print("  floor", k[0], "rope", k[1], "dir", k[2], "n", len(w), "px before the rope", qs(q(w, 0)).replace("np.float64", ""), "sd", round(np.std(w), 1))
p("rope take-off sd over links", [np.std(w) for w in v.values()], 1)
allr = [x for w in by.values() for x in w]
p("rope take-off px, all", allr, 0)
p("rope take-off in hops", [r["to_rope"] / (92.5 if r["haste"] else 84.5) for r in R if r["group"].startswith("rope_up") and
                             r["kind"].startswith("rope:jump") and 0 < r.get("to_rope", 0) <= 140], 2)
by = collections.defaultdict(list)
for r in R:
    if r["group"] in ("jump_off", "jump_across") and r["to_end"] < 150:
        by[(r["src"], r["dst"], r["dir"])].append(r["to_end"])
for k, w in sorted(by.items(), key=lambda z: -len(z[1]))[:8]:
    print("  jump off", k, "n", len(w), "px before the end", qs(q(w, 0)).replace("np.float64", ""), "sd", round(np.std(w), 1))
p("jump off / across: px before the floor's end", [r["to_end"] for r in R if r["group"] in ("jump_off", "jump_across") and r["to_end"] < 150], 0)
xs = collections.defaultdict(list)
for r in R:
    if r["group"] == "jump_up":
        xs[(r["src"], r["dst"], r["dir"])].append(r["x0"])
p("jump_up: sd of x per link and side", [np.std(w) for w in xs.values() if len(w) >= 6], 1)

print("3 THE TRIP from the last throw's key-down, no rest, no other visit: seconds")
paths = {}
for s in CAPS:
    u = load(s)
    cum = np.r_[0, np.cumsum(np.abs(np.diff(u.x)))]
    for r in R:
        if r["cap"] == s and r["trip_cast"] is not None and r["trip_cast_rest"] < 2:
            i = u.at(u.T[r["b"]] - r["trip_cast"])
            r["path"] = float(cum[r["a"]] - cum[i])
            r["wv"] = u.walk_v(u.T[r["a"]])
for k in ("ALL", "drop", "fall", "jump_up", "jump_off", "rope_up", "rope_up_off", "rope_down"):
    w = [r for r in R if "path" in r and (k == "ALL" or r["group"] == k)]
    if not w:
        continue
    tot = sum(r["trip_cast"] for r in w)
    walk = sum(r["path"] / r["wv"] for r in w)
    straight = sum(r["trip_cast_px"] / r["wv"] for r in w)
    mv = sum(r["secs"] for r in w)
    print(f"  {k}: n {len(w)}, mean {tot / len(w):.2f} s = the move {mv / len(w):.2f} + the path walked at full speed "
          f"{walk / len(w):.2f} (straight {straight / len(w):.2f}) + the rest {(tot - walk - mv) / len(w):.2f}")
    p(f"trip rest {k}", [r["trip_cast"] - r["path"] / r["wv"] - r["secs"] for r in w], 2)
    res[f"trip split {k}"] = dict(n=len(w), total=tot / len(w), move=mv / len(w), walk=walk / len(w), straight=straight / len(w))

print("4 HASTE on the same link (n >= 4 on both sides)")
by = collections.defaultdict(lambda: ([], []))
for r in R:
    if r["rest"] < 2:
        by[(r["cap"][0] + r["cap"][1:2], r["src"], r["dst"], r["group"])][0 if r["haste"] else 1].append(r["secs"])
for k, (a, b) in by.items():
    if len(a) >= 4 and len(b) >= 4:
        print("  ", k, f"haste n {len(a)} p50 {np.median(a):.3f} | none n {len(b)} p50 {np.median(b):.3f}")
        res["haste " + str(k)] = [len(a), float(np.median(a)), len(b), float(np.median(b))]
for h in (True, False):
    p(f"climb px/s haste {h}", [r["climb_px"] / r["rope_s"] for r in R if r["group"] == "rope_up" and r["haste"] == h and
                                r["rest"] < 2 and r["climb_px"] > 60 and r["rope_s"] > .3], 1)

print("5 HOPS on one floor")
live = ("live", "hit", "tentative")
for s in CAPS:
    u = load(s)
    c = collections.Counter()
    sp = [d for d, _ in u.pr.get("space", [])] + [d for d, _ in u.pr.get("c", [])]
    sp = np.array(sorted(sp))
    hops = [m for m in u.moves if m["src"] == m["dst"] and m["kind"].startswith("jump")]
    still_px = []
    for m in hops:
        thr = len(u.between(sp, m["tc"] - 0.1, m["t1"])) > 0
        mv = abs(m["x1"] - m["x0"]) > 40
        i = m["a"]
        near = any(z[5] in live and abs(z[2] - u.x[i]) <= 400 and -100 <= z[3] - u.y[i] <= 50 for z in u.c.mobs[i])
        c[("throw" if thr else "no throw", "mob in reach" if near else "no mob", "moving" if mv else "in place")] += 1
    res[f"hops {s}"] = {" / ".join(k): v for k, v in c.items()}
    print(" ", s, len(hops), "in", round(u.d.dur / 60, 1), "min:", dict(c.most_common()))

print("6 KEYS in a grab from a jump")
w = [r for r in R if r["kind"].startswith("rope:jump") and r["rest"] < 2]
p("up key after the jump key", [r["up_key"] for r in w if r["up_key"] is not None])
p("up already down at the jump key, share", [float(r["up_key"] is not None and r["up_key"] < 0) for r in w])
p("jump key to the grab", [r["to_grab"] for r in w])
p("grab: px over the floor", [r["grab_rise"] for r in w if 0 < r["grab_rise"] < 120], 0)
p("feet climb after the grab", [r["grab_wait"] for r in w if r["grab_wait"] is not None])
(OUT / "E" / "more.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item()), encoding="utf-8")
