"""Movement plan, item 0: THE HEADLINE TABLE of any prepared capture beside others - one column a capture (keys aligned).

    python tools/brain/mv_i0_head.py REF M3 K3        -> I0/head_<names>.json, prints one line a row

Definitions as the first report's (mv_i0_libs, mv_i0_hud, mv_i0_noise); besides:
  casts a kill, by kind   the EXP step's size names the kind. `run`: the casts from the kill before to this kill's own cast,
                          when the kill before is under 6 s old. `fit`: casts of every 20 s window = a x kills of the one
                          kind + b x the other's (least squares, no constant). `blows`: the tracker's mob_hit by us per mob that died
                          (step-5 events; the killing blow counted)
  no EXP                  a death on screen paired with no EXP step (one to one, the step -0.9..+0.2 s from the die pose)
"""
import bisect
import json
import sys
from collections import Counter, defaultdict

import numpy as np

import mv_i0_card as I

names = sys.argv[1:] or ["REF", "M3", "K3"]
I.register(*[s for s in names if s in I.CARD])
I.steps5()
import mv_b_data as B  # noqa: E402
import mv_e_lib as E  # noqa: E402
import mv_g_eval as V  # noqa: E402
import mv_h_lib as H  # noqa: E402
import mv_i0_players as PP  # noqa: E402
from amend_move_lib import C, q  # noqa: E402
from mv_a_lib import A, CAPS  # noqa: E402
import oldpickle  # noqa: E402

OLD5 = I.WORK / "track-plan" / "step5"


def runs(m):
    e = np.flatnonzero(np.diff(np.r_[0, np.asarray(m).astype(int), 0]))
    return list(zip(e[::2], e[1::2]))


def col(s):
    r = {}
    a, c, u, h = A(s), C(s), E.load(s), H.load(s)
    cap, cp = CAPS[s], a.cp
    mins = (a.t1 - a.t0) / 60
    rest = a.secs()["rest"] / 60
    play = mins - rest
    r["minutes / rest"] = round(mins, 1), round(rest, 1)
    r["rests: n, longest s"] = len(a.rests), round(max((y - x for x, y, _ in a.rests), default=0), 1)
    r["casts / kills (n)"] = len(a.casts), len(a.kills)
    r["casts a play minute"] = round(len(a.casts) / play, 1)
    r["kills a play minute"] = round(len(a.kills) / play, 1)
    r["casts a kill"] = round(len(a.casts) / len(a.kills), 2)
    r["attack presses"] = len(c.pr["space"]), len(c.pr.get("c", []))
    r["EXP a play minute"] = round(sum(k["exp"] for k in a.kills) / play)
    ex = Counter(int(k["exp"]) for k in a.kills)
    r["EXP steps"] = ex.most_common(5)
    kinds = [x for x, n in ex.items() if n >= 15]
    ct = [z["t"] for z in a.casts]
    ks = sorted((k["t"], int(k["exp"]), k["cast"]) for k in a.kills)
    run = defaultdict(list)
    for x, y in zip(ks, ks[1:]):
        if y[2] is not None and x[2] is not None and y[0] - x[0] < 6 and y[2] > x[2]:
            run[y[1]].append(y[2] - x[2])
    w = np.arange(0, a.t1, 20)
    M = np.array([[sum(1 for t, e, _ in ks if e == k and b <= t < b + 20) for k in kinds] for b in w], float)
    y = np.array([bisect.bisect_left(ct, b + 19.45) - bisect.bisect_left(ct, b - .55) for b in w], float)
    fit = np.linalg.lstsq(M, y, rcond=None)[0]
    r["casts a kill by kind (EXP): run"] = {k: (len(run[k]), round(float(np.mean(run[k])), 2), dict(sorted(Counter(run[k]).items())[:6])) for k in kinds}
    r["casts a kill by kind (EXP): fit"] = {k: round(float(f), 2) for k, f in zip(kinds, fit)}
    base = cap.replace("#", "_")
    ev = (I.STEP / "step5" / f"{base}_events_i0.pkl") if s in I.CARD else OLD5 / f"{base}_events_2b1.pkl"
    EV = oldpickle.loads(ev.read_bytes())["events"]
    dead = {e["id"]: e for e in EV if e["ev"] == "mob_died"}
    blow = Counter(e["id"] for e in EV if e["ev"] == "mob_hit" and e["by"] == "us")
    r["blows a mob, ours"] = {k: (len(v), round(float(np.mean(v)), 2), dict(sorted(Counter(v).items()))) for k in {e["kind"] for e in dead.values()}
                              for v in [[blow[i] for i, e in dead.items() if e["kind"] == k and e["by"] == "us"]] if v}
    r["floor changes a play minute"] = round(len(a.X) / play, 1)
    mv = [m for m in u.moves if m["src"] != m["dst"]]
    r["floor-to-floor moves"] = len(mv)
    kn = Counter(m["kind"] for m in mv)
    r["move seconds p50 (n)"] = {k: (round(float(np.median([m["secs"] for m in mv if m["kind"] == k and not m["rest"] > 2])), 3), n)
                                 for k, n in kn.most_common(6) if n >= 5}
    r["jumps a play minute"] = round(len(h.jumps) / (h.play.sum() * H.DT / 60), 1)
    sec = a.secs()
    r["shares of play"] = {k: round(v / play / 60, 3) for k, v in sec.items() if k != "rest"}
    d = B.load(s) if s in B.CAPS else (B.CAPS.__setitem__(s, (cap, "events_2b1")), B.build(s))[1]
    r["births / deaths a minute"] = round(len(d["births"]) / mins, 1), round(len(d["deaths"]) / mins, 1)
    r["births by kind"] = dict(Counter(z["kind"] for z in d["births"].values()))
    ext, de, used, n = sorted(t for t, *_ in d["exp"]), sorted((z["t"], z["kind"]) for z in d["deaths"]), set(), 0
    dt = [t for t, _ in de]
    for t in ext:
        z = [i for i in range(bisect.bisect_left(dt, t - .2), bisect.bisect_right(dt, t + .9)) if i not in used]
        if z:
            used.add(min(z, key=lambda i: abs(dt[i] - t - .35)))
            n += 1
    r["deaths with no EXP"] = len(de) - n, len(de), round(1 - n / len(de), 3), dict(Counter(k for i, (_, k) in enumerate(de) if i not in used))
    f = [z[1] for z in c.mpch if int(-z[2]) == 15]
    r["Haste running"] = round(sum(min(100., (f[i + 1] if i + 1 < len(f) else c.t1) - f[i]) for i in range(len(f))) / c.dur, 3), len(f)
    if s not in PP.PATH:
        PP.PATH[s] = I.WORK / "movement-plan" / "H" / "players" / f"{base}.pkl"
    rr, by, _ = PP.others(s)
    T, m = PP.share(rr, by)
    _, m2 = PP.share(rr, {i: v for i, v in by.items() if np.ptp([z[1] for z in v]) > 60})
    r["another player in view / moving"] = round(float((m > 0).mean()), 3), round(float((m2 > 0).mean()), 3), len(by)
    r["... per 5 min"] = [round(float((m[(T >= b * 300) & (T < b * 300 + 300)] > 0).mean()), 2) for b in range(int(T[-1] // 300) + 1)]
    first, last, kd, live = {}, {}, {}, 0
    for i, ms in enumerate(cp.mobs):
        for z in ms:
            first.setdefault(z[0], i)
            last[z[0]], kd[z[0]] = i, z[1]
            live += z[5] in ("live", "hit")
    life = {k: cp.T[last[k]] - cp.T[first[k]] for k in first}
    v = np.array(list(life.values()))
    r["mob tracks a minute"] = round(len(v) / mins, 1)
    r["track life p10 / p50 / p90"] = [round(float(z), 2) for z in np.percentile(v, [10, 50, 90])]
    r["tracks under 0.5 s"] = round(float((v < .5).mean()), 3)
    r["tracks by kind: n, life p50, under 0.5 s"] = {k: (len(z), round(float(np.median(z)), 2), round(float((z < .5).mean()), 3))
                                                     for k in set(kd.values()) for z in [np.array([life[i] for i in life if kd[i] == k])]}
    r["live mobs a frame"] = round(live / cp.n, 2)
    ng = [z for z in cp.events if z.get("ev") in ("mob_gone", "mob_left")]
    r["tracks ended otherwise"] = {k: dict(Counter(z.get("how") for z in ng if kd.get(z["id"]) == k)) for k in set(kd.values())}
    # an id broken: a track that ends unseen (not a death) and one of its kind first seen within 60 px, 0-2 s later, in view
    st = sorted((first[i], i) for i in first)
    fs = [z[0] for z in st]
    died = {z["id"] for z in cp.events if z.get("ev") == "mob_died"}
    pos = {}
    for i, ms in enumerate(cp.mobs):
        for z in ms:
            if i == first[z[0]]:
                pos[z[0], 0] = z[2], z[3]
            if i == last[z[0]]:
                pos[z[0], 1] = z[2], z[3]
    br, tot = Counter(), Counter()
    for i in first:
        if i in died or life[i] < .5:
            continue
        tot[kd[i]] += 1
        for _, j in st[bisect.bisect_left(fs, last[i]):bisect.bisect_right(fs, last[i] + 120)]:
            if j != i and kd[j] == kd[i] and life[j] >= .5 and abs(pos[j, 0][0] - pos[i, 1][0]) < 60 and abs(pos[j, 0][1] - pos[i, 1][1]) < 40:
                br[kd[i]] += 1
                break
    r["broken ids (reborn within 60 px, 2 s) of tracks not killed"] = {k: (br[k], tot[k]) for k in tot}
    g = cp.g
    ids = {int(z) for z in g.ids}
    hh = defaultdict(list)
    for i in range(0, cp.n, 30):
        for z in cp.mobs[i]:
            if z[5] in ("live", "hit") and z[4] in ids and z[4] > 0:
                hh[z[1]].append(float(g.surface_y(np.array([z[4]]), np.array([z[2]]))[0]) - z[3])
    r["mob height over its floor p10 / p50 / p90"] = {k: [round(float(z)) for z in np.nanpercentile(v, [10, 50, 90])] for k, v in hh.items()}
    ft = [t for t, _ in a.first_dying]
    fd = lambda o: round(float(np.mean([bisect.bisect_left(ft, k["t"] + o - .2) != bisect.bisect_right(ft, k["t"] + o + .9) for k in a.kills])), 3)  # noqa: E731
    r["EXP steps with a death / by chance"] = fd(0), round((fd(5) + fd(-5)) / 2, 3)
    r["kills whose mob was live at the cast"] = round(float(np.mean([k["vic"] is not None for k in a.kills])), 3)
    meta = json.loads((I.WORK / cap / cp.kept / "meta.json").read_text(encoding="utf-8"))
    r["counters a minute"] = {k: round(z / mins, 1) for k, z in (meta.get("tracker_stats") or {}).items()}
    r["kept replay"] = cp.kept, meta.get("code"), meta.get("made")
    miss = np.isnan(c.me[:, 0])
    pl = [int(c.place[x - 1]) if x else -1 for x, _ in runs(miss)]
    by = {k: sum(z - x for (x, z), p in zip(runs(miss), pl) if p == n) for k, n in (("stand", c.STAND), ("air", c.AIR), ("rope", c.ROPE))}
    r["position missing"] = round(float(miss.mean()), 4), {k: round(by[k] / max(1, by[k] + int((c.place == n).sum())), 3) for k, n in (
        ("stand", c.STAND), ("air", c.AIR), ("rope", c.ROPE))}
    L = np.array([z - x for x, z in runs(miss)]) / 60
    r["holes a minute, length p50 / p90 / max, over 1 s"] = round(len(L) / mins, 1), [round(float(z), 2) for z in np.percentile(L, [50, 90, 100])], int((L > 1).sum())
    x0 = np.interp(np.arange(c.n), np.flatnonzero(~miss), c.me[~miss, 0])
    y0 = np.interp(np.arange(c.n), np.flatnonzero(~miss), c.me[~miss, 1])
    cell = Counter(zip((x0[miss] // 120 * 120).astype(int).tolist(), (y0[miss] // 120 * 120).astype(int).tolist()))
    allc = Counter(zip((x0 // 120 * 120).astype(int).tolist(), (y0 // 120 * 120).astype(int).tolist()))
    r["where missing: cell, share of the missing, of the cell"] = [(k, round(v / miss.sum(), 2), round(v / allc[k], 2)) for k, v in cell.most_common(6)]
    # G
    tr, e = V.track(s)
    look = V.look(tr, "30late", limit=10.0, runs=2)
    ok = V.normal(tr, e, look["t"]) & np.isfinite(look["gap"])
    sub = V.substate(tr, look)
    fa, _, lags, _ = V.judge(tr, e, look)
    r["G lag / feet"] = round(tr.lag, 3), tr.off
    for k in ("standing", "walking", "jump, going up", "falling", "climbing"):
        p = V.pc(look["gap"][ok & (sub == k)])
        r[f"G gap {k} p50 / p90"] = p.get("p50"), p.get("p90")
    r["G false flags a minute, throws"] = round(fa, 2), V.say(lags)
    r["hits"] = len(a.hits), Counter(round(-z[2] / 10) * 10 for z in c.hpch if z[2] < 0 and abs(z[2] + 30) > 3).most_common(8)
    r["max HP, MP; EXP first, last, falls"] = sorted({(int(x), int(y)) for x, y in zip(c.hpmax[::50], c.mpmax[::50])}), cp.exp[0], cp.exp[-1], int(
        (np.diff(np.array(cp.exp, float)) < 0).sum())
    sw = np.zeros(c.n, bool)
    for t in [t for t, _, _ in c.simulate()] + [t for k in ("1", "2", "c", "q") for t, _ in c.pr.get(k, [])]:
        sw[np.searchsorted(c.T, t):np.searchsorted(c.T, t + 1.)] = True
    seg = [z for z in c.walk_segments(sw) if abs(z["v"]) > 100 and z["dur"] > .5]
    J = [j for j in c.jumps() if j.get("fit") and j["rms"] < 1.5]
    pick = lambda z: (z["n"], z.get("p10"), z.get("p50"), z.get("p90"))  # noqa: E731
    for nm, on in (("Haste", True), ("plain", False)):
        r[f"walk {nm} (n, p10, p50, p90)"] = pick(q([abs(z["v"]) for z in seg if c.up("haste", z["t"]) == on], 1))
        r[f"jump top {nm}"] = pick(q([j["apex_fit"] for j in J if c.up("haste", j["t"]) == on], 1))
        r[f"climb up {nm}"] = pick(q([abs(z["v"]) for z in c.climb_segments()["up"] if c.up("haste", z["t"]) == on and abs(z["v"]) > 80 and z["dur"] > .4], 1))
    r["walk rms"] = pick(q([z["rms"] for z in seg], 2))
    r["facts plain | Haste: walk, climb, apex"] = [[f.get(k) for k in ("us.walk_speed", "us.climb_speed", "us.apex_px")] for f in (cp.facts(), cp.facts(("Haste",)))]
    return r


if __name__ == "__main__":
    res = {s: col(s) for s in names}
    (I.OUT / f"head_{'_'.join(names)}.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    for k in res[names[-1]]:
        print("--", k)
        for s in names:
            print("   ", s, str(res[s][k]).replace("np.float64", "")[:700])
