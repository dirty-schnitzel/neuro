"""Simulator plan, measurement C, part 2's yardstick: THE SAME MEASURE WHERE THE WORLD IS TRUE BY CONSTRUCTION. A closed simulated hunt (the real brain in `Floors`) is taken as the
"recording"; along its path, camera and kills an independent population of the SAME world is run by c_supply.py's program. What differs then is no fault of the world: the player walks to
the mobs he sees, and another population does not stand where he walks.

    python tools/sim/c_self.py N5 15 [K1 16] [--hunts 3] [--seconds 600] [--seeds 5]      -> c/self_<capture>.json"""
import argparse
import json
from types import SimpleNamespace

import numpy as np

import c_supply as C
import c_windows as W
from arena_floors import Floors
from neuro.nav.body import AIR, ROPE, STAND


class Filmed(Floors):
    """`Floors` that notes each picture: our body, the camera, the live mobs; and each kill."""
    def _view(self):
        o = super()._view()
        if not hasattr(self, "reel"):
            self.reel, self.dead = [], []
        b = self.sim.b
        self.reel.append((self.wt, b.x, b.y, {"ground": STAND, "air": AIR, "rope": ROPE}[b.state], (b.platform if b.state == "ground" else b.rope if b.state == "rope" else 0) or 0,
                          self.camera.x, self.camera.y, [(m["id"], m["kind"], m["x"], m["y"], m["node"]) for m in self.mobs if m["state"] != "dying"]))
        return o

    def _land(self, m):
        k = self.kills
        super()._land(m)
        if self.kills > k:
            self.dead.append((self.wt, m["id"], m["kind"], m["x"], m["y"]))


def tape_of(f, name):
    R = f.reel
    T = np.array([r[0] for r in R])
    tr = {}
    for i, r in enumerate(R):
        for a, k, x, y, n in r[7]:
            v = tr.setdefault(a, [k, [], [], [], []])
            v[1].append(i), v[2].append(x), v[3].append(y), v[4].append(n)
    tp = SimpleNamespace(name=name, T=T, tr={a: SimpleNamespace(id=a, kind=v[0], f=np.array(v[1]), x=np.array(v[2]), y=np.array(v[3]), n=np.array(v[4]), live=np.ones(len(v[1]), bool)) for a, v in tr.items()})
    tp.cp = SimpleNamespace(cam=np.array([(r[5], r[6]) for r in R], float))
    tp.r = SimpleNamespace(x=np.array([r[1] for r in R]), y=np.array([r[2] for r in R]), place=np.array([r[3] for r in R]), node=np.array([r[4] for r in R]), off=0.0)
    tp.alive = lambda t: tp.tr.values()
    tp.dies = [dict(id=i, td=t + 0.18, x=x, y=y, kind=k, ours=True) for t, i, k, x, y in f.dead]
    return tp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="+")
    ap.add_argument("--hunts", type=int, default=3)
    ap.add_argument("--seconds", type=float, default=600)
    ap.add_argument("--seeds", type=int, default=5)
    a = ap.parse_args()
    for s, cap in zip(a.what[::2], map(int, a.what[1::2])):
        who, power, active = W.WHO[s]
        mp = {"N5": 10001011, "K1": 10003061, "K4": 10005063}[s]
        rows = []
        for h in range(a.hunts):
            f = Filmed(who, power=power, active=active, map_id=mp, seed=100 + h, cap=cap).run(a.seconds)
            tp = tape_of(f, f"self {s} {h}")
            w = W.World(s, mp)
            L, N, _, _ = C.run(tp, w, 1, 0, False, real=True)
            q = C.summary(L, N)
            o = [C.summary(*C.run(tp, w, cap, i, False)[:2]) for i in range(a.seeds)]
            rows.append(dict(kills=len(tp.dies), hunt={k: float(q[k]) for k in ("view", "band", "near_none", "near_p50", "near_200", "none_in_view")},
                             other={k: [float(np.mean([z[k] for z in o])), float(min(z[k] for z in o)), float(max(z[k] for z in o))] for k in ("view", "band", "near_none", "near_p50", "near_200", "none_in_view")}))
            print(s, cap, h, json.dumps(rows[-1]), flush=True)
        (W.OUT / f"self_{s}.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
