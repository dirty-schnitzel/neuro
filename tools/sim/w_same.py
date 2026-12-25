"""W: IS tools/sim/w_world.py THE SAME WORLD AS TODAY'S `Floors`? The same player in both, run by run; the random numbers of the two worlds differ, the distributions must not.

    python tools/sim/w_same.py exact                                   the check of the check: a tape's own seed and moments through `Floors` WITHOUT its brain give the tape's own run
    python tools/sim/w_same.py run MODE CELL WORLD [--seeds 40] [--per 2] [--seconds 300]    -> w/same_MODE_CELL_WORLD.jsonl, a row a run
    python tools/sim/w_same.py table                                   -> the tables, w/same.json

MODE   tape    the keys of a real brain run (w_tapes.py; the player is deaf: he acts on another population's mobs), `--per` world seeds a tape
       player  a small made-up player who LOOKS 30 times a second (nearest mob on his floor: walk, turn, hold the attack key; jumps, ropes and drops at random): his own draws are
               the seed's, the same for every world
       brain   the REAL brain, Motor, card delay and tracker's place of `Floors`, on the new world (`OnNew`)
WORLD  floors  today's; floors2: today's with other world seeds (how much two halves of the same world differ); w5, w8, w16: the new one with steps of 5 ms, 8 ms, 1/60 s
A RUN'S NUMBERS kills, exp, casts, found (casts that had a target), touches, hits (on us), view = live mobs in the picture, the mean over a look a second (the game's camera, the
minimap's window and the HUD's bar left out), and for `player` / `tape` x, y at the end and the shares of the time standing / in the air / on a rope."""
import argparse
import json
import math
import random
import sys
import time
from collections import Counter

import numpy as np

import w_tapes as TP
from w_tapes import OUT, idle
from b_speed import CELLS, make

sys.path.insert(0, str(TP.ROOT / "tools" / "sim"))
from arena_floors import BORN_S, CARD, H, MINIMAP, W, Floors  # noqa: E402
from neuro.motor import gestures as G  # noqa: E402
from neuro.track.measure import casts_a_kill  # noqa: E402
from w_world import DYING, Setup, World  # noqa: E402

STEPS = {"w5": 0.005, "w8": 0.008, "w16": 1 / 60}
NAMES = ("kills", "exp", "casts", "found", "touches", "hits", "view")


def floors(cell, seed, cls=Floors):
    who, kw = CELLS[cell]
    return cls(who, seed=seed, **kw)


class Old:
    """`Floors` with nobody playing: its world, fed keys."""
    def __init__(self, cell, seed):
        self.f = floors(cell, seed)

    def key(self, t, role, down):
        self.run(t)
        self.f.now[0] = t
        self.f._key(role, down)

    def run(self, t):
        self.f._world(t)

    def look(self):
        f, b = self.f, self.f.sim.b
        return b.x, b.y, b.state, f.node, f.facing, f.swing_until - f.wt, f.mp, [(m["x"], m["y"], m["node"]) for m in f.mobs if m["state"] != "dying"]

    def in_view(self):
        f = self.f
        x0, y0, n = f.camera.x, f.camera.y, 0
        for m in f.mobs:
            x, y = m["x"] - x0, m["y"] - 20 - y0
            n += m["state"] != "dying" and 0 <= x < W and 0 <= y < H and not (x < MINIMAP[2] and y < MINIMAP[3])
        return n

    def numbers(self):
        f = self.f
        return dict(kills=f.kills, exp=f.exp, casts=len(f.casts), found=sum(c["target"] is not None for c in f.casts), touches=len(f.touches), hits=f.hits_taken)


class New:
    setups: dict = {}

    def __init__(self, cell, seed, step):
        if cell not in New.setups:
            who, kw = CELLS[cell]
            New.setups[cell] = Setup(who, kw["map_id"], kw.get("active", ()))
        self.w = World(New.setups[cell], cap=CELLS[cell][1].get("cap"), step=step).reset(seed)
        self.key, self.run, self.in_view = self.w.key, self.w.run, self.w.in_view

    def look(self):
        w, b = self.w, self.w.body
        return (b.x, b.y, ("ground", "air", "", "rope")[b.mode], w.node, w.facing, w.swing_until - w.t, w.mp,
                [(w._at(m, w.t), w._y(m, w.t), m.node) for m in w.mobs.values() if m.ph != DYING])

    def numbers(self):
        c = Counter(e[0] for e in self.w.events)
        return dict(kills=self.w.kills, exp=self.w.exp, casts=c["cast"], found=c["target"], touches=c["touch"], hits=sum(e[0] == "touch" and e[3] for e in self.w.events))


def world(name, cell, seed):
    return Old(cell, seed) if name.startswith("floors") else New(cell, seed, STEPS[name])


class Player:
    """The made-up player: what he does depends on what he sees. (No model of anybody: it only has to use every rule of the world.)"""
    def __init__(self, seed):
        self.r, self.down, self.until, self.do = random.Random(5000 + seed), set(), 0.0, None

    def keys(self, t, look, holds):
        x, y, place, node, facing, swing, mp, mobs = look
        r, want = self.r, set()
        if t < self.until:
            want = set(self.do)
        else:
            u = r.random()
            near = min(((abs(a - x), a, b) for a, b, n in mobs if n == node and abs(a - x) < 700), default=None)
            if place == "rope":
                self.do, self.until = r.choice((("up",), ("down",), ("up",), ("left", "jump"), ("right", "jump"))), t + r.uniform(0.3, 1.2)
            elif u < 0.010:
                self.do, self.until = ("down", "jump"), t + 0.15
            elif u < 0.030:
                self.do, self.until = (r.choice(("left", "right")), "up", "jump"), t + r.uniform(0.3, 0.9)
            elif u < 0.040:
                self.do, self.until = (r.choice(("left", "right")),), t + r.uniform(0.5, 3.0)
            elif near is None:
                self.do, self.until = (r.choice(("left", "right")), *(("jump", "up") if r.random() < 0.3 else ())), t + r.uniform(0.5, 1.5)
            else:
                d, a, _ = near
                side = "right" if a > x else "left"
                if d > 230:
                    self.do, self.until = (side, *(("jump",) if u < 0.1 else ())), t + 0.05
                elif d < 60 and u < 0.5:
                    self.do, self.until = ("left" if side == "right" else "right",), t + 0.4
                elif facing != (1 if side == "right" else -1) and swing <= 0:
                    self.do, self.until = (side,), t + 0.05
                else:
                    self.do, self.until = ("attack",), t + 0.5
            want = set(self.do)
        if mp < 100 and "mp" not in self.down:
            want.add("mp")
        out = [(k, False) for k in sorted(self.down - want)] + [(k, True) for k in sorted(want - self.down)]
        self.down = want
        return out


def one(mode, cell, name, seed, k, seconds):
    ws = seed * 100 + k + {"floors": 0, "floors2": 50000}.get(name, 100000)
    if mode == "brain":
        f = floors(cell, seed + (0 if name == "floors" else 1000 if name == "floors2" else 2000), Floors if name.startswith("floors") else OnNew)
        if not name.startswith("floors"):
            f.put(cell, STEPS[name], seed + 2000)
        seen, view = [], f._view

        def look():
            o = view()
            if f.n_look % 30 == 0:
                seen.append(sum(m.seen for m in o[1]))
            return o
        f._view = look
        f.run(seconds)
        n = Old.numbers(type("", (), {"f": f})) if name.startswith("floors") else f.new.numbers()
        return dict(n, view=float(np.mean(seen)), fell=f.fell, stop=f.stop, died=f.died)
    w = world(name, cell, ws)
    place, view, fell = Counter(), [], None
    try:
        if mode == "tape":
            tape = json.loads((OUT / "tapes" / f"{cell}_{seed}.json").read_text(encoding="utf-8"))
            K, i = tape["keys"], 0
            for s in range(1, int(seconds) + 1):
                while i < len(K) and K[i][0] <= s:
                    w.key(*K[i])
                    i += 1
                w.run(float(s))
                view.append(w.in_view())
                place[w.look()[2]] += 1
        else:
            p = Player(seed * 10 + k)
            for n in range(1, int(seconds * 30) + 1):
                t = n / 30
                w.run(t)
                look = w.look()
                if n % 30 == 0:
                    view.append(w.in_view())
                place[look[2]] += 1
                for key in p.keys(t, look, True):
                    w.key(t, *key)
    except RuntimeError as e:
        fell = str(e)
    x, y = w.look()[:2]
    return dict(w.numbers(), view=float(np.mean(view)), x=round(x, 1), y=round(y, 1), fell=fell, place={k: round(v / sum(place.values()), 4) for k, v in place.items()})


class OnNew(Floors):
    """The real brain and everything round it, on the new world. `facts`: the brain is told how many casts its kills took (False: the first run of this test, `w16nofact`)."""
    facts = True

    def put(self, cell, step, seed):
        self.new = New(cell, seed, step)
        w = self.nw = self.new.w
        self.sim.b.__dict__["q"] = self.body = w.body
        self.camera, self.read = w.camera, 0
        self.births = []
        self._sync()

    def _sync(self):
        w = self.nw
        self.wt, self.hp, self.mp, self.exp, self.node, self.left, self.kills = w.t, w.hp, w.mp, w.exp, w.node, w.left, w.kills
        for e in w.events[self.read:]:
            if e[0] == "birth" and e[1] > 0:
                self.births.append((e[1] + BORN_S + CARD["D"], {"ev": "mob_new", "id": e[2], "kind": e[3], "how": "faded in"}))
            elif e[0] == "touch" and e[3]:
                self.hurt.append((e[1] + self.HP_S, e[4]))
                if w.hp <= 0 and self.died is None:
                    self.died = round(e[1], 2)
            elif e[0] == "kill" and self.facts:                      # the tracker's `hits` fact, as arena.py's `_land` gives it the brain
                done = self.killed.setdefault(e[3], [])
                done.append(w.mobs[e[2]].hits)
                ev = self.cfg.events
                if len(done) >= ev.hits_first:
                    self.reg.put(f"hits.{e[3]}.{self.skill}", casts_a_kill(done, ev.hits_rank, ev.hits_window), "casts a kill", "the arena")
        self.read = len(w.events)

    def _world(self, until):
        w = self.nw
        if until > w.t:
            w.run(until)
            w.view()
            self._sync()

    def _key(self, role, down):
        self.nw.key(self.now[0], role, down)
        (self.down.add if down else self.down.discard)(role)
        if role in G.WALK and down:
            self.belief = 1 if role == "right" else -1
        self._sync()

    def _view(self):
        self.mobs = self.nw.state()["mobs"]
        return super()._view()


def exact(cell="HHG2"):
    for cell in ("HHG2", "L1", "AT4"):
        p = OUT / "tapes" / f"{cell}_1.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        w, i, K = Old(cell, 1), 0, d["keys"]
        for c in d["cuts"]:
            w.run(c)
            if i < len(K) and K[i][0] == c:
                w.f.now[0] = c
                w.f._key(K[i][1], K[i][2])
                i += 1
        print(cell, "the tape", {k: d[k] for k in ("kills", "casts", "found", "touches", "hits", "end")}, "\n     without the brain", w.numbers(), [w.f.wt, w.f.sim.b.x, w.f.sim.b.y], i, "of", len(K), "keys")


def table():
    rows = {}
    for p in sorted(OUT.glob("same_*.jsonl")):
        _, mode, cell, name = p.stem.split("_")
        if p.stat().st_size:
            rows[mode, cell, name] = {(r["seed"], r["k"]): r for r in map(json.loads, p.read_text(encoding="utf-8").splitlines())}
    for cell in CELLS:                                          # (the brain's runs on today's world are the tapes themselves)
        t = [json.loads(p.read_text(encoding="utf-8")) for p in (OUT / "tapes").glob(f"{cell}_*.json")]
        rows["brain", cell, "floors"] = {(d["seed"], 0): d for d in t if d["seconds"] == 300}
    out = []
    for (mode, cell, name), v in list(rows.items()):
        base = rows.get((mode, cell, "floors"))
        if name == "floors" or not base:
            continue
        keys = sorted(set(v) & set(base))
        if not keys:
            continue
        seeds = sorted({s for s, _ in keys})
        r = {"mode": mode, "cell": cell, "world": name, "runs": len(keys), "seeds": len(seeds)}
        for q in NAMES:
            if any(q not in z[i] for z in (base, v) for i in keys):
                r[q] = [0.0, round(float(np.mean([v[i].get(q, 0) for i in keys])), 2), 0.0, 0.0, 0.0, []]
                continue
            a, b = (np.array([np.mean([z[s, k][q] for s2, k in keys if s2 == s]) for s in seeds]) for z in (base, v))
            d = b - a
            r[q] = [round(float(a.mean()), 2), round(float(b.mean()), 2), round(float(d.mean()), 2), round(float(d.std(ddof=1) / math.sqrt(len(d))), 2)]
            r[q].append(round(r[q][2] / r[q][3], 1) if r[q][3] else 0.0)
            allr = [[z[i][q] for i in keys] for z in (base, v)]
            r[q].append([[round(min(x), 1), round(float(np.std(x)), 1), round(max(x), 1)] for x in allr])
        r["fell"] = [sum(z[i]["fell"] is not None for i in keys) for z in (base, v)]
        if mode != "brain" and name != "numba":
            r["place"] = [{k: round(float(np.mean([z[i]["place"].get(k, 0) for i in keys])), 3) for k in ("ground", "air", "rope")} for z in (base, v)]
        out.append(r)
    (OUT / "same.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("today's mean -> the new one's (difference +- its standard error, z)")
    for r in out:
        print(f"{r['mode']:6} {r['cell']:4} {r['world']:7} n {r['runs']:3} ({r['seeds']} seeds)", " | ".join(f"{q} {r[q][0]} -> {r[q][1]} ({r[q][2]:+} +- {r[q][3]}, {r[q][4]:+})" for q in NAMES), "| fell", r["fell"], r.get("place", ""))
    z = [r[q][4] for r in out for q in NAMES if r["world"] != "floors2" and r[q][3]]
    print("z of the new worlds: n", len(z), "over 2:", sum(abs(x) > 2 for x in z), "sd", round(float(np.std(z)), 2), "; of floors2:", [r[q][4] for r in out for q in NAMES if r["world"] == "floors2"])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["exact", "run", "table"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--seeds", type=int, default=40)
    ap.add_argument("--per", type=int, default=2)
    ap.add_argument("--seconds", type=float, default=300.0)
    ap.add_argument("--first", type=int, default=0, help="the first k of a tape / player seed: more worlds for the same keys, into ..._WORLD+.jsonl")
    a = ap.parse_args()
    idle()
    if a.what == "exact":
        return exact()
    if a.what == "table":
        return table()
    mode, cell, name = a.args
    t = time.process_time()
    with open(OUT / f"same_{mode}_{cell}_{name}{'+' if a.first else ''}.jsonl", "w", encoding="utf-8") as f:
        for seed in range(1, a.seeds + 1):
            for k in range(a.first, a.first + (a.per if mode != "brain" else 1)):
                f.write(json.dumps({"seed": seed, "k": k, **one(mode, cell, name, seed, k, a.seconds)}) + "\n")
                f.flush()
    print(mode, cell, name, "done", round(time.process_time() - t), "s cpu", flush=True)


if __name__ == "__main__":
    main()
