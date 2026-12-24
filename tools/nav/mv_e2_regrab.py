"""Movement plan, wave 2, measurement E2, question 8: is there a time after leaving a rope in which no rope can be grabbed
(v83: 1 s, docs/game_rules.md A7)?

    python tools/nav/mv_e2_regrab.py REF K1 K2      # -> E2/regrab_<names>.json, E2/cases/regrab_<cap>.png, refused_<cap>.png

HANG   a stay on one rope: 4 frames or more labelled rope with x within 2 px of the rope's own (a caught body is snapped on to it;
       the tracker also labels a body rope while it only flies past: not a hang), breaks without a real departure (x never more than 6 px off, not
       stood) joined.
LEFT   leap = the jump key in the last 0.25 s and the last hanging frame more than 14 px under the rope's top;
       top = over the top by climbing (within 14 px of it); bottom = within 25 px of the foot, no jump key; other.
AGAIN  the next hang on any rope within 2 s of LEFT. `by` = the key it was taken with (up / down), `from` = the air or a floor.
CROSSING, the test itself: a chance to grab in the air = up held (0.05 s or more, down not), not rising any more (vy >= -30), the
       point 5 px over the feet inside the rope, x within 8 px (caught ones: the frame before the catch, x within 30 px), no
       throw's swing running. Each with the seconds since the last LEFT of each way: caught or refused.
"""
import json
import sys

import numpy as np

import mv_e2_lib as Z


def hangs(u):
    lab, T, out = u.lab, u.T, []
    rx = np.array([r.x for r in u.g.ropes] + [0.0])
    on = np.zeros(u.n, int)
    k = np.flatnonzero(lab < 0)
    on[k] = np.where(np.abs(u.x[k] - rx[-1 - lab[k]]) <= 2, lab[k], 0)
    ed = np.r_[0, np.flatnonzero(np.diff(on)) + 1, u.n]
    for a, e in zip(ed[:-1], ed[1:]):
        if on[a] == 0 or np.median(np.abs(u.vy[a:e])) > 250:
            continue
        v = dict(rope=int(on[a]), a=int(a), b=int(e - 1))
        if out and out[-1]["rope"] == v["rope"]:
            seg = slice(out[-1]["b"], a + 1)
            if not (lab[seg] > 0).any() and np.max(np.abs(u.x[seg] - rx[-1 - v["rope"]])) <= 6 and T[a] - T[out[-1]["b"]] < 1:
                out[-1]["b"] = v["b"]
                continue
        out.append(v)
    return [v for v in out if v["b"] - v["a"] >= 3]


def left(u, v):
    r, b = u.g.ropes[-1 - v["rope"]], v["b"]
    jk = u.between(u.jd, u.T[b] - 0.25, u.T[b] + 0.05)
    if u.y[b] <= r.top + 14:
        return "top"
    if len(jk):
        return "leap"
    return "bottom" if u.y[b] >= r.bottom - 25 else "other"


def cases(u):
    g, T = u.g, u.T
    ct = np.array(sorted(k for k, _, _ in Z.falls(u)[0]))
    U, D = u.d.heldarr["up"], u.d.heldarr["down"]
    V = hangs(u)
    for v in V:
        v["how"] = left(u, v)
    again = []
    for v, w in zip(V[:-1], V[1:]):
        s = float(T[w["a"]] - T[v["b"]])
        if s > 2:
            continue
        i = w["a"]
        frm = "floor" if (u.lab[max(0, i - 4):i] > 0).any() else "air"
        by = "down" if D[max(0, i - 6):i + 1].any() and not U[i] else "up" if U[max(0, i - 6):i + 1].any() else "?"
        r = g.ropes[-1 - v["rope"]]
        again.append(dict(cap=u.s, t=float(T[v["b"]] - T[0]), how=v["how"], rope=v["rope"], rope2=w["rope"], s=s, by=by, frm=frm,
                          stood=float((u.lab[v["b"] + 1:i] > 0).sum() / 60), far=float(np.max(np.abs(u.x[v["b"]:i + 1] - r.x))),
                          unread=float((~u.ok[v["b"]:i]).sum() / 60), b=v["b"], a2=i))
    # crossings
    starts = {v["a"]: v for v in V}
    cross = []

    def since(i, hows):
        z = [T[i] - T[v["b"]] for v in V if v["b"] < i and v["how"] in hows]
        return float(min(z)) if z else 1e9

    def swinging(t):
        c = u.between(ct, t - 1.0, t)
        return any(c_ <= t < c_ + u.d.swing(c_) for c_ in c)
    caught_at = np.array(sorted(starts))
    last = -99
    for i in range(6, u.n - 8):
        if not U[i] or D[i] or u.lab[i] > 0 or not u.ok[i]:
            continue
        if i in starts:                                      # a catch in the air
            if (u.lab[i - 4:i] > 0).any():
                continue
            j = i
            while j > i - 8 and abs(u.x[j] - g.ropes[-1 - u.lab[i]].x) <= 2:
                j -= 1
            cross.append(dict(cap=u.s, t=float(T[i] - T[0]), i=i, ok=True, rope=int(u.lab[i]), leap=since(i, ("leap",)),
                              top=since(i, ("top",)), any=since(i, ("leap", "top", "bottom", "other")), swing=swinging(T[i])))
            last = i
            continue
        if i - last < 20 or u.vy[i] < -30 or not U[i - 3:i + 1].all():
            continue
        if any(v["a"] <= i <= v["b"] for v in V):
            continue
        for k, p in enumerate(g.ropes):
            if abs(u.x[i] - p.x) <= 8 and p.top + 2 < u.y[i] - 5 < p.bottom:
                n = np.searchsorted(caught_at, i)
                if n < len(caught_at) and caught_at[n] - i <= 7:
                    break                                     # caught a moment later: counted there
                cross.append(dict(cap=u.s, t=float(T[i] - T[0]), i=i, ok=False, rope=-1 - k, leap=since(i, ("leap",)),
                                  top=since(i, ("top",)), any=since(i, ("leap", "top", "bottom", "other")), swing=swinging(T[i]),
                                  vy=float(u.vy[i]), dx=float(abs(u.x[i] - p.x)), up_s=float(sum(1 for z in range(i, max(0, i - 60), -1) if U[z]) / 60)))
                last = i
                break
    return V, again, cross


if __name__ == "__main__":
    names = sys.argv[1:]
    E = Z.use(names)
    import mv_e_cases as K
    res, tot = {}, []
    for s in names:
        u = E.load(s)
        V, again, cross = cases(u)
        cnt = {}
        for v in V:
            cnt[v["how"]] = cnt.get(v["how"], 0) + 1
        print(f"\n{s}: hangs {len(V)}, left by {cnt}; hung again within 2 s {len(again)}")
        for how in ("leap", "top", "bottom", "other"):
            for by in ("up", "down", "?"):
                w = sorted(round(x["s"], 3) for x in again if x["how"] == how and x["by"] == by)
                if w:
                    print(f"   {how} -> taken with {by}: n {len(w)}, under 1 s {sum(z < 1 for z in w)}, shortest {w[:12]}")
        tot += cross
        res[s] = dict(hangs=len(V), left=cnt, again=again, cross=cross)
        pk = sorted((x for x in again if x["how"] != "top"), key=lambda x: x["s"])[:14]
        pk += sorted((x for x in again if x["how"] == "top"), key=lambda x: x["s"])[:6]
        ts = [K.tile(u, x["b"], x["a2"], f"{i + 1}. {s} {x['t']:.1f}s {x['how']} {x['rope']}>{x['rope2']} by {x['by']} {x['s']:.2f}s", pre=0.5, post=0.5)
              for i, x in enumerate(pk)]
        if ts:
            K.sheet(ts, Z.OUT / "cases" / f"regrab_{s}.png")
        no = [x for x in cross if not x["ok"] and not x["swing"]]
        if no:
            K.sheet([K.tile(u, max(0, x["i"] - 20), x["i"], f"{i + 1}. {s} {x['t']:.1f}s REFUSED, leap {x['leap']:.2f} s, top {x['top']:.2f} s ago"
                            if x["any"] < 99 else f"{i + 1}. {s} {x['t']:.1f}s REFUSED", post=0.7) for i, x in enumerate(no[:20])],
                    Z.OUT / "cases" / f"refused_{s}.png")
    print("\nCHANCES to grab in the air (up held, not rising, on the rope, no swing): caught / refused by the seconds since the last LEAP off a rope")
    for nm, ks in [(s, (s,)) for s in names] + [("ALL", tuple(names))]:
        w = [x for x in tot if x["cap"] in ks and not x["swing"]]
        row = []
        for a, b in ((0, .5), (.5, .8), (.8, .95), (.95, 1.05), (1.05, 1.3), (1.3, 2), (2, 5), (5, 1e10)):
            row.append(f"{a}-{b if b < 1e9 else ''}: {sum(x['ok'] for x in w if a <= x['leap'] < b)} / {sum(not x['ok'] for x in w if a <= x['leap'] < b)}")
        print("  ", nm, " | ".join(row))
        row = []
        for a, b in ((0, .5), (.5, 1), (1, 2), (2, 1e10)):
            v = [x for x in w if x["leap"] > 1.05 and a <= x["top"] < b]
            row.append(f"{a}-{b if b < 1e9 else ''}: {sum(x['ok'] for x in v)} / {sum(not x['ok'] for x in v)}")
        print("      since the last TOP exit (no leap in 1.05 s):", " | ".join(row))
    for x in tot:
        if not x["ok"] and not x["swing"]:
            print("   refused", x["cap"], round(x["t"], 1), "leap", round(min(x["leap"], 999), 3), "top", round(min(x["top"], 999), 3), "vy", round(x["vy"]),
                  "dx", round(x["dx"], 1), "up held", round(x["up_s"], 2))
    (Z.OUT / f"regrab_{'_'.join(names)}.json").write_text(json.dumps(res, default=lambda v: v.item()), encoding="utf-8")
