"""THE RULE FOR A SAFE PLACE ON A RECORDING IT WAS NOT MADE ON (PLAN-utility step 5's gate, the places' row): MV-1's hunt 2 (`20261224_094232_card#0`, the bot's
own play on Henesys Hunting Ground II, 15 min; its kept replay). As rest_s_virtual.py did for the captures the rule came from: a player who hangs at every
height of every rope all the time the rope is in view - how often would a tracked mob's body have crossed our 55 px, by the kind of place
neuro/brain/utility/safe.py makes of that height?

    python tools/brain/rest_h2.py [H2 N5]      -> step5/h2.json, a print
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
from neuro.brain.utility import safe  # noqa: E402
from neuro.config import Config  # noqa: E402
from neuro.track import facts as F  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402

MCW, HG2, BODY = ROOT / "assets" / "mcw", 10001011, 55.0


def main(names):
    argv, sys.argv = sys.argv, [sys.argv[0], *names]
    import mv_b2_lib as L
    L.args(default=("N5",))
    import mv_b_data as B
    sys.argv = argv
    c, g = Config().utility, Graph.for_map(HG2, MCW, edges=False)
    f, box = F.base(Config()), {}
    for k in {int(k) for k in g.spawn_kind}:
        info = json.loads((MCW / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8"))
        for name in ("jump", "fly"):
            f.put(f"mob.{k}.{name}", bool(info["frames"].get(name)), "", "mob.json")
        F.add_bodies(f, k, info)
        box[k] = (f[f"mob.{k}.walk_box"], f[f"mob.{k}.hop_box"] or f[f"mob.{k}.walk_box"])
    places = safe.places(g, f, c)
    res = {}
    for name in names:
        d = B.load(name)
        T, cam = np.asarray(d["T"], float), np.asarray(d["cam"], float)
        kind = {i: b["kind"] for i, b in d["births"].items()}
        at = defaultdict(list)                                          # frame -> [(kind, x, y)] of the live mobs seen
        for i, v in d["tr"].items():
            if i in kind:
                for n, x, y, seen, dying in zip(*v):
                    if seen and not dying:
                        at[int(n)].append((kind[i], float(x), float(y)))
        step = max(1, round(0.05 / float(np.median(np.diff(T)))))
        secs, hits, who = Counter(), Counter(), Counter()
        for r in range(len(g.rope_x)):
            x = float(g.rope_x[r])
            ys = np.arange(g.rope_top[r] + 1, g.rope_bottom[r], 5.0)
            of = np.array([next((p.kind for p in places if p.node == -1 - r and p.lo <= y <= p.hi), "reached") for y in ys])
            last = np.full(len(ys), -9.0)
            for n in range(0, len(T), step):
                cx, cy = cam[n]
                if not np.isfinite(cx) or not cx + 30 < x < cx + 1336:
                    continue
                v = (ys - BODY > cy) & (ys < cy + 690)
                if not v.any():
                    continue
                for k in set(of[v]):
                    secs[k] += 0.05 * int((v & (of == k)).sum())
                for k, mx, my in at.get(n, ()):
                    node = int(g.place([mx], [my]).node[0])
                    gy = float(g.surface_y([node], [mx])[0]) if node > 0 else np.nan
                    half, top, foot = box[k][1 if np.isfinite(gy) and gy - my > 12 else 0]
                    if abs(mx - x) > half:
                        continue
                    t = v & (my - top <= ys) & (ys - BODY <= my - foot)
                    new = t & (T[n] - last > 2.0)
                    last[t] = T[n]
                    for j in np.flatnonzero(new):
                        hits[of[j]] += 1
                        if of[j] == "safe":
                            who[(-1 - r, k, int(ys[j] - g.rope_top[r]))] += 1
        res[name] = {str(k): [round(secs[k] / 60, 1), hits[k], round(60 * hits[k] / secs[k], 3)] for k in secs}
        print(name, f"{(T[-1] - T[0]) / 60:.1f} min, {len(kind)} mobs; height-minutes, touches, touches a minute:", res[name], "| in a safe place by", who.most_common(5))
    Path(r"F:\dev\maple-corpus\work\utility-plan\step5\h2.json").write_text(json.dumps(res), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or ["H2", "N5"])
