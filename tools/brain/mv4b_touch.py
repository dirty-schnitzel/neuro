"""PLAN-movement MV-4b part 3: WHAT HORIZON THE FORECAST OF A MOB'S PLACE HELPS AT, on the jump-shots of two live hunts (HH = 20261226_005614_card_hunt_1, L1) and of the
user on the same maps (N5, K1).

    python tools/brain/mv4b_touch.py            prints; -> mv4b/touch.txt
    python tools/brain/mv4b_touch.py built      THE BUILT RULE on the two hunts: their looks and keys through the real Combat goal in open loop, with the switch (config
                                                touch_ahead_s) off and on; at each travelling shot's own choice the touch of the option that was taken.
                                                The mobs' HP meters are not in a hunt's record: a mob the log says was hit n times has 1 - n / its blows left, from 0.5 s after
                                                the cast on

A shot = cf_bot_shots.py's jump-shots on one floor, TRAVELLING or IN PLACE. For the bot the look is the one it was chosen on and our end the brain's own `x_end`; for the user the look
0.45 s before the take-off (where the bot chooses) and the take-off + one hop. A SURVIVOR = not dying within 0.95 s of the key (seen afterwards). Each is walked on for min(the time to the
landing, H) at its speed over the last 0.3 s, turned at its floor's ends (Combat's `walked`); one that stands (under SLOW) or was just hit (state "hit") stays. FLAGGED: a body within `margin`
of our end. TRUE: at the real landing a survivor's body within 30 px. Beside them the hits.
"""
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import cf_bot_lib as B  # noqa: E402
import cf_bot_shots as SH  # noqa: E402
import mv4b_lib as L  # noqa: E402

SLOW, OUT = 15.0, []


def pr(*a):
    print(*a, flush=True)
    OUT.append(" ".join(map(str, a)))


def walked(x, v, lo, hi, t):
    """Where a mob walking at v from x is after t s, turned at its floor's ends."""
    if hi - lo < 1.0:
        return x
    p = (min(max(x, lo), hi) + v * t - lo) % (2 * (hi - lo))
    return lo + (p if p <= hi - lo else 2 * (hi - lo) - p)


def cases(s):
    z, Q = SH.shots(s)
    out = []
    for q in Q:
        if z.bot and q["go"]:
            if q.get("x_end") is None:
                continue
            t, x = q["tdec"], q["x_end"]
        else:
            t, x = q["t0"] - 0.45, q["xl"]
        j, yf = z.at(t), z.y[z.at(q["t0"])]
        ms = []
        for m in z.mobs[j]:
            if m[5] not in B.LIVE or abs(m[3] - yf) > 40 or z.die.get(m[0], 1e9) <= q["t"] + 0.95:
                continue
            ends = [(v[0][0], v[0][-1]) for v in z.lines.values() if v[0][0] - 5 <= m[2] <= v[0][-1] + 5 and abs(np.interp(m[2], v[0], v[1]) - m[3]) < 14]
            lo, hi = max(ends, key=lambda e: e[1] - e[0]) if ends else (m[2] - 1e6, m[2] + 1e6)
            ms.append((m[2], m[4], m[6] if abs(m[6]) >= SLOW and m[5] != "hit" else 0.0, lo, hi))
        out.append(dict(go=q["go"], x=x, dt=q["t1"] - t, ms=ms, true=q["g"] < 30, hit=q["hit"], touch=q.get("touch")))
    return out


def built(s, ahead: float, land: float):
    """[(the shot, the touch of the option taken, as this checkout's Combat prices it with that horizon and that margin at a landing)]"""
    import bisect
    import json
    from types import SimpleNamespace

    import mv4b_stars as M
    from replay_brain import Speeds
    from replay_combat import hands_lib
    from neuro.brain.utility import Utility
    from neuro.brain.utility import style as styles
    from neuro.config import Config
    from neuro.humanize import Humanizer
    c0, look, under = M.goal(s, HERE.parents[1])
    who, at, _ = L.WHO[s]
    cfg = Config()
    cfg.utility.touch_ahead_s, cfg.utility.touch_land_px = ahead, land
    b = Utility(cfg, c0.registry, c0.profile, styles.load("user"), Humanizer(0.0, 1), at, look.graph, 1.0, hands=hands_lib())
    c = b.combat
    c.live = False
    _, Q = SH.shots(s)
    want = sorted((q for q in Q if q["go"] and q.get("x_end") is not None), key=lambda q: q["tdec"])
    keys = sorted(map(json.loads, open(L.RUNS / L.HUNTS[s] / "keys.jsonl", encoding="utf-8")), key=lambda e: e["t"])
    keys = [{"t": e["t"], "key": e["key"], "down": e["down"]} for e in keys]
    log, hurt = (L.RUNS / L.HUNTS[s] / "log.txt").read_text(encoding="utf-8", errors="replace"), {}
    for a, i in re.findall(r"cast at ([\d.]+) s: [^\n]*? at mob (\d+) -> hit", log):
        hurt.setdefault(int(i), []).append(float(a) + 0.5)
    left = lambda i, kind, t: None if not (h := sum(a <= t for a in hurt.get(i, ()))) else max(0.05, 1.0 - h / (c._casts_of(kind) or 2.0))      # noqa: E731
    kt, k, speeds, floor, n, out, was = [e["t"] for e in keys], 0, Speeds(), 0, 0, [], None
    for r in L.load(s):
        t, us = r["t"], r["us"]
        k1 = bisect.bisect_right(kt, t)
        now, k = keys[k:k1], k1
        if us and us[0] is not None:
            node = under(us[0], us[1])
            floor = node if us[2] == "stand" else floor or node
            vx = 0.0 if was is None or t - was[0] > 0.2 else (us[0] - was[1]) / (t - was[0])
            was = (t, us[0])
            state = {"seen": True, "x": us[0], "y": us[1], "place": us[2], "node": node, "from_node": floor, "facing": us[3], "vx": vx, "vy": 0.0,
                     "hp": [r["hp"], r["hp_max"]] if r["hp"] is not None else None, "mp": [r["mp"], r["mp_max"]] if r["mp"] is not None else None, "exp": r["exp"], "slots": {}}
        else:
            state = {"seen": False, "slots": {}}
        ms = [SimpleNamespace(id=m[0], kind=m[1], x=m[2], y=m[3], node=under(m[2], m[3]), state=m[5], seen=m[6], hp=left(m[0], m[1], t), confirmed=True, vx=speeds.of(t, m[0], m[2], m[6])) for m in r["mobs"]]
        b.step(t, state, ms, now, [])
        while n < len(want) and want[n]["tdec"] <= t + 1e-6:
            o = next((o for o in c.opts if o.name == want[n]["name"]), None)
            out.append((want[n], None if o is None else o.data["touch"]))
            n += 1
    return out


def grade_built():
    from concurrent.futures import ProcessPoolExecutor
    from neuro.config import Config
    u = Config().utility
    ways = list(dict.fromkeys([(0.0, 0.0), (u.touch_ahead_s, u.touch_land_px), *((h, m) for m in (20.0, 30.0) for h in (0.45, 0.6, 0.75, 0.9))]))
    with ProcessPoolExecutor(4) as ex:
        jobs = {(s, w): ex.submit(built, s, *w) for s in ("HH", "L1") for w in ways}
        got = {k: f.result() for k, f in jobs.items()}
    for s in ("HH", "L1"):
        same = [k for k in range(len(got[s, ways[0]])) if all(got[s, w][k][1] is not None for w in ways)]
        Q = [got[s, ways[0]][k][0] for k in same]
        pr(f"== BUILT, {B.WHO[s]}: {len(got[s, ways[0]])} travelling shots, the one taken on offer again every way at {len(same)}; {sum(q['g'] < 30 for q in Q)} landings under 30 px, "
           f"{sum(q['hit'] for q in Q)} hits; the hunt's own record flags {sum((q['touch'] or 0) >= 1 for q in Q)}, {sum((q['touch'] or 0) >= 1 and q['g'] < 30 for q in Q)} of them true")
        n0 = None
        for w in ways:
            f = [bool(got[s, w][k][1]) for k in same]
            n0 = sum(f) if n0 is None else n0
            true = sum(a and q["g"] < 30 for a, q in zip(f, Q))
            pr(f"   {'the present body, 20 px (before)' if not w[0] else f'walked on {w[0]:.2f} s, {w[1]:.0f} px'}{' = AS SET' if w == ways[1] else '':9}: flagged {sum(f):3} ({sum(f) / max(n0, 1) - 1:+.0%}), "
               f"true {true:3} ({true / max(1, sum(q['g'] < 30 for q in Q)):.0%}), hits {sum(a and q['hit'] for a, q in zip(f, Q))}")
    (L.OUT / "touch_built.txt").write_text("\n".join(OUT), encoding="utf-8")


def main():
    if sys.argv[1:] == ["built"]:
        return grade_built()
    for s in ("HH", "L1", "N5", "K1"):
        C = cases(s)
        for go in (True, False):
            G = [c for c in C if c["go"] == go]
            n1, h1 = sum(c["true"] for c in G), sum(c["hit"] for c in G)
            pr(f"== {B.WHO[s]}, {'travelling' if go else 'in place'}: {len(G)} shots, {n1} really landed under 30 px of a survivor, {h1} hits; choice -> landing p50 "
               f"{np.median([c['dt'] for c in G]):.2f} s" + (f"; the brain's own touch: {sum((c['touch'] or 0) >= 1 for c in G)} flags, {sum(c['true'] and (c['touch'] or 0) >= 1 for c in G)} true"
                                                         if G and G[0]["touch"] is not None else ""))
            for margin in (20, 30):
                row = []
                for H in (0.0, 0.3, 0.45, 0.6, 0.75, 0.9, 1.2):
                    f = [any(abs(walked(x, v, lo, hi, min(H, c["dt"])) - c["x"]) <= half + margin for x, half, v, lo, hi in c["ms"]) for c in G]
                    row.append(f"{H:4.2f}: {sum(f):3} / {sum(a and c['true'] for a, c in zip(f, G)):2} / {sum(a and c['hit'] for a, c in zip(f, G)):2}")
                pr(f"   margin {margin}, horizon s: flags / true / hits   " + " | ".join(row))
    (L.OUT / "touch.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
