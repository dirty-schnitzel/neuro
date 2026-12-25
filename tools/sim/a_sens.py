"""MEASUREMENT A: how much each rule of today's simulator (tests/arena.py, tests/arena_floors.py) moves KILLS and EXP AN HOUR when it is changed within
what is known of it. Every variant is `Floors` with attributes changed (`Sens`); nothing in tests/ is edited, and the BRAIN IS NEVER TOLD: its registry
stays as it is, only the world differs.

    python tools/sim/a_sens.py check                          the checks: `Sens` with nothing changed = `Floors` to the last key; what each variant did
    python tools/sim/a_sens.py run PLAN [--procs 2]           PLAN: "cell:variant,variant,..:seeds;..." seeds "1-6"; `all` = every variant of the cell
                                                              appends to a/rows.jsonl as each run ends; a run already there is skipped
    python tools/sim/a_sens.py table                          a/table.json + the print: difference to `base` in %, its 95 % interval

Cells: HHG2 (Neuralz, cap 13), L1 and AT4 (Beeperz of 2026-12-22, Haste + Claw Booster running, cap None = 16 and 33). A run is 600 s.
kills = f.kills an hour; EXP = the sum of f.exp_steps an hour. THE INTERVAL: 10,000 bootstrap draws of the seeds, (mean variant / mean base - 1);
`paired`: the same seeds drawn for both; `all`: each side's own seeds drawn alone, base with every seed it has. POOLED: the mean of the cells' own
differences, the seeds drawn in each cell."""
import argparse
import contextlib
import ctypes
import hashlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tools" / "brain"), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\a")
ROWS = OUT / "rows.jsonl"
SECONDS = 600.0
BEE = dict(character="recorded/Beeperz-2026-12-22", power=None, active=("Haste", "Claw Booster"))
CELLS = {"HHG2": dict(character="Neuralz", map_id=10001011, cap=13), "L1": dict(**BEE, map_id=10003061, cap=None), "AT4": dict(**BEE, map_id=10005063, cap=None)}

import arena as A1  # noqa: E402
import arena_floors as A2  # noqa: E402
from neuro.motor import gestures as G  # noqa: E402

HOP_V, HOP_S = 555.0, 0.562                     # C1 / C4: 78 px high, 0.56 s
HOP_G = 2 * HOP_V / HOP_S


class Sens(A2.Floors):
    """The simulator with `v`, a dict of what is changed (VARIANTS below)."""

    def __init__(self, *a, v=None, seed=1, **kw):
        import random
        self.v = v or {}
        self.vr = random.Random(5000 + seed)            # the variants' own draws: the simulator's stay its own
        self.stat = {"hops": 0, "hop_s": 0.0, "mob_s": 0.0, "punch": 0, "other": 0, "floor_changes": 0, "drawn": [], "hidden": 0, "looks": 0}
        self.next_other = self.v.get("other", math.inf)
        self._key_t = None
        for k in ("COMES", "MISS", "HIT_SHARE"):
            if k in self.v:
                setattr(self, k, self.v[k])
        super().__init__(*a, seed=seed, **kw)

    # ---- the body
    def _body(self):
        super()._body()
        if "walk" in self.v:
            self.body.motion = self.body.motion._replace(walk=self.body.motion.walk * self.v["walk"])

    # ---- the mobs
    def _hits(self, kind):
        n = super()._hits(kind)
        q = self.v.get("blows")
        if q:
            d = self.blows.get(kind)
            mean = sum(k * c for k, c in d.items()) / sum(d.values()) if d else n
            many = sum(c for k, c in d.items() if k > 1) / sum(d.values()) if d else float(n > 1)
            if q > 0:
                n += int(self.vr.random() < q * mean)
            elif n > 1 and self.vr.random() < min(1.0, -q * mean / many):
                n -= 1
        self.stat["drawn"].append(n)
        return n

    def _round(self, t):
        n = len(self.mobs)
        super()._round(t)
        for m in self.mobs[n:]:
            m["born"] = t if t > 0 else -9.0
            m["v"] *= self.v.get("mob_v", 1.0)
            m["hops"] = "jump" in frames(m["kind"])
            m["hop"], m["side"] = None, 0

    def _unborn(self, m):
        return "fade" in self.v and self.wt - m["born"] < self.v["fade"]

    def _mobs_step(self, t, dt):
        """Floors' own, with the hops, the walks of HeavenClient, the fade-in; the same draws in the same order when none is on."""
        me, r = self.sim.b, self.rng
        hops, hc = "hops" in self.v, "hc" in self.v
        held, knock = A2.HELD_S, A2.KNOCK_S
        for m in self.mobs:
            if m["state"] == "dying":
                continue
            p = self.nav.platforms[m["node"]]
            lo, hi = (p.left + 20, p.right - 20) if p.right - p.left > 60 else ((p.left + p.right) / 2,) * 2
            if m["state"] == "hit":
                m["hop"] = None
                if not m["fly"] and t < m["until"] - (held - knock):
                    m["x"] = min(max(m["x"] + m["back"] * 19.0 / knock * dt, lo), hi)
                    m["y"] = p.y_at(m["x"])
                elif hops and not m["fly"]:
                    m["y"] = p.y_at(m["x"])
                if t >= m["until"]:
                    m["state"] = "live"
                continue
            if m["fly"]:
                if t >= m["leg_until"]:
                    m["dir"], m["leg_until"] = r.choice((-1, 0, 1)), t + r.uniform(0.6, 3.0)
                m["x"] = min(max(m["x"] + m["dir"] * m["v"] * dt, m["home"] - 150), m["home"] + 150)
                m["y"] = m["hy"] + 30 * math.sin(t + m["id"])
                continue
            if m["hops"]:
                self.stat["mob_s"] += dt
            if m["hop"] is not None:
                u = t - m["hop"]
                m["x"] = min(max(m["x"] + m["dir"] * m["v"] * dt, lo), hi)
                m["y"] = p.y_at(m["x"])
                self.stat["hop_s"] += dt
                if u < HOP_S:
                    m["y"] -= HOP_V * u - HOP_G * u * u / 2
                    continue
                m["hop"] = None
                m["leg_until"] = min(m["leg_until"], t)
            if t < m["comes_until"]:
                d = me.x - m["x"]
                if abs(d) > 60 or not m["dir"]:
                    m["dir"] = 1 if d > 0 else -1
            elif t >= m["leg_until"]:
                if hops and m["hops"] and m["leg_until"] and m["way"] and self.vr.random() < self.v["hops"]:
                    m["hop"] = t
                    self.stat["hops"] += 1
                    continue
                if hc:
                    m["way"] = m["dir"] = r.choice((-1, 1)) if not m["way"] else r.choice((-1, 0, 1))
                    m["leg_until"] = t + 1.6
                else:
                    self._leg(m, t, r.choice((-1, 0, 1)) if not m["leg_until"] else r.choice((-1, 1)) if not m["way"]
                              else 0 if r.random() < self.legs["stand after a walk"] else -m["dir"])
            nx = m["x"] + m["dir"] * m["v"] * dt
            if not lo <= nx <= hi and m["dir"] and t >= m["comes_until"]:
                if hc:
                    m["way"] = m["dir"] = 1 if nx < lo else -1
                else:
                    self._leg(m, t, 0 if r.random() < self.legs["stand at an edge"] else 1 if nx < lo else -1)
            m["x"] = min(max(nx, lo), hi)
            m["y"] = p.y_at(m["x"])
        if t >= self.safe_until:
            m = next((m for m in self.mobs if m["state"] != "dying" and self._on_us(m)), None)
            if m is not None:
                self._touch(t, m)
        if t >= self.next_other:                        # ANOTHER HUNTER takes a mob, anywhere on the map
            self.next_other += self.v["other"]
            live = [m for m in self.mobs if m["state"] != "dying"]
            if live:
                m = self.vr.choice(live)
                m["state"], m["died"], m["left"] = "dying", t, 0
                self.deaths_since += 1
                self.stat["other"] += 1
                self._later(t + 0.6 + self.DEAD_LOOK_S, lambda: self.mobs.remove(m))

    def _on_us(self, m):
        return not self._unborn(m) and super()._on_us(m)

    def _touch(self, t, m):
        hp, sim = self.hp, self.sim
        if "no_throw" in self.v:                        # (arena.py throws nobody off a rope: it is told we are on one)
            self.sim = SimpleNamespace(b=SimpleNamespace(state="rope"))
        super()._touch(t, m)
        self.sim = sim
        if "limitless" in self.v and self.hp != hp:
            self.hp = hp
            self.hurt.pop()
            self.died = None

    # ---- the star
    def _in_band(self, facing):
        v = self.v
        if "punch" in v and self.sim.b.state == "ground":
            lo, hi = self.reg["game.punch_back_px"], self.reg["game.punch_px"]
            if any(m["state"] != "dying" and -lo <= (m["x"] - self.sim.b.x) * facing <= hi and abs(m["y"] - self.sim.b.y) <= 20 for m in self.mobs):
                self.stat["punch"] += 1
                self.mp += self.cost                    # (a punch takes no MP: given back beside the cast's own step)
                return None
        all_mobs = self.mobs
        if "fade" in v:
            self.mobs = [m for m in all_mobs if not self._unborn(m)]
        try:
            if "box" not in v:
                return super()._in_band(facing)
            x0, x1, up, down = self.reg["us.throw_box"]
            best = None
            for m in self.mobs:
                if m["state"] == "dying":
                    continue
                d = (m["x"] - self.sim.b.x) * facing
                left, top, right = m["body"]
                lo, hi = (d + left, d + right) if facing > 0 else (d - right, d - left)
                if hi >= x0 and lo <= x1 and up <= m["y"] - self.sim.b.y <= down and (best is None or abs(d) < best[1]):
                    best = (m, abs(d))
            return best
        finally:
            self.mobs = all_mobs

    def _lip(self, m):
        return False if "no_lip" in self.v else super()._lip(m)

    def _cast(self, t, held):
        self._key_t = t if "release" in self.v else None
        super()._cast(t, held)
        self._key_t = None
        if "limitless" in self.v:                       # (the brain needs the HUD's step to know a cast: MP is given back 0.3 s after it)
            self._later(t + float(self.reg["us.cast_lag_s"]) + 0.3, lambda: setattr(self, "mp", self.mp_max))

    def _later(self, when, what):
        if self._key_t is not None and getattr(what, "__name__", "") == "take":
            when = self._key_t + self.v["release"]
        super()._later(when, what)

    # ---- the picture
    def picture(self):
        if "old_camera" not in self.v:
            return super().picture()
        b, g, W, H, M = self.sim.b, self.graph.bounds, A2.W, A2.H, A2.MINIMAP
        x = min(max(b.x - W / 2, g["left"]), max(g["right"] - W, g["left"]))
        y = min(max(b.y - H * 0.55, g["top"] - 200), max(g["bottom"] + 150 - H, g["top"] - 200))
        return (x, y, x + W, y + H), ((x + M[0], y + M[1], x + M[2], y + M[3]),)

    def _view(self):
        us, mobs = super()._view()
        if "fade" in self.v:
            un = {m["id"] for m in self.mobs if self._unborn(m)}
            mobs = [m for m in mobs if m.id not in un]
        if "blind" in self.v:                           # each mob goes unseen now and then, for as long as drawn
            share, secs = self.v["blind"]
            for m in mobs:
                w = self._blind.setdefault(m.id, [0.0]) if hasattr(self, "_blind") else setattr(self, "_blind", {m.id: [0.0]}) or self._blind[m.id]
                if self.wt >= w[0] and self.vr.random() < share / (1 - share) / (secs * self.fps):
                    w[0] = self.wt + secs
                if self.wt < w[0] and m.seen:
                    m.seen, m.state = False, "offscreen"
        return us, mobs

    def _tag_hidden(self, us):
        h = False if "no_holes" in self.v else super()._tag_hidden(us)
        self.stat["hidden"] += h
        self.stat["looks"] += 1
        return h

    def tick(self):
        n = self.node
        ok = super().tick()
        self.stat["floor_changes"] += self.node != n
        return ok


_FR: dict = {}


def frames(kind):
    if kind not in _FR:
        _FR[kind] = json.loads((A1.ASSETS / "mobs" / str(kind) / "mob.json").read_text(encoding="utf-8")).get("framebooks") or {}
    return _FR[kind]


# name -> (what is said of it, the changes of `Sens`, the constants changed, the arguments of `Floors` changed, the cells it means anything on)
ALL = ("HHG2", "L1", "AT4")
V = {
    "base": ("the simulator as it is", {}, {}, {}, ALL),
    "cap-2": ("the fill 2 fewer (11 / 14 / 31)", {}, {}, {"dcap": -2}, ALL),
    "cap+2": ("the fill 2 more (15 = the formula on HHG2 / 18 / 35)", {}, {}, {"dcap": 2}, ALL),
    "blows+10%": ("casts a mob +10 %", {"blows": 0.10}, {}, {}, ALL),
    "blows-10%": ("casts a mob -10 % (kinds of 2 casts and more)", {"blows": -0.10}, {}, {}, ("HHG2", "AT4")),
    "fade-in": ("a born mob 0.82 s neither hit, seen nor touching", {"fade": 0.82}, {}, {}, ALL),
    "hops": ("hops on 25 % of the decisions after a walk", {"hops": 0.25}, {}, {}, ALL),
    "mob speed x0.9": ("", {"mob_v": 0.9}, {}, {}, ALL),
    "mob speed x1.1": ("", {"mob_v": 1.1}, {}, {}, ALL),
    "walks HC": ("HeavenClient's decisions, every 1.6 s", {"hc": 1}, {}, {}, ALL),
    "hit: never comes": ("", {"COMES": 0.0}, {}, {}, ("HHG2", "AT4")),
    "hit: comes 4 s": ("", {"COMES": 1.0}, {"A2.COME_S": (4.0,)}, {}, ("HHG2", "AT4")),
    "hit: held 0.25 s": ("", {}, {"A2.HELD_S": 0.25}, {}, ("HHG2", "AT4")),
    "miss 0": ("", {"MISS": 0.0}, {}, {}, ALL),
    "miss 0.05": ("", {"MISS": 0.05}, {}, {}, ALL),
    "star: rectangle": ("us.throw_box at the key", {"box": 1}, {}, {}, ALL),
    "star: no lip": ("", {"no_lip": 1}, {}, {}, ALL),
    "star: at release": ("the target fixed 0.2 s after the key", {"release": 0.2}, {}, {}, ALL),
    "touch: hit 0.12": ("", {"HIT_SHARE": 0.12}, {}, {}, ALL),
    "touch: hit 0.36": ("", {"HIT_SHARE": 0.36}, {}, {}, ALL),
    "touch: 1.0 s": ("", {}, {"A1.TOUCH_S": 1.0}, {}, ALL),
    "touch: 2.0 s": ("", {}, {"A1.TOUCH_S": 2.0}, {}, ALL),
    "touch: no throw": ("a hit costs HP only", {"no_throw": 1}, {}, {}, ALL),
    "delay 0": ("the picture's D 0, L0 0.027", {}, {"CARD": {"D": 0.0, "work": 0.027, "L0": 0.027}}, {}, ALL),
    "delay 80 ms": ("D 0.080, L0 0.107", {}, {"CARD": {"D": 0.080, "work": 0.027, "L0": 0.107}}, {}, ALL),
    "tag never hidden": ("", {"no_holes": 1}, {}, {}, ("HHG2",)),
    "old camera": ("our feet at y 385", {"old_camera": 1}, {}, {}, ALL),
    "round 7.56 s": ("meowdb's", {}, {"A2.ROUND_S": 7.56, "A2.FULL_S": 7.547}, {}, ALL),
    "round never waits": ("a free beat of 7.083 s", {}, {"A2.FULL_S": math.inf}, {}, ALL),
    "MP HP no limit": ("no cost, no HP lost, no potion", {"limitless": 1}, {}, {}, ALL),
    "our walk x0.95": ("the brain not told", {"walk": 0.95}, {}, {}, ALL),
    "our walk x1.05": ("the brain not told", {"walk": 1.05}, {}, {}, ALL),
    # ---- of its own
    "+ punch": ("a ground cast with a mob's centre -11..87 px in front punches: no star, no MP (facts.PUNCH_PX, measured; the simulator throws)", {"punch": 1}, {}, {}, ALL),
    "+ other hunter": ("another player takes a random mob every 5 s", {"other": 5.0}, {}, {}, ALL),
    "+ mobs missed": ("each mob unseen 10 % of the time, 1 s at a time", {"blind": (0.10, 1.0)}, {}, {}, ALL),
    "+ buffs live": ("the buffs cast by the brain, not running from the start", {}, {}, {"active": (), "live_buffs": True}, ("L1", "AT4")),
    "+ start floor": ("another floor with a spawn point, drawn", {}, {}, {"start": "draw"}, ALL),
}


@contextlib.contextmanager
def constants(c: dict):
    mods, was = {"A1": A1, "A2": A2}, []
    card = dict(A2.CARD)
    for k, x in c.items():
        if k == "CARD":
            A2.CARD.update(x)
        else:
            m, n = k.split(".")
            was.append((mods[m], n, getattr(mods[m], n)))
            setattr(mods[m], n, x)
    try:
        yield
    finally:
        A2.CARD.update(card)
        for m, n, x in was:
            setattr(m, n, x)


def build(cell, name, seed, seconds=SECONDS, cls=Sens):
    kw = dict(CELLS[cell])
    _, v, const, args, _ = V[name]
    if "dcap" in args:
        m = json.loads((A1.ASSETS / "maps" / str(kw["map_id"]) / "map.json").read_text(encoding="utf-8"))
        kw["cap"] = (kw["cap"] or A2.capacity(m)) + args["dcap"]
    if "start" in args:
        import random
        from neuro.track.graph import Graph
        kw["start"] = random.Random(900 + seed).choice(sorted({int(n) for n in Graph.for_map(kw["map_id"], A1.ASSETS, edges=False).spawn_node}))
    kw.update({k: x for k, x in args.items() if k not in ("dcap", "start")})
    char = kw.pop("character")
    with constants(const):
        f = cls(char, seed=seed, **({"v": v} if cls is Sens else {}), **kw)
        return f.run(seconds)


def sha(f):
    return hashlib.sha256(repr([(round(e["t"], 6), e["role"], e["down"]) for e in f.sent]).encode()).hexdigest()[:16]


def row(cell, name, seed, seconds=SECONDS):
    w = time.perf_counter()
    f = build(cell, name, seed, seconds)
    h = f.seconds / 3600
    s, d = f.stat, f.stat.pop("drawn")
    hits = [n for v in f.killed.values() for n in v]
    return {"cell": cell, "variant": name, "seed": seed, "seconds": round(f.seconds, 1), "wall": round(time.perf_counter() - w, 1), "cap": f.cap,
            "kills_h": round(f.kills / h, 2), "exp_h": round(sum(x for _, x in f.exp_steps) / h, 1), "casts_kill": round(len(f.casts) / max(f.kills, 1), 4),
            "dry": round(sum(c["target"] is None for c in f.casts) / max(len(f.casts), 1), 4), "need": round(sum(hits) / max(len(hits), 1), 4),
            "drawn": round(sum(d) / max(len(d), 1), 4), "touches": len(f.touches), "hits": f.hits_taken, "hp_potions": 200 - f.left["hp"], "mp_potions": 200 - f.left["mp"],
            "live": round(sum(m["state"] != "dying" for m in f.mobs), 1), "stuck": f.brain.combat.stats["stuck"], "stop": f.stop, "died": f.died, "fell": f.fell, "late_stop": f.late_stop,
            "L": round(f.L, 4), "ground_share": None, **{k: (round(x, 2) if isinstance(x, float) else x) for k, x in s.items()}, "sha": sha(f)}


def jobs(plan):
    out = []
    for part in plan.split(";"):
        cell, names, seeds = part.split("|")
        a, b = (int(x) for x in seeds.split("-"))
        names = [n for n in V if cell in V[n][4]] if names == "all" else names.split(",")
        for n in names:
            assert n in V, n
            out += [(cell, n, s) for s in range(a, b + 1) if cell in V[n][4]]
    return out


def read():
    return [json.loads(x) for x in open(ROWS, encoding="utf-8")] if ROWS.exists() else []


def table():
    import numpy as np
    R = {}
    for r in read():
        R.setdefault((r["cell"], r["variant"]), {})[r["seed"]] = r
    rng, B = np.random.default_rng(1), 10000
    out = {"base": {}, "variants": []}
    for c in ALL:
        b = R.get((c, "base"))
        if not b:
            continue
        o = {"n": len(b)}
        for k in ("kills_h", "exp_h", "casts_kill", "hits", "touches", "floor_changes", "dry"):
            v = np.array([r[k] for r in b.values()], float)
            o[k] = {"mean": v.mean(), "sd": v.std(ddof=1), "min": v.min(), "p10": np.quantile(v, .1), "p50": np.median(v), "p90": np.quantile(v, .9), "max": v.max(),
                    "ci": np.quantile(v[rng.integers(0, len(v), (B, len(v)))].mean(1), [.025, .975]).tolist()}
        out["base"][c] = o
    for n in V:
        if n == "base":
            continue
        e = {"variant": n, "what": V[n][0], "cells": {}}
        draws = {"kills_h": [], "exp_h": []}
        for c in ALL:
            b, x = R.get((c, "base")), R.get((c, n))
            if not b or not x or len(x) < 3:
                continue
            o = {"n": len(x), "n_base": len(b)}
            for k in draws:
                vb, vx = np.array([r[k] for r in b.values()], float), np.array([r[k] for r in x.values()], float)
                d = vx[rng.integers(0, len(vx), (B, len(vx)))].mean(1) / vb[rng.integers(0, len(vb), (B, len(vb)))].mean(1) - 1
                o[k] = [100 * (vx.mean() / vb.mean() - 1), *(100 * np.quantile(d, [.025, .975]))]
                draws[k].append((d, vx.mean() / vb.mean() - 1))
                same = sorted(set(b) & set(x))
                pb, px = np.array([b[s][k] for s in same]), np.array([x[s][k] for s in same])
                i = rng.integers(0, len(same), (B, len(same)))
                o[k + "_paired"] = [100 * (px.mean() / pb.mean() - 1), *(100 * np.quantile(px[i].mean(1) / pb[i].mean(1) - 1, [.025, .975])), len(same)]
                o[k + "_corr"] = float(np.corrcoef(pb, px)[0, 1]) if len(same) > 3 else None
            for k in ("casts_kill", "hits", "touches", "floor_changes", "dry", "need"):
                o[k] = [float(np.mean([r[k] for r in x.values()])), float(np.mean([r[k] for r in b.values()]))]
            e["cells"][c] = o
        for k, d in draws.items():
            if d:
                m = sum(q for q, _ in d) / len(d)
                e["pooled_" + k] = [100 * sum(q for _, q in d) / len(d), *(100 * np.quantile(m, [.025, .975]))]
        if e["cells"]:
            out["variants"].append(e)
    out["variants"].sort(key=lambda e: -abs(e["pooled_exp_h"][0]))
    (OUT / "table.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    for c, o in out["base"].items():
        print(f"BASE {c}: n {o['n']}; " + "; ".join(f"{k} {v['mean']:.4g} (sd {v['sd']:.3g}, min {v['min']:.4g}, p10 {v['p10']:.4g}, p50 {v['p50']:.4g}, p90 {v['p90']:.4g}, max {v['max']:.4g}, CI {v['ci'][0]:.4g}..{v['ci'][1]:.4g})" for k, v in o.items() if k != "n"))
    f = lambda v: f"{v[0]:+6.1f} [{v[1]:+5.1f},{v[2]:+5.1f}]"  # noqa: E731
    for e in out["variants"]:
        print(f"{e['variant']:20s} EXP {f(e['pooled_exp_h'])} kills {f(e['pooled_kills_h'])} | " + " | ".join(
            f"{c} n{o['n']} E {f(o['exp_h'])} K {f(o['kills_h'])} hits {o['hits'][0]:.1f}/{o['hits'][1]:.1f} c/k {o['casts_kill'][0]:.2f}/{o['casts_kill'][1]:.2f} fl {o['floor_changes'][0]:.0f}/{o['floor_changes'][1]:.0f}" for c, o in e["cells"].items()))
    cor = [o["exp_h_corr"] for e in out["variants"] for o in e["cells"].values() if o["exp_h_corr"] is not None and o["exp_h_paired"][3] >= 6]
    if cor:
        print(f"correlation of a variant's EXP with base's on the same seed: median {np.median(cor):.2f} over {len(cor)} pairs of cells")


def check():
    f, g = build("HHG2", "base", 3, 120.0, A2.Floors), build("HHG2", "base", 3, 120.0)
    print("Sens unchanged = Floors, HHG2:", sha(f) == sha(g), f.kills, g.kills, len(f.sent))
    f, g = build("AT4", "base", 3, 120.0, A2.Floors), build("AT4", "base", 3, 120.0)
    print("Sens unchanged = Floors, AT4:", sha(f) == sha(g), f.kills, g.kills, len(f.sent))


def idle():
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=("check", "run", "table"))
    ap.add_argument("plan", nargs="?")
    ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--worker", type=int, nargs=2)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    idle()
    if a.do == "check":
        check()
    elif a.do == "table":
        table()
    elif a.worker:
        have = {(r["cell"], r["variant"], r["seed"]) for r in read()}
        for j in jobs(a.plan)[a.worker[0]::a.worker[1]]:
            if j in have:
                continue
            try:
                r = row(*j)
            except Exception as e:                      # one run that fails must not cost the others
                r = None
                with open(OUT / "failed.jsonl", "a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"job": j, "error": repr(e)}) + "\n")
            if r:
                with open(ROWS, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(r, default=float) + "\n")
    else:
        n = min(a.procs, 2)
        P = [subprocess.Popen([sys.executable, __file__, "run", a.plan, "--worker", str(i), str(n)]) for i in range(n)]
        sys.exit(any([p.wait() for p in P]))
