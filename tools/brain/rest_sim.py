"""THE RESTS IN THE SIMULATOR (PLAN-utility step 5's gate, its simulator rows): the brain with its Rest goal in tests/arena_floors.py. No game, no
GPU, nothing pressed.

    python tools/brain/rest_sim.py test  [--seeds 1-3] [--worlds NLA]      `--rest-test`: short rests, often; 10 minutes a run
    python tools/brain/rest_sim.py off   [--seeds 1-3]                     the same seeds with `--no-rest`
    python tools/brain/rest_sim.py rate  [--seeds 1-8]                     the real rate; 60 minutes a run
    python tools/brain/rest_sim.py table                                   the gate's rows over every run made so far

The worlds: N Neuralz on Henesys Hunting Ground II, roam; L Beeperz on Line 1 <Area 1>, roam; A Beeperz on Ant Tunnel IV, on the marks (`two_marks`).
Beeperz as recorded on 2026-12-22, its buffs live. IN WORLD A ANOTHER HUNTER PLAYS OFF THE MARKS (`OTHERS` mobs a minute die there): on a full map with
nobody else nothing dies away from the marks, so nothing is born on them - about 10 kills, then none (seen with `--no-rest` too), and the mode "is for
loaded maps and maps with other players only" (the user, 2026-12-22; one played beside them on K4).
-> F:/dev/maple-corpus/work/utility-plan/step5/<--to, sim>/<what>_<world>_<seed>.json; a run that is there is not made again (--again: it is). At most 4 at once,
at idle priority.
"""
import argparse
import ctypes
import json
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\step5\sim")
HG2, LINE1, ANT4 = 10001011, 10003061, 10005063
OTHERS = 15.0                   # kills a minute: one more hunter (Neuralz makes 12-15 in the simulator, Beeperz 15)
SECONDS = {"test": 600.0, "off": 600.0, "rate": 3600.0}


def run(what: str, world: str, seed: int, seconds: float | None = None) -> dict:
    from arena_floors import Floors, two_marks

    class World(Floors):
        others = 0.0
        next_other = 0.0
        rests: list

        def _mobs_step(self, t, dt):
            super()._mobs_step(t, dt)
            if self.others and t >= self.next_other:
                self.next_other = t + self.rng.uniform(0.5, 1.5) * 60.0 / self.others
                home, (x0, y0, x1, y1) = self.brain.combat.where.home, self.picture()[0]
                far = [m for m in self.mobs if m["state"] == "live" and not home(m["node"]) and not (x0 <= m["x"] < x1 and y0 <= m["y"] < y1)]
                if far:
                    m = self.rng.choice(far)
                    m["state"], m["died"], self.deaths_since = "dying", t, self.deaths_since + 1
                    self._later(t + 0.6, lambda: self.mobs.remove(m))

        def tick(self):
            r = self.brain.rest
            was, n = r.state, len(r.done)
            on = super().tick()
            if r.state == "still" and was != "still":
                self.rests.append({"from": self.wt, "y": [], "hits": self.hits_taken, "hop": r.places[r.at].kind == "hop", "tries": r.tries,
                                   "piece": [r.places[r.at].lo, r.places[r.at].hi], "node": r.places[r.at].node})
            if r.state == "still":
                b = self.sim.b
                self.rests[-1]["y"].append(round(b.y if b.state == "rope" else b.x if r.places[r.at].node > 0 and b.state == "ground" else -9e9, 1))
            if len(r.done) > n:
                self.rests[-1].update(to=self.wt, why=r.done[-1][4], secs=r.done[-1][1], hits=self.hits_taken - self.rests[-1]["hits"], way=r.done[-1][5])
            return on

    who, kw = "recorded/Beeperz-2026-12-22", {"live_buffs": True}
    kw = {"N": dict(map_id=HG2), "L": dict(map_id=LINE1, **kw), "A": dict(map_id=ANT4, marks=two_marks(ANT4), **kw)}[world]
    tune = {"utility.rest": what != "off", "utility.rest_test": what == "test"}
    f = World("Neuralz" if world == "N" else who, seed=seed, tune=tune, **kw)
    f.others, f.rests = OTHERS if world == "A" else 0.0, []
    t = time.perf_counter()
    f.run(seconds or SECONDS[what])
    r, q = f.brain.rest, f.floors()
    downs = [e["t"] for e in f.sent if e["down"]]
    casts = [c["t"] for c in f.casts]
    for x in f.rests:
        x["cast to still"] = round(x["from"] - max((t for t in casts if t < x["from"]), default=-1e9), 2)
        x["to the first cast"] = round(min((t for t in casts if t > x.get("to", 1e9)), default=9e9) - x.get("to", 0.0), 2)
        x["under the top"] = round(x["y"][-1] - f.graph.rope_top[-1 - x["node"]], 1) if x["node"] < 0 and x["y"] else None
        y, (lo, hi) = x.pop("y"), x["piece"]
        x["inside"] = bool(y) and all(lo - 0.6 <= v <= hi + 0.6 for v in y)
        x["moved"] = round(max(y) - min(y), 1) if y else None
        if "to" in x:
            x["next key"] = round(min((d for d in downs if d > x["to"]), default=9e9) - x["to"], 2)
            x["keys in it"] = sum(1 for e in f.sent if e["down"] and x["from"] + 0.05 < e["t"] <= x["to"] and e["role"].split(":")[0] not in ("hp", "mp"))
    row = {"what": what, "world": world, "seed": seed, "seconds": f.seconds, "rests": f.rests, "had the body": round(f.brain.rested, 1), "kills": f.kills,
           "hits": f.hits_taken, "stuck": q["stuck"], "stop": f.stop, "fell": f.fell, "died": f.died, "wrong": q["wrong_n"], "late home": q["late_home"],
           "failed": q["failed"], "ms": q["ms"], "states": q["states"], "due": sum("rest due" in x for _, x in f.events_log),
           "left": [x for _, x in f.events_log if "not reached" in x], "given up": [x for _, x in f.events_log if "rest given up" in x],
           "stepped back": sum("first the mob" in x for _, x in f.events_log), "left down": f.let_go(), "took": round(time.perf_counter() - t, 1),
           "log": [[t, x] for t, x in f.events_log + f.lines if "rest" in x or "stuck" in x]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{what}_{world}_{seed}.json").write_text(json.dumps(row), encoding="utf-8")
    return row


def q(v, p):
    v = sorted(v)
    return round(v[min(len(v) - 1, int(p * len(v)))], 2) if v else None


def table() -> None:
    rows = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(OUT.glob("*.json"))]
    for what in ("test", "rate"):
        for w in "NLA":
            m = [r for r in rows if r["what"] == what and r["world"] == w]
            if not m:
                continue
            all_ = [x for r in m for x in r["rests"]]
            full = [x for x in all_ if "to" in x]
            safe, left = [x for x in full if not x["hop"]], sum(len(r["left"]) for r in m)
            secs = sum(r["seconds"] for r in m)
            print(f"\n{what} {w}: {len(m)} runs of {m[0]['seconds'] / 60:.0f} min, {len(all_)} rests ({len(all_) / secs * 3600:.1f} an hour), "
                  f"share {sum(x['secs'] for x in full) / secs:.2%}; had the body {sum(r['had the body'] for r in m) / secs:.1%}")
            print(f"  a still hang within 3 tries: {len(all_)} of {len(all_) + left} = {len(all_) / max(len(all_) + left, 1):.1%}; at the first try "
                  f"{sum(x['tries'] == 0 for x in all_)}; given up {sum(len(r['given up']) for r in m)}; stepped back {sum(r['stepped back'] for r in m)}")
            print(f"  not inside its piece: {sum(not x['inside'] for x in all_)}; HP lost in the still part: safe {sum(x['hits'] for x in safe)} of "
                  f"{len(safe)}, hop {sum(x['hits'] for x in full if x['hop'])} of {len(full) - len(safe)}; keys in it {sum(x['keys in it'] for x in full)}; "
                  f"moved at most {max((x['moved'] for x in all_), default=0)} px")
            late = [x["next key"] for x in full if x["next key"] < 1e6]
            print(f"  the next key after the end p50 / p90 / max {q(late, .5)} / {q(late, .9)} / {max(late, default=None)} s, over 1 s: "
                  f"{sum(v > 1.0 for v in late)}; ended by {dict(Counter(x['why'] for x in full))}")
            print(f"  the way p50 / p90 / max {q([x['way'] for x in full], .5)} / {q([x['way'] for x in full], .9)} / {max((x['way'] for x in full), default=0):.1f} s; "
                  f"length p50 {q([x['secs'] for x in full], .5)} s; places {dict(Counter(x['node'] for x in all_))}")
            if any("cast to still" in x for x in full):
                a, b, c = ([x[k] for x in full if x.get(k) is not None and abs(x[k]) < 1e5] for k in ("cast to still", "to the first cast", "under the top"))
                print(f"  last cast -> still p50 {q(a, .5)} s (the user 4.0), the end -> the first cast {q(b, .5)} s (1.4); feet under the rope's top "
                      f"p50 {q(c, .5)} px (77), {min(c)}-{max(c)}")
            for name in ("stuck", "wrong", "stop", "fell", "died", "left down", "late home"):
                bad = {r["seed"]: r[name] for r in m if r[name]}
                if bad:
                    print(f"  {name.upper()}: {bad}")
            print(f"  the brain's ms p50 {q([r['ms'][0] for r in m], .5)}")
            if what == "rate":
                print("  each hunt's share " + ", ".join(f"{sum(x['secs'] for x in r['rests'] if 'to' in x) / r['seconds']:.1%}" for r in m))
            off = {r["seed"]: r for r in rows if r["what"] == "off" and r["world"] == w}
            if what == "test" and off:
                a = [(r["kills"], r["seconds"] - r["had the body"], off[r["seed"]]["kills"], off[r["seed"]]["seconds"]) for r in m if r["seed"] in off]
                k = [60 * sum(x[i] for x in a) / sum(x[i + 1] for x in a) for i in (0, 2)]
                print(f"  kills a minute of play {k[0]:.2f}, the same {len(a)} seeds with --no-rest {k[1]:.2f}: {k[0] / k[1] - 1:+.1%}")
    for w in "NLA":
        m = [r for r in rows if r["what"] == "off" and r["world"] == w]
        if m:
            print(f"\noff {w}: {len(m)} runs, " + "; ".join(f"{n} {({r['seed']: r[n] for r in m if r[n]})}" for n in ("stuck", "stop", "fell", "died", "left down", "late home"))
                  + f"; ms p50 {q([r['ms'][0] for r in m], .5)}")


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what", choices=("test", "off", "rate", "table", "one"))
    a.add_argument("--seeds", default="1-3")
    a.add_argument("--worlds", default="NLA")
    a.add_argument("--procs", type=int, default=4)
    a.add_argument("--again", action="store_true")
    a.add_argument("--to", default="sim", help="the folder of these runs, under step5")
    a.add_argument("--one", nargs=3)
    a = a.parse_args()
    global OUT
    OUT = OUT.parent / a.to
    if a.what == "one":
        run(a.one[0], a.one[1], int(a.one[2]))
        return
    if a.what != "table":
        lo, _, hi = a.seeds.partition("-")
        todo = [(a.what, w, s) for s in range(int(lo), int(hi or lo) + 1) for w in a.worlds
                if a.again or not (OUT / f"{a.what}_{w}_{s}.json").exists()]

        def one(c):
            p = subprocess.run([sys.executable, __file__, "one", "--to", a.to, "--one", c[0], c[1], str(c[2])], capture_output=True, text=True, creationflags=0x40)
            if p.returncode:
                print(c, "FAILED", p.stderr[-1500:], flush=True)
        with ThreadPoolExecutor(min(a.procs, 4)) as pool:
            list(pool.map(one, todo))
    table()


if __name__ == "__main__":
    if sys.argv[1:2] == ["one"]:
        ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    main()
