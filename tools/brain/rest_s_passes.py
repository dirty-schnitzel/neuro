"""Rest brief, part S, questions 1 and 3: WHAT PASSED US WHILE WE HUNG, and how tall our body is. No video.

    python tools/brain/rest_s_passes.py     -> rest/s/passes.json + a print

A PASS = a live mob whose feet's x is within its box's half width of ours (stand / move / fly box; the jump box while its feet are
over 12 px off the ground) while we hang still on a rope (rest_s_ropes.still), frames <= 0.1 s apart joined; its `clear` = the
smallest distance up or down between its box and our feet..50 px line (negative = the depth of the overlap). A pass is `hit` when a hit's
fall came 0.2-0.9 s after one of its frames. Reported by side (from above / from below) and by how far our feet were under the rope's top.
Also: how far over the floor under the rope the feet hung, and the user's hangs' heights.
"""
import collections

from rest_s_lib import MCW, NAMES, OUT, json, load, names, np
from rest_s_mobs import box, info
from rest_s_ropes import LIVE, real_hits, still
from neuro.track.graph import Graph

BODY = 50


def main():
    N = names()
    P, over = [], collections.defaultdict(list)
    for s in NAMES:
        if s == "SP":
            continue
        d = load(s)
        T, g, st = d["T"], Graph.for_map(d["map"], MCW, edges=False), still(d)
        ht = np.array([h["t"] for h in real_hits(d)])
        F = np.flatnonzero((d["pl"] == 3) & st & np.isfinite(d["y"]))
        F = F[d["nd"][F] < 0]
        cur = {}
        for i in F:
            x, y = d["x"][i], d["y"][i]
            rp = -1 - int(d["nd"][i])
            fl = g.place([x], [g.rope_bottom[rp] - 1]).node[0]
            fy = float(g.surface_y([fl], [x])[0]) if fl else np.nan
            over[s].append(fy - y)
            for m in d["mobs"][i]:
                if m[5] not in LIVE or m[2] is None:
                    continue
                b = info(m[1])["walk_box"]
                gy = g.surface_y([m[4]], [m[2]])[0] if m[4] and m[4] > 0 else np.nan
                hop = not info(m[1])["fly"] and np.isfinite(gy) and gy - m[3] > 12
                if hop and info(m[1])["jump_box"]:
                    b = info(m[1])["jump_box"]
                if not b or abs(m[2] - x) > b[0]:
                    continue
                top, bot = m[3] - b[1], m[3] - b[2]
                up, dn = (y - BODY) - bot, top - y            # > 0: it is over our head / under our feet
                clear = max(up, dn)
                if clear > 120:
                    continue
                c = cur.get(m[0])
                if c and T[i] - c["t1"] <= 0.1:
                    c["t1"] = float(T[i])
                    if clear < c["clear"]:
                        c.update(clear=float(clear), side="above" if up >= dn else "below", hop=bool(hop), my=float(m[3]), dx=float(m[2] - x), at=float(T[i]))
                else:
                    if c:
                        P.append(c)
                    cur[m[0]] = dict(s=s, id=m[0], kind=N[m[1]], fly=info(m[1])["fly"], t0=float(T[i]), t1=float(T[i]), at=float(T[i]), clear=float(clear), hop=bool(hop),
                                     side="above" if up >= dn else "below", my=float(m[3]), y=float(y), dx=float(m[2] - x),
                                     below=float(y - g.rope_top[rp]), over=fy - float(y), rope=rp)
        P += cur.values()
        for p in P:
            if p["s"] == s:
                p["hit"] = bool(((ht > p["t0"] + 0.2) & (ht < p["t1"] + 0.9)).any())
        o = np.array(over[s])
        print(s, "hang", len(o), "frames; feet over the floor under the rope", np.round(np.nanpercentile(o, [0, 5, 50, 95, 100])) if len(o) else "")
    for side in ("above", "below"):
        z = [p for p in P if p["side"] == side]
        print(f"\n{side}: {len(z)} passes")
        for lo, hi in ((-999, -10), (-10, -5), (-5, 0), (0, 5), (5, 10), (10, 20), (20, 40), (40, 121)):
            v = [p for p in z if lo <= p["clear"] < hi]
            print(f"  clear {lo}..{hi}: {len(v)} passes, {sum(p['t1'] - p['t0'] for p in v):.0f} s, hit {sum(p['hit'] for p in v)}",
                  dict(collections.Counter((p["s"], p["kind"], "hop" if p["hop"] else "") for p in v)) if hi <= 20 else "")
    print("\noverlaps by > 0 px:")
    for p in P:
        if p["clear"] < 0:
            print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in p.items()})
    (OUT / "passes.json").write_text(json.dumps(P, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
