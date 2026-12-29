"""THE MOB WE SHOOT AT DOES NOT WALK ON: our star reaches it before we land, it stops and is pushed back. MV-4b's landing forecast walks every mob on for up to 0.9 s, the target too.

    python tools/brain/cf_live_walk.py        -> careful/live/walk.txt

Every jump-shot of SW with its choice. The mob's place at our landing foretold from the choice: walked on (its speed over the last 0.3 s, turned at its floor's ends) for `h` s, then standing.
TARGET = the shot's own; OTHER = the other living bodies on our height within 250 px. Survivors only (not dying within 0.95 s of the key).
The re-count: touch = survivors by the brain's own count (its touch where nothing changes) whose body is within 30 px (a jump-shot) of x_end; the rule: target walked `ht` s, others 0.9 s.
"""
import cf_live_choice as C
import cf_live_lib as V
import cf_live_policy as PO
import cf_live_table as T
import numpy as np

import cf_bot_shots as SH

B = V.B
OUT = []


def pr(*a):
    print(*a, flush=True)
    OUT.append(" ".join(str(v) for v in a))


def ends_of(z, m):
    f = z.floor_at(round(m[2]), round(m[3]))
    return z.ends(f) if f >= 0 else (-1e9, 1e9)


def walk(z, m, h):
    v = m[6] or 0.0
    if abs(v) < 15 or h <= 0:
        return m[2]
    lo, hi = ends_of(z, m)
    x = m[2] + v * h
    return 2 * hi - x if x > hi else 2 * lo - x if x < lo else x


def main():
    z, Q = SH.shots("SW")
    for q in Q:
        q["hm"] = None
        if q["hit"]:
            h = next(h for h in z.hits if h["t"] == q["ht"])
            q["n"] = h["n"]
            j = z.at(h["t"])
            q["hm"] = next((m for i in range(j, max(0, j - 12), -1) for m in z.mobs[i] if m[0] == h["mob"]), None)
    C.attach(z, Q)
    R = [q for q in Q if q.get("o")]
    er = {"target": [], "other": []}
    for q in R:
        i, j = z.at(q["tdec"]), z.at(q["t1"])
        q["i"] = i
        y = q_y = z.y[z.at(q["t0"])]
        for m in z.mobs[i]:
            if m[5] not in B.LIVE or z.die.get(m[0], 1e9) <= q["t"] + 0.95 or abs(m[3] - y) > 60 or abs(m[2] - z.x[i]) > 250:
                continue
            e = next((w for w in z.mobs[j] if w[0] == m[0] and w[5] in B.LIVE), None)
            if e is None:
                continue
            er["target" if m[0] == q["o"]["target"] else "other"].append([abs(walk(z, m, h) - e[2]) for h in (0, .2, .35, .5, .7, .9)] + [abs(m[6] or 0) >= 15, (e[2] - m[2]) * np.sign(m[6] or 1), z.T[j] - z.T[i]])
        _ = q_y
    pr("where a surviving mob is at our landing: |foretold - real| px p50 / p90, share within 30 px, by how long it is walked on")
    for k, v in er.items():
        v = np.array(v, float)
        w = v[v[:, 6] > 0]
        pr(f"  {k:7} n {len(v)} (walking {len(w)}); choice to landing p50 {np.median(v[:, 8]):.2f} s; the walking ones really went {np.round(np.percentile(w[:, 7], [10, 50, 90]))} px on")
        for c, h in enumerate((0, .2, .35, .5, .7, .9)):
            pr(f"      walked {h:.2f} s: walking ones {np.median(w[:, c]):4.0f} / {np.percentile(w[:, c], 90):4.0f}, within 30 px {np.mean(w[:, c] <= 30):.0%}")
    # the touches counted again
    rows = []
    for r in z.R:
        for c in r["ch"] or []:
            if c.get("goal") == "combat" and c.get("chosen"):
                o = [dict(p) for p in r["opts"] or [] if p.get("p") is not None and p.get("u") is not None]
                jx = next((i for i, p in enumerate(o) if p["name"] == c["chosen"]), None)
                if jx is not None:
                    rows.append(dict(t=r["t"], o=o, j=jx, rho=r["rho"], hits=[]))

    def count(i, o, ht):
        """bodies within 30 px of x_end: (the target 0 / 1, the others)"""
        a = b = 0
        y = z.y[i]
        for m in z.mobs[i]:
            if m[5] in B.LIVE and abs(m[3] - y) < 110:
                tg = m[0] == o["target"]
                n = max(0.0, abs(walk(z, m, ht if tg else 0.9) - o["x_end"]) - m[4]) <= 30
                a, b = a + (n and tg), b + (n and not tg)
        return a, b
    left1 = lambda o: "in place" in o["name"] and False  # noqa: E731,F841
    for ht in (0.9, 0.35, 0.2, 0.0):
        n = tp = hh = 0
        new = []
        for q in R:
            a, b = count(q["i"], q["o"], ht)
            a9, _ = count(q["i"], q["o"], 0.9)
            # the brain knows whether this star kills the target (its count: left 1): its casts left = the kind's EXP / gain a cast (in place, ground: gain0 = EXP / left)
            lf = q["left"] = brain_left(z, q)
            t = (q["o"]["touch"] or 0) + ((a - a9) if lf != 1 else 0)
            f = t >= 1
            real = q["g"] < 30 or q["hit"]
            n, tp, hh = n + f, tp + (f and real), hh + (f and q["hit"])
            if f and not q["o"]["touch"] and q["hit"]:
                new.append(q["n"])
        pr(f"  the target walked {ht:.2f} s: jump-shots chosen that would be flagged {n} of {len(R)}, really near or hit {tp} of {sum(q['g'] < 30 or q['hit'] for q in R)}, hits {hh} of {sum(q['hit'] for q in R)}; hits newly seen {new}")
    return z, R


def brain_left(z, q):
    """the casts the target still needs by the brain's count before this one: from the option's worth, chance x EXP / left (+ the walk a moving hop saves: up to 0.56 s x rho)"""
    o = q["o"]
    e = 58.0 if next((m[1] for m in z.mobs[q["i"]] if m[0] == o["target"]), 29) == 29 else 39.0
    same = [p for p in q["opts"] if p.get("target") == o["target"] and p["name"].split()[0] in ("jump-shot", "ground") and p.get("gain0")]
    g = max((p["gain0"] for p in same), default=(o["gain0"] or 0) - (0.3 * q["rho"] if o["name"].startswith("moving") else 0))
    return 1 if g > 0.75 * e else 2 if g > 0.40 * e else 3


if __name__ == "__main__":
    main()
    (V.LIVE_DIR / "walk.txt").write_text("\n".join(OUT), encoding="utf-8")
