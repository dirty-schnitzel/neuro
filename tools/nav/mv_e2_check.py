"""Movement plan, wave 2, measurement E2: does the move detector name a card capture's moves rightly? Case sheets (mv_e_cases'
tiles), a few of every kind and evenly over the capture, and the misses.

    python tools/nav/mv_e2_check.py K1 K2       # -> E2/cases/moves_<cap>.png, misses_<cap>.png + a print of the list
"""
import collections
import random
import sys

import mv_e2_lib as Z

WANT = (("rope_up", 5), ("rope_up_off", 3), ("rope_down", 2), ("drop", 3), ("jump_up", 2), ("jump_across", 1), ("jump_off", 2), ("fall", 2))

if __name__ == "__main__":
    names = sys.argv[1:]
    E = Z.use(names)
    import mv_e_cases as K
    import mv_e_fail as F
    import mv_e_moves as M
    (Z.OUT / "cases").mkdir(parents=True, exist_ok=True)
    for s in names:
        u = E.load(s)
        rnd = random.Random(7)
        by = collections.defaultdict(list)
        for m in u.moves:
            if m["src"] != m["dst"]:
                by[M.group(m)].append(m)
        ts = []
        for g, n in WANT:
            for m in sorted(rnd.sample(by[g], min(n, len(by[g]))), key=lambda m: m["t0"]):
                ts.append(K.tile(u, m["a"], m["b"], f"{len(ts) + 1}. {s} {m['t0'] - u.T[0]:.1f}s {m['src']}>{m['dst']} {g} {m['secs']:.2f}s", m["tc"]))
        K.sheet(ts, Z.OUT / "cases" / f"moves_{s}.png")
        ms = [r for r in F.rope_attempts(u) if not r["ok"]]
        K.sheet([K.tile(u, r["a"], r["b"], f"{i + 1}. {s} {r['t']:.1f}s {r['why']} {r['dmin']:.0f}px then "
                        f"{r['then_s'] and round(r['then_s'], 1)}") for i, r in enumerate(ms[:20])], Z.OUT / "cases" / f"misses_{s}.png")
        print(s, {k: len(v) for k, v in by.items()}, "misses", len(ms))
