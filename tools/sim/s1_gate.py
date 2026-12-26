"""PLAN-simulator STEP 1'S GATE: the new world (neuro/sim/world.py) against today's (tests/arena_floors.py). No game, no GPU; at idle priority. Outputs: simulator-plan/s1/.

    python tools/sim/s1_gate.py run MODE CELL WORLD [--seeds 40] [--first 0] [--per 2] [--seconds 300]     (a) a row a run -> s1/same_MODE_CELL_WORLD_FIRST.jsonl
    python tools/sim/s1_gate.py table                      (a) every repetition and all of them together -> s1/same.json
    python tools/sim/s1_gate.py tapes [CELL ...]           (b) first: the real brain hunts 300 s on the new world -> s1/tape_CELL.json, the keys and what came of them
    python tools/sim/s1_gate.py speed [--reps 7] [--pin]   (b) ms of a core per simulated second, those keys fed -> s1/speed.jsonl, a row a cell with the PC's load
    python tools/sim/s1_gate.py repeat [--seeds 20]        (c) the same events twice, in another process, and with the state read 60 and 47.3 times a second -> s1/repeat.json

Since step 4 `run` plays the new world with the rules it had (old_rules.py); `repeat` plays it as it is. The world's cost since step 5: tools/sim/s5_gate.py world (`speed` needs the keys and events of step 4's engine).
MODE tape: the keys of a real brain run on today's world (w_tapes.py; 40 a cell); player: w_same.Player, who looks 30 times a second. WORLD floors: today's; sim: the new one;
moments, hop: the new one with that switch on (no gate: what the switch does). CELL: b_speed.CELLS. The two worlds' luck differs, the players' keys and draws are the same: a
difference is judged on the seeds, paired (40 of them, `--per` runs each; `--first 2`, `4` ...: other worlds for the same tapes and other players)."""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import time
from collections import Counter

import numpy as np

import w_tapes as TP
from b_quiet import hunting
from b_speed import CELLS, busy, pin
from w_tapes import idle

sys.path.insert(0, str(TP.ROOT / "tools" / "sim"))
from arena_floors import BORN_S, CARD, H, MINIMAP, W, Floors  # noqa: E402
from w_same import Old, Player, floors  # noqa: E402
from old_rules import OldWorld  # noqa: E402
from neuro.motor import gestures as G  # noqa: E402
from neuro.nav.camera import Camera  # noqa: E402
from neuro.sim.events import row as line  # noqa: E402
from neuro.sim.settings import Character, Mobs, Settings  # noqa: E402
from neuro.sim.world import World  # noqa: E402
from neuro.track.measure import casts_a_kill  # noqa: E402

OUT, TAPES = TP.OUT.parent / "s1", TP.OUT / "tapes"
GATED = ("kills", "casts", "found", "touches", "hits")
NAMES = GATED + ("exp", "view")
LIMIT, MS = 2.5, {"HHG2": 0.9, "L1": 0.9, "AT4": 1.1}


def settings(cell: str, seed: int = 1, name: str = "sim") -> Settings:
    who, kw = CELLS[cell]
    return Settings(kw["map_id"], Character(who, buffs=list(kw.get("active", ()))), fill=kw.get("cap"), seed=seed, mobs=Mobs(hop=name == "hop"), star_moments=name == "moments")


class New:
    """The new world with w_same.Old's interface."""
    worlds: dict = {}

    def __init__(self, cell, seed, name="sim"):
        if (cell, name) not in New.worlds:                      # (with the rules it had until step 4, or it could not be held against today's: old_rules.py)
            s = settings(cell, 1, name)
            New.worlds[cell, name] = OldWorld(s, star_moments=name == "moments")
        w = New.worlds[cell, name]
        self.w, self.n = w.reset(seed), 0
        self.camera = Camera(w.map.graph.bounds)
        self.key = w.key

    def run(self, t):
        w = self.w
        while self.n / 30 <= t:                                 # (the camera goes with us)
            w.run(self.n / 30)
            b = w.body_now()
            self.camera.run(w.t, b.x, b.y)
            self.n += 1
        w.run(t)

    def look(self):
        s = self.w.state()
        u = s.us
        return u.x, u.y, {"stand": "ground"}.get(u.place, u.place), u.floor, u.facing, u.action_until - s.t, u.mp, [(m.x, m.y, m.node) for m in s.mobs if m.state != "dying"]

    def in_view(self):
        n = 0
        for x, y, _ in self.look()[-1]:
            x, y = x - self.camera.x, y - 20 - self.camera.y
            n += 0 <= x < W and 0 <= y < H and not (x < MINIMAP[2] and y < MINIMAP[3])
        return n

    def numbers(self):
        c = Counter(e.what for e in self.w.events)
        return dict(kills=c["kill"], exp=self.w.exp, casts=c["cast"], found=c["target"], touches=c["touch"], hits=sum(e.what == "touch" and e.hit for e in self.w.events))


class Free:
    """Beside a live hunt no worker runs (stop rule 9): called between two runs, it looks every 20 s and waits while a hunt or a recording is on."""
    at = -99.0

    def __call__(self):
        while time.time() - self.at > 20 and hunting():
            print("a live run is on: waiting", file=sys.stderr, flush=True)
            time.sleep(60)
        self.at = time.time() if time.time() - self.at > 20 else self.at


# ---- (a) the same world -----------------------------------------------------------------------------------------------------
def one(mode, cell, name, seed, k, seconds):
    ws = seed * 100 + k + (0 if name == "floors" else 200000)
    w = Old(cell, ws) if name == "floors" else New(cell, ws, name)
    place, view, fell = Counter(), [], None
    try:
        if mode == "tape":
            K, i = json.loads((TAPES / f"{cell}_{seed}.json").read_text(encoding="utf-8"))["keys"], 0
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


def run(a):
    mode, cell, name = a.args
    t, wait = time.process_time(), Free()
    path = OUT / f"same_{mode}_{cell}_{name}_{a.first}.jsonl"       # (runs already there are kept: a batch that was stopped goes on)
    have = {(r["seed"], r["k"]) for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())} if path.exists() else set()
    with open(path, "a", encoding="utf-8") as f:
        for seed in range(1, a.seeds + 1):
            for k in range(a.first, a.first + a.per):
                if (seed, k) in have:
                    continue
                wait()
                f.write(json.dumps({"seed": seed, "k": k, "seconds": a.seconds, **one(mode, cell, name, seed, k, a.seconds)}) + "\n")
                f.flush()
    print(mode, cell, name, a.first, "done", round(time.process_time() - t), "s cpu", flush=True)


def compare(base: dict, new: dict) -> dict:
    """The seeds' paired differences, new less today's."""
    keys = sorted(set(base) & set(new))
    seeds = sorted({s for s, _ in keys})
    r = {"runs": len(keys), "seeds": len(seeds)}
    for q in NAMES:
        a, b = (np.array([np.mean([z[s, k][q] for s2, k in keys if s2 == s]) for s in seeds], float) for z in (base, new))
        d = b - a
        se = float(d.std(ddof=1) / math.sqrt(len(d)))
        r[q] = {"today": round(float(a.mean()), 2), "new": round(float(b.mean()), 2), "diff": round(float(d.mean()), 2), "se": round(se, 2), "z": round(float(d.mean()) / se, 2) if se else 0.0,
                "min / sd / max a run": [[round(min(x), 1), round(float(np.std(x)), 1), round(max(x), 1)] for x in ([z[i][q] for i in keys] for z in (base, new))]}
    r["fell"] = [sum(z[i]["fell"] is not None for i in keys) for z in (base, new)]
    r["place"] = [{k: round(float(np.mean([z[i]["place"].get(k, 0) for i in keys])), 3) for k in ("ground", "air", "rope")} for z in (base, new)]
    return r


def table(a):
    rows: dict = {}
    for p in sorted(OUT.glob("same_*.jsonl")):
        _, mode, cell, name, first = p.stem.split("_")
        rows[mode, cell, name, int(first)] = {(r["seed"], r["k"]): r for r in map(json.loads, p.read_text(encoding="utf-8").splitlines())}
    out = []
    for mode, cell, name in sorted({k[:3] for k in rows if k[2] != "floors"}):
        firsts = sorted(f for m, c, n, f in rows if (m, c, n) == (mode, cell, name) and (mode, cell, "floors", f) in rows)
        sets = [(f"first {f}", [f]) for f in firsts] + ([("all", firsts)] if len(firsts) > 1 else [])
        for what, fs in sets:
            base, new = ({k: v for f in fs for k, v in rows[mode, cell, n, f].items()} for n in ("floors", name))
            out.append({"mode": mode, "cell": cell, "world": name, "set": what, **compare(base, new)})
    (OUT / "same.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("today's mean -> the new one's (difference +- its standard error, z). ! = beyond", LIMIT, "se")
    for r in out:
        print(f"{r['mode']:6} {r['cell']:4} {r['world']:7} {r['set']:8} n {r['runs']:3}", " | ".join(
            f"{q} {r[q]['today']} -> {r[q]['new']} ({r[q]['diff']:+} +- {r[q]['se']}, {r[q]['z']:+}{'!' if abs(r[q]['z']) > LIMIT and q in GATED else ''})" for q in NAMES), "| fell", r["fell"], r["place"])
    for name in sorted({r["world"] for r in out}):
        z = [r[q]["z"] for r in out for q in GATED if r["world"] == name and r["set"] != "all"]
        print(name, "gated rows:", len(z), "; beyond", LIMIT, "se:", sum(abs(v) > LIMIT for v in z), "; beyond 2:", sum(abs(v) > 2 for v in z), "; sd of z", round(float(np.std(z)), 2), "mean", round(float(np.mean(z)), 2))


# ---- (b) the speed ----------------------------------------------------------------------------------------------------------
class OnSim(Floors):
    """The real brain, Motor, card delay and tracker's place of `Floors` on the new world: only to have keys that were pressed at it (step 3 builds the real one)."""

    def put(self, cell, seed):
        w = self.nw = World(settings(cell, seed))
        self.sim.b.__dict__["q"] = self.body = w.body
        self.camera, self.read, self.births, self.casts_of = Camera(w.map.graph.bounds), 0, [], {}
        self._sync()

    def _sync(self):
        w, ev = self.nw, self.cfg.events
        self.wt, self.hp, self.mp, self.exp, self.node, self.left = w.t, w.hp, w.mp, w.exp, w.node, w.potions
        self.sim.b.__dict__["q"] = b = w.body_now()
        self.camera.run(w.t, b.x, b.y)
        for e in w.events[self.read:]:
            if e.what == "birth" and e.t > 0:
                self.births.append((e.t + BORN_S + CARD["D"], {"ev": "mob_new", "id": e.mob, "kind": e.kind, "how": "faded in"}))
            elif e.what == "touch" and e.hit:
                self.hurt.append((e.t + self.HP_S, e.damage))
            elif e.what == "kill":                              # the tracker's `hits` fact, as arena.py's `_land` gives it the brain
                self.kills += 1
                done = self.killed.setdefault(e.kind, [])
                done.append(e.casts)
                if len(done) >= ev.hits_first:
                    self.reg.put(f"hits.{e.kind}.{self.skill}", casts_a_kill(done, ev.hits_rank, ev.hits_window), "casts a kill", "the simulator")
        self.read = len(w.events)

    def _world(self, until):
        if until > self.nw.t:
            self.nw.run(until)
            self._sync()

    def _key(self, role, down):
        self.nw.key(self.now[0], role, down)
        (self.down.add if down else self.down.discard)(role)
        if role in G.WALK and down:
            self.belief = 1 if role == "right" else -1
        self._sync()

    def _view(self):
        k = self.nw.kinds
        self.mobs = [{"id": m.id, "kind": m.kind, "x": m.x, "y": m.y, "node": m.node, "left": m.hp, "hits": m.hp_max, "died": m.died, "state": m.state, "body": k[m.kind].box}
                     for m in self.nw.state().mobs]
        return super()._view()


def tapes(a):
    for cell in a.args or CELLS:
        Free()()
        f = floors(cell, 2001, OnSim)
        f.put(cell, 2001)
        f.run(300.0)
        n = Counter(e.what for e in f.nw.events)
        (OUT / f"tape_{cell}.json").write_text(json.dumps({"seed": 2001, "numbers": n, "stop": f.stop, "digest": digest(f.nw), "keys": [(e["t"], e["role"], e["down"]) for e in f.sent]}), encoding="utf-8")
        print(cell, dict(n), "stop", f.stop, len(f.sent), "keys", flush=True)


def play(w, K, looks=0):
    """The keys fed, nothing read; or the state read `looks` times a second."""
    if not looks:
        for k in K:
            w.key(*k)
        w.run(300.0)
        return
    i = 0
    for n in range(1, int(300 * looks) + 1):
        t = n / looks
        while i < len(K) and K[i][0] <= t:
            w.key(*K[i])
            i += 1
        w.run(t)
        w.state()


def ms(w, d, reps, looks=0) -> dict:
    v = []
    for _ in range(reps):
        w.reset(d["seed"])
        c = time.process_time()
        play(w, d["keys"], looks)
        v.append((time.process_time() - c) * 1000 / 300)
        assert digest(w) == d["digest"]
    v.sort()
    return {"min": round(v[0], 3), "median": round(v[len(v) // 2], 3), "max": round(v[-1], 3), "n": len(v)}


def speed(a):
    for cell in a.args or CELLS:
        d = json.loads((OUT / f"tape_{cell}.json").read_text(encoding="utf-8"))
        r = {"at": time.strftime("%Y-%m-%d %H:%M"), "cell": cell, "pinned": a.pin, "load before": busy()}
        r["world"] = ms(World(settings(cell)), d, a.reps)
        r["with both switches"] = both(cell, d, a.reps)
        r["state read 30 a second"] = ms(World(settings(cell)), d, a.reps, 30)
        w = World(settings(cell))
        c = time.process_time()
        for i in range(500):
            w.reset(i)
        r["reset ms"] = round((time.process_time() - c) * 1000 / 500, 3)
        r["load after"], r["gate (b)"] = busy(), [MS[cell], r["world"]["median"] <= MS[cell]]
        print(json.dumps(r), flush=True)
        with open(OUT / "speed.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(r) + "\n")


def both(cell, d, reps) -> dict:
    s = settings(cell, 1, "hop")
    s.star_moments = True
    w, v = World(s), []
    for _ in range(reps):
        w.reset(d["seed"])
        c = time.process_time()
        play(w, d["keys"])
        v.append((time.process_time() - c) * 1000 / 300)
    return {"min": round(min(v), 3), "median": round(sorted(v)[len(v) // 2], 3), "max": round(max(v), 3)}


# ---- (c) the same seed, the same run ----------------------------------------------------------------------------------------
def as_told(e) -> list:
    """An event as step 1 told it: without the places step 2 added to a star and a touch, and what step 3 added to a cast (the digests on disk are step 1's)."""
    q = line(e)
    return q[:6] + q[8:] if e.what == "star" else q[:6] if e.what == "touch" else q[:8] if e.what == "cast" else q


def digest(w) -> str:
    return hashlib.sha256(json.dumps([as_told(e) for e in w.events if e.what not in ("act", "release", "back")]).encode()).hexdigest()


WORLDS: dict = {}


def fed(cell, seed, looks=0, name="sim") -> tuple:
    w = WORLDS.get((cell, name)) or WORLDS.setdefault((cell, name), World(settings(cell, 1, name)))
    play(w.reset(seed), json.loads((TAPES / f"{cell}_{(seed - 1) % 40 + 1}.json").read_text(encoding="utf-8"))["keys"], looks)
    return digest(w), len(w.events)


def repeat(a):
    names = ("sim", "hop", "moments")
    if a.args:                                                  # the other process: its digests
        print(json.dumps([fed(c, s, 0, n)[0] for n in names for c in CELLS for s in range(1, a.seeds + 1)]))
        return
    first = {(n, c, s): fed(c, s, 0, n) for n in names for c in CELLS for s in range(1, a.seeds + 1)}
    r = {"seeds": a.seeds, "runs": len(first), "events a run": [min(v[1] for v in first.values()), max(v[1] for v in first.values())], "different digests": len({v[0] for v in first.values()})}
    r["again"] = sum(fed(c, s, 0, n) == v for (n, c, s), v in first.items())
    for looks in (60, 47.3):
        r[f"read {looks} a second"] = sum(fed(c, s, looks, n) == v for (n, c, s), v in first.items())
    p = subprocess.run([sys.executable, __file__, "repeat", "other", "--seeds", str(a.seeds)], capture_output=True, text=True)
    r["in another process"] = sum(x == v[0] for x, v in zip(json.loads(p.stdout), first.values()))
    print(json.dumps(r))
    (OUT / "repeat.json").write_text(json.dumps(r, indent=1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["run", "table", "tapes", "speed", "repeat"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--seeds", type=int, default=None)
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--per", type=int, default=2)
    ap.add_argument("--seconds", type=float, default=300.0)
    ap.add_argument("--reps", type=int, default=7)
    ap.add_argument("--pin", action="store_true")
    a = ap.parse_args()
    a.seeds = a.seeds or (20 if a.what == "repeat" else 40)
    idle()
    if a.pin:
        pin()
    OUT.mkdir(parents=True, exist_ok=True)
    {"run": run, "table": table, "tapes": tapes, "speed": speed, "repeat": repeat}[a.what](a)


if __name__ == "__main__":
    main()
