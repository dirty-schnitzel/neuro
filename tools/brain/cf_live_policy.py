"""WHAT ANOTHER RULE WOULD HAVE DONE with SW's own recorded choices, and the difference to CF split into its parts.

    python tools/brain/cf_live_policy.py        -> careful/live/policy.txt

THE SPLIT   jump-shot hits an hour = shots an hour x (travelling share x (near share x hit rate near + far ...) + the same in place); near = the forecast gap at the take-off under 30 px
            (cf_bot_shots.py's d). Each factor's part = its mean effect over every order of exchanging CF's factors for SW's (Shapley).
THE RULES   every choice of the Combat goal the hunt recorded (options with u, touch, x_end and the p each was drawn with), re-drawn: u - (price - 4.8) / tau for each touch. A hit belongs to
            the choice whose action was running at the contact. Expected hits = sum of hit x p_new / p_old (importance weights: what the hunt itself shows for the options the new rule prefers;
            it does not follow the changed place into the next choice). 90 % interval: the choices drawn again in blocks of a minute. EXP: the same weights on `gain0` over the seconds.
  dead   the bodies at x_end the brain did not count because it takes them for dead by the stars in flight + this one: a mob 1 cast from death by the count outlives it in 28 % of the cases
"""
import bisect
import itertools
import json

import cf_live_choice as C
import cf_live_lib as V
import cf_live_table as T
import numpy as np

import cf_bot_shots as SH

B = V.B
TAU = 2.9
OUT = []


def pr(*a):
    print(*a, flush=True)
    OUT.append(" ".join(str(v) for v in a))


def factors(s):
    z, Q = SH.shots(s)
    f = dict(shots=len(Q) / z.play_h)
    G, P = [q for q in Q if q["go"]], [q for q in Q if not q["go"]]
    f["travel"] = len(G) / len(Q)
    for nm, v in (("t", G), ("p", P)):
        n = [q for q in v if q["d"] < 30]
        r = [q for q in v if q["d"] >= 30]
        f[nm + "_near"] = len(n) / len(v)
        f[nm + "_hit_near"] = sum(q["hit"] for q in n) / len(n)
        f[nm + "_hit_far"] = sum(q["hit"] for q in r) / len(r)
    return f


def lam(f):
    a = lambda k: f[k + "_near"] * f[k + "_hit_near"] + (1 - f[k + "_near"]) * f[k + "_hit_far"]  # noqa: E731
    return f["shots"] * (f["travel"] * a("t") + (1 - f["travel"]) * a("p"))


def split(a, b):
    """b -> a"""
    parts = [("shots an hour", ["shots"]), ("more travelling, less in place", ["travel"]), ("lands near a survivor more often", ["t_near", "p_near"]), ("hit more often when near", ["t_hit_near", "p_hit_near"]), ("hit when forecast far", ["t_hit_far", "p_hit_far"])]
    e = np.zeros(len(parts))
    n = 0
    for o in itertools.permutations(range(len(parts))):
        f = dict(b)
        y = lam(f)
        for i in o:
            for k in parts[i][1]:
                f[k] = a[k]
            e[i] += lam(f) - y
            y = lam(f)
        n += 1
    return [(parts[i][0], e[i] / n) for i in range(len(parts))]


def choices(z):
    rows = []
    for k, r in enumerate(z.R):
        for c in r["ch"] or []:
            if c.get("goal") != "combat" or not c.get("chosen"):
                continue
            o = [dict(p) for p in r["opts"] or [] if p.get("p") is not None and p.get("u") is not None]
            j = next((i for i, p in enumerate(o) if p["name"] == c["chosen"]), None)
            if j is not None:
                rows.append(dict(t=r["t"], k=k, o=o, j=j, rho=r["rho"], hits=[]))
    ts = [q["t"] for q in rows]
    left = []
    for h in z.hits:
        i = bisect.bisect_right(ts, h["t"] - 0.05) - 1
        # a choice for the NEXT shot is made up to 0.4 s before the landing: the hit is the action's that was running
        n = z.at(h["t"])
        q = next((q for q in getattr(z, "Qh", []) if q["ht"] == h["t"]), None)
        if q is not None and q.get("tdec") is not None:
            i = ts.index(q["tdec"])
        if i < 0 or h["t"] - ts[i] > 2.5 or h["eye"] in ("D", "R"):
            left.append(h["n"])
            continue
        rows[i]["hits"].append(h["n"])
        _ = n
    pr("choices", len(rows), "with a hit", sum(bool(q["hits"]) for q in rows), "hits not put to a choice (ways down, ropes, a go)", left)
    return rows


def bodies(z, q):
    """for each option: the living bodies within 30 px of x_end, each walked on 0.9 s, less those the brain priced"""
    i = z.at(q["t"])
    y = z.y[i]
    for o in q["o"]:
        o["dead"] = 0
        if "shot" not in o["name"] or o.get("x_end") is None:
            continue
        pad = 30.0 if "jump" in o["name"] else 4.0
        n = 0
        for m in z.mobs[i]:
            if m[5] in B.LIVE and abs(m[3] - y) < 100:
                x = m[2] + (m[6] or 0.0) * 0.9
                n += max(0.0, abs(x - o["x_end"]) - m[4]) <= pad
        o["dead"] = max(0, n - (o.get("touch") or 0))


def draw(q, f):
    u = np.array([f(o, q) for o in q["o"]], float)
    p = np.exp(u - u.max())
    return p / p.sum()


def rules():
    base = lambda o, q: o["u"]  # noqa: E731

    def price(x, dead=0.0):
        return lambda o, q: o["u"] - ((x - 4.8) * (o.get("touch") or 0) + x * dead * o["dead"]) / TAU

    def hard(shots_only):
        def f(o, q):
            free = [p for p in q["o"] if not p.get("touch") and (("shot" in p["name"]) if shots_only else True)]
            return -60.0 if (o.get("touch") and free) else o["u"]
        return f

    def onto(o, q):                                           # no jump-shot onto any living body (dead by our count or not) while a shot without one is there
        bad = lambda p: bool(p.get("touch") or p["dead"])  # noqa: E731
        free = any(not bad(p) for p in q["o"])
        return -60.0 if bad(o) and "shot" in o["name"] and free else o["u"]

    def moving_onto(o, q):
        bad = lambda p: bool(p.get("touch") or p["dead"])  # noqa: E731
        return -60.0 if bad(o) and o["name"].startswith("moving") and len(q["o"]) > 1 else o["u"]
    return [("as it was", base), ("price 7.2 s (x 1.5)", price(7.2)), ("price 9.6 s (x 2)", price(9.6)), ("price 14.4 s (x 3)", price(14.4)), ("hard: no touch while another SHOT has none", hard(True)),
            ("hard: no touch while anything else, the wait too, has none", hard(False)), ("count: a mob 'dead by this star' = 0.28 touch, 4.8 s", price(4.8, 0.28)), ("the same, 9.6 s", price(9.6, 0.28)),
            ("hard: no MOVING shot onto any living body, dead by the count or not", moving_onto), ("hard: no shot at all onto any living body while anything else is there", onto)]


def main():
    F = {s: factors(s) for s in ("SW", "CF", "K3")}
    for s, f in F.items():
        pr(s, {k: round(v, 3) for k, v in f.items()}, "jump-shot hits an hour", round(lam(f), 1))
    for b in ("CF", "K3"):
        pr(f"SW less {b}: {lam(F['SW']) - lam(F[b]):.1f} an hour =", "; ".join(f"{n} {v:+.1f}" for n, v in split(F["SW"], F[b])))
    z, Q = SH.shots("SW")
    for q in Q:
        q["hm"] = None
    C.attach(z, Q)
    z.Qh = [q for q in Q if q["hit"]]
    rows = choices(z)
    chk = []
    for q in rows:
        bodies(z, q)
        p = draw(q, lambda o, _: o["u"])
        chk.append(abs(p[q["j"]] - q["o"][q["j"]]["p"]))
    pr("p from u against the recorded p: max difference", round(max(chk), 3))
    blk = np.array([int(q["t"] // 60) for q in rows])
    nh = np.array([len(q["hits"]) for q in rows], float)
    rng = np.random.default_rng(1)
    B_ = [rng.choice(np.unique(blk), len(np.unique(blk))) for _ in range(1500)]
    g = np.array([o["gain0"] if "gain0" in (o := q["o"][q["j"]]) else 0.0 for q in rows])
    shot = lambda o: "shot" in o["name"]  # noqa: E731
    pr(f"\n{'rule':70} hits of {int(nh.sum())} [90 %]  saved an hour | shots taken with a touch, shots, travelling, waits: expected | choices changed for one without a hit")
    for nm, f in rules():
        P = [draw(q, f) for q in rows]
        w = np.array([min(20.0, p[q["j"]] / max(draw(q, lambda o, _: o["u"])[q["j"]], 1e-9)) for p, q in zip(P, rows)])
        y = nh * w
        bs = [sum(y[blk == b].sum() for b in bb) * nh.sum() / max(1, sum(nh[blk == b].sum() for b in bb)) for bb in B_]
        direct = float((nh * np.minimum(w, 1)).sum())
        tch = sum(p[i] for p, q in zip(P, rows) for i, o in enumerate(q["o"]) if shot(o) and o.get("touch"))
        sh = sum(p[i] for p, q in zip(P, rows) for i, o in enumerate(q["o"]) if shot(o))
        mv = sum(p[i] for p, q in zip(P, rows) for i, o in enumerate(q["o"]) if o["name"].startswith("moving"))
        li = sum(p[i] for p, q in zip(P, rows) for i, o in enumerate(q["o"]) if o["name"] in ("linger", "wait"))
        ch = float(np.where(nh == 0, 1 - np.minimum(w, 1), 0).sum())
        gn = sum(p[i] * o.get("gain0", 0.0) for p, q in zip(P, rows) for i, o in enumerate(q["o"]) if shot(o))
        pr(f"{nm:70} {y.sum():5.1f} [{np.percentile(bs, 5):.0f}, {np.percentile(bs, 95):.0f}] {(nh.sum() - y.sum()) / z.play_h:6.1f} | {tch:5.1f} {sh:6.1f} {mv:6.1f} {li:5.1f} | changed {ch:5.1f}, of the hits' own choices kept {direct:.1f} | EXP of the shots chosen {gn:.0f}")
    (V.LIVE_DIR / "policy.txt").write_text("\n".join(OUT), encoding="utf-8")
    json.dump([dict(t=q["t"], hits=q["hits"], chosen=q["o"][q["j"]]["name"], dead=q["o"][q["j"]]["dead"], touch=q["o"][q["j"]].get("touch"), n=len(q["o"])) for q in rows], open(V.LIVE_DIR / "choices.json", "w", encoding="utf-8"))
    return z, rows, Q


if __name__ == "__main__":
    main()
