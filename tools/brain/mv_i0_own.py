"""Movement plan, item 0, N5 beside others IN EACH CHARACTER'S OWN UNITS (its reach, its walk, its swing), and N5's own checks:
Lucky Seven's cost, the swing, the kinds by EXP and blows, the potions by key, the plain throws.

    python tools/brain/mv_i0_own.py N5 REF K1        -> I0/own_<names>.json, prints

  R / walk / swing   the capture's facts: us.throw_px, us.walk_speed at that moment (the speed buff running or not), C.swing
  victim             |x of the mob killed - ours| at the cast's key
  swing seen         pin: a ground cast with one walk key held through: how long the feet stand (mv_i0_swing's rule); held: MP fall to MP
                     fall inside one press; refused: the share of presses that cast, by the time since the last cast's key
  busy               casts x swing / play
  speed              |our x's speed| over 0.2 s while playing / the walk
"""
import bisect
import json
import sys
from collections import Counter, defaultdict

import numpy as np

import mv_i0_card as I

names = sys.argv[1:] or ["N5", "REF", "K1"]
I.register(*[s for s in names if s in I.CARD])
I.steps5()
import mv_b_data as B  # noqa: E402
from amend_move_lib import C, q  # noqa: E402
from mv_a_lib import A  # noqa: E402
import oldpickle  # noqa: E402

out = {}
for s in names:
    a, c = A(s), C(s)
    r = out[s] = {}
    cp, T = a.cp, a.T
    R = float(cp.facts().get("us.throw_px"))
    f0, f1 = cp.facts(), cp.facts(("Haste",))
    walk = np.where([c.up("haste", t) for t in T[::30]], f1.get("us.walk_speed"), f0.get("us.walk_speed")).repeat(30)[:a.n]
    play = a.cl != "rest"
    P = float(a.dt[play].sum())
    pick = lambda z, nd=2: [z.get(k) for k in ("n", "p10", "p50", "p90")]  # noqa: E731
    r["facts: reach, walk plain / buffed, hop, apex, air, climb, swing plain"] = [R, f0.get("us.walk_speed"), f1.get("us.walk_speed"), f0.get("us.hop_px"), f0.get("us.apex_px"),
                                                                              f0.get("us.air_s"), f0.get("us.climb_speed"), f0.get("us.swing_s")]
    r["the library's R while this A was built; its swing"] = float(I.THIEF[s]["reach"]) if s in I.THIEF else 400.0, round(c.swing(10.0), 3)
    r["MP falls"] = Counter(int(-z[2]) for z in c.mpch if z[2] < 0).most_common(8)
    r["MP small rises"] = Counter(int(z[2]) for z in c.mpch if 0 < z[2] < 100).most_common(6)
    r["HP rises"] = Counter(int(z[2]) for z in c.hpch if z[2] > 0).most_common(8)
    pots = sorted(t for k in ("end", "home", "delete") for t, _ in c.pr.get(k, [])) if s != "N5" else sorted(t for k in ("end", "delete") for t, _ in c.pr.get(k, []))
    big = [z[1] for z in c.mpch if z[2] > 100]
    r["MP refills with a potion key 0-1 s before"] = sum(any(0 <= z - t < 1 for t in pots) for z in big), len(big), len(pots)
    # ---- the swing
    pc = c.press_casts()
    x, pl = c.me[:, 0], c.place
    jumps = [d for d, _ in c.pr["shift"]]
    pin = []
    for p in pc:
        d = p["d"]
        if p["fall"] is None or c.up("booster", d - .05) or bisect.bisect_left(jumps, d - .7) != bisect.bisect_left(jumps, d + 1.):
            continue
        if not any(b0 <= d and b1 >= d + .95 for k in ("left", "right") for b0, b1 in c.pr[k]):
            continue
        i, j = c.at(d), c.at(d + 1.3)
        if not (pl[i:j] == c.STAND).all() or np.isnan(x[i:j]).any():
            continue
        best, k = (0, 0), i
        while k < j:
            e = k
            while e + 1 < j and abs(x[e + 1] - x[k]) <= 1:
                e += 1
            if T[k] - d < .45 and e - k > best[1] - best[0]:
                best = k, e
            k = e + 1
        if T[best[1]] - T[best[0]] > .2:
            pin.append(T[best[1]] - T[best[0]])
    r["pin with no Booster"] = pick(q(pin))
    fl = c.l7
    held = [y[0] - z[0] for z, y in zip(fl, fl[1:]) if y[0] - z[0] < 1.3 and not c.up("booster", z[0]) and any(
        p[0] <= z[0] and p[1] >= y[0] - .1 for p in c.pr["space"])]
    r["held pairs with no Booster"] = pick(q(held)), sorted(round(z, 2) for z in held)[:25]
    cast = [p["d"] for p in pc if p["fall"] is not None]
    tab = {}
    for p in pc:
        k = bisect.bisect_left(cast, p["d"]) - 1
        if k >= 0 and p["d"] - cast[k] < 1.1 and not c.up("booster", p["d"] - .05) and pl[c.at(p["d"])] != c.ROPE:
            t = tab.setdefault(round(float(np.floor((p["d"] - cast[k]) / .05) * .05), 2), [0, 0])
            t[0] += 1
            t[1] += p["fall"] is not None
    r["presses by time since the last cast's key, no Booster (n, cast)"] = dict(sorted(tab.items()))
    # ---- own units
    vx = [k["vic"][1] for k in a.kills if k["vic"]]
    r["victim |dx| px"], r["victim |dx| / reach"] = pick(q(vx, 0)), pick(q([v / R for v in vx]))
    r["victim over the reach"] = round(float(np.mean([v > R for v in vx])), 3)
    n = len(a.casts)
    sw = [c.swing(z["t"]) for z in a.casts]
    r["busy (casts x swing / play)"] = round(sum(sw) / P, 3)
    r["casts between floors or in a hop"] = round(sum(z["start"] < z["t"] for z in a.casts) / n, 3)
    v = np.full(a.n, np.nan)
    v[6:-6] = np.abs(a.x[12:] - a.x[:-12]) / (T[12:] - T[:-12])
    v[v > 500] = np.nan
    g = (v / walk)[play & np.isfinite(v)]
    r["speed / walk: mean, share over 0.8, share under 0.1"] = [round(float(z), 3) for z in (g.mean(), (g > .8).mean(), (g < .1).mean())]
    dist = float(np.nansum(np.abs(np.diff(a.x))[play[1:] & (np.abs(np.diff(a.x)) < 15)]))
    r["travelled sideways a play minute: px, reaches, walk-seconds"] = [round(dist / (P / 60)), round(dist / (P / 60) / R, 1), round(dist / (P / 60) / float(walk[play].mean()), 1)]
    r["travelled a kill: reaches"] = round(dist / len(a.kills) / R, 2)
    r["stay on a floor s"] = pick(q([z["tb"] - z["ta"] for z in a.S]))
    r["floor widths / reach (time-weighted median)"] = round(float(np.median([(a.outl[int(f)][1] - a.outl[int(f)][0]) / R for f in a.floor[play][::20] if int(f) in a.outl])), 2)
    r["mobs shootable, live in view, mean in play"] = [round(float(a.M[k][play].mean()), 2) for k in ("shoot", "live")]
    r["nothing shootable"] = round(float((a.M["shoot"][play] == 0).mean()), 3)
    # ---- the kinds
    d = B.load(s)
    cap = cp.cap.replace("#", "_")
    if s in I.CARD:
        E = oldpickle.loads((I.STEP / "step5" / f"{cap}_events_i0.pkl").read_bytes())["events"]
        blow = Counter(e["id"] for e in E if e["ev"] == "mob_hit" and e["by"] == "us")
        kind = {e["id"]: e for e in E if e["ev"] == "mob_died"}
        kid = defaultdict(list)
        for k in a.kills:
            if k["vic"] and k["vic"][0] in {m[0] for m in cp.mobs[a.casts[k["cast"]]["i"]]}:
                kid[next(m[1] for m in cp.mobs[a.casts[k["cast"]]["i"]] if m[0] == k["vic"][0])].append(int(k["exp"]))
        r["kinds: EXP steps of their kills"] = {k: Counter(v).most_common(3) for k, v in sorted(kid.items())}
        r["kinds: deaths, ours, blows of ours (n, mean, spread)"] = {k: (len(z), len(b), round(float(np.mean(b)), 2) if b else None, dict(sorted(Counter(b).items())))
                                                                     for k in sorted({e["kind"] for e in kind.values()})
                                                                     for z in [[i for i, e in kind.items() if e["kind"] == k]]
                                                                     for b in [[blow[i] for i in z if kind[i]["by"] == "us"]]}
        nm = json.loads((I.ROOT / "assets" / "mcw" / "maps" / str(cp.stay["map"]) / "map.json").read_text(encoding="utf-8"))["mobs"]
        r["kinds: spawn points"] = dict(Counter(m["id"] for m in nm))
    r["plain throws (key c here): presses, spans"] = len(c.pr.get("c", [])), [round(t, 1) for t, _ in c.pr.get("c", [])][:3], round(max([t for t, _ in c.pr.get("c", [])], default=0), 1)
    r["kills with no cast"] = [(round(k["t"], 1), int(k["exp"])) for k in a.kills if k["cast"] is None][:20]
    r["MP under one cast, share of play"] = round(float((c.mp[play] < c.cost).mean()), 3)
out = json.loads(json.dumps(out, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
(I.OUT / f"own_{'_'.join(names)}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
for k in out[names[0]]:
    print("--", k)
    for s in names:
        print("    ", s, str(out[s].get(k))[:800])
