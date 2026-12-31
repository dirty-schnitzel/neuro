"""A first look (damage_hits_lib's sources): the hits of every source, and per hit our track around it, to design the
onset rule. Writes OUT/peek.txt (a new name if it exists).

    python tools/brain/damage_hits_peek.py [SOURCE ...] [--n N]
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_hits_lib as L  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="*")
    ap.add_argument("--n", type=int, default=3)
    a = ap.parse_args()
    names = a.src or list(L.USER) + list(L.BOT)
    lines = []
    for nm in names:
        s = L.source(nm)
        hits, mis, costs = L.hits_of(s)
        lines.append(f"== {nm} {s.cap} frames {s.n} min {(s.T[-1]-s.T[0])/60:.1f} hits {len(hits)} misreads {len(mis)} costs {len(costs)}")
        for h in hits[:a.n]:
            t = h["t"]
            tc = L.toucher(s, t)
            if tc:
                g, i, m = tc
                lines.append(f" hit t={t:.3f} size {h['size']} toucher id {m[0]} kind {m[1]} gap {g:.0f} at {s.T[i]:.3f} mob x {m[2]:.0f} state {m[5]}")
                mid = m[0]
            else:
                lines.append(f" hit t={t:.3f} size {h['size']} NO toucher")
                mid = None
            for (i, tt, x, y, pl) in L.trace(s, t - 0.8, t + 1.2):
                m = L.mob_at(s, i, mid) if mid is not None else None
                ks = ",".join(s.held(tt, ["left", "right", "up", "down"] + s.roles["jump"] + s.roles["attack"]))
                lines.append(f"   {tt - t:+.3f} x {x:7.1f} y {y:7.1f} {str(pl):5} hp {s.hp[i]} mp {s.mp[i]} "
                             f"mob {'' if m is None else f'{m[2]:.0f} {m[5]}'} keys {ks}")
        print(lines[-1] if lines else "", flush=True)
    p = L.out_path("peek.txt")
    p.write_text("\n".join(lines), encoding="utf-8")
    print("->", p)


if __name__ == "__main__":
    main()
