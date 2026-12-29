"""THE CHANGES COUNTED CASE BY CASE on SW: the better count (the shot's own target walks on 0.35 s, until the star is there, then stays; others 0.9 s as built), a higher price, the hard rule, and
BACK OFF (walk 110 px off to a side with room, then shoot), alone and together.

    python tools/brain/cf_live_rules.py        -> careful/live/rules.txt

By importance weights as cf_live_policy.py (its docstring); BACK OFF by direct count: a flagged shot (touch by that count >= 1) with room at the choice (cf_live_case.room) is not made; it is given
the hit rate of the shots with nothing at x_end and room (cf_live_case: 8 of 348) and 0.7 s of walk.
"""
import cf_live_case as K
import cf_live_choice as C
import cf_live_lib as V
import cf_live_policy as PO
import cf_live_walk as W
import numpy as np

import cf_bot_shots as SH

B = V.B
OUT = []


def pr(*a):
    print(*a, flush=True)
    OUT.append(" ".join(str(v) for v in a))


def main():
    z, Q = SH.shots("SW")
    for q in Q:
        q["hm"] = None
        if q["hit"]:
            q["n"] = next(h["n"] for h in z.hits if h["t"] == q["ht"])
    C.attach(z, Q)
    z.Qh = [q for q in Q if q["hit"]]
    rows = PO.choices(z)
    for r in rows:
        i = z.at(r["t"])
        y = z.y[i]
        for o in r["o"]:
            o["add"] = 0
            if "jump-shot" not in o["name"] or o.get("x_end") is None:
                continue
            m = next((m for m in z.mobs[i] if m[0] == o["target"] and m[5] in B.LIVE), None)
            if m is None or abs(m[3] - y) > 110 or W.brain_left(z, dict(i=i, o=o, opts=r["o"], rho=r["rho"])) == 1:
                continue
            f = lambda h: max(0.0, abs(W.walk(z, m, h) - o["x_end"]) - m[4]) <= 30  # noqa: E731
            o["add"] = int(f(0.35)) - int(f(0.9))
        for o in r["o"]:
            o["t2"] = max(0, (o.get("touch") or 0) + o["add"])
    nh = np.array([len(q["hits"]) for q in rows], float)
    blk = np.array([int(q["t"] // 60) for q in rows])
    rng = np.random.default_rng(1)
    BB = [rng.choice(np.unique(blk), len(np.unique(blk))) for _ in range(1500)]
    shot = lambda o: "shot" in o["name"]  # noqa: E731

    def price(x, key):
        return lambda o, q: o["u"] - (x * (o.get(key) or 0) - 4.8 * (o.get("touch") or 0)) / PO.TAU

    def hard(key):
        return lambda o, q: -60.0 if o.get(key) and any(not p.get(key) for p in q["o"]) else o["u"]
    base = None
    for nm, f in (("as it was", lambda o, q: o["u"]), ("price x 1.5", price(7.2, "touch")), ("price x 2", price(9.6, "touch")), ("hard rule (nothing with a touch while anything else is there)", hard("touch")), ("better count", price(4.8, "t2")), ("better count + price x 1.5", price(7.2, "t2")),
                  ("better count + price x 2", price(9.6, "t2")), ("better count + hard rule", hard("t2"))):
        P = [PO.draw(q, f) for q in rows]
        P0 = [PO.draw(q, lambda o, _: o["u"]) for q in rows]
        w = np.array([min(20.0, p[q["j"]] / max(p0[q["j"]], 1e-9)) for p, p0, q in zip(P, P0, rows)])
        y = nh * w
        bs = np.array([sum((nh - y)[blk == b].sum() for b in bb) for bb in BB]) / z.play_h
        avoided = float((nh * (1 - np.minimum(w, 1))).sum())
        n0 = float(np.where(nh == 0, 1 - np.minimum(w, 1), 0).sum())
        cost = sum(p[i] for p, q in zip(P, rows) for i, o in enumerate(q["o"]) if not shot(o))
        base = base or cost
        pr(f"{nm:62} hits {y.sum():5.1f}, saved an hour {(nh.sum() - y.sum()) / z.play_h:5.1f} [{np.percentile(bs, 5):.0f}, {np.percentile(bs, 95):.0f}] | the hits' own choices not made {avoided:4.1f}, other choices changed {n0:5.1f} | shots given up for a wait / walk {cost - base:5.1f} of 744")
    R = [q for q in Q if q.get("o")]
    for q in R:
        q["i"] = z.at(q["tdec"])
        r = next(r for r in rows if r["t"] == q["tdec"])
        o = r["o"][r["j"]]
        q["t2"], q["ok"] = o["t2"], K.room(z, q["tdec"])[0]
    pr("\nBACK OFF where the shot chosen is flagged and a side has room")
    for nm, k in (("as counted today", lambda q: q["o"]["touch"]), ("with the better count", lambda q: q["t2"])):
        v = [q for q in R if (k(q) or 0) >= 1]
        w = [q for q in v if q["ok"]]
        s = sum(q["hit"] for q in w)
        pr(f"   {nm}: flagged {len(v)}, hits {sum(q['hit'] for q in v)}; with room {len(w)}, hits {s} {[q['n'] for q in w if q['hit']]} -> saved {s - len(w) * 8 / 348:.1f} = {(s - len(w) * 8 / 348) / z.play_h:.0f} an hour, for {len(w)} walks = {len(w) * 0.7 / z.play_h / 36:.1f} % of play")
    pr("\nhits by the first cause: ", {k: [q["n"] for q in R if q["hit"] and f(q)] for k, f in (("touch priced, taken anyway", lambda q: q["o"]["touch"]), ("missed: target walked on past our star", lambda q: not q["o"]["touch"] and q["t2"]), ("neither", lambda q: not q["o"]["touch"] and not q["t2"]))})
    (V.LIVE_DIR / "rules.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
