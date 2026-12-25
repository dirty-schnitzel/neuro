"""Simulator plan, measurement C: the bot's hunt 1 (20261224_092642_card_hunt_1, no kept replay) as a tape for c_windows.py, from its own ticks.jsonl (30 looks a second, the
tracked mobs) and keys.jsonl. `python tools/sim/c_windows.py H1` uses it. The casts, targets, chains and kills by mv_s2_lib.build itself, given the hunt's own arrays
(no floor changes, no other players); hits on us = falls of the HP number, 0.45 s before it (the number comes late); the delay key -> picture by nav/body.Delay's level jumps."""
import bisect
import json
import pickle
from types import SimpleNamespace

import numpy as np

import c_windows as W
from neuro.nav.body import AIR, ROPE, STAND, Delay, KeyLog, Terrain, motion_of

FOLDER = W.Path("C:/Users/Yoav/dev/neuro/.claude/worktrees/movement-build/runs/card_hunt/20261224_092642_card_hunt_1")
OUTSIDE = ("CONTROL", "PAUSED", "AFTER", "STOP", "IDLE")


def steps(T, v, sign, most=1e9):
    """[(when, size)] of the number's lasting changes of a sign"""
    out, cur = [], None
    for i in range(len(v) - 2):
        if v[i] is None:
            continue
        if cur is not None and v[i] != cur and v[i] == v[i + 1] and (v[i] - cur) * sign > 0 and abs(v[i] - cur) < most:
            out.append((float(T[i]), float(abs(v[i] - cur)), i))
        if v[i] == v[i + 1]:
            cur = v[i]
    return out


class Rec1(W.RB.Rec):
    def __init__(self, cfg):
        import capload
        rows = [json.loads(x) for x in open(FOLDER / "ticks.jsonl", encoding="utf-8")]
        rows = [r for r in rows if r["mode"] not in OUTSIDE]
        o = [r["obs"] for r in rows]
        self.name, self.cfg = "H1", cfg
        self.T, self.n = np.array([q["t"] for q in o]), len(o)
        me = np.array([q.get("me_map") or (np.nan, np.nan) for q in o], float)
        from neuro.track.graph import Graph
        from neuro.track.us import Place
        from neuro.config import Config, Track
        from neuro import profile
        from neuro.track import facts as F
        g = Graph.for_map(10001011, W.ROOT / "assets" / "mcw", edges=False)
        keys = [json.loads(x) for x in open(FOLDER / "keys.jsonl", encoding="utf-8")]
        pr, down = {}, {}
        for e in keys:
            if e["down"]:
                down.setdefault(e["key"], e["t"])
            elif e["key"] in down:
                pr.setdefault(e["key"], []).append([down.pop(e["key"]), e["t"]])
        for k in ("space", "shift", "left", "right", "up", "down", "c", "q"):
            pr.setdefault(k, []).sort()
        pl, k, held = Place(g, Track()), 0, set()
        self.place, self.node = np.full(self.n, -1), np.zeros(self.n, np.int64)
        for i in range(self.n):
            while k < len(keys) and keys[k]["t"] <= self.T[i]:
                (held.add if keys[k]["down"] else held.discard)(keys[k]["key"])
                if keys[k]["down"] and keys[k]["key"] in ("up", "down"):
                    pl.grab_t = keys[k]["t"]
                k += 1
            if pl.update(float(self.T[i]), None if np.isnan(me[i, 0]) else (me[i, 0], me[i, 1]), held, keys_known=True):
                self.place[i], self.node[i] = pl.place, pl.node
        st = np.nonzero(self.place == STAND)[0][::7]
        self.off = float(np.nanmedian(me[st, 1] - g.surface_y(self.node[st], me[st, 0])))
        self.x, self.y = me[:, 0], me[:, 1]
        self.map = Terrain(g, cfg)
        d = Delay(0.0, cfg)
        got = []
        for a, _ in pr["shift"]:
            i, j = np.searchsorted(self.T, (a - 0.1, a + 1.1))
            v = d.jump(a, [(float(self.T[q]), float(self.x[q]), float(self.y[q]), int(self.place[q]), int(self.node[q])) for q in range(i, j) if self.place[q] >= 0])
            if v is not None:
                got.append(v)
        self.lag = float(np.median(got))
        print("H1 delay", len(got), np.percentile(got, (10, 50, 90)).round(4))
        f = F.base(Config())
        F.add_profile(f, profile.load("recorded/Neuralz-2026-12-22"), active=())
        self.mo = motion_of(f)
        mobs = [[(m["id"], m["mob"], m["x"], m["y"], m["platform"], m["state"], None) for m in q["mobs"]] for q in o]
        sw = float(f["us.swing_s"])
        mp = steps(self.T, [q["mp_now"] for q in o], -1)
        hp = steps(self.T, [q["hp_now"] for q in o], -1)
        ex = steps(self.T, [q["exp_points"] for q in o], 1, 1000)
        L7 = [(t, t, -s, i) for t, s, i in mp if s == 10]
        self.jumps = [a for a, _ in pr["shift"]]
        c = SimpleNamespace(pr=pr, swing=lambda t: sw, buff={"haste": [], "booster": []}, l7=L7, jumps=lambda: [], s="H1",
                            held=lambda t, key: any(a <= t <= b for a, b in pr.get(key, [])[-10 ** 9:]))
        # ---- mv_s2_lib's own build on these arrays
        import mv_s2_lib as L
        L.REACH["H1"], L.WALK["H1"] = 250.0, 150.0
        ok = ~np.isnan(self.x)
        fl, last = np.zeros(self.n, np.int64), 0
        for i in range(self.n):
            last = int(self.node[i]) if self.place[i] == STAND else last
            fl[i] = last
        cp = SimpleNamespace(mobs=mobs, T=self.T, cam=np.array([q.get("cam") or (np.nan, np.nan) for q in o], float), stay={"map": 10001011}, g=g, STAND=STAND, AIR=AIR, ROPE=ROPE, n=self.n)
        a = SimpleNamespace(c=c, cp=cp, T=self.T, n=self.n, x=self.x, y=self.y, pl=self.place, nd=self.node, floor=fl, ok=ok, X=[], e=SimpleNamespace(exp_steps=[(t, s) for t, s, _ in ex]),
                            cl=np.full(self.n, "x"), dt=np.minimum(np.append(np.diff(self.T), 1 / 30), 0.1), t0=float(self.T[0]), t1=float(self.T[-1]), ix=lambda t: int(np.clip(np.searchsorted(self.T, t), 0, self.n - 1)))
        (W.OUT / "G").mkdir(exist_ok=True)
        (W.OUT / "G" / "events_H1.json").write_text(json.dumps({"knock": [dict(t=t - 0.45, hp_t=t, size=s, how="HP") for t, s, _ in hp]}), encoding="utf-8")
        ga, lib = L.get_a, L.I.LIB
        L.get_a, L.I.LIB = (lambda s: a), W.OUT
        try:
            d = L.build("H1")
        finally:
            L.get_a, L.I.LIB = ga, lib
        (W.OUT / "casts_H1.pkl").write_bytes(pickle.dumps(d, protocol=4))
        print("H1", {k: v for k, v in d["info"].items() if k != "KD"}, len(d["casts"]), "kills", len(d["kills"]), "hits", len(d["hits"]))
        self.log = KeyLog()
        for key, v in pr.items():
            for a0, b0 in v:
                self.log.key(a0, "jump" if key == "shift" else key, True)
                self.log.key(b0, "jump" if key == "shift" else key, False)
        for q in d["casts"]:
            self.log.hold(q["t"], q["t"] + sw)
        self.tr = SimpleNamespace(cap=cp, c=c)

    def motion(self, t):
        return self.mo

    def follow(self, i0, i1, step=2, log=None, want=()):        # (30 looks a second as they are)
        return super().follow(i0, i1, 1, log, want)
