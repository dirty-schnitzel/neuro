"""2b-2's offline pass, item `lip`: the early jump keys (a gesture's own first jump key-down with the body not free, by
more than the arena's `tol`) of the final state's arena runs, with the casts, keys, plays, landings and touches around
each. Found on 20 seeds after the lip: seeds 4 and 8.

    python tools/brain/b2_lip_early.py SEED [SEED ...]
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "tools" / "brain")]
from arena_gate import WHO

for seed in map(int, sys.argv[1:]):
    a = WHO["the final state"](seed=seed).run(600.0)
    tol = 0.5 / a.fps + 0.005
    jk, ak = a.roles["jump"], a.roles["attack"]
    own = set()
    for _, p in a.plays:
        ds = sorted((e[0], e[4]) for e in getattr(p.handle, "presses", ()) if e[4] in (jk, ak))
        if ds and p.what in ("jump_shot", "back_shot") and ds[0][1] == jk:
            own.add(round(ds[0][0], 4))
    bad = [r for r in a.firsts if r["role"] == "jump" and not r["free"] and r["by"] > tol and not r["knocked"]
           and any(abs(r["t"] - o) < 0.002 for o in own)]
    for r in bad:
        t = r["t"]
        print(f"seed {seed}: jump key at {t:.3f}, body free {r['by']:.3f} s later, in a swing {r['swing']}")
        for c in a.casts:
            if t - 1.5 <= c["t"] <= t + 0.8:
                print(f"   cast {c['t']:.3f} held {c['held']} air {c['air']} what {c['what']} target {c['target']} facing {c['facing']} belief {c['belief']}")
        for e in a.sent:
            if t - 1.5 <= e["t"] <= t + 0.8:
                print(f"   key {e['t']:.3f} {e['role']} {'down' if e['down'] else 'up'} x {e['x']:.1f} swing {e['swing']}")
        for tk, p in a.plays:
            if t - 1.5 <= tk <= t + 0.8:
                print(f"   play {tk:.3f} {p.what} anchor {getattr(p, 'anchor', None)}")
        for l in a.landings:
            if t - 1.5 <= l["t"] <= t + 0.8:
                print(f"   landing {l}")
        for tt, hit in a.touches:
            if t - 1.5 <= tt <= t + 0.8:
                print(f"   touch {tt:.3f} hit {hit}")
