"""DOES THE SMALL MODEL OF A HUNT TELL ORDERS APART (clear_floor_model.py), and what do simple ones bring in it? With mobs in reach on both sides, which side first:
    near      the nearest mob (the model as it is)
    keep      the side of the last shot, while a mob is in reach there
    few       the side with fewer known mobs of our floor on it first, then on through the others: one sweep, without knowing the way out
    switch    a CONTROL, a bad order on purpose: always the other side than the last shot's
All with round 1's choice of the floor and a turn at its measured price (clear_order.py's TURN).
    python tools/brain/clear_order_model.py run SEEDS [--map M]      -> OUT\\model_<map>.jsonl        python tools/brain/clear_order_model.py table [--map M]"""
import argparse
import ctypes
import json
import math
import sys
import time
from pathlib import Path

import clear_floor_model as M
import numpy as np
from neuro.sim import events as E
from neuro.sim import rules as R

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\clear\order")
TURN = 0.17


class Hunt(M.Hunt):
    order, last, told_both = "near", 0, 0

    def offer(self, s):
        w, b, t = self.w, self.w.body, self.w.t
        rise, got, n = self.f.rise(self.g["off"]), {}, {-1: 0, 1: 0}
        ground = self.P.ground_of(b.node)
        for m, x, y in s.rows:
            if m.phase == M.DYING or w._doomed(m):
                continue
            d = x - b.x
            side = 1 if d >= 0 else -1
            n[side] += self.P.ground_of(m.node) == ground
            if t + 0.45 < m.solid or abs(d) > 420.0 or side in got and abs(d) >= got[side][0]:
                continue
            body = w._body(m, t)
            if R.in_band(abs(d), body, y - (b.y - rise), side, w.now.band) and not w._behind_lip(m, t) and not w._behind_floor(m, t, y + body[1]):
                got[side] = abs(d), m
        if not got:
            return None
        if len(got) == 2:
            self.told_both += 1
        near = min(got, key=lambda k: got[k][0])
        side = near
        if len(got) == 2:
            if self.order == "keep" and self.last:
                side = self.last
            elif self.order == "switch" and self.last:
                side = -self.last
            elif self.order == "few" and n[1] != n[-1]:
                side = 1 if n[1] < n[-1] else -1
        self.last = side
        return side, got[side][1]

    def shoot(self, side):
        turn = side != self.w.facing
        self.w.facing = side                    # (the model's own turn, 0.05 s, is put at its price here)
        key = self.w.t
        super().shoot(side)
        if turn:
            w, d = self.w, TURN
            cast = w.events.pop()
            w.events.append(E.Cast(cast.t + d, *cast[1:]))
            todo = [q for q in w._todo if q[2] == w._take and q[3][0] == w._casts]
            for q in todo:
                w._todo.remove(q)
            import heapq
            heapq.heapify(w._todo)
            w._later(key + d + self.g["off"] + w.lag, w._take, w._casts, key + d + self.g["off"], side, w.now.swing)
            w.plan = [(a + (d if k else 0.0), z + d, *q) for k, (a, z, *q) in enumerate(w.plan)]
            p = w.plan[1]
            w.plan[1] = (*p[:6], (p[6][0], p[6][1], p[6][2] + d), p[7])
            self.free_at += d

    def row(self):
        q = super().row()
        side = [e.facing for e in self.w.events if e.what == "cast"]
        return {**q, "turns a kill": sum(a != b for a, b in zip(side, side[1:])) / max(1, q["kills an hour"] * self.seconds / 3600), "both sides %": 100 * self.told_both / max(1, len(side))}


def main():
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=("run", "table"))
    p.add_argument("seeds", nargs="?", default="1-40")
    p.add_argument("--map", type=int, default=10003111)
    p.add_argument("--orders", default="near,keep,few,switch")
    a = p.parse_args()
    f = OUT / f"model_{a.map}.jsonl"
    rows = [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []
    if a.what == "table":
        from neuro.sim.experiment import t_limit
        d = {}
        for r in rows:
            d.setdefault(r["order"], {})[r["seed"]] = r
        for k, v in d.items():
            S = sorted(set(v) & set(d["near"]))
            o = [f"{k:8s} n {len(v):3d}"] + [f"{c} {np.mean([v[s][c] for s in v]):.2f}" for c in ("EXP an hour", "touches a kill", "turns a kill", "both sides %", "shoot %", "way %")]
            for c in ("EXP an hour", "kills an hour", "touches a kill") if k != "near" else ():
                x, m = np.array([v[s][c] - d["near"][s][c] for s in S]), np.mean([d["near"][s][c] for s in S])
                o.append(f"{c} {100 * x.mean() / m:+.2f} +-{100 * t_limit(len(S) - 1) * x.std(ddof=1) / math.sqrt(len(S)) / m:.2f} %")
            print("; ".join(o))
        return
    from clear_runs import seeds_of
    have = {(r["order"], r["seed"]) for r in rows}
    M.Hunt = Hunt
    for seed in seeds_of(a.seeds):
        for order in a.orders.split(","):
            if (order, seed) in have:
                continue
            while M.hunting():
                time.sleep(30)
            h = M.make("left", a.map, "Beeperz", seed, 996.0)
            h.order = order
            with open(f, "a") as o:
                o.write(json.dumps({"order": order, "seed": seed, **h.run().row()}) + "\n")


if __name__ == "__main__":
    main()
