"""PART A: the moments after which the bot is said to "stop to think", and the budget of a minute of play, bot and user by one reader (stall_lib.py; the picture's clock).

    python tools/brain/stall_moments.py            -> stalls/moments.json, moments.txt

CLASSES of every 1/60 s of play, the first that fits (`grid`):
  swing       a cast's swing runs (its key .. + 0.6 s with Claw Booster, 0.7 without), or a punch's (stall_lib.py; the user's: `next cast` counts them too)
  buff        a buff's key .. + 0.6 s
  rope        on a rope: `rope still` = moved < 3 px up / down in the 0.2 s about it, else `rope move`
  thrown      in the air within 1.0 s of a hit's contact, no jump key since
  air         any other flight with no swing running
  walk        on the ground, a walk key down or |speed| > 40 px/s; `walk+` with a mob to shoot (`SHOOT`), `walk-` with none
  stand       on the ground, none of these: `stand+` / `stand-` in the same way. A jump or attack key may be down (its first 0.05-0.1 s)
SHOOT         a live mob, its body within 400 px sideways and -130..+80 px of our feet (mv_a_lib's `shootable`)
DEAD          no key down, no swing, no buff, on the ground or on a rope (in the air nothing can be done). DEAD in the air is told apart: `idle air`
"""
import json
import sys
from collections import Counter, defaultdict

import numpy as np

import stall_lib as Z

G = 1 / 60
NAMES = ("rest", "swing", "buff", "rope move", "rope still", "thrown", "air", "walk+", "walk-", "stand+", "stand-")
R, UP, DOWN = 400.0, -130.0, 80.0


def hold(z, roles, t):
    out = np.zeros(len(t), bool)
    for a, b, r in z.K:
        if r in roles:
            out[np.searchsorted(t, a):np.searchsorted(t, b)] = True
    return out


def grid(z):
    if hasattr(z, "gr"):
        return z.gr
    t = np.arange(z.T[0], z.T[-1], G)
    i = np.clip(np.searchsorted(z.T, t + 1e-6) - 1, 0, len(z.T) - 1)
    g = z.gr = type("Grid", (), {})()
    g.t, g.i = t, i
    g.play = z.play[i] & (t - z.T[i] < 0.25)
    n, pl = len(t), z.pl[i]
    g.near, g.near100 = np.zeros(len(z.T), int), np.zeros(len(z.T), int)
    g.gap = np.full(len(z.T), 1e9)
    for k, q in enumerate(z.mobs):
        for m in q:
            if m[5] in Z.B.LIVE:
                d, dy = abs(m[2] - z.x[k]) - m[4], m[3] - z.y[k]
                if d <= R and UP <= dy <= DOWN:
                    g.near[k] += 1
                    if abs(dy) < 60:
                        g.gap[k] = min(g.gap[k], max(0, d))
                        g.near100[k] += d <= 100 - m[4] / 2
    g.shoot = g.near[i] > 0
    sw, bf = np.zeros(n, bool), np.zeros(n, bool)
    for c in z.C:
        sw[np.searchsorted(t, c[0]):np.searchsorted(t, c[0] + c[1])] = True
    for a, b in getattr(z, "P", ()):
        sw[np.searchsorted(t, a):np.searchsorted(t, a + b)] = True
    for a in z.bufft:
        bf[np.searchsorted(t, a):np.searchsorted(t, a + 0.6)] = True
    walk = hold(z, ("left", "right"), t)
    g.key = hold(z, ("left", "right", "up", "down", "jump", "attack", "buff"), t)
    x, y = np.interp(t, z.T, z.x), np.interp(t, z.T, z.y)
    v = np.zeros(n)
    v[6:-6] = (x[12:] - x[:-12]) / (12 * G)
    vy = np.zeros(n)
    vy[6:-6] = np.abs(y[12:] - y[:-12])
    g.v, g.x, g.y = v, x, y
    th = np.zeros(n, bool)
    jk = np.array([a for a, b, r in z.K if r == "jump"])
    for h in z.hits:
        a, b = h["t"], h["t"] + 1.0
        nxt = jk[jk > a + 0.1]
        if len(nxt):
            b = min(b, nxt[0])
        th[np.searchsorted(t, a):np.searchsorted(t, b)] = True
    air, rope, stand = pl == "a", pl == "r", (pl == "s") | (pl == "")
    c = np.full(n, "", dtype="U10")
    mv = walk | (np.abs(v) > 40)
    for nm, m in (("rest", ~g.play), ("swing", sw), ("buff", bf), ("rope still", rope & (vy < 3)), ("rope move", rope), ("thrown", air & th), ("air", air), ("walk+", mv & g.shoot), ("walk-", mv), ("stand+", stand & g.shoot),
                  ("stand-", stand)):
        c[(c == "") & m] = nm
    g.c, g.sw, g.bf, g.air, g.rope = c, sw, bf, air, rope
    g.dead = g.play & ~g.key & ~sw & ~bf & ~air & (np.abs(v) <= 40)
    g.idle_air = g.play & ~g.key & ~sw & ~bf & air
    return g


def events(z):
    """{kind: [(t, info)]}"""
    g, T = grid(z), z.T
    ev = defaultdict(list)
    ht = np.array([h["t"] for h in z.hits]) if z.hits else np.array([])
    recent = lambda t, s: bool(((ht > t - s) & (ht <= t)).any())                            # noqa: E731
    for h in z.hits:
        i = z.at(h["t"])
        if z.inplay(h["t"]):
            ev["hit"].append((h["t"], dict(mobs=int(g.near100[i]), air=z.pl[z.at(h["t"] - 0.05)] == "a", rope=z.pl[z.at(h["t"] - 0.05)] == "r")))
    for e in z.E:
        if e["top"] and e["up"] and z.inplay(e["t"]) and not recent(e["t"] + 0.1, 1.0):
            ev["rope's top"].append((e["t"], dict(on=e["on"])))
    shot = {c[3]["f"]: c for c in z.C if c[3]["f"] is not None}
    for k, f in enumerate(z.F):
        if f["rope"] or not z.inplay(f["t1"]) or recent(f["t1"], f["t1"] - f["t0"] + 0.4) or T[f["i1"]] - T[f["i1"] - 1] > 0.1:
            continue
        if f["a"] != f["b"] and abs(f["dy"]) > 12:
            ev["another floor"].append((f["t1"], dict(dy=f["dy"], shot=k in shot)))
        elif k in shot:
            ev["after a jump-shot"].append((f["t1"], dict(free=max(f["t1"], shot[k][0] + shot[k][1]))))
        elif f["t1"] - f["t0"] > 0.3:
            ev["after a hop"].append((f["t1"], {}))
    for c in z.C:
        t = c[0] + c[1]
        if z.inplay(t) and not recent(t, 1.2):
            i = z.at(t)
            if g.near[i]:
                ev["swing's end, a mob there"].append((t, dict(kind=c[2], near=int(g.near[i]))))
    s = g.near > 0
    k = 1
    while k < len(T):
        if s[k] and not s[k - 1]:
            j = k - 1
            while j >= 0 and not s[j]:
                j -= 1
            if T[k] - T[max(j, 0)] >= 1.0 and z.inplay(T[k]) and s[k:z.at(T[k] + 0.2)].all() and not recent(T[k], 1.0):
                ev["a mob comes into reach"].append((T[k], dict(rope=z.pl[k] == "r", air=z.pl[k] == "a")))
        k += 1
    return ev


def answer(z, t, H=2.0):
    """after the moment t: seconds to the next own key-down, the next movement, the next cast; dead s in H; key presses in H"""
    g = grid(z)
    ks = z.ks if hasattr(z, "ks") else setattr(z, "ks", np.array([a for a, b, r in z.K])) or z.ks
    f = lambda a, lim: float(a[np.searchsorted(a, t)] - t) if np.searchsorted(a, t) < len(a) and a[np.searchsorted(a, t)] - t < lim else lim   # noqa: E731
    a, b = np.searchsorted(g.t, t), np.searchsorted(g.t, t + H)
    c = g.c[a:b]
    m = np.flatnonzero(np.isin(c, ("walk+", "walk-")) | ((c == "air")))
    return dict(key=f(ks, 6), move=float(m[0] * G) if len(m) else H, cast=f(getattr(z, "cta", z.ct), 10), dead=float(g.dead[a:b].sum() * G), presses=int(((ks >= t) & (ks < t + H)).sum()), shoot=bool(g.near[z.at(t)] > 0),
                stand=float(np.isin(c, ("stand+", "stand-")).sum() * G), rope=float(np.char.startswith(c.astype(str), "rope").sum() * G), swing=float((c == "swing").sum() * G))


def pc(v):
    return "%5.2f %5.2f %5.2f" % tuple(np.percentile(v, [10, 50, 90])) if len(v) else "   -     -     -  "


def main():
    out = {}
    print("THE BUDGET, seconds a minute of play")
    B = {}
    for s in Z.BOTS + Z.USERS:
        z = Z.load(s)
        g = grid(z)
        n = g.play.sum()
        B[s] = {k: 60 * float(((g.c == k) & g.play).sum()) / n for k in NAMES[1:]}
        B[s]["DEAD (no key)"] = 60 * float(g.dead.sum()) / n
        B[s]["idle air (no key)"] = 60 * float(g.idle_air.sum()) / n
    print(f"{'':20s}" + "".join(f"{s:>8s}" for s in B))
    for k in B["H7"]:
        print(f"{k:20s}" + "".join(f"{B[s][k]:8.2f}" for s in B))
    out["budget"] = B
    split = {"hit, one mob near, from the ground": ("hit", lambda i, a: i["mobs"] <= 1 and not i["air"] and not i["rope"]), "hit, one mob near, in the air": ("hit", lambda i, a: i["mobs"] <= 1 and i["air"]),
             "hit, two or more, from the ground": ("hit", lambda i, a: i["mobs"] > 1 and not i["air"] and not i["rope"]), "hit, two or more, in the air": ("hit", lambda i, a: i["mobs"] > 1 and i["air"]),
             "hit, all": ("hit", lambda i, a: not i["rope"]), "rope's top, a mob to shoot": ("rope's top", lambda i, a: a["shoot"]), "rope's top, none": ("rope's top", lambda i, a: not a["shoot"]),
             "another floor, a mob to shoot": ("another floor", lambda i, a: a["shoot"]), "another floor, none": ("another floor", lambda i, a: not a["shoot"]),
             "after a jump-shot, a mob to shoot": ("after a jump-shot", lambda i, a: a["shoot"]), "after a jump-shot, none": ("after a jump-shot", lambda i, a: not a["shoot"]),
             "after a hop, a mob to shoot": ("after a hop", lambda i, a: a["shoot"]), "swing's end, a mob there": ("swing's end, a mob there", lambda i, a: True), "a mob comes into reach, on the ground": ("a mob comes into reach", lambda i, a: not i["rope"] and not i["air"]),
             "a mob comes into reach, air or rope": ("a mob comes into reach", lambda i, a: i["rope"] or i["air"])}
    rows = {}
    for s in Z.BOTS + Z.USERS:
        z = Z.load(s)
        for k, v in events(z).items():
            rows[s, k] = [(t, i, answer(z, t)) for t, i in v]
    print("\nTHE MOMENTS: n (a minute) | p10 p50 p90 of: next key | next movement | next cast | dead s in 2 s (mean) | standing s in 2 s (mean) | presses in 2 s (mean)")
    for nm, (k, f) in split.items():
        print(nm)
        for s in Z.BOTS + Z.USERS:
            q = [(t, i, a) for t, i, a in rows.get((s, k), []) if f(i, a)]
            v = {x: [a[x] for _, _, a in q] for x in ("key", "move", "cast", "dead", "stand", "presses")}
            m = {x: np.mean(v[x]) if q else 0 for x in v}
            print(f"   {s} {len(q):5d} ({len(q) / Z.load(s).min:5.2f}) | {pc(v['key'])} | {pc(v['move'])} | {pc(v['cast'])} | {pc(v['dead'])} ({m['dead']:.2f}) | {m['stand']:.2f} | {m['presses']:.1f}")
            out.setdefault("moments", {}).setdefault(nm, {})[s] = [(round(t, 3), {a: (bool(b) if isinstance(b, (bool, np.bool_)) else round(float(b), 3) if isinstance(b, (int, float, np.floating)) else b) for a, b in i.items()}, a) for t, i, a in q]
    json.dump(out, open(Z.OUT / "moments.json", "w", encoding="utf-8"), default=float)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
